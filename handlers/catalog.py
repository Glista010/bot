import html

from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext

from db.queries import (
    count_topics,
    how_many_pages,
    get_topics_page,
    get_topic_info,
    add_favorite,
    remove_favorite,
    is_favorite,
    get_random
)

from config import (
    PAGE_SIZE,
    ADMIN_IDS,
    STATUS_PUBLISHED,
    STATUS_PENDING,
    STATUS_REJECTED
)

from keyboards import (
    CATALOG,
    TopicOpen,
    CatalogPage,
    TopicSave,
    TopicEditMenu,
    AdminPage,
    AdminStatusToggle,
    MyTopicsPage,
    topics_keyboard,
    admin_status_keyboard,
    admin_topics_keyboard
)

from filters_state import get_user_filter, has_active_filter
from telegram_utils import safe_edit


catalog_router = Router()


# -------------------- Обычный каталог --------------------

@catalog_router.message(F.text == CATALOG)
async def cmd_catalog(message: Message, db, state: FSMContext):
    filters = await get_user_filter(state)

    text, keyboard = await catalog_keyboard(
        db,
        1,
        filters,
        is_admin=message.from_user.id in ADMIN_IDS
    )

    await message.answer(
        text,
        reply_markup=keyboard
    )


@catalog_router.callback_query(
    CatalogPage.filter(F.status == STATUS_PUBLISHED)
)
async def open_page_button(
    callback: CallbackQuery,
    callback_data: CatalogPage,
    db,
    state: FSMContext
):
    await callback.answer()

    filters = await get_user_filter(state)

    text, keyboard = await catalog_keyboard(
        db,
        callback_data.page,
        filters,
        is_admin=callback.from_user.id in ADMIN_IDS
    )

    await safe_edit(
        callback,
        text,
        reply_markup=keyboard
    )


# -------------------- Открытие карточки --------------------

@catalog_router.callback_query(TopicOpen.filter())
async def topic_open_button(
    callback: CallbackQuery,
    callback_data: TopicOpen,
    db,
    state: FSMContext
):
    is_admin = callback.from_user.id in ADMIN_IDS

    filters = await get_user_filter(state)

    if callback_data.id == -1:
        current_id = await get_random(db, filters)

        if current_id is None:
            await callback.answer(
                "По выбранным фильтрам тем нет",
                show_alert=True
            )
            return
    else:
        current_id = callback_data.id

    topic = await get_topic_info(
        db,
        current_id,
        callback_data.status
    )

    if topic is None:
        await callback.answer(
            "Эта тема больше недоступна",
            show_alert=True
        )
        return

    topic_info, tasks, steps, areas, directions, skills = topic

    if callback_data.status != STATUS_PUBLISHED and not is_admin:
        if topic_info["author_id"] != callback.from_user.id:
            await callback.answer(
                "У вас нет доступа к этой теме",
                show_alert=True
            )
            return

    await callback.answer()

    text = format_topic(
        topic_info,
        tasks,
        steps,
        areas,
        directions,
        skills,
        show_admin_info=is_admin,
        show_moderator_info=(
            callback_data.status != STATUS_PUBLISHED and not is_admin
        )
    )

    keyboard = InlineKeyboardBuilder()

    if is_admin:
        keyboard.row(
            InlineKeyboardButton(
                text="Редактировать 🛠",
                callback_data=TopicEditMenu(
                    id=current_id,
                    user_status=1
                ).pack()
            )
        )

    if callback_data.status == STATUS_PUBLISHED:
        if await is_favorite(db, current_id, callback.from_user.id):
            keyboard.row(
                InlineKeyboardButton(
                    text="Убрать из избранного ❌",
                    callback_data=TopicSave(
                        topic_id=current_id,
                        action="remove"
                    ).pack()
                )
            )
        else:
            keyboard.row(
                InlineKeyboardButton(
                    text="Добавить в избранное 🌟",
                    callback_data=TopicSave(
                        topic_id=current_id,
                        action="add"
                    ).pack()
                )
            )

        keyboard.row(
            InlineKeyboardButton(
                text="<- Назад",
                callback_data=CatalogPage(
                    page=callback_data.page,
                    status=STATUS_PUBLISHED
                ).pack()
            )
        )

    elif is_admin:
        keyboard.row(
            InlineKeyboardButton(
                text="<- К списку тем",
                callback_data=AdminPage(page=1).pack()
            )
        )

    else:
        keyboard.row(
            InlineKeyboardButton(
                text="<- Назад",
                callback_data=MyTopicsPage(
                    page=callback_data.page,
                    status=callback_data.status
                ).pack()
            )
        )

    await safe_edit(
        callback,
        text,
        reply_markup=keyboard.as_markup(),
        parse_mode="HTML"
    )


# -------------------- Избранное --------------------

@catalog_router.callback_query(TopicSave.filter())
async def favorite_button(
    callback: CallbackQuery,
    callback_data: TopicSave,
    db
):
    if callback_data.action == "add":
        await add_favorite(
            db,
            callback_data.topic_id,
            callback.from_user.id
        )

        new_text = "Убрать из избранного ❌"
        new_action = "remove"
        alert_text = "Тема добавлена в избранное"

    elif callback_data.action == "remove":
        await remove_favorite(
            db,
            callback_data.topic_id,
            callback.from_user.id
        )

        new_text = "Добавить в избранное 🌟"
        new_action = "add"
        alert_text = "Тема удалена из избранного"

    else:
        await callback.answer("Ошибка получения запроса")
        return

    new_cb_data = TopicSave(
        action=new_action,
        topic_id=callback_data.topic_id
    ).pack()

    keyboard = [
        [
            btn.model_copy(
                update={
                    "text": new_text,
                    "callback_data": new_cb_data
                }
            )
            if btn.callback_data == callback.data
            else btn
            for btn in row
        ]
        for row in callback.message.reply_markup.inline_keyboard
    ]

    await callback.message.edit_reply_markup(
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=keyboard
        )
    )

    await callback.answer(alert_text)


# -------------------- Администраторский каталог --------------------

@catalog_router.callback_query(F.data == "admin_catalog")
async def admin_catalog_open(
    callback: CallbackQuery,
    state: FSMContext
):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    await state.update_data(admin_statuses=[
        STATUS_PENDING,
        STATUS_PUBLISHED,
        STATUS_REJECTED
    ])

    await callback.answer()

    await safe_edit(
        callback,
        "Выберите статусы тем, которые нужно показывать:",
        reply_markup=admin_status_keyboard([
            STATUS_PENDING,
            STATUS_PUBLISHED,
            STATUS_REJECTED
        ])
    )


@catalog_router.callback_query(AdminStatusToggle.filter())
async def admin_toggle_status(
    callback: CallbackQuery,
    callback_data: AdminStatusToggle,
    state: FSMContext
):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    data = await state.get_data()

    statuses = data.get(
        "admin_statuses",
        [
            STATUS_PENDING,
            STATUS_PUBLISHED,
            STATUS_REJECTED
        ]
    )

    if callback_data.status in statuses:
        statuses.remove(callback_data.status)
    else:
        statuses.append(callback_data.status)

    statuses.sort()

    await state.update_data(admin_statuses=statuses)

    await callback.answer()

    await safe_edit(
        callback,
        "Выберите статусы тем, которые нужно показывать:",
        reply_markup=admin_status_keyboard(statuses)
    )


@catalog_router.callback_query(F.data == "admin_status_all")
async def admin_status_all(
    callback: CallbackQuery,
    state: FSMContext
):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    statuses = [
        STATUS_PENDING,
        STATUS_PUBLISHED,
        STATUS_REJECTED
    ]

    await state.update_data(admin_statuses=statuses)

    await callback.answer()

    await safe_edit(
        callback,
        "Выбраны все статусы:",
        reply_markup=admin_status_keyboard(statuses)
    )


@catalog_router.callback_query(F.data == "admin_status_menu")
async def admin_status_menu(
    callback: CallbackQuery,
    state: FSMContext
):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    data = await state.get_data()

    statuses = data.get(
        "admin_statuses",
        [
            STATUS_PENDING,
            STATUS_PUBLISHED,
            STATUS_REJECTED
        ]
    )

    await callback.answer()

    await safe_edit(
        callback,
        "Выберите статусы тем, которые нужно показывать:",
        reply_markup=admin_status_keyboard(statuses)
    )


@catalog_router.callback_query(AdminPage.filter())
async def admin_page_button(
    callback: CallbackQuery,
    callback_data: AdminPage,
    db,
    state: FSMContext
):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    data = await state.get_data()

    statuses = data.get(
        "admin_statuses",
        [
            STATUS_PENDING,
            STATUS_PUBLISHED,
            STATUS_REJECTED
        ]
    )

    if not statuses:
        await callback.answer()

        await safe_edit(
            callback,
            "Не выбрано ни одного статуса.",
            reply_markup=admin_status_keyboard(statuses)
        )
        return

    total_topics = await count_topics(
        db,
        {},
        status=statuses
    )

    if total_topics < 1:
        await callback.answer()

        await safe_edit(
            callback,
            "По выбранным статусам тем нет.",
            reply_markup=admin_status_keyboard(statuses)
        )
        return

    total_pages = how_many_pages(
        total_topics,
        PAGE_SIZE
    )

    page = max(
        1,
        min(callback_data.page, total_pages)
    )

    topics = await get_topics_page(
        db,
        page,
        PAGE_SIZE,
        status=statuses
    )

    keyboard = admin_topics_keyboard(
        topics,
        page,
        total_pages
    )

    await callback.answer()

    await safe_edit(
        callback,
        f"Управление темами: {page}/{total_pages}\n"
        f"Всего найдено: {total_topics}",
        reply_markup=keyboard
    )


# -------------------- Служебные кнопки --------------------

@catalog_router.callback_query(F.data == "noop")
async def noop_button(callback: CallbackQuery):
    await callback.answer()


# -------------------- Формирование каталога --------------------

async def catalog_keyboard(
    db,
    current_page,
    filters,
    is_admin=False
):
    keyboard = InlineKeyboardBuilder()

    total_topics = await count_topics(
        db,
        filters
    )

    if total_topics < 1:
        if has_active_filter(filters):
            keyboard.row(
                InlineKeyboardButton(
                    text="Фильтры ⚙️",
                    callback_data="open_filters"
                )
            )

            text = "По выбранным фильтрам не найдено тем."

            query = filters.get("query", "").strip()

            if query:
                text += f'\nИли попробуйте другой запрос, не "{query}"'

                keyboard.row(
                    InlineKeyboardButton(
                        text="Очистить поисковой запрос",
                        callback_data="clean_search"
                    )
                )

        else:
            text = "В каталоге пока нет тем."

        if is_admin:
            keyboard.row(
                InlineKeyboardButton(
                    text="Управление темами",
                    callback_data="admin_catalog"
                )
            )

        return text, keyboard.as_markup() if keyboard.buttons else None

    total_pages = how_many_pages(
        total_topics,
        PAGE_SIZE
    )

    current_page = max(
        1,
        min(current_page, total_pages)
    )

    current_rows = await get_topics_page(
        db,
        current_page,
        PAGE_SIZE,
        filters
    )

    text = (
        f"Каталог тем, стр. {current_page} из {total_pages}"
    )

    keyboard = topics_keyboard(
        current_rows,
        current_page,
        total_pages
    )

    keyboard.row(
        InlineKeyboardButton(
            text="Фильтры ⚙️",
            callback_data="open_filters"
        )
    )

    keyboard.row(
        InlineKeyboardButton(
            text="Случайная тема из списка 🎲",
            callback_data=TopicOpen(
                id=-1,
                page=current_page,
                status=STATUS_PUBLISHED
            ).pack()
        )
    )

    if filters.get("query", "").strip():
        text = (
            f'По запросу "{filters["query"]}" найдено:\n'
            + text
        )

        keyboard.row(
            InlineKeyboardButton(
                text="Очистить поисковой запрос",
                callback_data="clean_search"
            )
        )

    if is_admin:
        keyboard.row(
            InlineKeyboardButton(
                text="Управление темами",
                callback_data="admin_catalog"
            )
        )

    return text, keyboard.as_markup()


# -------------------- Форматирование карточки --------------------

def format_topic(
    topic_info,
    tasks,
    steps,
    areas,
    directions,
    skills,
    show_admin_info=False,
    show_moderator_info=False
):
    safe_title = html.escape(str(topic_info["title"]))
    safe_diff = str(topic_info["difficulty"])
    safe_hours = str(topic_info["est_hours"])
    safe_desc = html.escape(str(topic_info["topic_description"]))

    lines = [
        f"📌 <b>{safe_title}</b>",
        f"📊 Сложность: <b>{safe_diff}</b> | "
        f"⏱ Время: <b>~{safe_hours} ч.</b>",
        ""
    ]

    lines.append(
        f"🗂 <b>Области:</b> "
        f"{', '.join(html.escape(a['name']) for a in areas) or 'Не указаны'}"
    )

    lines.append(
        f"🧭 <b>Направления:</b> "
        f"{', '.join(html.escape(d['name']) for d in directions) or 'Не указаны'}"
    )

    lines.append(
        f"🛠 <b>Навыки:</b> "
        f"{', '.join(html.escape(s['name']) for s in skills) or 'Не указаны'}"
    )

    lines.extend([
        "",
        "📖 <b>Описание:</b>",
        f"<blockquote>{safe_desc}</blockquote>"
    ])

    req_tasks = [
        html.escape(str(task["task_text"]))
        for task in tasks
        if task["is_required"]
    ]

    opt_tasks = [
        html.escape(str(task["task_text"]))
        for task in tasks
        if not task["is_required"]
    ]

    lines.extend(["", "✅ <b>Обязательные задачи:</b>"])

    if req_tasks:
        lines.extend([f"• {task}" for task in req_tasks])
    else:
        lines.append("Не указаны")

    if opt_tasks:
        lines.extend(["", "➕ <b>Дополнительные задачи:</b>"])
        lines.extend([f"• {task}" for task in opt_tasks])

    lines.extend(["", "🗺 <b>Дорожная карта:</b>"])

    if steps:
        for step in steps:
            optional_tag = (
                ""
                if step["is_required"]
                else " <i>(необязательно)</i>"
            )

            lines.append(
                f"<b>{step['step_number']}.</b> "
                f"{html.escape(str(step['step_text']))}"
                f"{optional_tag}"
            )
    else:
        lines.append("Не указана")

    status_names = {
        STATUS_PENDING: "На рассмотрении",
        STATUS_PUBLISHED: "Опубликована",
        STATUS_REJECTED: "Отклонена"
    }

    if show_moderator_info:
        lines.extend([
            "",
            "📋 <b>Информация о рассмотрении:</b>",
            f"<b>Статус:</b> {status_names.get(topic_info['topic_status'], 'Неизвестен')}",
            "<b>Комментарий модератора:</b>",
            html.escape(topic_info["moderator_comment"] or "Модератор не оставил комментарий.")
        ])

    if show_admin_info:
        author_id = topic_info["author_id"]
        author_username = topic_info["author_username"]

        if author_id is None:
            author_text = "Не сохранялся"
        else:
            author_text = str(author_id)

            if author_username:
                author_text += f" (@{html.escape(author_username)})"

        lines.extend([
            "",
            "🔒 <b>Информация для модератора:</b>",
            f"<b>ID автора:</b> {author_text}",
            f"<b>Статус:</b> {status_names.get(topic_info['topic_status'], 'Неизвестен')}",
            f"<b>Дата создания:</b> {html.escape(str(topic_info['created_at'] or 'Неизвестна'))}",
            "",
            "<b>Комментарий автора:</b>",
            html.escape(topic_info["author_comment"] or "Не оставлен"),
            "",
            "<b>Комментарий модератора:</b>",
            html.escape(topic_info["moderator_comment"] or "Не оставлен")
        ])

    return "\n".join(lines)