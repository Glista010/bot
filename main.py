import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.types import BotCommand

from config import BOT_TOKEN, PROXY, DB_PATH

from logging_setup import logging_setup

from handlers.start import start_router
from handlers.help import help_router
from handlers.fallback import fallback_router
from handlers.catalog import catalog_router
from handlers.filters import filters_router
from handlers.search import search_router
from handlers.suggestion import suggestion_router
from handlers.edit import edit_router
from handlers.my_topics import my_topics_router

from telegram_utils import UserRegistrationMiddleware

from db.database import init_db

logger = logging.getLogger(__name__)

async def main():
    logging_setup()
    db = await init_db(DB_PATH)
    try:
        session = AiohttpSession(proxy=PROXY)
        bot = Bot(token=BOT_TOKEN, session=session)
        logger.info(f"Бот {(await bot.me()).full_name} запущен!")
        await set_main_menu(bot)
        dp = Dispatcher()
        dp.include_router(start_router)
        dp.include_router(help_router)
        dp.include_router(catalog_router)
        dp.include_router(filters_router)
        dp.include_router(suggestion_router)
        dp.include_router(my_topics_router)
        dp.include_router(edit_router)
        dp.include_router(search_router)
        dp.include_router(fallback_router)
        dp.update.outer_middleware(UserRegistrationMiddleware(db))
        await dp.start_polling(bot, db=db)
    finally:
        await db.close()
        logger.info("Соединение с базой закрыто.")

async def set_main_menu(bot):
    commands = [
        BotCommand(command="start", description="Запустить бота"),
        BotCommand(command="help", description="Помощь"),
    ]
    await bot.set_my_commands(commands)

if __name__ == "__main__":
    asyncio.run(main())
    
    logger.info("Бот остановлен.")