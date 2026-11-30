# SUPNUM Bridge (`services/bridge`)

FastAPI service for the SUPNUM worker protocol and execution integration
(PROJECT_SPEC §10). Phase 1 ships two endpoints:

| Endpoint | Meaning |
|---|---|
| `GET /health` | Liveness — process is up; no dependency probing. |
| `GET /ready` | Readiness — configured dependencies probed. The optional PostgreSQL DSN (`SUPNUM_DATABASE_URL`) is reported as `not_configured` while unset; a configured-but-failing database yields `unready` / HTTP 503. |

The wider endpoint roadmap is reserved in `packages/contracts/openapi.yaml`
(draft `0.1.0-draft`); operations marked planned there are not implemented.

## Run the tests

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

`tests/conftest.py` puts the in-repo `app` package on `sys.path`; no installable
package metadata is required in Phase 1.

## Run locally

```bash
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8787
```

`/health` and `/ready` are also served by the container built from
`Dockerfile`; compose.yaml publishes no host port.

## Scope guardrails

- No authentication is implemented in Phase 1; `/health` and `/ready` are
  private-network endpoints. Do not expose them publicly.
- The database probe imports `psycopg` or `psycopg2` lazily and only when
  `SUPNUM_DATABASE_URL` is configured; it is not exercised against a real
  database in this phase.
- No worker enrollment, job or admin endpoints exist yet — see the draft
  contract and `coordination/STATUS.md` for the recorded test evidence.
