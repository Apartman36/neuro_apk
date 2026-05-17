from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from qdrant_client import QdrantClient
from qdrant_client.http import models
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.models import KnowledgeChunk, KnowledgeDocument
from app.services.embeddings import embedding_service


@dataclass
class RetrievedChunk:
    chunk_id: UUID
    document_url: str
    document_title: str
    text: str
    score: float


class VectorStore:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.client = QdrantClient(url=self.settings.qdrant_url, timeout=10)

    def check(self) -> tuple[bool, str | None]:
        try:
            collections = self.client.get_collections()
            names = [collection.name for collection in collections.collections]
            return True, f"collections: {', '.join(names) or 'none'}"
        except Exception as exc:
            return False, str(exc)

    def ensure_collection(self) -> None:
        try:
            self.client.get_collection(self.settings.qdrant_collection)
            return
        except Exception:
            self.client.create_collection(
                collection_name=self.settings.qdrant_collection,
                vectors_config=models.VectorParams(size=embedding_service.dimension, distance=models.Distance.COSINE),
            )

    def reset_collection(self) -> None:
        try:
            self.client.delete_collection(collection_name=self.settings.qdrant_collection)
        except Exception:
            pass
        self.client.create_collection(
            collection_name=self.settings.qdrant_collection,
            vectors_config=models.VectorParams(size=embedding_service.dimension, distance=models.Distance.COSINE),
        )

    def delete_points_for_url(self, url: str) -> None:
        try:
            self.client.delete(
                collection_name=self.settings.qdrant_collection,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[models.FieldCondition(key="url", match=models.MatchValue(value=url))]
                    )
                ),
            )
        except Exception:
            pass

    def index_chunks(self, db: Session, chunks: list[KnowledgeChunk]) -> int:
        if not chunks:
            return 0
        self.ensure_collection()

        points: list[models.PointStruct] = []
        for chunk in chunks:
            document = chunk.document
            point_id = str(chunk.id)
            chunk.qdrant_point_id = point_id
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=embedding_service.embed(chunk.text),
                    payload={
                        "chunk_id": str(chunk.id),
                        "document_id": str(chunk.document_id),
                        "url": document.url,
                        "title": document.title,
                        "text": chunk.text,
                    },
                )
            )

        self.client.upsert(collection_name=self.settings.qdrant_collection, points=points)

        document_ids = {chunk.document_id for chunk in chunks}
        now = datetime.now(timezone.utc)
        for document_id in document_ids:
            document = db.get(KnowledgeDocument, document_id)
            if document:
                document.indexed_at = now
        db.flush()
        return len(points)

    def search(self, query: str, limit: int = 5) -> list[RetrievedChunk]:
        self.ensure_collection()
        hits = self.client.search(
            collection_name=self.settings.qdrant_collection,
            query_vector=embedding_service.embed(query),
            limit=limit,
            with_payload=True,
        )

        results: list[RetrievedChunk] = []
        for hit in hits:
            payload = hit.payload or {}
            chunk_id = payload.get("chunk_id")
            if not chunk_id:
                continue
            results.append(
                RetrievedChunk(
                    chunk_id=UUID(str(chunk_id)),
                    document_url=str(payload.get("url", "")),
                    document_title=str(payload.get("title", "Документ")),
                    text=str(payload.get("text", "")),
                    score=float(hit.score or 0.0),
                )
            )
        return results


vector_store = VectorStore()


def keyword_search(db: Session, query: str, limit: int = 5) -> list[RetrievedChunk]:
    query_tokens = set(embedding_service.tokenize(query))
    if not query_tokens:
        return []

    chunks = (
        db.query(KnowledgeChunk)
        .options(joinedload(KnowledgeChunk.document))
        .join(KnowledgeDocument)
        .order_by(KnowledgeChunk.created_at.desc())
        .limit(700)
        .all()
    )

    scored: list[RetrievedChunk] = []
    lowered_query = query.lower()
    for chunk in chunks:
        text = chunk.text.lower()
        title = chunk.document.title.lower()
        tokens = set(embedding_service.tokenize(chunk.text + " " + chunk.document.title))
        overlap = query_tokens.intersection(tokens)
        if not overlap:
            continue
        score = len(overlap) / max(len(query_tokens), 1)
        if any(token in text or token in title for token in query_tokens):
            score += 0.2
        if lowered_query and lowered_query in text:
            score += 0.4
        scored.append(
            RetrievedChunk(
                chunk_id=chunk.id,
                document_url=chunk.document.url,
                document_title=chunk.document.title,
                text=chunk.text,
                score=round(score, 4),
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]


def retrieve_chunks(db: Session, query: str, limit: int = 5) -> list[RetrievedChunk]:
    try:
        results = vector_store.search(query, limit=limit)
        if results:
            return results
    except Exception:
        pass
    return keyword_search(db, query, limit=limit)


def reindex_existing_chunks(db: Session) -> int:
    chunks = (
        db.query(KnowledgeChunk)
        .options(joinedload(KnowledgeChunk.document))
        .order_by(KnowledgeChunk.created_at.asc())
        .all()
    )
    vector_store.reset_collection()
    indexed = 0
    batch_size = 64
    for start in range(0, len(chunks), batch_size):
        indexed += vector_store.index_chunks(db, chunks[start : start + batch_size])
    db.commit()
    return indexed

