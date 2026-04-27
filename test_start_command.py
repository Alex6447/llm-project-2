#!/usr/bin/env python3
"""
Тест для проверки команды /start
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_start_command():
    """Тест команды /start"""
    print("🧪 Тестируем команду /start...")
    
    try:
        # Импортируем необходимые модули
        from app.bot.handlers import cmd_start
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
        
        # Проверяем, что функция get_main_keyboard существует
        try:
            from app.bot.handlers import get_main_keyboard
            print("✅ Функция get_main_keyboard найдена")
        except ImportError:
            print("❌ Функция get_main_keyboard НЕ НАЙДЕНА - это и есть проблема!")
            return False
        
        # Вызываем команду /start
        import asyncio
        asyncio.run(cmd_start(mock_message))
        
        # Проверяем, что answer был вызван
        if mock_message.answer.called:
            print("✅ Команда /start выполнилась без ошибок")
            return True
        else:
            print("❌ Команда /start не вызвала answer")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        return False

if __name__ == "__main__":
    success = test_start_command()
    if success:
        print("🎉 Тест прошел успешно!")
    else:
        print("💥 Тест провалился!")
        sys.exit(1)
