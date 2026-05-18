import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.ai_models.trading_brain import evaluate_universe

async def main():
    engine = create_async_engine(settings.database_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        print("Evaluating universe...")
        results = await evaluate_universe(session)
        for r in results:
            print(r)

if __name__ == "__main__":
    asyncio.run(main())
