from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from config import ADMIN_IDS
from keyboards import TopicEditMenu, TopicEdit, EditToggle, edit_begin_keyboard, edit_toggable_keyboard, TopicDelete, delete_confirm_keyboard
from telegram_utils import safe_edit
from states import OrderStates
from db.queries import edit_in_topic, get_something

EDIT_LIST = {
    "title": "Название темы",
    "author_comment": "Комментарии автора",
    "difficulty": "Сложность темы",
    "est_hours": "Время на работу",
    "topic_description": "Описание темы",
    "topic_status": "Статус темы",
    "moderator_comment": "Комментарий модератора",
    "areas": "Области темы",
    "directions": "Направления темы",
    "skills": "Навыки для темы",
    "tasks": "Задачи темы",
    "roadmap_steps": "Roadmap темы"
}

TOGGLE_OPTIONS = {
    "difficulty": [(1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5")],
    "topic_status": [(0, "Тема на рассмотрении"), (1, "Опубликованная тема"), (2, "Отказано в публиковании")]
}

edit_router = Router()


@edit_router.callback_query(TopicEditMenu.filter())
async def edit_begin(callback: CallbackQuery, callback_data: TopicEditMenu):
    await callback.answer()
    keyboard = edit_begin_keyboard(EDIT_LIST, callback_data.id, callback_data.user_status)
    await safe_edit(callback, "Параметры для редактирования", reply_markup=keyboard)


@edit_router.callback_query(TopicEdit.filter())
async def edit_object(callback: CallbackQuery, callback_data: TopicEdit, state: FSMContext, db):
    if callback_data.object in ["title", "author_comment", "topic_description", "moderator_comment", "est_hours"]:
        await state.update_data(edit_topic_id=callback_data.id, edit_key=callback_data.object)
        await state.set_state(OrderStates.waiting_edit)
        await callback.message.answer(f"Введите новое значение для \"{callback_data.object}\"")
        await callback.answer()
    elif callback_data.object in ["difficulty", "topic_status"]:
        parametr = await get_something(db, callback_data.id, callback_data.object)
        keyboard = edit_toggable_keyboard(TOGGLE_OPTIONS[callback_data.object], parametr, callback_data.id)
        await safe_edit(callback, "Параметры для редактирования", reply_markup=keyboard)


@edit_router.message(OrderStates.waiting_edit, F.text)
async def waiting_edit(message: Message, db, state: FSMContext):
    data = await state.get_data()
    topic_id = data.pop("edit_topic_id")
    key = data.pop("edit_key")
    await state.set_data(data)
    await state.set_state(None)
    await edit_in_topic(db, topic_id, key, message.text)
    await message.answer("Обновлено")


@edit_router.callback_query(F.data.startswith("delete_request:"))
async def delete_request(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    topic_id = int(callback.data.split(":")[1])

    await callback.message.edit_text(
        "Вы действительно хотите удалить эту тему?\n"
        "Это действие нельзя отменить.",
        reply_markup=delete_confirm_keyboard(topic_id)
    )
    await callback.answer()


@edit_router.callback_query(TopicDelete.filter())
async def delete_topic(callback: CallbackQuery, callback_data: TopicDelete, db):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return
    async with db.execute("DELETE FROM topics WHERE id = ?", (callback_data.id,)) as cursor:
        deleted = cursor.rowcount
    await db.commit()
    if not deleted:
        await callback.answer("Тема уже удалена", show_alert=True)
        return
    await callback.message.edit_text("Тема успешно удалена.")
    await callback.answer()

@edit_router.callback_query(F.data == "delete_cancel")
async def cancel_delete(callback: CallbackQuery):
    await callback.message.edit_text("Удаление отменено.")
    await callback.answer()