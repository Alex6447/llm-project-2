#!/usr/bin/env python3
"""
Тест для проверки обработки аудио сообщений
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_audio_processing():
    """Тест обработки аудио сообщений"""
    print("🧪 Тестируем обработку аудио сообщений...")
    
    try:
        # Импортируем необходимые модули
        from app.bot.handlers import process_general_question
        from aiogram.types import Message, User
        from unittest.mock import AsyncMock, MagicMock
        
        print("✅ Модули импортированы успешно")
        
        # Создаем мок объекты
        mock_message = MagicMock(spec=Message)
        mock_user = MagicMock(spec=User)
        mock_user.id = 123456
        mock_user.full_name = "Test User"
        mock_user.language_code = "ru"
        mock_message.from_user = mock_user
        mock_message.answer = AsyncMock()
        
        print("✅ Мок объекты созданы")
        
        # Тестируем разные тексты
        test_cases = [
            ("Раз, два, три голосовое сообщение обрабатывается", "должен обработаться как общий вопрос"),
            ("Как мне найти работу?", "должен обработаться как карьерный вопрос"),
            ("Привет, как дела?", "должен обработаться как общий вопрос"),
            ("Хочу сменить карьеру", "должен обработаться как карьерный вопрос"),
        ]
        
        for text, expected in test_cases:
            print(f"\n🔍 Тестируем: '{text}' - {expected}")
            
            # Сбрасываем мок
            mock_message.answer.reset_mock()
            
            # Вызываем функцию
            import asyncio
            asyncio.run(process_general_question(mock_message, text))
            
            # Проверяем результат
            if mock_message.answer.called:
                call_args = mock_message.answer.call_args[0][0]
                if "Извините, но я не могу прослушать" in call_args:
                    print(f"❌ Получен отказ в обработке: {call_args[:100]}...")
                else:
                    print(f"✅ Обработано успешно: {call_args[:100]}...")
            else:
                print("❌ Функция не вызвала answer")
        
        return True
            
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        return False

if __name__ == "__main__":
    success = test_audio_processing()
    if success:
        print("\n🎉 Тест завершен!")
    else:
        print("\n💥 Тест провалился!")
        sys.exit(1)
