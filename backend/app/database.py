"""Подключение к SQLite и создание таблиц."""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.models import Base


def create_database_engine(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


def create_tables(engine: Engine) -> None:
    Base.metadata.create_all(engine)
