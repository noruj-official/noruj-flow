import type { components } from "../../shared/api-types.generated"

const API_BASE_URL = "http://localhost:8000/api"

export type MappingModel = components["schemas"]["MappingResponse"]
export type WorkflowModel = components["schemas"]["WorkflowResponse"]
export type SessionModel = components["schemas"]["SessionResponse"]

type MappingUpsertRequest = components["schemas"]["MappingUpsertRequest"]
type WorkflowUpsertRequest = components["schemas"]["WorkflowUpsertRequest"]
type WorkflowExecutionRequest = components["schemas"]["WorkflowExecutionRequest"]
type WorkflowExecutionResponse = components["schemas"]["WorkflowExecutionResponse"]

async function parseResponse<T>(response: Response, fallbackMessage: string): Promise<T> {
  const payload = (await response.json()) as T & { detail?: unknown }
  if (!response.ok) {
    throw new Error(String(payload.detail ?? fallbackMessage))
  }
  return payload
}

export async function saveMapping(payload: MappingUpsertRequest): Promise<MappingModel> {
  const response = await fetch(`${API_BASE_URL}/etl/mappings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  })
  return parseResponse<MappingModel>(response, "Unable to save mapping")
}

export async function fetchMappings(): Promise<MappingModel[]> {
  const response = await fetch(`${API_BASE_URL}/etl/mappings`)
  return parseResponse<MappingModel[]>(response, "Unable to load mappings")
}

export async function saveWorkflow(payload: WorkflowUpsertRequest): Promise<WorkflowModel> {
  const response = await fetch(`${API_BASE_URL}/etl/workflows`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  })
  return parseResponse<WorkflowModel>(response, "Unable to save workflow")
}

export async function fetchWorkflows(): Promise<WorkflowModel[]> {
  const response = await fetch(`${API_BASE_URL}/etl/workflows`)
  return parseResponse<WorkflowModel[]>(response, "Unable to load workflows")
}

export async function executeWorkflow(
  payload: WorkflowExecutionRequest
): Promise<WorkflowExecutionResponse> {
  const response = await fetch(`${API_BASE_URL}/etl/execute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  })
  return parseResponse<WorkflowExecutionResponse>(response, "Unable to execute workflow")
}

export async function fetchSessions(workflowId?: string): Promise<SessionModel[]> {
  const params = workflowId ? `?workflow_id=${encodeURIComponent(workflowId)}` : ""
  const response = await fetch(`${API_BASE_URL}/etl/sessions${params}`)
  return parseResponse<SessionModel[]>(response, "Unable to load sessions")
}
