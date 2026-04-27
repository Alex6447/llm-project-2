"""
Модели данных для STT (Speech-to-Text) модуля
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class STTConfig:
    """Конфигурация STT модели"""
    model_name: str = "base"
    language: Optional[str] = None
    task: str = "transcribe"  # transcribe или translate
    temperature: float = 0.0
    timeout_seconds: float = 30.0


@dataclass
class STTResult:
    """Результат обработки голосового сообщения"""
    text: str
    language: Optional[str] = None
    confidence: Optional[float] = None
    duration_seconds: Optional[float] = None
    model_name: str = "base"
    processing_time_ms: Optional[float] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
    
    def is_success(self) -> bool:
        """Проверяет, была ли обработка успешной"""
        return self.error is None and self.text.strip() != ""
    
    def get_accuracy_score(self) -> float:
        """Возвращает оценку точности транскрипции (0-1)"""
        if self.confidence is not None:
            return self.confidence
        # Простая эвристика на основе длины текста и времени обработки
        if self.duration_seconds and self.text:
            words_per_second = len(self.text.split()) / self.duration_seconds
            # Нормальная скорость речи ~2-3 слова в секунду
            if 1.5 <= words_per_second <= 4.0:
                return 0.8
            elif 1.0 <= words_per_second <= 5.0:
                return 0.6
            else:
                return 0.4
        return 0.5
