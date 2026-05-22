from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.knowledge_base.chunking import chunk_text
from app.knowledge_base.embeddings import cosine_similarity, embed_text
from app.knowledge_base.ingestion import parse_file
from app.knowledge_base.vision import analyze_chart_text
from app.knowledge_base.vector_store import search_embeddings, upsert_embeddings
from qdrant_client.http import models as qmodels
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.models.research_report import ResearchReport
from app.schemas.knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeSearchResult,
)
from app.knowledge_base.reports import render_report
from app.services.audit_log import write_audit_log


def _write_report_file(report: ResearchReport) -> str:
    date_folder = datetime.utcnow().strftime("%Y%m%d")
    reports_dir = Path(settings.research_reports_dir) / date_folder
    reports_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{report.report_type}_{report.id}.md"
    file_path = reports_dir / filename
    file_path.write_text(report.content, encoding="utf-8")
    return file_path.as_posix()


async def create_document(
    db: AsyncSession, payload: KnowledgeDocumentCreate
) -> KnowledgeDocument:
    document = KnowledgeDocument(
        source_type=payload.source_type,
        title=payload.title,
        content=payload.content,
        summary=payload.summary,
        file_path=payload.file_path,
        checksum=payload.checksum,
        tags=payload.tags,
        meta=payload.meta,
    )
    db.add(document)
    await db.flush()

    chunk_records: list[KnowledgeChunk] = []
    chunks = chunk_text(
        payload.content,
        chunk_size=settings.knowledge_chunk_size,
        overlap=settings.knowledge_chunk_overlap,
    )
    for idx, chunk in enumerate(chunks):
        embedding = embed_text(chunk, settings.knowledge_embedding_dim)
        record = KnowledgeChunk(
            document_id=document.id,
            chunk_index=idx,
            content=chunk,
            embedding=embedding,
        )
        db.add(record)
        chunk_records.append(record)

    await db.flush()

    try:
        points: list[qmodels.PointStruct] = []
        for record in chunk_records:
            points.append(
                qmodels.PointStruct(
                    id=record.id,
                    vector=record.embedding,
                    payload={
                        "document_id": document.id,
                        "chunk_id": record.id,
                        "title": payload.title,
                        "source_type": payload.source_type,
                        "snippet": record.content[:400],
                    },
                )
            )
        upsert_embeddings(points, settings.knowledge_embedding_dim)
    except Exception:
        # Fall back to database-only embeddings if vector store is unavailable.
        pass

    await db.commit()
    await db.refresh(document)
    return document


async def list_documents(db: AsyncSession, limit: int = 50) -> list[KnowledgeDocument]:
    result = await db.execute(
        select(KnowledgeDocument)
        .order_by(KnowledgeDocument.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_document(db: AsyncSession, document_id: int) -> KnowledgeDocument | None:
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.id == document_id)
    )
    return result.scalar_one_or_none()


async def ingest_upload(
    db: AsyncSession, upload: UploadFile, source_type: str, tags: list[str]
) -> KnowledgeDocument:
    storage_dir = Path(settings.knowledge_storage_dir)
    storage_dir.mkdir(parents=True, exist_ok=True)
    safe_name = upload.filename or "upload"
    file_id = uuid4().hex
    destination = storage_dir / f"{file_id}_{safe_name}"

    payload_bytes = await upload.read()
    destination.write_bytes(payload_bytes)
    checksum = hashlib.sha256(payload_bytes).hexdigest()

    parsed = parse_file(destination)
    meta = parsed.meta
    meta.update(
        {
            "file_name": safe_name,
            "source_type": source_type,
            "size_bytes": len(payload_bytes),
        }
    )

    if destination.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
        meta["chart_annotations"] = analyze_chart_text(parsed.content)

    existing = await _find_document_by_checksum(db, checksum)
    if existing:
        return existing

    document_payload = KnowledgeDocumentCreate(
        source_type=source_type,
        title=parsed.title,
        content=parsed.content,
        summary=parsed.content[:400] if parsed.content else None,
        file_path=str(destination),
        checksum=checksum,
        tags=tags,
        meta=meta,
    )
    document = await create_document(db, document_payload)

    report_body = render_report(
        title=f"Document Ingestion: {parsed.title}",
        sections=[
            ("Source", str(destination)),
            ("Summary", document_payload.summary or "No summary extracted."),
            ("Tags", ", ".join(tags) or "None"),
        ],
    )
    report = ResearchReport(
        report_type="document",
        title=f"Document Ingestion: {parsed.title}",
        summary=document_payload.summary,
        content=report_body,
        meta={"document_id": document.id, "file_path": str(destination)},
    )
    db.add(report)
    await db.flush()
    report_path = _write_report_file(report)
    report.meta = {**(report.meta or {}), "report_path": report_path}
    await db.commit()
    await write_audit_log(
        db,
        event_type="knowledge.ingest",
        message=f"Document ingested: {parsed.title}",
    )
    return document


async def search_knowledge(
    db: AsyncSession, query: str, limit: int = 8
) -> list[KnowledgeSearchResult]:
    query_embedding = embed_text(query, settings.knowledge_embedding_dim)

    try:
        scored_points = search_embeddings(query_embedding, limit=limit)
        if scored_points:
            results: list[KnowledgeSearchResult] = []
            for point in scored_points:
                payload = point.payload or {}
                results.append(
                    KnowledgeSearchResult(
                        document_id=int(payload.get("document_id", 0)),
                        chunk_id=int(payload.get("chunk_id", point.id)),
                        score=float(point.score),
                        title=str(payload.get("title", "")),
                        source_type=str(payload.get("source_type", "")),
                        snippet=str(payload.get("snippet", "")),
                    )
                )
            return results
    except Exception:
        pass

    result = await db.execute(
        select(KnowledgeChunk, KnowledgeDocument)
        .join(
            KnowledgeDocument,
            KnowledgeChunk.document_id == KnowledgeDocument.id,
        )
        .order_by(KnowledgeChunk.id.desc())
        .limit(500)
    )

    scored: list[KnowledgeSearchResult] = []
    for chunk, document in result.all():
        score = cosine_similarity(query_embedding, chunk.embedding or [])
        scored.append(
            KnowledgeSearchResult(
                document_id=document.id,
                chunk_id=chunk.id,
                score=score,
                title=document.title,
                source_type=document.source_type,
                snippet=chunk.content[:200],
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]


async def ingest_folder(
    db: AsyncSession,
    folder_path: str | None,
    source_type: str = "knowledge_folder",
) -> dict:
    base_path = Path(folder_path or settings.knowledge_storage_dir)
    if not base_path.exists():
        raise ValueError("Folder path does not exist")

    allowed = {".pdf", ".docx", ".txt", ".md", ".markdown", ".png", ".jpg", ".jpeg", ".webp"}
    ingested = 0
    skipped = 0

    for path in base_path.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in allowed:
            continue

        payload = path.read_bytes()
        checksum = hashlib.sha256(payload).hexdigest()
        existing = await _find_document_by_checksum(db, checksum)
        if existing:
            skipped += 1
            continue

        parsed = parse_file(path)
        meta = parsed.meta
        meta.update({"file_name": path.name, "source_type": source_type})

        document_payload = KnowledgeDocumentCreate(
            source_type=source_type,
            title=parsed.title,
            content=parsed.content,
            summary=parsed.content[:400] if parsed.content else None,
            file_path=str(path),
            checksum=checksum,
            tags=list(path.relative_to(base_path).parts[:-1]),
            meta=meta,
        )
        await create_document(db, document_payload)
        ingested += 1

    return {"ingested": ingested, "skipped": skipped}


async def _find_document_by_checksum(
    db: AsyncSession, checksum: str
) -> KnowledgeDocument | None:
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.checksum == checksum)
    )
    return result.scalar_one_or_none()
