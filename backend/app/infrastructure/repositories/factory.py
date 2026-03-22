from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)
from app.domain.interfaces.metadata_repository import MetadataRepository
from app.infrastructure.repositories.postgres_metadata_repository import (
    PostgresMetadataRepository,
)
from app.infrastructure.repositories.sqlite_metadata_repository import (
    SqliteMetadataRepository,
)


def create_metadata_repository(
    provider: str,
    postgres: PostgresConnectionSettings | None = None,
    sqlite: SqliteConnectionSettings | None = None,
) -> MetadataRepository:
    if provider == "postgres":
        if postgres is None:
            raise ValueError("postgres settings are required")
        return PostgresMetadataRepository(
            host=postgres.host,
            port=postgres.port,
            database=postgres.database,
            user=postgres.user,
            password=postgres.password,
        )
    if provider == "sqlite":
        if sqlite is None:
            raise ValueError("sqlite settings are required")
        return SqliteMetadataRepository(sqlite.file_path)
    raise ValueError(f"Unsupported metadata repository provider: {provider}")
