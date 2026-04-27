#!/usr/bin/env python3
"""
Быстрое добавление документов в базу знаний
Использование: python scripts/quick_add.py
"""

import sys
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.rag.index import rag_indexer


def quick_add_document():
    """Быстрое добавление одного документа"""
    print("📝 Быстрое добавление документа в базу знаний")
    print("=" * 50)
    
    # Получаем данные от пользователя
    title = input("Название документа: ").strip()
    if not title:
        print("❌ Название обязательно!")
        return
    
    category = input("Категория (technology/career/ai_ml/salary): ").strip() or "custom"
    
    print("\nСодержание документа (завершите пустой строкой):")
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)
    
    content = "\n".join(lines)
    if not content.strip():
        print("❌ Содержание не может быть пустым!")
        return
    
    # Добавляем документ
    document = {
        'content': content,
        'title': title,
        'category': category,
        'source': 'quick_add'
    }
    
    rag_indexer.add_documents([document])
    print(f"\n✅ Документ '{title}' добавлен в базу знаний!")
    
    # Показываем статистику
    stats = rag_indexer.get_collection_stats()
    print(f"📊 Всего документов в базе: {stats['total_documents']}")


if __name__ == "__main__":
    quick_add_document()
