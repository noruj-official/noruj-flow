import base64
import hashlib
import os
import sqlite3
from contextlib import closing

from app.domain.entities.admin_account import AdminBootstrapInput
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)


class AdminBootstrapService:
    def create_postgres_admin(
        self,
        settings: PostgresConnectionSettings,
        admin: AdminBootstrapInput,
    ) -> tuple[bool, str]:
        try:
            import psycopg
        except ImportError:
            return False, "psycopg is not installed"

        try:
            with psycopg.connect(
                host=settings.host,
                port=settings.port,
                dbname=settings.database,
                user=settings.user,
                password=settings.password,
                connect_timeout=5,
            ) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        CREATE TABLE IF NOT EXISTS admin_users (
                            id SERIAL PRIMARY KEY,
                            email VARCHAR(320) UNIQUE NOT NULL,
                            full_name VARCHAR(255) NOT NULL,
                            password_hash TEXT NOT NULL,
                            password_salt TEXT NOT NULL,
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                        """
                    )
                    cursor.execute("SELECT COUNT(*) FROM admin_users")
                    count = int(cursor.fetchone()[0])
                    if count > 0:
                        return False, "Admin account already exists"
                    password_hash, password_salt = self._hash_password(admin.password)
                    cursor.execute(
                        """
                        INSERT INTO admin_users (email, full_name, password_hash, password_salt)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (admin.email, admin.full_name, password_hash, password_salt),
                    )
                connection.commit()
            return True, "Admin account created"
        except Exception as exc:
            return False, f"Admin creation failed: {exc}"

    def create_sqlite_admin(
        self,
        settings: SqliteConnectionSettings,
        admin: AdminBootstrapInput,
    ) -> tuple[bool, str]:
        try:
            with closing(sqlite3.connect(settings.file_path)) as connection:
                cursor = connection.cursor()
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS admin_users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        email TEXT UNIQUE NOT NULL,
                        full_name TEXT NOT NULL,
                        password_hash TEXT NOT NULL,
                        password_salt TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                cursor.execute("SELECT COUNT(*) FROM admin_users")
                count = int(cursor.fetchone()[0])
                if count > 0:
                    return False, "Admin account already exists"
                password_hash, password_salt = self._hash_password(admin.password)
                cursor.execute(
                    """
                    INSERT INTO admin_users (email, full_name, password_hash, password_salt)
                    VALUES (?, ?, ?, ?)
                    """,
                    (admin.email, admin.full_name, password_hash, password_salt),
                )
                connection.commit()
            return True, "Admin account created"
        except Exception as exc:
            return False, f"Admin creation failed: {exc}"

    def _hash_password(self, password: str) -> tuple[str, str]:
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            120000,
        )
        return (
            base64.b64encode(digest).decode("utf-8"),
            base64.b64encode(salt).decode("utf-8"),
        )
