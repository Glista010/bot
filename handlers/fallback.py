import logging

from aiogram import Router, F
from aiogram.types import Message

from keyboards import main_menu

logger = logging.getLogger(__name__)

fallback_router = Router()


@fallback_router.message(F.text.startswith("/"))
async def unknown_cmd(message: Message):
    await message.answer("Неизвестная команда! Воспользуйтесь /help")


@fallback_router.message(~F.text)
async def unknown_non_text(message: Message):
    await message.answer("Мне интересно, что вы отправили, но я могу воспринимать только текстовые команды!")


@fallback_router.message()
async def unknown_message(message: Message):
    logger.info(f"Пользователь {message.from_user.id} отправил непонятное боту сообщение типа {message.content_type}")
    await message.answer("Не понял вас. Воспользуйтесь кнопками меню или /help", reply_markup=main_menu())