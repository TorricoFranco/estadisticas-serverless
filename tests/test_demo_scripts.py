"""Pruebas de los scripts contra la demo (RF-16 y carga de datos). No usan AWS."""

import demo_api
import load_matchdays
import pytest
import smoke_test

CSV = (
    "competition,season,matchday,match_date,home_team,away_team,home_goals,away_goals\n"
    "apertura,2025,{matchday},2025-01-23,Tigre,Vélez Sarsfield,3,0\n"
)
LOADED_MATCH = {
    "match_date": "2025-01-23",
    "home_team": "Tigre",
    "away_team": "Vélez Sarsfield",
    "home_goals": 3,
    "away_goals": 0,
    "summary_status": "READY",
}
ROWS = demo_api.read_rows(CSV.format(matchday=1).encode("utf-8"))


def test_wrong_url_fails_with_a_clear_message(monkeypatch, capsys):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-2")

    code = smoke_test.main(["--api-url", "http://127.0.0.1:9", "--timeout", "5"])

    assert code == 1
    assert "No se pudo conectar" in capsys.readouterr().err


def test_multipart_puts_the_file_last_as_s3_expects():
    body, content_type = demo_api._multipart({"key": "incoming/x.csv"}, "fecha.csv", b"data")

    assert content_type.startswith("multipart/form-data; boundary=")
    assert body.index(b'name="key"') < body.index(b'name="file"')
    assert body.rstrip().endswith(b"--")


def test_failed_recalc_is_reported(monkeypatch):
    class FakeLambda:
        def invoke(self, **kwargs):
            return {"FunctionError": "Unhandled"}

    class FakeSession:
        def __init__(self, **kwargs):
            pass

        def client(self, service):
            return FakeLambda()

    monkeypatch.setattr(demo_api.boto3, "Session", FakeSession)

    with pytest.raises(demo_api.DemoApiError, match="falló"):
        demo_api.recalculate_standings()


def _fake_api(monkeypatch, responses):
    """Reemplaza GET /partidos: devuelve una respuesta por llamada y repite la última."""
    pending = list(responses)
    monkeypatch.setattr(
        demo_api,
        "_get_json",
        lambda url: {"items": pending.pop(0) if len(pending) > 1 else pending[0]},
    )


@pytest.mark.parametrize(
    ("items", "expected"),
    [
        ([LOADED_MATCH], True),
        ([], False),
        ([{**LOADED_MATCH, "summary_status": "PENDING"}], False),
        ([{**LOADED_MATCH, "home_goals": 2}], False),
    ],
)
def test_matchday_is_loaded_only_with_the_same_results_and_summaries(monkeypatch, items, expected):
    _fake_api(monkeypatch, [items])

    assert demo_api.is_loaded("https://api.example.com", ROWS) is expected


def test_wait_does_not_accept_the_old_result_of_a_corrected_match(monkeypatch):
    waits = []
    monkeypatch.setattr(demo_api.time, "sleep", waits.append)
    _fake_api(monkeypatch, [[{**LOADED_MATCH, "home_goals": 2}], [LOADED_MATCH]])

    demo_api.wait_until_loaded("https://api.example.com", ROWS, timeout=60)

    assert len(waits) == 1


@pytest.fixture
def demo(monkeypatch, tmp_path):
    """Demo con la fecha 1 cargada y la fecha 2 pendiente. Registra las llamadas que escriben."""
    for matchday in (1, 2):
        (tmp_path / f"fecha-{matchday:02d}.csv").write_text(
            CSV.format(matchday=matchday), encoding="utf-8"
        )
    calls = []
    for name, fake in {
        "is_loaded": lambda api, rows: rows[0]["matchday"] == "1",
        "upload_csv": lambda api, filename, content: calls.append(filename),
        "wait_until_loaded": lambda *args: None,
        "recalculate_standings": lambda: calls.append("recalc"),
        "get_standings": lambda *args: {"items": [{}, {}]},
    }.items():
        monkeypatch.setattr(load_matchdays, name, fake)
    return calls, tmp_path


def test_load_skips_loaded_matchdays_and_recalculates_once(demo):
    calls, folder = demo

    code = load_matchdays.main(["--api-url", "https://api.example.com", str(folder)])

    assert code == 0
    assert calls == ["fecha-02.csv", "recalc"]


def test_load_stops_at_the_first_error(demo, monkeypatch, capsys):
    calls, folder = demo

    def quota_exceeded(*args):
        raise demo_api.DemoApiError("HTTP 429")

    monkeypatch.setattr(load_matchdays, "upload_csv", quota_exceeded)

    code = load_matchdays.main(["--api-url", "https://api.example.com", str(folder)])

    assert code == 1
    assert calls == []
    assert "HTTP 429" in capsys.readouterr().err
