"""
Модуль для работы с аудио файлами в базе данных
"""

import os
import logging
from datetime import datetime
from typing import Optional, List
from pathlib import Path

from .db import get_cursor

logger = logging.getLogger(__name__)

# Директория для хранения аудио файлов
AUDIO_STORAGE_DIR = Path("./data/audio")


def ensure_audio_storage_dir():
    """Создает директорию для хранения аудио файлов"""
    AUDIO_STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def save_audio_file(
    user_id: int,
    telegram_file_id: str,
    file_path: str,
    file_size: int,
    mime_type: str = "audio/ogg"
) -> int:
    """Сохраняет информацию об аудио файле в базу данных"""
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO audio_file 
            (user_id, telegram_file_id, file_path, file_size, mime_type, status)
            VALUES (%s, %s, %s, %s, %s, 'pending')
            RETURNING id
            """,
            (user_id, telegram_file_id, file_path, file_size, mime_type)
        )
        audio_id = cur.fetchone()[0]
        logger.info(f"Сохранен аудио файл ID {audio_id} для пользователя {user_id}")
        return audio_id


def update_audio_transcription(
    audio_id: int,
    transcribed_text: str,
    duration_seconds: Optional[float] = None,
    language: Optional[str] = None,
    transcription_accuracy: Optional[float] = None,
    processing_time_ms: Optional[float] = None
) -> None:
    """Обновляет результаты транскрипции аудио файла"""
    with get_cursor() as cur:
        cur.execute(
            """
            UPDATE audio_file 
            SET transcribed_text = %s,
                duration_seconds = %s,
                language = %s,
                transcription_accuracy = %s,
                processing_time_ms = %s,
                status = 'completed',
                processed_at = now()
            WHERE id = %s
            """,
            (transcribed_text, duration_seconds, language, 
             transcription_accuracy, processing_time_ms, audio_id)
        )
        logger.info(f"Обновлена транскрипция для аудио файла ID {audio_id}")


def update_audio_error(audio_id: int, error_message: str) -> None:
    """Обновляет статус аудио файла при ошибке"""
    with get_cursor() as cur:
        cur.execute(
            """
            UPDATE audio_file 
            SET status = 'error',
                transcribed_text = %s,
                processed_at = now()
            WHERE id = %s
            """,
            (error_message, audio_id)
        )
        logger.error(f"Ошибка обработки аудио файла ID {audio_id}: {error_message}")


def get_audio_file(audio_id: int) -> Optional[dict]:
    """Получает информацию об аудио файле по ID"""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, user_id, telegram_file_id, file_path, file_size,
                   duration_seconds, mime_type, language, transcribed_text,
                   transcription_accuracy, processing_time_ms, status,
                   created_at, processed_at
            FROM audio_file 
            WHERE id = %s
            """,
            (audio_id,)
        )
        row = cur.fetchone()
        if row:
            return {
                'id': row[0],
                'user_id': row[1],
                'telegram_file_id': row[2],
                'file_path': row[3],
                'file_size': row[4],
                'duration_seconds': row[5],
                'mime_type': row[6],
                'language': row[7],
                'transcribed_text': row[8],
                'transcription_accuracy': row[9],
                'processing_time_ms': row[10],
                'status': row[11],
                'created_at': row[12],
                'processed_at': row[13]
            }
        return None


def get_user_audio_files(user_id: int, limit: int = 10) -> List[dict]:
    """Получает список аудио файлов пользователя"""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, telegram_file_id, file_path, file_size,
                   duration_seconds, mime_type, language, transcribed_text,
                   transcription_accuracy, processing_time_ms, status,
                   created_at, processed_at
            FROM audio_file 
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (user_id, limit)
        )
        rows = cur.fetchall()
        return [
            {
                'id': row[0],
                'telegram_file_id': row[1],
                'file_path': row[2],
                'file_size': row[3],
                'duration_seconds': row[4],
                'mime_type': row[5],
                'language': row[6],
                'transcribed_text': row[7],
                'transcription_accuracy': row[8],
                'processing_time_ms': row[9],
                'status': row[10],
                'created_at': row[11],
                'processed_at': row[12]
            }
            for row in rows
        ]


def get_audio_file_by_telegram_id(telegram_file_id: str) -> Optional[dict]:
    """Получает аудио файл по Telegram file_id"""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, user_id, telegram_file_id, file_path, file_size,
                   duration_seconds, mime_type, language, transcribed_text,
                   transcription_accuracy, processing_time_ms, status,
                   created_at, processed_at
            FROM audio_file 
            WHERE telegram_file_id = %s
            """,
            (telegram_file_id,)
        )
        row = cur.fetchone()
        if row:
            return {
                'id': row[0],
                'user_id': row[1],
                'telegram_file_id': row[2],
                'file_path': row[3],
                'file_size': row[4],
                'duration_seconds': row[5],
                'mime_type': row[6],
                'language': row[7],
                'transcribed_text': row[8],
                'transcription_accuracy': row[9],
                'processing_time_ms': row[10],
                'status': row[11],
                'created_at': row[12],
                'processed_at': row[13]
            }
        return None


def delete_audio_file(audio_id: int) -> bool:
    """Удаляет аудио файл из базы данных и файловой системы"""
    audio_file = get_audio_file(audio_id)
    if not audio_file:
        return False
    
    # Удаляем файл с диска
    if audio_file['file_path'] and os.path.exists(audio_file['file_path']):
        try:
            os.unlink(audio_file['file_path'])
            logger.info(f"Удален файл: {audio_file['file_path']}")
        except Exception as e:
            logger.error(f"Ошибка удаления файла {audio_file['file_path']}: {e}")
    
    # Удаляем запись из базы данных
    with get_cursor() as cur:
        cur.execute("DELETE FROM audio_file WHERE id = %s", (audio_id,))
        logger.info(f"Удалена запись аудио файла ID {audio_id}")
        return True


def get_audio_stats(user_id: Optional[int] = None) -> dict:
    """Получает статистику по аудио файлам"""
    with get_cursor() as cur:
        if user_id:
            cur.execute(
                """
                SELECT 
                    COUNT(*) as total_files,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'error' THEN 1 END) as errors,
                    COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending,
                    AVG(duration_seconds) as avg_duration,
                    AVG(processing_time_ms) as avg_processing_time,
                    AVG(transcription_accuracy) as avg_accuracy
                FROM audio_file 
                WHERE user_id = %s
                """,
                (user_id,)
            )
        else:
            cur.execute(
                """
                SELECT 
                    COUNT(*) as total_files,
                    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                    COUNT(CASE WHEN status = 'error' THEN 1 END) as errors,
                    COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending,
                    AVG(duration_seconds) as avg_duration,
                    AVG(processing_time_ms) as avg_processing_time,
                    AVG(transcription_accuracy) as avg_accuracy
                FROM audio_file
                """
            )
        
        row = cur.fetchone()
        return {
            'total_files': row[0] or 0,
            'completed': row[1] or 0,
            'errors': row[2] or 0,
            'pending': row[3] or 0,
            'avg_duration': float(row[4]) if row[4] else 0.0,
            'avg_processing_time': float(row[5]) if row[5] else 0.0,
            'avg_accuracy': float(row[6]) if row[6] else 0.0
        }
