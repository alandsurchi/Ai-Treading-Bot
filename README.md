# Apex AI Forex Trader

Monorepo for the AI forex trading platform.

## Structure
- backend/            FastAPI services and workers
- frontend_web/       Next.js web dashboard
- docker/             Dockerfiles
- docs/               Architecture and roadmap

## Environment
- .env.example
- backend/.env.example
- frontend_web/.env.example

## Local development

Backend (manual):
1. python -m venv .venv
2. .venv\Scripts\activate
3. pip install -r backend/requirements.txt
4. Copy backend/.env.example to backend/.env
5. cd backend
6. alembic upgrade head
7. uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

MetaTrader 5 setup (data ingestion):
1. Install the MetaTrader 5 terminal on Windows.
2. In backend/.env, set MT5_LOGIN, MT5_PASSWORD, MT5_SERVER (demo credentials).
3. If MT5 is not in the default location, set MT5_PATH to the terminal exe path.

MetaTrader 5 live execution:
1. Set EXECUTION_MODE=demo or live in backend/.env.
2. Ensure MT5 terminal is running and logged in to the chosen account.
3. Execution requests will be rejected if mode, spread, or slippage limits are exceeded.

Auth setup:
1. In backend/.env, set JWT_SECRET_KEY.
2. Create a user via POST /api/auth/register.
3. Request a token via POST /api/auth/token.

Frontend (manual):
1. cd frontend_web
2. npm install
3. Copy frontend_web/.env.example to frontend_web/.env.local
4. npm run dev
Frontend (manual):
1. cd frontend_web
2. npm install
3. Copy frontend_web/.env.example to frontend_web/.env.local and set `NEXT_PUBLIC_API_URL` to your backend URL (e.g. http://localhost:8000)
4. npm run dev

Docker (compose):

Minimal dashboard:
- The project includes a minimal dashboard page at `frontend_web/app/(dashboard)/overview` which fetches recent trades from the backend public endpoint `/api/public/trades`. Configure `NEXT_PUBLIC_API_URL` in the frontend env to point to the backend.
1. Copy .env.example to .env
2. Copy backend/.env.example to backend/.env
3. docker compose up --build

Celery tasks:
- Worker: celery -A app.core.celery_app worker --loglevel=info
- Beat: celery -A app.core.celery_app beat --loglevel=info

AI trading brain:
- The bot relies on a local Ollama instance running `qwen3:14b` for intelligent decision-making.
- Install Ollama, run `ollama run qwen3:14b`, and ensure it is available at `http://localhost:11434`.
- Configure `OLLAMA_URL` and `OLLAMA_MODEL` in `backend/.env`.
- Configure strategy settings in backend/.env (AUTO_TRADING_ENABLED, STRATEGY_SYMBOLS, STRATEGY_TIMEFRAMES).
- Strategy evaluations run every 5 minutes via Celery beat (task: strategy.evaluate_universe).
- Signals are persisted in the database and available at GET /api/signals/live.

Research and knowledge system:
- Upload documents to POST /api/knowledge/upload (PDF, DOCX, TXT, Markdown, images).
- Bulk ingest the knowledge folder with POST /api/knowledge/ingest-folder.
- Web research and GitHub ingestion require allowlists (RESEARCH_ALLOWLIST_DOMAINS, RESEARCH_ALLOWLIST_GITHUB).
- Reports are stored in backend/RESEARCH_REPORTS_DIR (default: research_reports/YYYYMMDD).
- Qdrant runs on http://localhost:6333 for vector search.

Backtesting:
- Run a backtest at POST /api/backtests/run (symbol, timeframe, limit).
- View runs in the dashboard Backtests page.

Dashboard auth:
- Visit /login, sign in with API credentials, and the token is stored locally.
