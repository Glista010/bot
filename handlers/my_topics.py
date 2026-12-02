from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import PAGE_SIZE, STATUS_PENDING, STATUS_PUBLISHED, STATUS_REJECTED
from db.queries import get_topics_page, count_topics, how_many_pages
from keyboards import TopicOpen
from telegram_utils import safe_edit

my_topics_router = Router()


STATUS_NAMES = {
    STATUS_PENDING: "На рассмотрении",
    STATUS_PUBLISHED: "Опубликована",
    STATUS_REJECTED: "Отклонена"
}


@my_topics_router.callback_query(F.data == "my_topics")
async def my_topics(callback: CallbackQuery, db):
    builder = InlineKeyboardBuilder()

    for status, name in STATUS_NAMES.items():
        builder.row(InlineKeyboardButton(text=name, callback_data=f"my_topics_{status}"))

    await callback.message.answer(
        "Ваши предложения:",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@my_topics_router.callback_query(F.data.in_({"my_topics_0", "my_topics_1", "my_topics_2"}))
async def my_topics_status(callback: CallbackQuery, db):
    status = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id

    total = await count_topics(db, status=status, user=user_id)

    if total == 0:
        await callback.answer("Тем с таким статусом нет.", show_alert=True)
        return

    topics = await get_topics_page(db, 1, PAGE_SIZE, status=status, user=user_id)

    builder = InlineKeyboardBuilder()

    for topic in topics:
        builder.row(InlineKeyboardButton(text=topic["title"], callback_data=TopicOpen(id=topic["id"], page=1,status=status).pack()))

    await safe_edit(callback, f"Ваши темы: {STATUS_NAMES[status]}", reply_markup=builder.as_markup())
    await callback.answer()