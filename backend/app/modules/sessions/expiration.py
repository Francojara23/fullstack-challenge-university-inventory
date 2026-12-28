import asyncio
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.db.database import SessionLocal
from app.modules.sessions.service import SessionService

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 60


def deactivate_expired_sessions() -> None:
    with SessionLocal() as db:
        SessionService().deactivate_expired_sessions(db)


async def run_periodically() -> None:
    while True:
        try:
            # In a separate thread: the query is synchronous and would block the API.
            await asyncio.to_thread(deactivate_expired_sessions)
        except Exception:
            # A one-off failure must not stop the following runs.
            logger.exception("Could not deactivate expired sessions")
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    task = asyncio.create_task(run_periodically())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
