from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import ChatMessage, RequestCategory, RequestSource, RequestStatus, SupportRequest
from app.schemas import (
    ChatHistoryMessage,
    SourceOut,
    SupportRequestDetail,
    SupportRequestListItem,
    SupportRequestUpdate,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _to_list_item(request: SupportRequest) -> SupportRequestListItem:
    return SupportRequestListItem(
        id=request.id,
        session_id=request.session_id,
        created_at=request.created_at,
        updated_at=request.updated_at,
        category=RequestCategory(request.category),
        status=RequestStatus(request.status),
        client_name=request.client_name,
        client_email=request.client_email,
        client_phone=request.client_phone,
        summary=request.summary,
        confidence=request.confidence,
        operator_comment=request.operator_comment,
    )


@router.get("/requests", response_model=list[SupportRequestListItem])
def list_requests(
    status: RequestStatus | None = Query(default=None),
    category: RequestCategory | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SupportRequestListItem]:
    query = db.query(SupportRequest).order_by(SupportRequest.created_at.desc())
    if status:
        query = query.filter(SupportRequest.status == status.value)
    if category:
        query = query.filter(SupportRequest.category == category.value)
    return [_to_list_item(item) for item in query.all()]


@router.get("/requests/{request_id}", response_model=SupportRequestDetail)
def get_request(request_id: UUID, db: Session = Depends(get_db)) -> SupportRequestDetail:
    request = db.get(SupportRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Support request not found")

    messages: list[ChatHistoryMessage] = []
    if request.session_id:
        rows = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == request.session_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        messages = [
            ChatHistoryMessage(id=row.id, role=row.role, content=row.content, created_at=row.created_at)
            for row in rows
        ]

    sources = (
        db.query(RequestSource)
        .filter(RequestSource.request_id == request.id)
        .order_by(RequestSource.score.desc().nullslast())
        .all()
    )

    base = _to_list_item(request).model_dump()
    return SupportRequestDetail(
        **base,
        messages=messages,
        sources=[SourceOut(title=source.document_title, url=source.document_url, score=source.score) for source in sources],
    )


@router.patch("/requests/{request_id}", response_model=SupportRequestListItem)
def update_request(
    request_id: UUID,
    payload: SupportRequestUpdate,
    db: Session = Depends(get_db),
) -> SupportRequestListItem:
    request = db.get(SupportRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Support request not found")
    if payload.status is not None:
        request.status = payload.status.value
    if payload.operator_comment is not None:
        request.operator_comment = payload.operator_comment
    db.commit()
    db.refresh(request)
    return _to_list_item(request)

