import re
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import ChatMessage, ChatSession, RequestStatus
from app.schemas import ChatMessageResponse, SourceOut
from app.services.llm import llm_client
from app.services.text_utils import detect_needs_contact, extract_email, extract_name, extract_phone
from app.services.vector_store import RetrievedChunk, retrieve_chunks


RAG_SYSTEM_PROMPT = (
    "Ты — нейросотрудник АПК, помощник ФГБУ «Центр цифровой трансформации в сфере АПК». "
    "Отвечай на русском языке. Используй только информацию из блока КОНТЕКСТ. "
    "Не выдумывай факты, телефоны, адреса, ссылки и регламенты. "
    "Если ответа нет в контексте, честно скажи, что в базе знаний недостаточно информации, "
    "и предложи передать обращение оператору. Если пользователь просит созвон или индивидуальную помощь, "
    "вежливо попроси имя и телефон или email. В конце ответа, если уместно, кратко предложи следующий шаг. "
    "Не используй Markdown-разметку: не используй **, *, заголовки Markdown и таблицы. Используй обычный текст и короткие строки."
)

NO_CONTEXT_ANSWER = (
    "В базе знаний нет достаточной информации для точного ответа. "
    "Рекомендуется передать обращение оператору."
)


def _source_outputs(chunks: list[RetrievedChunk]) -> list[SourceOut]:
    unique: dict[str, SourceOut] = {}
    for chunk in chunks:
        key = chunk.document_url
        if key not in unique or (chunk.score and (unique[key].score or 0) < chunk.score):
            unique[key] = SourceOut(title=chunk.document_title, url=chunk.document_url, score=round(chunk.score, 4))
    return list(unique.values())


def _format_context(chunks: list[RetrievedChunk]) -> str:
    parts: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        text = chunk.text[:2800]
        parts.append(f"[{index}] {chunk.document_title}\nURL: {chunk.document_url}\n{text}")
    return "\n\n".join(parts)


def _format_history(messages: list[ChatMessage]) -> str:
    if not messages:
        return "Предыдущего диалога нет."
    lines = []
    for message in messages[-8:]:
        label = "Пользователь" if message.role == "user" else "Ассистент"
        lines.append(f"{label}: {message.content}")
    return "\n".join(lines)


def _strip_markdown_artifacts(text: str) -> str:
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"^\s*#{1,6}\s+", "", text, flags=re.MULTILINE)
    return re.sub(r"^\s*[-*]\s+", "• ", text, flags=re.MULTILINE)


def _suggest_status(user_message: str, chunks: list[RetrievedChunk]) -> RequestStatus:
    lowered = user_message.lower()
    if any(word in lowered for word in ["перезвон", "созвон", "позвон", "свяжитесь"]):
        return RequestStatus.callback_required
    if detect_needs_contact(user_message):
        return RequestStatus.operator_required
    if not chunks:
        return RequestStatus.insufficient_information
    return RequestStatus.consultation_completed


def _fallback_answer(chunks: list[RetrievedChunk], needs_contact: bool) -> str:
    if not chunks:
        return NO_CONTEXT_ANSWER
    first = chunks[0]
    answer = (
        "Локальная LLM сейчас недоступна, поэтому сформирован демонстрационный ответ по найденному фрагменту базы знаний. "
        f"Найден релевантный источник: «{first.document_title}». "
        f"Краткий фрагмент: {first.text[:450].strip()}"
    )
    if needs_contact:
        answer += " Для передачи обращения специалисту укажите, пожалуйста, имя и телефон или email."
    return answer


class RagService:
    def get_or_create_session(self, db: Session, session_id: UUID | None) -> ChatSession:
        session = db.get(ChatSession, session_id) if session_id else None
        if session is None:
            session = ChatSession(status="active")
            db.add(session)
            db.flush()
        return session

    def update_session_contacts(self, session: ChatSession, text: str) -> None:
        session.user_email = session.user_email or extract_email(text)
        session.user_phone = session.user_phone or extract_phone(text)
        session.user_name = session.user_name or extract_name(text)

    def answer(self, db: Session, session_id: UUID | None, user_message: str) -> ChatMessageResponse:
        session = self.get_or_create_session(db, session_id)
        previous_messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )

        self.update_session_contacts(session, user_message)
        user_record = ChatMessage(session_id=session.id, role="user", content=user_message)
        db.add(user_record)
        db.flush()

        search_query = f"{_format_history(previous_messages)}\nПользователь: {user_message}"
        chunks = retrieve_chunks(db, search_query, limit=6)
        needs_contact = detect_needs_contact(user_message)

        if chunks:
            prompt = (
                f"КОНТЕКСТ:\n{_format_context(chunks)}\n\n"
                f"ИСТОРИЯ ДИАЛОГА:\n{_format_history(previous_messages)}\n\n"
                f"ВОПРОС ПОЛЬЗОВАТЕЛЯ:\n{user_message}\n\n"
                "Сформируй короткий полезный ответ. Если данных в контексте недостаточно, используй заданную фразу. "
                "Не используй Markdown-разметку: не используй **, *, заголовки Markdown и таблицы."
            )
            try:
                answer = llm_client.chat(
                    messages=[
                        {"role": "system", "content": RAG_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    max_tokens=900,
                )
            except Exception:
                answer = _fallback_answer(chunks, needs_contact)
        else:
            answer = NO_CONTEXT_ANSWER
            if needs_contact:
                answer += " Укажите, пожалуйста, имя и телефон или email для связи со специалистом."

        answer = _strip_markdown_artifacts(answer)
        assistant_record = ChatMessage(session_id=session.id, role="assistant", content=answer)
        db.add(assistant_record)
        session.status = "active"
        db.commit()
        db.refresh(session)

        return ChatMessageResponse(
            session_id=session.id,
            answer=answer,
            sources=_source_outputs(chunks),
            needs_contact=needs_contact,
            suggested_status=_suggest_status(user_message, chunks),
        )


rag_service = RagService()
