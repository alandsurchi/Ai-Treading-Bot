import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.schemas.execution import ExecutionOrderRequest
from app.services.execution import execute_order

def test_execution():
    async def _run():
        engine = create_async_engine(settings.database_url)
        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

        payload = ExecutionOrderRequest(
            account_id=1,
            symbol="GBPUSD",
            side="buy",
            quantity=0.01,
            entry_price=1.3380,
            mode="demo",
            strategy_name="ma_rsi_trend",
            confidence=80,
            reasoning="Testing direct execution logic."
        )

        async with async_session() as session:
            trade, err, result = await execute_order(session, payload)
            print("TRADE:", trade)
            print("ERROR:", err)
            print("RESULT:", result)

    asyncio.run(_run())

if __name__ == "__main__":
    asyncio.run(test_execution())
