## Техническое видение (MVP, KISS)

Основано на `doc/project_idea.md`. Цель — быстро проверить гипотезу ценности через минимально возможное решение.

### Технологии (утверждено)

- Язык/рантайм: Python 3.11
- Телеграм‑бот: `aiogram` (long‑polling; без отдельного веб‑сервера на старте)
- LLM‑провайдер: OpenRouter через OpenAI‑совместимый клиент
- Модель по умолчанию: `openai/gpt-oss-20b:free` (free) для MVP
- **Локальная STT модель**: Whisper (OpenAI) или Coqui TTS для обработки голосовых сообщений
- Векторное хранилище: Chroma (встроенное, single‑process) для RAG
- База данных: Postgres (хранение профилей, сессий, отчётов, текста резюме)
- Парсинг резюме: `unstructured` (fallback: plain text)
- Тестирование: `pytest` (точечно, на критичные узлы)
- Управление зависимостями: `uv`
- Конфигурация: `.env` + pydantic‑settings
- Логирование: `logging`
- Деплой: локальный запуск; Docker — позже при необходимости

### Принцип разработки (утверждено)

- MVP: реализуем только ключевые функции для проверки гипотезы.
- KISS: простота во всём, избегаем усложнений и лишних зависимостей.
- Чёткие границы модулей: бот, LLM, парсинг, RAG, хранилище.
- Тесты точечно на рискованных узлах: парсинг резюме, выбор контекста для RAG, формат отчётов.
- Наблюдаемость с нуля: структурные логи, метрики времени ответа и токенов.
- Короткая документация рядом с кодом (README, how‑to для запуска и разработки).

### Структура проекта (утверждено)

Корень репозитория:
- `README.md`, `pyproject.toml`/`uv.lock`, `.env.example`
- `app/`
  - `bot/` — обработчики Telegram (`aiogram`), роутинг команд и сообщений
    - `handlers.py`, `middleware.py`
  - `llm/` — клиент LLM и промпт‑шаблоны
    - `client.py`, `prompts.py`
  - `rag/` — индексация и поиск контента (Chroma), извлечение контекста
    - `index.py`, `search.py`
  - `resume/` — парсинг резюме и извлечение сущностей
    - `parser.py`, `extractors.py`
  - **`stt/`** — обработка голосовых сообщений
    - `client.py`, `models.py`
  - `storage/` — простой слой доступа к данным поверх Postgres
    - `db.py`, `models.py`, `repo.py`
  - `config.py` — pydantic‑settings для чтения `.env`
  - `log-tools.py` — базовая настройка структурных логов
  - `main.py` — точка входа (инициализация бота, запуск long‑polling)
- `tests/` — точечные тесты критичных узлов
- `scripts/` — вспомогательные утилиты (опционально после MVP)

### Архитектура проекта (утверждено)

- Один процесс, без микросервисов и фоновых очередей.
- Взаимодействие с Telegram: `aiogram` long‑polling (без webhook).
- Потоки:
  - Update → `app/bot/handlers.py` → маршрутизация (команда/текст/файл/голос).
  - Резюме: `app/resume/parser.py` → текст → `app/llm/client.py` (анализ) → отчёт → `app/storage/repo.py` (сохранить) → ответ.
  - **Голосовые сообщения**: `app/stt/client.py` → текст → `app/llm/client.py` (анализ) → ответ.
  - RAG: `app/rag/search.py` (Chroma) → top‑k контекстов → `app/llm/client.py` → ответ.
  - Mock‑интервью: сценарий в `handlers.py` + шаблоны в `prompts.py` → оценка → отчёт → `storage`.
- Состояние и данные: Postgres через `app/storage/repo.py`; Chroma хранится локально в `./data/chroma`.
- Конфигурация: `.env` → `app/config.py`.
- Логи: `app/log-tools.py` → stdout (JSON).
- Долгие операции (парсинг/LLM/STT) выполняются синхронно в обработчике с простыми таймаутами.

### Модель данных (утверждено)

- user
  - tg_user_id (PK)
  - name
  - target_role
  - locale
  - created_at

- session
  - id (PK)
  - user_id (FK → user.tg_user_id)
  - session_type: 'resume' | 'interview' | 'qna'
  - status: 'active' | 'completed' | 'abandoned'
  - state_json (минимальное состояние сценария)
  - created_at, updated_at

- resume
  - id (PK)
  - user_id (FK)
  - session_id (FK, nullable)
  - original_filename
  - text (parsed)
  - language
  - parsed_at

- report
  - id (PK)
  - user_id (FK)
  - session_id (FK)
  - report_type: 'resume_analysis' | 'interview_report' | 'resume_improvement'
  - content_md (TEXT)
  - created_at

- improved_resume
  - id (PK)
  - user_id (FK)
  - original_resume_id (FK → resume.id)
  - report_id (FK → report.id)
  - improved_content_md (TEXT)
  - checklist_json (JSON)
  - strengths_weaknesses_json (JSON)
  - created_at

- message (история сообщений)
  - id (PK)
  - session_id (FK)
  - user_id (FK)
  - role: 'user' | 'assistant' | 'system'
  - content (TEXT)
  - created_at

- Индексы
  - session(user_id), resume(user_id), report(user_id), message(session_id)
  - Дополнительно: session(updated_at) для быстрых последних сессий

### Работа с LLM (утверждено)

- Провайдер: OpenRouter (OpenAI‑совместимый клиент).
- Модель по умолчанию: `openai/gpt-oss-20b:free`.
- Режим: чат‑комплишны без function calling на MVP.
- Промпты: системные шаблоны для ролей (карьерный консультант, интервьюер, редактор резюме) в `app/llm/prompts.py`.
- Контекст RAG: top‑k документов из Chroma, инжекция в промпт отдельным блоком.
- История: используем последние N=10 сообщений по `session_id` из таблицы `message`; при превышении лимита токенов — усечение истории, затем контекста.
- Таймаут ответа модели: до 60 секунд; при таймауте возвращаем краткий ответ‑заглушку и логируем ошибку.
- Формат ответа: markdown; возможна простая пост‑обработка (чек‑листы, заголовки) перед отправкой в Telegram.
- Стриминг отключён на MVP; отправляем готовый текст.

### Мониторинг LLM и STT (утверждено)

- Логи: JSON в stdout и параллельно в файл с ротацией по размеру (например, 10 МБ, хранить 5 файлов).
  - Поля: timestamp, level, event, request_id, user_id, session_id, llm_model,
    tokens_in, tokens_out, latency_ms, status, error.
  - **Для STT**: stt_model, audio_duration, transcription_accuracy, latency_ms, status, error.
- Метрики: без внешних систем; простые in‑memory счётчики/агрегаты по окну (например, 15 мин):
  - total_calls, avg_latency_ms, p95_latency_ms (по возможности), avg_tokens_in/out, error_rate.
  - **Для STT**: total_audio_processed, avg_audio_duration, avg_transcription_accuracy, error_rate.
- Админ‑команда бота `/stats`: вывод агрегатов за последнее окно.
- Трассировка/APM: не используем на MVP.

### Сценарии работы (утверждено)

- Онбординг (`/start`)
  - Спросить роль и цели пользователя → создать `user` и `session(type=qna)` → показать краткую подсказку по возможностям.

- Анализ резюме
  - Пользователь отправляет файл → `resume.parser` извлекает текст → `llm.client` формирует анализ → сохраняем `report(content_md)` → отвечаем кратким summary + кнопка "полный отчёт".

- **Обработка голосовых сообщений**
  - Пользователь отправляет голосовое сообщение → `stt.client` конвертирует в текст → `llm.client` анализирует и отвечает → сохранение в историю сообщений.

- **Генерация улучшенного резюме**
  - Пользователь отправляет резюме → `resume.parser` извлекает текст → `llm.client` анализирует и генерирует улучшенную версию → сохранение отчёта с чек-листом изменений → возможность скачать улучшенное резюме.

- Mock‑интервью v1
  - Команда `/interview` → выбор роли → 10 вопросов (5 поведенческих + 5 технических) → оценка ответов и рекомендации → сохраняем отчёт (`report`).

- Q&A с RAG
  - Пользователь задаёт вопрос → `rag.search` выдаёт top‑k контекст → `llm.client` формирует ответ → отправка ответа.

- Просмотр прогресса
  - Команда `/profile` → краткая сводка: последние отчёты и статус, ссылки на “полный отчёт”.

### Деплой (утверждено)

- Локальный запуск (MVP):
  - Требования: Python 3.11, `uv`.
  - Настройка: скопировать `.env.example` → `.env` и указать переменные:
    - `TELEGRAM_BOT_TOKEN` (обязательно)
    - `OPENROUTER_API_KEY` (обязательно)
    - `MODEL=openai/gpt-oss-20b:free` (по умолчанию)
    - `STT_MODEL=whisper` (по умолчанию) — локальная модель для обработки голосовых сообщений
    - `DB_URL=postgresql://postgres:postgres@localhost:5432/app`
    - `CHROMA_PATH=./data/chroma`
    - `LOG_FILE_PATH=./logs/app.log`
  - Запуск: `uv run python -m app.main`

- Docker (минимум для демонстрации):
  - Базовый образ: `python:3.11-slim`.
  - Один контейнер приложения; монтируем каталоги `./data` и `./logs` как volume.
  - Пример Dockerfile (упрощённо):
    ```Dockerfile
    FROM python:3.11-slim
    WORKDIR /app
    COPY . /app
    RUN pip install --no-cache-dir -U pip \
        && pip install uv \
        && uv pip install --system -r requirements.txt || true
    ENV PYTHONUNBUFFERED=1
    CMD ["python", "-m", "app.main"]
    ```
  - Пример запуска:
    - Создать `.env` и передать его в контейнер: `--env-file .env`
    - Смонтировать каталоги: `-v %cd%/data:/app/data -v %cd%/logs:/app/logs`

- План на позже (зафиксировано):
  - Docker Compose с `postgres` (СУБД) и отдельным контейнером для Chroma.
  - Настройка healthchecks и резервного копирования данных.

### Подход к конфигурированию (утверждено)

- Источник конфигурации: файл `.env` в корне (пример — `.env.example`).
- Загрузка и валидация: один модуль `app/config.py` на `pydantic-settings`; читаем значения один раз при старте.
- Обязательные переменные: `TELEGRAM_BOT_TOKEN`, `OPENROUTER_API_KEY` (при отсутствии — понятная ошибка и останов приложения).
- Опциональные с дефолтами:
  - `MODEL` (по умолчанию: `openai/gpt-oss-20b:free`)
  - `STT_MODEL` (по умолчанию: `whisper`) — локальная модель для обработки голосовых сообщений
  - `DB_URL` (по умолчанию: `postgresql://postgres:postgres@localhost:5432/app`)
  - `CHROMA_PATH` (по умолчанию: `./data/chroma`)
  - `LOG_FILE_PATH` (по умолчанию: `./logs/app.log`)
- Белый список моделей (валидация): допустимые значения `MODEL` на MVP — `{"OpenAI:gpt-oss-20b"}`; при несоответствии — ошибка конфигурации.
- Переопределение конфигурации: через системные переменные окружения и параметры контейнера (`--env-file`).
- Секреты/ключи: `.env` не коммитим; используем `.env.example` как образец.

### Подход к логгированию (утверждено)

- Библиотека: стандартный `logging`.
- Формат: JSON‑строки; обязательные поля: `timestamp`, `level`, `event`, `request_id`, `user_id`, `session_id`.
- Для LLM‑вызовов дополнительно: `llm_model`, `tokens_in`, `tokens_out`, `latency_ms`, `status`, `error`.
- Конфигурация: модуль `app/log-tools.py` с двумя хэндлерами:
  - StreamHandler → stdout
  - RotatingFileHandler → `LOG_FILE_PATH`, `maxBytes=10MB`, `backupCount=5`
- Уровни логирования: по умолчанию `INFO`; можно задать через `LOG_LEVEL`.
- Корреляция: `request_id` генерируется на обработчик Telegram‑апдейта и прокидывается в логи.
- PII: исключаем/маскируем потенциальные PII‑данные из пользовательских сообщений перед логированием.


