"""
Logging utility untuk trading bot
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from config import LOGS_DIR, LOG_LEVEL, LOG_FORMAT

def setup_logger(name: str, log_file: str = None):
    """
    Setup logger dengan console dan file handler
    
    Args:
        name: Nama logger
        log_file: Nama file log (opsional)
    
    Returns:
        Logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL))
    
    # Formatter
    formatter = logging.Formatter(LOG_FORMAT)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        log_path = LOGS_DIR / f"{log_file}_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_path, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger

# Global logger instance
def get_logger():
    """Get default logger instance"""
    return setup_logger("TradingBot", "trading_bot")