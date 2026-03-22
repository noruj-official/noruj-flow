from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class SourceDefinition:
    id: str
    name: str
    kind: str
    configuration: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TargetDefinition:
    id: str
    name: str
    kind: str
    configuration: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TransformationStep:
    id: str
    transformer_type: str
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PipelineNode:
    id: str
    node_type: str
    label: str


@dataclass(frozen=True)
class PipelineLink:
    source_node_id: str
    target_node_id: str


@dataclass(frozen=True)
class PipelineDefinition:
    nodes: list[PipelineNode] = field(default_factory=list)
    links: list[PipelineLink] = field(default_factory=list)


@dataclass(frozen=True)
class MappingDefinition:
    id: str
    name: str
    source_id: str
    target_id: str
    field_map: dict[str, str] = field(default_factory=dict)
    transformation_steps: list[TransformationStep] = field(default_factory=list)
    pipeline: PipelineDefinition = field(default_factory=PipelineDefinition)


@dataclass(frozen=True)
class WorkflowTask:
    id: str
    task_type: str
    mapping_id: str | None = None
    next_task_ids: list[str] = field(default_factory=list)
    session_context: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkflowDefinition:
    id: str
    name: str
    mapping_ids: list[str] = field(default_factory=list)
    tasks: list[WorkflowTask] = field(default_factory=list)
    is_active: bool = True


@dataclass(frozen=True)
class SessionLog:
    timestamp: datetime
    level: str
    message: str


@dataclass(frozen=True)
class SessionRecord:
    id: str
    workflow_id: str
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    logs: list[SessionLog] = field(default_factory=list)
