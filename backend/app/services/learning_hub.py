from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge_document import KnowledgeDocument
from app.models.learning_event import LearningEvent
from app.models.research_report import ResearchReport
from app.models.repo_ingestion import RepoIngestion
from app.services.research import build_strategy_suggestions


async def learning_feed(
    db: AsyncSession,
    *,
    search: str | None = None,
    limit_docs: int = 30,
    limit_reports: int = 40,
    limit_events: int = 40,
) -> dict:
    docs_q = select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).limit(limit_docs)
    reports_q = select(ResearchReport).order_by(ResearchReport.created_at.desc()).limit(limit_reports)
    repos_q = select(RepoIngestion).order_by(RepoIngestion.created_at.desc()).limit(20)
    events_q = select(LearningEvent).order_by(LearningEvent.created_at.desc()).limit(limit_events)

    docs = list((await db.execute(docs_q)).scalars())
    reports = list((await db.execute(reports_q)).scalars())
    repos = list((await db.execute(repos_q)).scalars())
    events = list((await db.execute(events_q)).scalars())
    suggestions = await build_strategy_suggestions(db)

    if search:
        s = search.lower()
        docs = [d for d in docs if s in (d.title or "").lower() or s in (d.summary or "").lower()]
        reports = [r for r in reports if s in (r.title or "").lower() or s in (r.summary or "").lower()]
        events = [e for e in events if s in str(e.payload).lower() or s in e.event_type.lower()]

    return {
        "documents": [
            {
                "id": d.id,
                "title": d.title,
                "summary": d.summary,
                "source_type": d.source_type,
                "created_at": d.created_at.isoformat(),
            }
            for d in docs
        ],
        "reports": [
            {
                "id": r.id,
                "report_type": r.report_type,
                "title": r.title,
                "summary": r.summary,
                "created_at": r.created_at.isoformat(),
                "content": r.content,
            }
            for r in reports
        ],
        "repos": [
            {
                "id": x.id,
                "repo_url": x.repo_url,
                "summary": x.summary,
                "status": x.status,
                "created_at": x.created_at.isoformat(),
            }
            for x in repos
        ],
        "learning_events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "payload": e.payload,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ],
        "strategy_suggestions": [s.model_dump() for s in suggestions],
    }
