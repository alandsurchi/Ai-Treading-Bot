from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.database import SessionLocal
from app.services.skill_service import create_or_update_skill
from app.services.knowledge import ingest_folder
from app.ai.ollama import generate


async def _process_document(db: AsyncSession, path: str) -> None:
    # Ensure document exists in DB (ingest_folder already creates documents)
    # Load document content and call Ollama to extract structured skill info
    from sqlalchemy import select
    from app.models.knowledge_document import KnowledgeDocument

    result = await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.file_path == path))
    doc = result.scalar_one_or_none()
    if not doc:
        return

    # Prepare prompt to extract rules/patterns
    prompt = (
        "Extract trading-relevant skills, rules, and pattern descriptions from the following document. "
        "Return JSON with keys: name, summary, category, extracted_rules (object), extracted_patterns (array), related_symbols (array), related_timeframes (array).\n\n"
        f"DOCUMENT:\n{doc.content[:8000]}"
    )

    try:
        resp = generate(prompt, model=settings.ollama_model, temperature=0.0)
        # Ollama generate may return text in different shapes; try to extract message
        text = ""
        if isinstance(resp, dict):
            # try common fields
            text = resp.get("text") or resp.get("result") or json.dumps(resp)
        else:
            text = str(resp)

        # Try to find JSON in text
        start = text.find("{")
        if start != -1:
            json_part = text[start:]
            parsed = json.loads(json_part)
        else:
            parsed = {"name": doc.title, "summary": doc.summary or doc.content[:400]}
    except Exception:
        parsed = {"name": doc.title, "summary": doc.summary or doc.content[:400]}

    name = parsed.get("name") or doc.title
    summary = parsed.get("summary")
    category = parsed.get("category")
    extracted_rules = parsed.get("extracted_rules") or {}
    extracted_patterns = parsed.get("extracted_patterns") or []
    related_symbols = parsed.get("related_symbols") or []
    related_timeframes = parsed.get("related_timeframes") or []

    await create_or_update_skill(
        db=db,
        name=name,
        category=category,
        source_type=str(doc.source_type),
        source_path=str(doc.file_path),
        summary=summary,
        extracted_rules=extracted_rules,
        extracted_patterns=extracted_patterns,
        confidence_score=0.0,
        related_symbols=related_symbols,
        related_timeframes=related_timeframes,
    )


async def run_learning_pass() -> None:
    # Ingest folder first
    async with SessionLocal() as db:  # type: AsyncSession
        await ingest_folder(db, settings.knowledge_storage_dir)

        # Find recent documents and process them
        from app.models.knowledge_document import KnowledgeDocument
        from sqlalchemy import select

        result = await db.execute(
            select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc()).limit(200)
        )
        docs = result.scalars().all()
        for doc in docs:
            await _process_document(db, doc.file_path)


def run_sync_learning_pass() -> None:
    asyncio.run(run_learning_pass())
