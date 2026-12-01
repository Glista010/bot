from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext

from keyboards import SEARCH
from states import OrderStates
from telegram_utils import safe_edit
from filters_state import get_user_filter, toggle_filter, save_user_filter
from handlers.catalog import catalog_keyboard

search_router = Router()


@search_router.message(F.text == SEARCH)
async def cmd_search(message: Message, db, state: FSMContext):
    await state.set_state(OrderStates.waiting_text)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Отмена", callback_data="cancel_search")]])
    await message.answer("Введите запрос: ", reply_markup=keyboard)


@search_router.callback_query(F.data == "cancel_search")
async def cancel_search(callback: CallbackQuery, db, state: FSMContext):
    await state.set_state(None)
    await safe_edit(callback, "Запрос отменен", reply_markup=None)


@search_router.callback_query(F.data == "clean_search")
async def clean_search(callback: CallbackQuery, db, state: FSMContext):
    filters = await get_user_filter(state)
    updated_filters = toggle_filter(filters, "query", "")
    await save_user_filter(state, updated_filters)
    text, keyboard = await catalog_keyboard(db, 1, updated_filters)
    await safe_edit(callback, text, reply_markup=keyboard)


@search_router.message(OrderStates.waiting_text, F.text)
async def searching(message: Message, db, state: FSMContext):
    filters = await get_user_filter(state)
    updated_filters = toggle_filter(filters, "query", message.text)
    await save_user_filter(state, updated_filters)
    await state.set_state(None)
    text, keyboard = await catalog_keyboard(db, 1, updated_filters)
    await message.answer(text, reply_markup=keyboard)