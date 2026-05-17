# АИС «Нейросотрудник АПК»

Демонстрационный стенд и прототип AI-сотрудника для автоматизации первичной обработки обращений пользователей ФГБУ «Центр цифровой трансформации в сфере АПК».

Проект предназначен для дипломной защиты. Он не интегрируется в реальный сайт `cctmcx.ru`, не получает доступ к закрытым системам и показывает пилотную архитектуру: сайт организации, чат-виджет, RAG по базе знаний, сохранение диалога в PostgreSQL и операторскую панель.

## Архитектура

- `frontend` — Next.js + TypeScript, демо-сайт, чат, `/admin`, `/knowledge`.
- `backend` — FastAPI, SQLAlchemy 2.x, Pydantic, REST API и Swagger.
- `postgres` — хранение сессий, сообщений, обращений, документов, чанков и источников.
- `qdrant` — векторный индекс чанков базы знаний.
- `LM Studio` — локальная OpenAI-compatible LLM API.
- `crawler` — индексирует только публичные allowlist-страницы `https://cctmcx.ru/`.

Архитектура предусматривает интеграцию с HelpDesk/Service Desk в следующих версиях. Zammad или AnythingLLM можно рассматривать как будущие интеграции, но они не требуются для MVP.

## Технологический стек

- Python 3.11, FastAPI, SQLAlchemy, PostgreSQL, Qdrant.
- Next.js, React, TypeScript.
- LM Studio OpenAI-compatible API.
- Docker Compose.

## Требования

- Windows с Docker Desktop.
- Docker 29+ и Docker Compose v5+.
- Node.js 22+ и Python 3.11+ для локального запуска без Docker.
- LM Studio с загруженной моделью `qwen3.5-9b` или другой локальной моделью, указанной в `LM_STUDIO_MODEL`.

## LM Studio

1. Откройте LM Studio.
2. Запустите Local Server.
3. Убедитесь, что OpenAI-compatible API доступен на `http://localhost:1234/v1`.
4. Проверьте список моделей:

```powershell
curl http://localhost:1234/v1/models
```

При запуске backend внутри Docker используется:

```env
LM_STUDIO_BASE_URL=http://host.docker.internal:1234/v1
LM_STUDIO_MODEL=qwen3.5-9b
```

При запуске backend без Docker используйте:

```env
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_MODEL=qwen3.5-9b
```

## Настройка окружения

```powershell
Copy-Item .env.example .env
```

Файл `.env` не нужно коммитить. Для MVP значения из `.env.example` уже подходят.

## Запуск через Docker Compose

```powershell
docker compose up --build
```

URL:

- Frontend: http://localhost:3000
- Swagger backend: http://localhost:8000/api/docs
- Healthcheck: http://localhost:8000/api/health
- Qdrant dashboard: http://localhost:6333/dashboard

## Индексация базы знаний

Через UI:

1. Откройте http://localhost:3000/knowledge
2. Нажмите `Запустить crawl/reindex`.

Через API:

```powershell
curl -X POST http://localhost:8000/api/knowledge/crawl
```

Через backend CLI:

```powershell
docker compose exec backend python -m app.scripts.crawl
```

Crawler обходит только домен `cctmcx.ru` и allowlist-разделы:

- `/`
- `/o-tsentre/`
- `/deyatelnost/`
- `/semena/`
- `/semena/faq/`
- `/semena/traning/`
- `/kontakty/`
- `/o-tsentre/zayavki/`

Если публичный сайт недоступен из контейнера, backend подключает демонстрационные seed-данные, явно помеченные как `demo://seed/...`.

## Демо-сценарий

1. Откройте http://localhost:3000
2. Откройте виджет `Нейросотрудник АПК`.
3. Отправьте вопрос: `Как получить консультацию по ФГИС Семеноводство?`
4. Проверьте ответ и источники под сообщением.
5. Отправьте: `Мне нужен созвон, телефон 89991234567, меня зовут Иван.`
6. Нажмите `Завершить обращение`.
7. Откройте http://localhost:3000/admin
8. Введите демо-пароль: `admin`
9. Найдите сохраненное обращение, откройте детали, измените статус или добавьте комментарий.

## Smoke-тесты

После старта контейнеров:

```powershell
python scripts/smoke_api.py
```

Скрипт проверяет:

- `/api/health`
- `/api/chat/message`
- `/api/chat/finalize`
- `/api/admin/requests`
- `/api/knowledge/documents`

## Что было протестировано

Фактические команды и результаты зафиксированы в `TEST_REPORT.md`.

## Известные ограничения

- Это прототип и демонстрационный стенд, а не production-развертывание.
- Админ-панель защищена простым демо-паролем на frontend-стороне.
- Embedding-слой использует deterministic hashing fallback, чтобы не скачивать тяжелые модели во время защиты.
- Ответы зависят от доступности LM Studio. Если LLM недоступна, backend возвращает безопасный демонстрационный fallback и не падает.
- Crawler работает только по публичным HTML-страницам allowlist-разделов.

## Следующие шаги

- Подключить sentence-transformers `intfloat/multilingual-e5-small` или `paraphrase-multilingual-MiniLM-L12-v2`.
- Добавить авторизацию операторов.
- Добавить очередь фоновых задач для длительного crawl/reindex.
- Интегрировать HelpDesk/Service Desk для создания реальных заявок.
- Расширить оценку качества RAG и добавить регрессионный набор вопросов.
