import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.application.services.admin_bootstrap_service import AdminBootstrapService
from app.domain.entities.admin_account import AdminBootstrapInput
from app.domain.entities.database_config import SqliteConnectionSettings


class AdminBootstrapServiceTests(unittest.TestCase):
    def test_sqlite_admin_creation_persists_first_admin_for_access_readiness(self) -> None:
        service = AdminBootstrapService()
        admin = AdminBootstrapInput(
            email="owner@example.com",
            full_name="Noruj Owner",
            password="VeryStrongPass123",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "onboarding.db"
            settings = SqliteConnectionSettings(file_path=str(database_path))
            success, message = service.create_sqlite_admin(settings, admin)
            self.assertTrue(success)
            self.assertEqual(message, "Admin account created")
            with closing(sqlite3.connect(database_path)) as connection:
                stored_admin = connection.execute(
                    """
                    SELECT email, full_name, password_hash, password_salt
                    FROM admin_users
                    """
                ).fetchone()
                admin_count = connection.execute(
                    "SELECT COUNT(*) FROM admin_users"
                ).fetchone()[0]
            self.assertEqual(admin_count, 1)
            self.assertEqual(stored_admin[0], admin.email)
            self.assertEqual(stored_admin[1], admin.full_name)
            self.assertNotEqual(stored_admin[2], admin.password)
            self.assertTrue(stored_admin[2])
            self.assertTrue(stored_admin[3])

    def test_sqlite_admin_creation_fails_when_admin_already_exists(self) -> None:
        service = AdminBootstrapService()
        first_admin = AdminBootstrapInput(
            email="owner@example.com",
            full_name="Noruj Owner",
            password="VeryStrongPass123",
        )
        second_admin = AdminBootstrapInput(
            email="second@example.com",
            full_name="Second Owner",
            password="VeryStrongPass456",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "onboarding.db"
            settings = SqliteConnectionSettings(file_path=str(database_path))
            first_success, _ = service.create_sqlite_admin(settings, first_admin)
            second_success, second_message = service.create_sqlite_admin(settings, second_admin)
            self.assertTrue(first_success)
            self.assertFalse(second_success)
            self.assertEqual(second_message, "Admin account already exists")


if __name__ == "__main__":
    unittest.main()
