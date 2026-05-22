import json
import re
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import ChatMessage, ChatSession, RequestCategory, RequestSource, RequestStatus, SupportRequest
from app.schemas import ChatFinalizeResponse
from app.services.llm import llm_client
from app.services.text_utils import extract_email, extract_name, extract_phone, short_summary_from_messages
from app.services.vector_store import retrieve_chunks


CLASSIFICATION_SYSTEM_PROMPT = (
    "Ты классифицируешь обращения пользователей для демонстрационного стенда АИС «Нейросотрудник АПК». "
    "Верни только валидный JSON без Markdown. Не добавляй пояснений."
)

CATEGORIES = {item.value for item in RequestCategory}
STATUSES = {item.value for item in RequestStatus}


def _extract_json_object(text: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("JSON object not found")
    return json.loads(match.group(0))


def _category_by_keywords(text: str) -> RequestCategory:
    lowered = text.lower()
    if "семен" in lowered or "фгис" in lowered:
        return RequestCategory.fgis_semenovodstvo
    if "обуч" in lowered or "вебинар" in lowered or "тренинг" in lowered:
        return RequestCategory.training
    if "документ" in lowered or "инструкц" in lowered:
        return RequestCategory.documents
    if "сэдо" in lowered or "эдо" in lowered:
        return RequestCategory.edo_request
    if "сайт" in lowered and "заяв" in lowered:
        return RequestCategory.website_request
    if "ошиб" in lowered or "не работает" in lowered or "доступ" in lowered or "техподдерж" in lowered:
        return RequestCategory.technical_support
    if "колл" in lowered or "звон" in lowered or "перезвон" in lowered:
        return RequestCategory.call_center
    if "центр" in lowered or "организац" in lowered:
        return RequestCategory.general_info
    return RequestCategory.other


def _status_by_keywords(text: str) -> RequestStatus:
    lowered = text.lower()
    if any(word in lowered for word in ["перезвон", "созвон", "позвон", "свяжитесь"]):
        return RequestStatus.callback_required
    if any(word in lowered for word in ["заявк", "helpdesk", "service desk", "оформить"]):
        return RequestStatus.ticket_required
    if any(word in lowered for word in ["оператор", "специалист", "жалоба", "не работает", "ошибка"]):
        return RequestStatus.operator_required
    if len(lowered.split()) < 8:
        return RequestStatus.insufficient_information
    return RequestStatus.consultation_completed


def _safe_float(value: Any) -> float | None:
    try:
        number = float(value)
    except Exception:
        return None
    return max(0.0, min(1.0, number))


def _response_from_support_request(support_request: SupportRequest) -> ChatFinalizeResponse:
    return ChatFinalizeResponse(
        request_id=support_request.id,
        category=RequestCategory(support_request.category),
        status=RequestStatus(support_request.status),
        summary=support_request.summary,
        client_name=support_request.client_name,
        client_email=support_request.client_email,
        client_phone=support_request.client_phone,
        confidence=support_request.confidence,
    )


class ClassificationService:
    def classify_dialogue(self, messages: list[ChatMessage], session: ChatSession | None) -> dict[str, Any]:
        message_pairs = [(message.role, message.content) for message in messages]
        dialogue = "\n".join(f"{role}: {content}" for role, content in message_pairs)
        prompt = (
            "Проанализируй диалог и извлеки JSON строго по схеме:\n"
            "{\n"
            '  "category": "general_info | fgis_semenovodstvo | call_center | documents | training | technical_support | website_request | edo_request | other",\n'
            '  "status": "consultation_completed | callback_required | ticket_required | operator_required | insufficient_information",\n'
            '  "client_name": "string or null",\n'
            '  "client_email": "string or null",\n'
            '  "client_phone": "string or null",\n'
            '  "summary": "short Russian summary",\n'
            '  "confidence": 0.0\n'
            "}\n\n"
            f"ДИАЛОГ:\n{dialogue}"
        )

        try:
            raw = llm_client.chat(
                messages=[
                    {"role": "system", "content": CLASSIFICATION_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=512,
                temperature=0.1,
            )
            parsed = _extract_json_object(raw)
        except Exception:
            parsed = {}

        text = " ".join(content for _, content in message_pairs)
        category = str(parsed.get("category") or _category_by_keywords(text).value)
        status = str(parsed.get("status") or _status_by_keywords(text).value)
        if category not in CATEGORIES:
            category = _category_by_keywords(text).value
        if status not in STATUSES:
            status = _status_by_keywords(text).value

        return {
            "category": category,
            "status": status,
            "client_name": parsed.get("client_name") or (session.user_name if session else None) or extract_name(text),
            "client_email": parsed.get("client_email") or (session.user_email if session else None) or extract_email(text),
            "client_phone": parsed.get("client_phone") or (session.user_phone if session else None) or extract_phone(text),
            "summary": str(parsed.get("summary") or short_summary_from_messages(message_pairs))[:2000],
            "confidence": _safe_float(parsed.get("confidence")) if parsed else 0.55,
        }

    def finalize(self, db: Session, session_id: UUID) -> ChatFinalizeResponse:
        session = db.get(ChatSession, session_id)
        if session is None:
            raise ValueError("Chat session not found")

        existing_request = (
            db.query(SupportRequest)
            .filter(SupportRequest.session_id == session.id)
            .order_by(SupportRequest.created_at.asc())
            .first()
        )
        if existing_request:
            if session.status != "finalized":
                session.status = "finalized"
                db.commit()
                db.refresh(existing_request)
            return _response_from_support_request(existing_request)

        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        if not messages:
            raise ValueError("Chat session has no messages")

        classified = self.classify_dialogue(messages, session)
        support_request = SupportRequest(
            session_id=session.id,
            category=classified["category"],
            status=classified["status"],
            client_name=classified["client_name"],
            client_email=classified["client_email"],
            client_phone=classified["client_phone"],
            summary=classified["summary"],
            confidence=classified["confidence"],
        )
        db.add(support_request)
        db.flush()

        user_text = "\n".join(message.content for message in messages if message.role == "user")
        chunks = retrieve_chunks(db, user_text or classified["summary"], limit=6)
        for chunk in chunks:
            db.add(
                RequestSource(
                    request_id=support_request.id,
                    document_url=chunk.document_url,
                    document_title=chunk.document_title,
                    chunk_id=chunk.chunk_id,
                    score=chunk.score,
                )
            )

        session.status = "finalized"
        db.commit()
        db.refresh(support_request)

        return _response_from_support_request(support_request)


classification_service = ClassificationService()
