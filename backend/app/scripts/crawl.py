from app.db import SessionLocal, init_db_with_retry
from app.services.crawler import crawler_service


def main() -> None:
    init_db_with_retry()
    with SessionLocal() as db:
        stats = crawler_service.crawl_and_index(db)
    print(stats.model_dump_json(indent=2))


if __name__ == "__main__":
    main()

