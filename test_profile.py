#!/usr/bin/env python3
"""
Тест для проверки функции профиля
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_profile():
    """Тест функции профиля"""
    print("🧪 Тестируем функцию профиля...")
    
    try:
        from app.storage.repo import get_user_info, get_user_reports
        print("✅ Модули импортированы успешно")
        
        # Тестируем получение информации о пользователе
        test_user_id = 123456
        user_info = get_user_info(test_user_id)
        print(f"📊 Информация о пользователе: {user_info}")
        
        # Проверяем наличие всех ключей
        required_keys = ['name', 'target_role', 'locale', 'created_at']
        for key in required_keys:
            if key in user_info:
                print(f"✅ Ключ {key}: {user_info[key]}")
            else:
                print(f"❌ Отсутствует ключ {key}")
        
        # Тестируем получение отчетов
        reports = get_user_reports(test_user_id, limit=5)
        print(f"📄 Отчеты пользователя: {len(reports)} штук")
        
        for i, report in enumerate(reports, 1):
            print(f"📄 Отчет {i}: {report['report_type']} от {report['created_at']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_profile()
    if success:
        print("\n🎉 Тест прошел успешно!")
    else:
        print("\n💥 Тест провалился!")
        sys.exit(1)
