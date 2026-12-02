import html
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext

from db.queries import count_topics, how_many_pages, get_topics_page, get_topic_info, add_favorite, remove_favorite, is_favorite, get_random
from config import PAGE_SIZE, ADMIN_IDS, STATUS_PUBLISHED, STATUS_PENDING, STATUS_REJECTED
from keyboards import CATALOG, TopicOpen, CatalogPage, TopicSave, TopicEditMenu, topics_keyboard, AdminStatusToggle, admin_status_keyboard
from filters_state import get_user_filter, has_active_filter, save_user_filter
from telegram_utils import safe_edit

catalog_router = Router()


@catalog_router.callback_query(F.data == "admin_catalog")
async def admin_catalog(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    filters = await get_user_filter(state)
    await callback.message.edit_reply_markup(reply_markup=admin_status_keyboard(filters.get("statuses", [0, 1, 2])))
    await callback.answer()


@catalog_router.callback_query(AdminStatusToggle.filter())
async def admin_toggle_status(callback: CallbackQuery, callback_data: AdminStatusToggle, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    filters = await get_user_filter(state)
    statuses = filters.get("statuses", [0, 1, 2])
    if callback_data.status in statuses:
        statuses.remove(callback_data.status)
    else:
        statuses.append(callback_data.status)

    filters["statuses"] = statuses
    await save_user_filter(state, filters)
    await callback.message.edit_reply_markup(reply_markup=admin_status_keyboard(statuses))
    await callback.answer()


@catalog_router.message(F.text == CATALOG)
async def cmd_catalog(message: Message, db, state: FSMContext):
    filters = await get_user_filter(state)
    text, keyboard = await catalog_keyboard(db, 1, filters)
    await message.answer(text, reply_markup=keyboard)


@catalog_router.callback_query(CatalogPage.filter(F.status == STATUS_PUBLISHED))
async def open_page_button(callback: CallbackQuery, callback_data: CatalogPage, db, state: FSMContext):
    await callback.answer()
    filters = await get_user_filter(state)
    text, keyboard = await catalog_keyboard(db, callback_data.page, filters)
    await safe_edit(callback, text, reply_markup=keyboard)


@catalog_router.callback_query(TopicOpen.filter())
async def topic_open_button(callback: CallbackQuery, callback_data: TopicOpen, db, state: FSMContext):
    filters = await get_user_filter(state)
    if callback_data.id == -1:
        current_id = await get_random(db, filters)
    else:
        current_id = callback_data.id
    topic = await get_topic_info(db, current_id, callback_data.status)
    if topic is None:
        await callback.answer("Эта тема больше недоступна", show_alert=True)
    else:
        await callback.answer()
        topic_info, tasks, steps, areas, directions, skills = topic
        text = format_topic(topic_info, tasks, steps, areas, directions, skills)
        keyboard = InlineKeyboardBuilder()
        if callback.from_user.id in ADMIN_IDS or callback_data.status != STATUS_PUBLISHED:
            user_status = 1 if callback.from_user.id in ADMIN_IDS else 0
            keyboard.row(InlineKeyboardButton(text="Редактировать🛠", callback_data=TopicEditMenu(id=current_id, user_status=user_status).pack()))
        if callback_data.status == STATUS_PUBLISHED:
            if await is_favorite(db, current_id, callback.from_user.id):
                keyboard.row(InlineKeyboardButton(text="Убрать из избранного❌", callback_data=TopicSave(topic_id=current_id, action="remove").pack()))
            else:
                keyboard.row(InlineKeyboardButton(text="Добавить в избранное🌟", callback_data=TopicSave(topic_id=current_id, action="add").pack()))
            keyboard.row(InlineKeyboardButton(text="<- Назад", callback_data=CatalogPage(page=callback_data.page, status=STATUS_PUBLISHED).pack()))
        elif callback_data.status == STATUS_PENDING:
            keyboard.row(InlineKeyboardButton(text="<- Назад", callback_data=CatalogPage(page=callback_data.page, status=STATUS_PENDING).pack()))
        else:
            keyboard.row(InlineKeyboardButton(text="<- Назад", callback_data=CatalogPage(page=callback_data.page, status=STATUS_REJECTED).pack()))
        await safe_edit(callback, text, reply_markup=keyboard.as_markup(), parse_mode="HTML")


@catalog_router.callback_query(TopicSave.filter())
async def favorite_button(callback: CallbackQuery, callback_data: TopicSave, db):
    if callback_data.action == "add":
        await add_favorite(db, callback_data.topic_id, callback.from_user.id)
        new_text = "Убрать из избранного❌"
        new_action = "remove"
        alert_text = "Тема добавлена в избранное"
    elif callback_data.action == "remove":
        await remove_favorite(db, callback_data.topic_id, callback.from_user.id)
        new_text = "Добавить в избранное🌟"
        new_action = "add"
        alert_text = "Тема удалена из избранного"
    else:
        await callback.answer("Ошибка получения запроса")
        return
    
    new_cb_data = TopicSave(action=new_action, topic_id=callback_data.topic_id).pack()
    keyboard = [
        [
            btn.model_copy(update={"text": new_text, "callback_data": new_cb_data})
            if btn.callback_data == callback.data
            else btn
            for btn in row
        ]
        for row in callback.message.reply_markup.inline_keyboard
    ]
    await callback.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard))
    await callback.answer(alert_text)


@catalog_router.callback_query(F.data == "noop")
async def noop_button(callback: CallbackQuery):
    await callback.answer()


async def catalog_keyboard(db, current_page, filters):
    keyboard = InlineKeyboardBuilder()
    total_topics = await count_topics(db, filters)
    if total_topics < 1: 
        if has_active_filter(filters):
            keyboard.row(InlineKeyboardButton(text="Фильтры⚙️", callback_data="open_filters"))
            text = "По выбранным фильтрам не найдено тем"
            if (filters["query"].strip()) != "":
                text = "\n".join([text, f"Или попробуйте другой запрос, не \"{filters["query"]}\""])
                keyboard.row(InlineKeyboardButton(text="Очистить поисковой запрос", callback_data="clean_search"))
            return text, keyboard.as_markup()
        return "В каталоге пока нет тем", None
    
    total_pages = how_many_pages(total_topics, PAGE_SIZE)
    if current_page < 1:
        current_page = 1
    elif current_page > total_pages:
        current_page = total_pages

    current_rows = await get_topics_page(db, current_page, PAGE_SIZE, filters)
    text = f"Каталог тем, стр. {current_page} из {total_pages}"
    keyboard = topics_keyboard(current_rows, current_page, total_pages)
    keyboard.row(InlineKeyboardButton(text="Фильтры⚙️", callback_data="open_filters"))
    keyboard.row(InlineKeyboardButton(text="Случайная тема из списка🎲", callback_data=TopicOpen(id=-1, page=current_page, status=STATUS_PUBLISHED).pack()))
    
    if (filters["query"].strip()) != "":
        text = "\n".join([f"По запросу \"{filters["query"]}\" найдено: ", text])
        keyboard.row(InlineKeyboardButton(text="Очистить поисковой запрос", callback_data="clean_search"))
    return text, keyboard.as_markup()

def format_topic(topic_info, tasks, steps, areas, directions, skills):
    safe_title = html.escape(topic_info['title'])
    safe_diff = str(topic_info['difficulty'])
    safe_hours = str(topic_info['est_hours'])
    safe_desc = html.escape(topic_info['topic_description'])

    lines = [
        f"📌 <b>{safe_title}</b>",
        f"📊 Сложность: <b>{safe_diff}</b> | ⏱ Время: <b>~{safe_hours} ч.</b>",
        ""
    ]

    lines.append(f"🗂 <b>Области:</b> {', '.join(html.escape(a['name']) for a in areas)}")
    lines.append(f"🧭 <b>Направления:</b> {', '.join(html.escape(d['name']) for d in directions)}")
    lines.append(f"🛠 <b>Навыки:</b> {', '.join(html.escape(s['name']) for s in skills)}")

    lines.extend([
        "",
        "📖 <b>Описание:</b>",
        f"<blockquote>{safe_desc}</blockquote>"
    ])

    req_tasks = [html.escape(str(task_text)) for task_text, is_required in tasks if is_required]
    lines.extend(["", "✅ <b>Обязательные задачи:</b>"])
    lines.extend([f"• {t}" for t in req_tasks])

    opt_tasks = [html.escape(str(task_text)) for task_text, is_required in tasks if not is_required]
    if opt_tasks:
        lines.extend(["", "➕ <b>Дополнительные задачи:</b>"])
        lines.extend([f"• {t}" for t in opt_tasks])

    lines.extend(["", "🗺 <b>Роадмап:</b>"])
    for step_number, step_text, is_required in steps:
        safe_step = html.escape(step_text)
        optional_tag = "" if is_required else " <i>(необязательно)</i>"
        lines.append(f"<b>{step_number}.</b> {safe_step}{optional_tag}")

    result = "\n".join(lines)

    return result
