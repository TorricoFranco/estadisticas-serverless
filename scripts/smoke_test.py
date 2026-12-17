"""Smoke test de la demo desplegada (RF-16 del ERS).

Sube una fecha de ejemplo, espera a que sus partidos tengan resumen y consulta la tabla.
Uso: python scripts/smoke_test.py --api-url https://<api-id>.execute-api.us-east-2.amazonaws.com
Las credenciales de AWS salen de la cadena normal de boto3 (perfil, variables o rol).
"""

import argparse
import sys
import time
from pathlib import Path

from demo_api import (
    DemoApiError,
    get_standings,
    read_rows,
    recalculate_standings,
    upload_csv,
    wait_until_loaded,
)

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "fecha-05-valida.csv"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--api-url", required=True, help="URL base de la API, sin barra final.")
    parser.add_argument(
        "--timeout", type=int, default=180, help="Segundos a esperar los resúmenes."
    )
    args = parser.parse_args(argv)
    api = args.api_url.rstrip("/")
    try:
        _run(api, args.timeout)
    except DemoApiError as error:
        print(f"FALLÓ: {error}", file=sys.stderr)
        return 1
    print("OK: la demo responde y la fecha de ejemplo quedó cargada.")
    return 0


def _run(api: str, timeout: int) -> None:
    content = FIXTURE.read_bytes()
    rows = read_rows(content)
    started = time.monotonic()
    upload_csv(api, FIXTURE.name, content)
    print(f"Subida aceptada en {time.monotonic() - started:.1f} s.")

    waited = time.monotonic()
    wait_until_loaded(api, rows, timeout)
    print(f"Partidos con resumen READY en {time.monotonic() - waited:.1f} s.")

    recalculate_standings()
    table = get_standings(api, rows)
    if not table.get("items"):
        raise DemoApiError("GET /tabla no devolvió equipos para la temporada de ejemplo.")
    print(f"Tabla con {len(table['items'])} equipos, calculada el {table['computed_at']}.")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
