import sqlite3
from contextlib import closing
from pathlib import Path

from app.domain.entities.database_config import SqliteConnectionSettings
from app.domain.interfaces.database_provider import DatabaseProvider


class SqliteDatabaseProvider(DatabaseProvider):
    def __init__(self, settings: SqliteConnectionSettings) -> None:
        self._settings = settings

    def test_connection(self) -> tuple[bool, str]:
        try:
            database_path = Path(self._settings.file_path).expanduser()
            database_path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(database_path)) as connection:
                cursor = connection.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
            return True, "SQLite connection successful"
        except Exception as exc:
            return False, f"SQLite connection failed: {exc}"
