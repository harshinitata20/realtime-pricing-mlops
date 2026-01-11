"""
Logging utilities for PriceSurge-X
"""
import sys
from pathlib import Path
from loguru import logger
from datetime import datetime

# Remove default handler
logger.remove()

# Console handler with custom format
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    colorize=True
)

# File handler for all logs
log_dir = Path(__file__).parent.parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

logger.add(
    log_dir / f"pricesurge_{datetime.now().strftime('%Y%m%d')}.log",
    rotation="500 MB",
    retention="30 days",
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
)

# Error file handler
logger.add(
    log_dir / f"pricesurge_errors_{datetime.now().strftime('%Y%m%d')}.log",
    rotation="100 MB",
    retention="90 days",
    level="ERROR",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
)

__all__ = ['logger']
