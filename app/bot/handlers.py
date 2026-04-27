import logging
logger = logging.getLogger(__name__)

def log_context_info(user_id: int, context: str, action: str, details: str = ""):
    """Логирует информацию о контексте пользователя"""
    logger.info(f"CONTEXT_LOG: user_id={user_id}, context={context}, action={action}, details={details}")

from aiogram import Router, types, F
from aiogram.filters import CommandStart, Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from app.resume.parser import parse_resume_file
from app.stt.client import stt_client
from app.llm.client import (
    analyze_resume,
    generate_interview_question,
    evaluate_interview_answer,
    generate_interview_report,
    answer_career_question,
    generate_answer_example,
)
from app.storage.repo import (
    ensure_user,
    save_resume,
    save_report,
    get_report_content,
    save_message,
    get_last_messages,
    create_session,
    update_session_state,
    get_session_state,
    get_active_session,
    complete_session,
    get_user_reports,
    get_user_info,
    clear_incomplete_sessions,
    get_user_prompts,
)
from app.storage.audio import (
    ensure_audio_storage_dir,
    save_audio_file,
    update_audio_transcription,
    update_audio_error,
    get_audio_file_by_telegram_id,
    get_user_audio_files,
    get_audio_stats,
)
from app.rag.index import rag_indexer
from app.monitoring import get_llm_stats
from app.prompts import prompt_manager
from app.utils.markdown import escape_markdown

# Глобальные переменные
user_states = {}  # Состояния пользователей для управления промптами
user_context = {}  # Контекст пользователей (interview, career_questions, etc.)

def clear_user_contexts():
    """Очищает все контексты пользователей при запуске бота"""
    global user_context
    user_context.clear()
    print("🧹 Контексты пользователей очищены при запуске бота")

def clear_old_sessions():
    """Очищает старые незавершенные сессии"""
    try:
        clear_incomplete_sessions()
        print("🧹 Старые сессии очищены при запуске бота")
    except Exception as e:
        print(f"⚠️ Ошибка при очистке сессий: {e}")

# Вызываем очистку при импорте модуля
clear_user_contexts()
clear_old_sessions()

router = Router()

# Предопределённые роли для интервью
INTERVIEW_ROLES = [
    "Python Developer",
    "Frontend Developer", 
    "Backend Developer",
    "DevOps Engineer",
    "Data Scientist",
    "Product Manager",
    "QA Engineer",
    "UI/UX Designer",
    "Machine Learning Engineer",
    "AI/ML Research Scientist",
    "Prompt Engineer",
    "AI Product Manager",
    "MLOps Engineer",
    "Computer Vision Engineer",
    "NLP Engineer",
    "AI Ethics Specialist",
    "RAG Engineer",
    "AIDD Specialist",
]

def get_main_keyboard():
    """Возвращает главную клавиатуру для команды /start"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📄 Анализ резюме"),
                KeyboardButton(text="📋 Mock-интервью")
            ],
            [
                KeyboardButton(text="❓ Вопросы о карьере"),
                KeyboardButton(text="📊 Мой профиль")
            ],
            [
                KeyboardButton(text="ℹ️ Помощь"),
                KeyboardButton(text="📈 Статистика")
            ],
            [
                KeyboardButton(text="📝 Промпты"),
                KeyboardButton(text="🔄 Перезагрузить промпты")
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Выберите действие или отправьте резюме"
    )


@router.message(CommandStart())
async def cmd_start(message: types.Message):
    """Обработчик команды /start"""
    # Очищаем только старые сессии, контекст сохраняем
    clear_old_sessions()
    log_context_info(message.from_user.id, user_context.get(message.from_user.id, "none"), "start_command", "команда /start выполнена")
    
    welcome_text = (
        "👋 **Добро пожаловать в AI Career Assistant!**\n\n"
        "Я помогу вам с:\n"
        "📄 Анализом и улучшением резюме\n"
        "📋 Подготовкой к собеседованиям\n"
        "❓ Ответами на вопросы о карьере\n"
        "🎯 Планированием карьерного роста\n\n"
        "🎤 **Поддерживаю голосовые сообщения!**\n"
        "Просто запишите голосовое сообщение, и я его обработаю.\n\n"
        "Выберите нужную функцию:"
    )
    
    await message.answer(
        welcome_text,
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )
    try:
        ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
        save_message(message.from_user.id, "assistant", welcome_text)
    except Exception:
        pass


@router.message(Command("audio"))
async def cmd_audio(message: types.Message) -> None:
    """Показывает историю аудио файлов пользователя"""
    ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
    
    # Получаем статистику аудио файлов
    stats = get_audio_stats(message.from_user.id)
    
    # Получаем последние аудио файлы
    audio_files = get_user_audio_files(message.from_user.id, limit=5)
    
    stats_text = f"""🎤 **Ваши аудио файлы**

📊 **Статистика:**
• Всего файлов: {stats['total_files']}
• Успешно обработано: {stats['completed']}
• Ошибки: {stats['errors']}
• В обработке: {stats['pending']}
• Средняя длительность: {stats['avg_duration']:.1f}с
• Средняя точность: {stats['avg_accuracy']:.1%}

📋 **Последние файлы:**\n"""
    
    if audio_files:
        for i, audio in enumerate(audio_files, 1):
            status_emoji = "✅" if audio['status'] == 'completed' else "❌" if audio['status'] == 'error' else "⏳"
            duration = f"{audio['duration_seconds']:.1f}с" if audio['duration_seconds'] else "N/A"
            accuracy = f"{audio['transcription_accuracy']:.1%}" if audio['transcription_accuracy'] else "N/A"
            
            stats_text += f"{i}. {status_emoji} ID: {audio['id']} | {duration} | {accuracy}\n"
            if audio['transcribed_text']:
                # Обрезаем текст до 100 символов
                text_preview = audio['transcribed_text'][:100] + "..." if len(audio['transcribed_text']) > 100 else audio['transcribed_text']
                stats_text += f"   💬 {text_preview}\n"
    else:
        stats_text += "Пока нет обработанных аудио файлов."
    
    await message.answer(stats_text, parse_mode="Markdown")


@router.message(Command("help"))
async def cmd_help(message: types.Message) -> None:
    """Показать справку по использованию бота"""
    ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
    
    # Получаем название модели из настроек
    from app.config import Settings
    settings = Settings()
    model_name = settings.MODEL.replace("openai/", "").replace(":free", "").upper()
    
    help_text = f"""🤖 **AI Career Assistant - Справка**

**📋 Доступные команды:**
/start - Главное меню
/help - Эта справка
/menu - Показать меню
/profile - Мой профиль
/stats - Статистика работы
/prompts - Управление промптами
/interview - Начать mock-интервью
/audio - История аудио файлов

**Основные функции:**
📄 **Анализ резюме** - загрузите резюме в формате PDF/DOCX для анализа
📋 **Mock-интервью** - пройдите интервью с AI по выбранной роли
❓ **Вопросы о карьере** - задайте любой вопрос о карьере в IT
📊 **Мой профиль** - просмотр ваших отчётов и прогресса

**Голосовые сообщения:**
🎤 Поддерживаются во всех разделах
🎤 Просто запишите голосовое сообщение вместо текста

**Особенности:**
• Бот запоминает историю диалога
• При длинных диалогах старые сообщения автоматически усекаются
• Задавайте конкретные вопросы о карьере для лучших ответов
• Используйте inline кнопки для быстрой навигации

🔧 **Техническая информация:**
• Модель: {model_name}
• База данных: PostgreSQL
• Векторное хранилище: ChromaDB
• Мониторинг: встроенные метрики"""
    
    await message.answer(help_text)
    try:
        ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
        save_message(message.from_user.id, "assistant", help_text)
    except Exception:
        pass


@router.message(Command("profile"))
async def cmd_profile(message: types.Message) -> None:
    """Показать профиль пользователя с отчётами"""
    try:
        ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
        
        # Получаем информацию о пользователе
        user_info = get_user_info(message.from_user.id)
        
        # Получаем последние отчёты
        reports = get_user_reports(message.from_user.id, limit=5)
        
        # Формируем профиль
        profile_text = f"👤 **Профиль пользователя**\n\n"
        profile_text += f"**Имя:** {user_info.get('name', 'Не указано')}\n"
        target_role = user_info.get('target_role')
        profile_text += f"**Целевая роль:** {target_role if target_role else 'Не указана'}\n"
        profile_text += f"**Язык:** {user_info.get('locale', 'Не указан')}\n"
        created_at = user_info.get('created_at')
        if created_at:
            profile_text += f"**Дата регистрации:** {created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        else:
            profile_text += f"**Дата регистрации:** Не указана\n\n"
        
        if reports:
            # Показываем только последний отчет
            latest_report = reports[0]
            report_type = "Анализ резюме" if latest_report['report_type'] == 'resume_analysis' else "Mock-интервью"
            created_at = latest_report['created_at'].strftime("%d.%m.%Y %H:%M") if latest_report['created_at'] else "Не указана"
            
            profile_text += f"📊 **Последний отчёт:**\n"
            profile_text += f"**{report_type}** ({created_at})\n\n"
            
            # Создаем кнопки: последний отчет + все отчеты
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=f"📄 Последний отчёт", callback_data=f"report:{latest_report['id']}")],
                [InlineKeyboardButton(text=f"📋 Все отчёты ({len(reports)})", callback_data=f"all_reports:{message.from_user.id}")]
            ])
            
            await message.answer(profile_text, reply_markup=kb, parse_mode="Markdown")
        else:
            profile_text += "📊 **Отчёты:** Пока нет отчётов\n\n"
            profile_text += "💡 **Совет:** Отправьте резюме или пройдите mock-интервью, чтобы создать первый отчёт!"
            await message.answer(profile_text, parse_mode="Markdown")
        
        # Сохраняем сообщение в историю
        save_message(message.from_user.id, "assistant", "Профиль пользователя показан")
        
    except Exception as e:
        await message.answer("❌ Ошибка при загрузке профиля. Попробуйте позже.")
        save_message(message.from_user.id, "assistant", f"Ошибка профиля: {str(e)}")


@router.message(Command("menu"))
async def cmd_menu(message: types.Message) -> None:
    """Показать красивое меню с основными командами"""
    try:
        ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
        
        menu_text = """🎯 **Главное меню AI-карьерного консультанта**

Выберите нужную функцию:"""
        
        # Создаём красивую клавиатуру
        keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [
                    KeyboardButton(text="📄 Анализ резюме"),
                    KeyboardButton(text="📋 Mock-интервью")
                ],
                [
                    KeyboardButton(text="❓ Вопросы о карьере"),
                    KeyboardButton(text="📊 Мой профиль")
                ],
                [
                    KeyboardButton(text="ℹ️ Помощь"),
                    KeyboardButton(text="📈 Статистика")
                ],
                [
                    KeyboardButton(text="📝 Промпты"),
                    KeyboardButton(text="🔄 Перезагрузить промпты")
                ]
            ],
            resize_keyboard=True,
            one_time_keyboard=False,
            input_field_placeholder="Выберите действие или отправьте резюме"
        )
        
        await message.answer(menu_text, reply_markup=keyboard, parse_mode="Markdown")
        
        # Сохраняем сообщение в историю
        save_message(message.from_user.id, "assistant", "Главное меню показано")
        
    except Exception as e:
        await message.answer("❌ Ошибка при загрузке меню. Попробуйте позже.")
        save_message(message.from_user.id, "assistant", f"Ошибка меню: {str(e)}")


@router.message(Command("reload_prompt"))
async def cmd_reload_prompt(message: types.Message) -> None:
    """Перезагружает промпты из файла"""
    try:
        ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
        
        if prompt_manager.reload():
            await message.answer("✅ Промпты успешно перезагружены из файла `prompts.txt`")
        else:
            await message.answer("❌ Ошибка при перезагрузке промптов")
        
        save_message(message.from_user.id, "assistant", "Команда перезагрузки промптов выполнена")
        
    except Exception as e:
        await message.answer("❌ Ошибка при перезагрузке промптов. Попробуйте позже.")
        save_message(message.from_user.id, "assistant", f"Ошибка перезагрузки промптов: {str(e)}")


@router.message(Command("prompts"))
async def cmd_prompts(message: types.Message) -> None:
    """Показывает список всех промптов пользователя"""
    try:
        ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
        
        from app.prompts import personal_prompt_manager
        prompts = personal_prompt_manager.get_user_prompts(message.from_user.id)
        
        if not prompts:
            await message.answer("📝 Промпты не найдены")
            return
        
        text = "📝 **Ваши промпты:**\n\n"
        for name, content in prompts.items():
            # Обрезаем длинный контент для отображения
            preview = content[:100] + "..." if len(content) > 100 else content
            text += f"**{name}**\n`{preview}`\n\n"
        
        # Создаём кнопки для управления промптами
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📝 Добавить промпт", callback_data="prompt:add")],
            [InlineKeyboardButton(text="✏️ Редактировать", callback_data="prompt:edit")],
            [InlineKeyboardButton(text="🗑️ Удалить", callback_data="prompt:delete")],
            [InlineKeyboardButton(text="🔄 Сбросить к эталонным", callback_data="prompt:reset")]
        ])
        
        await message.answer(text, reply_markup=kb, parse_mode="Markdown")
        save_message(message.from_user.id, "assistant", "Список промптов показан")
        
    except Exception as e:
        await message.answer("❌ Ошибка при получении списка промптов")
        save_message(message.from_user.id, "assistant", f"Ошибка списка промптов: {str(e)}")


@router.message(Command("stats"))
async def cmd_stats(message: types.Message) -> None:
    """Показать статистику LLM (админская команда)"""
    try:
        # Получаем статистику LLM
        stats = get_llm_stats()
        
        stats_text = "📊 **Статистика LLM**\n\n"
        stats_text += f"**Окно времени:** {stats['window_start']} - {stats['window_end']} ({stats['window_minutes']} мин)\n\n"
        stats_text += f"**Всего вызовов:** {stats['total_calls']}\n"
        stats_text += f"**Успешных:** {stats['successful_calls']}\n"
        stats_text += f"**Ошибок:** {stats['error_calls']}\n"
        stats_text += f"**Таймаутов:** {stats['timeout_calls']}\n\n"
        stats_text += f"**Успешность:** {stats['success_rate']:.1f}%\n"
        stats_text += f"**Ошибки:** {stats['error_rate']:.1f}%\n"
        stats_text += f"**Средняя задержка:** {stats['avg_latency_ms']:.0f} мс\n"
        stats_text += f"**Средние токены (вход):** {stats['avg_tokens_in']:.0f}\n"
        stats_text += f"**Средние токены (выход):** {stats['avg_tokens_out']:.0f}\n"
        
        await message.answer(stats_text, parse_mode="Markdown")
        
        # Сохраняем сообщение в историю
        save_message(message.from_user.id, "assistant", "Статистика LLM показана")
        
    except Exception as e:
        await message.answer("❌ Ошибка при загрузке статистики. Попробуйте позже.")
        save_message(message.from_user.id, "assistant", f"Ошибка статистики: {str(e)}")


@router.message(Command("interview"))
async def cmd_interview(message: types.Message) -> None:
    """Начало mock-интервью с выбором роли"""
    ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
    
    # Проверяем активную сессию
    active_session = get_active_session(message.from_user.id, "interview")
    if active_session:
        await message.answer("У вас уже есть активное интервью. Завершите его или начните заново с /interview.")
        return
    
    # Создаём кнопки для выбора роли
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=role, callback_data=f"role:{role}")]
            for role in INTERVIEW_ROLES
        ]
    )
    
    await message.answer(
        "Выберите роль для mock-интервью:\n\n"
        "Интервью состоит из 10 вопросов:\n"
        "• 5 поведенческих вопросов\n"
        "• 5 технических вопросов\n\n"
        "После каждого ответа вы получите обратную связь.",
        reply_markup=kb
    )


@router.callback_query(F.data.startswith("role:"))
async def on_role_selection(query: types.CallbackQuery) -> None:
    """Обработка выбора роли для интервью"""
    role = query.data.split(":", 1)[1]
    
    # Устанавливаем контекст "interview"
    user_context[query.from_user.id] = "interview"
    
    # Создаём сессию интервью
    session_id = create_session(
        query.from_user.id,
        "interview",
        {
            "role": role,
            "current_question": 1,
            "question_type": "поведенческий",
            "questions_answers": [],
            "current_question_text": ""
        }
    )
    
    # Генерируем первый вопрос
    history = get_last_messages(query.from_user.id, limit=5)
    question = generate_interview_question(role, "поведенческий", 1, history, user_id=query.from_user.id)
    
    # Обновляем состояние сессии
    update_session_state(session_id, {
        "role": role,
        "current_question": 1,
        "question_type": "поведенческий", 
        "questions_answers": [],
        "current_question_text": question
    })
    
    # Создаём кнопку "Пример ответа" для первого вопроса
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="💡 Пример правильного ответа", 
                callback_data=f"answer_example:{session_id}:1"
            )
        ]]
    )
    
    await query.message.edit_text(
        f"🎯 Интервью для позиции: **{role}**\n\n"
        f"Вопрос 1/10 (поведенческий):\n\n{question}\n\n"
        "Отвечайте подробно, используя метод STAR (Ситуация, Задача, Действие, Результат).",
        reply_markup=kb
    )
    
    # Сохраняем сообщения
    try:
        save_message(query.from_user.id, "assistant", f"Начато интервью для {role}", session_id)
        save_message(query.from_user.id, "assistant", f"Вопрос 1: {question}", session_id)
    except Exception:
        pass


@router.message(F.text)
async def on_text_message(message: types.Message) -> None:
    """Обрабатывает текстовые сообщения"""
    ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
    
    # Обрабатываем команды клавиатуры
    if message.text == "📄 Анализ резюме":
        # Очищаем контекст при выборе изолированной функции
        old_context = user_context.get(message.from_user.id, "none")
        user_context.pop(message.from_user.id, None)
        log_context_info(message.from_user.id, old_context, "cleared", "выбрана изолированная функция: Анализ резюме")
        await message.answer("📄 **Анализ резюме**\n\nОтправьте файл резюме в формате PDF или DOCX, и я проанализирую его для вас!", parse_mode="Markdown")
        return
    elif message.text == "📋 Mock-интервью":
        # Очищаем контекст при выборе изолированной функции
        old_context = user_context.get(message.from_user.id, "none")
        user_context.pop(message.from_user.id, None)
        # Устанавливаем контекст "interview"
        user_context[message.from_user.id] = "interview"
        log_context_info(message.from_user.id, old_context, "changed_to_interview", "выбрана изолированная функция: Mock-интервью")
        await message.answer("📋 **Mock-интервью**\n\nВыберите роль для интервью:", parse_mode="Markdown")
        # Показываем кнопки с ролями
        role_buttons = []
        for i in range(0, len(INTERVIEW_ROLES), 2):
            row = [InlineKeyboardButton(text=INTERVIEW_ROLES[i], callback_data=f"role:{INTERVIEW_ROLES[i]}")]
            if i + 1 < len(INTERVIEW_ROLES):
                row.append(InlineKeyboardButton(text=INTERVIEW_ROLES[i + 1], callback_data=f"role:{INTERVIEW_ROLES[i + 1]}"))
            role_buttons.append(row)
        kb = InlineKeyboardMarkup(inline_keyboard=role_buttons)
        await message.answer("Выберите роль:", reply_markup=kb)
        return
    elif message.text == "❓ Вопросы о карьере":
        # НЕ очищаем контекст - сохраняем общий контекст
        old_context = user_context.get(message.from_user.id, "none")
        # Устанавливаем контекст "career_questions" только если его нет
        if old_context != "career_questions":
            user_context[message.from_user.id] = "career_questions"
            log_context_info(message.from_user.id, old_context, "changed_to_career", "выбрана функция: Вопросы о карьере")
        else:
            log_context_info(message.from_user.id, old_context, "kept_career", "уже в контексте карьерных вопросов")
        await message.answer("❓ **Вопросы о карьере**\n\nЗадайте любой вопрос о карьере в IT, и я найду релевантную информацию для ответа!", parse_mode="Markdown")
        return
    elif message.text == "📊 Мой профиль":
        # НЕ очищаем контекст - это информационная команда
        log_context_info(message.from_user.id, user_context.get(message.from_user.id, "none"), "profile_view", "просмотр профиля")
        await cmd_profile(message)
        return
    elif message.text == "ℹ️ Помощь":
        # НЕ очищаем контекст - это информационная команда
        log_context_info(message.from_user.id, user_context.get(message.from_user.id, "none"), "help_view", "просмотр помощи")
        await cmd_help(message)
        return
    elif message.text == "📈 Статистика":
        # НЕ очищаем контекст - это информационная команда
        log_context_info(message.from_user.id, user_context.get(message.from_user.id, "none"), "stats_view", "просмотр статистики")
        await cmd_stats(message)
        return
    elif message.text == "📝 Промпты":
        # НЕ очищаем контекст - это информационная команда
        log_context_info(message.from_user.id, user_context.get(message.from_user.id, "none"), "prompts_view", "просмотр промптов")
        await cmd_prompts(message)
        return
    elif message.text == "🔄 Перезагрузить промпты":
        # НЕ очищаем контекст - это техническая команда
        log_context_info(message.from_user.id, user_context.get(message.from_user.id, "none"), "prompts_reload", "перезагрузка промптов")
        await cmd_reload_prompt(message)
        return
    
    # Проверяем состояние пользователя для управления промптами
    user_state = user_states.get(message.from_user.id, {})
    
    if user_state.get("action") == "add_prompt":
        # Добавление нового промпта
        try:
            lines = message.text.strip().split('\n', 1)
            if len(lines) < 2:
                await message.answer("❌ Неверный формат. Отправьте:\n`ИМЯ_ПРОМПТА\nСодержание промпта`", parse_mode="Markdown")
                return
            
            prompt_name = lines[0].strip()
            prompt_content = lines[1].strip()
            
            from app.prompts import personal_prompt_manager
            if personal_prompt_manager.save_prompt(message.from_user.id, prompt_name, prompt_content):
                await message.answer(f"✅ Персональный промпт '{prompt_name}' успешно создан")
            else:
                await message.answer(f"❌ Ошибка при создании промпта. Возможно, промпт с таким именем уже существует.")
            
            # Очищаем состояние
            user_states.pop(message.from_user.id, None)
            
        except Exception as e:
            await message.answer(f"❌ Ошибка при создании промпта: {str(e)}")
            user_states.pop(message.from_user.id, None)
        return
    
    elif user_state.get("action") == "edit_prompt":
        # Редактирование промпта
        try:
            prompt_name = user_state.get("prompt_name")
            if not prompt_name:
                await message.answer("❌ Ошибка: имя промпта не найдено")
                user_states.pop(message.from_user.id, None)
                return
            
            from app.prompts import personal_prompt_manager
            if personal_prompt_manager.save_prompt(message.from_user.id, prompt_name, message.text.strip()):
                await message.answer(f"✅ Персональный промпт '{prompt_name}' успешно обновлён")
            else:
                await message.answer(f"❌ Ошибка при обновлении промпта '{prompt_name}'")
            
            # Очищаем состояние
            user_states.pop(message.from_user.id, None)
            
        except Exception as e:
            await message.answer(f"❌ Ошибка при обновлении промпта: {str(e)}")
            user_states.pop(message.from_user.id, None)
        return
    
    # Проверяем активную сессию интервью
    active_session = get_active_session(message.from_user.id, "interview")
    if active_session:
        # Обрабатываем как ответ на интервью
        await handle_interview_answer(message, active_session)
        return
    
    # Если нет активного интервью, обрабатываем как карьерный вопрос
    await handle_career_question(message)


async def handle_interview_answer(message: types.Message, session_id: int) -> None:
    """Обрабатывает ответ на вопрос интервью"""
    state = get_session_state(session_id)
    if not state:
        return
    
    role = state["role"]
    current_question = state["current_question"]
    question_type = state["question_type"]
    current_question_text = state["current_question_text"]
    questions_answers = state["questions_answers"]
    
    # Оцениваем ответ
    evaluation = evaluate_interview_answer(role, current_question_text, message.text, question_type, user_id=message.from_user.id)
    
    # Сохраняем вопрос-ответ-оценку
    questions_answers.append((current_question_text, message.text, question_type, evaluation))
    
    # Определяем следующий вопрос
    next_question_num = current_question + 1
    if next_question_num > 10:
        # Интервью завершено
        await message.answer("🎉 Интервью завершено! Генерирую итоговый отчёт...")
        
        # Генерируем отчёт
        report_md = generate_interview_report(role, questions_answers, user_id=message.from_user.id)
        report_id = save_report(message.from_user.id, "interview_report", report_md)
        
        # Завершаем сессию
        complete_session(session_id)
        
        # Очищаем контекст пользователя
        user_context.pop(message.from_user.id, None)
        
        # Отправляем краткий отчёт с кнопкой
        kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="Полный отчёт", callback_data=f"report:{report_id}")]]
        )
        
        summary = f"📊 **Итоги интервью для {role}**\n\n"
        summary += f"✅ Завершено: {len(questions_answers)}/10 вопросов\n"
        summary += f"📝 Отчёт сохранён\n\n"
        summary += "Нажмите 'Полный отчёт' для детального анализа."
        
        await message.answer(summary, reply_markup=kb)
        
        # Сохраняем сообщения
        try:
            save_message(message.from_user.id, "user", message.text, session_id)
            save_message(message.from_user.id, "assistant", evaluation, session_id)
            save_message(message.from_user.id, "assistant", summary, session_id)
        except Exception:
            pass
        
        return
    
    # Определяем тип следующего вопроса
    if next_question_num <= 5:
        next_question_type = "поведенческий"
    else:
        next_question_type = "технический"
    
    # Генерируем следующий вопрос
    history = get_last_messages(message.from_user.id, limit=5)
    next_question = generate_interview_question(role, next_question_type, next_question_num, history, user_id=message.from_user.id)
    
    # Обновляем состояние
    update_session_state(session_id, {
        "role": role,
        "current_question": next_question_num,
        "question_type": next_question_type,
        "questions_answers": questions_answers,
        "current_question_text": next_question
    })
    
    # Отправляем оценку и следующий вопрос
    response = f"💬 **Оценка ответа:**\n{evaluation}\n\n"
    response += f"---\n\n"
    response += f"Вопрос {next_question_num}/10 ({next_question_type}):\n\n{next_question}"
    
    if next_question_type == "поведенческий":
        response += "\n\nОтвечайте подробно, используя метод STAR."
    else:
        response += "\n\nОтвечайте технически точно и по существу."
    
    # Экранируем Markdown символы в ответе
    escaped_response = escape_markdown(response)
    
    # Создаём кнопку "Пример ответа"
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text="💡 Пример правильного ответа", 
                callback_data=f"answer_example:{session_id}:{next_question_num}"
            )
        ]]
    )
    
    await message.answer(escaped_response, reply_markup=kb, parse_mode="MarkdownV2")
    
    # Сохраняем сообщения
    try:
        save_message(message.from_user.id, "user", message.text, session_id)
        save_message(message.from_user.id, "assistant", evaluation, session_id)
        save_message(message.from_user.id, "assistant", f"Вопрос {next_question_num}: {next_question}", session_id)
    except Exception:
        pass


async def handle_career_question(message: types.Message) -> None:
    """Обрабатывает карьерный вопрос с использованием RAG"""
    question = message.text.strip()
    
    if not question:
        return
    
    # Ищем релевантный контекст
    context_documents = rag_indexer.search(question, n_results=3)
    
    # Получаем историю диалога
    history = get_last_messages(message.from_user.id, limit=5)
    
    # Генерируем ответ с использованием RAG
    answer = answer_career_question(question, context_documents, history, user_id=message.from_user.id)
    
    # Экранируем Markdown символы в ответе
    escaped_answer = escape_markdown(answer)
    
    # Сохраняем сообщения
    try:
        save_message(message.from_user.id, "user", question)
        save_message(message.from_user.id, "assistant", answer)
    except Exception:
        pass
    
    await message.answer(escaped_answer, parse_mode="MarkdownV2")


@router.message(F.document)
async def on_document(message: types.Message) -> None:
    ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
    try:
        save_message(message.from_user.id, "user", f"Документ: {message.document.file_name}")
    except Exception:
        pass
    
    print(f"📄 Обрабатываем документ: {message.document.file_name}")
    
    file = await message.bot.get_file(message.document.file_id)
    # Download file bytes
    stream = await message.bot.download_file(file.file_path)
    file_bytes = stream.read()
    
    print(f"📄 Размер файла: {len(file_bytes)} байт")
    
    text = parse_resume_file(file_bytes, message.document.file_name)
    print(f"📄 Извлеченный текст: {len(text)} символов")
    print(f"📄 Начало текста: {text[:200]}...")
    
    try:
        print(f"📄 Вызываем analyze_resume...")
        report_md = analyze_resume(text, target_role=None, user_id=message.from_user.id)
        print(f"📄 Результат анализа: {len(report_md)} символов")
        print(f"📄 Начало отчета: {report_md[:200]}...")
    except Exception as e:
        print(f"❌ Ошибка в analyze_resume: {e}")
        report_md = "Не удалось сгенерировать анализ из-за ошибки."
    
    save_resume(message.from_user.id, message.document.file_name, text, language=None)
    report_id = save_report(message.from_user.id, "resume_analysis", report_md)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Полный отчёт", callback_data=f"report:{report_id}")]]
    )
    
    # Экранируем Markdown символы в отчете
    escaped_report = escape_markdown(report_md[:1000] if report_md else "")
    
    await message.answer(
        "Краткий отчёт:\n\n" + escaped_report + "\n\n",
        reply_markup=kb,
        parse_mode="MarkdownV2"
    )


@router.message(F.voice)
async def on_voice_message(message: types.Message) -> None:
    """Обработчик голосовых сообщений"""
    ensure_user(message.from_user.id, message.from_user.full_name, message.from_user.language_code)
    
    # Отправляем сообщение о начале обработки
    processing_msg = await message.answer("🎤 Обрабатываю голосовое сообщение...")
    
    try:
        # Проверяем, не обрабатывали ли мы уже этот файл
        existing_audio = get_audio_file_by_telegram_id(message.voice.file_id)
        if existing_audio and existing_audio['status'] == 'completed':
            # Используем уже обработанный результат
            transcribed_text = existing_audio['transcribed_text']
            await processing_msg.edit_text(
                f"🎤 **Распознанный текст (из кэша):**\n\n{transcribed_text}\n\n"
                f"📊 **Статистика:**\n"
                f"• Длительность: {existing_audio['duration_seconds']:.1f}с\n"
                f"• Время обработки: {existing_audio['processing_time_ms']:.0f}мс\n"
                f"• Точность: {existing_audio['transcription_accuracy']:.1%}"
            )
            save_message(message.from_user.id, "user", transcribed_text)
            
            # Проверяем контекст пользователя
            user_context_type = user_context.get(message.from_user.id, "general")
            
            # Если пользователь в контексте "career_questions", обрабатываем как карьерный вопрос
            if user_context_type == "career_questions":
                await process_general_question(message, transcribed_text)
                return
            
            # Проверяем, находится ли пользователь в процессе интервью
            active_session_id = get_active_session(message.from_user.id, "interview")
            
            if active_session_id:
                # Обрабатываем как ответ на вопрос интервью
                await process_interview_answer(message, transcribed_text, active_session_id)
            else:
                # Обрабатываем как обычный вопрос
                await process_general_question(message, transcribed_text)
            return
        
        # Сохраняем сообщение пользователя
        save_message(message.from_user.id, "user", "[Голосовое сообщение]")
        
        # Получаем файл голосового сообщения
        file = await message.bot.get_file(message.voice.file_id)
        stream = await message.bot.download_file(file.file_path)
        audio_bytes = stream.read()
        
        # Создаем директорию для хранения аудио файлов
        ensure_audio_storage_dir()
        
        # Генерируем уникальное имя файла
        from datetime import datetime
        import hashlib
        file_hash = hashlib.md5(audio_bytes).hexdigest()[:8]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"audio_{message.from_user.id}_{timestamp}_{file_hash}.ogg"
        file_path = f"./data/audio/{filename}"
        
        # Сохраняем информацию об аудио файле в базу данных
        audio_id = save_audio_file(
            user_id=message.from_user.id,
            telegram_file_id=message.voice.file_id,
            file_path=file_path,
            file_size=len(audio_bytes),
            mime_type="audio/ogg"
        )
        
        # Транскрибируем голосовое сообщение с сохранением файла
        stt_result = stt_client.transcribe_audio_bytes(audio_bytes, ".ogg", save_path=file_path)
        
        if not stt_result.is_success():
            # Обновляем статус ошибки в базе данных
            update_audio_error(audio_id, stt_result.error)
            await processing_msg.edit_text(
                f"❌ Не удалось обработать голосовое сообщение: {stt_result.error}"
            )
            return
        
        # Получаем транскрибированный текст
        transcribed_text = stt_result.text
        
        if not transcribed_text.strip():
            update_audio_error(audio_id, "Не удалось распознать речь")
            await processing_msg.edit_text("❌ Не удалось распознать речь в голосовом сообщении.")
            return
        
        # Обновляем результаты транскрипции в базе данных
        update_audio_transcription(
            audio_id=audio_id,
            transcribed_text=transcribed_text,
            duration_seconds=stt_result.duration_seconds,
            language=stt_result.language,
            transcription_accuracy=stt_result.get_accuracy_score(),
            processing_time_ms=stt_result.processing_time_ms
        )
        
        # Отправляем транскрибированный текст пользователю
        await processing_msg.edit_text(
            f"🎤 **Распознанный текст:**\n\n{transcribed_text}\n\n"
            f"📊 **Статистика:**\n"
            f"• Длительность: {stt_result.duration_seconds:.1f}с\n"
            f"• Время обработки: {stt_result.processing_time_ms:.0f}мс\n"
            f"• Точность: {stt_result.get_accuracy_score():.1%}\n"
            f"• ID файла: {audio_id}"
        )
        
        # Сохраняем транскрибированный текст в историю
        save_message(message.from_user.id, "user", transcribed_text)
        
        # Проверяем контекст пользователя
        user_context_type = user_context.get(message.from_user.id, "general")
        log_context_info(message.from_user.id, user_context_type, "voice_processing", f"транскрибированный_текст: {transcribed_text[:50]}...")
        
        # Если пользователь в контексте "career_questions", обрабатываем как карьерный вопрос
        if user_context_type == "career_questions":
            log_context_info(message.from_user.id, user_context_type, "career_question_processing", "обрабатываем как карьерный вопрос")
            await process_general_question(message, transcribed_text)
            return
        
        # Проверяем, находится ли пользователь в процессе интервью
        active_session_id = get_active_session(message.from_user.id, "interview")
        log_context_info(message.from_user.id, user_context_type, "session_check", f"активная_сессия_интервью: {active_session_id}")
        
        if active_session_id:
            log_context_info(message.from_user.id, user_context_type, "interview_answer_processing", f"обрабатываем как ответ на интервью, сессия: {active_session_id}")
            # Обрабатываем как ответ на вопрос интервью
            await process_interview_answer(message, transcribed_text, active_session_id)
        else:
            log_context_info(message.from_user.id, user_context_type, "general_question_processing", "обрабатываем как общий вопрос")
            # Обрабатываем как обычный вопрос
            await process_general_question(message, transcribed_text)
        
    except Exception as e:
        await processing_msg.edit_text(f"❌ Ошибка обработки голосового сообщения: {str(e)}")


async def process_interview_answer(message: types.Message, transcribed_text: str, session_id: int) -> None:
    """Обрабатывает голосовой ответ на вопрос интервью"""
    try:
        # Получаем состояние сессии
        state = get_session_state(session_id)
        if not state:
            await message.answer("❌ Ошибка: не удалось получить состояние интервью.")
            return
        
        role = state["role"]
        current_question = state["current_question"]
        question_type = state["question_type"]
        current_question_text = state["current_question_text"]
        questions_answers = state["questions_answers"]
        
        # Оцениваем ответ
        evaluation = evaluate_interview_answer(role, current_question_text, transcribed_text, question_type, user_id=message.from_user.id)
        
        # Сохраняем вопрос-ответ-оценку
        questions_answers.append((current_question_text, transcribed_text, question_type, evaluation))
        
        # Определяем следующий вопрос
        next_question_num = current_question + 1
        if next_question_num > 10:
            # Интервью завершено
            await message.answer("🎉 Интервью завершено! Генерирую итоговый отчёт...")
            
            # Генерируем отчёт
            report_md = generate_interview_report(role, questions_answers, user_id=message.from_user.id)
            report_id = save_report(message.from_user.id, "interview_report", report_md)
            
            # Завершаем сессию
            complete_session(session_id)
            
            # Очищаем контекст пользователя
            user_context.pop(message.from_user.id, None)
            
            # Отправляем краткий отчёт с кнопкой
            kb = InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="Полный отчёт", callback_data=f"report:{report_id}")]]
            )
            
            summary = f"📊 **Итоги интервью для {role}**\n\n"
            summary += f"✅ Завершено: {len(questions_answers)}/10 вопросов\n"
            summary += f"📝 Отчёт сохранён\n\n"
            summary += "Нажмите 'Полный отчёт' для детального анализа."
            
            await message.answer(summary, reply_markup=kb)
            
            # Сохраняем сообщения
            try:
                save_message(message.from_user.id, "user", transcribed_text, session_id)
                save_message(message.from_user.id, "assistant", evaluation, session_id)
                save_message(message.from_user.id, "assistant", summary, session_id)
            except Exception:
                pass
            
            return
        
        # Определяем тип следующего вопроса
        if next_question_num <= 5:
            next_question_type = "поведенческий"
        else:
            next_question_type = "технический"
        
        # Генерируем следующий вопрос
        history = get_last_messages(message.from_user.id, limit=5)
        next_question = generate_interview_question(role, next_question_type, next_question_num, history, user_id=message.from_user.id)
        
        # Обновляем состояние
        update_session_state(session_id, {
            "role": role,
            "current_question": next_question_num,
            "question_type": next_question_type,
            "questions_answers": questions_answers,
            "current_question_text": next_question
        })
        
        # Отправляем оценку и следующий вопрос
        response = f"💬 **Оценка ответа:**\n{evaluation}\n\n"
        response += f"---\n\n"
        response += f"Вопрос {next_question_num}/10 ({next_question_type}):\n\n{next_question}"
        
        if next_question_type == "поведенческий":
            response += "\n\nОтвечайте подробно, используя метод STAR."
        else:
            response += "\n\nОтвечайте технически точно и по существу."
        
        # Экранируем Markdown символы в ответе
        escaped_response = escape_markdown(response)
        
        # Создаём кнопку "Пример ответа"
        kb = InlineKeyboardMarkup(
            inline_keyboard=[[
                InlineKeyboardButton(
                    text="💡 Пример правильного ответа", 
                    callback_data=f"answer_example:{session_id}:{next_question_num}"
                )
            ]]
        )
        
        await message.answer(escaped_response, reply_markup=kb, parse_mode="MarkdownV2")
        
        # Сохраняем сообщения
        try:
            save_message(message.from_user.id, "user", transcribed_text, session_id)
            save_message(message.from_user.id, "assistant", evaluation, session_id)
            save_message(message.from_user.id, "assistant", f"Вопрос {next_question_num}: {next_question}", session_id)
        except Exception:
            pass
            
    except Exception as e:
        await message.answer(f"❌ Ошибка обработки ответа на интервью: {str(e)}")


async def process_general_question(message: types.Message, transcribed_text: str) -> None:
    """Обрабатывает общий голосовой вопрос"""
    print(f"🤖 process_general_question вызвана с текстом: {transcribed_text[:100]}...")
    
    # Проверяем контекст пользователя
    user_context_type = user_context.get(message.from_user.id, "general")
    
    # Если пользователь в контексте "career_questions", обрабатываем как карьерный вопрос
    if user_context_type == "career_questions":
        print(f"✅ Пользователь в контексте career_questions, обрабатываем как карьерный вопрос")
        # Получаем историю сообщений
        history = None
        try:
            history = get_last_messages(message.from_user.id, limit=10)
        except Exception:
            history = None
        
        # Отправляем запрос к LLM
        try:
            from app.llm.client import answer_career_question
            print(f"🤖 Вызываем answer_career_question")
            response = answer_career_question(transcribed_text, [], history, user_id=message.from_user.id)
            print(f"✅ Получен ответ от LLM: {response[:100]}...")
            
            # Экранируем Markdown символы в ответе
            escaped_response = escape_markdown(response)
            
            await message.answer(f"🤖 *Ответ:*\n\n{escaped_response}", parse_mode="MarkdownV2")
            save_message(message.from_user.id, "assistant", response)
        except Exception as e:
            print(f"❌ Ошибка в answer_career_question: {e}")
            await message.answer("❌ Не удалось обработать ваш вопрос. Попробуйте написать текстом.")
        return
    
    # Для других контекстов обрабатываем как общий вопрос (убираем проверку ключевых слов)
    print(f"✅ Обрабатываем как общий вопрос")
    # Получаем историю сообщений
    history = None
    try:
        history = get_last_messages(message.from_user.id, limit=10)
    except Exception:
        history = None
    
    # Отправляем запрос к LLM
    try:
        from app.llm.client import answer_career_question
        print(f"🤖 Вызываем answer_career_question")
        response = answer_career_question(transcribed_text, [], history, user_id=message.from_user.id)
        print(f"✅ Получен ответ от LLM: {response[:100]}...")
        
        # Экранируем Markdown символы в ответе
        escaped_response = escape_markdown(response)
        
        await message.answer(f"🤖 *Ответ:*\n\n{escaped_response}", parse_mode="MarkdownV2")
        save_message(message.from_user.id, "assistant", response)
    except Exception as e:
        print(f"❌ Ошибка в answer_career_question: {e}")
        await message.answer("❌ Не удалось обработать ваш вопрос. Попробуйте написать текстом.")


@router.message(F.text.startswith("/report_"))
async def on_report_request(message: types.Message) -> None:
    try:
        report_id = int(message.text.removeprefix("/report_").strip())
    except Exception:
        await message.answer("Некорректный идентификатор отчёта.")
        return
    content = get_report_content(report_id)
    if not content:
        await message.answer("Отчёт не найден.")
        return
    # Telegram ограничивает длину сообщения ~4096 символов — разобьём на части
    chunk = 3500
    for i in range(0, len(content), chunk):
        # Экранируем Markdown символы в отчете
        escaped_chunk = escape_markdown(content[i : i + chunk])
        await message.answer(escaped_chunk, parse_mode="MarkdownV2")


@router.callback_query(F.data.startswith("report:"))
async def on_report_callback(query: types.CallbackQuery) -> None:
    try:
        report_id = int(query.data.split(":", 1)[1])
    except Exception:
        await query.answer("Некорректный запрос", show_alert=True)
        return
    content = get_report_content(report_id)
    if not content:
        await query.answer("Отчёт не найден", show_alert=True)
        return
    await query.answer()
    chunk = 3500
    for i in range(0, len(content), chunk):
        # Экранируем Markdown символы в отчете
        escaped_chunk = escape_markdown(content[i : i + chunk])
        await query.message.answer(escaped_chunk, parse_mode="MarkdownV2")


@router.callback_query(F.data.startswith("all_reports:"))
async def on_all_reports_callback(query: types.CallbackQuery) -> None:
    """Показать все отчеты пользователя"""
    try:
        user_id = int(query.data.split(":", 1)[1])
        reports = get_user_reports(user_id, limit=100)  # Получаем все отчеты
        
        if not reports:
            await query.answer("У вас пока нет отчётов.", show_alert=True)
            return
        
        # Экранируем Markdown символы
        escaped_text = escape_markdown(text)
        await query.message.answer(escaped_text, parse_mode="MarkdownV2")
        await query.answer()
        
    except Exception as e:
        await query.answer("Ошибка при загрузке отчётов.", show_alert=True)


@router.callback_query(F.data.startswith("action:"))
async def on_action_callback(query: types.CallbackQuery) -> None:
    """Обработчик действий из inline кнопок"""
    action = query.data.split(":", 1)[1]
    await query.answer()
    
    if action == "resume":
        await query.message.answer("📄 **Анализ резюме**\n\nОтправьте файл резюме в формате PDF или DOCX, и я проанализирую его для вас!", parse_mode="Markdown")
    elif action == "interview":
        await query.message.answer("📋 **Mock-интервью**\n\nВыберите роль для интервью:", parse_mode="Markdown")
        # Показываем кнопки с ролями
        role_buttons = []
        for i in range(0, len(INTERVIEW_ROLES), 2):
            row = [InlineKeyboardButton(text=INTERVIEW_ROLES[i], callback_data=f"role:{INTERVIEW_ROLES[i]}")]
            if i + 1 < len(INTERVIEW_ROLES):
                row.append(InlineKeyboardButton(text=INTERVIEW_ROLES[i + 1], callback_data=f"role:{INTERVIEW_ROLES[i + 1]}"))
            role_buttons.append(row)
        kb = InlineKeyboardMarkup(inline_keyboard=role_buttons)
        await query.message.answer("Выберите роль:", reply_markup=kb)
    elif action == "career":
        await query.message.answer("❓ **Вопросы о карьере**\n\nЗадайте любой вопрос о карьере в IT, и я найду релевантную информацию для ответа!", parse_mode="Markdown")
    elif action == "profile":
        # Вызываем команду профиля
        await cmd_profile(query.message)
    elif action == "help":
        # Вызываем команду помощи
        await cmd_help(query.message)
    elif action == "menu":
        # Вызываем команду меню
        await cmd_menu(query.message)


@router.callback_query(F.data.startswith("prompt:"))
async def on_prompt_callback(query: types.CallbackQuery) -> None:
    """Обработчик управления промптами"""
    action = query.data.split(":", 1)[1]
    await query.answer()
    
    from app.prompts import personal_prompt_manager
    
    if action == "add":
        user_states[query.from_user.id] = {"action": "add_prompt"}
        await query.message.answer("📝 **Добавление нового промпта**\n\nОтправьте сообщение в формате:\n`ИМЯ_ПРОМПТА\nСодержание промпта`\n\nДоступные имена: RESUME_ANALYSIS, CAREER_QUESTION, INTERVIEW_QUESTION, INTERVIEW_EVALUATION, INTERVIEW_REPORT", parse_mode="Markdown")
    elif action == "edit":
        prompts = personal_prompt_manager.get_user_prompts(query.from_user.id)
        if not prompts:
            await query.message.answer("📝 Промпты не найдены")
            return
        
        # Создаём кнопки для выбора промпта для редактирования
        buttons = []
        for name in prompts.keys():
            buttons.append([InlineKeyboardButton(text=f"✏️ {name}", callback_data=f"prompt_edit:{name}")])
        
        kb = InlineKeyboardMarkup(inline_keyboard=buttons)
        await query.message.answer("Выберите промпт для редактирования:", reply_markup=kb)
    elif action == "delete":
        # Показываем только пользовательские промпты для удаления
        user_prompts = get_user_prompts(query.from_user.id)
        if not user_prompts:
            await query.message.answer("📝 У вас нет персональных промптов для удаления")
            return
        
        # Создаём кнопки для выбора промпта для удаления
        buttons = []
        for prompt in user_prompts:
            buttons.append([InlineKeyboardButton(text=f"🗑️ {prompt['prompt_name']}", callback_data=f"prompt_delete:{prompt['prompt_name']}")])
        
        kb = InlineKeyboardMarkup(inline_keyboard=buttons)
        await query.message.answer("Выберите персональный промпт для удаления:", reply_markup=kb)
    elif action == "reset":
        if personal_prompt_manager.reset_to_default(query.from_user.id):
            await query.message.answer("✅ Ваши персональные промпты сброшены к эталонным.")
        else:
            await query.message.answer("❌ Не удалось сбросить промпты. Возможно, у вас нет персональных промптов.")


@router.callback_query(F.data.startswith("prompt_edit:"))
async def on_prompt_edit_callback(query: types.CallbackQuery) -> None:
    """Обработчик редактирования промпта"""
    prompt_name = query.data.split(":", 1)[1]
    await query.answer()
    
    from app.prompts import personal_prompt_manager
    prompt_content = personal_prompt_manager.get_prompt(query.from_user.id, prompt_name)
    
    if prompt_content.startswith("Промпт"):
        await query.message.answer(f"❌ {prompt_content}")
        return
    
    user_states[query.from_user.id] = {"action": "edit_prompt", "prompt_name": prompt_name}
    await query.message.answer(
        f"✏️ **Редактирование промпта: {prompt_name}**\n\n"
        f"Текущее содержимое:\n`{prompt_content}`\n\n"
        f"Отправьте новое содержимое промпта:",
        parse_mode="Markdown"
    )


@router.callback_query(F.data.startswith("prompt_delete:"))
async def on_prompt_delete_callback(query: types.CallbackQuery) -> None:
    """Обработчик удаления промпта"""
    prompt_name = query.data.split(":", 1)[1]
    await query.answer()
    
    from app.prompts import personal_prompt_manager
    if personal_prompt_manager.delete_prompt(query.from_user.id, prompt_name):
        await query.message.answer(f"✅ Персональный промпт '{prompt_name}' успешно удалён (возвращен к эталонному)")
    else:
        await query.message.answer(f"❌ Ошибка при удалении промпта '{prompt_name}'")


@router.callback_query(F.data.startswith("answer_example:"))
async def on_answer_example_callback(query: types.CallbackQuery) -> None:
    """Обработчик кнопки 'Пример правильного ответа'"""
    try:
        _, session_id, question_num = query.data.split(":")
        session_id = int(session_id)
        question_num = int(question_num)
        
        await query.answer("🤔 Генерирую пример ответа...")
        
        # Получаем состояние сессии
        state = get_session_state(session_id)
        if not state:
            await query.message.answer("❌ Сессия интервью не найдена")
            return
        
        role = state["role"]
        current_question_text = state["current_question_text"]
        
        # Проверяем, что это текущий вопрос
        if state["current_question"] != question_num:
            await query.message.answer("❌ Это не текущий вопрос интервью")
            return
        
        # Генерируем пример ответа
        example_answer = generate_answer_example(
            role=role,
            question=current_question_text,
            user_id=query.from_user.id,
            session_id=session_id
        )
        
        # Отправляем пример ответа
        response = f"💡 **Пример правильного ответа**\n\n"
        response += f"**Вопрос:** {current_question_text}\n\n"
        response += f"**Пример ответа:**\n{example_answer}\n\n"
        response += "---\n"
        response += "💡 *Используйте этот пример как ориентир для составления своего ответа.*"
        
        await query.message.answer(response, parse_mode="Markdown")
        
        # Сохраняем сообщение
        try:
            save_message(query.from_user.id, "assistant", f"Пример ответа: {example_answer[:100]}...", session_id)
        except Exception:
            pass
            
    except Exception as e:
        await query.answer("❌ Ошибка при генерации примера ответа")
        await query.message.answer("❌ Не удалось сгенерировать пример ответа. Попробуйте позже.")


