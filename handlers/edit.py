from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from keyboards import TopicEditMenu, TopicEdit, EditToggle, edit_begin_keyboard, edit_toggable_keyboard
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
        parametr = get_something(db, callback_data.id, callback_data.object)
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


@edit_router.callback_query(EditToggle.filter())
async def searching(callback: CallbackQuery, callback_data: EditToggle, db):
    await callback.answer()
    await edit_in_topic(db, callback_data.id, callback_data.object, callback_data.value)
    
