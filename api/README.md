# FairNotice Open Legal-Answer API

Public REST API exposing designated official answers from the FairNotice pilot.

## Run the server

```bash
cd api
source ../.venv/bin/activate
uvicorn fairnotice_api.main:app --reload
```

The interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs`.

## Run tests

```bash
cd api
python -m pytest -v
```

## Authentication

All endpoints require an `X-API-Key` header. Default keys: `dev-key-1`, `dev-key-2`.

## Endpoints

- `POST /answers` — submit a fact pattern, get a Fair Notice Receipt
- `GET /answers/{receipt_id}` — retrieve a cached receipt
- `GET /sources/{citation}` — verify a cited source
- `GET /rules/{rule_id}/versions` — version history for a rule
- `GET /changes` — ruleset change feed
