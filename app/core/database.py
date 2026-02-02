from typing import Generator
from sqlmodel import Session, create_engine
from app.core.config import settings


engine = create_engine(
    str(settings.SQLALCHEMY_DATABASE_URI),
    pool_pre_ping=True,
    echo=False,          # Disable SQL logging in production
    pool_size=50,       
    max_overflow=30      
)

def get_db() -> Generator[Session, None, None]:
    """
    Dependency generator for database sessions.
    Ensures sessions are closed after request completion.
    """
    with Session(engine) as session:
        try:
            yield session
        finally:
            session.close()