"""Khởi tạo kết nối SQLAlchemy tới MySQL và session dependency dùng chung."""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=3600,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Cung cấp phiên làm việc CSDL cho mỗi request và đóng sau khi xử lý."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
