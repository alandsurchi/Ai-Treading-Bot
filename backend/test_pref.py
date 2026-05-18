import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
from app.core.config import settings
from app.models.platform_preference import PlatformPreference

async def main():
    engine = create_async_engine(settings.database_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        result = await session.execute(select(PlatformPreference))
        rows = result.scalars().all()
        for r in rows:
            print("ID:", r.id, "DATA:", r.data)

if __name__ == "__main__":
    asyncio.run(main())
