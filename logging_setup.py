import logging
from logging.handlers import RotatingFileHandler

from config import LOG_PATH, LOG_LEVEL

logger = logging.getLogger(__name__)

def logging_setup():
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s - %(levelname)s - [%(name)s] - %(message)s",
    handlers=[
        RotatingFileHandler(LOG_PATH, maxBytes=1024 * 1024, backupCount=5, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

def not_modified(e):
    if "not modified" in str(e):
        logger.debug(e)