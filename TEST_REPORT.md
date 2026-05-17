# TEST_REPORT

Дата: 2026-05-18

## План проверки

- `docker compose config`
- `docker compose build`
- `docker compose up -d`
- Проверка `GET /api/health`
- Проверка Qdrant
- Проверка PostgreSQL
- Проверка LM Studio `/v1/models`
- Smoke-тест API: чат, финализация, список обращений, список документов
- Crawl или fallback seed-данные

## Выполненные команды и результаты

- `docker compose config` — успешно, Compose-конфигурация валидна.
- `docker compose config --quiet` — успешно.
- `docker version` — Docker client `29.4.3` и Docker Desktop daemon доступны.
- `python -m compileall backend\app` — успешно, все Python-файлы backend компилируются.
- `npm install` — первая попытка завершилась `ECONNRESET`; повтор с увеличенными retry/timeout успешно установил зависимости.
- `npm view next version` — вернул `16.2.6`; frontend обновлен до `next@16.2.6`.
- `npm audit --json` — успешно, 0 найденных уязвимостей.
- `npm run build` в `frontend` — успешно, Next.js production build прошел, TypeScript ошибок нет.
- `Invoke-WebRequest http://127.0.0.1:1234/v1/models` — успешно, LM Studio вернул модель `qwen3.5-9b`.
- `docker compose build backend` — успешно.
- `docker compose build frontend` — успешно. Первые попытки падали из-за `ECONNRESET` на npm registry; после добавления BuildKit cache mount и повторного запуска сборка прошла.
- `docker pull qdrant/qdrant:v1.12.5` — успешно. Первые попытки через Compose падали с `EOF` от Docker registry.
- `docker compose up -d` — успешно, подняты `postgres`, `qdrant`, `backend`, `frontend`.
- `docker compose ps` — все сервисы `Up`, Postgres `healthy`.
- `GET http://localhost:8000/api/health` — успешно: `status=ok`, database ok, qdrant ok, LM Studio ok, model `qwen3.5-9b`.
- `GET http://localhost:6333/healthz` — успешно: `healthz check passed`.
- `GET http://localhost:3000` — успешно: HTTP 200.
- `docker compose exec -T backend python -c "import httpx; ... /v1/models"` — успешно, backend-контейнер видит LM Studio через `host.docker.internal:1234/v1`.
- `docker compose exec -T postgres pg_isready -U neuro_apk -d neuro_apk` — успешно, PostgreSQL принимает подключения.
- `python scripts\smoke_api.py` — успешно: health ok, chat ok, finalize ok, admin requests ok, knowledge documents ok.
- `POST http://localhost:8000/api/knowledge/crawl` — успешно: `pages_crawled=46`, `chunks_created=53`, `indexed_count=53`, `used_seed_data=false`.
- Повторный `python scripts\smoke_api.py` после crawl — успешно, RAG вернул реальные источники `https://cctmcx.ru/semena/...`, knowledge documents: `51`.
- После пересборки и пересоздания backend-контейнера финальный `python scripts\smoke_api.py` — успешно, health ok, chat/finalize/admin/knowledge ok.

## Ошибки и исправления

- Next.js был изначально задан как `15.1.4`; npm сообщил о security warning. Версия обновлена до опубликованной `16.2.6`.
- `frontend/lib/api.ts` использовал spread для `HeadersInit`, что могло дать TypeScript-ошибку. Исправлено через `new Headers(...)`.
- Hero-заголовок был слишком крупным на десктопном viewport. Размеры шрифтов сделаны фиксированными с media-query для mobile.
- Открытый chat widget оставлял плавающую кнопку под окном. Кнопка скрывается при открытом чате.
- `frontend/Dockerfile` теперь копирует `package*.json`, чтобы Docker build использовал `package-lock.json`.
- `frontend/Dockerfile` и `backend/Dockerfile` получили BuildKit cache mounts и сетевые retry/timeout для более устойчивой сборки.
- `docker-compose.yml` переключен на локально доступный и проверенный `postgres:15-alpine`.
- Конфигурация LM Studio обновлена под фактически протестированную модель `qwen3.5-9b`.

## Оставшиеся ограничения

- Прототип не является production-развертыванием.
- При недоступности публичного сайта используется демонстрационная база знаний.
- При недоступности LM Studio backend возвращает fallback-ответ.
- Сборка зависит от доступа к Docker Hub, npm registry и PyPI; при сетевых обрывах помогает повторный запуск, потому что Dockerfile использует кеши.
- Crawler нашел одну страницу с недостаточным количеством текстового контента; это не блокирует индексацию.
