"""
Custom decorators for logging, timing, and error handling
"""
import time
import functools
from typing import Any, Callable
from datetime import datetime

from .logger import get_logger

logger = get_logger()

def timer(func: Callable) -> Callable:
    """Decorator to measure execution time"""
    @functools.wraps(func)
    def wrapper_timer(*args, **kwargs):
        start_time = time.perf_counter()
        value = func(*args, **kwargs)
        end_time = time.perf_counter()
        run_time = end_time - start_time
        logger.debug(f"⏱️ {func.__name__} took {run_time:.4f} seconds")
        return value
    return wrapper_timer

def log_execution(func: Callable) -> Callable:
    """Decorator to log function execution"""
    @functools.wraps(func)
    def wrapper_log(*args, **kwargs):
        logger.debug(f"🚀 Executing {func.__name__}")
        try:
            result = func(*args, **kwargs)
            logger.debug(f"✅ Completed {func.__name__}")
            return result
        except Exception as e:
            logger.error(f"❌ Error in {func.__name__}: {str(e)}")
            raise
    return wrapper_log

def retry(max_attempts: int = 3, delay: float = 1.0):
    """Decorator to retry failed operations"""
    def decorator_retry(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper_retry(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts - 1:
                        raise
                    logger.warning(f"Retry {attempt + 1}/{max_attempts} for {func.__name__}: {str(e)}")
                    time.sleep(delay * (attempt + 1))
            return None
        return wrapper_retry
    return decorator_retry

def rate_limit(per_second: int = 2):
    """Decorator to limit function call rate"""
    last_called = {}
    
    def decorator_rate(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper_rate(*args, **kwargs):
            now = time.time()
            if func.__name__ in last_called:
                elapsed = now - last_called[func.__name__]
                min_interval = 1.0 / per_second
                if elapsed < min_interval:
                    time.sleep(min_interval - elapsed)
            last_called[func.__name__] = now
            return func(*args, **kwargs)
        return wrapper_rate
    return decorator_rate