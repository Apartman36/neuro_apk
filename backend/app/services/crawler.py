import time
from collections import deque
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.models import KnowledgeChunk, KnowledgeDocument
from app.schemas import CrawlStats
from app.services.chunking import chunk_text, content_hash
from app.services.seed import seed_demo_knowledge
from app.services.text_utils import normalize_whitespace
from app.services.vector_store import vector_store


ALLOWED_PATHS = [
    "/",
    "/o-tsentre/",
    "/deyatelnost/",
    "/semena/",
    "/semena/faq/",
    "/semena/traning/",
    "/kontakty/",
    "/o-tsentre/zayavki/",
]
SKIP_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".svg",
    ".webp",
    ".zip",
    ".rar",
    ".7z",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".pdf",
    ".ppt",
    ".pptx",
}


class CrawlerService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.start_url = self.normalize_url(self.settings.crawler_start_url) or "https://cctmcx.ru/"
        self.start_host = urlparse(self.start_url).netloc.lower()

    def normalize_url(self, url: str, base_url: str | None = None) -> str | None:
        if not url or url.startswith(("mailto:", "tel:", "javascript:")):
            return None

        absolute = urljoin(base_url or self.settings.crawler_start_url, url)
        absolute, _ = urldefrag(absolute)
        parsed = urlparse(absolute)
        if parsed.scheme not in {"http", "https"}:
            return None
        if parsed.netloc.lower() != urlparse(self.settings.crawler_start_url).netloc.lower():
            return None

        path = parsed.path or "/"
        lower_path = path.lower()
        if any(lower_path.endswith(extension) for extension in SKIP_EXTENSIONS):
            return None
        if "." not in path.rsplit("/", 1)[-1] and not path.endswith("/"):
            path += "/"

        normalized = parsed._replace(scheme="https", netloc=parsed.netloc.lower(), path=path, query="")
        return urlunparse(normalized)

    def is_allowed(self, url: str) -> bool:
        path = urlparse(url).path or "/"
        if path == "/":
            return True
        return any(path.startswith(allowed) for allowed in ALLOWED_PATHS if allowed != "/")

    def extract_links(self, soup: BeautifulSoup, current_url: str) -> list[str]:
        links: list[str] = []
        for anchor in soup.find_all("a", href=True):
            normalized = self.normalize_url(anchor.get("href", ""), base_url=current_url)
            if normalized and self.is_allowed(normalized):
                links.append(normalized)
        return links

    def clean_page(self, html: str) -> tuple[str, str]:
        soup = BeautifulSoup(html, "html.parser")
        title = normalize_whitespace(soup.title.get_text(" ")) if soup.title else ""
        h1 = soup.find("h1")
        if h1:
            title = normalize_whitespace(h1.get_text(" ")) or title

        for tag in soup(["script", "style", "noscript", "svg", "canvas", "iframe", "form"]):
            tag.decompose()
        for selector in ["nav", "footer", ".footer", ".menu", ".navigation", ".breadcrumbs"]:
            for tag in soup.select(selector):
                tag.decompose()

        main = soup.find("main") or soup.find("article") or soup.body or soup
        lines: list[str] = []
        seen: set[str] = set()
        for line in main.get_text("\n").splitlines():
            cleaned = normalize_whitespace(line)
            if len(cleaned) < 20:
                continue
            if cleaned in seen:
                continue
            seen.add(cleaned)
            lines.append(cleaned)
        return title or "Страница cctmcx.ru", "\n".join(lines)

    def section_from_url(self, url: str) -> str | None:
        path = urlparse(url).path.strip("/")
        return path.split("/", 1)[0] if path else "main"

    def upsert_document(self, db: Session, url: str, title: str, clean_text: str) -> tuple[KnowledgeDocument, list[KnowledgeChunk]]:
        document = db.query(KnowledgeDocument).filter(KnowledgeDocument.url == url).one_or_none()
        if document is None:
            document = KnowledgeDocument(
                url=url,
                title=title[:512],
                section=self.section_from_url(url),
                clean_text=clean_text,
                content_hash=content_hash(clean_text),
            )
            db.add(document)
            db.flush()
        else:
            document.title = title[:512]
            document.section = self.section_from_url(url)
            document.clean_text = clean_text
            document.content_hash = content_hash(clean_text)
            db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == document.id).delete(synchronize_session=False)
            db.flush()
            vector_store.delete_points_for_url(url)

        chunks: list[KnowledgeChunk] = []
        for index, text in enumerate(chunk_text(clean_text)):
            chunk = KnowledgeChunk(document_id=document.id, chunk_index=index, text=text, token_count=len(text.split()))
            db.add(chunk)
            chunks.append(chunk)
        db.flush()
        return document, chunks

    def crawl_and_index(self, db: Session) -> CrawlStats:
        stats = CrawlStats(pages_crawled=0, chunks_created=0, indexed_count=0, errors=[])
        queue: deque[tuple[str, int]] = deque([(self.start_url, 0)])
        seen: set[str] = set()

        with httpx.Client(
            follow_redirects=True,
            timeout=20,
            headers={"User-Agent": "NeuroAPK-Diploma-MVP/1.0"},
        ) as client:
            while queue and stats.pages_crawled < self.settings.crawler_max_pages:
                url, depth = queue.popleft()
                if url in seen or not self.is_allowed(url):
                    continue
                seen.add(url)

                try:
                    response = client.get(url)
                    content_type = response.headers.get("content-type", "")
                    if response.status_code >= 400 or "text/html" not in content_type:
                        stats.errors.append(f"{url}: HTTP {response.status_code} {content_type}")
                        continue
                    title, clean_text = self.clean_page(response.text)
                    if len(clean_text) < 120:
                        stats.errors.append(f"{url}: слишком мало текстового контента")
                        continue

                    document, chunks = self.upsert_document(db, url, title, clean_text)
                    db.commit()

                    chunks_for_index = (
                        db.query(KnowledgeChunk)
                        .options(joinedload(KnowledgeChunk.document))
                        .filter(KnowledgeChunk.document_id == document.id)
                        .all()
                    )
                    try:
                        stats.indexed_count += vector_store.index_chunks(db, chunks_for_index)
                        db.commit()
                    except Exception as exc:
                        db.rollback()
                        stats.errors.append(f"{url}: ошибка индексации Qdrant: {exc}")

                    stats.pages_crawled += 1
                    stats.chunks_created += len(chunks)

                    if depth < self.settings.crawler_max_depth:
                        soup = BeautifulSoup(response.text, "html.parser")
                        for link in self.extract_links(soup, url):
                            if link not in seen:
                                queue.append((link, depth + 1))

                    time.sleep(self.settings.crawler_delay_seconds)
                except Exception as exc:
                    db.rollback()
                    stats.errors.append(f"{url}: {exc}")

        if stats.pages_crawled == 0:
            pages, chunks, indexed = seed_demo_knowledge(db)
            stats.pages_crawled = pages
            stats.chunks_created = chunks
            stats.indexed_count = indexed
            stats.used_seed_data = True
            stats.errors.append("Публичный сайт не был проиндексирован, подключены демонстрационные seed-данные.")

        return stats


crawler_service = CrawlerService()

