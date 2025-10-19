"""
Logging Configuration
Centralized logging setup for the voice assistant system.
"""

import logging
import sys
import json
from datetime import datetime
from typing import Dict, Any
import os

class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging"""
    
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 
                          'filename', 'module', 'lineno', 'funcName', 'created', 
                          'msecs', 'relativeCreated', 'thread', 'threadName', 
                          'processName', 'process', 'getMessage', 'exc_info', 
                          'exc_text', 'stack_info']:
                log_entry[key] = value
        
        return json.dumps(log_entry, ensure_ascii=False)

class VoiceAssistantFilter(logging.Filter):
    """Custom filter for voice assistant logs"""
    
    def filter(self, record):
        # Add service context
        record.service = "voice-assistant"
        record.environment = os.getenv("ENVIRONMENT", "development")
        return True

def setup_logger(name: str, level: str = None) -> logging.Logger:
    """
    Set up logger with appropriate configuration
    
    Args:
        name: Logger name
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Don't add handlers if already configured
    if logger.handlers:
        return logger
    
    # Set log level
    log_level = level or os.getenv("LOG_LEVEL", "INFO")
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    
    # Add filter
    console_handler.addFilter(VoiceAssistantFilter())
    
    # Set formatter based on environment
    if os.getenv("ENVIRONMENT") == "production":
        # Use JSON formatter in production
        formatter = JSONFormatter()
    else:
        # Use human-readable formatter in development
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Prevent duplicate logs
    logger.propagate = False
    
    return logger

def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logging.getLogger(name)

class LoggerMixin:
    """Mixin class to add logging capabilities to any class"""
    
    @property
    def logger(self) -> logging.Logger:
        """Get logger for this class"""
        return get_logger(self.__class__.__name__)

def log_function_call(func):
    """Decorator to log function calls"""
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
        
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} completed successfully")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} failed with error: {e}")
            raise
    
    return wrapper

def log_async_function_call(func):
    """Decorator to log async function calls"""
    async def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        logger.debug(f"Calling async {func.__name__} with args={args}, kwargs={kwargs}")
        
        try:
            result = await func(*args, **kwargs)
            logger.debug(f"Async {func.__name__} completed successfully")
            return result
        except Exception as e:
            logger.error(f"Async {func.__name__} failed with error: {e}")
            raise
    
    return wrapper

class PerformanceLogger:
    """Logger for performance metrics"""
    
    def __init__(self, logger_name: str = "performance"):
        self.logger = get_logger(logger_name)
    
    def log_response_time(self, operation: str, duration_ms: float, **kwargs):
        """Log response time for an operation"""
        self.logger.info(
            f"Performance metric: {operation}",
            extra={
                "metric_type": "response_time",
                "operation": operation,
                "duration_ms": duration_ms,
                **kwargs
            }
        )
    
    def log_api_call(self, service: str, endpoint: str, duration_ms: float, 
                    status_code: int = None, **kwargs):
        """Log API call performance"""
        self.logger.info(
            f"API call: {service}/{endpoint}",
            extra={
                "metric_type": "api_call",
                "service": service,
                "endpoint": endpoint,
                "duration_ms": duration_ms,
                "status_code": status_code,
                **kwargs
            }
        )
    
    def log_cache_hit(self, cache_key: str, cache_type: str):
        """Log cache hit"""
        self.logger.debug(
            f"Cache hit: {cache_type}",
            extra={
                "metric_type": "cache_hit",
                "cache_key": cache_key,
                "cache_type": cache_type
            }
        )
    
    def log_cache_miss(self, cache_key: str, cache_type: str):
        """Log cache miss"""
        self.logger.debug(
            f"Cache miss: {cache_type}",
            extra={
                "metric_type": "cache_miss",
                "cache_key": cache_key,
                "cache_type": cache_type
            }
        )

# Global performance logger instance
performance_logger = PerformanceLogger()
