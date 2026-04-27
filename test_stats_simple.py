#!/usr/bin/env python3
"""
Простой тест для проверки функции статистики
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_stats_simple():
    """Простой тест функции статистики"""
    print("🧪 Простой тест функции статистики...")
    
    try:
        from app.monitoring import get_llm_stats
        print("✅ Импорт get_llm_stats успешен")
        
        # Получаем статистику
        stats = get_llm_stats()
        print(f"✅ Статистика получена: {stats}")
        
        # Проверяем наличие всех ключей
        required_keys = [
            'total_calls', 'successful_calls', 'error_calls', 'timeout_calls',
            'success_rate', 'error_rate', 'avg_latency_ms', 'avg_tokens_in', 
            'avg_tokens_out', 'window_minutes', 'window_start', 'window_end'
        ]
        
        for key in required_keys:
            if key in stats:
                print(f"✅ Ключ {key}: {stats[key]}")
            else:
                print(f"❌ Отсутствует ключ {key}")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_stats_simple()
    if success:
        print("\n🎉 Тест прошел успешно!")
    else:
        print("\n💥 Тест провалился!")
        sys.exit(1)
