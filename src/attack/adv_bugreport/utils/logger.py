import logging
import os

# Create a logs directory if it doesn't exist
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(LOG_DIR, "app.log")

# Get log level from environment (default: DEBUG)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

def get_logger(name="app"):
    """Creates and configures a logger with a dynamic log level."""
    logger = logging.getLogger(name)
    
    if not logger.hasHandlers():  # Avoid duplicate handlers
        log_level = getattr(logging, LOG_LEVEL, logging.DEBUG)  # Fallback to DEBUG if invalid
        logger.setLevel(log_level)

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        # File handler
        file_handler = logging.FileHandler(LOG_FILE, mode="a")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(console_formatter)
        logger.addHandler(file_handler)

    return logger

logger = get_logger()
