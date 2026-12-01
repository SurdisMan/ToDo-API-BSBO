import os
from collections.abc import AsyncIterator
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from models import Base, Task

load_dotenv(Path(__file__).with_name(".env"))


class DatabaseConfigurationError(Exception):
    pass


@lru_cache
def get_engine() -> AsyncEngine:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise DatabaseConfigurationError("Укажите DATABASE_URL в локальном файле .env.")

    url = make_url(database_url)
    if url.drivername not in {"postgres", "postgresql", "postgresql+asyncpg"}:
        raise DatabaseConfigurationError("DATABASE_URL должен быть строкой подключения PostgreSQL.")

    url = url.set(drivername="postgresql+asyncpg").difference_update_query(["sslmode"])
    options = {"timeout": 10, "statement_cache_size": 0}
    if url.host not in {"localhost", "127.0.0.1", "::1"}:
        options["ssl"] = "require"

    return create_async_engine(url, pool_pre_ping=True, connect_args=options)


@lru_cache
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False, autoflush=False)


async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with get_session_factory()() as session:
        yield session


async def init_db() -> None:
    async with get_engine().begin() as connection:
        await connection.execute(text("SELECT pg_advisory_xact_lock(131405)"))
        await connection.run_sync(Base.metadata.create_all)
        columns = await connection.run_sync(
            lambda sync_connection: {
                column["name"]: column
                for column in inspect(sync_connection).get_columns(Task.__tablename__)
            }
        )

        changes = []
        if "deadline_at" not in columns:
            changes.append("ADD COLUMN deadline_at date")
        if columns["title"]["type"].length is not None:
            changes.append("ALTER COLUMN title TYPE text")
        for field in ("created_at", "completed_at"):
            if not columns[field]["type"].timezone:
                changes.append(
                    f"ALTER COLUMN {field} TYPE timestamptz USING {field} AT TIME ZONE 'UTC'"
                )
        for field, column_type in (("quadrant", "varchar(2)"), ("is_urgent", "boolean")):
            if field not in columns:
                changes.append(f"ADD COLUMN {field} {column_type}")
            elif not columns[field]["nullable"]:
                changes.append(f"ALTER COLUMN {field} DROP NOT NULL")
        if "user_id" not in columns:
            changes.append("ADD COLUMN user_id integer")
        if changes:
            await connection.execute(text("ALTER TABLE tasks " + ", ".join(changes)))
        foreign_keys = await connection.run_sync(
            lambda sync_connection: inspect(sync_connection).get_foreign_keys(Task.__tablename__)
        )
        if not any(
            key["constrained_columns"] == ["user_id"] and key["referred_table"] == "users"
            for key in foreign_keys
        ):
            await connection.execute(text(
                "ALTER TABLE tasks ADD CONSTRAINT fk_tasks_user_id "
                "FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE"
            ))
        await connection.execute(text("CREATE INDEX IF NOT EXISTS ix_tasks_user_id ON tasks (user_id)"))
        await connection.execute(text("ALTER TABLE tasks ENABLE ROW LEVEL SECURITY"))
        await connection.execute(text("ALTER TABLE users ENABLE ROW LEVEL SECURITY"))
