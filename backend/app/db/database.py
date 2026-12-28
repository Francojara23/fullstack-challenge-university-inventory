from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url)

# Synchronous session factory (no autocommit): each service decides commit/rollback.
SessionLocal: sessionmaker[Session] = sessionmaker(bind=engine)
