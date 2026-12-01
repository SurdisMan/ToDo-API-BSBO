import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from auth_utils import get_secret_key
from database import get_engine, init_db
from dependencies import API_PREFIX, Session
from routers import admin, auth, stats, tasks
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_secret_key()
    engine = get_engine()
    try:
        await init_db()
        scheduler = start_scheduler()
        try:
            yield
        finally:
            scheduler.shutdown(wait=False)
            await asyncio.sleep(0)
    finally:
        await engine.dispose()


app = FastAPI(
    title="ToDo List API",
    description="API для управления задачами с использованием матрицы Эйзенхауэра",
    version="3.0.0",
    contact={"name": "Монахов Георгий Алексеевич"},
    lifespan=lifespan,
)

app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(tasks.router, prefix=API_PREFIX)
app.include_router(stats.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, error: RequestValidationError) -> Response:
    if not request.url.path.startswith(f"{API_PREFIX}/auth/"):
        return await request_validation_exception_handler(request, error)
    details = [
        {key: item[key] for key in ("type", "loc", "msg")}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


@app.get("/")
async def read_root() -> dict:
    return {
        "message": "Task Manager API — управление задачами по матрице Эйзенхауэра",
        "version": app.version,
        "database": "PostgreSQL (Supabase)",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health", responses={503: {"description": "База данных недоступна"}})
async def health_check(db: Session, response: Response) -> dict:
    try:
        await db.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        response.status_code = 503
        return {"status": "unhealthy", "database": "disconnected"}
    return {"status": "healthy", "database": "connected"}
