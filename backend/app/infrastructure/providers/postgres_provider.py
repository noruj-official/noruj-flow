from app.domain.entities.database_config import PostgresConnectionSettings
from app.domain.interfaces.database_provider import DatabaseProvider


class PostgresDatabaseProvider(DatabaseProvider):
    def __init__(self, settings: PostgresConnectionSettings) -> None:
        self._settings = settings

    def test_connection(self) -> tuple[bool, str]:
        try:
            import psycopg
        except ImportError:
            return False, "psycopg is not installed"

        try:
            with psycopg.connect(
                host=self._settings.host,
                port=self._settings.port,
                dbname=self._settings.database,
                user=self._settings.user,
                password=self._settings.password,
                connect_timeout=5,
            ) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
            return True, "PostgreSQL connection successful"
        except Exception as exc:
            return False, f"PostgreSQL connection failed: {exc}"
