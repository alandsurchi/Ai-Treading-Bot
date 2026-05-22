from __future__ import annotations

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.confidence_history import ConfidenceHistory
from app.models.skill import Skill


def _decay_average(values: list[float]) -> float:
    if not values:
        return 0.0
    weight = 1.0
    total_weight = 0.0
    weighted_sum = 0.0
    for value in reversed(values):
        weighted_sum += value * weight
        total_weight += weight
        weight *= 0.88
    return weighted_sum / total_weight if total_weight else 0.0


async def evolve_skills(db: AsyncSession, limit: int = 200) -> dict:
    result = await db.execute(select(Skill).limit(limit))
    skills = result.scalars().all()

    histories = await db.execute(
        select(ConfidenceHistory).order_by(ConfidenceHistory.created_at.desc()).limit(limit * 5)
    )
    grouped: dict[int, list[float]] = defaultdict(list)
    for row in histories.scalars().all():
        if row.skill_id is not None:
            grouped[row.skill_id].append(float(row.confidence or 0.0))

    promoted = 0
    demoted = 0
    for skill in skills:
        recent = grouped.get(skill.id, [])[:20]
        if not recent:
            continue
        target = _decay_average(recent)
        old = float(skill.confidence_score or 0.0)
        new_score = round((old * 0.9) + (target * 0.1), 2)
        if new_score > old + 1:
            promoted += 1
        elif new_score < old - 1:
            demoted += 1
        skill.confidence_score = max(0.0, min(100.0, new_score))
        if len(recent) >= 3:
            if sum(1 for value in recent[:5] if value >= old) >= 3:
                skill.successful_usage_count = int(skill.successful_usage_count or 0) + 1
            elif sum(1 for value in recent[:5] if value < old) >= 3:
                skill.failed_usage_count = int(skill.failed_usage_count or 0) + 1

    await db.commit()
    return {"promoted": promoted, "demoted": demoted, "processed": len(skills)}
