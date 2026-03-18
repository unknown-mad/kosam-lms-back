"""
Seed LMS user for login.
Run: python -m scripts.seed_lms_user
Creates testuser / Test@123 (matches frontend demo credentials)
"""
import asyncio
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from app.database import DATABASE_URL
from app.model import LmsUser, Base


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


async def seed():
    engine = create_async_engine(DATABASE_URL)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_session() as session:
        result = await session.execute(select(LmsUser).where(LmsUser.user_name == "testuser"))
        existing = result.scalar_one_or_none()
        if existing:
            print("LMS user 'testuser' already exists.")
            return
        lms_user = LmsUser(
            user_name="testuser",
            password_hash=_hash_password("Test@123"),
            name="Test User",
            privilege="{}",
        )
        session.add(lms_user)
        await session.commit()
        print("Created LMS user: testuser / Test@123")


if __name__ == "__main__":
    asyncio.run(seed())
