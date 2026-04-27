import re
from typing import Dict, Optional
from pathlib import Path

from app.storage.repo import get_user_prompt, save_user_prompt, get_user_prompts, delete_user_prompt


class PromptManager:
    """Менеджер системных промптов"""
    
    def __init__(self, prompts_file: str = "prompts.txt"):
        self.prompts_file = Path(prompts_file)
        self.prompts: Dict[str, str] = {}
        self.load_prompts()
    
    def load_prompts(self) -> None:
        """Загружает промпты из файла"""
        try:
            if not self.prompts_file.exists():
                self._create_default_prompts()
            
            content = self.prompts_file.read_text(encoding='utf-8')
            self._parse_prompts(content)
        except Exception as e:
            print(f"Ошибка загрузки промптов: {e}")
            self._create_default_prompts()
    
    def _create_default_prompts(self) -> None:
        """Создает файл с промптами по умолчанию"""
        default_content = """# Системные промпты AI-карьерного консультанта
# Формат: [ИМЯ_ПРОМПТА]
# Содержание промпта
# ---

[RESUME_ANALYSIS]
Ты карьерный консультант. Дай конкретные рекомендации по резюме, коротко и по делу.
Отвечай простым текстом без markdown форматирования.

[CAREER_QUESTION]
Ты опытный карьерный консультант. Отвечай на вопросы пользователей о карьере, 
используя предоставленный контекст и свои знания. Давай практичные, конкретные советы.
Если в контексте нет релевантной информации, используй общие знания о карьере в IT.
Отвечай простым текстом без markdown форматирования, звездочек и других служебных символов.

[INTERVIEW_QUESTION]
Ты опытный интервьюер для позиции {role}. 
Сгенерируй {question_type} вопрос номер {question_number} из 10.
Вопрос должен быть конкретным и релевантным для данной роли.
Отвечай только текстом вопроса, без дополнительных комментариев, без "Да, понимаю" или других фраз.

[INTERVIEW_EVALUATION]
Ты опытный интервьюер для позиции {role}.
Оцени ответ кандидата на вопрос и дай краткую обратную связь (2-3 предложения).
Оценка должна быть конструктивной и полезной для развития кандидата.
Отвечай простым текстом без markdown форматирования.

[INTERVIEW_REPORT]
Ты опытный HR-специалист. Создай итоговый отчёт по mock-интервью для позиции {role}.
Отчёт должен включать:
1. Общую оценку кандидата
2. Сильные стороны
3. Области для развития
4. Конкретные рекомендации
5. Общий балл (1-10)

Отвечай простым текстом без markdown форматирования, используй обычные цифры и точки для списков.
"""
        self.prompts_file.write_text(default_content, encoding='utf-8')
        self._parse_prompts(default_content)
    
    def _parse_prompts(self, content: str) -> None:
        """Парсит промпты из текста"""
        self.prompts.clear()
        
        # Ищем все блоки промптов
        pattern = r'\[([^\]]+)\]\s*\n(.*?)(?=\n\[|\n*$)'
        matches = re.findall(pattern, content, re.DOTALL)
        
        for name, prompt in matches:
            name = name.strip()
            prompt = prompt.strip()
            if name and prompt:
                self.prompts[name] = prompt
    
    def get_prompt(self, name: str, **kwargs) -> str:
        """Получает промпт по имени с подстановкой параметров"""
        if name not in self.prompts:
            return f"Промпт '{name}' не найден"
        
        prompt = self.prompts[name]
        try:
            return prompt.format(**kwargs)
        except KeyError as e:
            return f"Ошибка в промпте '{name}': отсутствует параметр {e}"
    
    def list_prompts(self) -> Dict[str, str]:
        """Возвращает список всех промптов"""
        return self.prompts.copy()
    
    def update_prompt(self, name: str, new_content: str) -> bool:
        """Обновляет промпт"""
        try:
            # Загружаем текущее содержимое
            content = self.prompts_file.read_text(encoding='utf-8')
            
            # Ищем и заменяем промпт
            pattern = rf'(\[{re.escape(name)}\])[^\n]*\n(.*?)(?=\n\[|\n*$)'
            replacement = f'[{name}]\n{new_content}'
            
            if re.search(pattern, content, re.DOTALL):
                new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)
                self.prompts_file.write_text(new_content, encoding='utf-8')
                self._parse_prompts(new_content)
                return True
            else:
                return False
        except Exception as e:
            print(f"Ошибка обновления промпта: {e}")
            return False
    
    def add_prompt(self, name: str, content: str) -> bool:
        """Добавляет новый промпт"""
        try:
            if name in self.prompts:
                return False  # Промпт уже существует
            
            # Добавляем в конец файла
            with open(self.prompts_file, 'a', encoding='utf-8') as f:
                f.write(f'\n[{name}]\n{content}\n')
            
            self._parse_prompts(self.prompts_file.read_text(encoding='utf-8'))
            return True
        except Exception as e:
            print(f"Ошибка добавления промпта: {e}")
            return False
    
    def delete_prompt(self, name: str) -> bool:
        """Удаляет промпт"""
        try:
            if name not in self.prompts:
                return False
            
            # Загружаем текущее содержимое
            content = self.prompts_file.read_text(encoding='utf-8')
            
            # Удаляем промпт
            pattern = rf'\n?\[{re.escape(name)}\][^\n]*\n.*?(?=\n\[|\n*$)'
            new_content = re.sub(pattern, '', content, flags=re.DOTALL)
            
            self.prompts_file.write_text(new_content, encoding='utf-8')
            self._parse_prompts(new_content)
            return True
        except Exception as e:
            print(f"Ошибка удаления промпта: {e}")
            return False
    
    def reload(self) -> bool:
        """Перезагружает промпты из файла"""
        try:
            self.load_prompts()
            return True
        except Exception as e:
            print(f"Ошибка перезагрузки промптов: {e}")
            return False


# Глобальный экземпляр менеджера промптов
prompt_manager = PromptManager()


class PersonalPromptManager:
    """Менеджер персонализированных промптов пользователей"""
    
    def __init__(self):
        self.default_prompts = {
            "RESUME_ANALYSIS": "Ты карьерный консультант. Дай конкретные рекомендации по резюме, коротко и по делу.\nОтвечай простым текстом без markdown форматирования.",
            "CAREER_QUESTION": "Ты опытный карьерный консультант. Отвечай на вопросы пользователей о карьере, используя предоставленный контекст и свои знания. Давай практичные, конкретные советы.\nЕсли в контексте нет релевантной информации, используй общие знания о карьере в IT.\nОтвечай простым текстом без markdown форматирования, звездочек и других служебных символов.",
            "INTERVIEW_QUESTION": "Ты опытный интервьюер для позиции {role}.\nСгенерируй {question_type} вопрос номер {question_number} из 10.\nВопрос должен быть конкретным и релевантным для данной роли.\n\nВАЖНО: Отвечай ТОЛЬКО текстом вопроса, без дополнительных комментариев, без \"Да, понимаю\" или других фраз.\nПросто сгенерируй вопрос и остановись.\n\nПример правильного ответа:\n\"Расскажите о самом сложном проекте, который вы реализовали. Какие были основные вызовы и как вы их решали?\"\n\nПример НЕПРАВИЛЬНОГО ответа:\n\"Да, понимаю. Вот вопрос для вас: Расскажите о проекте...\"",
            "INTERVIEW_EVALUATION": "Ты опытный интервьюер для позиции {role}.\nОцени ответ кандидата на вопрос и дай краткую обратную связь (2-3 предложения).\nОценка должна быть конструктивной и полезной для развития кандидата.\nОтвечай простым текстом без markdown форматирования.",
            "INTERVIEW_REPORT": "Ты опытный HR-специалист. Создай итоговый отчёт по mock-интервью для позиции {role}.\nОтчёт должен включать:\n1. Общую оценку кандидата\n2. Сильные стороны\n3. Области для развития\n4. Конкретные рекомендации\n5. Общий балл (1-10)\n\nОтвечай простым текстом без markdown форматирования, используй обычные цифры и точки для списков."
        }
    
    def get_prompt(self, user_id: int, prompt_name: str, **kwargs) -> str:
        """Получить промпт для пользователя (сначала пользовательский, потом эталонный)"""
        # Сначала ищем пользовательский промпт
        user_prompt = get_user_prompt(user_id, prompt_name)
        if user_prompt:
            try:
                return user_prompt.format(**kwargs)
            except KeyError as e:
                return f"Ошибка в пользовательском промпте '{prompt_name}': отсутствует параметр {e}"
        
        # Если пользовательского нет, берем эталонный
        if prompt_name in self.default_prompts:
            try:
                return self.default_prompts[prompt_name].format(**kwargs)
            except KeyError as e:
                return f"Ошибка в эталонном промпте '{prompt_name}': отсутствует параметр {e}"
        
        return f"Промпт '{prompt_name}' не найден"
    
    def save_prompt(self, user_id: int, prompt_name: str, prompt_content: str) -> bool:
        """Сохранить пользовательский промпт"""
        try:
            save_user_prompt(user_id, prompt_name, prompt_content)
            return True
        except Exception:
            return False
    
    def get_user_prompts(self, user_id: int) -> Dict[str, str]:
        """Получить все промпты пользователя (пользовательские + эталонные)"""
        user_prompts = get_user_prompts(user_id)
        result = {}
        
        # Добавляем пользовательские промпты
        for prompt in user_prompts:
            result[prompt['prompt_name']] = prompt['prompt_content']
        
        # Добавляем эталонные промпты, которых нет у пользователя
        for name, content in self.default_prompts.items():
            if name not in result:
                result[name] = content
        
        return result
    
    def delete_prompt(self, user_id: int, prompt_name: str) -> bool:
        """Удалить пользовательский промпт (вернуть к эталонному)"""
        return delete_user_prompt(user_id, prompt_name)
    
    def reset_to_default(self, user_id: int) -> bool:
        """Сбросить все пользовательские промпты к эталонным"""
        try:
            user_prompts = get_user_prompts(user_id)
            deleted_count = 0
            for prompt in user_prompts:
                if delete_user_prompt(user_id, prompt['prompt_name']):
                    deleted_count += 1
            return deleted_count > 0
        except Exception:
            return False
    
    def list_default_prompts(self) -> Dict[str, str]:
        """Получить список эталонных промптов"""
        return self.default_prompts.copy()


# Глобальный экземпляр менеджера персонализированных промптов
personal_prompt_manager = PersonalPromptManager()

