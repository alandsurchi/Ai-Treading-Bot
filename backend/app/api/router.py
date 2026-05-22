from fastapi import APIRouter

from .routes import (
	accounts,
	auth,
	audit_logs,
	backtests,
	command_center,
	execution,
	health,
	ingestion,
	knowledge,
		skills,
	learning_hub,
	market_data,
	research,
	risk,
	settings,
	signals,
	trades,
	ws,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(accounts.router, tags=["accounts"])
api_router.include_router(market_data.router, tags=["market-data"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(trades.router, tags=["trades"])
api_router.include_router(ingestion.router, tags=["ingestion"])
api_router.include_router(ws.router)
api_router.include_router(execution.router, tags=["execution"])
api_router.include_router(risk.router, tags=["risk"])
api_router.include_router(signals.router, tags=["signals"])
api_router.include_router(audit_logs.router, tags=["audit-logs"])
api_router.include_router(settings.router, tags=["settings"])
api_router.include_router(backtests.router, tags=["backtests"])
api_router.include_router(knowledge.router, tags=["knowledge"])
api_router.include_router(skills.router, tags=["skills"])
api_router.include_router(research.router, tags=["research"])
api_router.include_router(command_center.router, tags=["command-center"])
api_router.include_router(learning_hub.router, tags=["learning-hub"])
api_router.include_router(__import__(".routes.public", fromlist=["router"]).router, tags=["public"])
