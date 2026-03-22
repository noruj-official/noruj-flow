from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)
from app.domain.interfaces.database_provider import DatabaseProvider
from app.infrastructure.providers.postgres_provider import PostgresDatabaseProvider
from app.infrastructure.providers.sqlite_provider import SqliteDatabaseProvider


def create_postgres_provider(
    settings: PostgresConnectionSettings,
) -> DatabaseProvider:
    return PostgresDatabaseProvider(settings)


def create_sqlite_provider(settings: SqliteConnectionSettings) -> DatabaseProvider:
    return SqliteDatabaseProvider(settings)
