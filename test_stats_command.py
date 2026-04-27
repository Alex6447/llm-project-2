#!/usr/bin/env python3
"""
Тест для проверки команды статистики
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_stats_command():
    """Тест команды статистики"""
    print("🧪 Тестируем команду статистики...")
    
    try:
        from app.bot.handlers import cmd_stats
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
        
        # Добавляем тестовые данные в статистику
        from app.monitoring import record_llm_call
        record_llm_call(
            model="test-model",
            tokens_in=100,
            tokens_out=50,
            latency_ms=500.0,
            status="success",
            user_id=123,
            session_id=1
        )
        
        print("✅ Тестовые данные добавлены")
        
        # Вызываем команду статистики
        import asyncio
        asyncio.run(cmd_stats(mock_message))
        
        if mock_message.answer.called:
            call_args = mock_message.answer.call_args[0][0]
            print(f"✅ Команда выполнилась, ответ: {call_args[:100]}...")
            
            if "Ошибка при загрузке статистики" in call_args:
                print("❌ Получена ошибка загрузки статистики")
                return False
            elif "Статистика LLM" in call_args:
                print("✅ Статистика загружена успешно")
                return True
            else:
                print(f"⚠️ Неожиданный ответ: {call_args}")
                return False
        else:
            print("❌ Команда не вызвала answer")
            return False
        
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_stats_command()
    if success:
        print("\n🎉 Тест прошел успешно!")
    else:
        print("\n💥 Тест провалился!")
        sys.exit(1)
