#!/usr/bin/env python3
"""
Тестирование поиска в базе знаний
Использование: python scripts/test_search.py
"""

import sys
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.rag.index import rag_indexer


def test_search():
    """Тестирует поиск в базе знаний"""
    print("🔍 Тестирование поиска в базе знаний")
    print("=" * 50)
    
    # Показываем статистику
    stats = rag_indexer.get_collection_stats()
    print(f"📊 Всего документов: {stats['total_documents']}")
    print()
    
    # Тестовые запросы
    test_queries = [
        "Python разработчик",
        "зарплаты программистов",
        "системный дизайн",
        "машинное обучение",
        "веб-разработка",
        "собеседование",
        "Data Science карьера"
    ]
    
    for query in test_queries:
        print(f"🔍 Поиск: '{query}'")
        results = rag_indexer.search(query, n_results=3)
        
        if not results:
            print("   ❌ Ничего не найдено")
        else:
            for i, doc in enumerate(results, 1):
                title = doc['metadata'].get('title', 'Без названия')
                category = doc['metadata'].get('category', 'Не указана')
                relevance = 1 - doc['distance']
                print(f"   {i}. {title}")
                print(f"      Категория: {category}")
                print(f"      Релевантность: {relevance:.2f}")
        print()


if __name__ == "__main__":
    test_search()
