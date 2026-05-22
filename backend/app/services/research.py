from __future__ import annotations

from datetime import datetime
import hashlib
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.knowledge_base.repository import (
    clone_repo,
    infer_repo_tags,
    normalize_repo_slug,
    repo_folder_name,
    sanitize_title,
    scan_repo,
)
from app.knowledge_base.reports import render_report
from app.knowledge_base.vision import analyze_chart_text
from app.models.learning_event import LearningEvent
from app.models.knowledge_document import KnowledgeDocument
from app.models.repo_ingestion import RepoIngestion
from app.models.research_action import ResearchAction
from app.models.research_report import ResearchReport
from app.schemas.knowledge import KnowledgeDocumentCreate
from app.schemas.research import DemoEvaluationCreate, StrategySuggestion
from app.services.audit_log import write_audit_log
from app.services.knowledge import create_document


def _write_report_file(report: ResearchReport) -> str:
    date_folder = datetime.utcnow().strftime("%Y%m%d")
    reports_dir = Path(settings.research_reports_dir) / date_folder
    reports_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{report.report_type}_{report.id}.md"
    file_path = reports_dir / filename
    file_path.write_text(report.content, encoding="utf-8")
    return file_path.as_posix()


def _split_csv(value: str) -> list[str]:
    return [item.strip().lower() for item in value.split(",") if item.strip()]


def _domain_allowed(url: str) -> bool:
    allowed = _split_csv(settings.research_allowlist_domains)
    if not allowed:
        return False
    host = urlparse(url).netloc.lower()
    return any(host == item or host.endswith(f".{item}") for item in allowed)


def _repo_allowed(repo_url: str) -> bool:
    allowed = _split_csv(settings.research_allowlist_github)
    if not allowed:
        return False
    slug = normalize_repo_slug(repo_url).lower()
    return any(slug == item or repo_url.lower().endswith(item) for item in allowed)


async def create_research_action(
    db: AsyncSession,
    action_type: str,
    target: str,
    status: str,
    message: str | None = None,
    meta: dict | None = None,
) -> ResearchAction:
    action = ResearchAction(
        action_type=action_type,
        target=target,
        status=status,
        message=message,
        meta=meta or {},
    )
    db.add(action)
    await db.commit()
    await db.refresh(action)
    return action


async def update_research_action(
    db: AsyncSession,
    action: ResearchAction,
    status: str,
    message: str | None = None,
    meta: dict | None = None,
) -> ResearchAction:
    action.status = status
    if message is not None:
        action.message = message
    if meta:
        action.meta.update(meta)
    await db.commit()
    await db.refresh(action)
    return action


def _extract_text_from_html(html: str) -> tuple[str, str, list[str]]:
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.string.strip() if soup.title and soup.title.string else "Web Research"
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    summary = "\n".join(paragraphs[:3]).strip() if paragraphs else ""
    text = "\n".join(paragraphs).strip()
    return title, summary, paragraphs


async def ingest_web_resource(
    db: AsyncSession,
    url: str,
    tags: list[str],
    notes: str | None,
    approved: bool = False,
    action: ResearchAction | None = None,
) -> ResearchAction:
    if not _domain_allowed(url):
        raise ValueError("URL domain not in allowlist")

    if settings.research_require_approval and not approved:
        return await create_research_action(
            db,
            action_type="web.research",
            target=url,
            status="pending",
            message="Awaiting approval",
            meta={"tags": tags, "notes": notes},
        )

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            url, headers={"User-Agent": settings.research_user_agent}
        )
        response.raise_for_status()

    title, summary, paragraphs = _extract_text_from_html(response.text)
    content = "\n".join(paragraphs).strip()
    checksum = hashlib.sha256(content.encode("utf-8")).hexdigest()
    existing = await _find_document_by_checksum(db, checksum)
    if existing:
        return await create_research_action(
            db,
            action_type="web.research",
            target=url,
            status="skipped",
            message="Duplicate content detected",
            meta={"document_id": existing.id},
        )
    document = await create_document(
        db,
        KnowledgeDocumentCreate(
            source_type="web",
            title=title,
            content=content,
            summary=summary,
            tags=tags,
            checksum=checksum,
            meta={"source_url": url, "notes": notes},
        ),
    )

    report_body = render_report(
        title=f"Web Research: {title}",
        sections=[
            ("Source", url),
            ("Summary", summary or "No summary extracted."),
            ("Key Notes", notes or "None"),
        ],
    )
    report = ResearchReport(
        report_type="web",
        title=f"Web Research: {title}",
        summary=summary or None,
        content=report_body,
        meta={"document_id": document.id, "source_url": url},
    )
    db.add(report)
    await db.flush()
    report_path = _write_report_file(report)
    report.meta = {**(report.meta or {}), "report_path": report_path}
    await db.commit()

    await write_audit_log(
        db,
        event_type="research.web",
        message=f"Web research ingested: {url}",
    )

    if action:
        return await update_research_action(
            db,
            action,
            status="complete",
            message="Ingestion complete",
            meta={"report_id": report.id, "document_id": document.id},
        )

    return await create_research_action(
        db,
        action_type="web.research",
        target=url,
        status="complete",
        message="Ingestion complete",
        meta={"report_id": report.id, "document_id": document.id},
    )


async def ingest_repo(
    db: AsyncSession,
    repo_url: str,
    tags: list[str],
    purpose_tag: str | None,
    approved: bool = False,
    action: ResearchAction | None = None,
) -> RepoIngestion:
    if not _repo_allowed(repo_url):
        raise ValueError("Repository not in allowlist")

    if settings.research_require_approval and not approved:
        action = await create_research_action(
            db,
            action_type="repo.ingest",
            target=repo_url,
            status="pending",
            message="Awaiting approval",
            meta={"tags": tags, "purpose_tag": purpose_tag},
        )
        repo_record = RepoIngestion(
            repo_url=repo_url,
            local_path=None,
            status="pending",
            summary=None,
            purpose_tag=purpose_tag,
            meta={"action_id": action.id},
        )
        db.add(repo_record)
        await db.commit()
        await db.refresh(repo_record)
        return repo_record

    slug = normalize_repo_slug(repo_url)
    repo_dir = Path(settings.research_workspace_dir) / repo_folder_name(slug)
    clone_repo(repo_url, repo_dir)
    scan = scan_repo(repo_dir)
    readme = scan.get("readme", "")
    docs = scan.get("docs", "")
    summary = readme[:600] if readme else "Repository cloned for analysis."

    inferred_tags = infer_repo_tags(readme)
    merged_tags = sorted({*tags, *inferred_tags})

    combined_content = "\n\n".join([part for part in [readme, docs] if part]).strip()
    checksum = hashlib.sha256((combined_content or slug).encode("utf-8")).hexdigest()
    existing = await _find_document_by_checksum(db, checksum)
    document = existing or await create_document(
        db,
        KnowledgeDocumentCreate(
            source_type="github",
            title=sanitize_title(readme.splitlines()[0] if readme else slug),
            content=combined_content or slug,
            summary=summary,
            checksum=checksum,
            tags=merged_tags,
            meta={
                "repo_url": repo_url,
                "file_count": scan.get("file_count"),
                "language_counts": scan.get("language_counts"),
            },
        ),
    )

    report_body = render_report(
        title=f"GitHub Research: {slug}",
        sections=[
            ("Repository", repo_url),
            ("Summary", summary),
            ("Tags", ", ".join(merged_tags) or "None"),
            ("Files", str(scan.get("file_count"))),
        ],
    )
    report = ResearchReport(
        report_type="github",
        title=f"GitHub Research: {slug}",
        summary=summary,
        content=report_body,
        meta={"document_id": document.id, "repo_url": repo_url},
    )
    db.add(report)
    await db.flush()
    report_path = _write_report_file(report)
    report.meta = {**(report.meta or {}), "report_path": report_path}

    if action is None:
        result = await db.execute(
            select(RepoIngestion)
            .where(RepoIngestion.repo_url == repo_url)
            .order_by(RepoIngestion.created_at.desc())
            .limit(1)
        )
        action_target = result.scalar_one_or_none()
    else:
        action_target = None

    repo_record = action_target or RepoIngestion(
        repo_url=repo_url,
        local_path=str(repo_dir),
        status="complete",
        summary=summary,
        purpose_tag=purpose_tag,
        meta={"tags": merged_tags, "document_id": document.id},
    )
    repo_record.local_path = str(repo_dir)
    repo_record.status = "complete"
    repo_record.summary = summary
    repo_record.purpose_tag = purpose_tag
    repo_record.meta = {"tags": merged_tags, "document_id": document.id}
    db.add(repo_record)
    await db.commit()
    await db.refresh(repo_record)

    await write_audit_log(
        db,
        event_type="research.repo",
        message=f"Repo ingested: {repo_url}",
    )

    if action:
        await update_research_action(
            db,
            action,
            status="complete",
            message="Repository ingested",
            meta={"repo_id": repo_record.id, "report_id": report.id},
        )
    else:
        await create_research_action(
            db,
            action_type="repo.ingest",
            target=repo_url,
            status="complete",
            message="Repository ingested",
            meta={"repo_id": repo_record.id, "report_id": report.id},
        )

    return repo_record


async def list_reports(db: AsyncSession, limit: int = 50) -> list[ResearchReport]:
    result = await db.execute(
        select(ResearchReport).order_by(ResearchReport.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def list_repo_ingestions(
    db: AsyncSession, limit: int = 50
) -> list[RepoIngestion]:
    result = await db.execute(
        select(RepoIngestion).order_by(RepoIngestion.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def list_actions(db: AsyncSession, limit: int = 50) -> list[ResearchAction]:
    result = await db.execute(
        select(ResearchAction).order_by(ResearchAction.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def approve_action(db: AsyncSession, action_id: int) -> ResearchAction:
    result = await db.execute(
        select(ResearchAction).where(ResearchAction.id == action_id)
    )
    action = result.scalar_one_or_none()
    if action is None:
        raise ValueError("Action not found")

    if action.status != "pending":
        return action

    if action.action_type == "web.research":
        await update_research_action(db, action, status="approved")
        await ingest_web_resource(
            db,
            url=action.target,
            tags=action.meta.get("tags", []),
            notes=action.meta.get("notes"),
            approved=True,
            action=action,
        )
        return action

    if action.action_type == "repo.ingest":
        await update_research_action(db, action, status="approved")
        await ingest_repo(
            db,
            repo_url=action.target,
            tags=action.meta.get("tags", []),
            purpose_tag=action.meta.get("purpose_tag"),
            approved=True,
            action=action,
        )
        return action

    return await update_research_action(db, action, status="skipped")


async def record_demo_evaluation(
    db: AsyncSession, payload: DemoEvaluationCreate
) -> LearningEvent:
    event = LearningEvent(
        event_type="demo_evaluation",
        payload={
            "trade_id": payload.trade_id,
            "signal_id": payload.signal_id,
            "expected_bias": payload.expected_bias,
            "actual_outcome": payload.actual_outcome,
            "pnl": payload.pnl,
            "notes": payload.notes,
            "context": payload.context,
        },
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    report_body = render_report(
        title=f"Demo Trade Evaluation {event.id}",
        sections=[
            ("Trade", f"trade_id={payload.trade_id}"),
            ("Signal", f"signal_id={payload.signal_id or 'n/a'}"),
            ("Expected", payload.expected_bias),
            ("Outcome", payload.actual_outcome),
            ("PnL", str(payload.pnl) if payload.pnl is not None else "n/a"),
            ("Notes", payload.notes or "None"),
        ],
    )
    report = ResearchReport(
        report_type="learning",
        title=f"Demo Trade Evaluation {event.id}",
        summary=f"Outcome: {payload.actual_outcome}",
        content=report_body,
        meta={"learning_event_id": event.id, "trade_id": payload.trade_id},
    )
    db.add(report)
    await db.flush()
    report_path = _write_report_file(report)
    report.meta = {**(report.meta or {}), "report_path": report_path}
    await db.commit()

    return event


async def build_strategy_suggestions(db: AsyncSession) -> list[StrategySuggestion]:
    result = await db.execute(
        select(LearningEvent)
        .where(LearningEvent.event_type == "demo_evaluation")
        .order_by(LearningEvent.created_at.desc())
        .limit(200)
    )
    events = result.scalars().all()

    if not events:
        return [
            StrategySuggestion(
                title="Collect demo outcomes",
                recommendation="Record at least 30 demo evaluations before tuning.",
                confidence=40,
                rationale="Not enough demo data yet to recommend changes.",
            )
        ]

    wins = 0
    losses = 0
    pnl_total = 0.0
    pnl_count = 0
    for event in events:
        outcome = (event.payload or {}).get("actual_outcome", "").lower()
        if "win" in outcome or "tp" in outcome:
            wins += 1
        elif "loss" in outcome or "sl" in outcome:
            losses += 1
        pnl = (event.payload or {}).get("pnl")
        if pnl is not None:
            pnl_total += float(pnl)
            pnl_count += 1

    total = max(1, wins + losses)
    win_rate = wins / total
    avg_pnl = pnl_total / max(1, pnl_count)

    suggestions: list[StrategySuggestion] = []
    if win_rate < 0.5:
        suggestions.append(
            StrategySuggestion(
                title="Raise confidence threshold",
                recommendation="Increase STRATEGY_MIN_CONFIDENCE by 5-10 points.",
                confidence=70,
                rationale=f"Win rate {win_rate:.0%} suggests low quality entries.",
            )
        )
    if avg_pnl < 0:
        suggestions.append(
            StrategySuggestion(
                title="Tighten risk filters",
                recommendation="Reduce STRATEGY_DEFAULT_QUANTITY or tighten SL.",
                confidence=65,
                rationale="Negative average pnl in demo evaluations.",
            )
        )
    if win_rate >= 0.6 and avg_pnl > 0:
        suggestions.append(
            StrategySuggestion(
                title="Scale winning setups",
                recommendation="Expand symbol list or add another timeframe.",
                confidence=75,
                rationale="Healthy demo performance supports broader coverage.",
            )
        )

    return suggestions or [
        StrategySuggestion(
            title="Hold configuration",
            recommendation="Maintain current settings while collecting more data.",
            confidence=55,
            rationale="Mixed results across demo evaluations.",
        )
    ]


async def compute_demo_stats(db: AsyncSession, limit: int = 200) -> dict:
    result = await db.execute(
        select(LearningEvent)
        .where(LearningEvent.event_type == "demo_evaluation")
        .order_by(LearningEvent.created_at.desc())
        .limit(limit)
    )
    events = result.scalars().all()
    if not events:
        return {"count": 0, "win_rate": 0.0, "avg_pnl": 0.0}

    wins = 0
    losses = 0
    pnl_total = 0.0
    pnl_count = 0
    for event in events:
        outcome = (event.payload or {}).get("actual_outcome", "").lower()
        if "win" in outcome or "tp" in outcome:
            wins += 1
        elif "loss" in outcome or "sl" in outcome:
            losses += 1
        pnl = (event.payload or {}).get("pnl")
        if pnl is not None:
            pnl_total += float(pnl)
            pnl_count += 1

    total = max(1, wins + losses)
    return {
        "count": wins + losses,
        "win_rate": wins / total,
        "avg_pnl": pnl_total / max(1, pnl_count),
    }


def analyze_chart_text_to_report(text: str) -> dict:
    return analyze_chart_text(text)


async def _find_document_by_checksum(
    db: AsyncSession, checksum: str
) -> KnowledgeDocument | None:
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.checksum == checksum)
    )
    return result.scalar_one_or_none()
