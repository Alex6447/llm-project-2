import time
import logging
from typing import Dict, List, Optional
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta
import threading

logger = logging.getLogger(__name__)


@dataclass
class LLMCall:
    """Данные о вызове LLM"""
    timestamp: datetime
    model: str
    tokens_in: int
    tokens_out: int
    latency_ms: float
    status: str  # 'success', 'error', 'timeout'
    error: Optional[str] = None
    user_id: Optional[int] = None
    session_id: Optional[int] = None


class LLMMonitor:
    """Мониторинг вызовов LLM с агрегацией метрик"""
    
    def __init__(self, window_minutes: int = 15):
        self.window_minutes = window_minutes
        self.calls: deque = deque()
        self.lock = threading.Lock()
    
    def record_call(self, call: LLMCall) -> None:
        """Записать вызов LLM"""
        with self.lock:
            self.calls.append(call)
            # Удаляем старые вызовы за пределами окна
            cutoff_time = datetime.now() - timedelta(minutes=self.window_minutes)
            while self.calls and self.calls[0].timestamp < cutoff_time:
                self.calls.popleft()
        
        # Логируем вызов
        logger.info(
            "LLM call",
            extra={
                "llm_model": call.model,
                "tokens_in": call.tokens_in,
                "tokens_out": call.tokens_out,
                "latency_ms": call.latency_ms,
                "status": call.status,
                "error": call.error,
                "user_id": call.user_id,
                "session_id": call.session_id,
            }
        )
    
    def get_stats(self) -> Dict:
        """Получить статистику за окно времени"""
        with self.lock:
            if not self.calls:
                return {
                    "total_calls": 0,
                    "successful_calls": 0,
                    "error_calls": 0,
                    "timeout_calls": 0,
                    "success_rate": 0.0,
                    "avg_latency_ms": 0.0,
                    "avg_tokens_in": 0.0,
                    "avg_tokens_out": 0.0,
                    "error_rate": 0.0,
                    "window_minutes": self.window_minutes,
                    "window_start": (datetime.now() - timedelta(minutes=self.window_minutes)).strftime("%H:%M"),
                    "window_end": datetime.now().strftime("%H:%M"),
                }
            
            total_calls = len(self.calls)
            successful_calls = sum(1 for call in self.calls if call.status == 'success')
            error_calls = sum(1 for call in self.calls if call.status == 'error')
            timeout_calls = sum(1 for call in self.calls if call.status == 'timeout')
            
            total_latency = sum(call.latency_ms for call in self.calls)
            total_tokens_in = sum(call.tokens_in for call in self.calls)
            total_tokens_out = sum(call.tokens_out for call in self.calls)
            
            return {
                "total_calls": total_calls,
                "successful_calls": successful_calls,
                "error_calls": error_calls,
                "timeout_calls": timeout_calls,
                "success_rate": (successful_calls / total_calls) * 100 if total_calls > 0 else 0.0,
                "error_rate": ((error_calls + timeout_calls) / total_calls) * 100 if total_calls > 0 else 0.0,
                "avg_latency_ms": total_latency / total_calls if total_calls > 0 else 0.0,
                "avg_tokens_in": total_tokens_in / total_calls if total_calls > 0 else 0.0,
                "avg_tokens_out": total_tokens_out / total_calls if total_calls > 0 else 0.0,
                "window_minutes": self.window_minutes,
                "window_start": (datetime.now() - timedelta(minutes=self.window_minutes)).strftime("%H:%M"),
                "window_end": datetime.now().strftime("%H:%M"),
            }


# Глобальный экземпляр монитора
llm_monitor = LLMMonitor()


def record_llm_call(
    model: str,
    tokens_in: int,
    tokens_out: int,
    latency_ms: float,
    status: str,
    error: Optional[str] = None,
    user_id: Optional[int] = None,
    session_id: Optional[int] = None,
) -> None:
    """Записать вызов LLM в мониторинг"""
    call = LLMCall(
        timestamp=datetime.now(),
        model=model,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        latency_ms=latency_ms,
        status=status,
        error=error,
        user_id=user_id,
        session_id=session_id,
    )
    llm_monitor.record_call(call)


def get_llm_stats() -> Dict:
    """Получить статистику LLM"""
    return llm_monitor.get_stats()

