import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.services.users import create_user
from app.core.security import create_access_token

async def main():
    engine = create_async_engine(settings.database_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        try:
            user = await create_user(session, "admin@apex.com", "apex_admin_secure", roles=["admin"])
        except ValueError:
            pass # User already exists
            
    # generate token
    token = create_access_token("admin@apex.com", ["admin"])
    print(f"TOKEN={token}")

if __name__ == "__main__":
    asyncio.run(main())
