# AI-интервьюер

Учебная платформа динамических опросов студентов с AI-интервьюером. В текущей
версии backend содержит основу слоя LLM и SQLite; интерфейс frontend пока
остаётся стартовой страницей проверки сервера.

## Стек версии 0.1

- Python 3.11+, FastAPI, Pydantic
- SQLite через SQLAlchemy; локальная база создаётся при запуске backend
- `FakeProvider` для демо и тестов, заглушка `GigaChatProvider`
- React, Vite и TypeScript для frontend
- pytest и ruff

PostgreSQL, Redis и Docker Compose из начального каркаса для локального запуска
не требуются. Ключи и локальные настройки хранятся в `.env`, который не следует
добавлять в репозиторий.

## Запуск backend

Нужен [uv](https://docs.astral.sh/uv/).

```powershell
Copy-Item .env.example .env
Set-Location backend
uv sync
uv run uvicorn app.main:app --reload
```

Сервер доступен по адресу `http://localhost:8000`, документация API —
`http://localhost:8000/docs`. При первом запуске SQLite-файл
`backend/ai_interviewer.sqlite3` и таблицы `surveys`, `sessions`, `messages`
создаются автоматически. По умолчанию используется `LLM_PROVIDER=fake`.
Провайдер выбирается параметром `LLM_PROVIDER=fake|gigachat`; GigaChat пока
оставлен заглушкой, подключение ключа и клиента будет отдельным шагом.

## Запуск frontend

```powershell
Set-Location frontend
npm install
npm run dev
```

## Тесты и проверки backend

Запускайте команды из `backend/`:

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Тесты используют синтетические данные и не обращаются к сети.
