from __future__ import annotations

import hashlib
from uuid import uuid4
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.skill import Skill
from app.knowledge_base.embeddings import embed_text
from app.knowledge_base.vector_store import upsert_embeddings
from qdrant_client.http import models as qmodels
from app.core.config import settings


def _normalize_confidence_score(value: float | None) -> float:
    if value is None:
        return 0.0
    score = float(value)
    if 0.0 <= score <= 1.0:
        score *= 100.0
    return max(0.0, min(100.0, score))


async def get_skill(db: AsyncSession, skill_id: int) -> Skill | None:
    result = await db.execute(select(Skill).where(Skill.id == skill_id))
    return result.scalar_one_or_none()


async def list_skills(db: AsyncSession, limit: int = 100) -> list[Skill]:
    result = await db.execute(select(Skill).limit(limit))
    return list(result.scalars().all())


async def create_or_update_skill(
    db: AsyncSession,
    name: str,
    category: str | None,
    source_type: str | None,
    source_path: str | None,
    summary: str | None,
    extracted_rules: dict | None,
    extracted_patterns: list | None,
    confidence_score: float | None = 0.0,
    related_symbols: list | None = None,
    related_timeframes: list | None = None,
) -> Skill:
    # Use a deterministic uid based on source_path or a generated uuid
    uid_source = source_path or name or uuid4().hex
    skill_uid = hashlib.sha256(uid_source.encode("utf-8")).hexdigest()[:32]

    # Try to find existing by name+source
    result = await db.execute(
        select(Skill).where(Skill.name == name, Skill.source_path == source_path)
    )
    skill = result.scalar_one_or_none()
    if not skill:
        normalized = _normalize_confidence_score(confidence_score)
        skill = Skill(
            name=name,
            category=category,
            source_type=source_type,
            source_path=source_path,
            summary=summary,
            extracted_rules=extracted_rules or {},
            extracted_patterns=extracted_patterns or [],
            confidence_score=normalized,
            embedding_id=None,
            related_symbols=related_symbols or [],
            related_timeframes=related_timeframes or [],
        )
        db.add(skill)
        await db.flush()
    else:
        # update fields
        old_confidence = float(skill.confidence_score or 0.0)
        skill.category = category or skill.category
        skill.summary = summary or skill.summary
        skill.extracted_rules = extracted_rules or skill.extracted_rules
        skill.extracted_patterns = extracted_patterns or skill.extracted_patterns
        normalized = _normalize_confidence_score(confidence_score)
        if normalized > 0:
            skill.confidence_score = round((float(skill.confidence_score or 0.0) * 0.85) + (normalized * 0.15), 2)
            if normalized > old_confidence + 2:
                skill.successful_usage_count = int(skill.successful_usage_count or 0) + 1
            elif normalized < old_confidence - 2:
                skill.failed_usage_count = int(skill.failed_usage_count or 0) + 1
        skill.related_symbols = related_symbols or skill.related_symbols
        skill.related_timeframes = related_timeframes or skill.related_timeframes

    # Create embedding for the skill summary if available
    text_for_embedding = summary or name
    if text_for_embedding:
        vec = embed_text(text_for_embedding, settings.knowledge_embedding_dim)
        if vec:
            point_id = uuid4().hex
            skill.embedding_id = point_id
            try:
                upsert_embeddings(
                    [
                        qmodels.PointStruct(
                            id=point_id,
                            vector=vec,
                            payload={
                                "skill_name": name,
                                "source_type": source_type,
                                "source_path": source_path,
                            },
                        )
                    ],
                    len(vec),
                )
            except Exception:
                pass

    await db.commit()
    await db.refresh(skill)
    return skill
