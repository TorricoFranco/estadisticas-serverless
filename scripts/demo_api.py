"""Cliente de la API desplegada, compartido por el smoke test y la carga de datos.

Las credenciales de AWS salen de la cadena normal de boto3 (perfil, variables o rol).
Los scripts que lo usan corren en AWS CloudShell, que puede tener un Python anterior a 3.10.
"""

import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.exceptions import ClientError

REGION = "us-east-2"
RECALC_FUNCTION = "estadisticas-standings-recalc"  # Recalcula la tabla a mano (ERS 11.7).


class DemoApiError(Exception):
    """Un paso contra la demo no se cumplió. El mensaje explica qué falló."""


def upload_csv(api: str, filename: str, content: bytes) -> None:
    """Pide una URL firmada y sube el CSV a S3. Cada llamada usa una subida de la cuota diaria."""
    body = json.dumps({"filename": filename, "content_type": "text/csv"}).encode("utf-8")
    headers = _sigv4_headers(f"{api}/uploads", "POST", body)
    response = _send(urllib.request.Request(f"{api}/uploads", data=body, headers=headers))
    upload = json.loads(response)["upload"]
    form, content_type = _multipart(upload["fields"], filename, content)
    request = urllib.request.Request(
        upload["url"], data=form, headers={"Content-Type": content_type}, method="POST"
    )
    try:
        _send(request)
    except DemoApiError as error:
        raise DemoApiError(f"S3 rechazó la subida del CSV: {error}") from None


def read_rows(content: bytes) -> list[dict]:
    return list(csv.DictReader(content.decode("utf-8").splitlines()))


def is_loaded(api: str, rows: list[dict]) -> bool:
    """Dice si la API ya devuelve los mismos partidos que el CSV, todos con su resumen."""
    query = {name: rows[0][name] for name in ("competition", "season", "matchday")}
    items = _get_json(f"{api}/partidos?{urllib.parse.urlencode(query)}")["items"]
    ready = [item for item in items if item["summary_status"] == "READY"]
    return len(ready) == len(items) and _results(ready) == _results(rows)


def wait_until_loaded(api: str, rows: list[dict], timeout: int) -> None:
    deadline = time.monotonic() + timeout
    while not is_loaded(api, rows):
        if time.monotonic() > deadline:
            raise DemoApiError(
                f"Después de {timeout} s la fecha {rows[0]['matchday']} no tiene los "
                f"{len(rows)} partidos del CSV con su resumen. Revisar los logs de la ingesta."
            )
        time.sleep(5)


def get_standings(api: str, rows: list[dict]) -> dict:
    query = {name: rows[0][name] for name in ("competition", "season")}
    return _get_json(f"{api}/tabla?{urllib.parse.urlencode(query)}")


def recalculate_standings() -> None:
    """Recalcula la tabla a mano (ERS 11.7). La ingesta no la actualiza."""
    client = boto3.Session(region_name=REGION).client("lambda")
    try:
        response = client.invoke(FunctionName=RECALC_FUNCTION, InvocationType="RequestResponse")
    except ClientError as error:
        raise DemoApiError(f"No se pudo invocar {RECALC_FUNCTION}: {error}") from None
    if response.get("FunctionError"):
        raise DemoApiError(f"{RECALC_FUNCTION} falló. Revisar su log en CloudWatch.")
    print("Tabla recalculada a mano.")


def _results(matches: list[dict]) -> set[tuple]:
    columns = ("match_date", "home_team", "away_team", "home_goals", "away_goals")
    return {tuple(str(match[column]) for column in columns) for match in matches}


def _get_json(url: str) -> dict:
    return json.loads(_send(urllib.request.Request(url)))


def _send(request: urllib.request.Request) -> str:
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:300]
        raise DemoApiError(f"HTTP {error.code} en {request.full_url}: {detail}") from None
    except urllib.error.URLError as error:
        raise DemoApiError(f"No se pudo conectar a {request.full_url}: {error.reason}") from None


def _sigv4_headers(url: str, method: str, body: bytes) -> dict[str, str]:
    credentials = boto3.Session(region_name=REGION).get_credentials()
    if credentials is None:
        raise DemoApiError(
            "No hay credenciales de AWS. Configurar un perfil o variables de entorno."
        )
    request = AWSRequest(
        method=method,
        url=url,
        data=body,
        headers={"Content-Type": "application/json"},
    )
    SigV4Auth(credentials.get_frozen_credentials(), "execute-api", REGION).add_auth(request)
    return dict(request.headers.items())


def _multipart(fields: dict[str, str], filename: str, content: bytes) -> tuple[bytes, str]:
    """Arma el cuerpo multipart/form-data que espera el presigned POST de S3."""
    boundary = uuid.uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        for name, value in fields.items()
    ]
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: text/csv\r\n\r\n".encode()
        + content
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"
