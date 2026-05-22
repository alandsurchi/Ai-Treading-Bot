from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.research import (
    DemoEvaluationCreate,
    GitHubIngestRequest,
    RepoIngestionRead,
    ResearchActionRead,
    ResearchReportRead,
    StrategySuggestion,
    WebResearchRequest,
)
from app.services.research import (
    approve_action,
    build_strategy_suggestions,
    ingest_repo,
    ingest_web_resource,
    list_actions,
    list_repo_ingestions,
    list_reports,
    record_demo_evaluation,
)

router = APIRouter(prefix="/research", dependencies=[Depends(require_roles("admin", "trader", "analyst"))])


@router.post("/web", response_model=ResearchActionRead)
async def start_web_research(
    payload: WebResearchRequest, db: AsyncSession = Depends(get_db)
) -> ResearchActionRead:
    try:
        return await ingest_web_resource(
            db, payload.url, payload.tags, payload.notes
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/github", response_model=RepoIngestionRead)
async def start_repo_research(
    payload: GitHubIngestRequest, db: AsyncSession = Depends(get_db)
) -> RepoIngestionRead:
    try:
        return await ingest_repo(
            db,
            repo_url=payload.repo_url,
            tags=payload.tags,
            purpose_tag=payload.purpose_tag,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/actions", response_model=list[ResearchActionRead])
async def get_actions(
    limit: int = 50, db: AsyncSession = Depends(get_db)
) -> list[ResearchActionRead]:
    return await list_actions(db, limit=limit)


@router.post("/actions/{action_id}/approve", response_model=ResearchActionRead)
async def approve_research_action(
    action_id: int, db: AsyncSession = Depends(get_db)
) -> ResearchActionRead:
    try:
        return await approve_action(db, action_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports", response_model=list[ResearchReportRead])
async def get_reports(
    limit: int = 50, db: AsyncSession = Depends(get_db)
) -> list[ResearchReportRead]:
    return await list_reports(db, limit=limit)


@router.get("/reports/{report_id}/file")
async def get_report_file(report_id: int, db: AsyncSession = Depends(get_db)):
    reports = await list_reports(db, limit=1000)
    report = next((item for item in reports if item.id == report_id), None)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")

    report_path = None
    if isinstance(report.meta, dict):
        report_path = report.meta.get("report_path")
    if not report_path:
        raise HTTPException(status_code=404, detail="Report file not available")

    normalized_path = str(report_path).replace("\\", "/")
    file_path = Path(normalized_path)
    if not file_path.is_absolute():
        file_path = Path.cwd() / file_path
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Report file missing")

    return FileResponse(file_path, media_type="text/markdown", filename=file_path.name)


@router.get("/repos", response_model=list[RepoIngestionRead])
async def get_repos(
    limit: int = 50, db: AsyncSession = Depends(get_db)
) -> list[RepoIngestionRead]:
    return await list_repo_ingestions(db, limit=limit)


@router.post("/demo-evaluations", response_model=dict)
async def submit_demo_evaluation(
    payload: DemoEvaluationCreate, db: AsyncSession = Depends(get_db)
) -> dict:
    event = await record_demo_evaluation(db, payload)
    return {"id": event.id, "status": "recorded"}


@router.get("/strategy-suggestions", response_model=list[StrategySuggestion])
async def get_strategy_suggestions(
    db: AsyncSession = Depends(get_db),
) -> list[StrategySuggestion]:
    return await build_strategy_suggestions(db)
