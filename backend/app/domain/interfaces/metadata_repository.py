from abc import ABC, abstractmethod

from app.domain.entities.etl_metadata import (
    MappingDefinition,
    SessionRecord,
    SourceDefinition,
    TargetDefinition,
    WorkflowDefinition,
)


class MetadataRepository(ABC):
    @abstractmethod
    def initialize(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def upsert_source(self, source: SourceDefinition) -> SourceDefinition:
        raise NotImplementedError

    @abstractmethod
    def get_source(self, source_id: str) -> SourceDefinition | None:
        raise NotImplementedError

    @abstractmethod
    def upsert_target(self, target: TargetDefinition) -> TargetDefinition:
        raise NotImplementedError

    @abstractmethod
    def get_target(self, target_id: str) -> TargetDefinition | None:
        raise NotImplementedError

    @abstractmethod
    def upsert_mapping(self, mapping: MappingDefinition) -> MappingDefinition:
        raise NotImplementedError

    @abstractmethod
    def get_mapping(self, mapping_id: str) -> MappingDefinition | None:
        raise NotImplementedError

    @abstractmethod
    def list_mappings(self) -> list[MappingDefinition]:
        raise NotImplementedError

    @abstractmethod
    def upsert_workflow(self, workflow: WorkflowDefinition) -> WorkflowDefinition:
        raise NotImplementedError

    @abstractmethod
    def get_workflow(self, workflow_id: str) -> WorkflowDefinition | None:
        raise NotImplementedError

    @abstractmethod
    def list_workflows(self) -> list[WorkflowDefinition]:
        raise NotImplementedError

    @abstractmethod
    def upsert_session(self, session: SessionRecord) -> SessionRecord:
        raise NotImplementedError

    @abstractmethod
    def get_session(self, session_id: str) -> SessionRecord | None:
        raise NotImplementedError

    @abstractmethod
    def list_sessions(self, workflow_id: str | None = None) -> list[SessionRecord]:
        raise NotImplementedError
