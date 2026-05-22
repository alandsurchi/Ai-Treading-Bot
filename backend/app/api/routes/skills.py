from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.schemas.skill import SkillCreate, SkillRead
from app.services.skill_service import create_or_update_skill, list_skills, get_skill

router = APIRouter(prefix="/skills")


@router.post("/", response_model=SkillRead)
async def create_skill(payload: SkillCreate, db: AsyncSession = Depends(get_db)):
    skill = await create_or_update_skill(
        db=db,
        name=payload.name,
        category=payload.category,
        source_type=payload.source_type,
        source_path=payload.source_path,
        summary=payload.summary,
        extracted_rules=payload.extracted_rules,
        extracted_patterns=payload.extracted_patterns,
        confidence_score=payload.confidence_score or 0.0,
        related_symbols=payload.related_symbols or [],
        related_timeframes=payload.related_timeframes or [],
    )
    return skill


@router.get("/", response_model=list[SkillRead])
async def read_skills(limit: int = 100, db: AsyncSession = Depends(get_db)):
    return await list_skills(db, limit=limit)


@router.get("/{skill_id}", response_model=SkillRead)
async def read_skill(skill_id: int, db: AsyncSession = Depends(get_db)):
    skill = await get_skill(db, skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return skill
