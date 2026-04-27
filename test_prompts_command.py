#!/usr/bin/env python3
"""
Тест для проверки команды prompts
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_prompts_command():
    """Тест команды prompts"""
    print("🧪 Тестируем команду prompts...")
    
    try:
        # Импортируем необходимые модули
        from app.prompts import personal_prompt_manager
        from app.storage.repo import get_user_prompts
        print("✅ Модули импортированы успешно")
        
        # Тестовый пользователь
        test_user_id = 123456
        
        # Тест 1: Проверяем personal_prompt_manager
        print("\n📝 Тест 1: Проверка personal_prompt_manager")
        try:
            prompts = personal_prompt_manager.get_user_prompts(test_user_id)
            print(f"✅ get_user_prompts работает: получено {len(prompts)} промптов")
            for name, content in prompts.items():
                print(f"📄 {name}: {len(content)} символов")
        except Exception as e:
            print(f"❌ Ошибка в get_user_prompts: {e}")
            return False
        
        # Тест 2: Проверяем прямое обращение к БД
        print("\n📝 Тест 2: Проверка прямого обращения к БД")
        try:
            db_prompts = get_user_prompts(test_user_id)
            print(f"✅ Прямое обращение к БД работает: получено {len(db_prompts)} промптов")
        except Exception as e:
            print(f"❌ Ошибка в прямом обращении к БД: {e}")
            return False
        
        # Тест 3: Проверяем создание промпта
        print("\n📝 Тест 3: Проверка создания промпта")
        try:
            success = personal_prompt_manager.save_prompt(test_user_id, "TEST_PROMPT", "Тестовый промпт")
            if success:
                print("✅ Создание промпта работает")
            else:
                print("❌ Создание промпта не удалось")
                return False
        except Exception as e:
            print(f"❌ Ошибка при создании промпта: {e}")
            return False
        
        # Тест 4: Проверяем получение промпта
        print("\n📝 Тест 4: Проверка получения промпта")
        try:
            prompt = personal_prompt_manager.get_prompt(test_user_id, "TEST_PROMPT")
            print(f"✅ Получение промпта работает: {prompt}")
        except Exception as e:
            print(f"❌ Ошибка при получении промпта: {e}")
            return False
        
        # Тест 5: Проверяем удаление промпта
        print("\n📝 Тест 5: Проверка удаления промпта")
        try:
            deleted = personal_prompt_manager.delete_prompt(test_user_id, "TEST_PROMPT")
            if deleted:
                print("✅ Удаление промпта работает")
            else:
                print("❌ Удаление промпта не удалось")
        except Exception as e:
            print(f"❌ Ошибка при удалении промпта: {e}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_prompts_command()
    if success:
        print("\n🎉 Тест прошел успешно!")
    else:
        print("\n💥 Тест провалился!")
        sys.exit(1)
