import os
from typing import List, Optional
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import Settings


class RAGIndexer:
    def __init__(self):
        self.settings = Settings()
        self.chroma_path = Path(self.settings.CHROMA_PATH)
        self.chroma_path.mkdir(parents=True, exist_ok=True)
        
        # Инициализируем ChromaDB
        self.client = chromadb.PersistentClient(
            path=str(self.chroma_path),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Создаём или получаем коллекцию
        self.collection = self.client.get_or_create_collection(
            name="career_knowledge",
            metadata={"description": "Career development and job search knowledge base"}
        )
    
    def add_documents(self, documents: List[dict]) -> None:
        """Добавляет документы в индекс"""
        if not documents:
            return
        
        # Подготавливаем данные для ChromaDB
        ids = []
        texts = []
        metadatas = []
        
        for i, doc in enumerate(documents):
            doc_id = f"doc_{i}_{hash(doc.get('content', '')) % 10000}"
            ids.append(doc_id)
            texts.append(doc.get('content', ''))
            metadatas.append({
                'source': doc.get('source', 'unknown'),
                'title': doc.get('title', ''),
                'category': doc.get('category', 'general')
            })
        
        # Добавляем в коллекцию
        self.collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas
        )
    
    def search(self, query: str, n_results: int = 5) -> List[dict]:
        """Поиск релевантных документов"""
        if not query.strip():
            return []
        
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Формируем результат
            documents = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    documents.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] and results['metadatas'][0] else {},
                        'distance': results['distances'][0][i] if results['distances'] and results['distances'][0] else 1.0
                    })
            
            return documents
        except Exception as e:
            print(f"Error searching ChromaDB: {e}")
            return []
    
    def get_collection_stats(self) -> dict:
        """Получает статистику коллекции"""
        try:
            count = self.collection.count()
            return {
                'total_documents': count,
                'collection_name': self.collection.name
            }
        except Exception:
            return {'total_documents': 0, 'collection_name': 'unknown'}


# Создаём глобальный экземпляр индексера
rag_indexer = RAGIndexer()


def initialize_sample_data() -> None:
    """Инициализирует базовые данные для RAG"""
    sample_documents = [
        {
            'content': """
            Как подготовиться к собеседованию на позицию разработчика:
            1. Изучите компанию и её продукты
            2. Подготовьте ответы на типичные вопросы
            3. Практикуйтесь в решении алгоритмических задач
            4. Подготовьте вопросы для интервьюера
            5. Изучите стек технологий компании
            """,
            'source': 'career_guide',
            'title': 'Подготовка к собеседованию разработчика',
            'category': 'interview_preparation'
        },
        {
            'content': """
            Эффективное резюме должно содержать:
            - Четкую контактную информацию
            - Краткое профессиональное резюме
            - Опыт работы с конкретными достижениями
            - Образование и сертификации
            - Технические навыки
            - Проекты и портфолио
            """,
            'source': 'resume_guide',
            'title': 'Структура эффективного резюме',
            'category': 'resume_writing'
        },
        {
            'content': """
            Карьерный рост в IT:
            - Junior Developer (0-2 года опыта)
            - Middle Developer (2-5 лет опыта)
            - Senior Developer (5+ лет опыта)
            - Tech Lead / Team Lead
            - Architect / Principal Developer
            """,
            'source': 'career_path',
            'title': 'Карьерная лестница в IT',
            'category': 'career_development'
        },
        {
            'content': """
            Популярные технологии 2025:
            - Python для ML/AI и веб-разработки
            - JavaScript/TypeScript для фронтенда
            - React, Vue, Angular для UI
            - Node.js, Django, FastAPI для бэкенда
            - Docker, Kubernetes для DevOps
            - AWS, Azure, GCP для облачных решений
            """,
            'source': 'tech_trends',
            'title': 'Актуальные технологии 2025',
            'category': 'technology'
        },
        {
            'content': """
            Soft skills для разработчиков:
            - Коммуникация и работа в команде
            - Решение проблем и критическое мышление
            - Адаптивность и обучение
            - Тайм-менеджмент
            - Лидерство и менторинг
            """,
            'source': 'soft_skills',
            'title': 'Soft skills для IT-специалистов',
            'category': 'personal_development'
        }
    ]
    
    # Добавляем только если коллекция пустая
    if rag_indexer.get_collection_stats()['total_documents'] == 0:
        rag_indexer.add_documents(sample_documents)
        print("Sample RAG data initialized")
