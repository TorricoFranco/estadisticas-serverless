"""Pruebas del script que arma los CSV a partir de openfootball. No usan la red."""

from datetime import date

import build_matchday_csvs
import pytest

TODAY = date(2026, 1, 1)


def _match(round_name="Matchday 1", home="Tigre", away="Vélez Sarsfield", score=(3, 0)):
    match = {"round": round_name, "date": "2025-01-23", "team1": home, "team2": away}
    return match if score is None else {**match, "score": score}


def _build(*matches):
    return build_matchday_csvs.build_csvs(list(matches), "apertura", 2025, TODAY)


def test_writes_one_file_per_matchday_with_both_score_formats():
    files = _build(
        _match("1° Semestre, Matchday 10", score={"ft": [1, 1], "ht": [0, 1]}),
        _match("1° Semestre, Matchday 2", score=[3, 0]),
    )

    assert list(files) == ["fecha-02.csv", "fecha-10.csv"]
    assert files["fecha-02.csv"].decode("utf-8").splitlines() == [
        "competition,season,matchday,match_date,home_team,away_team,home_goals,away_goals",
        "apertura,2025,2,2025-01-23,Tigre,Vélez Sarsfield,3,0",
    ]
    assert files["fecha-10.csv"].endswith(b",1,1\n")


def test_leaves_out_matches_without_a_result():
    assert _build(_match(score=None)) == {}


def test_rejects_rounds_without_a_matchday_number():
    with pytest.raises(ValueError, match="Final"):
        _build(_match("Final"))


def test_rejects_rows_that_the_ingest_would_reject():
    with pytest.raises(ValueError, match="fecha 1, línea"):
        _build(_match(), _match(away="Boca Juniors"))
