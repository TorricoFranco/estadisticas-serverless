"""Pruebas del smoke test de la demo (RF-16). No usan AWS: prueban el manejo de errores."""

import pytest
import smoke_test


def test_wrong_url_fails_with_a_clear_message(monkeypatch, capsys):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-2")

    code = smoke_test.main(["--api-url", "http://127.0.0.1:9", "--timeout", "5"])

    assert code == 1
    assert "No se pudo conectar" in capsys.readouterr().err


def test_multipart_puts_the_file_last_as_s3_expects():
    body, content_type = smoke_test._multipart({"key": "incoming/x.csv"}, "fecha.csv", b"data")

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

    monkeypatch.setattr(smoke_test.boto3, "Session", FakeSession)

    with pytest.raises(smoke_test.SmokeTestError, match="falló"):
        smoke_test._recalculate_standings()
