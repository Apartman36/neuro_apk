from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import ChatFinalizeRequest, ChatFinalizeResponse, ChatMessageRequest, ChatMessageResponse
from app.services.classifier import classification_service
from app.services.rag import rag_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/message", response_model=ChatMessageResponse)
def post_chat_message(payload: ChatMessageRequest, db: Session = Depends(get_db)) -> ChatMessageResponse:
    return rag_service.answer(db=db, session_id=payload.session_id, user_message=payload.message)


@router.post("/finalize", response_model=ChatFinalizeResponse)
def finalize_chat(payload: ChatFinalizeRequest, db: Session = Depends(get_db)) -> ChatFinalizeResponse:
    try:
        return classification_service.finalize(db=db, session_id=payload.session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

