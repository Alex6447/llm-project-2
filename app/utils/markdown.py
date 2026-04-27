"""
Утилиты для работы с Markdown в Telegram
"""

import re


def escape_markdown(text: str) -> str:
    """
    Экранирует специальные символы Markdown для Telegram
    
    Специальные символы в MarkdownV2:
    _ * [ ] ( ) ~ ` > # + - = | { } . !
    """
    if not text:
        return ""
    
    # Символы, которые нужно экранировать в MarkdownV2
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    
    escaped_text = text
    for char in special_chars:
        escaped_text = escaped_text.replace(char, f'\\{char}')
    
    return escaped_text


def format_bold(text: str) -> str:
    """Форматирует текст как жирный"""
    return f"*{escape_markdown(text)}*"


def format_italic(text: str) -> str:
    """Форматирует текст как курсив"""
    return f"_{escape_markdown(text)}_"


def format_code(text: str) -> str:
    """Форматирует текст как код"""
    return f"`{escape_markdown(text)}`"


def format_code_block(text: str, language: str = "") -> str:
    """Форматирует текст как блок кода"""
    return f"```{language}\n{text}\n```"
