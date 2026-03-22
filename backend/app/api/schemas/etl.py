from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class SourceDefinitionRequest(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    configuration: dict[str, Any] = Field(default_factory=dict)


class TargetDefinitionRequest(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    configuration: dict[str, Any] = Field(default_factory=dict)


class TransformationStepRequest(BaseModel):
    id: str = Field(min_length=1)
    transformer_type: str = Field(min_length=1)
    options: dict[str, Any] = Field(default_factory=dict)


class PipelineNodeRequest(BaseModel):
    id: str = Field(min_length=1)
    node_type: Literal["source", "transformation", "target"]
    label: str = Field(min_length=1)


class PipelineLinkRequest(BaseModel):
    source_node_id: str = Field(min_length=1)
    target_node_id: str = Field(min_length=1)


class PipelineDefinitionRequest(BaseModel):
    nodes: list[PipelineNodeRequest] = Field(default_factory=list)
    links: list[PipelineLinkRequest] = Field(default_factory=list)


class MappingUpsertRequest(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    source: SourceDefinitionRequest
    target: TargetDefinitionRequest
    field_map: dict[str, str] = Field(default_factory=dict)
    transformations: list[TransformationStepRequest] = Field(default_factory=list)
    pipeline: PipelineDefinitionRequest = Field(default_factory=PipelineDefinitionRequest)


class SourceDefinitionResponse(BaseModel):
    id: str
    name: str
    kind: str
    configuration: dict[str, Any]


class TargetDefinitionResponse(BaseModel):
    id: str
    name: str
    kind: str
    configuration: dict[str, Any]


class TransformationStepResponse(BaseModel):
    id: str
    transformer_type: str
    options: dict[str, Any]


class PipelineNodeResponse(BaseModel):
    id: str
    node_type: Literal["source", "transformation", "target"]
    label: str


class PipelineLinkResponse(BaseModel):
    source_node_id: str
    target_node_id: str


class PipelineDefinitionResponse(BaseModel):
    nodes: list[PipelineNodeResponse]
    links: list[PipelineLinkResponse]


class MappingResponse(BaseModel):
    id: str
    name: str
    source_id: str
    target_id: str
    source: SourceDefinitionResponse
    target: TargetDefinitionResponse
    field_map: dict[str, str]
    transformations: list[TransformationStepResponse]
    pipeline: PipelineDefinitionResponse


class WorkflowTaskRequest(BaseModel):
    id: str = Field(min_length=1)
    task_type: Literal["start", "mapping", "end"]
    mapping_id: str | None = None
    next_task_ids: list[str] = Field(default_factory=list)
    session_context: dict[str, Any] = Field(default_factory=dict)


class WorkflowUpsertRequest(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    is_active: bool = True
    tasks: list[WorkflowTaskRequest] = Field(default_factory=list)


class WorkflowTaskResponse(BaseModel):
    id: str
    task_type: Literal["start", "mapping", "end"]
    mapping_id: str | None = None
    next_task_ids: list[str]
    session_context: dict[str, Any]


class WorkflowResponse(BaseModel):
    id: str
    name: str
    is_active: bool
    mapping_ids: list[str]
    tasks: list[WorkflowTaskResponse]


class SessionLogResponse(BaseModel):
    timestamp: datetime
    level: str
    message: str


class SessionResponse(BaseModel):
    id: str
    workflow_id: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    metrics: dict[str, Any]
    logs: list[SessionLogResponse]


class SessionStartRequest(BaseModel):
    workflow_id: str = Field(min_length=1)


class SessionCompleteRequest(BaseModel):
    status: str = Field(min_length=1)
    metrics: dict[str, str | int | float] = Field(default_factory=dict)


class WorkflowExecutionRequest(BaseModel):
    workflow_id: str = Field(min_length=1)
    mapping_payloads: dict[str, Any] = Field(default_factory=dict)
    session_context: dict[str, Any] = Field(default_factory=dict)
    pipeline_snapshots: dict[str, PipelineDefinitionRequest] = Field(default_factory=dict)


class WorkflowExecutionResponse(BaseModel):
    success: bool
    status: str
    session: SessionResponse
    mapping_output_counts: dict[str, int]
