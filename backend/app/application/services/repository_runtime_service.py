from pathlib import Path

from app.application.services.domain_repository_service import DomainRepositoryService
from app.domain.entities.database_config import SqliteConnectionSettings


class RepositoryRuntimeService:
    def __init__(self) -> None:
        self._repository_service: DomainRepositoryService | None = None

    def set_repository_service(self, repository_service: DomainRepositoryService) -> None:
        self._repository_service = repository_service

    def get_repository_service(self) -> DomainRepositoryService:
        if self._repository_service is None:
            default_path = Path(__file__).resolve().parents[3] / "tmp" / "runtime_metadata.db"
            self._repository_service = DomainRepositoryService.from_provider(
                provider="sqlite",
                sqlite=SqliteConnectionSettings(file_path=str(default_path)),
            )
        return self._repository_service


repository_runtime_service = RepositoryRuntimeService()
