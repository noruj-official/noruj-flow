from datetime import UTC, datetime
from uuid import uuid4

from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)
from app.domain.entities.etl_metadata import (
    MappingDefinition,
    SessionLog,
    SessionRecord,
    SourceDefinition,
    TargetDefinition,
    WorkflowDefinition,
)
from app.domain.interfaces.metadata_repository import MetadataRepository
from app.infrastructure.repositories.factory import create_metadata_repository


class DomainRepositoryService:
    def __init__(self, repository: MetadataRepository) -> None:
        self._repository = repository
        self._repository.initialize()

    @classmethod
    def from_provider(
        cls,
        provider: str,
        postgres: PostgresConnectionSettings | None = None,
        sqlite: SqliteConnectionSettings | None = None,
    ) -> "DomainRepositoryService":
        repository = create_metadata_repository(
            provider=provider,
            postgres=postgres,
            sqlite=sqlite,
        )
        return cls(repository)

    def upsert_source(self, source: SourceDefinition) -> SourceDefinition:
        return self._repository.upsert_source(source)

    def get_source(self, source_id: str) -> SourceDefinition | None:
        return self._repository.get_source(source_id)

    def upsert_target(self, target: TargetDefinition) -> TargetDefinition:
        return self._repository.upsert_target(target)

    def get_target(self, target_id: str) -> TargetDefinition | None:
        return self._repository.get_target(target_id)

    def upsert_mapping(self, mapping: MappingDefinition) -> MappingDefinition:
        return self._repository.upsert_mapping(mapping)

    def get_mapping(self, mapping_id: str) -> MappingDefinition | None:
        return self._repository.get_mapping(mapping_id)

    def list_mappings(self) -> list[MappingDefinition]:
        return self._repository.list_mappings()

    def upsert_workflow(self, workflow: WorkflowDefinition) -> WorkflowDefinition:
        return self._repository.upsert_workflow(workflow)

    def get_workflow(self, workflow_id: str) -> WorkflowDefinition | None:
        return self._repository.get_workflow(workflow_id)

    def list_workflows(self) -> list[WorkflowDefinition]:
        return self._repository.list_workflows()

    def start_session(self, workflow_id: str) -> SessionRecord:
        session = SessionRecord(
            id=str(uuid4()),
            workflow_id=workflow_id,
            status="running",
            started_at=datetime.now(UTC),
        )
        return self._repository.upsert_session(session)

    def finish_session(
        self,
        session_id: str,
        status: str,
        metrics: dict[str, str | int | float],
        logs: list[SessionLog] | None = None,
    ) -> SessionRecord:
        current_session = self._repository.get_session(session_id)
        if current_session is None:
            raise ValueError(f"Session {session_id} was not found")
        completed_session = SessionRecord(
            id=current_session.id,
            workflow_id=current_session.workflow_id,
            status=status,
            started_at=current_session.started_at,
            finished_at=datetime.now(UTC),
            metrics=dict(metrics),
            logs=list(logs) if logs is not None else list(current_session.logs),
        )
        return self._repository.upsert_session(completed_session)

    def get_session(self, session_id: str) -> SessionRecord | None:
        return self._repository.get_session(session_id)

    def list_sessions(self, workflow_id: str | None = None) -> list[SessionRecord]:
        return self._repository.list_sessions(workflow_id=workflow_id)
