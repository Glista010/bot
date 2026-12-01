import logging

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards import main_menu

logger = logging.getLogger(__name__)

start_router = Router()


@start_router.message(CommandStart())
async def cmd_start(message: Message):
    logger.info("Пользователь %s вызвал команду /start", message.from_user.id)
    await message.answer(f"Привет, {message.from_user.first_name}!\nЭтот бот создан для помощи с подбором темы для проекта.", 
                        reply_markup=main_menu())