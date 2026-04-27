from typing import Optional, List, Tuple
import tiktoken
import time

from openai import OpenAI

from app.config import Settings
from app.monitoring import record_llm_call
from app.prompts import personal_prompt_manager


def _estimate_tokens(text: str) -> int:
    """Примерная оценка токенов для текста (GPT-4 примерно 4 символа на токен)"""
    return len(text) // 4


def _truncate_messages(messages: List[dict], max_tokens: int = 6000) -> List[dict]:
    """Усекает сообщения, начиная с истории, затем контекст"""
    total_tokens = sum(_estimate_tokens(msg.get("content", "")) for msg in messages)
    if total_tokens <= max_tokens:
        return messages
    
    # Начинаем с system message
    result = [messages[0]]  # system
    current_tokens = _estimate_tokens(messages[0].get("content", ""))
    
    # Добавляем сообщения с конца (новые), пока не превысим лимит
    for msg in reversed(messages[1:]):
        msg_tokens = _estimate_tokens(msg.get("content", ""))
        if current_tokens + msg_tokens <= max_tokens:
            result.insert(1, msg)  # вставляем после system
            current_tokens += msg_tokens
        else:
            break
    
    return result


def analyze_resume(text: str, target_role: Optional[str], history: Optional[List[Tuple[str, str]]] = None, timeout_seconds: float = 60.0, user_id: Optional[int] = None) -> str:
    settings = Settings()
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY)
    
    # Получаем персонализированный промпт
    if user_id:
        system = personal_prompt_manager.get_prompt(user_id, "RESUME_ANALYSIS")
    else:
        system = "Ты карьерный консультант. Дай конкретные рекомендации по резюме, коротко и по делу."
    
    if target_role:
        system += f" Целевая роль: {target_role}."
    messages = [{"role": "system", "content": system}]
    # Вставляем последние N сообщений истории (user/assistant) при наличии
    if history:
        for role, content in history[-10:]:
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
    # Текущее задание на анализ резюме
    messages.append({"role": "user", "content": f"Текст резюме:\n{text}"})
    
    # Усекаем сообщения по токенам
    messages = _truncate_messages(messages, max_tokens=6000)
    
    # Подсчитываем токены
    tokens_in = sum(_estimate_tokens(msg.get("content", "")) for msg in messages)
    
    start_time = time.time()
    try:
        response = client.chat.completions.create(
            model=settings.MODEL,
            messages=messages,
            temperature=0.3,
            timeout=timeout_seconds,
        )
        latency_ms = (time.time() - start_time) * 1000
        tokens_out = _estimate_tokens(response.choices[0].message.content or "")
        
        # Записываем успешный вызов
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            status="success"
        )
        
        return response.choices[0].message.content or "Не удалось сгенерировать анализ."
    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        
        # Записываем неуспешный вызов
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=0,
            latency_ms=latency_ms,
            status="error",
            error=str(e)
        )
        
        return "Не удалось сгенерировать анализ из-за ошибки или таймаута. Попробуйте ещё раз позже."


def answer_career_question(question: str, context_documents: List[dict], history: Optional[List[Tuple[str, str]]] = None, timeout_seconds: float = 60.0, user_id: Optional[int] = None) -> str:
    """Отвечает на вопросы по карьере с использованием RAG контекста"""
    settings = Settings()
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY)
    
    # Получаем персонализированный промпт
    if user_id:
        system = personal_prompt_manager.get_prompt(user_id, "CAREER_QUESTION")
    else:
        system = """Ты опытный карьерный консультант. Отвечай на вопросы пользователей о карьере, 
используя предоставленный контекст и свои знания. Давай практичные, конкретные советы.
Если в контексте нет релевантной информации, используй общие знания о карьере в IT."""
    
    # Формируем контекст из найденных документов
    context_text = ""
    if context_documents:
        context_text = "Релевантная информация:\n\n"
        for i, doc in enumerate(context_documents, 1):
            context_text += f"Источник {i} ({doc.get('metadata', {}).get('title', 'Без названия')}):\n"
            context_text += f"{doc.get('content', '')}\n\n"
    
    messages = [{"role": "system", "content": system}]
    
    # Добавляем историю диалога
    if history:
        for role, content in history[-5:]:  # последние 5 сообщений
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
    
    # Добавляем контекст и вопрос
    if context_text:
        messages.append({"role": "user", "content": f"{context_text}\n\nВопрос пользователя: {question}"})
    else:
        messages.append({"role": "user", "content": question})
    
    # Усекаем сообщения по токенам
    messages = _truncate_messages(messages, max_tokens=6000)
    
    # Подсчитываем токены
    tokens_in = sum(_estimate_tokens(msg.get("content", "")) for msg in messages)
    
    start_time = time.time()
    try:
        response = client.chat.completions.create(
            model=settings.MODEL,
            messages=messages,
            temperature=0.4,
            timeout=timeout_seconds,
        )
        latency_ms = (time.time() - start_time) * 1000
        tokens_out = _estimate_tokens(response.choices[0].message.content or "")
        
        # Записываем успешный вызов
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            status="success"
        )
        
        return response.choices[0].message.content or "Не удалось сгенерировать ответ."
    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        
        # Записываем неуспешный вызов
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=0,
            latency_ms=latency_ms,
            status="error",
            error=str(e)
        )
        
        return "Не удалось сгенерировать ответ из-за ошибки или таймаута. Попробуйте ещё раз позже."


def generate_interview_question(role: str, question_type: str, question_number: int, history: Optional[List[Tuple[str, str]]] = None, user_id: Optional[int] = None) -> str:
    """Генерирует вопрос для mock-интервью"""
    import logging
    logger = logging.getLogger(__name__)
    
    # Fallback-вопросы для разных ролей
    fallback_questions = {}
    
    # Python Developer
    fallback_questions["Python Developer"] = {
        "поведенческий": [
            "Расскажите о самом сложном проекте, который вы реализовали на Python. Какие были основные вызовы и как вы их решали?",
            "Опишите случай, когда вам пришлось оптимизировать производительность Python-приложения. Какой подход вы использовали?",
            "Расскажите о ситуации, когда вы работали с legacy кодом на Python. Как вы подходили к его рефакторингу?",
            "Опишите случай, когда вам нужно было быстро изучить новую библиотеку или фреймворк для проекта. Как вы это делали?",
            "Расскажите о проекте, где вы работали в команде разработчиков. Как вы координировали работу и решали конфликты?"
        ],
        "технический": [
            "Объясните разницу между списками и кортежами в Python. Когда и зачем использовать каждый из них?",
            "Как работает GIL в Python? Какие проблемы он создает и как их можно решить?",
            "Объясните концепцию декораторов в Python. Приведите примеры их использования.",
            "Как работает сборщик мусора в Python? Какие типы объектов он может обрабатывать?",
            "Объясните разницу между синхронным и асинхронным программированием в Python. Когда использовать asyncio?"
        ]
    }
    
    # MLOps Engineer
    fallback_questions["MLOps Engineer"] = {
        "поведенческий": [
            "Расскажите о случае, когда вам пришлось быстро развернуть ML-модель в продакшене. Какие были основные вызовы и как вы их решали?",
            "Опишите ситуацию, в которой ML-модель начала показывать неожиданные результаты в продакшене. Как вы диагностировали проблему и что предприняли?",
            "Расскажите о проекте, где вы автоматизировали весь пайплайн от обучения до деплоя ML-модели. Какие инструменты использовали и почему?",
            "Опишите случай, когда вам пришлось работать с командой Data Scientists над масштабированием ML-инфраструктуры. Как вы координировали работу?",
            "Расскажите о ситуации, когда вам нужно было обеспечить безопасность ML-системы. Какие меры вы предприняли?"
        ],
        "технический": [
            "Как бы вы организовали CI/CD пайплайн для ML-моделей? Какие этапы включили бы и почему?",
            "Объясните, как работает мониторинг дрифта данных в ML-системах. Какие метрики вы бы отслеживали?",
            "Как бы вы организовали версионирование моделей и данных? Какие инструменты использовали бы?",
            "Опишите архитектуру системы для A/B тестирования ML-моделей в продакшене.",
            "Как бы вы оптимизировали производительность ML-модели в продакшене? Какие техники использовали бы?"
        ]
    }
    
    # Frontend Developer
    fallback_questions["Frontend Developer"] = {
        "поведенческий": [
            "Расскажите о проекте, где вам пришлось оптимизировать производительность веб-приложения. Какие проблемы вы обнаружили и как их решали?",
            "Опишите случай, когда вы работали с дизайнером над сложным UI компонентом. Как вы находили компромиссы?",
            "Расскажите о ситуации, когда вам нужно было быстро изучить новый фреймворк для проекта. Как вы подходили к изучению?",
            "Опишите случай, когда пользователи жаловались на баги в интерфейсе. Как вы диагностировали и исправляли проблемы?",
            "Расскажите о проекте, где вы работали над доступностью (accessibility). Какие принципы вы применяли?"
        ],
        "технический": [
            "Объясните разницу между React и Vue.js. Когда бы вы выбрали каждый из них?",
            "Как работает Virtual DOM в React? Какие преимущества и недостатки у этого подхода?",
            "Объясните концепцию состояния в React. Как управлять состоянием в больших приложениях?",
            "Как работает CSS Grid? Приведите примеры сложных макетов.",
            "Объясните принципы адаптивного дизайна. Как вы тестируете адаптивность?"
        ]
    }
    
    # AIDD Specialist
    fallback_questions["AIDD Specialist"] = {
        "поведенческий": [
            "Расскажите о проекте, где вы работали с AI/ML системами. Какие были основные вызовы и как вы их решали?",
            "Опишите случай, когда вам пришлось объяснить сложную AI-систему не техническим заказчикам. Как вы подходили к этому?",
            "Расскажите о ситуации, когда AI-модель показывала неожиданные результаты. Как вы диагностировали проблему?",
            "Опишите проект, где вы интегрировали AI-решения в существующую систему. Какие сложности возникли?",
            "Расскажите о случае, когда вам нужно было быстро изучить новую AI-технологию для проекта. Как вы подходили к изучению?"
        ],
        "технический": [
            "Объясните разницу между supervised и unsupervised learning. Когда использовать каждый подход?",
            "Как работает нейронная сеть? Объясните основные компоненты и принципы работы.",
            "Что такое overfitting в машинном обучении? Как его можно предотвратить?",
            "Объясните концепцию feature engineering. Какие методы вы знаете?",
            "Как бы вы оценили качество AI-модели? Какие метрики использовали бы?"
        ]
    }
    
    # Backend Developer
    fallback_questions["Backend Developer"] = {
        "поведенческий": [
            "Расскажите о случае, когда вам пришлось масштабировать API, который не справлялся с нагрузкой. Какой подход вы использовали?",
            "Опишите ситуацию, когда в продакшене произошел сбой базы данных. Как вы диагностировали и исправляли проблему?",
            "Расскажите о проекте, где вы проектировали микросервисную архитектуру. Какие решения принимали?",
            "Опишите случай, когда вам нужно было обеспечить безопасность API. Какие меры вы предприняли?",
            "Расскажите о ситуации, когда вы работали с legacy системой. Как вы подходили к её модернизации?"
        ],
        "технический": [
            "Объясните разницу между REST и GraphQL. Когда использовать каждый подход?",
            "Как работает кэширование в веб-приложениях? Какие стратегии кэширования вы знаете?",
            "Объясните принципы ACID в базах данных. Как обеспечить консистентность данных?",
            "Как работает аутентификация и авторизация в веб-приложениях?",
            "Объясните концепцию контейнеризации. Какие преимущества у Docker?"
        ]
    }
    
    # Проверяем, есть ли fallback-вопросы для данной роли
    if role in fallback_questions and question_type in fallback_questions[role]:
        questions = fallback_questions[role][question_type]
        if 1 <= question_number <= len(questions):
            logger.info(f"Используем fallback-вопрос {question_number} для {role}")
            return questions[question_number - 1]
    
    # Если нет fallback-вопросов, пытаемся сгенерировать через LLM
    settings = Settings()
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY)
    
    # Получаем персонализированный промпт
    if user_id:
        system = personal_prompt_manager.get_prompt(user_id, "INTERVIEW_QUESTION", role=role, question_type=question_type, question_number=question_number)
    else:
        system = f"""Ты опытный интервьюер для позиции {role}. 
Сгенерируй {question_type} вопрос номер {question_number} из 10.
Вопрос должен быть конкретным и релевантным для данной роли.

ВАЖНО: Отвечай ТОЛЬКО текстом вопроса, без дополнительных комментариев, без "Да, понимаю" или других фраз. 
Просто сгенерируй вопрос и остановись."""
    
    messages = [{"role": "system", "content": system}]
    if history:
        for role_msg, content in history[-5:]:  # последние 5 сообщений для контекста
            if role_msg in ("user", "assistant") and content:
                messages.append({"role": role_msg, "content": content})
    
    messages = _truncate_messages(messages, max_tokens=4000)
    
    logger.info(f"Генерируем {question_type} вопрос {question_number} для {role}")
    
    # Подсчитываем токены
    tokens_in = sum(_estimate_tokens(msg.get("content", "")) for msg in messages)
    
    start_time = time.time()
    try:
        response = client.chat.completions.create(
            model=settings.MODEL,
            messages=messages,
            temperature=0.7,
            timeout=30.0,
        )
        
        latency_ms = (time.time() - start_time) * 1000
        tokens_out = _estimate_tokens(response.choices[0].message.content or "")
        
        # Записываем успешный вызов
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            status="success"
        )
        
        question = response.choices[0].message.content or f"Вопрос {question_number} для {role}"
        
        # Проверяем, что это действительно вопрос, а не "Да, понимаю" или шаблонный ответ
        if (question.strip().lower().startswith(("да, понимаю", "да понимаю", "понимаю")) or 
            f"вопрос {question_number} для" in question.lower()):
            logger.warning(f"LLM вернул неправильный ответ: {question}")
            # Используем fallback-вопрос или генерируем простой вопрос
            if role in fallback_questions and question_type in fallback_questions[role]:
                questions = fallback_questions[role][question_type]
                if 1 <= question_number <= len(questions):
                    return questions[question_number - 1]
            
            # Если нет fallback-вопросов, возвращаем простой вопрос
            if question_type == "поведенческий":
                return f"Расскажите о вашем опыте работы с {role.lower()}. Какие проекты были самыми интересными?"
            else:
                return f"Какие технологии и инструменты вы используете в работе {role.lower()}?"
        
        logger.info(f"Сгенерирован вопрос: {question[:50]}...")
        return question
        
    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=0,
            latency_ms=latency_ms,
            status="error",
            error=str(e)
        )
        
        logger.error(f"Ошибка генерации вопроса: {e}")
        
        # Используем fallback-вопрос
        if role in fallback_questions and question_type in fallback_questions[role]:
            questions = fallback_questions[role][question_type]
            if 1 <= question_number <= len(questions):
                return questions[question_number - 1]
        
        # Если нет fallback-вопросов, возвращаем простой вопрос
        if question_type == "поведенческий":
            return f"Расскажите о вашем опыте работы с {role.lower()}. Какие проекты были самыми интересными?"
        else:
            return f"Какие технологии и инструменты вы используете в работе {role.lower()}?"


def evaluate_interview_answer(role: str, question: str, answer: str, question_type: str, user_id: Optional[int] = None) -> str:
    """Оценивает ответ на вопрос интервью"""
    settings = Settings()
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY)
    
    # Получаем персонализированный промпт
    if user_id:
        system = personal_prompt_manager.get_prompt(user_id, "INTERVIEW_EVALUATION", role=role)
    else:
        system = f"""Ты опытный интервьюер для позиции {role}.
Оцени ответ кандидата на вопрос и дай краткую обратную связь (2-3 предложения).
Оценка должна быть конструктивной и полезной для развития кандидата."""
    
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Вопрос ({question_type}): {question}\n\nОтвет кандидата: {answer}"}
    ]
    
    # Подсчитываем токены
    tokens_in = sum(_estimate_tokens(msg.get("content", "")) for msg in messages)
    
    start_time = time.time()
    try:
        response = client.chat.completions.create(
            model=settings.MODEL,
            messages=messages,
            temperature=0.3,
            timeout=30.0,
        )
        latency_ms = (time.time() - start_time) * 1000
        tokens_out = _estimate_tokens(response.choices[0].message.content or "")
        
        # Записываем успешный вызов
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            status="success"
        )
        
        return response.choices[0].message.content or "Спасибо за ответ. Переходим к следующему вопросу."
    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        
        # Записываем неуспешный вызов
        record_llm_call(
            model=settings.MODEL,
            tokens_in=tokens_in,
            tokens_out=0,
            latency_ms=latency_ms,
            status="error",
            error=str(e)
        )
        
        return "Спасибо за ответ. Переходим к следующему вопросу."


def generate_interview_report(role: str, questions_answers: List[Tuple[str, str, str, str]], timeout_seconds: float = 60.0, user_id: Optional[int] = None) -> str:
    """Генерирует итоговый отчёт по интервью"""
    settings = Settings()
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY)
    
    # Получаем персонализированный промпт
    if user_id:
        system = personal_prompt_manager.get_prompt(user_id, "INTERVIEW_REPORT", role=role)
    else:
        system = f"""Ты опытный HR-специалист. Создай итоговый отчёт по mock-интервью для позиции {role}.
Отчёт должен включать:
1. Общую оценку кандидата
2. Сильные стороны
3. Области для развития
4. Конкретные рекомендации
5. Общий балл (1-10)

Отвечай простым текстом без markdown форматирования, используй обычные цифры и точки для списков."""
    
    qa_text = "\n\n".join([
        f"**Вопрос {i+1} ({qa[2]})**: {qa[0]}\n**Ответ**: {qa[1]}\n**Оценка**: {qa[3]}"
        for i, qa in enumerate(questions_answers)
    ])
    
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Результаты интервью для позиции {role}:\n\n{qa_text}"}
    ]
    
    messages = _truncate_messages(messages, max_tokens=6000)
    
    try:
        response = client.chat.completions.create(
            model=settings.MODEL,
            messages=messages,
            temperature=0.3,
            timeout=timeout_seconds,
        )
        return response.choices[0].message.content or "Не удалось сгенерировать отчёт."
    except Exception:
        return "Не удалось сгенерировать отчёт из-за ошибки."


def generate_answer_example(role: str, question: str, user_id: int, session_id: int) -> str:
    """Генерирует пример правильного ответа на вопрос интервью"""
    settings = Settings()
    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=settings.OPENROUTER_API_KEY)
    
    system = f"""Ты опытный кандидат на позицию {role}.
Сгенерируй пример правильного и профессионального ответа на вопрос интервью.
Ответ должен быть:
- Конкретным и по делу
- Показывать твои навыки и опыт
- Структурированным и понятным
- Соответствующим уровню позиции

Отвечай только текстом ответа, без дополнительных комментариев."""
    
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Вопрос интервьюера: {question}"}
    ]
    
    try:
        response = client.chat.completions.create(
            model=settings.MODEL,
            messages=messages,
            temperature=0.5,
            timeout=30.0,
        )
        return response.choices[0].message.content or "Пример ответа не удалось сгенерировать."
    except Exception:
        return "Пример ответа не удалось сгенерировать из-за ошибки."


