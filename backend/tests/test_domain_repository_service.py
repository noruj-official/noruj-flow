import tempfile
import unittest
from contextlib import closing
from json import loads
from pathlib import Path
from sqlite3 import connect

from app.application.services.domain_repository_service import DomainRepositoryService
from app.domain.entities.database_config import SqliteConnectionSettings
from app.domain.entities.etl_metadata import (
    MappingDefinition,
    SessionLog,
    SourceDefinition,
    TargetDefinition,
    TransformationStep,
    WorkflowDefinition,
    WorkflowTask,
)


class DomainRepositoryServiceTests(unittest.TestCase):
    def test_sqlite_repository_persists_metadata_and_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "metadata.db"
            service = DomainRepositoryService.from_provider(
                provider="sqlite",
                sqlite=SqliteConnectionSettings(file_path=str(database_path)),
            )

            service.upsert_source(
                SourceDefinition(
                    id="source-1",
                    name="Orders CSV",
                    kind="csv",
                    configuration={"path": "orders.csv"},
                )
            )
            service.upsert_target(
                TargetDefinition(
                    id="target-1",
                    name="Warehouse",
                    kind="database",
                    configuration={"table": "orders"},
                )
            )
            service.upsert_mapping(
                MappingDefinition(
                    id="mapping-1",
                    name="Orders Mapping",
                    source_id="source-1",
                    target_id="target-1",
                    field_map={"order_id": "id"},
                    transformation_steps=[
                        TransformationStep(
                            id="step-csv",
                            transformer_type="csv",
                            options={"field_map": {"order_id": "id"}},
                        )
                    ],
                )
            )
            service.upsert_workflow(
                WorkflowDefinition(
                    id="workflow-1",
                    name="Orders Workflow",
                    mapping_ids=["mapping-1"],
                    tasks=[
                        WorkflowTask(
                            id="task-start",
                            task_type="start",
                            next_task_ids=["task-map"],
                        ),
                        WorkflowTask(
                            id="task-map",
                            task_type="mapping",
                            mapping_id="mapping-1",
                            next_task_ids=["task-end"],
                        ),
                        WorkflowTask(id="task-end", task_type="end"),
                    ],
                )
            )

            session = service.start_session("workflow-1")
            completed_session = service.finish_session(
                session.id,
                status="success",
                metrics={"rows_processed": 42},
                logs=[
                    SessionLog(
                        timestamp=session.started_at,
                        level="info",
                        message="session completed",
                    )
                ],
            )

            self.assertEqual(completed_session.status, "success")
            self.assertEqual(completed_session.metrics["rows_processed"], 42)
            self.assertIsNotNone(completed_session.finished_at)
            self.assertEqual(session.id, completed_session.id)
            with closing(connect(database_path)) as connection:
                source_row = connection.execute(
                    "SELECT id, name, kind, configuration FROM etl_sources WHERE id = ?",
                    ("source-1",),
                ).fetchone()
                target_row = connection.execute(
                    "SELECT id, name, kind, configuration FROM etl_targets WHERE id = ?",
                    ("target-1",),
                ).fetchone()
                mapping_row = connection.execute(
                    "SELECT id, source_id, target_id, field_map, transformation_steps, pipeline_definition FROM etl_mappings WHERE id = ?",
                    ("mapping-1",),
                ).fetchone()
                workflow_row = connection.execute(
                    "SELECT id, mapping_ids, tasks, is_active FROM etl_workflows WHERE id = ?",
                    ("workflow-1",),
                ).fetchone()
                session_row = connection.execute(
                    "SELECT id, status, metrics, logs FROM etl_sessions WHERE id = ?",
                    (session.id,),
                ).fetchone()
            self.assertEqual(source_row[0], "source-1")
            self.assertEqual(source_row[2], "csv")
            self.assertEqual(loads(source_row[3])["path"], "orders.csv")
            self.assertEqual(target_row[0], "target-1")
            self.assertEqual(target_row[2], "database")
            self.assertEqual(loads(target_row[3])["table"], "orders")
            self.assertEqual(mapping_row[0], "mapping-1")
            self.assertEqual(mapping_row[1], "source-1")
            self.assertEqual(mapping_row[2], "target-1")
            self.assertEqual(loads(mapping_row[3])["order_id"], "id")
            self.assertEqual(loads(mapping_row[4])[0]["transformer_type"], "csv")
            self.assertEqual(loads(mapping_row[5])["nodes"], [])
            self.assertEqual(workflow_row[0], "workflow-1")
            self.assertEqual(loads(workflow_row[1]), ["mapping-1"])
            self.assertEqual(loads(workflow_row[2])[0]["task_type"], "start")
            self.assertEqual(workflow_row[3], 1)
            self.assertEqual(session_row[0], session.id)
            self.assertEqual(session_row[1], "success")
            self.assertEqual(loads(session_row[2])["rows_processed"], 42)
            self.assertEqual(loads(session_row[3])[0]["message"], "session completed")


if __name__ == "__main__":
    unittest.main()
