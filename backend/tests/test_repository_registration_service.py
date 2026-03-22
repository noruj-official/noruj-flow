import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from app.application.services.repository_registration_service import (
    RepositoryRegistrationService,
)
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)


class RepositoryRegistrationServiceTests(TestCase):
    def test_register_postgres_repository_succeeds_after_connectivity_validation(self) -> None:
        settings = PostgresConnectionSettings(
            host="localhost",
            port=5432,
            database="noruj",
            user="admin",
            password="secret",
        )
        with patch(
            "app.application.services.repository_registration_service.create_postgres_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (True, "PostgreSQL connection successful")
            create_provider.return_value = provider
            with patch(
                "app.application.services.repository_registration_service.DomainRepositoryService.from_provider"
            ) as from_provider:
                from_provider.return_value = Mock()
                service = RepositoryRegistrationService()
                result = service.register_postgres_repository(settings)
        self.assertTrue(result.success)
        self.assertEqual(result.message, "Repository service registered")
        self.assertIsNotNone(result.repository_id)
        from_provider.assert_called_once_with(
            provider="postgres",
            postgres=settings,
            sqlite=None,
        )

    def test_register_sqlite_repository_fails_when_connectivity_validation_fails(self) -> None:
        settings = SqliteConnectionSettings(file_path="./invalid/repository.db")
        with patch(
            "app.application.services.repository_registration_service.create_sqlite_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (False, "SQLite connection failed")
            create_provider.return_value = provider
            with patch(
                "app.application.services.repository_registration_service.DomainRepositoryService.from_provider"
            ) as from_provider:
                service = RepositoryRegistrationService()
                result = service.register_sqlite_repository(settings)
        self.assertFalse(result.success)
        self.assertEqual(result.message, "SQLite connection failed")
        from_provider.assert_not_called()

    def test_register_sqlite_repository_fails_when_registration_raises_error(self) -> None:
        settings = SqliteConnectionSettings(file_path="./repo/metadata.db")
        with patch(
            "app.application.services.repository_registration_service.create_sqlite_provider"
        ) as create_provider:
            provider = Mock()
            provider.test_connection.return_value = (True, "SQLite connection successful")
            create_provider.return_value = provider
            with patch(
                "app.application.services.repository_registration_service.DomainRepositoryService.from_provider"
            ) as from_provider:
                from_provider.side_effect = RuntimeError("registration failed")
                service = RepositoryRegistrationService()
                result = service.register_sqlite_repository(settings)
        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Repository registration failed: registration failed",
        )

    def test_register_repository_persists_service_and_lists_details(self) -> None:
        settings = SqliteConnectionSettings(file_path="./repo/metadata.db")
        with tempfile.TemporaryDirectory() as temp_dir:
            catalog_path = (
                Path(temp_dir) / f"repository_services_{uuid4().hex}" / "repository_services.json"
            )
            with patch(
                "app.application.services.repository_registration_service.create_sqlite_provider"
            ) as create_provider:
                provider = Mock()
                provider.test_connection.return_value = (True, "SQLite connection successful")
                create_provider.return_value = provider
                with patch(
                    "app.application.services.repository_registration_service.DomainRepositoryService.from_provider"
                ) as from_provider:
                    from_provider.return_value = Mock()
                    service = RepositoryRegistrationService(catalog_path=catalog_path)
                    registration = service.register_sqlite_repository(settings)
            listed = service.list_repository_services()
        self.assertTrue(registration.success)
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0].provider, "sqlite")
        self.assertEqual(listed[0].sqlite, {"file_path": "./repo/metadata.db"})
        self.assertTrue(listed[0].is_active)
        self.assertIsNotNone(registration.repository_id)

    def test_open_repository_workspace_reuses_persisted_postgres_settings(self) -> None:
        settings = PostgresConnectionSettings(
            host="localhost",
            port=5432,
            database="noruj",
            user="admin",
            password="secret",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            catalog_path = (
                Path(temp_dir) / f"repository_services_{uuid4().hex}" / "repository_services.json"
            )
            with patch(
                "app.application.services.repository_registration_service.create_postgres_provider"
            ) as create_provider:
                provider = Mock()
                provider.test_connection.return_value = (True, "PostgreSQL connection successful")
                create_provider.return_value = provider
                with patch(
                    "app.application.services.repository_registration_service.DomainRepositoryService.from_provider"
                ) as from_provider:
                    from_provider.return_value = Mock()
                    service = RepositoryRegistrationService(catalog_path=catalog_path)
                    registration = service.register_postgres_repository(settings)
                    opened = service.open_repository_workspace(registration.repository_id or "")
        self.assertTrue(opened.success)
        self.assertEqual(opened.repository_id, registration.repository_id)
        self.assertGreaterEqual(from_provider.call_count, 2)
        open_call = from_provider.call_args_list[-1]
        self.assertEqual(open_call.kwargs["provider"], "postgres")
        self.assertEqual(open_call.kwargs["postgres"].password, "secret")

    def test_list_repository_services_hides_postgres_password(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            catalog_path = Path(temp_dir) / "repository_services.json"
            catalog_path.parent.mkdir(parents=True, exist_ok=True)
            catalog_path.write_text(
                json.dumps(
                    {
                        "active_repository_id": "repo-1",
                        "services": [
                            {
                                "id": "repo-1",
                                "provider": "postgres",
                                "name": "noruj@localhost:5432",
                                "created_at": "2026-01-01T00:00:00+00:00",
                                "updated_at": "2026-01-01T00:00:00+00:00",
                                "postgres": {
                                    "host": "localhost",
                                    "port": 5432,
                                    "database": "noruj",
                                    "user": "admin",
                                    "password_encrypted": "abc123",
                                },
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            service = RepositoryRegistrationService(catalog_path=catalog_path)
            listed = service.list_repository_services()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0].postgres, {
            "host": "localhost",
            "port": 5432,
            "database": "noruj",
            "user": "admin",
        })
