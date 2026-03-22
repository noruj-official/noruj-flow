from typing import Literal

from pydantic import BaseModel, Field


class PostgresConnectionRequest(BaseModel):
    host: str = Field(min_length=1)
    port: int = Field(ge=1, le=65535)
    database: str = Field(min_length=1)
    user: str = Field(min_length=1)
    password: str = Field(min_length=1)


class SqliteConnectionRequest(BaseModel):
    file_path: str = Field(min_length=1)


class DatabaseConnectionTestRequest(BaseModel):
    provider: Literal["postgres", "sqlite"]
    postgres: PostgresConnectionRequest | None = None
    sqlite: SqliteConnectionRequest | None = None


class DatabaseConnectionTestResponse(BaseModel):
    provider: Literal["postgres", "sqlite"]
    success: bool
    message: str


class RepositoryRegistrationRequest(BaseModel):
    provider: Literal["postgres", "sqlite"]
    postgres: PostgresConnectionRequest | None = None
    sqlite: SqliteConnectionRequest | None = None


class RepositoryRegistrationResponse(BaseModel):
    provider: Literal["postgres", "sqlite"]
    success: bool
    message: str
    repository_id: str | None = None


class RepositoryOpenRequest(BaseModel):
    repository_id: str = Field(min_length=1)


class RepositoryOpenResponse(BaseModel):
    success: bool
    message: str
    repository_id: str | None = None


class RepositoryServicePostgresDetailsResponse(BaseModel):
    host: str
    port: int
    database: str
    user: str


class RepositoryServiceSqliteDetailsResponse(BaseModel):
    file_path: str


class RepositoryServiceResponse(BaseModel):
    id: str
    provider: Literal["postgres", "sqlite"]
    name: str
    is_active: bool
    created_at: str
    updated_at: str
    postgres: RepositoryServicePostgresDetailsResponse | None = None
    sqlite: RepositoryServiceSqliteDetailsResponse | None = None


class RepositoryServiceListResponse(BaseModel):
    services: list[RepositoryServiceResponse]
    active_repository_id: str | None = None


class AdminBootstrapRequest(BaseModel):
    email: str = Field(min_length=5, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    full_name: str = Field(min_length=2)
    password: str = Field(min_length=8)


class OnboardingCompletionRequest(BaseModel):
    provider: Literal["postgres", "sqlite"]
    postgres: PostgresConnectionRequest | None = None
    sqlite: SqliteConnectionRequest | None = None
    admin: AdminBootstrapRequest


class OnboardingCompletionResponse(BaseModel):
    provider: Literal["postgres", "sqlite"]
    success: bool
    message: str
    config_path: str | None = None


class OnboardingStatusResponse(BaseModel):
    onboarding_completed: bool
