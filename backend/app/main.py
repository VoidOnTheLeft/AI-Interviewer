"""Точка входа FastAPI-приложения."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api.analysis import router as analysis_router
from app.api.health import router as health_router
from app.api.interview import router as interview_router
from app.api.surveys import router as surveys_router
from app.config import get_settings
from app.database import create_database_engine, create_tables
from app.llm.factory import create_llm_provider
from app.llm.provider import LLMProvider


def create_app(
    database_url: str | None = None,
    llm_provider: LLMProvider | None = None,
    crisis_contacts: str | None = None,
) -> FastAPI:
    settings = get_settings()
    engine = create_database_engine(database_url or settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        create_tables(engine)
        app.state.database_engine = engine
        app.state.llm_provider = llm_provider or create_llm_provider(settings.llm_provider)
        app.state.crisis_contacts = crisis_contacts or settings.crisis_contacts
        yield
        engine.dispose()

    app = FastAPI(
        title="AI-интервьюер",
        version=__version__,
        description="Платформа динамических опросов с AI-интервьюером",
        lifespan=lifespan,
    )
    app.include_router(health_router, prefix="/api")
    app.include_router(analysis_router, prefix="/api")
    app.include_router(surveys_router, prefix="/api")
    app.include_router(interview_router, prefix="/api")
    return app


app = create_app()
