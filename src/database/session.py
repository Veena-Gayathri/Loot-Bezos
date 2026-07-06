from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from src.database.models import Base


def create_database_url(database_path: str) -> str:
    return f"sqlite+aiosqlite:///{database_path}"


class Database:
    def __init__(self, database_path: str) -> None:
        self._database_path = database_path
        self._engine: AsyncEngine | None = None
        self._session_maker: async_sessionmaker[AsyncSession] | None = None

    @property
    def engine(self) -> AsyncEngine:
        if self._engine is None:
            raise RuntimeError("Database engine has not been configured.")

        return self._engine

    @property
    def session_maker(self) -> async_sessionmaker[AsyncSession]:
        if self._session_maker is None:
            raise RuntimeError("Database session maker has not been configured.")

        return self._session_maker

    def configure(self) -> None:
        database_file = Path(self._database_path)
        if database_file.parent != Path("."):
            database_file.parent.mkdir(parents=True, exist_ok=True)

        self._engine = create_async_engine(
            create_database_url(self._database_path),
            echo=False,
            future=True,
        )
        self._session_maker = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def create_tables(self) -> None:
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def validate_tables(self) -> None:
        async with self.engine.begin() as connection:
            table_names = await connection.run_sync(
                lambda sync_connection: set(inspect(sync_connection).get_table_names())
            )

        required_tables = set(Base.metadata.tables)
        missing_tables = required_tables - table_names
        if missing_tables:
            missing = ", ".join(sorted(missing_tables))
            raise RuntimeError(f"Database tables are missing: {missing}")

    async def dispose(self) -> None:
        if self._engine is not None:
            await self._engine.dispose()

    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        async with self.session_maker() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise


def create_database(database_path: str) -> Database:
    database = Database(database_path)
    database.configure()
    return database


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    raise RuntimeError("Database session dependency has not been configured.")
