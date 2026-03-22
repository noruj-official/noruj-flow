from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.etl import router as etl_router
from app.api.routes.onboarding import router as onboarding_router


app = FastAPI(title="Noruj-Flow Backend", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(onboarding_router, prefix="/api")
app.include_router(etl_router, prefix="/api")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
