from fastapi import APIRouter, HTTPException

from app.api.schemas.onboarding import (
    DatabaseConnectionTestRequest,
    DatabaseConnectionTestResponse,
    OnboardingCompletionRequest,
    OnboardingCompletionResponse,
    OnboardingStatusResponse,
    PostgresConnectionRequest,
    RepositoryOpenRequest,
    RepositoryOpenResponse,
    RepositoryRegistrationRequest,
    RepositoryRegistrationResponse,
    RepositoryServiceListResponse,
    RepositoryServiceResponse,
    SqliteConnectionRequest,
)
from app.application.services.database_setup_service import DatabaseSetupService
from app.application.services.repository_registration_service import (
    RepositoryRegistrationService,
    RepositoryServiceInfo,
)
from app.domain.entities.admin_account import AdminBootstrapInput
from app.domain.entities.database_config import (
    PostgresConnectionSettings,
    SqliteConnectionSettings,
)


router = APIRouter(prefix="/onboarding", tags=["onboarding"])
database_setup_service = DatabaseSetupService()
repository_registration_service = RepositoryRegistrationService()


@router.post("/database/test-connection", response_model=DatabaseConnectionTestResponse)
def test_database_connection(
    payload: DatabaseConnectionTestRequest,
) -> DatabaseConnectionTestResponse:
    if payload.provider == "postgres":
        settings = _build_postgres_settings(payload.postgres)
        success, message = database_setup_service.test_postgres_connection(settings)
        return DatabaseConnectionTestResponse(
            provider="postgres",
            success=success,
            message=message,
        )

    settings = _build_sqlite_settings(payload.sqlite)
    success, message = database_setup_service.test_sqlite_connection(settings)
    return DatabaseConnectionTestResponse(
        provider="sqlite",
        success=success,
        message=message,
    )


@router.post("/complete", response_model=OnboardingCompletionResponse)
def complete_onboarding(payload: OnboardingCompletionRequest) -> OnboardingCompletionResponse:
    admin_input = AdminBootstrapInput(
        email=payload.admin.email,
        full_name=payload.admin.full_name,
        password=payload.admin.password,
    )
    if payload.provider == "postgres":
        result = database_setup_service.complete_postgres_setup(
            settings=_build_postgres_settings(payload.postgres),
            admin=admin_input,
        )
        return OnboardingCompletionResponse(
            provider="postgres",
            success=result.success,
            message=result.message,
            config_path=result.config_path,
        )
    result = database_setup_service.complete_sqlite_setup(
        settings=_build_sqlite_settings(payload.sqlite),
        admin=admin_input,
    )
    return OnboardingCompletionResponse(
        provider="sqlite",
        success=result.success,
        message=result.message,
        config_path=result.config_path,
    )


@router.get("/status", response_model=OnboardingStatusResponse)
def get_onboarding_status() -> OnboardingStatusResponse:
    return OnboardingStatusResponse(
        onboarding_completed=database_setup_service.is_onboarding_completed()
    )


@router.post("/repository/register", response_model=RepositoryRegistrationResponse)
def register_repository(
    payload: RepositoryRegistrationRequest,
) -> RepositoryRegistrationResponse:
    if payload.provider == "postgres":
        result = repository_registration_service.register_postgres_repository(
            _build_postgres_settings(payload.postgres)
        )
        return RepositoryRegistrationResponse(
            provider="postgres",
            success=result.success,
            message=result.message,
            repository_id=result.repository_id,
        )
    result = repository_registration_service.register_sqlite_repository(
        _build_sqlite_settings(payload.sqlite)
    )
    return RepositoryRegistrationResponse(
        provider="sqlite",
        success=result.success,
        message=result.message,
        repository_id=result.repository_id,
    )


@router.get("/repository/services", response_model=RepositoryServiceListResponse)
def list_repository_services() -> RepositoryServiceListResponse:
    services = repository_registration_service.list_repository_services()
    active_repository_id: str | None = None
    for service in services:
        if service.is_active:
            active_repository_id = service.id
            break
    return RepositoryServiceListResponse(
        services=[_to_repository_service_response(service) for service in services],
        active_repository_id=active_repository_id,
    )


@router.post("/repository/open", response_model=RepositoryOpenResponse)
def open_repository_workspace(payload: RepositoryOpenRequest) -> RepositoryOpenResponse:
    result = repository_registration_service.open_repository_workspace(payload.repository_id)
    return RepositoryOpenResponse(
        success=result.success,
        message=result.message,
        repository_id=result.repository_id,
    )


def _build_postgres_settings(
    payload: PostgresConnectionRequest | None,
) -> PostgresConnectionSettings:
    if payload is None:
        raise HTTPException(status_code=400, detail="postgres payload is required")
    return PostgresConnectionSettings(
        host=payload.host,
        port=payload.port,
        database=payload.database,
        user=payload.user,
        password=payload.password,
    )


def _build_sqlite_settings(payload: SqliteConnectionRequest | None) -> SqliteConnectionSettings:
    if payload is None:
        raise HTTPException(status_code=400, detail="sqlite payload is required")
    return SqliteConnectionSettings(file_path=payload.file_path)


def _to_repository_service_response(service: RepositoryServiceInfo) -> RepositoryServiceResponse:
    return RepositoryServiceResponse(
        id=service.id,
        provider=service.provider,
        name=service.name,
        is_active=service.is_active,
        created_at=service.created_at,
        updated_at=service.updated_at,
        postgres=service.postgres,
        sqlite=service.sqlite,
    )
