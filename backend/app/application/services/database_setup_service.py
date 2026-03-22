import os
from dataclasses import dataclass
from pathlib import Path

from app.application.services.admin_bootstrap_service import AdminBootstrapService
from app.application.services.config_reader_service import ConfigReaderService
from app.application.services.config_writer_service import ConfigWriterService
from app.application.services.encryption_service import EncryptionService
from app.domain.entities.admin_account import AdminBootstrapInput
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)
from app.infrastructure.providers.factory import (
    create_postgres_provider,
    create_sqlite_provider,
)


@dataclass(frozen=True)
class SetupCompletionResult:
    success: bool
    message: str
    config_path: str | None = None


class DatabaseSetupService:
    def __init__(self) -> None:
        encryption_secret = os.getenv("NORUJ_FLOW_CONFIG_SECRET", "noruj-flow-default-secret")
        output_path = Path(__file__).resolve().parents[4] / "config.xml"
        encryption_service = EncryptionService(encryption_secret)
        self._config_writer = ConfigWriterService(encryption_service, output_path)
        self._config_reader = ConfigReaderService(output_path)
        self._admin_bootstrap_service = AdminBootstrapService()

    def test_postgres_connection(self, settings: PostgresConnectionSettings) -> tuple[bool, str]:
        provider = create_postgres_provider(settings)
        return provider.test_connection()

    def test_sqlite_connection(self, settings: SqliteConnectionSettings) -> tuple[bool, str]:
        provider = create_sqlite_provider(settings)
        return provider.test_connection()

    def is_onboarding_completed(self) -> bool:
        return self._config_reader.is_onboarding_completed()

    def complete_postgres_setup(
        self,
        settings: PostgresConnectionSettings,
        admin: AdminBootstrapInput,
    ) -> SetupCompletionResult:
        success, message = self.test_postgres_connection(settings)
        if not success:
            return SetupCompletionResult(success=False, message=message)
        success, message = self._admin_bootstrap_service.create_postgres_admin(settings, admin)
        if not success:
            return SetupCompletionResult(success=False, message=message)
        config_path = self._config_writer.write_postgres(settings)
        return SetupCompletionResult(
            success=True,
            message="Onboarding completed",
            config_path=str(config_path),
        )

    def complete_sqlite_setup(
        self,
        settings: SqliteConnectionSettings,
        admin: AdminBootstrapInput,
    ) -> SetupCompletionResult:
        success, message = self.test_sqlite_connection(settings)
        if not success:
            return SetupCompletionResult(success=False, message=message)
        success, message = self._admin_bootstrap_service.create_sqlite_admin(settings, admin)
        if not success:
            return SetupCompletionResult(success=False, message=message)
        config_path = self._config_writer.write_sqlite(settings)
        return SetupCompletionResult(
            success=True,
            message="Onboarding completed",
            config_path=str(config_path),
        )
