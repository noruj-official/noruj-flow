from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from app.application.services.domain_repository_service import DomainRepositoryService
from app.application.services.transformation_pipeline import TransformationPipeline
from app.domain.entities.etl_metadata import SessionLog, TransformationStep, WorkflowTask
from app.domain.entities.transformation import TransformationRequest


@dataclass(frozen=True)
class EtlExecutionResult:
    success: bool
    session_id: str
    status: str
    metrics: dict[str, Any]
    logs: list[SessionLog]
    mapping_output_counts: dict[str, int]


class EtlIntegrationService:
    def __init__(
        self,
        repository_service: DomainRepositoryService,
        pipeline: TransformationPipeline,
    ) -> None:
        self._repository_service = repository_service
        self._pipeline = pipeline

    def execute_workflow(
        self,
        workflow_id: str,
        mapping_payloads: dict[str, Any],
        session_context: dict[str, Any] | None = None,
    ) -> EtlExecutionResult:
        workflow = self._repository_service.get_workflow(workflow_id)
        if workflow is None:
            raise ValueError(f"Workflow {workflow_id} was not found")
        session = self._repository_service.start_session(workflow_id)
        logs: list[SessionLog] = []
        mapping_output_counts: dict[str, int] = {}
        metrics: dict[str, Any] = {
            "workflow_id": workflow_id,
            "session_context": dict(session_context or {}),
            "mappings_executed": 0,
            "rows_processed": 0,
        }
        try:
            task_plan = workflow.tasks or self._build_task_plan_from_mapping_ids(workflow.mapping_ids)
            self._execute_task_plan(task_plan, mapping_payloads, logs, metrics, mapping_output_counts)
            completed = self._repository_service.finish_session(
                session.id,
                status="success",
                metrics=metrics,
                logs=logs,
            )
            return EtlExecutionResult(
                success=True,
                session_id=completed.id,
                status=completed.status,
                metrics=completed.metrics,
                logs=completed.logs,
                mapping_output_counts=mapping_output_counts,
            )
        except Exception as exc:
            logs.append(
                SessionLog(
                    timestamp=datetime.now(UTC),
                    level="error",
                    message=f"Execution failed: {exc}",
                )
            )
            failed = self._repository_service.finish_session(
                session.id,
                status="failed",
                metrics=metrics,
                logs=logs,
            )
            return EtlExecutionResult(
                success=False,
                session_id=failed.id,
                status=failed.status,
                metrics=failed.metrics,
                logs=failed.logs,
                mapping_output_counts=mapping_output_counts,
            )

    def _execute_task_plan(
        self,
        task_plan: list[WorkflowTask],
        mapping_payloads: dict[str, Any],
        logs: list[SessionLog],
        metrics: dict[str, Any],
        mapping_output_counts: dict[str, int],
    ) -> None:
        task_by_id = {task.id: task for task in task_plan}
        start_tasks = [task for task in task_plan if task.task_type == "start"]
        if not start_tasks:
            raise ValueError("Workflow must define a start task")
        queue = [start_tasks[0].id]
        visited: set[str] = set()
        while queue:
            task_id = queue.pop(0)
            if task_id in visited:
                continue
            task = task_by_id.get(task_id)
            if task is None:
                continue
            visited.add(task_id)
            if task.task_type == "mapping":
                if not task.mapping_id:
                    raise ValueError(f"Workflow task {task.id} is missing mapping_id")
                count = self._execute_mapping(task.mapping_id, mapping_payloads, logs)
                mapping_output_counts[task.mapping_id] = count
                metrics["mappings_executed"] = int(metrics["mappings_executed"]) + 1
                metrics["rows_processed"] = int(metrics["rows_processed"]) + count
            elif task.task_type == "start":
                logs.append(
                    SessionLog(
                        timestamp=datetime.now(UTC),
                        level="info",
                        message=f"Task {task.id} started workflow execution",
                    )
                )
            elif task.task_type == "end":
                logs.append(
                    SessionLog(
                        timestamp=datetime.now(UTC),
                        level="info",
                        message=f"Task {task.id} finished workflow execution",
                    )
                )
            for next_task_id in task.next_task_ids:
                if next_task_id in task_by_id:
                    queue.append(next_task_id)

    def _execute_mapping(
        self,
        mapping_id: str,
        mapping_payloads: dict[str, Any],
        logs: list[SessionLog],
    ) -> int:
        mapping = self._repository_service.get_mapping(mapping_id)
        if mapping is None:
            raise ValueError(f"Mapping {mapping_id} was not found")
        payload = mapping_payloads.get(mapping_id, [])
        transformation_steps = list(mapping.transformation_steps)
        if not transformation_steps:
            transformation_steps = [
                self._default_step(mapping.source_id, payload, mapping.field_map),
            ]
        for step in transformation_steps:
            options = dict(step.options)
            if "field_map" not in options:
                options["field_map"] = mapping.field_map
            result = self._pipeline.execute(
                TransformationRequest(
                    transformer_type=step.transformer_type,
                    payload=payload,
                    options=options,
                )
            )
            payload = result.records
            logs.append(
                SessionLog(
                    timestamp=datetime.now(UTC),
                    level="info",
                    message=f"Mapping {mapping_id} step {step.id} produced {len(payload)} records",
                )
            )
        return len(payload)

    def _build_task_plan_from_mapping_ids(self, mapping_ids: list[str]) -> list[WorkflowTask]:
        if not mapping_ids:
            return [
                WorkflowTask(id="task-start", task_type="start", next_task_ids=["task-end"]),
                WorkflowTask(id="task-end", task_type="end"),
            ]
        task_plan: list[WorkflowTask] = []
        next_ids_by_task: dict[str, list[str]] = {"task-start": ["task-mapping-1"]}
        for index, mapping_id in enumerate(mapping_ids):
            task_id = f"task-mapping-{index + 1}"
            next_task_id = (
                f"task-mapping-{index + 2}"
                if index < len(mapping_ids) - 1
                else "task-end"
            )
            next_ids_by_task[task_id] = [next_task_id]
            task_plan.append(
                WorkflowTask(
                    id=task_id,
                    task_type="mapping",
                    mapping_id=mapping_id,
                    next_task_ids=[next_task_id],
                )
            )
        task_plan.insert(
            0,
            WorkflowTask(
                id="task-start",
                task_type="start",
                next_task_ids=next_ids_by_task["task-start"],
            ),
        )
        task_plan.append(WorkflowTask(id="task-end", task_type="end"))
        return task_plan

    def _default_step(
        self, source_id: str, payload: Any, field_map: dict[str, str]
    ) -> TransformationStep:
        transformer_type = "database"
        if isinstance(payload, str):
            transformer_type = "csv" if "," in payload else "json"
        return TransformationStep(
            id=f"default-{source_id}",
            transformer_type=transformer_type,
            options={"field_map": field_map},
        )
