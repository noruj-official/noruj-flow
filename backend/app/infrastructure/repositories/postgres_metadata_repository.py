import json
from datetime import UTC, datetime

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


class PostgresMetadataRepository(MetadataRepository):
    def __init__(
        self,
        host: str,
        port: int,
        database: str,
        user: str,
        password: str,
    ) -> None:
        self._settings = {
            "host": host,
            "port": port,
            "dbname": database,
            "user": user,
            "password": password,
            "connect_timeout": 5,
        }

    def initialize(self) -> None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS etl_sources (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        configuration JSONB NOT NULL
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS etl_targets (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        configuration JSONB NOT NULL
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS etl_mappings (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        source_id TEXT NOT NULL,
                        target_id TEXT NOT NULL,
                        field_map JSONB NOT NULL,
                        transformation_steps JSONB NOT NULL DEFAULT '[]'::jsonb,
                        pipeline_definition JSONB NOT NULL DEFAULT '{"nodes":[],"links":[]}'::jsonb
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS etl_workflows (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        mapping_ids JSONB NOT NULL,
                        tasks JSONB NOT NULL DEFAULT '[]'::jsonb,
                        is_active BOOLEAN NOT NULL
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS etl_sessions (
                        id TEXT PRIMARY KEY,
                        workflow_id TEXT NOT NULL,
                        status TEXT NOT NULL,
                        started_at TIMESTAMPTZ NOT NULL,
                        finished_at TIMESTAMPTZ,
                        metrics JSONB NOT NULL,
                        logs JSONB NOT NULL DEFAULT '[]'::jsonb
                    )
                    """
                )
                cursor.execute(
                    "ALTER TABLE etl_mappings ADD COLUMN IF NOT EXISTS transformation_steps JSONB NOT NULL DEFAULT '[]'::jsonb"
                )
                cursor.execute(
                    """ALTER TABLE etl_mappings ADD COLUMN IF NOT EXISTS pipeline_definition JSONB NOT NULL DEFAULT '{"nodes":[],"links":[]}'::jsonb"""
                )
                cursor.execute(
                    "ALTER TABLE etl_workflows ADD COLUMN IF NOT EXISTS tasks JSONB NOT NULL DEFAULT '[]'::jsonb"
                )
                cursor.execute(
                    "ALTER TABLE etl_sessions ADD COLUMN IF NOT EXISTS logs JSONB NOT NULL DEFAULT '[]'::jsonb"
                )
            connection.commit()

    def upsert_source(self, source: SourceDefinition) -> SourceDefinition:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO etl_sources (id, name, kind, configuration)
                    VALUES (%s, %s, %s, %s::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        kind = EXCLUDED.kind,
                        configuration = EXCLUDED.configuration
                    """,
                    (source.id, source.name, source.kind, json.dumps(source.configuration)),
                )
            connection.commit()
        return source

    def get_source(self, source_id: str) -> SourceDefinition | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, kind, configuration
                    FROM etl_sources
                    WHERE id = %s
                    """,
                    (source_id,),
                )
                row = cursor.fetchone()
        if row is None:
            return None
        configuration = row[3] if isinstance(row[3], dict) else json.loads(row[3])
        return SourceDefinition(
            id=str(row[0]),
            name=str(row[1]),
            kind=str(row[2]),
            configuration=dict(configuration),
        )

    def upsert_target(self, target: TargetDefinition) -> TargetDefinition:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO etl_targets (id, name, kind, configuration)
                    VALUES (%s, %s, %s, %s::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        kind = EXCLUDED.kind,
                        configuration = EXCLUDED.configuration
                    """,
                    (target.id, target.name, target.kind, json.dumps(target.configuration)),
                )
            connection.commit()
        return target

    def get_target(self, target_id: str) -> TargetDefinition | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, kind, configuration
                    FROM etl_targets
                    WHERE id = %s
                    """,
                    (target_id,),
                )
                row = cursor.fetchone()
        if row is None:
            return None
        configuration = row[3] if isinstance(row[3], dict) else json.loads(row[3])
        return TargetDefinition(
            id=str(row[0]),
            name=str(row[1]),
            kind=str(row[2]),
            configuration=dict(configuration),
        )

    def upsert_mapping(self, mapping: MappingDefinition) -> MappingDefinition:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO etl_mappings
                    (id, name, source_id, target_id, field_map, transformation_steps, pipeline_definition)
                    VALUES (%s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        source_id = EXCLUDED.source_id,
                        target_id = EXCLUDED.target_id,
                        field_map = EXCLUDED.field_map,
                        transformation_steps = EXCLUDED.transformation_steps,
                        pipeline_definition = EXCLUDED.pipeline_definition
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
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, source_id, target_id, field_map, transformation_steps, pipeline_definition
                    FROM etl_mappings
                    WHERE id = %s
                    """,
                    (mapping_id,),
                )
                row = cursor.fetchone()
        if row is None:
            return None
        return self._deserialize_mapping(row)

    def list_mappings(self) -> list[MappingDefinition]:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, source_id, target_id, field_map, transformation_steps, pipeline_definition
                    FROM etl_mappings
                    ORDER BY name, id
                    """
                )
                rows = cursor.fetchall()
        return [self._deserialize_mapping(row) for row in rows]

    def upsert_workflow(self, workflow: WorkflowDefinition) -> WorkflowDefinition:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO etl_workflows (id, name, mapping_ids, tasks, is_active)
                    VALUES (%s, %s, %s::jsonb, %s::jsonb, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name,
                        mapping_ids = EXCLUDED.mapping_ids,
                        tasks = EXCLUDED.tasks,
                        is_active = EXCLUDED.is_active
                    """,
                    (
                        workflow.id,
                        workflow.name,
                        json.dumps(workflow.mapping_ids),
                        json.dumps([self._serialize_task(task) for task in workflow.tasks]),
                        workflow.is_active,
                    ),
                )
            connection.commit()
        return workflow

    def get_workflow(self, workflow_id: str) -> WorkflowDefinition | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, mapping_ids, tasks, is_active
                    FROM etl_workflows
                    WHERE id = %s
                    """,
                    (workflow_id,),
                )
                row = cursor.fetchone()
        if row is None:
            return None
        return self._deserialize_workflow(row)

    def list_workflows(self) -> list[WorkflowDefinition]:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, name, mapping_ids, tasks, is_active
                    FROM etl_workflows
                    ORDER BY name, id
                    """
                )
                rows = cursor.fetchall()
        return [self._deserialize_workflow(row) for row in rows]

    def upsert_session(self, session: SessionRecord) -> SessionRecord:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO etl_sessions
                    (id, workflow_id, status, started_at, finished_at, metrics, logs)
                    VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                        workflow_id = EXCLUDED.workflow_id,
                        status = EXCLUDED.status,
                        started_at = EXCLUDED.started_at,
                        finished_at = EXCLUDED.finished_at,
                        metrics = EXCLUDED.metrics,
                        logs = EXCLUDED.logs
                    """,
                    (
                        session.id,
                        session.workflow_id,
                        session.status,
                        session.started_at,
                        session.finished_at,
                        json.dumps(session.metrics),
                        json.dumps([self._serialize_log(log) for log in session.logs]),
                    ),
                )
            connection.commit()
        return session

    def get_session(self, session_id: str) -> SessionRecord | None:
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, workflow_id, status, started_at, finished_at, metrics, logs
                    FROM etl_sessions
                    WHERE id = %s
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
            query += " WHERE workflow_id = %s"
            params = (workflow_id,)
        query += " ORDER BY started_at DESC, id"
        with self._connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()
        return [self._deserialize_session(row) for row in rows]

    def _connect(self):
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("psycopg is not installed") from exc
        return psycopg.connect(**self._settings)

    def _normalize_datetime(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    def _deserialize_mapping(self, row: tuple[object, ...]) -> MappingDefinition:
        field_map = row[4] if isinstance(row[4], dict) else json.loads(row[4])
        step_payload = row[5] if isinstance(row[5], list) else json.loads(row[5])
        pipeline_payload = row[6] if isinstance(row[6], dict) else json.loads(row[6])
        return MappingDefinition(
            id=str(row[0]),
            name=str(row[1]),
            source_id=str(row[2]),
            target_id=str(row[3]),
            field_map={key: str(value) for key, value in field_map.items()},
            transformation_steps=[self._deserialize_step(item) for item in step_payload],
            pipeline=self._deserialize_pipeline(pipeline_payload),
        )

    def _deserialize_workflow(self, row: tuple[object, ...]) -> WorkflowDefinition:
        mapping_ids = row[2] if isinstance(row[2], list) else json.loads(row[2])
        task_payload = row[3] if isinstance(row[3], list) else json.loads(row[3])
        return WorkflowDefinition(
            id=str(row[0]),
            name=str(row[1]),
            mapping_ids=[str(item) for item in mapping_ids],
            tasks=[self._deserialize_task(item) for item in task_payload],
            is_active=bool(row[4]),
        )

    def _deserialize_session(self, row: tuple[object, ...]) -> SessionRecord:
        started_at = self._normalize_datetime(row[3])
        finished_at = self._normalize_datetime(row[4]) if row[4] else None
        metrics = row[5] if isinstance(row[5], dict) else json.loads(row[5])
        log_payload = row[6] if isinstance(row[6], list) else json.loads(row[6])
        return SessionRecord(
            id=str(row[0]),
            workflow_id=str(row[1]),
            status=str(row[2]),
            started_at=started_at,
            finished_at=finished_at,
            metrics=metrics,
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
            timestamp=self._normalize_datetime(datetime.fromisoformat(str(payload.get("timestamp")))),
            level=str(payload.get("level", "info")),
            message=str(payload.get("message", "")),
        )
