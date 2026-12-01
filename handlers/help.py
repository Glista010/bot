from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

help_router = Router()


@help_router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer("Бот помогает с подбором темы для проектов по программированию. Основной функционал:\n"
    "/start - начать работу с ботом\n"
    "📚Каталог - открыть каталог тем для проектов.\n"
    "🔎Поиск - искать тему по названию.\n"
    "🌟Избранное - посмотреть темы, которые ты добавил в избранное.\n"
    "🎲Случайная тема - открыть случайную тему для проекта.\n"
    "✍️Предложить тему - предложить свою тему для каталога бота.")