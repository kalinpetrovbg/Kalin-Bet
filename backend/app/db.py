from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.settings import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False, class_=Session
)
