from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url)

# Fábrica de sesiones síncronas (sin autocommit): cada service decide commit/rollback.
SessionLocal: sessionmaker[Session] = sessionmaker(bind=engine)
