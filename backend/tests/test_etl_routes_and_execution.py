import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.api.routes import etl
from app.api.schemas.etl import (
    MappingUpsertRequest,
    SessionCompleteRequest,
    SessionStartRequest,
    SourceDefinitionRequest,
    TargetDefinitionRequest,
    TransformationStepRequest,
    WorkflowExecutionRequest,
    WorkflowTaskRequest,
    WorkflowUpsertRequest,
)
from app.application.services.domain_repository_service import DomainRepositoryService
from app.domain.entities.database_config import SqliteConnectionSettings


class EtlRoutesAndExecutionTests(unittest.TestCase):
    def test_mapping_upsert_and_retrieval_supports_transformations(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            service = self._build_service(temp_dir)
            with patch.object(
                etl.repository_runtime_service,
                "get_repository_service",
                return_value=service,
            ):
                response = etl.upsert_mapping(
                    MappingUpsertRequest(
                        id="mapping-1",
                        name="Orders Mapping",
                        source=SourceDefinitionRequest(
                            id="source-1",
                            name="Orders Source",
                            kind="csv",
                            configuration={"path": "orders.csv"},
                        ),
                        target=TargetDefinitionRequest(
                            id="target-1",
                            name="Warehouse Target",
                            kind="database",
                            configuration={"table": "orders"},
                        ),
                        field_map={"order_id": "id"},
                        transformations=[
                            TransformationStepRequest(
                                id="step-1",
                                transformer_type="csv",
                                options={"field_map": {"order_id": "id"}},
                            )
                        ],
                        pipeline={
                            "nodes": [
                                {"id": "source-1", "node_type": "source", "label": "Orders Source"},
                                {"id": "step-1", "node_type": "transformation", "label": "csv"},
                                {"id": "target-1", "node_type": "target", "label": "Warehouse Target"},
                            ],
                            "links": [
                                {"source_node_id": "source-1", "target_node_id": "step-1"},
                                {"source_node_id": "step-1", "target_node_id": "target-1"},
                            ],
                        },
                    )
                )
                fetched = etl.get_mapping("mapping-1")
            self.assertEqual(response.id, "mapping-1")
            self.assertEqual(fetched.source.kind, "csv")
            self.assertEqual(fetched.target.kind, "database")
            self.assertEqual(fetched.transformations[0].transformer_type, "csv")
            self.assertEqual(fetched.pipeline.nodes[0].node_type, "source")
            self.assertEqual(fetched.pipeline.links[0].target_node_id, "step-1")

    def test_workflow_and_session_design_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            service = self._build_service(temp_dir)
            with patch.object(
                etl.repository_runtime_service,
                "get_repository_service",
                return_value=service,
            ):
                etl.upsert_mapping(
                    MappingUpsertRequest(
                        id="mapping-1",
                        name="Orders Mapping",
                        source=SourceDefinitionRequest(
                            id="source-1",
                            name="Orders Source",
                            kind="csv",
                            configuration={"path": "orders.csv"},
                        ),
                        target=TargetDefinitionRequest(
                            id="target-1",
                            name="Warehouse Target",
                            kind="database",
                            configuration={"table": "orders"},
                        ),
                        field_map={"order_id": "id"},
                        transformations=[
                            TransformationStepRequest(
                                id="step-1",
                                transformer_type="csv",
                                options={"field_map": {"order_id": "id"}},
                            )
                        ],
                    )
                )
                workflow = etl.upsert_workflow(
                    WorkflowUpsertRequest(
                        id="workflow-1",
                        name="Orders Workflow",
                        is_active=True,
                        tasks=[
                            WorkflowTaskRequest(
                                id="task-start",
                                task_type="start",
                                next_task_ids=["task-map"],
                            ),
                            WorkflowTaskRequest(
                                id="task-map",
                                task_type="mapping",
                                mapping_id="mapping-1",
                                next_task_ids=["task-end"],
                                session_context={"stage": "mapping"},
                            ),
                            WorkflowTaskRequest(
                                id="task-end",
                                task_type="end",
                            ),
                        ],
                    )
                )
                started = etl.start_session(SessionStartRequest(workflow_id="workflow-1"))
                completed = etl.complete_session(
                    started.id,
                    SessionCompleteRequest(
                        status="success",
                        metrics={"rows_processed": 12},
                    ),
                )
                fetched = etl.get_session(completed.id)
            self.assertEqual(workflow.mapping_ids, ["mapping-1"])
            self.assertEqual(workflow.tasks[0].task_type, "start")
            self.assertEqual(fetched.status, "success")
            self.assertEqual(fetched.metrics["rows_processed"], 12)

    def test_etl_execution_persists_logs_and_session_outcomes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            service = self._build_service(temp_dir)
            with patch.object(
                etl.repository_runtime_service,
                "get_repository_service",
                return_value=service,
            ):
                etl.upsert_mapping(
                    MappingUpsertRequest(
                        id="mapping-1",
                        name="Orders Mapping",
                        source=SourceDefinitionRequest(
                            id="source-1",
                            name="Orders Source",
                            kind="csv",
                            configuration={"path": "orders.csv"},
                        ),
                        target=TargetDefinitionRequest(
                            id="target-1",
                            name="Warehouse Target",
                            kind="database",
                            configuration={"table": "orders"},
                        ),
                        field_map={"order_id": "id"},
                        transformations=[
                            TransformationStepRequest(
                                id="step-1",
                                transformer_type="csv",
                                options={"field_map": {"order_id": "id"}},
                            )
                        ],
                    )
                )
                etl.upsert_workflow(
                    WorkflowUpsertRequest(
                        id="workflow-1",
                        name="Orders Workflow",
                        tasks=[
                            WorkflowTaskRequest(
                                id="task-start",
                                task_type="start",
                                next_task_ids=["task-map"],
                            ),
                            WorkflowTaskRequest(
                                id="task-map",
                                task_type="mapping",
                                mapping_id="mapping-1",
                                next_task_ids=["task-end"],
                            ),
                            WorkflowTaskRequest(
                                id="task-end",
                                task_type="end",
                            ),
                        ],
                    )
                )
                execution = etl.execute_workflow(
                    WorkflowExecutionRequest(
                        workflow_id="workflow-1",
                        mapping_payloads={"mapping-1": "order_id\nA100\nA101"},
                        session_context={"trigger": "test"},
                        pipeline_snapshots={
                            "mapping-1": {
                                "nodes": [
                                    {"id": "source-1", "node_type": "source", "label": "Orders Source"},
                                    {"id": "step-1", "node_type": "transformation", "label": "csv"},
                                    {"id": "target-1", "node_type": "target", "label": "Warehouse Target"},
                                ],
                                "links": [
                                    {"source_node_id": "source-1", "target_node_id": "step-1"},
                                    {"source_node_id": "step-1", "target_node_id": "target-1"},
                                ],
                            }
                        },
                    )
                )
                persisted_sessions = etl.list_sessions(workflow_id="workflow-1")
            self.assertTrue(execution.success)
            self.assertEqual(execution.status, "success")
            self.assertGreaterEqual(execution.mapping_output_counts["mapping-1"], 2)
            self.assertEqual(len(persisted_sessions), 1)
            self.assertEqual(persisted_sessions[0].status, "success")
            self.assertGreater(len(persisted_sessions[0].logs), 0)
            self.assertIn("pipeline_snapshots", persisted_sessions[0].metrics["session_context"])

    def test_repository_workspace_scoping_isolated_between_workflow_and_session_lists(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            primary_service = self._build_service(temp_dir, "metadata-primary.db")
            secondary_service = self._build_service(temp_dir, "metadata-secondary.db")
            etl.repository_runtime_service.set_repository_service(primary_service)
            etl.upsert_workflow(
                WorkflowUpsertRequest(
                    id="workflow-primary",
                    name="Primary Workflow",
                    tasks=[
                        WorkflowTaskRequest(
                            id="task-start",
                            task_type="start",
                            next_task_ids=["task-end"],
                        ),
                        WorkflowTaskRequest(
                            id="task-end",
                            task_type="end",
                        ),
                    ],
                )
            )
            started_primary = etl.start_session(
                SessionStartRequest(workflow_id="workflow-primary")
            )
            etl.complete_session(
                started_primary.id,
                SessionCompleteRequest(
                    status="success",
                    metrics={"rows_processed": 1},
                ),
            )
            etl.repository_runtime_service.set_repository_service(secondary_service)
            secondary_workflows = etl.list_workflows()
            secondary_sessions = etl.list_sessions()
            self.assertEqual(secondary_workflows, [])
            self.assertEqual(secondary_sessions, [])
            etl.upsert_workflow(
                WorkflowUpsertRequest(
                    id="workflow-secondary",
                    name="Secondary Workflow",
                    tasks=[
                        WorkflowTaskRequest(
                            id="task-start",
                            task_type="start",
                            next_task_ids=["task-end"],
                        ),
                        WorkflowTaskRequest(
                            id="task-end",
                            task_type="end",
                        ),
                    ],
                )
            )
            started_secondary = etl.start_session(
                SessionStartRequest(workflow_id="workflow-secondary")
            )
            etl.complete_session(
                started_secondary.id,
                SessionCompleteRequest(
                    status="success",
                    metrics={"rows_processed": 2},
                ),
            )
            etl.repository_runtime_service.set_repository_service(primary_service)
            primary_workflows = etl.list_workflows()
            primary_sessions = etl.list_sessions()
            etl.repository_runtime_service.set_repository_service(secondary_service)
            scoped_sessions = etl.list_sessions(workflow_id="workflow-secondary")
            self.assertEqual([workflow.id for workflow in primary_workflows], ["workflow-primary"])
            self.assertEqual(len(primary_sessions), 1)
            self.assertEqual(primary_sessions[0].workflow_id, "workflow-primary")
            self.assertEqual(len(scoped_sessions), 1)
            self.assertEqual(scoped_sessions[0].workflow_id, "workflow-secondary")

    def _build_service(
        self, temp_dir: str, file_name: str = "metadata.db"
    ) -> DomainRepositoryService:
        return DomainRepositoryService.from_provider(
            provider="sqlite",
            sqlite=SqliteConnectionSettings(
                file_path=str(Path(temp_dir) / file_name),
            ),
        )


if __name__ == "__main__":
    unittest.main()
