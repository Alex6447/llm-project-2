import json
import logging
from logging.handlers import RotatingFileHandler


def setup_logging(log_level: str, log_file_path: str) -> logging.Logger:
    logger = logging.getLogger("app")
    logger.setLevel(log_level)

    class JsonFormatter(logging.Formatter):
        def format(self, record: logging.LogRecord) -> str:
            payload = {
                "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
                "level": record.levelname,
                "event": getattr(record, "event", record.getMessage()),
                "request_id": getattr(record, "request_id", None),
                "user_id": getattr(record, "user_id", None),
                "session_id": getattr(record, "session_id", None),
                "llm_model": getattr(record, "llm_model", None),
                "tokens_in": getattr(record, "tokens_in", None),
                "tokens_out": getattr(record, "tokens_out", None),
                "latency_ms": getattr(record, "latency_ms", None),
                "status": getattr(record, "status", None),
                "error": getattr(record, "error", None),
            }
            return json.dumps(payload, ensure_ascii=False)

    fmt = JsonFormatter()
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    fh = RotatingFileHandler(log_file_path, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8")
    fh.setFormatter(fmt)

    logger.handlers.clear()
    logger.addHandler(sh)
    logger.addHandler(fh)
    logger.propagate = False
    return logger


