from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models import RequestCategory, RequestStatus


class HealthComponent(BaseModel):
    ok: bool
    detail: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    backend: HealthComponent
    database: HealthComponent
    qdrant: HealthComponent
    lm_studio: HealthComponent
    model: str


class ChatMessageRequest(BaseModel):
    session_id: UUID | None = None
    message: str = Field(min_length=1, max_length=5000)


class SourceOut(BaseModel):
    title: str
    url: str
    score: float | None = None


class ChatMessageResponse(BaseModel):
    session_id: UUID
    answer: str
    sources: list[SourceOut]
    needs_contact: bool
    suggested_status: RequestStatus


class ChatFinalizeRequest(BaseModel):
    session_id: UUID


class ChatFinalizeResponse(BaseModel):
    request_id: UUID
    category: RequestCategory
    status: RequestStatus
    summary: str
    client_name: str | None = None
    client_email: str | None = None
    client_phone: str | None = None
    confidence: float | None = None


class ChatHistoryMessage(BaseModel):
    id: UUID
    role: str
    content: str
    created_at: datetime


class SupportRequestListItem(BaseModel):
    id: UUID
    session_id: UUID | None = None
    created_at: datetime
    updated_at: datetime
    category: RequestCategory
    status: RequestStatus
    client_name: str | None = None
    client_email: str | None = None
    client_phone: str | None = None
    summary: str
    confidence: float | None = None
    operator_comment: str | None = None


class SupportRequestDetail(SupportRequestListItem):
    messages: list[ChatHistoryMessage]
    sources: list[SourceOut]


class SupportRequestUpdate(BaseModel):
    status: RequestStatus | None = None
    operator_comment: str | None = Field(default=None, max_length=3000)


class KnowledgeDocumentOut(BaseModel):
    id: UUID
    url: str
    title: str
    section: str | None = None
    chunk_count: int
    created_at: datetime
    updated_at: datetime
    indexed_at: datetime | None = None


class CrawlStats(BaseModel):
    pages_crawled: int
    chunks_created: int
    indexed_count: int
    errors: list[str] = []
    used_seed_data: bool = False

