#!/usr/bin/env python3
"""
Скрипт для загрузки документов из JSON файлов в базу знаний ChromaDB
Использование: python scripts/load_from_json.py path/to/documents.json
"""

import sys
import json
import argparse
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.rag.index import rag_indexer


def load_documents_from_json(file_path: str) -> None:
    """Загружает документы из JSON файла"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            documents = json.load(f)
        
        if not isinstance(documents, list):
            print("❌ JSON должен содержать массив документов")
            return
        
        # Валидация структуры документов
        valid_docs = []
        for i, doc in enumerate(documents):
            if not isinstance(doc, dict):
                print(f"⚠️  Пропущен документ {i}: не является объектом")
                continue
                
            if 'content' not in doc:
                print(f"⚠️  Пропущен документ {i}: отсутствует поле 'content'")
                continue
            
            # Добавляем обязательные поля если их нет
            doc.setdefault('title', f'Документ {i+1}')
            doc.setdefault('category', 'imported')
            doc.setdefault('source', 'json_import')
            
            valid_docs.append(doc)
        
        if not valid_docs:
            print("❌ Нет валидных документов для загрузки")
            return
        
        rag_indexer.add_documents(valid_docs)
        print(f"✅ Загружено {len(valid_docs)} документов из {file_path}")
        
    except FileNotFoundError:
        print(f"❌ Файл не найден: {file_path}")
    except json.JSONDecodeError as e:
        print(f"❌ Ошибка парсинга JSON: {e}")
    except Exception as e:
        print(f"❌ Ошибка загрузки: {e}")


def create_sample_json(file_path: str = "sample_documents.json"):
    """Создает пример JSON файла с документами"""
    sample_docs = [
        {
            "title": "Пример документа 1",
            "content": "Это пример содержания первого документа. Здесь может быть любой текст о карьере, технологиях или других темах.",
            "category": "example",
            "source": "sample"
        },
        {
            "title": "Пример документа 2", 
            "content": "Второй пример документа с другой информацией. Полезно для тестирования RAG системы.",
            "category": "example",
            "source": "sample"
        }
    ]
    
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(sample_docs, f, ensure_ascii=False, indent=2)
        print(f"✅ Создан пример файла: {file_path}")
        print("📝 Структура JSON файла:")
        print(json.dumps(sample_docs, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"❌ Ошибка создания файла: {e}")


def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Загрузка документов в ChromaDB из JSON')
    parser.add_argument('file', nargs='?', help='Путь к JSON файлу с документами')
    parser.add_argument('--create-sample', action='store_true', help='Создать пример JSON файла')
    
    args = parser.parse_args()
    
    if args.create_sample:
        create_sample_json()
        return
    
    if not args.file:
        print("❌ Укажите путь к JSON файлу")
        print("Использование:")
        print("  python scripts/load_from_json.py documents.json")
        print("  python scripts/load_from_json.py --create-sample")
        return
    
    load_documents_from_json(args.file)


if __name__ == "__main__":
    main()
