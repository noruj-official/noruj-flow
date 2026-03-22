from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from app.application.services.database_setup_service import DatabaseSetupService
from app.domain.entities.admin_account import AdminBootstrapInput
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)


class DatabaseSetupServiceTests(TestCase):
    def test_complete_postgres_setup_succeeds_after_connection_and_admin_creation(self) -> None:
        settings = PostgresConnectionSettings(
            host="localhost",
            port=5432,
            database="noruj",
            user="admin",
            password="secret",
        )
        admin = AdminBootstrapInput(
            email="owner@example.com",
            full_name="Noruj Owner",
            password="VeryStrongPass123",
        )
        with patch(
            "app.application.services.database_setup_service.create_postgres_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (True, "PostgreSQL connection successful")
            create_provider.return_value = provider
            service = DatabaseSetupService()
            service._admin_bootstrap_service = Mock()
            service._admin_bootstrap_service.create_postgres_admin.return_value = (
                True,
                "Admin account created",
            )
            service._config_writer = Mock()
            service._config_writer.write_postgres.return_value = Path("config.xml")
            result = service.complete_postgres_setup(settings=settings, admin=admin)
        self.assertTrue(result.success)
        self.assertEqual(result.message, "Onboarding completed")
        self.assertEqual(result.config_path, "config.xml")
        service._admin_bootstrap_service.create_postgres_admin.assert_called_once_with(
            settings,
            admin,
        )
        service._config_writer.write_postgres.assert_called_once_with(settings)

    def test_complete_postgres_setup_fails_when_connection_fails(self) -> None:
        settings = PostgresConnectionSettings(
            host="localhost",
            port=5432,
            database="noruj",
            user="admin",
            password="wrong",
        )
        admin = AdminBootstrapInput(
            email="owner@example.com",
            full_name="Noruj Owner",
            password="VeryStrongPass123",
        )
        with patch(
            "app.application.services.database_setup_service.create_postgres_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (False, "PostgreSQL connection failed")
            create_provider.return_value = provider
            service = DatabaseSetupService()
            service._admin_bootstrap_service = Mock()
            service._config_writer = Mock()
            result = service.complete_postgres_setup(settings=settings, admin=admin)
        self.assertFalse(result.success)
        self.assertEqual(result.message, "PostgreSQL connection failed")
        self.assertIsNone(result.config_path)
        service._admin_bootstrap_service.create_postgres_admin.assert_not_called()
        service._config_writer.write_postgres.assert_not_called()

    def test_complete_postgres_setup_fails_when_admin_creation_fails(self) -> None:
        settings = PostgresConnectionSettings(
            host="localhost",
            port=5432,
            database="noruj",
            user="admin",
            password="secret",
        )
        admin = AdminBootstrapInput(
            email="owner@example.com",
            full_name="Noruj Owner",
            password="VeryStrongPass123",
        )
        with patch(
            "app.application.services.database_setup_service.create_postgres_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (True, "PostgreSQL connection successful")
            create_provider.return_value = provider
            service = DatabaseSetupService()
            service._admin_bootstrap_service = Mock()
            service._admin_bootstrap_service.create_postgres_admin.return_value = (
                False,
                "Admin account already exists",
            )
            service._config_writer = Mock()
            result = service.complete_postgres_setup(settings=settings, admin=admin)
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Admin account already exists")
        self.assertIsNone(result.config_path)
        service._config_writer.write_postgres.assert_not_called()

    def test_complete_sqlite_setup_succeeds_after_connection_and_admin_creation(self) -> None:
        settings = SqliteConnectionSettings(file_path="./tmp/noruj-flow.db")
        admin = AdminBootstrapInput(
            email="owner@example.com",
            full_name="Noruj Owner",
            password="VeryStrongPass123",
        )
        with patch(
            "app.application.services.database_setup_service.create_sqlite_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (True, "SQLite connection successful")
            create_provider.return_value = provider
            service = DatabaseSetupService()
            service._admin_bootstrap_service = Mock()
            service._admin_bootstrap_service.create_sqlite_admin.return_value = (
                True,
                "Admin account created",
            )
            service._config_writer = Mock()
            service._config_writer.write_sqlite.return_value = Path("config.xml")
            result = service.complete_sqlite_setup(settings=settings, admin=admin)
        self.assertTrue(result.success)
        self.assertEqual(result.message, "Onboarding completed")
        self.assertEqual(result.config_path, "config.xml")
        service._admin_bootstrap_service.create_sqlite_admin.assert_called_once_with(
            settings,
            admin,
        )
        service._config_writer.write_sqlite.assert_called_once_with(settings)

    def test_complete_sqlite_setup_fails_when_connection_fails(self) -> None:
        settings = SqliteConnectionSettings(file_path="./tmp/noruj-flow.db")
        admin = AdminBootstrapInput(
            email="owner@example.com",
            full_name="Noruj Owner",
            password="VeryStrongPass123",
        )
        with patch(
            "app.application.services.database_setup_service.create_sqlite_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (False, "SQLite connection failed")
            create_provider.return_value = provider
            service = DatabaseSetupService()
            service._admin_bootstrap_service = Mock()
            service._config_writer = Mock()
            result = service.complete_sqlite_setup(settings=settings, admin=admin)
        self.assertFalse(result.success)
        self.assertEqual(result.message, "SQLite connection failed")
        self.assertIsNone(result.config_path)
        service._admin_bootstrap_service.create_sqlite_admin.assert_not_called()
        service._config_writer.write_sqlite.assert_not_called()

    def test_is_onboarding_completed_returns_config_reader_state(self) -> None:
        service = DatabaseSetupService()
        service._config_reader = Mock()
        service._config_reader.is_onboarding_completed.return_value = True
        self.assertTrue(service.is_onboarding_completed())
        service._config_reader.is_onboarding_completed.assert_called_once_with()
