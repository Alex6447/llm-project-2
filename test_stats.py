#!/usr/bin/env python3
"""
Тест для проверки функции статистики
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_stats():
    """Тест функции статистики"""
    print("🧪 Тестируем функцию статистики...")
    
    try:
        from app.monitoring import get_llm_stats, record_llm_call
        print("✅ Модули импортированы успешно")
        
        # Получаем статистику до добавления данных
        stats_before = get_llm_stats()
        print(f"📊 Статистика до: {stats_before['total_calls']} вызовов")
        
        # Добавляем тестовые вызовы
        print("📝 Добавляем тестовые вызовы...")
        record_llm_call(
            model="test-model",
            tokens_in=100,
            tokens_out=50,
            latency_ms=500.0,
            status="success",
            user_id=123,
            session_id=1
        )
        
        record_llm_call(
            model="test-model",
            tokens_in=200,
            tokens_out=100,
            latency_ms=800.0,
            status="error",
            error="Test error",
            user_id=123,
            session_id=1
        )
        
        # Получаем статистику после добавления данных
        stats_after = get_llm_stats()
        print(f"📊 Статистика после: {stats_after['total_calls']} вызовов")
        
        # Проверяем, что статистика изменилась
        if stats_after['total_calls'] > stats_before['total_calls']:
            print("✅ Статистика обновилась корректно")
            print(f"📈 Успешных: {stats_after['successful_calls']}")
            print(f"❌ Ошибок: {stats_after['error_calls']}")
            print(f"⏱️ Средняя задержка: {stats_after['avg_latency_ms']:.0f} мс")
            return True
        else:
            print("❌ Статистика не обновилась")
            return False
        
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        return False

if __name__ == "__main__":
    success = test_stats()
    if success:
        print("\n🎉 Тест прошел успешно!")
    else:
        print("\n💥 Тест провалился!")
        sys.exit(1)
