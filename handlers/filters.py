from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from filters_state import get_user_filter, save_user_filter, toggle_filter, create_filter
from keyboards import FilterOpen, FilterToggle, filters_menu_keyboard, filter_keyboard
from db.queries import count_topics, get_areas, get_directions, get_skills
from db.filter_consts import STATIC_FILTERS, NUMERIC_FILTERS, ALL_FILTERS
from telegram_utils import safe_edit

filters_router = Router()

DB_FILTERS = {
    "areas": get_areas,
    "directions": get_directions,
    "skills": get_skills,
}


@filters_router.callback_query(F.data.in_({"open_filters", "reset_filters"}))
async def open_filters_menu(callback: CallbackQuery, db, state: FSMContext):
    await callback.answer()

    if callback.data == "reset_filters":
        await save_user_filter(state, create_filter())

    filters = await get_user_filter(state)
    total_topics = await count_topics(db, filters)
    keyboard = filters_menu_keyboard(filters["favorite"])

    await safe_edit(callback, f"Найдено тем: {total_topics}", reply_markup=keyboard)


@filters_router.callback_query(FilterOpen.filter())
async def open_filter(callback: CallbackQuery, callback_data: FilterOpen, db, state: FSMContext):
    await callback.answer()

    filters = await get_user_filter(state)
    keyboard = await update_keyboard(callback_data, db, filters)

    if keyboard is not None:
        await safe_edit(
            callback,
            f"Выберите {ALL_FILTERS[callback_data.name]}",
            reply_markup=keyboard
        )


@filters_router.callback_query(FilterToggle.filter())
async def toggle_filter_button(
    callback: CallbackQuery,
    db,
    callback_data: FilterToggle,
    state: FSMContext
):
    await callback.answer()

    filters = await get_user_filter(state)

    if callback_data.name in ALL_FILTERS:
        value = int(callback_data.value) if callback_data.name in NUMERIC_FILTERS else callback_data.value

        if callback_data.name == "favorite" and value == -1:
            value = callback.from_user.id

        updated_filters = toggle_filter(filters, callback_data.name, value)
        await save_user_filter(state, updated_filters)

        if callback_data.name == "favorite":
            await open_filters_menu(callback, db, state)
        else:
            keyboard = await update_keyboard(callback_data, db, updated_filters)

            await safe_edit(
                callback,
                f"Выберите {ALL_FILTERS[callback_data.name]}",
                reply_markup=keyboard
            )


async def update_keyboard(callback_data, db, filters):
    raw_selected = filters.get(callback_data.name, [])
    selected = [raw_selected] if isinstance(raw_selected, str) else raw_selected

    if callback_data.name in STATIC_FILTERS:
        config = STATIC_FILTERS[callback_data.name]

        keyboard = filter_keyboard(
            callback_data.name,
            config["options"],
            selected,
            config["columns"]
        )

    elif callback_data.name in DB_FILTERS:
        rows = await DB_FILTERS[callback_data.name](db)
        keyboard = filter_keyboard(callback_data.name, rows, selected, 1)

    else:
        return None

    return keyboard