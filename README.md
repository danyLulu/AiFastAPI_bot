# M4: AI-генератор постов для Telegram

Сервис собирает новости с сайтов и Telegram-каналов, фильтрует их, генерирует посты через AI и публикует в Telegram.

## Стек

- FastAPI + Swagger (`/docs`)
- Celery + Redis (очереди и фоновые таски)
- SQLAlchemy + SQLite (можно заменить на PostgreSQL)
- OpenAI API (генерация)
- Telethon (чтение/публикация в Telegram)

## Структура

```text
/aibot/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── endpoints.py
│   │   └── schemas.py
│   ├── news_parser/
│   │   ├── sites.py
│   │   └── telegram.py
│   ├── ai/
│   │   ├── openai_client.py
│   │   └── generator.py
│   ├── telegram/
│   │   ├── bot.py
│   │   └── publisher.py
│   ├── tasks.py
│   ├── models.py
│   ├── config.py
│   └── utils.py
├── celery_worker.py
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
├── tests/
│   ├── conftest.py
│   └── test_api.py
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
├── README.md
└── .env
```

## Быстрый старт (локально)

```bash
cd /Users/daniil20101008mail.com/aibot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Заполните `.env`:

- `OPENAI_API_KEY`
- `TELEGRAM_API_ID`
- `TELEGRAM_API_HASH`
- `TELEGRAM_TARGET_CHANNEL`

Запуск Redis (локально или Docker):

```bash
docker run --name aibot-redis -p 6379:6379 -d redis:7-alpine
```

Запуск API:

```bash
uvicorn app.main:app --reload
```

Применить миграции:

```bash
alembic upgrade head
```

Запуск Celery worker:

```bash
celery -A celery_worker.celery_app worker --loglevel=INFO
```

Запуск Celery beat:

```bash
celery -A celery_worker.celery_app beat --loglevel=INFO
```

Запуск тестов:

```bash
pytest
```

## Запуск через Docker Compose

```bash
docker compose up --build
```

## API эндпоинты

- `GET /api/health`
- `POST /api/sources/`, `GET /api/sources/`, `PUT /api/sources/{id}`, `DELETE /api/sources/{id}`
- `POST /api/keywords/`, `GET /api/keywords/`, `DELETE /api/keywords/{id}`
- `GET /api/news/`
- `GET /api/posts/`
- `GET /api/errors/`
- `POST /api/generate/` (ручная генерация)
- `POST /api/publish/` (ручная публикация)
- `POST /api/pipeline/collect`
- `POST /api/pipeline/generate`
- `POST /api/pipeline/publish`

Swagger доступен по `/docs`.

## Примеры запросов

Добавить источник сайта:

```bash
curl -X POST 'http://127.0.0.1:8000/api/sources/' \
  -H 'Content-Type: application/json' \
  -d '{"type":"site","name":"Habr News","url":"https://habr.com/ru/rss/news/","enabled":true}'
```

Добавить Telegram-источник:

```bash
curl -X POST 'http://127.0.0.1:8000/api/sources/' \
  -H 'Content-Type: application/json' \
  -d '{"type":"tg","name":"Tech Channel","url":"durov","enabled":true}'
```

Добавить keyword:

```bash
curl -X POST 'http://127.0.0.1:8000/api/keywords/' \
  -H 'Content-Type: application/json' \
  -d '{"word":"ai"}'
```

Ручная генерация:

```bash
curl -X POST 'http://127.0.0.1:8000/api/generate/' \
  -H 'Content-Type: application/json' \
  -d '{"title":"OpenAI update","source":"manual","text":"Большое обновление AI API..."}'
```

Запуск полного пайплайна:

```bash
curl -X POST 'http://127.0.0.1:8000/api/pipeline/collect'
```

## Чеклист реализации

- [x] Сбор новостей с сайтов (RSS/HTML fallback)
- [x] Сбор новостей из Telegram-каналов
- [x] Очередь Celery + Redis
- [x] Фильтрация по keyword + базовый language-check
- [x] Исключение дублей по `dedupe_hash`
- [x] AI-генерация постов через OpenAI API
- [x] Публикация в Telegram через Telethon
- [x] CRUD API для источников и keywords
- [x] API истории постов и логов ошибок
- [x] Swagger документация (`/docs`)
- [x] Логирование ошибок в БД

## Важные замечания

- Для первого запуска Telethon может запросить код подтверждения Telegram в консоли worker-процесса.
- Для production лучше перейти с SQLite на PostgreSQL и настроить отдельный result backend/monitoring для Celery.
