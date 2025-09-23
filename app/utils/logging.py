"""
Logging configuration and utilities.
"""
import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Any, Dict

import structlog
from structlog.stdlib import LoggerFactory

from app.core.config import settings


def setup_logging() -> None:
    """
    Setup structured logging configuration.
    """
    # Create logs directory if it doesn't exist
    log_path = Path(settings.LOG_FILE_PATH)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if settings.LOG_FORMAT == "json" 
            else structlog.dev.ConsoleRenderer(),
        ],
        context_class=dict,
        logger_factory=LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.LOG_LEVEL.upper()),
    )
    
    # Setup file handler with rotation
    if settings.LOG_FILE_PATH:
        file_handler = logging.handlers.RotatingFileHandler(
            settings.LOG_FILE_PATH,
            maxBytes=_parse_size(settings.LOG_MAX_SIZE),
            backupCount=settings.LOG_BACKUP_COUNT,
        )
        file_handler.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
        
        # Add file handler to root logger
        root_logger = logging.getLogger()
        root_logger.addHandler(file_handler)


def _parse_size(size_str: str) -> int:
    """
    Parse size string like '10MB' to bytes.
    """
    size_str = size_str.upper()
    if size_str.endswith('KB'):
        return int(size_str[:-2]) * 1024
    elif size_str.endswith('MB'):
        return int(size_str[:-2]) * 1024 * 1024
    elif size_str.endswith('GB'):
        return int(size_str[:-2]) * 1024 * 1024 * 1024
    else:
        return int(size_str)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Get a structured logger instance.
    """
    return structlog.get_logger(name)


class LoggerMixin:
    """
    Mixin class to add logging capabilities to any class.
    """
    
    @property
    def logger(self) -> structlog.stdlib.BoundLogger:
        """
        Get logger instance for this class.
        """
        return get_logger(self.__class__.__name__)


def log_function_call(func_name: str, **kwargs: Any) -> None:
    """
    Log function call with parameters.
    """
    logger = get_logger("function_call")
    logger.info(f"Calling {func_name}", **kwargs)


def log_performance(func_name: str, duration: float, **kwargs: Any) -> None:
    """
    Log performance metrics.
    """
    logger = get_logger("performance")
    logger.info(
        f"Performance: {func_name}",
        duration_seconds=duration,
        **kwargs
    )


def log_error(error: Exception, context: Dict[str, Any] = None) -> None:
    """
    Log error with context.
    """
    logger = get_logger("error")
    logger.error(
        "Error occurred",
        error_type=type(error).__name__,
        error_message=str(error),
        context=context or {},
        exc_info=error,
    )


def log_backtest_event(
    backtest_id: str,
    event_type: str,
    message: str,
    **kwargs: Any
) -> None:
    """
    Log backtest-specific events.
    """
    logger = get_logger("backtest")
    logger.info(
        message,
        backtest_id=backtest_id,
        event_type=event_type,
        **kwargs
    )


def log_strategy_event(
    strategy_name: str,
    event_type: str,
    message: str,
    **kwargs: Any
) -> None:
    """
    Log strategy-specific events.
    """
    logger = get_logger("strategy")
    logger.info(
        message,
        strategy_name=strategy_name,
        event_type=event_type,
        **kwargs
    )


def log_data_event(
    symbol: str,
    event_type: str,
    message: str,
    **kwargs: Any
) -> None:
    """
    Log data-specific events.
    """
    logger = get_logger("data")
    logger.info(
        message,
        symbol=symbol,
        event_type=event_type,
        **kwargs
    )


# Performance decorator
def log_execution_time(func):
    """
    Decorator to log function execution time.
    """
    import time
    from functools import wraps
    
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time
            log_performance(func.__name__, duration)
            return result
        except Exception as e:
            duration = time.time() - start_time
            log_performance(func.__name__, duration, error=True)
            log_error(e, {"function": func.__name__, "args": args, "kwargs": kwargs})
            raise
    
    return wrapper


# Async performance decorator
def log_async_execution_time(func):
    """
    Decorator to log async function execution time.
    """
    import time
    from functools import wraps
    
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            duration = time.time() - start_time
            log_performance(func.__name__, duration)
            return result
        except Exception as e:
            duration = time.time() - start_time
            log_performance(func.__name__, duration, error=True)
            log_error(e, {"function": func.__name__, "args": args, "kwargs": kwargs})
            raise
    
    return wrapper
