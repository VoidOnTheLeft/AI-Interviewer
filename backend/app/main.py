"""Точка входа FastAPI-приложения."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api.health import router as health_router
from app.config import get_settings
from app.database import create_database_engine, create_tables


def create_app() -> FastAPI:
    settings = get_settings()
    engine = create_database_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        create_tables(engine)
        app.state.database_engine = engine
        yield
        engine.dispose()

    app = FastAPI(
        title="AI-интервьюер",
        version=__version__,
        description="Платформа динамических опросов с AI-интервьюером",
        lifespan=lifespan,
    )
    app.include_router(health_router, prefix="/api")
    return app


app = create_app()
