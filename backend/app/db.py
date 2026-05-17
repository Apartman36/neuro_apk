import time
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db_with_retry(attempts: int = 30, delay_seconds: float = 2.0) -> None:
    from app import models  # noqa: F401

    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception as exc:  # pragma: no cover - startup guard
            last_error = exc
            time.sleep(delay_seconds)
    if last_error:
        raise last_error


def check_database() -> tuple[bool, str | None]:
    try:
        with engine.connect() as connection:
            connection.execute(text("select 1"))
        return True, None
    except Exception as exc:
        return False, str(exc)

