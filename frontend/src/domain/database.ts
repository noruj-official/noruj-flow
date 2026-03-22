import type { components } from "../shared/api-types.generated"

type AdminBootstrapContract = components["schemas"]["AdminBootstrapRequest"]
type ConnectionTestContract = components["schemas"]["DatabaseConnectionTestResponse"]
type CompletionContract = components["schemas"]["OnboardingCompletionResponse"]
type RepositoryConnectionContract = components["schemas"]["RepositoryRegistrationResponse"]
type RepositoryListContract = components["schemas"]["RepositoryServiceListResponse"]
type RepositoryServiceContract = components["schemas"]["RepositoryServiceResponse"]
type RepositoryOpenContract = components["schemas"]["RepositoryOpenResponse"]

export type DatabaseProvider = components["schemas"]["DatabaseConnectionTestRequest"]["provider"]

export type PostgresSetupInput = components["schemas"]["PostgresConnectionRequest"]

export interface SqliteSetupInput {
  filePath: string
}

export interface ConnectionTestResult {
  provider: ConnectionTestContract["provider"]
  success: ConnectionTestContract["success"]
  message: ConnectionTestContract["message"]
}

export interface RepositoryConnectionResult {
  provider: RepositoryConnectionContract["provider"]
  success: RepositoryConnectionContract["success"]
  message: RepositoryConnectionContract["message"]
  repositoryId: Exclude<RepositoryConnectionContract["repository_id"], undefined> | null
}

export interface RepositoryService {
  id: RepositoryServiceContract["id"]
  provider: RepositoryServiceContract["provider"]
  name: RepositoryServiceContract["name"]
  isActive: RepositoryServiceContract["is_active"]
  createdAt: RepositoryServiceContract["created_at"]
  updatedAt: RepositoryServiceContract["updated_at"]
  postgres: Exclude<RepositoryServiceContract["postgres"], undefined> | null
  sqlite: Exclude<RepositoryServiceContract["sqlite"], undefined> | null
}

export interface RepositoryServiceListResult {
  services: RepositoryService[]
  activeRepositoryId: Exclude<RepositoryListContract["active_repository_id"], undefined> | null
}

export interface RepositoryWorkspaceOpenResult {
  success: RepositoryOpenContract["success"]
  message: RepositoryOpenContract["message"]
  repositoryId: Exclude<RepositoryOpenContract["repository_id"], undefined> | null
}

export interface AdminSetupInput {
  email: AdminBootstrapContract["email"]
  fullName: AdminBootstrapContract["full_name"]
  password: AdminBootstrapContract["password"]
}

export interface OnboardingCompletionResult {
  provider: CompletionContract["provider"]
  success: CompletionContract["success"]
  message: CompletionContract["message"]
  configPath: Exclude<CompletionContract["config_path"], undefined> | null
}
