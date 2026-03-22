import type {
  DatabaseProvider,
  PostgresSetupInput,
  RepositoryConnectionResult,
  RepositoryServiceListResult,
  RepositoryWorkspaceOpenResult,
  SqliteSetupInput
} from "../../domain/database"
import type { components } from "../../shared/api-types.generated"

const API_BASE_URL = "http://localhost:8000/api"

interface ConnectRepositoryInput {
  provider: DatabaseProvider
  postgres: PostgresSetupInput
  sqlite: SqliteSetupInput
}

type RepositoryRegistrationRequest = components["schemas"]["RepositoryRegistrationRequest"]
type RepositoryRegistrationResponse = components["schemas"]["RepositoryRegistrationResponse"]
type RepositoryServiceListResponse = components["schemas"]["RepositoryServiceListResponse"]
type RepositoryOpenRequest = components["schemas"]["RepositoryOpenRequest"]
type RepositoryOpenResponse = components["schemas"]["RepositoryOpenResponse"]

async function parseResponse<T>(response: Response, fallbackMessage: string): Promise<T> {
  const payload = (await response.json()) as T & { detail?: unknown }
  if (!response.ok) {
    throw new Error(String(payload.detail ?? fallbackMessage))
  }
  return payload
}

export async function connectRepository(
  input: ConnectRepositoryInput
): Promise<RepositoryConnectionResult> {
  const requestPayload: RepositoryRegistrationRequest = {
    provider: input.provider,
    postgres:
      input.provider === "postgres"
        ? {
            host: input.postgres.host,
            port: input.postgres.port,
            database: input.postgres.database,
            user: input.postgres.user,
            password: input.postgres.password
          }
        : null,
    sqlite:
      input.provider === "sqlite"
        ? {
            file_path: input.sqlite.filePath
          }
        : null
  }
  const response = await fetch(`${API_BASE_URL}/onboarding/repository/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(requestPayload)
  })

  const payload = await parseResponse<RepositoryRegistrationResponse>(
    response,
    "Repository registration failed"
  )

  return {
    provider: payload.provider ?? input.provider,
    success: payload.success ?? false,
    message: payload.message ?? "Repository registration failed",
    repositoryId: payload.repository_id ?? null
  }
}

export async function fetchRepositoryServices(): Promise<RepositoryServiceListResult> {
  const response = await fetch(`${API_BASE_URL}/onboarding/repository/services`)
  const payload = await parseResponse<RepositoryServiceListResponse>(
    response,
    "Unable to load repository services"
  )
  return {
    activeRepositoryId: payload.active_repository_id ?? null,
    services: payload.services.map((service) => ({
      id: service.id,
      provider: service.provider,
      name: service.name,
      isActive: service.is_active,
      createdAt: service.created_at,
      updatedAt: service.updated_at,
      postgres: service.postgres ?? null,
      sqlite: service.sqlite ?? null
    }))
  }
}

export async function openRepositoryWorkspace(
  repositoryId: string
): Promise<RepositoryWorkspaceOpenResult> {
  const requestPayload: RepositoryOpenRequest = { repository_id: repositoryId }
  const response = await fetch(`${API_BASE_URL}/onboarding/repository/open`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(requestPayload)
  })
  const payload = await parseResponse<RepositoryOpenResponse>(
    response,
    "Unable to open repository workspace"
  )
  return {
    success: payload.success,
    message: payload.message,
    repositoryId: payload.repository_id ?? null
  }
}
