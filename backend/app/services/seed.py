from sqlalchemy.orm import Session, joinedload

from app.models import KnowledgeChunk, KnowledgeDocument
from app.services.chunking import chunk_text, content_hash
from app.services.vector_store import vector_store


DEMO_DOCUMENTS = [
    {
        "url": "demo://seed/o-tsentre",
        "title": "Демо: ФГБУ «Центр цифровой трансформации в сфере АПК»",
        "section": "demo",
        "text": (
            "Демонстрационная сводка для прототипа. ФГБУ «Центр цифровой трансформации в сфере АПК» "
            "рассматривается в стенде как организация, которая сопровождает цифровые сервисы и помогает "
            "пользователям получать консультации по информационным системам агропромышленного комплекса. "
            "Прототип не подключен к реальным внутренним системам организации и предназначен для показа "
            "архитектуры автоматизации обработки обращений."
        ),
    },
    {
        "url": "demo://seed/fgis-semenovodstvo",
        "title": "Демо: ФГИС «Семеноводство»",
        "section": "semena",
        "text": (
            "Демонстрационная сводка для прототипа. ФГИС «Семеноводство» относится к тематике учета и "
            "сопровождения процессов в сфере семеноводства. Пользователь может обратиться за консультацией "
            "по работе с системой, обучающими материалами, документами и типовым порядком получения помощи. "
            "Если вопрос связан с индивидуальной ошибкой доступа или необходима проверка конкретной учетной "
            "записи, обращение рекомендуется передать оператору."
        ),
    },
    {
        "url": "demo://seed/call-center",
        "title": "Демо: Колл-центр и консультации",
        "section": "call_center",
        "text": (
            "Демонстрационная сводка для прототипа. Колл-центр помогает пользователям с первичной "
            "консультацией, маршрутизацией обращения и уточнением данных. Если пользователь просит созвон, "
            "перезвон или индивидуальную помощь специалиста, необходимо запросить имя и телефон или email, "
            "а затем сохранить обращение со статусом «Нужен созвон» или «Передать оператору»."
        ),
    },
    {
        "url": "demo://seed/technical-support",
        "title": "Демо: Техническая поддержка",
        "section": "support",
        "text": (
            "Демонстрационная сводка для прототипа. Для технических проблем рекомендуется собрать описание "
            "ошибки, название системы, действия пользователя перед ошибкой, контактные данные и при наличии "
            "скриншот или номер ранее созданной заявки. Если данных недостаточно, обращение получает статус "
            "«Недостаточно данных». Если требуется регистрация обращения в HelpDesk или Service Desk, статус "
            "может быть «Требуется оформление заявки»."
        ),
    },
    {
        "url": "demo://seed/training-documents",
        "title": "Демо: Обучение и документы",
        "section": "training",
        "text": (
            "Демонстрационная сводка для прототипа. Вопросы по обучению и документам относятся к материалам "
            "для пользователей цифровых сервисов АПК: инструкциям, FAQ, обучающим мероприятиям и справочным "
            "разделам. Если пользователь просит конкретный документ, которого нет в базе знаний стенда, "
            "нейросотрудник должен честно сообщить, что данных недостаточно, и предложить передачу оператору."
        ),
    },
]


def seed_demo_knowledge(db: Session) -> tuple[int, int, int]:
    pages = 0
    chunks_created = 0
    indexed_count = 0

    for item in DEMO_DOCUMENTS:
        document = db.query(KnowledgeDocument).filter(KnowledgeDocument.url == item["url"]).one_or_none()
        if document is None:
            document = KnowledgeDocument(url=item["url"], title=item["title"], section=item["section"], clean_text=item["text"])
            db.add(document)
            db.flush()
        else:
            document.title = item["title"]
            document.section = item["section"]
            document.clean_text = item["text"]
            db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == document.id).delete(synchronize_session=False)
            db.flush()

        document.content_hash = content_hash(item["text"])
        chunks = chunk_text(item["text"], max_words=180, overlap_words=30)
        for index, text in enumerate(chunks):
            chunk = KnowledgeChunk(document_id=document.id, chunk_index=index, text=text, token_count=len(text.split()))
            db.add(chunk)
            chunks_created += 1
        pages += 1

    db.commit()

    chunks = (
        db.query(KnowledgeChunk)
        .options(joinedload(KnowledgeChunk.document))
        .join(KnowledgeDocument)
        .filter(KnowledgeDocument.url.like("demo://seed/%"))
        .all()
    )
    try:
        indexed_count = vector_store.index_chunks(db, chunks)
        db.commit()
    except Exception:
        db.rollback()
        indexed_count = 0

    return pages, chunks_created, indexed_count

