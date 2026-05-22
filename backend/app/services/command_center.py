from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.backtest_run import BacktestRun
from app.models.knowledge_document import KnowledgeDocument
from app.models.research_report import ResearchReport
from app.models.repo_ingestion import RepoIngestion
from app.models.signal import Signal
from app.models.trade import Trade
from app.models.research_action import ResearchAction
from app.models.learning_event import LearningEvent
from app.models.workflow_job import WorkflowJob
from app.core.config import settings
from app.knowledge_base.reports import render_report
from app.schemas.backtest import BacktestRequest, BacktestRunRead
from app.schemas.command_center import (
    ActivityItem,
    CommandResult,
    CommandStatusPayload,
)
from app.services.audit_log import write_audit_log
from app.services.backtesting import run_backtest
from app.services.knowledge import ingest_folder
from app.services.platform_preferences import (
    build_merged_settings,
    get_preferences_data,
    update_preferences_data,
)
from app.services.risk_state import get_risk_state, set_kill_switch
from app.services.workflows import (
    create_workflow_job,
    start_workflow_job,
    log_workflow_event,
    update_workflow_progress,
    complete_workflow_job,
    fail_workflow_job,
)
from app.ai_models.trading_brain import evaluate_universe


def _interpret_text(text: str) -> str:
    t = text.lower().strip()
    if any(k in t for k in ("stop all", "stop everything", "halt trading", "emergency stop")):
        return "stop_all"
    if "status" in t or "what are you doing" in t or "current mode" in t:
        return "status"
    if any(k in t for k in ("study", "ingest", "learn from files", "knowledge folder", "new files")):
        return "start_study"
    if "live" in t and "trad" in t:
        return "start_live_trading"
    if "demo" in t and "trad" in t:
        return "start_demo_trading"
    if "backtest" in t:
        return "run_backtest"
    return "unknown"


def _extract_symbol(text: str) -> str | None:
    m = re.search(
        r"\b(XAUUSD|EURUSD|GBPUSD|USDJPY|US30|NAS100|BTCUSD|[A-Z]{6})\b",
        text.upper(),
    )
    return m.group(1) if m else None


async def _broadcast_status(db: AsyncSession) -> None:
    try:
        from app.api.routes.ws import status_manager

        payload = await build_status_payload(db)
        await status_manager.broadcast({"type": "command_status", "data": payload.model_dump()})
    except Exception:
        pass


async def _broadcast_workflow_progress(
    db: AsyncSession,
    job_id: int,
    status: str,
    progress_percent: int,
    current_task: str = "",
) -> None:
    """Broadcast workflow progress to all connected WebSocket clients."""
    try:
        from app.api.routes.ws import status_manager

        payload = await build_status_payload(db)
        status_data = payload.model_dump()
        status_data.update({
            "workflow_job_id": job_id,
            "workflow_status": status,
            "workflow_progress": progress_percent,
            "workflow_current_task": current_task,
        })
        await status_manager.broadcast({"type": "workflow_progress", "data": status_data})
    except Exception:
        pass


async def build_status_payload(db: AsyncSession) -> CommandStatusPayload:
    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    risk = await get_risk_state(db)

    doc_count = (
        await db.execute(select(func.count()).select_from(KnowledgeDocument))
    ).scalar_one()
    repo_count = (
        await db.execute(select(func.count()).select_from(RepoIngestion))
    ).scalar_one()
    sig_count = (await db.execute(select(func.count()).select_from(Signal))).scalar_one()
    trade_count = (await db.execute(select(func.count()).select_from(Trade))).scalar_one()

    closed_stmt = select(func.count()).select_from(Trade).where(Trade.closed_at.isnot(None))
    closed_count = (await db.execute(closed_stmt)).scalar_one()

    wins_stmt = select(func.count()).select_from(Trade).where(
        Trade.closed_at.isnot(None), Trade.pnl > 0
    )
    wins = (await db.execute(wins_stmt)).scalar_one()
    win_rate = float(wins) / float(closed_count) if closed_count else 0.0

    strat_count = (
        await db.execute(
            select(func.count())
            .select_from(BacktestRun)
            .where(BacktestRun.status == "complete")
        )
    ).scalar_one()
    completed_backtests = int(strat_count or 0)
    strategies_available = max(1, completed_backtests + 1)

    balance = None
    equity = None
    try:
        from app.market_data.mt5_client import MT5Client

        client = MT5Client(cfg)
        client.connect()
        try:
            if client._mt5 is not None:
                info = client._mt5.account_info()
                if info is not None:
                    balance = float(info.balance)
                    equity = float(info.equity)
        finally:
            client.shutdown()
    except Exception:
        pass

    sel = prefs.get("selected_symbols")
    if not isinstance(sel, list):
        sel = []

    latest_workflow = (
        await db.execute(
            select(WorkflowJob).order_by(WorkflowJob.created_at.desc()).limit(1)
        )
    ).scalar_one_or_none()

    current_task = None
    if latest_workflow is not None and latest_workflow.status == "running":
        # Prefer the workflow's own current task field when available.
        current_task = getattr(latest_workflow, "current_task", None)
        if current_task is None:
            from app.models.workflow_log import WorkflowLog

            latest_log = (
                await db.execute(
                    select(WorkflowLog)
                    .where(WorkflowLog.job_id == latest_workflow.id)
                    .order_by(WorkflowLog.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            current_task = latest_log.message if latest_log else None

    return CommandStatusPayload(
        operational_mode=str(prefs.get("operational_mode", "idle")),
        account_type_preference=str(prefs.get("account_type_preference", "demo")),
        selected_symbols=[str(s).upper() for s in sel] if sel else _parse_symbols(cfg.strategy_symbols),
        knowledge_documents=int(doc_count or 0),
        github_repos_analyzed=int(repo_count or 0),
        strategies_available=strategies_available,
        backtests_completed=completed_backtests,
        signals_generated=int(sig_count or 0),
        trades_executed=int(trade_count or 0),
        closed_trades=int(closed_count or 0),
        win_rate=round(win_rate, 4),
        balance_estimate=balance,
        equity_estimate=equity,
        risk_kill_switch=bool(risk.kill_switch_enabled),
        execution_mode=cfg.execution_mode,
        auto_trading_enabled=bool(cfg.auto_trading_enabled),
        last_command=prefs.get("last_command_summary"),
        workflow_job_id=latest_workflow.id if latest_workflow else None,
        workflow_status=latest_workflow.status if latest_workflow else None,
        workflow_progress=int(latest_workflow.progress_percent or 0) if latest_workflow else 0,
        workflow_current_task=current_task,
    )


def _parse_symbols(s: str) -> list[str]:
    return [x.strip().upper() for x in s.split(",") if x.strip()]


def _write_learning_report(report: ResearchReport) -> str:
    date_folder = datetime.utcnow().strftime("%Y%m%d")
    reports_dir = Path(settings.research_reports_dir) / date_folder
    reports_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{report.report_type}_{report.id}.md"
    file_path = reports_dir / filename
    file_path.write_text(report.content, encoding="utf-8")
    return file_path.as_posix()


async def build_activity_feed(db: AsyncSession, limit: int = 40) -> list[ActivityItem]:
    items: list[ActivityItem] = []

    r_jobs = await db.execute(
        select(WorkflowJob).order_by(WorkflowJob.created_at.desc()).limit(8)
    )
    workflow_jobs = list(r_jobs.scalars())
    for job in workflow_jobs:
        subtitle = job.result_summary or job.error_message
        if subtitle is None and isinstance(job.parameters, dict):
            subtitle = str(job.parameters.get("folder") or job.parameters.get("symbol") or "") or None
        items.append(
            ActivityItem(
                id=f"workflow-job-{job.id}",
                kind="workflow",
                title=f"{job.workflow_type.replace('_', ' ').title()} · {job.status}",
                subtitle=subtitle,
                created_at=job.created_at.isoformat(),
            )
        )

    # Pull the latest workflow logs separately so the timeline surfaces real step-by-step events.
    log_rows = await db.execute(
        select(WorkflowJob.id).order_by(WorkflowJob.created_at.desc()).limit(1)
    )
    latest_job_id = log_rows.scalar_one_or_none()
    if latest_job_id is not None:
        from app.models.workflow_log import WorkflowLog

        latest_logs = await db.execute(
            select(WorkflowLog)
            .where(WorkflowLog.job_id == latest_job_id)
            .order_by(WorkflowLog.created_at.desc())
            .limit(10)
        )
        for log in latest_logs.scalars():
            items.append(
                ActivityItem(
                    id=f"workflow-log-{log.id}",
                    kind=f"workflow-{log.level}",
                    title=log.message,
                    subtitle=log.event_type,
                    created_at=log.created_at.isoformat(),
                )
            )

    reports_q = await db.execute(
        select(ResearchReport).order_by(ResearchReport.created_at.desc()).limit(8)
    )
    for report in reports_q.scalars():
        items.append(
            ActivityItem(
                id=f"report-{report.id}",
                kind="report",
                title=f"Report saved: {report.title}",
                subtitle=report.report_type,
                created_at=report.created_at.isoformat(),
            )
        )

    r_docs = await db.execute(
        select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).limit(12)
    )
    for d in r_docs.scalars():
        items.append(
            ActivityItem(
                id=f"doc-{d.id}",
                kind="document",
                title=f"Studied: {d.title[:80]}",
                subtitle=d.source_type,
                created_at=d.created_at.isoformat(),
            )
        )

    r_act = await db.execute(
        select(ResearchAction).order_by(ResearchAction.created_at.desc()).limit(12)
    )
    for a in r_act.scalars():
        items.append(
            ActivityItem(
                id=f"action-{a.id}",
                kind="research",
                title=f"Research: {a.action_type}",
                subtitle=a.target[:120],
                created_at=a.created_at.isoformat(),
            )
        )

    r_bt = await db.execute(
        select(BacktestRun).order_by(BacktestRun.started_at.desc()).limit(10)
    )
    for b in r_bt.scalars():
        items.append(
            ActivityItem(
                id=f"bt-{b.id}",
                kind="backtest",
                title=f"Backtest {b.symbol} {b.timeframe}",
                subtitle=b.status,
                created_at=b.started_at.isoformat(),
            )
        )

    r_tr = await db.execute(select(Trade).order_by(Trade.opened_at.desc()).limit(15))
    for t in r_tr.scalars():
        items.append(
            ActivityItem(
                id=f"trade-{t.id}",
                kind="trade",
                title=f"{t.symbol} {t.side.upper()}",
                subtitle=t.status,
                created_at=t.opened_at.isoformat(),
            )
        )

    r_le = await db.execute(
        select(LearningEvent).order_by(LearningEvent.created_at.desc()).limit(10)
    )
    for e in r_le.scalars():
        items.append(
            ActivityItem(
                id=f"learn-{e.id}",
                kind="learning",
                title=f"Learning: {e.event_type}",
                subtitle=str(e.payload)[:160],
                created_at=e.created_at.isoformat(),
            )
        )

    items.sort(key=lambda x: x.created_at, reverse=True)
    return items[:limit]


async def run_study_workflow(db: AsyncSession, folder: str | None = None) -> CommandResult:
    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    path = folder or cfg.knowledge_storage_dir

    # Create workflow job
    job = await create_workflow_job(
        db,
        "study",
        {"folder": path},
    )
    await start_workflow_job(db, job.id)
    await log_workflow_event(db, job.id, "start", f"Starting study workflow for folder: {path}")
    await _broadcast_workflow_progress(db, job.id, "running", 0, "Initializing...")

    try:
        # Scan folder for files
        await log_workflow_event(db, job.id, "folder_scan", f"Scanning folder: {path}")
        await _broadcast_workflow_progress(db, job.id, "running", 5, "Scanning knowledge folder...")
        
        from pathlib import Path
        base_path = Path(path)
        if not base_path.exists():
            raise ValueError(f"Folder does not exist: {path}")

        allowed = {".pdf", ".docx", ".txt", ".md", ".markdown", ".png", ".jpg", ".jpeg", ".webp"}
        files = [p for p in base_path.rglob("*") if p.is_file() and p.suffix.lower() in allowed]
        total_files = len(files)

        await log_workflow_event(
            db, job.id, "files_found",
            f"Found {total_files} files to process"
        )
        await _broadcast_workflow_progress(db, job.id, "running", 10, f"Processing {total_files} files...")

        # Process files with progress tracking
        ingested = 0
        skipped = 0
        for idx, file_path in enumerate(files):
            progress = 10 + int((idx / max(1, total_files)) * 80)
            await _broadcast_workflow_progress(
                db, job.id, "running", progress,
                f"Processing: {file_path.name}"
            )

            # Check if already ingested
            import hashlib
            payload = file_path.read_bytes()
            checksum = hashlib.sha256(payload).hexdigest()
            
            from app.services.knowledge import _find_document_by_checksum
            existing = await _find_document_by_checksum(db, checksum)
            if existing:
                skipped += 1
                await log_workflow_event(
                    db, job.id, "file_skipped",
                    f"Skipped (already ingested): {file_path.name}",
                    context={"file": file_path.name}
                )
                continue

            # Parse and ingest file
            from app.knowledge_base.ingestion import parse_file
            from app.schemas.knowledge import KnowledgeDocumentCreate
            
            try:
                parsed = parse_file(file_path)
                meta = parsed.meta
                meta.update({"file_name": file_path.name, "source_type": "command_center"})

                document_payload = KnowledgeDocumentCreate(
                    source_type="command_center",
                    title=parsed.title,
                    content=parsed.content,
                    summary=parsed.content[:400] if parsed.content else None,
                    file_path=str(file_path),
                    checksum=checksum,
                    tags=list(file_path.relative_to(base_path).parts[:-1]),
                    meta=meta,
                )
                
                from app.services.knowledge import create_document
                doc = await create_document(db, document_payload)
                ingested += 1

                await log_workflow_event(
                    db, job.id, "file_ingested",
                    f"Ingested: {file_path.name}",
                    context={"file": file_path.name, "doc_id": doc.id}
                )
            except Exception as e:
                await log_workflow_event(
                    db, job.id, "file_error",
                    f"Error processing {file_path.name}: {e}",
                    level="error",
                    context={"file": file_path.name, "error": str(e)}
                )

        summary = f"Ingested {ingested} documents, skipped {skipped}"

        report_body = render_report(
            title=f"Study Workflow Summary: {base_path.name}",
            sections=[
                ("Folder", str(base_path)),
                ("Files Found", str(total_files)),
                ("Ingested", str(ingested)),
                ("Skipped", str(skipped)),
            ],
        )
        report = ResearchReport(
            report_type="learning",
            title=f"Study Workflow Summary: {base_path.name}",
            summary=summary,
            content=report_body,
            meta={"folder": str(base_path), "ingested": ingested, "skipped": skipped},
        )
        db.add(report)
        await db.flush()
        report_path = _write_learning_report(report)
        report.meta = {**(report.meta or {}), "report_path": report_path}
        await db.commit()
        
        # Log completion
        await log_workflow_event(db, job.id, "complete", f"Study complete: {summary}")
        await update_workflow_progress(db, job.id, 100)
        await complete_workflow_job(db, job.id, summary)

        await update_preferences_data(
            db,
            {
                "operational_mode": "idle",
                "last_command_summary": f"Study complete: {summary}",
            },
        )
        await write_audit_log(db, event_type="command.study", message=summary)
        await _broadcast_status(db)

        return CommandResult(ok=True, message="Knowledge study completed.", detail={"ingested": ingested, "skipped": skipped})
    except Exception as exc:
        # Log failure
        await log_workflow_event(db, job.id, "error", f"Study failed: {exc}", level="error")
        await fail_workflow_job(db, job.id, str(exc))

        await update_preferences_data(
            db, {"operational_mode": "idle", "last_command_summary": f"Study failed: {exc}"}
        )
        await _broadcast_status(db)
        return CommandResult(ok=False, message=str(exc), detail=None)


async def run_demo_trading_workflow(db: AsyncSession) -> CommandResult:
    # Create workflow job
    job = await create_workflow_job(
        db,
        "demo_trading",
        {},
    )
    await start_workflow_job(db, job.id)
    await log_workflow_event(db, job.id, "start", "Starting demo trading workflow")
    await _broadcast_workflow_progress(db, job.id, "running", 0, "Initializing demo trading...")

    try:
        await update_preferences_data(
            db,
            {
                "operational_mode": "demo_trading",
                "account_type_preference": "demo",
                "execution_mode": "demo",
                "auto_trading_enabled": True,
                "last_command_summary": "Demo trading armed; evaluating universe…",
            },
        )
        await log_workflow_event(db, job.id, "universe_eval", "Beginning universe evaluation")
        await _broadcast_workflow_progress(db, job.id, "running", 25, "Evaluating symbols...")

        await write_audit_log(db, event_type="command.demo_trading", message="start")
        results = await evaluate_universe(db)

        await log_workflow_event(
            db,
            job.id,
            "universe_complete",
            f"Universe evaluation complete: {len(results)} evaluations",
        )
        await update_workflow_progress(db, job.id, 100)
        await complete_workflow_job(
            db,
            job.id,
            f"Demo trading cycle: {len(results)} symbol evaluations",
        )

        await update_preferences_data(
            db,
            {
                "operational_mode": "demo_trading",
                "last_command_summary": f"Demo cycle: {len(results)} symbol evaluations",
            },
        )
        await _broadcast_status(db)
        return CommandResult(
            ok=True,
            message="Demo trading cycle completed.",
            detail={"evaluations": results},
        )
    except Exception as exc:
        await log_workflow_event(db, job.id, "error", f"Demo trading failed: {exc}", level="error")
        await fail_workflow_job(db, job.id, str(exc))

        await update_preferences_data(
            db, {"operational_mode": "idle", "last_command_summary": f"Demo trading failed: {exc}"}
        )
        await _broadcast_status(db)
        return CommandResult(ok=False, message=str(exc))


async def run_live_trading_workflow(db: AsyncSession) -> CommandResult:
    risk = await get_risk_state(db)
    if risk.kill_switch_enabled:
        return CommandResult(ok=False, message="Kill switch is enabled; cannot start live trading.")

    # Create workflow job
    job = await create_workflow_job(
        db,
        "live_trading",
        {},
    )
    await start_workflow_job(db, job.id)
    await log_workflow_event(db, job.id, "start", "Starting live trading workflow")
    await _broadcast_workflow_progress(db, job.id, "running", 0, "Initializing live trading...")

    try:
        await update_preferences_data(
            db,
            {
                "operational_mode": "live_trading",
                "account_type_preference": "live",
                "execution_mode": "live",
                "auto_trading_enabled": True,
                "last_command_summary": "Live trading armed; evaluating universe…",
            },
        )
        await log_workflow_event(db, job.id, "universe_eval", "Beginning universe evaluation")
        await _broadcast_workflow_progress(db, job.id, "running", 25, "Evaluating symbols...")

        await write_audit_log(db, event_type="command.live_trading", message="start")
        results = await evaluate_universe(db)

        await log_workflow_event(
            db,
            job.id,
            "universe_complete",
            f"Universe evaluation complete: {len(results)} evaluations",
        )
        await update_workflow_progress(db, job.id, 100)
        await complete_workflow_job(
            db,
            job.id,
            f"Live trading cycle: {len(results)} symbol evaluations",
        )

        await update_preferences_data(
            db,
            {
                "operational_mode": "live_trading",
                "last_command_summary": f"Live cycle: {len(results)} symbol evaluations",
            },
        )
        await _broadcast_status(db)
        return CommandResult(
            ok=True,
            message="Live trading cycle completed.",
            detail={"evaluations": results},
        )
    except Exception as exc:
        await log_workflow_event(db, job.id, "error", f"Live trading failed: {exc}", level="error")
        await fail_workflow_job(db, job.id, str(exc))

        await update_preferences_data(
            db, {"operational_mode": "idle", "last_command_summary": f"Live trading failed: {exc}"}
        )
        await _broadcast_status(db)
        return CommandResult(ok=False, message=str(exc))


async def run_backtest_workflow(
    db: AsyncSession, symbol: str, timeframe: str = "H1"
) -> CommandResult:
    # Create workflow job
    job = await create_workflow_job(
        db,
        "backtest",
        {"symbol": symbol, "timeframe": timeframe},
    )
    await start_workflow_job(db, job.id)
    await log_workflow_event(db, job.id, "start", f"Starting backtest for {symbol} {timeframe}")
    await _broadcast_workflow_progress(db, job.id, "running", 0, f"Preparing backtest {symbol}...")

    try:
        await update_preferences_data(
            db,
            {
                "operational_mode": "backtesting",
                "last_command_summary": f"Running backtest {symbol} {timeframe}",
            },
        )
        await _broadcast_workflow_progress(db, job.id, "running", 10, f"Testing {symbol} on {timeframe}...")

        # Progress callback to record and broadcast backtest progress
        async def _bt_progress(event_type: str, percent: int, message: str) -> None:
            try:
                await log_workflow_event(db, job.id, event_type, message)
            except Exception:
                pass
            try:
                await update_workflow_progress(db, job.id, percent)
            except Exception:
                pass
            try:
                await _broadcast_workflow_progress(db, job.id, "running", percent, message)
            except Exception:
                pass

        run = await run_backtest(db, BacktestRequest(symbol=symbol, timeframe=timeframe), progress_cb=_bt_progress)

        await log_workflow_event(
            db,
            job.id,
            "backtest_complete",
            f"Backtest complete: {run.symbol} {run.timeframe} - Status: {run.status}",
        )
        await update_workflow_progress(db, job.id, 100)
        await complete_workflow_job(
            db,
            job.id,
            f"Backtest #{run.id} {symbol} {timeframe} complete - Status: {run.status}",
        )

        await update_preferences_data(
            db,
            {
                "operational_mode": "idle",
                "last_command_summary": f"Backtest done #{run.id} {symbol}",
            },
        )
        await write_audit_log(
            db, event_type="command.backtest", message=f"{symbol} {timeframe} run {run.id}"
        )
        await _broadcast_status(db)
        return CommandResult(ok=True, message="Backtest finished.", detail={"run": BacktestRunRead.model_validate(run).model_dump()})
    except Exception as exc:
        await log_workflow_event(db, job.id, "error", f"Backtest failed: {exc}", level="error")
        await fail_workflow_job(db, job.id, str(exc))

        await update_preferences_data(
            db, {"operational_mode": "idle", "last_command_summary": f"Backtest failed: {exc}"}
        )
        await _broadcast_status(db)
        return CommandResult(ok=False, message=str(exc))


async def run_stop_workflow(db: AsyncSession) -> CommandResult:
    await set_kill_switch(db, True)
    await update_preferences_data(
        db,
        {
            "operational_mode": "idle",
            "auto_trading_enabled": False,
            "last_command_summary": "Stop all: kill switch ON, auto-trading OFF",
        },
    )
    await write_audit_log(db, event_type="command.stop", message="stop_all")
    await _broadcast_status(db)
    return CommandResult(ok=True, message="Trading stopped. Kill switch enabled.")


async def handle_quick_action(db: AsyncSession, action: str) -> CommandResult:
    if action == "refresh_status":
        await _broadcast_status(db)
        return CommandResult(ok=True, message="Status refreshed.")
    if action == "start_study":
        await update_preferences_data(
            db, {"operational_mode": "studying", "last_command_summary": "Studying knowledge… (Background task started)"}
        )
        await _broadcast_status(db)
        from app.scheduler.tasks import workflow_study_task
        workflow_study_task.delay()
        return CommandResult(ok=True, message="Study workflow started in background.")
    if action == "start_demo_trading":
        from app.scheduler.tasks import workflow_demo_trading_task
        workflow_demo_trading_task.delay()
        return CommandResult(ok=True, message="Demo trading cycle started in background.")
    if action == "start_live_trading":
        from app.scheduler.tasks import workflow_live_trading_task
        workflow_live_trading_task.delay()
        return CommandResult(ok=True, message="Live trading cycle started in background.")
    if action == "run_backtest":
        prefs = await get_preferences_data(db)
        cfg = build_merged_settings(prefs)
        syms = prefs.get("selected_symbols")
        sym = syms[0] if isinstance(syms, list) and syms else _parse_symbols(cfg.strategy_symbols)[0]
        from app.scheduler.tasks import workflow_run_backtest_task
        workflow_run_backtest_task.delay(sym, "H1")
        return CommandResult(ok=True, message=f"Backtest for {sym} started in background.")
    if action == "stop_all":
        return await run_stop_workflow(db)
    return CommandResult(ok=False, message="Unknown action")


async def handle_chat_command(db: AsyncSession, text: str) -> CommandResult:
    intent = _interpret_text(text)
    if intent == "unknown":
        return CommandResult(
            ok=False,
            message="I did not understand. Try: start demo trading, study knowledge, run backtest on XAUUSD, stop all, status.",
        )
    if intent == "status":
        st = await build_status_payload(db)
        return CommandResult(ok=True, message="Current status.", detail=st.model_dump())
    if intent == "stop_all":
        return await run_stop_workflow(db)
    if intent == "start_study":
        await update_preferences_data(
            db, {"operational_mode": "studying", "last_command_summary": "Studying… (Background task started)"}
        )
        await _broadcast_status(db)
        from app.scheduler.tasks import workflow_study_task
        workflow_study_task.delay()
        return CommandResult(ok=True, message="Study workflow started in background.")
    if intent == "start_demo_trading":
        from app.scheduler.tasks import workflow_demo_trading_task
        workflow_demo_trading_task.delay()
        return CommandResult(ok=True, message="Demo trading cycle started in background.")
    if intent == "start_live_trading":
        from app.scheduler.tasks import workflow_live_trading_task
        workflow_live_trading_task.delay()
        return CommandResult(ok=True, message="Live trading cycle started in background.")
    if intent == "run_backtest":
        sym = _extract_symbol(text) or "XAUUSD"
        from app.scheduler.tasks import workflow_run_backtest_task
        workflow_run_backtest_task.delay(sym, "H1")
        return CommandResult(ok=True, message=f"Backtest for {sym} started in background.")
    return CommandResult(ok=False, message="Unhandled intent")
