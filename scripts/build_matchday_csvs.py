"""Arma un CSV por fecha a partir de una temporada de openfootball (datos de dominio público).

Sin opciones genera el Apertura 2025 argentino en data/liga-profesional-apertura-2025.
Uso: python scripts/build_matchday_csvs.py [--source URL --competition SLUG --season AÑO]
"""

import argparse
import csv
import io
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

from estadisticas.csv_validation import validate_csv

# La URL apunta a un commit fijo, para que el resultado sea siempre el mismo.
SOURCE = (
    "https://raw.githubusercontent.com/openfootball/football.json/"
    "0d15b452ab561042631ae2f9f94ea7a5eaa0ef4a/2025/ar.1.json"
)
COMPETITION = "liga-profesional-apertura"
SEASON = 2025
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
HEADER = (
    "competition",
    "season",
    "matchday",
    "match_date",
    "home_team",
    "away_team",
    "home_goals",
    "away_goals",
)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--source", default=SOURCE, help="URL del JSON de openfootball.")
    parser.add_argument("--competition", default=COMPETITION, help="Slug de la competición.")
    parser.add_argument("--season", type=int, default=SEASON, help="Año de la temporada.")
    args = parser.parse_args(argv)
    with urllib.request.urlopen(args.source, timeout=30) as response:
        matches = json.load(response)["matches"]
    try:
        files = build_csvs(matches, args.competition, args.season, date.today())
    except ValueError as error:
        print(f"FALLÓ: {error}", file=sys.stderr)
        return 1
    folder = DATA_DIR / f"{args.competition}-{args.season}"
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (folder / name).write_bytes(content)
    print(f"{len(files)} archivos en {folder}")
    return 0


def build_csvs(matches: list[dict], competition: str, season: int, today: date) -> dict[str, bytes]:
    """Devuelve el contenido de cada archivo por nombre. Omite los partidos sin resultado."""
    rows: dict[int, list[tuple]] = {}
    for match in matches:
        score = _final_score(match)
        if score is None:
            continue
        matchday = _matchday(match["round"])
        rows.setdefault(matchday, []).append(
            (competition, season, matchday, match["date"], match["team1"], match["team2"], *score)
        )
    files = {}
    for matchday, matchday_rows in sorted(rows.items()):
        content = _to_csv(matchday_rows)
        errors = validate_csv(content, today).errors
        if errors:
            raise ValueError(f"fecha {matchday}, línea {errors[0].line}: {errors[0].message}")
        files[f"fecha-{matchday:02d}.csv"] = content
    return files


def _final_score(match: dict) -> list[int] | None:
    """openfootball escribe el resultado como [2, 1] o como {"ft": [2, 1], "ht": [1, 0]}."""
    score = match.get("score")
    return score.get("ft") if isinstance(score, dict) else score


def _matchday(round_name: str) -> int:
    found = re.search(r"Matchday (\d+)$", round_name)
    if not found:
        raise ValueError(f"la ronda {round_name!r} no tiene número de fecha")
    return int(found[1])


def _to_csv(rows: list[tuple]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
