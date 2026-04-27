#!/usr/bin/env python3
"""
Скрипт для добавления документов в базу знаний ChromaDB
Использование: python scripts/add_knowledge.py
"""

import sys
import os
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.rag.index import rag_indexer


def add_sample_knowledge():
    """Добавляет примеры знаний в базу"""
    sample_docs = [
        {
            'content': """
            Новые тренды в AI/ML на 2025:
            - Мультимодальные модели (текст + изображения + видео)
            - RAG (Retrieval-Augmented Generation) для точных ответов
            - Fine-tuning для специфических задач
            - Edge AI и оптимизация моделей
            - AI Agents и автономные системы
            - Малые языковые модели (Small Language Models)
            - Специализированные модели для доменов
            """,
            'source': 'ai_trends_2025',
            'title': 'AI/ML тренды 2025',
            'category': 'ai_ml'
        },
        {
            'content': """
            Зарплаты разработчиков в России 2025:
            - Junior: 80-150 тыс. руб
            - Middle: 150-300 тыс. руб  
            - Senior: 300-600 тыс. руб
            - Lead/Architect: 500-1000+ тыс. руб
            
            Факторы влияния на зарплату:
            - Технологический стек
            - Опыт работы
            - Размер компании
            - Географическое расположение
            - Спрос на специалистов
            """,
            'source': 'salary_guide',
            'title': 'Зарплаты IT-специалистов 2025',
            'category': 'salary'
        },
        {
            'content': """
            Популярные фреймворки и библиотеки 2025:
            
            Frontend:
            - React 19+ с Server Components
            - Vue.js 4.0
            - SvelteKit
            - Next.js 15+
            - Astro для статических сайтов
            
            Backend:
            - FastAPI (Python)
            - Express.js (Node.js)
            - Spring Boot (Java)
            - ASP.NET Core (C#)
            - Gin (Go)
            
            Mobile:
            - React Native
            - Flutter 4.0+
            - SwiftUI (iOS)
            - Jetpack Compose (Android)
            """,
            'source': 'frameworks_2025',
            'title': 'Популярные фреймворки 2025',
            'category': 'technology'
        },
        {
            'content': """
            Подготовка к техническому интервью:
            
            Алгоритмы и структуры данных:
            - Сортировки (QuickSort, MergeSort)
            - Поиск (Binary Search, DFS, BFS)
            - Динамическое программирование
            - Графы и деревья
            - Хеш-таблицы
            
            Системный дизайн:
            - Масштабируемость
            - Надёжность
            - Производительность
            - Безопасность
            
            Практика:
            - LeetCode, HackerRank
            - Системный дизайн интервью
            - Mock интервью
            """,
            'source': 'tech_interview_prep',
            'title': 'Подготовка к техническому интервью',
            'category': 'interview_preparation'
        },
        {
            'content': """
            Карьерные советы для разработчиков:
            
            Начало карьеры:
            - Выберите специализацию (frontend/backend/fullstack)
            - Изучите основы программирования
            - Создайте портфолио проектов
            - Участвуйте в open source
            
            Развитие:
            - Изучайте новые технологии
            - Посещайте конференции и митапы
            - Создавайте личный бренд
            - Развивайте soft skills
            
            Продвижение:
            - Специализируйтесь в нишевых областях
            - Развивайте лидерские качества
            - Создавайте экспертный контент
            - Стройте профессиональную сеть
            """,
            'source': 'career_advice',
            'title': 'Карьерные советы для разработчиков',
            'category': 'career_development'
        }
    ]
    
    rag_indexer.add_documents(sample_docs)
    print(f"✅ Добавлено {len(sample_docs)} документов в базу знаний")


def add_custom_document(content: str, title: str, category: str = "custom", source: str = "manual"):
    """Добавляет один пользовательский документ"""
    document = {
        'content': content,
        'source': source,
        'title': title,
        'category': category
    }
    
    rag_indexer.add_documents([document])
    print(f"✅ Добавлен документ: {title}")


def show_stats():
    """Показывает статистику базы знаний"""
    stats = rag_indexer.get_collection_stats()
    print(f"📊 Статистика базы знаний:")
    print(f"   - Всего документов: {stats['total_documents']}")
    print(f"   - Коллекция: {stats['collection_name']}")


def search_test(query: str, n_results: int = 3):
    """Тестирует поиск в базе знаний"""
    print(f"🔍 Поиск: '{query}'")
    results = rag_indexer.search(query, n_results)
    
    if not results:
        print("   Ничего не найдено")
        return
    
    for i, doc in enumerate(results, 1):
        print(f"   {i}. {doc['metadata'].get('title', 'Без названия')}")
        print(f"      Категория: {doc['metadata'].get('category', 'Не указана')}")
        print(f"      Релевантность: {1 - doc['distance']:.2f}")
        print()


def main():
    """Главная функция"""
    print("🤖 Управление базой знаний ChromaDB")
    print("=" * 50)
    
    while True:
        print("\nВыберите действие:")
        print("1. Добавить примеры знаний")
        print("2. Добавить пользовательский документ")
        print("3. Показать статистику")
        print("4. Тестировать поиск")
        print("5. Выход")
        
        choice = input("\nВведите номер (1-5): ").strip()
        
        if choice == "1":
            add_sample_knowledge()
            
        elif choice == "2":
            print("\nВведите данные документа:")
            title = input("Название: ").strip()
            category = input("Категория: ").strip() or "custom"
            print("Содержание (завершите пустой строкой):")
            
            lines = []
            while True:
                line = input()
                if line.strip() == "":
                    break
                lines.append(line)
            
            content = "\n".join(lines)
            if content.strip():
                add_custom_document(content, title, category)
            else:
                print("❌ Содержание не может быть пустым")
                
        elif choice == "3":
            show_stats()
            
        elif choice == "4":
            query = input("Введите поисковый запрос: ").strip()
            if query:
                search_test(query)
            else:
                print("❌ Запрос не может быть пустым")
                
        elif choice == "5":
            print("👋 До свидания!")
            break
            
        else:
            print("❌ Неверный выбор. Попробуйте снова.")


if __name__ == "__main__":
    main()
