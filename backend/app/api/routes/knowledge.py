import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.knowledge import (
    KnowledgeDocumentRead,
    KnowledgeFolderIngestRequest,
    KnowledgeSearchQuery,
    KnowledgeSearchResult,
)
from app.schemas.research import VisionAnalysis
from app.services.knowledge import (
    get_document,
    ingest_folder,
    ingest_upload,
    list_documents,
    search_knowledge,
)
from app.services.research import analyze_chart_text_to_report
from app.knowledge_base.ingestion import parse_file

router = APIRouter(prefix="/knowledge", dependencies=[Depends(require_roles("admin", "trader", "analyst"))])


@router.post("/upload", response_model=KnowledgeDocumentRead)
async def upload_document(
    file: UploadFile = File(...),
    source_type: str = Form("upload"),
    tags: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
) -> KnowledgeDocumentRead:
    tag_list = [item.strip() for item in (tags or "").split(",") if item.strip()]
    try:
        return await ingest_upload(db, file, source_type, tag_list)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/documents", response_model=list[KnowledgeDocumentRead])
async def get_documents(
    limit: int = 50, db: AsyncSession = Depends(get_db)
) -> list[KnowledgeDocumentRead]:
    return await list_documents(db, limit=limit)


@router.get("/documents/{document_id}", response_model=KnowledgeDocumentRead)
async def get_document_by_id(
    document_id: int, db: AsyncSession = Depends(get_db)
) -> KnowledgeDocumentRead:
    document = await get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.post("/search", response_model=list[KnowledgeSearchResult])
async def search_documents(
    payload: KnowledgeSearchQuery, db: AsyncSession = Depends(get_db)
) -> list[KnowledgeSearchResult]:
    return await search_knowledge(db, payload.query, payload.limit)


@router.post("/ingest-folder", response_model=dict)
async def ingest_knowledge_folder(
    payload: KnowledgeFolderIngestRequest, db: AsyncSession = Depends(get_db)
) -> dict:
    try:
        return await ingest_folder(db, payload.folder_path, payload.source_type)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/vision/analyze", response_model=VisionAnalysis)
async def analyze_chart(file: UploadFile = File(...)) -> VisionAnalysis:
    payload = await file.read()
    suffix = Path(file.filename or "upload.png").suffix
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        temp_file.write(payload)
        temp_file.close()
        parsed = parse_file(Path(temp_file.name))
        analysis = analyze_chart_text_to_report(parsed.content)
        return VisionAnalysis(**analysis)
    finally:
        os.unlink(temp_file.name)
