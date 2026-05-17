from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func

from app.api import admin, chat, health, knowledge
from app.core.config import get_settings
from app.db import SessionLocal, init_db_with_retry
from app.models import KnowledgeDocument
from app.services.seed import seed_demo_knowledge
from app.services.vector_store import vector_store

settings = get_settings()

app = FastAPI(
    title="АИС «Нейросотрудник АПК»",
    description="Демонстрационный стенд AI-сотрудника для обработки обращений пользователей.",
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(knowledge.router)


@app.on_event("startup")
def startup() -> None:
    init_db_with_retry()
    try:
        vector_store.ensure_collection()
    except Exception:
        pass

    with SessionLocal() as db:
        document_count = db.query(func.count(KnowledgeDocument.id)).scalar() or 0
        if document_count == 0:
            seed_demo_knowledge(db)


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "АИС «Нейросотрудник АПК»", "docs": "/api/docs"}

