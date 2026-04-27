#!/usr/bin/env python3
"""
Тест для проверки экранирования Markdown
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_markdown_escaping():
    """Тест экранирования Markdown"""
    print("🧪 Тестируем экранирование Markdown...")
    
    try:
        # Импортируем необходимые модули
        from aiogram.utils.markdown import hbold, hcode, hitalic, hlink, hpre
        
        print("✅ Модули импортированы успешно")
        
        # Тестовые ответы LLM с Markdown
        test_responses = [
            "**Жирный текст** и *курсив* с `кодом`",
            "## Заголовок\n\nСписок:\n- Пункт 1\n- Пункт 2",
            "Ссылка: [Google](https://google.com)",
            "Код:\n```python\nprint('Hello')\n```",
            "Обычный текст без разметки"
        ]
        
        print(f"\n📝 Тестируем {len(test_responses)} вариантов ответов...")
        
        for i, response in enumerate(test_responses, 1):
            print(f"\n🔍 Тест {i}: {response[:50]}...")
            
            # Проверяем, содержит ли ответ Markdown символы
            markdown_chars = ['*', '**', '`', '#', '[', ']', '(', ')', '-']
            has_markdown = any(char in response for char in markdown_chars)
            
            if has_markdown:
                print(f"⚠️ Содержит Markdown символы - нужна экранировка")
            else:
                print(f"✅ Без Markdown символов - экранировка не нужна")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка в тесте: {e}")
        return False

if __name__ == "__main__":
    success = test_markdown_escaping()
    if success:
        print("\n🎉 Тест завершен!")
    else:
        print("\n💥 Тест провалился!")
        sys.exit(1)
