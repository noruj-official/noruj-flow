from dataclasses import dataclass


@dataclass(frozen=True)
class PostgresConnectionSettings:
    host: str
    port: int
    database: str
    user: str
    password: str


@dataclass(frozen=True)
class SqliteConnectionSettings:
    file_path: str
