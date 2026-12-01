import os
import logging

from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

#Размер страницы в темах
PAGE_SIZE = 5

#Значения статусов тем
STATUS_PENDING = 0
STATUS_PUBLISHED = 1
STATUS_REJECTED = 2

#Пути до файлов
DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).resolve().parent / "bot.db"))
LOG_PATH = Path(os.getenv("LOG_PATH", "logs/bot.log"))
if not LOG_PATH.is_absolute():
    LOG_PATH = Path(__file__).resolve().parent / LOG_PATH

#Получение токена бота
if (BOT_TOKEN := os.getenv("BOT_TOKEN", "").strip()) == "":
    raise RuntimeError("Не удалось считать токен из .env в BOT_TOKEN!")

#Получение списка администраторов
ADMIN_IDS = set()
admins = os.getenv("ADMIN_IDS", "").split(',')
for s in admins:
    s = s.strip()
    if (s == ""):
        continue
    try:
        ADMIN_IDS.add(int(s))
    except ValueError:
        raise ValueError("Некорректное значение(значения) ID админов!")

#Настройка прокси
PROXY = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy") or None

#Получение уровня логирования
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").strip().upper()
if hasattr(logging, LOG_LEVEL):
    LOG_LEVEL = getattr(logging, LOG_LEVEL)
else:
    raise ValueError("Недопустимые значения для уровня логирования! Попробуйте: DEBUG, INFO, WARNING, ERROR, CRITICAL")
