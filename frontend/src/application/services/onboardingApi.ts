import type {
  AdminSetupInput,
  ConnectionTestResult,
  DatabaseProvider,
  OnboardingCompletionResult,
  PostgresSetupInput,
  SqliteSetupInput
} from "../../domain/database"
import type { components } from "../../shared/api-types.generated"

const API_BASE_URL = "http://localhost:8000/api"

interface TestConnectionInput {
  provider: DatabaseProvider
  postgres: PostgresSetupInput
  sqlite: SqliteSetupInput
}

interface CompleteOnboardingInput {
  provider: DatabaseProvider
  postgres: PostgresSetupInput
  sqlite: SqliteSetupInput
  admin: AdminSetupInput
}

type DatabaseConnectionTestRequest = components["schemas"]["DatabaseConnectionTestRequest"]
type DatabaseConnectionTestResponse = components["schemas"]["DatabaseConnectionTestResponse"]
type OnboardingCompletionRequest = components["schemas"]["OnboardingCompletionRequest"]
type OnboardingCompletionResponse = components["schemas"]["OnboardingCompletionResponse"]

export async function fetchOnboardingStatus(): Promise<boolean> {
  const response = await fetch(`${API_BASE_URL}/onboarding/status`)
  if (!response.ok) {
    return false
  }
  const payload = (await response.json()) as {
    onboarding_completed?: unknown
  }
  return payload.onboarding_completed === true
}

export async function testConnection(
  input: TestConnectionInput
): Promise<ConnectionTestResult> {
  const requestPayload: DatabaseConnectionTestRequest = buildDatabasePayload(input)
  const response = await fetch(`${API_BASE_URL}/onboarding/database/test-connection`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(requestPayload)
  })

  const payload = (await response.json()) as Partial<DatabaseConnectionTestResponse> & {
    detail?: unknown
  }

  if (!response.ok) {
    const detail = payload?.detail ?? "Connection test failed"
    return {
      provider: input.provider,
      success: false,
      message: String(detail)
    }
  }

  return {
    provider: payload.provider ?? input.provider,
    success: payload.success ?? false,
    message: payload.message ?? "Connection test failed"
  }
}

export async function completeOnboarding(
  input: CompleteOnboardingInput
): Promise<OnboardingCompletionResult> {
  const requestPayload: OnboardingCompletionRequest = {
    ...buildDatabasePayload(input),
    admin: {
      email: input.admin.email,
      full_name: input.admin.fullName,
      password: input.admin.password
    }
  }
  const response = await fetch(`${API_BASE_URL}/onboarding/complete`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(requestPayload)
  })

  const payload = (await response.json()) as Partial<OnboardingCompletionResponse> & {
    detail?: unknown
  }

  if (!response.ok) {
    const detail = payload?.detail ?? "Onboarding completion failed"
    return {
      provider: input.provider,
      success: false,
      message: String(detail),
      configPath: null
    }
  }

  return {
    provider: payload.provider ?? input.provider,
    success: payload.success ?? false,
    message: payload.message ?? "Onboarding completion failed",
    configPath: payload.config_path ?? null
  }
}

function buildDatabasePayload(input: TestConnectionInput | CompleteOnboardingInput) {
  return {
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
}
