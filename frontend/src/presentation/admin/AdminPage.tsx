import { FormEvent, useEffect, useMemo, useState, type DragEvent } from "react"

import {
  executeWorkflow,
  fetchMappings,
  fetchSessions,
  fetchWorkflows,
  saveMapping,
  saveWorkflow,
  type MappingModel,
  type SessionModel,
  type WorkflowModel
} from "../../application/services/etlApi"
import {
  connectRepository,
  fetchRepositoryServices,
  openRepositoryWorkspace
} from "../../application/services/repositoryApi"
import type { DatabaseProvider, RepositoryService } from "../../domain/database"
import type { AppModule } from "../shell/AuthenticatedShell"
import type { components } from "../../shared/api-types.generated"
import { MappingDesignerCanvas } from "./MappingDesignerCanvas"
import { WorkflowDesignerCanvas } from "./WorkflowDesignerCanvas"
import "./admin.css"

type TransformationStepRequest = components["schemas"]["TransformationStepRequest"]
type WorkflowTaskRequest = components["schemas"]["WorkflowTaskRequest"]
type PipelineDefinitionRequest = components["schemas"]["PipelineDefinitionRequest"]
type PipelineNodeRequest = components["schemas"]["PipelineNodeRequest"]
type PipelineLinkRequest = components["schemas"]["PipelineLinkRequest"]
const defaultPostgres = {
  host: "localhost",
  port: 5432,
  database: "",
  user: "",
  password: ""
}
const defaultSqlite = {
  filePath: "./noruj-flow.db"
}
const defaultTransformationsText =
  '[{"id":"step-normalize","transformer_type":"csv","options":{"field_map":{"order_id":"id","amount":"total_amount"}}}]'
const defaultPipelineDragState = {
  draggedTransformationIndex: null as number | null,
  isPaletteDrag: false
}

interface AdminPageProps {
  activeModule: AppModule
}

export function AdminPage({ activeModule }: AdminPageProps) {
  const [mappings, setMappings] = useState<MappingModel[]>([])
  const [workflows, setWorkflows] = useState<WorkflowModel[]>([])
  const [sessions, setSessions] = useState<SessionModel[]>([])
  const [provider, setProvider] = useState<DatabaseProvider>("postgres")
  const [postgres, setPostgres] = useState(defaultPostgres)
  const [sqlite, setSqlite] = useState(defaultSqlite)
  const [isConnectingRepository, setIsConnectingRepository] = useState(false)
  const [repositoryConnected, setRepositoryConnected] = useState<boolean | null>(null)
  const [repositoryMessage, setRepositoryMessage] = useState("")
  const [repositoryServices, setRepositoryServices] = useState<RepositoryService[]>([])
  const [activeRepositoryId, setActiveRepositoryId] = useState<string | null>(null)
  const [selectedRepositoryContextId, setSelectedRepositoryContextId] = useState("")
  const [isLoadingRepositoryServices, setIsLoadingRepositoryServices] = useState(false)
  const [isApplyingRepositoryContext, setIsApplyingRepositoryContext] = useState(false)
  const [openingRepositoryId, setOpeningRepositoryId] = useState<string | null>(null)
  const [mappingId, setMappingId] = useState("mapping-orders")
  const [mappingName, setMappingName] = useState("Orders Mapping")
  const [sourceId, setSourceId] = useState("source-orders")
  const [sourceName, setSourceName] = useState("Orders Feed")
  const [sourceKind, setSourceKind] = useState("csv")
  const [sourceConfig, setSourceConfig] = useState('{"path":"orders.csv"}')
  const [targetId, setTargetId] = useState("target-warehouse")
  const [targetName, setTargetName] = useState("Warehouse")
  const [targetKind, setTargetKind] = useState("database")
  const [targetConfig, setTargetConfig] = useState('{"table":"orders"}')
  const [fieldMapText, setFieldMapText] = useState('{"order_id":"id","amount":"total_amount"}')
  const [transformationsText, setTransformationsText] = useState(defaultTransformationsText)
  const [workflowId, setWorkflowId] = useState("workflow-orders")
  const [workflowName, setWorkflowName] = useState("Orders Workflow")
  const [workflowIsActive, setWorkflowIsActive] = useState(true)
  const [tasksText, setTasksText] = useState(
    '[{"id":"task-start","task_type":"start","next_task_ids":["task-map"],"session_context":{}},{"id":"task-map","task_type":"mapping","mapping_id":"mapping-orders","next_task_ids":["task-end"],"session_context":{"pipeline":"orders"}},{"id":"task-end","task_type":"end","next_task_ids":[],"session_context":{}}]'
  )
  const [executionWorkflowId, setExecutionWorkflowId] = useState("workflow-orders")
  const [mappingPayloadsText, setMappingPayloadsText] = useState(
    '{"mapping-orders":"order_id,amount\\nA100,42\\nA101,84"}'
  )
  const [sessionContextText, setSessionContextText] = useState('{"run_label":"manual-run"}')
  const [sessionWorkflowFilter, setSessionWorkflowFilter] = useState("")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [statusMessage, setStatusMessage] = useState("")
  const [statusError, setStatusError] = useState(false)
  const [pipelineValidationMessage, setPipelineValidationMessage] = useState("")
  const [pipelineDragState, setPipelineDragState] = useState(defaultPipelineDragState)
  const [customPipeline, setCustomPipeline] = useState<PipelineDefinitionRequest | null>(null)
  const transformationDrafts = useMemo(
    () => safelyParseTransformationArray(transformationsText),
    [transformationsText]
  )
  const mappingPipeline = useMemo(
    () =>
      customPipeline || buildPipelineDefinition({
        sourceId,
        sourceName,
        targetId,
        targetName,
        transformations: transformationDrafts
      }),
    [customPipeline, sourceId, sourceName, targetId, targetName, transformationDrafts]
  )
  const mappingValidationErrors = useMemo(
    () =>
      validateMappingDraft({
        mappingId,
        mappingName,
        sourceId,
        sourceName,
        sourceConfig,
        targetId,
        targetName,
        targetConfig,
        fieldMapText,
        transformationsText,
        pipeline: mappingPipeline
      }),
    [
      mappingId,
      mappingName,
      sourceId,
      sourceName,
      sourceConfig,
      targetId,
      targetName,
      targetConfig,
      fieldMapText,
      transformationsText,
      mappingPipeline
    ]
  )

  const sortedSessions = useMemo(
    () => [...sessions].sort((a, b) => b.started_at.localeCompare(a.started_at)),
    [sessions]
  )
  const hasRepositoryServices = repositoryServices.length > 0
  const hasRepositoryContext = activeRepositoryId !== null

  useEffect(() => {
    void initializePage()
  }, [])

  useEffect(() => {
    if (activeRepositoryId) {
      setSelectedRepositoryContextId(activeRepositoryId)
      return
    }
    setSelectedRepositoryContextId("")
  }, [activeRepositoryId])

  const refreshMappings = async () => {
    const mappingItems = await fetchMappings()
    setMappings(mappingItems)
  }

  const refreshWorkflows = async () => {
    const workflowItems = await fetchWorkflows()
    setWorkflows(workflowItems)
  }

  const refreshSessions = async (workflowId?: string) => {
    const normalizedWorkflowId = workflowId?.trim()
    const sessionItems = await fetchSessions(
      normalizedWorkflowId && normalizedWorkflowId.length > 0 ? normalizedWorkflowId : undefined
    )
    setSessions(sessionItems)
  }

  const refreshAll = async (workflowId?: string) => {
    try {
      await Promise.all([refreshMappings(), refreshWorkflows(), refreshSessions(workflowId)])
    } catch (error) {
      setStatusError(true)
      setStatusMessage(String(error))
    }
  }

  const refreshRepositoryManagement = async () => {
    setIsLoadingRepositoryServices(true)
    try {
      const result = await fetchRepositoryServices()
      setRepositoryServices(result.services)
      setActiveRepositoryId(result.activeRepositoryId)
      return result
    } catch (error) {
      setStatusError(true)
      setStatusMessage(String(error))
      return null
    } finally {
      setIsLoadingRepositoryServices(false)
    }
  }

  const initializePage = async () => {
    const repositoryResult = await refreshRepositoryManagement()
    if (repositoryResult?.activeRepositoryId) {
      await applyRepositoryContext(repositoryResult.activeRepositoryId, false)
      return
    }
    await refreshAll()
  }

  const onSaveMapping = async (event: FormEvent) => {
    event.preventDefault()
    if (mappingValidationErrors.length > 0) {
      setStatusError(true)
      setStatusMessage(`Fix ${mappingValidationErrors.length} validation issue(s) before saving`)
      return
    }
    setIsSubmitting(true)
    setStatusMessage("")
    try {
      const transformations = parseTransformationArray(transformationsText)
      await saveMapping({
        id: mappingId,
        name: mappingName,
        source: {
          id: sourceId,
          name: sourceName,
          kind: sourceKind,
          configuration: parseRecord(sourceConfig)
        },
        target: {
          id: targetId,
          name: targetName,
          kind: targetKind,
          configuration: parseRecord(targetConfig)
        },
        field_map: parseStringRecord(fieldMapText),
        transformations,
        pipeline: buildPipelineDefinition({
          sourceId,
          sourceName,
          targetId,
          targetName,
          transformations
        })
      })
      await refreshAll()
      setStatusError(false)
      setStatusMessage("Mapping saved")
    } catch (error) {
      setStatusError(true)
      setStatusMessage(String(error))
    } finally {
      setIsSubmitting(false)
    }
  }

  const onSaveWorkflow = async (event: FormEvent) => {
    event.preventDefault()
    if (!hasRepositoryContext) {
      setStatusError(true)
      setStatusMessage("Open a repository workspace before saving workflows")
      return
    }
    setIsSubmitting(true)
    setStatusMessage("")
    try {
      await saveWorkflow({
        id: workflowId,
        name: workflowName,
        is_active: workflowIsActive,
        tasks: parseWorkflowTaskArray(tasksText)
      })
      await refreshAll()
      setStatusError(false)
      setStatusMessage("Workflow saved")
    } catch (error) {
      setStatusError(true)
      setStatusMessage(String(error))
    } finally {
      setIsSubmitting(false)
    }
  }

  const onExecuteWorkflow = async (event: FormEvent) => {
    event.preventDefault()
    if (!hasRepositoryContext) {
      setStatusError(true)
      setStatusMessage("Open a repository workspace before executing workflows")
      return
    }
    setIsSubmitting(true)
    setStatusMessage("")
    try {
      const sessionContext = parseRecord(sessionContextText)
      const result = await executeWorkflow({
        workflow_id: executionWorkflowId,
        mapping_payloads: parseRecord(mappingPayloadsText),
        session_context: sessionContext,
        pipeline_snapshots: buildPipelineSnapshots(executionWorkflowId, workflows, mappings)
      })
      await refreshSessions(sessionWorkflowFilter)
      setStatusError(!result.success)
      setStatusMessage(`Execution ${result.status} for session ${result.session.id}`)
    } catch (error) {
      setStatusError(true)
      setStatusMessage(String(error))
    } finally {
      setIsSubmitting(false)
    }
  }

  const onConnectRepository = async (event: FormEvent) => {
    event.preventDefault()
    setIsConnectingRepository(true)
    setRepositoryConnected(null)
    setRepositoryMessage("")
    try {
      const result = await connectRepository({
        provider,
        postgres,
        sqlite
      })
      setRepositoryConnected(result.success)
      setRepositoryMessage(result.message)
      if (result.success) {
        await Promise.all([refreshRepositoryManagement(), refreshAll()])
      }
    } catch (error) {
      setRepositoryConnected(false)
      setRepositoryMessage(String(error))
    } finally {
      setIsConnectingRepository(false)
    }
  }

  const onOpenRepositoryWorkspace = async (repositoryId: string) => {
    setOpeningRepositoryId(repositoryId)
    try {
      await applyRepositoryContext(repositoryId)
    } catch (error) {
      setRepositoryConnected(false)
      setRepositoryMessage(String(error))
    } finally {
      setOpeningRepositoryId(null)
    }
  }

  const applyRepositoryContext = async (
    repositoryId: string,
    showSuccessMessage = true
  ): Promise<boolean> => {
    setIsApplyingRepositoryContext(true)
    setRepositoryConnected(null)
    setRepositoryMessage("")
    try {
      const result = await openRepositoryWorkspace(repositoryId)
      setRepositoryConnected(result.success)
      if (!result.success) {
        setRepositoryMessage(result.message)
        return false
      }
      if (showSuccessMessage) {
        setRepositoryMessage(result.message)
      }
      await Promise.all([refreshRepositoryManagement(), refreshAll(sessionWorkflowFilter)])
      setStatusError(false)
      setStatusMessage(
        showSuccessMessage ? `Repository context set to ${repositoryId}` : ""
      )
      return true
    } catch (error) {
      setRepositoryConnected(false)
      setRepositoryMessage(String(error))
      return false
    } finally {
      setIsApplyingRepositoryContext(false)
    }
  }

  const onTransformationTextChange = (value: string) => {
    setTransformationsText(value)
    try {
      parseTransformationArray(value)
      setPipelineValidationMessage("")
    } catch {
      setPipelineValidationMessage("Transformation JSON is invalid and blocks pipeline composition")
    }
  }

  const onPaletteDragStart = (event: DragEvent<HTMLButtonElement>) => {
    event.dataTransfer.setData("text/x-pipeline-new", "transformation")
    setPipelineDragState({
      draggedTransformationIndex: null,
      isPaletteDrag: true
    })
  }

  const onTransformationDragStart = (
    event: DragEvent<HTMLButtonElement>,
    transformationIndex: number
  ) => {
    event.dataTransfer.setData("text/x-pipeline-index", String(transformationIndex))
    setPipelineDragState({
      draggedTransformationIndex: transformationIndex,
      isPaletteDrag: false
    })
  }

  const applyDropAtTransformationIndex = (targetIndex: number) => {
    if (pipelineDragState.isPaletteDrag) {
      const nextStep = buildDefaultTransformationStep(transformationDrafts)
      const nextTransformations = [...transformationDrafts]
      nextTransformations.splice(targetIndex, 0, nextStep)
      setTransformationsText(JSON.stringify(nextTransformations))
      setPipelineValidationMessage("")
      setPipelineDragState(defaultPipelineDragState)
      return
    }
    if (pipelineDragState.draggedTransformationIndex === null) {
      return
    }
    const normalizedTargetIndex =
      pipelineDragState.draggedTransformationIndex < targetIndex ? targetIndex - 1 : targetIndex
    if (normalizedTargetIndex === pipelineDragState.draggedTransformationIndex) {
      setPipelineDragState(defaultPipelineDragState)
      return
    }
    const nextTransformations = [...transformationDrafts]
    const [draggedItem] = nextTransformations.splice(pipelineDragState.draggedTransformationIndex, 1)
    nextTransformations.splice(normalizedTargetIndex, 0, draggedItem)
    setTransformationsText(JSON.stringify(nextTransformations))
    setPipelineValidationMessage("")
    setPipelineDragState(defaultPipelineDragState)
  }

  const onCanvasDrop = (event: DragEvent<HTMLDivElement>, targetIndex: number) => {
    event.preventDefault()
    applyDropAtTransformationIndex(targetIndex)
  }

  const onCanvasDragOver = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
  }

  const onRemoveTransformation = (id: string) => {
    const nextTransformations = transformationDrafts.filter((step) => step.id !== id)
    setTransformationsText(JSON.stringify(nextTransformations))
    setPipelineValidationMessage("")
  }

  return (
    <main className="admin-shell">
      <section className="admin-grid">
        {activeModule === "repository" ? (
          <article className="admin-card">
            <h2>Repository Service</h2>
            <p>Configure repository services, inspect details, and open a repository workspace.</p>
            <form className="admin-form repository-form" onSubmit={onConnectRepository}>
              <label>
                Provider
                <select
                  value={provider}
                  onChange={(event) => {
                    setProvider(event.target.value as DatabaseProvider)
                    setRepositoryConnected(null)
                  }}
                >
                  <option value="postgres">PostgreSQL</option>
                  <option value="sqlite">SQLite</option>
                </select>
              </label>

              {provider === "postgres" ? (
                <>
                  <label>
                    Host
                    <input
                      value={postgres.host}
                      onChange={(event) => {
                        setPostgres({ ...postgres, host: event.target.value })
                        setRepositoryConnected(null)
                      }}
                    />
                  </label>
                  <label>
                    Port
                    <input
                      type="number"
                      value={postgres.port}
                      onChange={(event) => {
                        setPostgres({ ...postgres, port: Number(event.target.value) })
                        setRepositoryConnected(null)
                      }}
                    />
                  </label>
                  <label>
                    Database
                    <input
                      value={postgres.database}
                      onChange={(event) => {
                        setPostgres({ ...postgres, database: event.target.value })
                        setRepositoryConnected(null)
                      }}
                    />
                  </label>
                  <label>
                    User
                    <input
                      value={postgres.user}
                      onChange={(event) => {
                        setPostgres({ ...postgres, user: event.target.value })
                        setRepositoryConnected(null)
                      }}
                    />
                  </label>
                  <label>
                    Password
                    <input
                      type="password"
                      value={postgres.password}
                      onChange={(event) => {
                        setPostgres({ ...postgres, password: event.target.value })
                        setRepositoryConnected(null)
                      }}
                    />
                  </label>
                </>
              ) : (
                <label>
                  SQLite File Path
                  <input
                    value={sqlite.filePath}
                    onChange={(event) => {
                      setSqlite({ filePath: event.target.value })
                      setRepositoryConnected(null)
                    }}
                  />
                </label>
              )}
              <button disabled={isConnectingRepository} type="submit">
                {isConnectingRepository ? "Connecting..." : "Connect Repository"}
              </button>
            </form>
            {repositoryConnected !== null ? (
              <p className={repositoryConnected ? "status-success" : "status-error"}>
                {repositoryMessage}
              </p>
            ) : null}
            <div className="repository-services">
              <div className="repository-services-header">
                <h3>Existing Services</h3>
                <button
                  type="button"
                  className="secondary-action"
                  onClick={() => void refreshRepositoryManagement()}
                  disabled={isLoadingRepositoryServices}
                >
                  {isLoadingRepositoryServices ? "Refreshing..." : "Refresh"}
                </button>
              </div>
              {repositoryServices.length === 0 ? (
                <p className="repository-empty">
                  {isLoadingRepositoryServices
                    ? "Loading services..."
                    : "No repository services registered yet."}
                </p>
              ) : (
                <div className="repository-service-list">
                  {repositoryServices.map((service) => (
                    <article className="repository-service-item" key={service.id}>
                      <div className="repository-service-top">
                        <div>
                          <strong>{service.name}</strong>
                          <p>{service.provider === "postgres" ? "PostgreSQL" : "SQLite"}</p>
                        </div>
                        <span
                          className={
                            service.id === activeRepositoryId
                              ? "repository-tag-active"
                              : "repository-tag"
                          }
                        >
                          {service.id === activeRepositoryId ? "Active" : "Available"}
                        </span>
                      </div>
                      <dl className="repository-details">
                        <div>
                          <dt>Repository ID</dt>
                          <dd>{service.id}</dd>
                        </div>
                        <div>
                          <dt>Updated</dt>
                          <dd>{new Date(service.updatedAt).toLocaleString()}</dd>
                        </div>
                        {service.provider === "postgres" && service.postgres ? (
                          <>
                            <div>
                              <dt>Host</dt>
                              <dd>{service.postgres.host}</dd>
                            </div>
                            <div>
                              <dt>Port</dt>
                              <dd>{service.postgres.port}</dd>
                            </div>
                            <div>
                              <dt>Database</dt>
                              <dd>{service.postgres.database}</dd>
                            </div>
                            <div>
                              <dt>User</dt>
                              <dd>{service.postgres.user}</dd>
                            </div>
                          </>
                        ) : null}
                        {service.provider === "sqlite" && service.sqlite ? (
                          <div>
                            <dt>File Path</dt>
                            <dd>{service.sqlite.file_path}</dd>
                          </div>
                        ) : null}
                      </dl>
                      <button
                        type="button"
                        onClick={() => void onOpenRepositoryWorkspace(service.id)}
                        disabled={openingRepositoryId === service.id}
                      >
                        {openingRepositoryId === service.id
                          ? "Opening Workspace..."
                          : "Open Workspace"}
                      </button>
                    </article>
                  ))}
                </div>
              )}
            </div>
          </article>
        ) : null}

        {activeModule === "mappings" ? (
          <article className="admin-card">
            <h2>Mapping Designer</h2>
            <MappingDesignerCanvas
              key={mappingId}
              sourceId={sourceId}
              sourceName={sourceName}
              targetId={targetId}
              targetName={targetName}
              initialTransformations={transformationDrafts}
              initialPipeline={mappingPipeline}
              onChange={(transformations, pipeline) => {
                setTransformationsText(JSON.stringify(transformations))
                setCustomPipeline(pipeline)
              }}
            />
            <div className="mapping-links-card">
              <h3>Persisted Node Links</h3>
              {(mappingPipeline.links ?? []).length === 0 ? (
                <p className="repository-empty">No links yet.</p>
              ) : (
                <ul>
                  {(mappingPipeline.links ?? []).map((link) => (
                    <li key={`${link.source_node_id}:${link.target_node_id}`}>
                      {link.source_node_id} → {link.target_node_id}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {mappingValidationErrors.length > 0 ? (
              <div className="mapping-validation-errors">
                <strong>Validation issues</strong>
                <ul>
                  {mappingValidationErrors.map((error) => (
                    <li key={error}>{error}</li>
                  ))}
                </ul>
              </div>
            ) : null}
            <form className="admin-form" onSubmit={onSaveMapping}>
              <label>
                Mapping ID
                <input value={mappingId} onChange={(event) => setMappingId(event.target.value)} />
              </label>
              <label>
                Mapping Name
                <input value={mappingName} onChange={(event) => setMappingName(event.target.value)} />
              </label>
              <label>
                Source ID
                <input value={sourceId} onChange={(event) => setSourceId(event.target.value)} />
              </label>
              <label>
                Source Name
                <input value={sourceName} onChange={(event) => setSourceName(event.target.value)} />
              </label>
              <label>
                Source Kind
                <input value={sourceKind} onChange={(event) => setSourceKind(event.target.value)} />
              </label>
              <label>
                Source Configuration JSON
                <textarea
                  rows={3}
                  value={sourceConfig}
                  onChange={(event) => setSourceConfig(event.target.value)}
                />
              </label>
              <label>
                Target ID
                <input value={targetId} onChange={(event) => setTargetId(event.target.value)} />
              </label>
              <label>
                Target Name
                <input value={targetName} onChange={(event) => setTargetName(event.target.value)} />
              </label>
              <label>
                Target Kind
                <input value={targetKind} onChange={(event) => setTargetKind(event.target.value)} />
              </label>
              <label>
                Target Configuration JSON
                <textarea
                  rows={3}
                  value={targetConfig}
                  onChange={(event) => setTargetConfig(event.target.value)}
                />
              </label>
              <label>
                Field Map JSON
                <textarea
                  rows={3}
                  value={fieldMapText}
                  onChange={(event) => setFieldMapText(event.target.value)}
                />
              </label>

              <button disabled={isSubmitting || mappingValidationErrors.length > 0} type="submit">
                Save Mapping
              </button>
            </form>
            <div className="admin-list">
              {mappings.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setMappingId(item.id)
                    setMappingName(item.name)
                    setSourceId(item.source.id)
                    setSourceName(item.source.name)
                    setSourceKind(item.source.kind)
                    setSourceConfig(JSON.stringify(item.source.configuration))
                    setTargetId(item.target.id)
                    setTargetName(item.target.name)
                    setTargetKind(item.target.kind)
                    setTargetConfig(JSON.stringify(item.target.configuration))
                    setFieldMapText(JSON.stringify(item.field_map))
                    const orderedTransformations = orderTransformationsByPipeline(
                      item.transformations,
                      item.pipeline
                    )
                    setTransformationsText(JSON.stringify(orderedTransformations))
                    setCustomPipeline(item.pipeline)
                    setPipelineValidationMessage("")
                  }}
                >
                  {item.name}
                </button>
              ))}
            </div>
          </article>
        ) : null}

        {activeModule === "workflows" ? (
          <article className="admin-card">
            <h2>Workflow Management</h2>
            <form
              className="admin-form"
              onSubmit={(event) => {
                event.preventDefault()
                void applyRepositoryContext(selectedRepositoryContextId)
              }}
            >
              <label>
                Repository Context
                <select
                  value={selectedRepositoryContextId}
                  onChange={(event) => setSelectedRepositoryContextId(event.target.value)}
                  disabled={!hasRepositoryServices || isApplyingRepositoryContext}
                >
                  {hasRepositoryServices ? null : <option value="">No repository available</option>}
                  {repositoryServices.map((service) => (
                    <option key={service.id} value={service.id}>
                      {service.name}
                    </option>
                  ))}
                </select>
              </label>
              <button
                disabled={
                  !selectedRepositoryContextId ||
                  isApplyingRepositoryContext ||
                  selectedRepositoryContextId === activeRepositoryId
                }
                type="submit"
              >
                {isApplyingRepositoryContext ? "Applying..." : "Apply Repository Context"}
              </button>
            </form>
            {hasRepositoryContext ? (
              <p className="repository-empty">Current repository context: {activeRepositoryId}</p>
            ) : (
              <p className="repository-empty">
                Open a repository workspace to create and execute workflows.
              </p>
            )}
            <form className="admin-form" onSubmit={onSaveWorkflow}>
              <label>
                Workflow ID
                <input value={workflowId} onChange={(event) => setWorkflowId(event.target.value)} />
              </label>
              <label>
                Workflow Name
                <input
                  value={workflowName}
                  onChange={(event) => setWorkflowName(event.target.value)}
                />
              </label>
              <label className="checkbox-field">
                <input
                  type="checkbox"
                  checked={workflowIsActive}
                  onChange={(event) => setWorkflowIsActive(event.target.checked)}
                />
                Active Workflow
              </label>
              <WorkflowDesignerCanvas
                key={workflowId}
                initialTasks={safelyParseWorkflowTaskArray(tasksText)}
                mappings={mappings}
                onChange={(tasks) => setTasksText(JSON.stringify(tasks))}
              />
              <button disabled={isSubmitting || !hasRepositoryContext} type="submit">
                Save Workflow
              </button>
            </form>
            <div className="admin-list">
              {workflows.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setWorkflowId(item.id)
                    setWorkflowName(item.name)
                    setWorkflowIsActive(item.is_active)
                    setTasksText(JSON.stringify(item.tasks))
                    setExecutionWorkflowId(item.id)
                  }}
                >
                  {item.name}
                </button>
              ))}
            </div>
            <form className="admin-form" onSubmit={onExecuteWorkflow}>
              <label>
                Workflow ID
                <input
                  value={executionWorkflowId}
                  onChange={(event) => setExecutionWorkflowId(event.target.value)}
                />
              </label>
              <label>
                Mapping Payloads JSON Object
                <textarea
                  rows={6}
                  value={mappingPayloadsText}
                  onChange={(event) => setMappingPayloadsText(event.target.value)}
                />
              </label>
              <label>
                Session Context JSON Object
                <textarea
                  rows={3}
                  value={sessionContextText}
                  onChange={(event) => setSessionContextText(event.target.value)}
                />
              </label>
              <button disabled={isSubmitting || !hasRepositoryContext} type="submit">
                Execute Workflow
              </button>
            </form>
          </article>
        ) : null}

        {activeModule === "sessions" ? (
          <article className="admin-card">
            <h2>Session Management</h2>
            <form
              className="admin-form"
              onSubmit={(event) => {
                event.preventDefault()
                void applyRepositoryContext(selectedRepositoryContextId)
              }}
            >
              <label>
                Repository Context
                <select
                  value={selectedRepositoryContextId}
                  onChange={(event) => setSelectedRepositoryContextId(event.target.value)}
                  disabled={!hasRepositoryServices || isApplyingRepositoryContext}
                >
                  {hasRepositoryServices ? null : <option value="">No repository available</option>}
                  {repositoryServices.map((service) => (
                    <option key={service.id} value={service.id}>
                      {service.name}
                    </option>
                  ))}
                </select>
              </label>
              <button
                disabled={
                  !selectedRepositoryContextId ||
                  isApplyingRepositoryContext ||
                  selectedRepositoryContextId === activeRepositoryId
                }
                type="submit"
              >
                {isApplyingRepositoryContext ? "Applying..." : "Apply Repository Context"}
              </button>
            </form>
            {hasRepositoryContext ? (
              <p className="repository-empty">Current repository context: {activeRepositoryId}</p>
            ) : (
              <p className="repository-empty">
                Open a repository workspace to review session history.
              </p>
            )}
            <form
              className="admin-form"
              onSubmit={(event) => {
                event.preventDefault()
                void refreshAll(sessionWorkflowFilter)
              }}
            >
              <label>
                Workflow Filter
                <input
                  placeholder="Optional workflow ID"
                  value={sessionWorkflowFilter}
                  onChange={(event) => setSessionWorkflowFilter(event.target.value)}
                />
              </label>
              <button disabled={!hasRepositoryContext} type="submit">
                Refresh Sessions
              </button>
            </form>
            <div className="admin-session-list">
              {sortedSessions.map((session) => (
                <div className="session-item" key={session.id}>
                  <strong>{session.id}</strong>
                  <span>Workflow: {session.workflow_id}</span>
                  <span>{session.status}</span>
                  <span>{new Date(session.started_at).toLocaleString()}</span>
                  <pre>{JSON.stringify(session.metrics, null, 2)}</pre>
                  <pre>{JSON.stringify(session.logs, null, 2)}</pre>
                </div>
              ))}
            </div>
          </article>
        ) : null}
      </section>
      {statusMessage && (
        <p className={statusError ? "status-error" : "status-success"}>{statusMessage}</p>
      )}
    </main>
  )
}

function parseRecord(value: string): Record<string, unknown> {
  const parsed = JSON.parse(value) as unknown
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
    throw new Error("Expected JSON object")
  }
  return parsed as Record<string, unknown>
}

function parseStringRecord(value: string): Record<string, string> {
  const parsed = parseRecord(value)
  const normalized: Record<string, string> = {}
  Object.entries(parsed).forEach(([key, item]) => {
    normalized[key] = String(item)
  })
  return normalized
}

function parseArray(value: string): Array<Record<string, unknown>> {
  const parsed = JSON.parse(value) as unknown
  if (!Array.isArray(parsed)) {
    throw new Error("Expected JSON array")
  }
  return parsed as Array<Record<string, unknown>>
}

function parseTransformationArray(value: string): TransformationStepRequest[] {
  return parseArray(value).map((item) => {
    const id = item.id
    const transformerType = item.transformer_type
    const options = item.options
    if (typeof id !== "string" || typeof transformerType !== "string") {
      throw new Error("Each transformation requires string id and transformer_type")
    }
    return {
      id,
      transformer_type: transformerType,
      options:
        typeof options === "object" && options !== null
          ? (options as Record<string, unknown>)
          : {}
    }
  })
}

function parseWorkflowTaskArray(value: string): WorkflowTaskRequest[] {
  return parseArray(value).map((item) => {
    const id = item.id
    const taskType = item.task_type
    const mappingId = item.mapping_id
    const nextTaskIds = item.next_task_ids
    const sessionContext = item.session_context
    if (
      typeof id !== "string" ||
      (taskType !== "start" && taskType !== "mapping" && taskType !== "end")
    ) {
      throw new Error("Each workflow task requires id and valid task_type")
    }
    return {
      id,
      task_type: taskType,
      mapping_id: typeof mappingId === "string" ? mappingId : null,
      next_task_ids: Array.isArray(nextTaskIds) ? nextTaskIds.map((entry) => String(entry)) : [],
      session_context:
        typeof sessionContext === "object" && sessionContext !== null
          ? (sessionContext as Record<string, unknown>)
          : {}
    }
  })
}

function safelyParseTransformationArray(value: string): TransformationStepRequest[] {
  try {
    return parseTransformationArray(value)
  } catch {
    return []
  }
}

function safelyParseWorkflowTaskArray(value: string): WorkflowTaskRequest[] {
  try {
    return parseWorkflowTaskArray(value)
  } catch {
    return []
  }
}

function buildPipelineDefinition({
  sourceId,
  sourceName,
  targetId,
  targetName,
  transformations
}: {
  sourceId: string
  sourceName: string
  targetId: string
  targetName: string
  transformations: TransformationStepRequest[]
}): PipelineDefinitionRequest {
  const nodes: PipelineNodeRequest[] = [
    {
      id: sourceId,
      node_type: "source",
      label: sourceName
    },
    ...transformations.map((step) => ({
      id: step.id,
      node_type: "transformation" as const,
      label: step.transformer_type
    })),
    {
      id: targetId,
      node_type: "target",
      label: targetName
    }
  ]
  const links: PipelineLinkRequest[] = []
  for (let index = 0; index < nodes.length - 1; index += 1) {
    links.push({
      source_node_id: nodes[index].id,
      target_node_id: nodes[index + 1].id
    })
  }
  return { nodes, links }
}

function validateMappingDraft({
  mappingId,
  mappingName,
  sourceId,
  sourceName,
  sourceConfig,
  targetId,
  targetName,
  targetConfig,
  fieldMapText,
  transformationsText,
  pipeline
}: {
  mappingId: string
  mappingName: string
  sourceId: string
  sourceName: string
  sourceConfig: string
  targetId: string
  targetName: string
  targetConfig: string
  fieldMapText: string
  transformationsText: string
  pipeline: PipelineDefinitionRequest
}): string[] {
  const errors: string[] = []
  if (!mappingId.trim()) {
    errors.push("Mapping ID is required")
  }
  if (!mappingName.trim()) {
    errors.push("Mapping name is required")
  }
  if (!sourceId.trim() || !sourceName.trim()) {
    errors.push("Source ID and name are required")
  }
  if (!targetId.trim() || !targetName.trim()) {
    errors.push("Target ID and name are required")
  }
  try {
    parseRecord(sourceConfig)
  } catch {
    errors.push("Source configuration must be a valid JSON object")
  }
  try {
    parseRecord(targetConfig)
  } catch {
    errors.push("Target configuration must be a valid JSON object")
  }
  try {
    parseStringRecord(fieldMapText)
  } catch {
    errors.push("Field map must be a valid JSON object")
  }
  let transformations: TransformationStepRequest[] = []
  try {
    transformations = parseTransformationArray(transformationsText)
  } catch {
    errors.push("Transformations JSON must be a valid array")
  }
  const seenTransformationIds = new Set<string>()
  transformations.forEach((step) => {
    if (seenTransformationIds.has(step.id)) {
      errors.push(`Duplicate transformation id: ${step.id}`)
      return
    }
    seenTransformationIds.add(step.id)
  })
  const pipelineNodes = pipeline.nodes ?? []
  const pipelineLinks = pipeline.links ?? []
  if (pipelineNodes.length < 2) {
    errors.push("Pipeline must include source and target nodes")
  }
  if (pipelineNodes[0]?.node_type !== "source") {
    errors.push("Pipeline must start with a source node")
  }
  if (pipelineNodes[pipelineNodes.length - 1]?.node_type !== "target") {
    errors.push("Pipeline must end with a target node")
  }
  if (pipelineLinks.length !== Math.max(0, pipelineNodes.length - 1)) {
    errors.push("Pipeline links must connect each neighboring node")
  }
  return errors
}

function buildPipelineSnapshots(
  workflowId: string,
  workflows: WorkflowModel[],
  mappings: MappingModel[]
): Record<string, PipelineDefinitionRequest> {
  const workflow = workflows.find((item) => item.id === workflowId)
  const mappingIds = new Set(
    workflow?.tasks.filter((task) => task.mapping_id).map((task) => String(task.mapping_id)) ?? []
  )
  const snapshots: Record<string, PipelineDefinitionRequest> = {}
  mappings.forEach((mapping) => {
    if (!mappingIds.has(mapping.id) || !mapping.pipeline) {
      return
    }
    snapshots[mapping.id] = mapping.pipeline
  })
  return snapshots
}

function buildDefaultTransformationStep(
  currentSteps: TransformationStepRequest[]
): TransformationStepRequest {
  const existingIds = new Set(currentSteps.map((step) => step.id))
  let index = currentSteps.length + 1
  let id = `step-${index}`
  while (existingIds.has(id)) {
    index += 1
    id = `step-${index}`
  }
  return {
    id,
    transformer_type: "json",
    options: {}
  }
}

function orderTransformationsByPipeline(
  transformations: TransformationStepRequest[],
  pipeline: PipelineDefinitionRequest | undefined
): TransformationStepRequest[] {
  if (!pipeline || !pipeline.nodes) {
    return transformations
  }
  const byId = new Map(transformations.map((step) => [step.id, step]))
  const ordered = pipeline.nodes
    .filter((node) => node.node_type === "transformation")
    .map((node) => byId.get(node.id))
    .filter((step): step is TransformationStepRequest => Boolean(step))
  const missing = transformations.filter((step) => !ordered.some((item) => item.id === step.id))
  return [...ordered, ...missing]
}
