# Руководство по управлению базой знаний ChromaDB

## 🚀 Быстрый старт

### 1. Проверка текущего состояния
```bash
# Показать статистику базы
uv run -p .venv/Scripts/python.exe python scripts/add_knowledge.py
# Выберите пункт 3
```

### 2. Добавление примеров знаний
```bash
# Интерактивный режим
uv run -p .venv/Scripts/python.exe python scripts/add_knowledge.py
# Выберите пункт 1
```

### 3. Быстрое добавление документа
```bash
uv run -p .venv/Scripts/python.exe python scripts/quick_add.py
```

### 4. Загрузка из JSON файла
```bash
# Создать пример файла
uv run -p .venv/Scripts/python.exe python scripts/load_from_json.py --create-sample

# Загрузить документы
uv run -p .venv/Scripts/python.exe python scripts/load_from_json.py your_file.json
```

### 5. Тестирование поиска
```bash
uv run -p .venv/Scripts/python.exe python scripts/test_search.py
```

## 📝 Структура документа

```json
{
  "title": "Название документа",
  "content": "Основное содержание документа...",
  "category": "technology",
  "source": "manual"
}
```

### Обязательные поля:
- `content` - текст документа (обязательно)

### Рекомендуемые поля:
- `title` - название документа
- `category` - категория (см. ниже)
- `source` - источник информации

## 🏷️ Категории документов

| Категория | Описание | Примеры |
|-----------|----------|---------|
| `ai_ml` | Искусственный интеллект и ML | Тренды AI, модели, алгоритмы |
| `technology` | Технологии и фреймворки | Языки программирования, библиотеки |
| `career_development` | Развитие карьеры | Карьерные пути, рост |
| `interview_preparation` | Подготовка к интервью | Вопросы, советы, стратегии |
| `salary` | Зарплаты и компенсации | Рынок труда, оклады |
| `resume_writing` | Написание резюме | Структура, советы |
| `personal_development` | Личностное развитие | Soft skills, коммуникация |

## 🔧 Программное управление

### Добавление одного документа
```python
from app.rag.index import rag_indexer

document = {
    'content': 'Содержание документа...',
    'title': 'Название',
    'category': 'technology',
    'source': 'custom'
}

rag_indexer.add_documents([document])
```

### Добавление нескольких документов
```python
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

### Поиск документов
```python
# Поиск с ограничением результатов
results = rag_indexer.search("Python разработчик", n_results=5)

for doc in results:
    print(f"Найден: {doc['metadata']['title']}")
    print(f"Релевантность: {1 - doc['distance']:.2f}")
```

### Статистика базы
```python
stats = rag_indexer.get_collection_stats()
print(f"Всего документов: {stats['total_documents']}")
```

## 📊 Мониторинг и отладка

### Проверка состояния базы
```bash
# Статистика
uv run -p .venv/Scripts/python.exe python -c "
from app.rag.index import rag_indexer
stats = rag_indexer.get_collection_stats()
print(f'Документов: {stats[\"total_documents\"]}')
"
```

### Тестирование поиска
```bash
# Автоматический тест
uv run -p .venv/Scripts/python.exe python scripts/test_search.py

# Интерактивный тест
uv run -p .venv/Scripts/python.exe python scripts/add_knowledge.py
# Выберите пункт 4
```

### Сброс базы знаний
```bash
# Удалить папку с данными ChromaDB
rm -rf ./data/chroma

# Перезапустить бота для пересоздания
uv run -p .venv/Scripts/python.exe python -m app.main
```

## 🎯 Рекомендации по наполнению

### Качество контента
- ✅ Используйте структурированный текст
- ✅ Добавляйте конкретные примеры
- ✅ Включайте актуальную информацию
- ✅ Разбивайте большие документы на части

### Организация
- ✅ Используйте правильные категории
- ✅ Добавляйте метаданные (title, source)
- ✅ Регулярно обновляйте информацию
- ✅ Тестируйте поиск после добавления

### Избегайте
- ❌ Дублирования информации
- ❌ Слишком длинных документов (>5000 символов)
- ❌ Неструктурированного текста
- ❌ Устаревшей информации

## 🔍 Примеры запросов для тестирования

### Технические темы
- "Python разработчик"
- "машинное обучение"
- "веб-разработка"
- "системный дизайн"
- "React разработка"

### Карьерные темы
- "зарплаты программистов"
- "карьерный рост"
- "собеседование"
- "Data Science карьера"
- "подготовка к интервью"

### Общие темы
- "технологии 2025"
- "soft skills"
- "резюме"
- "проекты"

## 🚨 Troubleshooting

### Проблемы с поиском
- Проверьте, что документы добавлены корректно
- Убедитесь в правильности категорий
- Попробуйте разные формулировки запросов
- Проверьте статистику базы

### Проблемы с добавлением
- Проверьте структуру JSON файла
- Убедитесь в наличии обязательного поля `content`
- Проверьте права доступа к папке `./data/chroma`

### Проблемы с производительностью
- Ограничьте размер документов
- Используйте `n_results` для ограничения поиска
- Регулярно очищайте дубликаты
