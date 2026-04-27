.PHONY: help dev install clean build run stop logs knowledge-stats knowledge-add knowledge-quick knowledge-load knowledge-test knowledge-sample

# Показать доступные команды
help:
	@echo "Доступные команды:"
	@echo "  help     - Показать это сообщение"
	@echo "  dev      - Запуск в режиме разработки (без Docker)"
	@echo "  install  - Установка зависимостей"
	@echo "  clean    - Очистка кэшей"
	@echo ""
	@echo "База знаний ChromaDB:"
	@echo "  knowledge-stats   - Показать статистику базы знаний"
	@echo "  knowledge-add     - Интерактивное управление базой знаний"
	@echo "  knowledge-quick   - Быстрое добавление документа"
	@echo "  knowledge-load    - Загрузка документов из JSON файла"
	@echo "  knowledge-test    - Тестирование поиска в базе знаний"
	@echo "  knowledge-sample  - Создать пример JSON файла"
	@echo ""
	@echo "Docker команды:"
	@echo "  build    - Сборка Docker образа"
	@echo "  run      - Запуск контейнера"
	@echo "  stop     - Остановка контейнера"
	@echo "  logs     - Просмотр логов"

# Запуск в режиме разработки
dev:
	uv run -p .venv/\Scripts/\python.exe python -m app.main

# Установка зависимостей
install:
	uv pip install -r requirements.txt -p .venv/\Scripts/\python.exe

# Очистка кэшей
clean:
	rm -rf .venv
	rm -f app.log

# === Команды управления базой знаний ChromaDB ===

# Показать статистику базы знаний
knowledge-stats:
	uv run -p .venv/\Scripts/\python.exe python -c "from app.rag.index import rag_indexer; stats = rag_indexer.get_collection_stats(); print('📊 Статистика базы знаний:'); print(f'   - Всего документов: {stats[\"total_documents\"]}'); print(f'   - Коллекция: {stats[\"collection_name\"]}')"

# Интерактивное управление базой знаний
knowledge-add:
	uv run -p .venv/\Scripts/\python.exe python scripts/add_knowledge.py

# Быстрое добавление документа
knowledge-quick:
	uv run -p .venv/\Scripts/\python.exe python scripts/quick_add.py

# Загрузка документов из JSON файла
# Использование: make knowledge-load FILE=your_file.json
knowledge-load:
	@if [ -z "$(FILE)" ]; then \
		echo "❌ Укажите файл: make knowledge-load FILE=your_file.json"; \
		exit 1; \
	fi
	uv run -p .venv/\Scripts/\python.exe python scripts/load_from_json.py $(FILE)

# Тестирование поиска в базе знаний
knowledge-test:
	uv run -p .venv/\Scripts/\python.exe python scripts/test_search.py

# Создать пример JSON файла
knowledge-sample:
	uv run -p .venv/\Scripts/\python.exe python scripts/load_from_json.py --create-sample

# === Docker команды (согласно @vision.md) ===

# Сборка Docker образа
build:
	docker-compose build

# Запуск контейнеров
run:
	docker-compose up -d

# Остановка контейнеров
stop:
	docker-compose down

# Просмотр логов приложения
logs:
	docker-compose logs -f app

# Просмотр логов PostgreSQL
logs-db:
	docker-compose logs -f postgres

# Перезапуск приложения
restart:
	docker-compose restart app

# Очистка Docker (удаление контейнеров и образов)
clean-docker:
	docker-compose down -v --rmi all