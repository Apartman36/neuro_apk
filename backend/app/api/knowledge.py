from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import KnowledgeChunk, KnowledgeDocument
from app.schemas import CrawlStats, KnowledgeDocumentOut
from app.services.crawler import crawler_service
from app.services.vector_store import reindex_existing_chunks

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/documents", response_model=list[KnowledgeDocumentOut])
def list_documents(db: Session = Depends(get_db)) -> list[KnowledgeDocumentOut]:
    rows = (
        db.query(KnowledgeDocument, func.count(KnowledgeChunk.id).label("chunk_count"))
        .outerjoin(KnowledgeChunk, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .group_by(KnowledgeDocument.id)
        .order_by(KnowledgeDocument.updated_at.desc())
        .all()
    )
    return [
        KnowledgeDocumentOut(
            id=document.id,
            url=document.url,
            title=document.title,
            section=document.section,
            chunk_count=int(chunk_count or 0),
            created_at=document.created_at,
            updated_at=document.updated_at,
            indexed_at=document.indexed_at,
        )
        for document, chunk_count in rows
    ]


@router.post("/crawl", response_model=CrawlStats)
def crawl_knowledge(db: Session = Depends(get_db)) -> CrawlStats:
    return crawler_service.crawl_and_index(db)


@router.post("/reindex", response_model=CrawlStats)
def reindex_knowledge(db: Session = Depends(get_db)) -> CrawlStats:
    try:
        indexed = reindex_existing_chunks(db)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Qdrant reindex failed: {exc}") from exc
    return CrawlStats(pages_crawled=0, chunks_created=0, indexed_count=indexed, errors=[])

