import asyncio
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.services.users import get_user_by_email

async def main():
    token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbkBhcGV4LmNvbSIsInJvbGVzIjpbImFkbWluIl0sImV4cCI6MTc3ODY4ODk0NH0.dmHcbTDAfxxbNSBW8jojmJ_IN2RjBH4INojj5suZYYI"
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        print("DECODED:", payload)
        email = payload.get("sub")
        
        engine = create_async_engine(settings.database_url)
        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session() as session:
            user = await get_user_by_email(session, email)
            print("USER FOUND:", user)
            print("IS ACTIVE:", user.is_active if user else None)
    except Exception as e:
        print("ERROR:", type(e), e)

if __name__ == "__main__":
    asyncio.run(main())
