from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_password_hash, verify_password
from app.models.role import Role
from app.models.user import User


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(
        select(User).options(selectinload(User.roles)).where(User.email == email)
    )
    return result.scalars().first()


async def _get_roles(db: AsyncSession, role_names: list[str]) -> list[Role]:
    result = await db.execute(select(Role).where(Role.name.in_(role_names)))
    roles = list(result.scalars().all())
    existing = {role.name for role in roles}

    missing = [name for name in role_names if name not in existing]
    if missing:
        new_roles = [Role(name=name) for name in missing]
        db.add_all(new_roles)
        await db.flush()
        roles.extend(new_roles)

    return roles


async def create_user(
    db: AsyncSession, email: str, password: str, roles: list[str] | None = None
) -> User:
    existing = await get_user_by_email(db, email)
    if existing:
        raise ValueError("User already exists")

    role_names = roles or ["user"]
    role_entities = await _get_roles(db, role_names)

    user = User(email=email, hashed_password=get_password_hash(password))
    user.roles = role_entities

    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_user(
    db: AsyncSession, email: str, password: str
) -> User | None:
    user = await get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
