# llm-project-2

AI-карьерный консультант с RAG функциональностью

## Quickstart (MVP)

1) Установите зависимости (создаст/использует локальную `.venv`):
   - Windows PowerShell:
     - `uv pip install -r requirements.txt -p .venv/\Scripts/\python.exe`
   - Linux/Mac:
     - `uv pip install -r requirements.txt`

2) Создайте файл `.env` в корне и заполните переменные:

```
TELEGRAM_BOT_TOKEN=your-telegram-bot-token-here
OPENROUTER_API_KEY=your-openrouter-api-key-here
MODEL=openai/gpt-4o-mini
DB_URL=postgresql://postgres:postgres@localhost:5432/app
CHROMA_PATH=../chroma_db
LOG_FILE_PATH=./logs/app.log
LOG_LEVEL=INFO
```

3) Убедитесь, что PostgreSQL доступен по `DB_URL` (см. шаг 2). Минимально достаточно локальной БД:
   - Windows: например Docker Desktop: `docker run -e POSTGRES_PASSWORD=postgres -p 5432:5432 -d postgres:16`
   - Linux/Mac: аналогичная команда Docker

4) Запустите бота:
   - Windows PowerShell:
     - `uv run -p .venv/\Scripts/\python.exe python -m app.main`
   - Linux/Mac:
     - `uv run python -m app.main`

Примечание: можно также использовать `make dev`, если GNU Make доступен.

## Docker (альтернативный способ запуска)

Для запуска в Docker с автоматической настройкой PostgreSQL:

1) Убедитесь, что Docker и Docker Compose установлены

2) Создайте файл `.env` (см. Quickstart выше)

3) Запустите приложение:
   ```bash
   # Сборка и запуск
   make build
   make run
   
   # Или напрямую
   docker-compose up -d
   ```

4) Просмотр логов:
   ```bash
   # Логи приложения
   make logs
   
   # Логи базы данных
   make logs-db
   ```

5) Остановка:
   ```bash
   make stop
   # Или
   docker-compose down
   ```

**Преимущества Docker:**
- ✅ Автоматическая настройка PostgreSQL
- ✅ Изолированная среда
- ✅ Простое развертывание
- ✅ Персистентные данные (volumes)

## Управление базой знаний ChromaDB

📖 **Подробное руководство:** [KNOWLEDGE_BASE_GUIDE.md](KNOWLEDGE_BASE_GUIDE.md)

### Интерактивное управление

Запустите интерактивный скрипт для управления базой знаний:

```bash
# Windows PowerShell
uv run -p .venv/\Scripts/\python.exe python scripts/add_knowledge.py

# Linux/Mac
uv run python scripts/add_knowledge.py
```

**Возможности:**
- ✅ Добавить примеры знаний (AI/ML тренды, зарплаты, фреймворки, интервью, карьера)
- ✅ Добавить пользовательские документы
- ✅ Показать статистику базы
- ✅ Тестировать поиск

### Быстрое добавление

Для быстрого добавления одного документа:

```bash
# Windows PowerShell
uv run -p .venv/\Scripts/\python.exe python scripts/quick_add.py

# Linux/Mac
uv run python scripts/quick_add.py
```

### Загрузка из JSON файлов

1. Создайте JSON файл с документами:

```json
[
  {
    "title": "Название документа",
    "content": "Содержание документа...",
    "category": "technology",
    "source": "manual"
  }
]
```

2. Загрузите документы:

```bash
# Создать пример JSON файла
uv run python scripts/load_from_json.py --create-sample

# Загрузить документы из файла
uv run python scripts/load_from_json.py documents.json
```

### Программное добавление

Создайте свой скрипт для добавления документов:

```python
from app.rag.index import rag_indexer

# Добавить один документ
document = {
    'content': 'Содержание документа...',
    'title': 'Название',
    'category': 'technology',
    'source': 'custom'
}

rag_indexer.add_documents([document])

# Добавить несколько документов
documents = [
    {
        'content': 'Документ 1...',
        'title': 'Название 1',
        'category': 'career'
    },
    {
        'content': 'Документ 2...', 
        'title': 'Название 2',
        'category': 'technology'
    }
]

rag_indexer.add_documents(documents)
```

### Структура документа

Каждый документ должен содержать:

```python
{
    'content': str,      # Обязательно: текст документа
    'title': str,        # Рекомендуется: название
    'category': str,     # Рекомендуется: категория
    'source': str        # Рекомендуется: источник
}
```

### Категории документов

Рекомендуемые категории для организации знаний:

- `ai_ml` - Искусственный интеллект и машинное обучение
- `technology` - Технологии и фреймворки
- `career_development` - Развитие карьеры
- `interview_preparation` - Подготовка к интервью
- `salary` - Зарплаты и компенсации
- `resume_writing` - Написание резюме
- `personal_development` - Личностное развитие

### Проверка и тестирование

```python
from app.rag.index import rag_indexer

# Статистика базы
stats = rag_indexer.get_collection_stats()
print(f"Документов: {stats['total_documents']}")

# Поиск документов
results = rag_indexer.search("Python разработчик", n_results=3)
for doc in results:
    print(f"Найден: {doc['metadata']['title']}")
```

### Тестирование поиска

Запустите тест поиска:

```bash
# Windows PowerShell
uv run -p .venv/\Scripts/\python.exe python scripts/test_search.py

# Linux/Mac
uv run python scripts/test_search.py
```

**Примеры запросов для тестирования:**
- "Python разработчик"
- "зарплаты программистов" 
- "системный дизайн"
- "машинное обучение"
- "веб-разработка"
- "собеседование"
- "Data Science карьера"

## Возможности бота

### 📄 Анализ резюме
- Отправьте PDF или DOCX файл
- Получите анализ и рекомендации
- Нажмите "Полный отчёт" для детального анализа

### 📋 Mock-интервью
- Команда `/interview`
- 18 ролей на выбор (включая AI-специализации)
- 10 вопросов (5 поведенческих + 5 технических)
- Оценка ответов и итоговый отчёт
- 💡 **Примеры правильных ответов** - кнопка для каждого вопроса

### ❓ RAG Q&A
- Задайте любой вопрос о карьере в IT
- Бот найдет релевантную информацию в базе знаний
- Ответы с учетом контекста и истории диалога

### 📊 Профиль и меню
- Команда `/profile` - ваши отчёты и прогресс
- Команда `/menu` - красивое меню с клавиатурой
- Удобная навигация по всем функциям

## Структура проекта

```
llm-project-2/
├── app/
│   ├── bot/           # Обработчики Telegram
│   ├── llm/           # Клиент LLM и промпты
│   ├── rag/           # RAG система (ChromaDB)
│   ├── resume/        # Парсинг резюме
│   ├── storage/       # База данных (PostgreSQL)
│   └── main.py        # Точка входа
├── scripts/           # Скрипты управления
├── logs/              # Логи приложения
└── requirements.txt   # Зависимости

../chroma_db/          # База знаний ChromaDB (в родительской папке)
```

## Troubleshooting

### Проблемы с ChromaDB
- Убедитесь, что папка `../chroma_db` существует
- При ошибках поиска перезапустите бота
- Для сброса базы удалите папку `../chroma_db`

### Проблемы с PostgreSQL
- Проверьте, что PostgreSQL запущен
- Убедитесь в правильности `DB_URL` в `.env`
- При ошибках схемы перезапустите бота

### Проблемы с LLM
- Проверьте `OPENROUTER_API_KEY` в `.env`
- Убедитесь в правильности `MODEL`
- При таймаутах увеличьте лимиты в коде

## Архитектура

### Технологический стек
- **Язык:** Python 3.11
- **Telegram Bot:** aiogram 3.10.0
- **LLM:** OpenRouter API (OpenAI GPT-4o-mini)
- **База данных:** PostgreSQL (psycopg)
- **Векторное хранилище:** ChromaDB
- **Парсинг документов:** pypdf, python-docx
- **Конфигурация:** pydantic-settings
- **Управление зависимостями:** uv

### Модули системы
- **`app/bot/`** - Обработчики Telegram сообщений и команд
- **`app/llm/`** - Клиент для работы с LLM, промпты, токенизация
- **`app/rag/`** - RAG система с ChromaDB для поиска контекста
- **`app/resume/`** - Парсинг резюме из PDF/DOCX
- **`app/storage/`** - Слой доступа к PostgreSQL
- **`app/monitoring/`** - Мониторинг вызовов LLM и метрики

### Команды бота
- `/start` - Приветствие с inline кнопками
- `/help` - Подробная справка
- `/menu` - Красивое меню с клавиатурой
- `/interview` - Начать mock-интервью
- `/profile` - Показать профиль пользователя
- `/stats` - Статистика LLM (админ)
- `/prompts` - Управление системными промптами
- `/reload_prompt` - Перезагрузка промптов из файла

## Разработка

### Локальная разработка
```bash
# Установка зависимостей
make install

# Запуск в режиме разработки
make dev

# Очистка
make clean
```

### Управление базой знаний
```bash
# Статистика
make knowledge-stats

# Интерактивное управление
make knowledge-add

# Быстрое добавление
make knowledge-quick

# Загрузка из JSON
make knowledge-load FILE=documents.json

# Тестирование поиска
make knowledge-test
```

### Docker разработка
```bash
# Сборка и запуск
make build
make run

# Логи
make logs

# Остановка
make stop
```

## Лицензия

MIT License - см. файл LICENSE для деталей.

## Поддержка

При возникновении проблем:
1. Проверьте раздел Troubleshooting
2. Убедитесь в правильности конфигурации
3. Проверьте логи в `./logs/app.log`
4. Создайте issue в репозитории
