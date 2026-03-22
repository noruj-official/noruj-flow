import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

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
from app.domain.interfaces.metadata_repository import MetadataRepository


class SqliteMetadataRepository(MetadataRepository):
    def __init__(self, file_path: str) -> None:
        self._database_path = Path(file_path).expanduser()

    def initialize(self) -> None:
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_sources (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    configuration TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_targets (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    configuration TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_mappings (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    field_map TEXT NOT NULL,
                    transformation_steps TEXT NOT NULL DEFAULT '[]',
                    pipeline_definition TEXT NOT NULL DEFAULT '{"nodes":[],"links":[]}'
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_workflows (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    mapping_ids TEXT NOT NULL,
                    tasks TEXT NOT NULL DEFAULT '[]',
                    is_active INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS etl_sessions (
                    id TEXT PRIMARY KEY,
                    workflow_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    metrics TEXT NOT NULL,
                    logs TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            self._try_add_column(
                connection,
                "ALTER TABLE etl_mappings ADD COLUMN transformation_steps TEXT NOT NULL DEFAULT '[]'",
            )
            self._try_add_column(
                connection,
                """ALTER TABLE etl_mappings ADD COLUMN pipeline_definition TEXT NOT NULL DEFAULT '{"nodes":[],"links":[]}'""",
            )
            self._try_add_column(
                connection,
                "ALTER TABLE etl_workflows ADD COLUMN tasks TEXT NOT NULL DEFAULT '[]'",
            )
            self._try_add_column(
                connection,
                "ALTER TABLE etl_sessions ADD COLUMN logs TEXT NOT NULL DEFAULT '[]'",
            )
            connection.commit()

    def upsert_source(self, source: SourceDefinition) -> SourceDefinition:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO etl_sources (id, name, kind, configuration)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    kind=excluded.kind,
                    configuration=excluded.configuration
                """,
                (source.id, source.name, source.kind, json.dumps(source.configuration)),
            )
            connection.commit()
        return source

    def get_source(self, source_id: str) -> SourceDefinition | None:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                SELECT id, name, kind, configuration
                FROM etl_sources
                WHERE id = ?
                """,
                (source_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return SourceDefinition(
            id=str(row[0]),
            name=str(row[1]),
            kind=str(row[2]),
            configuration=dict(json.loads(str(row[3]))),
        )

    def upsert_target(self, target: TargetDefinition) -> TargetDefinition:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO etl_targets (id, name, kind, configuration)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    kind=excluded.kind,
                    configuration=excluded.configuration
                """,
                (target.id, target.name, target.kind, json.dumps(target.configuration)),
            )
            connection.commit()
        return target

    def get_target(self, target_id: str) -> TargetDefinition | None:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                SELECT id, name, kind, configuration
                FROM etl_targets
                WHERE id = ?
                """,
                (target_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return TargetDefinition(
            id=str(row[0]),
            name=str(row[1]),
            kind=str(row[2]),
            configuration=dict(json.loads(str(row[3]))),
        )

    def upsert_mapping(self, mapping: MappingDefinition) -> MappingDefinition:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO etl_mappings
                (id, name, source_id, target_id, field_map, transformation_steps, pipeline_definition)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    source_id=excluded.source_id,
                    target_id=excluded.target_id,
                    field_map=excluded.field_map,
                    transformation_steps=excluded.transformation_steps,
                    pipeline_definition=excluded.pipeline_definition
                """,
                (
                    mapping.id,
                    mapping.name,
                    mapping.source_id,
                    mapping.target_id,
                    json.dumps(mapping.field_map),
                    json.dumps([self._serialize_step(step) for step in mapping.transformation_steps]),
                    json.dumps(self._serialize_pipeline(mapping.pipeline)),
                ),
            )
            connection.commit()
        return mapping

    def get_mapping(self, mapping_id: str) -> MappingDefinition | None:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                SELECT id, name, source_id, target_id, field_map, transformation_steps, pipeline_definition
                FROM etl_mappings
                WHERE id = ?
                """,
                (mapping_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return self._deserialize_mapping(row)

    def list_mappings(self) -> list[MappingDefinition]:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                SELECT id, name, source_id, target_id, field_map, transformation_steps, pipeline_definition
                FROM etl_mappings
                ORDER BY name, id
                """
            )
            rows = cursor.fetchall()
        return [self._deserialize_mapping(row) for row in rows]

    def upsert_workflow(self, workflow: WorkflowDefinition) -> WorkflowDefinition:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO etl_workflows (id, name, mapping_ids, tasks, is_active)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    mapping_ids=excluded.mapping_ids,
                    tasks=excluded.tasks,
                    is_active=excluded.is_active
                """,
                (
                    workflow.id,
                    workflow.name,
                    json.dumps(workflow.mapping_ids),
                    json.dumps([self._serialize_task(task) for task in workflow.tasks]),
                    1 if workflow.is_active else 0,
                ),
            )
            connection.commit()
        return workflow

    def get_workflow(self, workflow_id: str) -> WorkflowDefinition | None:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                SELECT id, name, mapping_ids, tasks, is_active
                FROM etl_workflows
                WHERE id = ?
                """,
                (workflow_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return self._deserialize_workflow(row)

    def list_workflows(self) -> list[WorkflowDefinition]:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                SELECT id, name, mapping_ids, tasks, is_active
                FROM etl_workflows
                ORDER BY name, id
                """
            )
            rows = cursor.fetchall()
        return [self._deserialize_workflow(row) for row in rows]

    def upsert_session(self, session: SessionRecord) -> SessionRecord:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO etl_sessions
                (id, workflow_id, status, started_at, finished_at, metrics, logs)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    workflow_id=excluded.workflow_id,
                    status=excluded.status,
                    started_at=excluded.started_at,
                    finished_at=excluded.finished_at,
                    metrics=excluded.metrics,
                    logs=excluded.logs
                """,
                (
                    session.id,
                    session.workflow_id,
                    session.status,
                    session.started_at.isoformat(),
                    session.finished_at.isoformat() if session.finished_at else None,
                    json.dumps(session.metrics),
                    json.dumps([self._serialize_log(log) for log in session.logs]),
                ),
            )
            connection.commit()
        return session

    def get_session(self, session_id: str) -> SessionRecord | None:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                SELECT id, workflow_id, status, started_at, finished_at, metrics, logs
                FROM etl_sessions
                WHERE id = ?
                """,
                (session_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return self._deserialize_session(row)

    def list_sessions(self, workflow_id: str | None = None) -> list[SessionRecord]:
        query = """
            SELECT id, workflow_id, status, started_at, finished_at, metrics, logs
            FROM etl_sessions
        """
        params: tuple[str, ...] = ()
        if workflow_id is not None:
            query += " WHERE workflow_id = ?"
            params = (workflow_id,)
        query += " ORDER BY started_at DESC, id"
        with closing(self._connect()) as connection:
            cursor = connection.execute(query, params)
            rows = cursor.fetchall()
        return [self._deserialize_session(row) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._database_path)

    def _try_add_column(self, connection: sqlite3.Connection, statement: str) -> None:
        try:
            connection.execute(statement)
        except sqlite3.OperationalError:
            return

    def _deserialize_mapping(self, row: tuple[object, ...]) -> MappingDefinition:
        step_payload = json.loads(str(row[5] or "[]"))
        pipeline_payload = json.loads(str(row[6] or '{"nodes":[],"links":[]}'))
        return MappingDefinition(
            id=str(row[0]),
            name=str(row[1]),
            source_id=str(row[2]),
            target_id=str(row[3]),
            field_map={key: str(value) for key, value in json.loads(str(row[4])).items()},
            transformation_steps=[self._deserialize_step(item) for item in step_payload],
            pipeline=self._deserialize_pipeline(pipeline_payload),
        )

    def _deserialize_workflow(self, row: tuple[object, ...]) -> WorkflowDefinition:
        task_payload = json.loads(str(row[3] or "[]"))
        return WorkflowDefinition(
            id=str(row[0]),
            name=str(row[1]),
            mapping_ids=[str(item) for item in json.loads(str(row[2]))],
            tasks=[self._deserialize_task(item) for item in task_payload],
            is_active=bool(row[4]),
        )

    def _deserialize_session(self, row: tuple[object, ...]) -> SessionRecord:
        log_payload = json.loads(str(row[6] or "[]"))
        return SessionRecord(
            id=str(row[0]),
            workflow_id=str(row[1]),
            status=str(row[2]),
            started_at=datetime.fromisoformat(str(row[3])),
            finished_at=datetime.fromisoformat(str(row[4])) if row[4] else None,
            metrics=dict(json.loads(str(row[5]))),
            logs=[self._deserialize_log(item) for item in log_payload],
        )

    def _serialize_step(self, step: TransformationStep) -> dict[str, object]:
        return {
            "id": step.id,
            "transformer_type": step.transformer_type,
            "options": step.options,
        }

    def _deserialize_step(self, payload: dict[str, object]) -> TransformationStep:
        options = payload.get("options")
        return TransformationStep(
            id=str(payload.get("id", "")),
            transformer_type=str(payload.get("transformer_type", "")),
            options=dict(options) if isinstance(options, dict) else {},
        )

    def _serialize_pipeline(self, pipeline: PipelineDefinition) -> dict[str, object]:
        return {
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

    def _deserialize_pipeline(self, payload: object) -> PipelineDefinition:
        if not isinstance(payload, dict):
            return PipelineDefinition()
        nodes_payload = payload.get("nodes")
        links_payload = payload.get("links")
        nodes = []
        links = []
        if isinstance(nodes_payload, list):
            nodes = [
                PipelineNode(
                    id=str(node.get("id", "")),
                    node_type=str(node.get("node_type", "")),
                    label=str(node.get("label", "")),
                )
                for node in nodes_payload
                if isinstance(node, dict)
            ]
        if isinstance(links_payload, list):
            links = [
                PipelineLink(
                    source_node_id=str(link.get("source_node_id", "")),
                    target_node_id=str(link.get("target_node_id", "")),
                )
                for link in links_payload
                if isinstance(link, dict)
            ]
        return PipelineDefinition(nodes=nodes, links=links)

    def _serialize_task(self, task: WorkflowTask) -> dict[str, object]:
        return {
            "id": task.id,
            "task_type": task.task_type,
            "mapping_id": task.mapping_id,
            "next_task_ids": task.next_task_ids,
            "session_context": task.session_context,
        }

    def _deserialize_task(self, payload: dict[str, object]) -> WorkflowTask:
        mapping_id = payload.get("mapping_id")
        next_task_ids = payload.get("next_task_ids")
        session_context = payload.get("session_context")
        return WorkflowTask(
            id=str(payload.get("id", "")),
            task_type=str(payload.get("task_type", "")),
            mapping_id=str(mapping_id) if mapping_id is not None else None,
            next_task_ids=[str(item) for item in next_task_ids]
            if isinstance(next_task_ids, list)
            else [],
            session_context=dict(session_context) if isinstance(session_context, dict) else {},
        )

    def _serialize_log(self, log: SessionLog) -> dict[str, object]:
        return {
            "timestamp": log.timestamp.isoformat(),
            "level": log.level,
            "message": log.message,
        }

    def _deserialize_log(self, payload: dict[str, object]) -> SessionLog:
        return SessionLog(
            timestamp=datetime.fromisoformat(str(payload.get("timestamp"))),
            level=str(payload.get("level", "info")),
            message=str(payload.get("message", "")),
        )
