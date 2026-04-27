#!/usr/bin/env python3
"""
Отладочный скрипт для проверки STT функциональности
"""

import sys
import os
import tempfile
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.stt.client import stt_client
from app.stt.models import STTConfig

def test_stt_with_temp_file():
    """Тестирует STT с созданием временного файла"""
    print("🧪 Тестирование STT с временным файлом...")
    
    # Создаем тестовый аудио файл (просто текстовый файл для теста)
    temp_file_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as temp_file:
            temp_file.write(b"test audio data")
            temp_file_path = temp_file.name
            print(f"✅ Создан временный файл: {temp_file_path}")
            print(f"   Файл существует: {os.path.exists(temp_file_path)}")
            print(f"   Размер файла: {os.path.getsize(temp_file_path)} байт")
        
        # Проверяем, что файл существует после создания
        if os.path.exists(temp_file_path):
            print("✅ Файл существует после создания")
            
            # Пытаемся транскрибировать
            print("🎤 Начинаем транскрипцию...")
            result = stt_client.transcribe_audio_file(temp_file_path)
            
            print(f"📊 Результат транскрипции:")
            print(f"   Успех: {result.is_success()}")
            print(f"   Текст: '{result.text}'")
            print(f"   Ошибка: {result.error}")
            print(f"   Время обработки: {result.processing_time_ms:.0f}мс")
            
        else:
            print("❌ Файл не существует после создания!")
            
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Удаляем временный файл
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                print(f"🗑️ Временный файл удален: {temp_file_path}")
            except Exception as e:
                print(f"⚠️ Не удалось удалить временный файл: {e}")

def test_stt_with_bytes():
    """Тестирует STT с байтами"""
    print("\n🧪 Тестирование STT с байтами...")
    
    try:
        # Создаем тестовые байты
        test_bytes = b"test audio data for bytes test"
        print(f"✅ Созданы тестовые байты: {len(test_bytes)} байт")
        
        # Транскрибируем байты
        print("🎤 Начинаем транскрипцию байтов...")
        result = stt_client.transcribe_audio_bytes(test_bytes, ".ogg")
        
        print(f"📊 Результат транскрипции байтов:")
        print(f"   Успех: {result.is_success()}")
        print(f"   Текст: '{result.text}'")
        print(f"   Ошибка: {result.error}")
        print(f"   Время обработки: {result.processing_time_ms:.0f}мс")
        
    except Exception as e:
        print(f"❌ Ошибка в тесте байтов: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🔍 Отладка STT функциональности")
    print("=" * 50)
    
    # Проверяем инициализацию
    try:
        print("✅ STT клиент инициализирован")
        print(f"   Модель: {stt_client.config.model_name}")
        print(f"   Поддерживаемые форматы: {stt_client.get_supported_formats()}")
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        sys.exit(1)
    
    # Тестируем с временным файлом
    test_stt_with_temp_file()
    
    # Тестируем с байтами
    test_stt_with_bytes()
    
    print("\n🎉 Отладка завершена!")
