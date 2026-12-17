"""Carga en la demo una carpeta con un CSV por fecha y recalcula la tabla al final.

Uso: python scripts/load_matchdays.py --api-url https://<api-id>... data/<carpeta>
Se puede repetir si se corta: las fechas que ya están cargadas no gastan la cuota diaria.
Las credenciales de AWS salen de la cadena normal de boto3 (perfil, variables o rol).
"""

import argparse
import sys
from pathlib import Path

from demo_api import (
    DemoApiError,
    get_standings,
    is_loaded,
    read_rows,
    recalculate_standings,
    upload_csv,
    wait_until_loaded,
)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--api-url", required=True, help="URL base de la API, sin barra final.")
    parser.add_argument("--timeout", type=int, default=180, help="Segundos a esperar cada fecha.")
    parser.add_argument("folder", type=Path, help="Carpeta con los CSV de una temporada.")
    args = parser.parse_args(argv)
    files = sorted(args.folder.glob("*.csv"))
    if not files:
        print(f"FALLÓ: no hay archivos CSV en {args.folder}", file=sys.stderr)
        return 1
    api = args.api_url.rstrip("/")
    try:
        for file in files:
            rows = _load(api, file, args.timeout)
        recalculate_standings()
        table = get_standings(api, rows)
    except DemoApiError as error:
        print(f"FALLÓ: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(files)} fechas cargadas y tabla con {len(table['items'])} equipos.")
    return 0


def _load(api: str, file: Path, timeout: int) -> list[dict]:
    """Sube una fecha si hace falta y devuelve sus filas."""
    content = file.read_bytes()
    rows = read_rows(content)
    if is_loaded(api, rows):
        print(f"{file.name}: ya estaba cargada.")
    else:
        upload_csv(api, file.name, content)
        wait_until_loaded(api, rows, timeout)
        print(f"{file.name}: {len(rows)} partidos con resumen.", flush=True)
    return rows


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
