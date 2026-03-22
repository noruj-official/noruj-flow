import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.application.services.domain_repository_service import DomainRepositoryService
from app.application.services.encryption_service import EncryptionService
from app.application.services.repository_runtime_service import repository_runtime_service
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)
from app.infrastructure.providers.factory import (
    create_postgres_provider,
    create_sqlite_provider,
)


@dataclass(frozen=True)
class RepositoryRegistrationResult:
    success: bool
    message: str
    repository_id: str | None = None


@dataclass(frozen=True)
class RepositoryServiceInfo:
    id: str
    provider: str
    name: str
    is_active: bool
    created_at: str
    updated_at: str
    postgres: dict[str, str | int] | None = None
    sqlite: dict[str, str] | None = None


@dataclass(frozen=True)
class RepositoryOpenResult:
    success: bool
    message: str
    repository_id: str | None = None


class RepositoryRegistrationService:
    def __init__(self, catalog_path: Path | None = None) -> None:
        self._repository_service: DomainRepositoryService | None = None
        self._registered_provider: str | None = None
        self._catalog_path = (
            catalog_path
            if catalog_path is not None
            else Path(__file__).resolve().parents[4] / "tmp" / "repository_services.json"
        )
        encryption_secret = os.getenv("NORUJ_FLOW_CONFIG_SECRET", "noruj-flow-default-secret")
        self._encryption_service = EncryptionService(encryption_secret)

    def get_repository_service(self) -> DomainRepositoryService:
        if self._repository_service is not None:
            return self._repository_service
        return repository_runtime_service.get_repository_service()

    def register_postgres_repository(
        self, settings: PostgresConnectionSettings
    ) -> RepositoryRegistrationResult:
        provider = create_postgres_provider(settings)
        success, message = provider.test_connection()
        if not success:
            return RepositoryRegistrationResult(success=False, message=message)
        return self._register_repository(provider="postgres", postgres=settings, sqlite=None)

    def register_sqlite_repository(
        self, settings: SqliteConnectionSettings
    ) -> RepositoryRegistrationResult:
        provider = create_sqlite_provider(settings)
        success, message = provider.test_connection()
        if not success:
            return RepositoryRegistrationResult(success=False, message=message)
        return self._register_repository(provider="sqlite", postgres=None, sqlite=settings)

    def list_repository_services(self) -> list[RepositoryServiceInfo]:
        catalog = self._read_catalog()
        active_repository_id = catalog.get("active_repository_id")
        raw_services = catalog.get("services", [])
        if not isinstance(raw_services, list):
            return []
        services: list[RepositoryServiceInfo] = []
        for raw in raw_services:
            if not isinstance(raw, dict):
                continue
            service_id = str(raw.get("id", "")).strip()
            provider = str(raw.get("provider", "")).strip()
            name = str(raw.get("name", "")).strip()
            created_at = str(raw.get("created_at", "")).strip()
            updated_at = str(raw.get("updated_at", "")).strip()
            if not service_id or provider not in {"postgres", "sqlite"} or not name:
                continue
            postgres = None
            sqlite = None
            if provider == "postgres":
                postgres_payload = raw.get("postgres")
                if isinstance(postgres_payload, dict):
                    postgres = {
                        "host": str(postgres_payload.get("host", "")),
                        "port": int(postgres_payload.get("port", 0)),
                        "database": str(postgres_payload.get("database", "")),
                        "user": str(postgres_payload.get("user", "")),
                    }
            if provider == "sqlite":
                sqlite_payload = raw.get("sqlite")
                if isinstance(sqlite_payload, dict):
                    sqlite = {"file_path": str(sqlite_payload.get("file_path", ""))}
            services.append(
                RepositoryServiceInfo(
                    id=service_id,
                    provider=provider,
                    name=name,
                    is_active=service_id == active_repository_id,
                    created_at=created_at,
                    updated_at=updated_at,
                    postgres=postgres,
                    sqlite=sqlite,
                )
            )
        return sorted(services, key=lambda service: service.updated_at, reverse=True)

    def open_repository_workspace(self, repository_id: str) -> RepositoryOpenResult:
        catalog = self._read_catalog()
        raw_services = catalog.get("services", [])
        if not isinstance(raw_services, list):
            return RepositoryOpenResult(
                success=False,
                message="Repository workspace was not found",
            )
        for raw in raw_services:
            if not isinstance(raw, dict):
                continue
            if str(raw.get("id", "")) != repository_id:
                continue
            provider = str(raw.get("provider", "")).strip()
            try:
                if provider == "postgres":
                    postgres_payload = raw.get("postgres")
                    if not isinstance(postgres_payload, dict):
                        raise ValueError("postgres repository settings are not available")
                    encrypted_password = str(postgres_payload.get("password_encrypted", ""))
                    if not encrypted_password:
                        raise ValueError("postgres repository password is not available")
                    postgres = PostgresConnectionSettings(
                        host=str(postgres_payload.get("host", "")),
                        port=int(postgres_payload.get("port", 0)),
                        database=str(postgres_payload.get("database", "")),
                        user=str(postgres_payload.get("user", "")),
                        password=self._encryption_service.decrypt(encrypted_password),
                    )
                    registration = self._register_repository(
                        provider="postgres",
                        postgres=postgres,
                        sqlite=None,
                        existing_repository_id=repository_id,
                    )
                    return RepositoryOpenResult(
                        success=registration.success,
                        message=registration.message,
                        repository_id=registration.repository_id,
                    )
                if provider == "sqlite":
                    sqlite_payload = raw.get("sqlite")
                    if not isinstance(sqlite_payload, dict):
                        raise ValueError("sqlite repository settings are not available")
                    sqlite = SqliteConnectionSettings(
                        file_path=str(sqlite_payload.get("file_path", "")),
                    )
                    registration = self._register_repository(
                        provider="sqlite",
                        postgres=None,
                        sqlite=sqlite,
                        existing_repository_id=repository_id,
                    )
                    return RepositoryOpenResult(
                        success=registration.success,
                        message=registration.message,
                        repository_id=registration.repository_id,
                    )
                return RepositoryOpenResult(
                    success=False,
                    message="Repository workspace provider is not supported",
                )
            except Exception as exc:
                return RepositoryOpenResult(
                    success=False,
                    message=f"Repository workspace open failed: {exc}",
                )
        return RepositoryOpenResult(
            success=False,
            message="Repository workspace was not found",
        )

    def _register_repository(
        self,
        provider: str,
        postgres: PostgresConnectionSettings | None = None,
        sqlite: SqliteConnectionSettings | None = None,
        existing_repository_id: str | None = None,
    ) -> RepositoryRegistrationResult:
        try:
            self._repository_service = DomainRepositoryService.from_provider(
                provider=provider,
                postgres=postgres,
                sqlite=sqlite,
            )
            repository_runtime_service.set_repository_service(self._repository_service)
            self._registered_provider = provider
        except Exception as exc:
            return RepositoryRegistrationResult(
                success=False,
                message=f"Repository registration failed: {exc}",
            )
        repository_id = self._persist_repository(
            provider=provider,
            postgres=postgres,
            sqlite=sqlite,
            existing_repository_id=existing_repository_id,
        )
        return RepositoryRegistrationResult(
            success=True,
            message="Repository service registered",
            repository_id=repository_id,
        )

    def _persist_repository(
        self,
        provider: str,
        postgres: PostgresConnectionSettings | None,
        sqlite: SqliteConnectionSettings | None,
        existing_repository_id: str | None = None,
    ) -> str:
        catalog = self._read_catalog()
        raw_services = catalog.get("services", [])
        services = raw_services if isinstance(raw_services, list) else []
        repository_id = existing_repository_id or str(uuid4())
        now = datetime.now(UTC).isoformat()
        service_record = self._build_service_record(
            repository_id=repository_id,
            provider=provider,
            postgres=postgres,
            sqlite=sqlite,
            created_at=now,
            updated_at=now,
        )
        updated_services: list[dict[str, object]] = []
        for raw in services:
            if not isinstance(raw, dict):
                continue
            if str(raw.get("id", "")) == repository_id:
                existing_created_at = str(raw.get("created_at", "")).strip()
                if existing_created_at:
                    service_record["created_at"] = existing_created_at
                updated_services.append(service_record)
            else:
                updated_services.append(raw)
        if not any(str(item.get("id", "")) == repository_id for item in updated_services):
            updated_services.append(service_record)
        catalog["active_repository_id"] = repository_id
        catalog["services"] = updated_services
        self._write_catalog(catalog)
        return repository_id

    def _build_service_record(
        self,
        repository_id: str,
        provider: str,
        postgres: PostgresConnectionSettings | None,
        sqlite: SqliteConnectionSettings | None,
        created_at: str,
        updated_at: str,
    ) -> dict[str, object]:
        if provider == "postgres":
            if postgres is None:
                raise ValueError("postgres settings are required")
            return {
                "id": repository_id,
                "provider": "postgres",
                "name": f"{postgres.database}@{postgres.host}:{postgres.port}",
                "created_at": created_at,
                "updated_at": updated_at,
                "postgres": {
                    "host": postgres.host,
                    "port": postgres.port,
                    "database": postgres.database,
                    "user": postgres.user,
                    "password_encrypted": self._encryption_service.encrypt(postgres.password),
                },
            }
        if provider == "sqlite":
            if sqlite is None:
                raise ValueError("sqlite settings are required")
            return {
                "id": repository_id,
                "provider": "sqlite",
                "name": Path(sqlite.file_path).name,
                "created_at": created_at,
                "updated_at": updated_at,
                "sqlite": {"file_path": sqlite.file_path},
            }
        raise ValueError(f"Unsupported provider: {provider}")

    def _read_catalog(self) -> dict[str, object]:
        if not self._catalog_path.exists():
            return {"active_repository_id": None, "services": []}
        raw = json.loads(self._catalog_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {"active_repository_id": None, "services": []}
        return raw

    def _write_catalog(self, catalog: dict[str, object]) -> None:
        self._catalog_path.parent.mkdir(parents=True, exist_ok=True)
        self._catalog_path.write_text(
            json.dumps(catalog, indent=2),
            encoding="utf-8",
        )
