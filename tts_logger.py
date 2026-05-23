import logging
import os

def setup_logger() -> logging.Logger:
    # Create logs directory if it doesn't exist
    os.makedirs("logs", exist_ok=True)
    
    logger = logging.getLogger("MyanmarTTS")
    
    # Only configure if no handlers exist to prevent duplicate logs
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)
        
        # File handler (captures everything, including DEBUG)
        fh = logging.FileHandler("logs/system.log", encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        
        # Console handler (captures everything for the terminal)
        ch = logging.StreamHandler()
        ch.setLevel(logging.DEBUG)
        
        # Formatter for structured logs
        formatter = logging.Formatter('%(asctime)s | %(levelname)-8s | %(filename)s:%(lineno)d | %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)
        
        logger.addHandler(fh)
        logger.addHandler(ch)
        
    return logger

logger = setup_logger()
