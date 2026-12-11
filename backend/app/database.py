"""Подключение к SQLite и создание таблиц."""

from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Base


def create_database_engine(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    if database_url in {"sqlite://", "sqlite:///:memory:"}:
        return create_engine(
            database_url,
            connect_args=connect_args,
            poolclass=StaticPool,
        )
    return create_engine(database_url, connect_args=connect_args)


def create_tables(engine: Engine) -> None:
    Base.metadata.create_all(engine)
    session_columns = {column["name"] for column in inspect(engine).get_columns("sessions")}
    if "is_crisis" not in session_columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE sessions ADD COLUMN is_crisis BOOLEAN NOT NULL DEFAULT 0")
            )


def get_database_session(engine: Engine) -> Generator[Session, None, None]:
    with Session(engine) as database:
        yield database
