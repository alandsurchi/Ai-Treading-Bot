from __future__ import annotations

import asyncio
from celery import shared_task

from app.core.config import settings


@shared_task(name="learning.scan_and_learn")
def scan_and_learn() -> dict:
    """Celery task entrypoint to run the learning engine.

    This task runs the async learning engine which ingests new files
    from the `knowledge` folder and creates/updates skills.
    """
    try:
        import asyncio
        from app.learning.skill_learning import run_learning_pass

        asyncio.run(run_learning_pass())
        return {"status": "ok"}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}
from datetime import datetime, timedelta, timezone

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.market_data.ingestion import fetch_historical_candles
from app.market_data.constants import normalize_timeframe
from app.services.market_data import upsert_candles
from app.ai_models.trading_brain import evaluate_universe
from app.services.research import ingest_repo, ingest_web_resource
from app.core.config import settings


@celery_app.task(name="market_data.sync_historical")
def sync_historical(symbol: str, timeframe: str, days: int = 7) -> dict:
    timeframe = normalize_timeframe(timeframe)
    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(days=days)

    async def _run() -> int:
        candles = await fetch_historical_candles(
            symbol=symbol,
            timeframe=timeframe,
            start_time=start_time,
            end_time=end_time,
        )
        async with SessionLocal() as session:
            return await upsert_candles(session, candles)

    upserted = _run_sync(_run)
    return {"symbol": symbol, "timeframe": timeframe, "upserted": upserted}


@celery_app.task(name="strategy.evaluate_universe")
def evaluate_strategy_universe() -> dict:
    async def _run() -> list[dict]:
        async with SessionLocal() as session:
            return await evaluate_universe(session)

    results = _run_sync(_run)
    return {"evaluated": len(results), "results": results}


def _run_sync(coro):
    import asyncio

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        return asyncio.run_coroutine_threadsafe(coro(), loop).result()

    return asyncio.run(coro())


@celery_app.task(name="learning.process_closed_trades")
def process_closed_trades(batch: int = 50) -> dict:
    """Process recently closed trades and generate reflections."""
    async def _run():
        from sqlalchemy import select
        from app.models.trade import Trade
        from app.models.trade_reflection import TradeReflection
        from app.services.trade_reflection_service import reflect_on_trade

        async with SessionLocal() as session:
            stmt = (
                select(Trade)
                .where(Trade.closed_at.isnot(None))
                .order_by(Trade.closed_at.desc())
                .limit(batch)
            )
            result = await session.execute(stmt)
            trades = result.scalars().all()
            reflections = []
            for t in trades:
                # naive check: skip if reflection exists
                exists = await session.execute(select(TradeReflection).where(TradeReflection.trade_id == t.id))
                if exists.scalar_one_or_none():
                    continue
                reflections.append(await reflect_on_trade(session, t))
            return [r.id for r in reflections]

    done = _run_sync(_run)
    return {"processed_reflections": len(done), "ids": done}


@celery_app.task(name="learning.generate_daily_summary")
def generate_daily_summary_task() -> dict:
    from app.services.learning_brain import generate_daily_summary

    async def _run():
        async with SessionLocal() as session:
            return await generate_daily_summary(session)

    summary = _run_sync(_run)
    return {"status": "ok", "summary": summary}


@celery_app.task(name="learning.evolve_skills")
def evolve_skills_task() -> dict:
    from app.services.skill_evolution_service import evolve_skills

    async def _run():
        async with SessionLocal() as session:
            return await evolve_skills(session)

    result = _run_sync(_run)
    return {"result": result}


@celery_app.task(name="research.ingest_allowlisted_repos")
def ingest_allowlisted_repos() -> dict:
    repos = [item.strip() for item in settings.research_allowlist_github.split(",") if item.strip()]

    async def _run() -> list[str]:
        async with SessionLocal() as session:
            ingested: list[str] = []
            for repo in repos:
                try:
                    await ingest_repo(session, repo_url=f"https://github.com/{repo}", tags=[], purpose_tag=None, approved=True)
                    ingested.append(repo)
                except Exception:
                    continue
            return ingested

    done = _run_sync(_run)
    return {"ingested": done}


@celery_app.task(name="research.ingest_allowlisted_web")
def ingest_allowlisted_web() -> dict:
    domains = [item.strip() for item in settings.research_allowlist_domains.split(",") if item.strip()]
    urls = [f"https://{domain}" for domain in domains]

    async def _run() -> list[str]:
        async with SessionLocal() as session:
            ingested: list[str] = []
            for url in urls:
                try:
                    await ingest_web_resource(session, url=url, tags=["seed"], notes="auto-seed", approved=True)
                    ingested.append(url)
                except Exception:
                    continue
            return ingested

    done = _run_sync(_run)
    return {"ingested": done}

@celery_app.task(name="workflow.study")
def workflow_study_task(folder: str | None = None):
    from app.services.command_center import run_study_workflow
    async def _run():
        async with SessionLocal() as session:
            await run_study_workflow(session, folder)
    _run_sync(_run)
    return {"status": "started"}

@celery_app.task(name="workflow.demo_trading")
def workflow_demo_trading_task():
    from app.services.command_center import run_demo_trading_workflow
    async def _run():
        async with SessionLocal() as session:
            await run_demo_trading_workflow(session)
    _run_sync(_run)
    return {"status": "started"}

@celery_app.task(name="workflow.live_trading")
def workflow_live_trading_task():
    from app.services.command_center import run_live_trading_workflow
    async def _run():
        async with SessionLocal() as session:
            await run_live_trading_workflow(session)
    _run_sync(_run)
    return {"status": "started"}

@celery_app.task(name="workflow.run_backtest")
def workflow_run_backtest_task(symbol: str, timeframe: str = "H1"):
    from app.services.command_center import run_backtest_workflow
    async def _run():
        async with SessionLocal() as session:
            await run_backtest_workflow(session, symbol, timeframe)
    _run_sync(_run)
    return {"status": "started"}

@celery_app.task(name="execution.sync_positions")
def sync_positions_task():
    from app.services.execution import sync_positions
    async def _run():
        async with SessionLocal() as session:
            await sync_positions(session)
    _run_sync(_run)
    return {"status": "completed"}
