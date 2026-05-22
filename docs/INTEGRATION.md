# Integration and Deployment Notes

This file documents steps to run integration tasks locally or in CI.

## Alembic migrations

From the `backend` folder, run:

```bash
python -m pip install -r requirements.txt
alembic upgrade head
```

Ensure your `DATABASE_URL` env var points to the target database.

## Running MT5 integration tests

Set `RUN_MT5_TESTS=1` and ensure MetaTrader5 is installed and accessible to the runtime.

```bash
export RUN_MT5_TESTS=1
cd backend
pytest -q test_integration_mt5.py
```

## CI

- Install dependencies in a virtualenv
- Run unit tests (`pytest -q`)
- Optionally run integration tests in a dedicated job with access to MT5 or a sandbox

## Notes

- Alembic `upgrade head` must be executed in deployment/staging environments with proper DB backups.
- Ollama must be running locally for LLM-dependent integration tests and features. Configure `OLLAMA_URL` in `.env`.
