"""
Модуль для обработки голосовых сообщений (Speech-to-Text)
"""

from .client import STTClient
from .models import STTResult, STTConfig

__all__ = ["STTClient", "STTResult", "STTConfig"]
