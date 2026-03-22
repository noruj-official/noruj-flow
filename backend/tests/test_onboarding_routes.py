import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app.api.routes import onboarding
from app.api.schemas.onboarding import (
    PostgresConnectionRequest,
    RepositoryOpenRequest,
    RepositoryRegistrationRequest,
)


class OnboardingRoutesTests(unittest.TestCase):
    def test_status_reports_onboarding_completed_state(self) -> None:
        mock_service = Mock()
        mock_service.is_onboarding_completed.return_value = True
        with patch.object(onboarding, "database_setup_service", mock_service):
            response = onboarding.get_onboarding_status()
        self.assertTrue(response.onboarding_completed)
        mock_service.is_onboarding_completed.assert_called_once_with()

    def test_register_repository_routes_postgres_registration(self) -> None:
        payload = RepositoryRegistrationRequest(
            provider="postgres",
            postgres=PostgresConnectionRequest(
                host="localhost",
                port=5432,
                database="noruj",
                user="admin",
                password="secret",
            ),
        )
        registration_service = Mock()
        registration_service.register_postgres_repository.return_value = Mock(
            success=True,
            message="Repository service registered",
            repository_id="repo-1",
        )
        with patch.object(
            onboarding, "repository_registration_service", registration_service
        ):
            response = onboarding.register_repository(payload)
        self.assertTrue(response.success)
        self.assertEqual(response.provider, "postgres")
        self.assertEqual(response.message, "Repository service registered")
        self.assertEqual(response.repository_id, "repo-1")
        registration_service.register_postgres_repository.assert_called_once_with(
            onboarding.PostgresConnectionSettings(
                host="localhost",
                port=5432,
                database="noruj",
                user="admin",
                password="secret",
            )
        )

    def test_register_repository_raises_bad_request_for_missing_provider_payload(self) -> None:
        payload = RepositoryRegistrationRequest(provider="postgres")
        with self.assertRaises(HTTPException) as context:
            onboarding.register_repository(payload)
        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(context.exception.detail, "postgres payload is required")

    def test_list_repository_services_returns_available_services(self) -> None:
        registration_service = Mock()
        registration_service.list_repository_services.return_value = [
            onboarding.RepositoryServiceInfo(
                id="repo-1",
                provider="sqlite",
                name="metadata.db",
                is_active=True,
                created_at="2026-01-01T00:00:00+00:00",
                updated_at="2026-01-01T00:00:00+00:00",
                postgres=None,
                sqlite={"file_path": "./repo/metadata.db"},
            )
        ]
        with patch.object(onboarding, "repository_registration_service", registration_service):
            response = onboarding.list_repository_services()
        self.assertEqual(response.active_repository_id, "repo-1")
        self.assertEqual(len(response.services), 1)
        self.assertEqual(response.services[0].id, "repo-1")
        self.assertTrue(response.services[0].is_active)

    def test_open_repository_workspace_routes_request(self) -> None:
        payload = RepositoryOpenRequest(repository_id="repo-1")
        registration_service = Mock()
        registration_service.open_repository_workspace.return_value = Mock(
            success=True,
            message="Repository service registered",
            repository_id="repo-1",
        )
        with patch.object(onboarding, "repository_registration_service", registration_service):
            response = onboarding.open_repository_workspace(payload)
        self.assertTrue(response.success)
        self.assertEqual(response.repository_id, "repo-1")
        registration_service.open_repository_workspace.assert_called_once_with("repo-1")


if __name__ == "__main__":
    unittest.main()
