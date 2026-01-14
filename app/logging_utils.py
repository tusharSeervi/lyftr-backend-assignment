"""
Structured JSON logging utilities.
"""
import json
import logging
import sys
import uuid
from datetime import datetime, timezone
from typing import Optional
from contextvars import ContextVar

from .config import get_settings

request_id_var: ContextVar[str] = ContextVar("request_id", default="")


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "level": record.levelname, "message": record.getMessage()}
        request_id = request_id_var.get()
        if request_id:
            log_entry["request_id"] = request_id
        for key in ["method", "path", "status", "latency_ms", "message_id", "dup", "result"]:
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)
        return json.dumps(log_entry)


def setup_logging():
    settings = get_settings()
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    log_level = getattr(logging, settings.log_level, logging.INFO)
    handler.setLevel(log_level)
    root_logger.setLevel(log_level)
    root_logger.addHandler(handler)
    return root_logger


def get_logger(name: str = __name__) -> logging.Logger:
    return logging.getLogger(name)


def generate_request_id() -> str:
    return str(uuid.uuid4())[:8]


def log_request(logger: logging.Logger, method: str, path: str, status: int, latency_ms: float, message_id: Optional[str] = None, dup: Optional[bool] = None, result: Optional[str] = None):
    extra = {"method": method, "path": path, "status": status, "latency_ms": round(latency_ms, 2)}
    if message_id is not None:
        extra["message_id"] = message_id
    if dup is not None:
        extra["dup"] = dup
    if result is not None:
        extra["result"] = result
    logger.info(f"{method} {path} {status}", extra=extra)
