from fastapi import APIRouter

from app.db import check_database
from app.schemas import HealthComponent, HealthResponse
from app.services.llm import llm_client
from app.services.vector_store import vector_store

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    db_ok, db_detail = check_database()
    qdrant_ok, qdrant_detail = vector_store.check()
    lm_ok, lm_detail = llm_client.check()
    overall_ok = db_ok and qdrant_ok and lm_ok
    return HealthResponse(
        status="ok" if overall_ok else "degraded",
        backend=HealthComponent(ok=True, detail="FastAPI is running"),
        database=HealthComponent(ok=db_ok, detail=db_detail),
        qdrant=HealthComponent(ok=qdrant_ok, detail=qdrant_detail),
        lm_studio=HealthComponent(ok=lm_ok, detail=lm_detail),
        model=llm_client.settings.lm_studio_model,
    )

