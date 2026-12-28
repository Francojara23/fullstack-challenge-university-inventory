from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.exception_handlers import validation_error_handler
from app.modules.assignments.router import router as assignments_router
from app.modules.auth.router import router as auth_router
from app.modules.sessions.expiration import lifespan
from app.modules.sessions.router import router as sessions_router
from app.modules.students.router import router as students_router

app = FastAPI(
    title="University Inscriptions API",
    root_path=settings.ROOT_PATH,
    lifespan=lifespan,
)

app.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]

app.include_router(auth_router)
app.include_router(students_router)
app.include_router(sessions_router)
app.include_router(assignments_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
