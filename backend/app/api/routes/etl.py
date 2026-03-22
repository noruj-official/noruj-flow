from fastapi import APIRouter, HTTPException

from app.api.schemas.etl import (
    MappingResponse,
    MappingUpsertRequest,
    SessionCompleteRequest,
    SessionResponse,
    SessionStartRequest,
    WorkflowExecutionRequest,
    WorkflowExecutionResponse,
    WorkflowResponse,
    WorkflowUpsertRequest,
)
from app.application.services.etl_integration_service import EtlIntegrationService
from app.application.services.domain_repository_service import DomainRepositoryService
from app.application.services.repository_runtime_service import repository_runtime_service
from app.application.services.transformation_service import build_transformation_pipeline
from app.domain.entities.etl_metadata import (
    MappingDefinition,
    PipelineDefinition,
    PipelineLink,
    PipelineNode,
    SessionLog,
    SessionRecord,
    SourceDefinition,
    TargetDefinition,
    TransformationStep,
    WorkflowDefinition,
    WorkflowTask,
)


router = APIRouter(prefix="/etl", tags=["etl"])


@router.post("/mappings", response_model=MappingResponse)
def upsert_mapping(payload: MappingUpsertRequest) -> MappingResponse:
    repository_service = repository_runtime_service.get_repository_service()
    source = SourceDefinition(
        id=payload.source.id,
        name=payload.source.name,
        kind=payload.source.kind,
        configuration=payload.source.configuration,
    )
    target = TargetDefinition(
        id=payload.target.id,
        name=payload.target.name,
        kind=payload.target.kind,
        configuration=payload.target.configuration,
    )
    repository_service.upsert_source(source)
    repository_service.upsert_target(target)
    mapping = repository_service.upsert_mapping(
        MappingDefinition(
            id=payload.id,
            name=payload.name,
            source_id=source.id,
            target_id=target.id,
            field_map=payload.field_map,
            transformation_steps=[
                TransformationStep(
                    id=step.id,
                    transformer_type=step.transformer_type,
                    options=step.options,
                )
                for step in payload.transformations
            ],
            pipeline=PipelineDefinition(
                nodes=[
                    PipelineNode(
                        id=node.id,
                        node_type=node.node_type,
                        label=node.label,
                    )
                    for node in payload.pipeline.nodes
                ],
                links=[
                    PipelineLink(
                        source_node_id=link.source_node_id,
                        target_node_id=link.target_node_id,
                    )
                    for link in payload.pipeline.links
                ],
            ),
        )
    )
    return _to_mapping_response(mapping, repository_service)


@router.get("/mappings", response_model=list[MappingResponse])
def list_mappings() -> list[MappingResponse]:
    repository_service = repository_runtime_service.get_repository_service()
    return [
        _to_mapping_response(mapping, repository_service)
        for mapping in repository_service.list_mappings()
    ]


@router.get("/mappings/{mapping_id}", response_model=MappingResponse)
def get_mapping(mapping_id: str) -> MappingResponse:
    repository_service = repository_runtime_service.get_repository_service()
    mapping = repository_service.get_mapping(mapping_id)
    if mapping is None:
        raise HTTPException(status_code=404, detail="mapping was not found")
    return _to_mapping_response(mapping, repository_service)


@router.post("/workflows", response_model=WorkflowResponse)
def upsert_workflow(payload: WorkflowUpsertRequest) -> WorkflowResponse:
    repository_service = repository_runtime_service.get_repository_service()
    mapping_ids = [task.mapping_id for task in payload.tasks if task.mapping_id]
    workflow = repository_service.upsert_workflow(
        WorkflowDefinition(
            id=payload.id,
            name=payload.name,
            mapping_ids=mapping_ids,
            tasks=[
                WorkflowTask(
                    id=task.id,
                    task_type=task.task_type,
                    mapping_id=task.mapping_id,
                    next_task_ids=list(task.next_task_ids),
                    session_context=dict(task.session_context),
                )
                for task in payload.tasks
            ],
            is_active=payload.is_active,
        )
    )
    return _to_workflow_response(workflow)


@router.get("/workflows", response_model=list[WorkflowResponse])
def list_workflows() -> list[WorkflowResponse]:
    repository_service = repository_runtime_service.get_repository_service()
    return [
        _to_workflow_response(workflow) for workflow in repository_service.list_workflows()
    ]


@router.get("/workflows/{workflow_id}", response_model=WorkflowResponse)
def get_workflow(workflow_id: str) -> WorkflowResponse:
    repository_service = repository_runtime_service.get_repository_service()
    workflow = repository_service.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail="workflow was not found")
    return _to_workflow_response(workflow)


@router.post("/sessions/start", response_model=SessionResponse)
def start_session(payload: SessionStartRequest) -> SessionResponse:
    repository_service = repository_runtime_service.get_repository_service()
    session = repository_service.start_session(payload.workflow_id)
    return _to_session_response(session)


@router.post("/sessions/{session_id}/complete", response_model=SessionResponse)
def complete_session(session_id: str, payload: SessionCompleteRequest) -> SessionResponse:
    repository_service = repository_runtime_service.get_repository_service()
    try:
        session = repository_service.finish_session(
            session_id=session_id,
            status=payload.status,
            metrics=payload.metrics,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _to_session_response(session)


@router.get("/sessions/{session_id}", response_model=SessionResponse)
def get_session(session_id: str) -> SessionResponse:
    repository_service = repository_runtime_service.get_repository_service()
    session = repository_service.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="session was not found")
    return _to_session_response(session)


@router.get("/sessions", response_model=list[SessionResponse])
def list_sessions(workflow_id: str | None = None) -> list[SessionResponse]:
    repository_service = repository_runtime_service.get_repository_service()
    sessions = repository_service.list_sessions(workflow_id=workflow_id)
    return [_to_session_response(session) for session in sessions]


@router.post("/execute", response_model=WorkflowExecutionResponse)
def execute_workflow(payload: WorkflowExecutionRequest) -> WorkflowExecutionResponse:
    repository_service = repository_runtime_service.get_repository_service()
    integration_service = EtlIntegrationService(
        repository_service=repository_service,
        pipeline=build_transformation_pipeline(),
    )
    result = integration_service.execute_workflow(
        workflow_id=payload.workflow_id,
        mapping_payloads=payload.mapping_payloads,
        session_context={
            **payload.session_context,
            "pipeline_snapshots": {
                mapping_id: {
                    "nodes": [
                        {
                            "id": node.id,
                            "node_type": node.node_type,
                            "label": node.label,
                        }
                        for node in pipeline.nodes
                    ],
                    "links": [
                        {
                            "source_node_id": link.source_node_id,
                            "target_node_id": link.target_node_id,
                        }
                        for link in pipeline.links
                    ],
                }
                for mapping_id, pipeline in payload.pipeline_snapshots.items()
            },
        },
    )
    session = repository_service.get_session(result.session_id)
    if session is None:
        raise HTTPException(status_code=500, detail="execution session was not persisted")
    return WorkflowExecutionResponse(
        success=result.success,
        status=result.status,
        session=_to_session_response(session),
        mapping_output_counts=result.mapping_output_counts,
    )


def _to_mapping_response(
    mapping: MappingDefinition,
    repository_service: DomainRepositoryService,
) -> MappingResponse:
    source = repository_service.get_source(mapping.source_id)
    target = repository_service.get_target(mapping.target_id)
    if source is None or target is None:
        raise HTTPException(status_code=500, detail="mapping source or target was not found")
    return MappingResponse(
        id=mapping.id,
        name=mapping.name,
        source_id=mapping.source_id,
        target_id=mapping.target_id,
        source={
            "id": source.id,
            "name": source.name,
            "kind": source.kind,
            "configuration": source.configuration,
        },
        target={
            "id": target.id,
            "name": target.name,
            "kind": target.kind,
            "configuration": target.configuration,
        },
        field_map=mapping.field_map,
        transformations=[
            {
                "id": step.id,
                "transformer_type": step.transformer_type,
                "options": step.options,
            }
            for step in mapping.transformation_steps
        ],
        pipeline={
            "nodes": [
                {
                    "id": node.id,
                    "node_type": node.node_type,
                    "label": node.label,
                }
                for node in mapping.pipeline.nodes
            ],
            "links": [
                {
                    "source_node_id": link.source_node_id,
                    "target_node_id": link.target_node_id,
                }
                for link in mapping.pipeline.links
            ],
        },
    )


def _to_workflow_response(workflow: WorkflowDefinition) -> WorkflowResponse:
    return WorkflowResponse(
        id=workflow.id,
        name=workflow.name,
        is_active=workflow.is_active,
        mapping_ids=workflow.mapping_ids,
        tasks=[
            {
                "id": task.id,
                "task_type": task.task_type,
                "mapping_id": task.mapping_id,
                "next_task_ids": task.next_task_ids,
                "session_context": task.session_context,
            }
            for task in workflow.tasks
        ],
    )


def _to_session_response(session: SessionRecord) -> SessionResponse:
    return SessionResponse(
        id=session.id,
        workflow_id=session.workflow_id,
        status=session.status,
        started_at=session.started_at,
        finished_at=session.finished_at,
        metrics=session.metrics,
        logs=[_to_log_response(log) for log in session.logs],
    )


def _to_log_response(log: SessionLog) -> dict[str, object]:
    return {
        "timestamp": log.timestamp,
        "level": log.level,
        "message": log.message,
    }
