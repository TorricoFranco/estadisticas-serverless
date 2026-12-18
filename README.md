# Estadísticas de fútbol serverless

[![CI](https://github.com/TorricoFranco/estadisticas-serverless/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/TorricoFranco/estadisticas-serverless/actions/workflows/ci.yml)
[![Deploy](https://github.com/TorricoFranco/estadisticas-serverless/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/TorricoFranco/estadisticas-serverless/actions/workflows/deploy.yml)

API de estadísticas de fútbol que se llena con archivos CSV. Se sube un CSV con los partidos de una fecha y el sistema valida los datos, guarda los partidos, escribe un resumen de cada uno y calcula la tabla de posiciones.

Corre en AWS sin servidores que administrar. El código y la infraestructura están en Python, y cada push a `main` se prueba y se despliega con GitHub Actions.

**Verlo funcionando:** [estadisticas-serverless.vercel.app](https://estadisticas-serverless.vercel.app) muestra la tabla y los resultados del Apertura 2025 argentino, leídos de la API.

## Cómo funciona

```mermaid
flowchart TB
    op([Operador]) -->|POST /uploads| api[API Gateway]
    op -->|sube el CSV| s3[(S3)]
    api -->|URL firmada| op
    s3 --> ingest[Lambda de ingesta]
    ingest --> matches[(DynamoDB: partidos)]
    ingest -->|un mensaje por partido| queue[[SQS]]
    queue --> summary[Lambda de resúmenes]
    summary --> matches
    queue -.->|3 intentos fallidos| dlq[[Cola de errores]]
    cron[EventBridge, una vez por día] --> recalc[Lambda de recálculo]
    matches --> recalc
    recalc --> standings[(DynamoDB: tabla)]
    user([Consumidor]) -->|GET /partidos| api
    user -->|GET /tabla| api
```

1. El operador pide una URL firmada y sube el CSV directo a S3. La URL vence a los 5 minutos y limita el tamaño a 1 MB.
2. La ingesta valida el archivo completo. Si una fila está mal, no guarda ningún partido y deja un reporte con la línea y el motivo.
3. Si el archivo es válido, guarda los partidos y encola un mensaje por cada uno para generar su resumen.
4. Una vez por día se recalcula la tabla de posiciones.

Subir dos veces el mismo archivo no duplica partidos ni resúmenes.

## API

| Ruta | Acceso | Qué hace |
|---|---|---|
| `POST /uploads` | Firma IAM (SigV4) | Devuelve la URL firmada para subir un CSV. Hasta 20 por día. |
| `GET /partidos` | Pública | Partidos de una temporada, con su resumen. Se puede filtrar por fecha con `matchday`. |
| `GET /tabla` | Pública | Tabla de posiciones de una temporada. |

```bash
curl "$API_URL/partidos?competition=liga-profesional&season=2026&matchday=5"
```

```json
{
  "items": [
    {
      "match_id": "b7f011f1572c0965",
      "competition": "liga-profesional",
      "season": 2026,
      "matchday": 5,
      "match_date": "2026-03-14",
      "home_team": "Boca Juniors",
      "away_team": "River Plate",
      "home_goals": 2,
      "away_goals": 1,
      "summary_status": "READY",
      "summary": "Boca Juniors 2-1 River Plate: ganó el local (fecha 5)."
    }
  ],
  "next_cursor": null
}
```

El ejemplo muestra un solo partido y usa los datos de prueba del repositorio. El contrato completo, con parámetros y errores, está en [docs/openapi.yaml](docs/openapi.yaml).

### Formato del CSV

Un archivo por fecha, en UTF-8 y con estas columnas:

```csv
competition,season,matchday,match_date,home_team,away_team,home_goals,away_goals
liga-profesional,2026,5,2026-03-14,Boca Juniors,River Plate,2,1
```

### Datos reales

`data/liga-profesional-apertura-2025/` tiene las 16 fechas del Apertura 2025 argentino: 240 partidos tomados de [openfootball](https://github.com/openfootball/football.json), que publica sus datos en dominio público. Este comando las sube y recalcula la tabla. Necesita credenciales de AWS:

```bash
python scripts/load_matchdays.py --api-url "$API_URL" data/liga-profesional-apertura-2025
```

Con `scripts/build_matchday_csvs.py` se arman los CSV de otra liga de openfootball.

## Probarlo en tu máquina

Las pruebas usan [moto](https://github.com/getmoto/moto) para simular AWS, así que no hace falta una cuenta. Se necesita Python 3.12 y, para generar las plantillas de CDK, Node.js 22.

```bash
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install -e . --no-deps

pytest
ruff check .
npx aws-cdk@2 synth -c github_repo=TorricoFranco/estadisticas-serverless
```

## La web

`web/` tiene una página en Next.js que muestra la tabla y los resultados. Lee la API desde el servidor y guarda la página una hora, así las visitas no le pegan a la API. Necesita Node.js 22 y la URL de la API en `web/.env.local` (ver [web/.env.example](web/.env.example)):

```bash
cd web
npm install
npm run dev
```

Para publicarla en Vercel, hay que elegir `web` como *Root Directory* y cargar la variable `API_URL`.

## Despliegue

Hay dos stacks de CDK:

- **`EstadisticasBaseStack`**: el acceso de GitHub a AWS y el presupuesto mensual. Se despliega una vez, a mano.
- **`EstadisticasAppStack`**: todo lo demás. Lo despliega GitHub Actions con cada push a `main`, después de pasar las pruebas.

GitHub entra a AWS con credenciales temporales (OIDC), sin claves guardadas en el repositorio. Solo la rama `main` puede desplegar.

Los pasos del primer despliegue están en la [sección 11.5 del ERS](ERS.md#115-primer-despliegue). Para desplegar una copia en otra cuenta, hay que cambiar `GITHUB_OWNER_ID` y `GITHUB_REPO_ID` en [infra/base_stack.py](infra/base_stack.py).

Después de desplegar, el smoke test recorre el flujo completo contra la API real. Necesita credenciales de AWS:

```bash
python scripts/smoke_test.py --api-url "$API_URL"
```

## Seguridad y costos

- Cada Lambda tiene su propio rol, con permiso solo sobre lo que usa.
- El bucket no tiene acceso público y rechaza conexiones sin TLS.
- Cada ruta acepta 5 solicitudes por segundo, con picos de hasta 10.
- Ocho alarmas avisan por correo si falla una función, si la API devuelve errores 5xx o si un mensaje termina en la cola de errores.
- El objetivo es gastar menos de USD 1 por mes. Un presupuesto de AWS avisa por correo antes de llegar a ese monto.

## Límites de esta versión

- La tabla se actualiza una vez por día, así que después de subir una fecha muestra datos anteriores hasta el próximo recálculo.
- Subir un CSV corregido actualiza los partidos que coinciden, pero no borra los que ya no están en el archivo.
- Los nombres de los equipos tienen que escribirse siempre igual: "River" y "River Plate" cuentan como dos equipos.
- Los resúmenes salen de una plantilla, no de un modelo de IA.

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/estadisticas/` | Validación, cálculo de la tabla, resúmenes y handlers de Lambda. |
| `infra/` | Stacks de CDK y política de permisos del despliegue. |
| `tests/` | Pruebas de dominio, de handlers y de infraestructura, con sus CSV de ejemplo. |
| `scripts/` | Smoke test, armado de los CSV y carga de datos. |
| `data/` | Resultados reales, un CSV por fecha. |
| `web/` | Página con la tabla y los resultados. |
| `docs/` | Contrato OpenAPI. |

Los requisitos, las decisiones de diseño y lo que queda pendiente están en el [ERS](ERS.md).
