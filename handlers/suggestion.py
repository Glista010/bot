from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from keyboards import SUGGEST, CatalogPage, suggestions_keyboard, topics_keyboard
from db.queries import count_topics, get_topics_page, how_many_pages
from config import STATUS_PENDING, PAGE_SIZE, STATUS_REJECTED
from telegram_utils import safe_edit

suggestion_router = Router()

@suggestion_router.message(F.text == SUGGEST)
async def cmd_suggestions(message: Message):
    keyboard = suggestions_keyboard()
    text = "Меню предложений: "
    await message.answer(text, reply_markup=keyboard)


@suggestion_router.callback_query(CatalogPage.filter(F.status == STATUS_PENDING))
async def pending_button(callback: CallbackQuery, callback_data: CatalogPage, db):
    total_topics = await count_topics(db, {}, STATUS_PENDING, user=callback.from_user.id)
    if total_topics < 1: 
        await callback.answer("Темы на рассмотрении отсутствуют")
    else:
        topics = await get_topics_page(db, callback_data.page, PAGE_SIZE, status=STATUS_PENDING, user=callback.from_user.id)
        keyboard = topics_keyboard(topics, callback_data.page, how_many_pages(total_topics, PAGE_SIZE), STATUS_PENDING)
        await safe_edit(callback, "Темы на рассмотрении:", reply_markup=keyboard.as_markup())


@suggestion_router.callback_query(CatalogPage.filter(F.status == STATUS_REJECTED))
async def rejected_button(callback: CallbackQuery, callback_data: CatalogPage, db):
    total_topics = await count_topics(db, {}, STATUS_REJECTED, user=callback.from_user.id)
    if total_topics < 1: 
        await callback.answer("Непринятые темы отсутствуют")
    else:
        topics = await get_topics_page(db, callback_data.page, PAGE_SIZE, status=STATUS_REJECTED, user=callback.from_user.id)
        keyboard = topics_keyboard(topics, callback_data.page, how_many_pages(total_topics, PAGE_SIZE), STATUS_REJECTED)
        await safe_edit(callback, "Непринятые темы:", reply_markup=keyboard.as_markup())