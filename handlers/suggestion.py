import html
import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder, InlineKeyboardButton

from keyboards import MyTopicsPage, TopicOpen

from keyboards import (
    SUGGEST,
    CatalogPage,
    suggestions_keyboard,
    topics_keyboard,
    yes_no_keyboard,
    suggestion_confirm_keyboard
)

from db.queries import (
    count_topics,
    get_topics_page,
    how_many_pages,
    add_topic
)

from config import (
    STATUS_PENDING,
    STATUS_PUBLISHED,
    STATUS_REJECTED,
    PAGE_SIZE
)

from states import SuggestionStates
from telegram_utils import safe_edit


logger = logging.getLogger(__name__)

suggestion_router = Router()


# -------------------- Меню предложений --------------------

@suggestion_router.message(F.text == SUGGEST)
async def cmd_suggestions(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "Меню предложений:",
        reply_markup=suggestions_keyboard()
    )


@suggestion_router.callback_query(F.data == "suggestion")
async def suggestion_begin(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(SuggestionStates.waiting_title)

    await callback.answer()
    await safe_edit(
        callback,
        "Введите название темы:"
    )


@suggestion_router.callback_query(F.data == "suggestion_cancel")
async def suggestion_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()

    await callback.answer("Создание темы отменено")

    await safe_edit(
        callback,
        "Создание темы отменено.",
        reply_markup=suggestions_keyboard()
    )


# -------------------- Название --------------------

@suggestion_router.message(SuggestionStates.waiting_title, F.text)
async def suggestion_title(message: Message, state: FSMContext):
    title = message.text.strip()

    if len(title) < 3 or len(title) > 150:
        await message.answer(
            "Название должно содержать от 3 до 150 символов. Попробуйте ещё раз:"
        )
        return

    await state.update_data(title=title)
    await state.set_state(SuggestionStates.waiting_difficulty)

    await message.answer(
        "Укажите сложность проекта от 1 до 5:"
    )


# -------------------- Сложность --------------------

@suggestion_router.message(SuggestionStates.waiting_difficulty, F.text)
async def suggestion_difficulty(message: Message, state: FSMContext):
    try:
        difficulty = int(message.text.strip())
    except ValueError:
        await message.answer("Введите целое число от 1 до 5:")
        return

    if difficulty < 1 or difficulty > 5:
        await message.answer("Сложность должна быть от 1 до 5:")
        return

    await state.update_data(difficulty=difficulty)
    await state.set_state(SuggestionStates.waiting_est_hours)

    await message.answer(
        "Сколько часов примерно потребуется на выполнение проекта?"
    )


# -------------------- Время --------------------

@suggestion_router.message(SuggestionStates.waiting_est_hours, F.text)
async def suggestion_est_hours(message: Message, state: FSMContext):
    try:
        est_hours = int(message.text.strip())
    except ValueError:
        await message.answer("Введите количество часов целым числом:")
        return

    if est_hours < 1 or est_hours > 10000:
        await message.answer("Количество часов должно быть от 1 до 10000:")
        return

    await state.update_data(est_hours=est_hours)
    await state.set_state(SuggestionStates.waiting_description)

    await message.answer(
        "Опишите идею проекта. Постарайтесь указать, что именно предстоит разработать:"
    )


# -------------------- Описание --------------------

@suggestion_router.message(SuggestionStates.waiting_description, F.text)
async def suggestion_description(message: Message, state: FSMContext):
    description = message.text.strip()

    if len(description) < 10 or len(description) > 4000:
        await message.answer(
            "Описание должно содержать от 10 до 4000 символов. Попробуйте ещё раз:"
        )
        return

    await state.update_data(topic_description=description)
    await state.set_state(SuggestionStates.waiting_areas)

    await message.answer(
        "Укажите области, к которым относится проект.\n"
        "Перечислите их через запятую.\n\n"
        "Например: Разработка ПО, Информационная безопасность"
    )


# -------------------- Области --------------------

def parse_names(text):
    return list(dict.fromkeys(
        item.strip()
        for item in text.split(",")
        if item.strip()
    ))


@suggestion_router.message(SuggestionStates.waiting_areas, F.text)
async def suggestion_areas(message: Message, state: FSMContext):
    areas = parse_names(message.text)

    if not areas:
        await message.answer("Укажите хотя бы одну область:")
        return

    if any(len(item) > 100 for item in areas):
        await message.answer("Название области не должно превышать 100 символов:")
        return

    await state.update_data(areas=areas)
    await state.set_state(SuggestionStates.waiting_directions)

    await message.answer(
        "Теперь укажите направления проекта через запятую.\n\n"
        "Например: Backend, Web-разработка"
    )


# -------------------- Направления --------------------

@suggestion_router.message(SuggestionStates.waiting_directions, F.text)
async def suggestion_directions(message: Message, state: FSMContext):
    directions = parse_names(message.text)

    if not directions:
        await message.answer("Укажите хотя бы одно направление:")
        return

    if any(len(item) > 100 for item in directions):
        await message.answer("Название направления не должно превышать 100 символов:")
        return

    await state.update_data(directions=directions)
    await state.set_state(SuggestionStates.waiting_skills)

    await message.answer(
        "Укажите навыки, которые понадобятся для выполнения проекта.\n"
        "Перечислите их через запятую.\n\n"
        "Например: Python, SQL, Git"
    )


# -------------------- Навыки --------------------

@suggestion_router.message(SuggestionStates.waiting_skills, F.text)
async def suggestion_skills(message: Message, state: FSMContext):
    skills = parse_names(message.text)

    if not skills:
        await message.answer("Укажите хотя бы один навык:")
        return

    if any(len(item) > 100 for item in skills):
        await message.answer("Название навыка не должно превышать 100 символов:")
        return

    await state.update_data(skills=skills)
    await state.set_state(SuggestionStates.waiting_tasks)

    await message.answer(
        "Теперь перечислите задачи проекта, каждую с новой строки.\n\n"
        "! — обязательная задача\n"
        "+ — дополнительная задача\n\n"
        "Пример:\n"
        "!Создать базу данных\n"
        "!Реализовать авторизацию\n"
        "+Добавить статистику\n\n"
        "Если хотите пропустить этот пункт, отправьте -"
    )


# -------------------- Задачи --------------------

def parse_required_list(text):
    result = []

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        if line.startswith("!"):
            is_required = 1
            line = line[1:].strip()
        elif line.startswith("+"):
            is_required = 0
            line = line[1:].strip()
        else:
            is_required = 1

        if line:
            result.append((line, is_required))

    return result


@suggestion_router.message(SuggestionStates.waiting_tasks, F.text)
async def suggestion_tasks(message: Message, state: FSMContext):
    if message.text.strip() == "-":
        tasks = []
    else:
        tasks = parse_required_list(message.text)

    if len(tasks) > 50:
        await message.answer("Можно добавить не более 50 задач:")
        return

    if any(len(text) > 500 for text, required in tasks):
        await message.answer("Одна задача не должна превышать 500 символов:")
        return

    await state.update_data(tasks=tasks)
    await state.set_state(SuggestionStates.waiting_roadmap)

    await message.answer(
        "Теперь составьте дорожную карту проекта.\n"
        "Каждый шаг укажите с новой строки.\n\n"
        "! — обязательный шаг\n"
        "+ — дополнительный шаг\n\n"
        "Если хотите пропустить этот пункт, отправьте -"
    )


# -------------------- Roadmap --------------------

@suggestion_router.message(SuggestionStates.waiting_roadmap, F.text)
async def suggestion_roadmap(message: Message, state: FSMContext):
    if message.text.strip() == "-":
        raw_steps = []
    else:
        raw_steps = parse_required_list(message.text)

    if len(raw_steps) > 50:
        await message.answer("Можно добавить не более 50 шагов:")
        return

    if any(len(text) > 500 for text, required in raw_steps):
        await message.answer("Один шаг не должен превышать 500 символов:")
        return

    steps = [
        (number, text, is_required)
        for number, (text, is_required) in enumerate(raw_steps, start=1)
    ]

    await state.update_data(roadmap_steps=steps)
    await state.set_state(SuggestionStates.waiting_author_choice)

    await message.answer(
        "Сохранять ваш Telegram ID как автора темы?",
        reply_markup=yes_no_keyboard(
            "suggestion_author_yes",
            "suggestion_author_no"
        )
    )


# -------------------- Сохранение автора --------------------

@suggestion_router.callback_query(
    SuggestionStates.waiting_author_choice,
    F.data.in_({"suggestion_author_yes", "suggestion_author_no"})
)
async def suggestion_author_choice(callback: CallbackQuery, state: FSMContext):
    author_id = callback.from_user.id if callback.data == "suggestion_author_yes" else None

    await state.update_data(author_id=author_id)
    await state.set_state(SuggestionStates.waiting_author_comment_choice)

    await callback.answer()

    await safe_edit(
        callback,
        "Хотите оставить комментарий к предложению?"
    )

    if callback.message:
        await callback.message.edit_reply_markup(
            reply_markup=yes_no_keyboard(
                "suggestion_comment_yes",
                "suggestion_comment_no"
            )
        )


# -------------------- Комментарий автора --------------------

@suggestion_router.callback_query(
    SuggestionStates.waiting_author_comment_choice,
    F.data.in_({"suggestion_comment_yes", "suggestion_comment_no"})
)
async def suggestion_comment_choice(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    if callback.data == "suggestion_comment_no":
        await state.update_data(author_comment=None)
        await show_suggestion_confirmation(callback.message, state)
        return

    await state.set_state(SuggestionStates.waiting_author_comment)

    await safe_edit(
        callback,
        "Введите комментарий к предложению:"
    )


@suggestion_router.message(SuggestionStates.waiting_author_comment, F.text)
async def suggestion_author_comment(message: Message, state: FSMContext):
    comment = message.text.strip()

    if len(comment) > 2000:
        await message.answer("Комментарий не должен превышать 2000 символов:")
        return

    await state.update_data(author_comment=comment)

    await show_suggestion_confirmation(message, state)


# -------------------- Подтверждение --------------------

async def show_suggestion_confirmation(message, state: FSMContext):
    data = await state.get_data()

    tasks_text = "\n".join(
        f"{'✅' if required else '➕'} {html.escape(text)}"
        for text, required in data.get("tasks", [])
    ) or "Не указаны"

    roadmap_text = "\n".join(
        f"{number}. {html.escape(text)}"
        for number, text, required in data.get("roadmap_steps", [])
    ) or "Не указан"

    author_text = "Да" if data.get("author_id") else "Нет"
    comment_text = html.escape(data.get("author_comment") or "Нет")

    text = (
        "Проверьте данные перед отправкой:\n\n"
        f"<b>Название:</b> {html.escape(data['title'])}\n"
        f"<b>Сложность:</b> {data['difficulty']}\n"
        f"<b>Время:</b> {data['est_hours']} ч.\n\n"
        f"<b>Описание:</b>\n{html.escape(data['topic_description'])}\n\n"
        f"<b>Области:</b> {html.escape(', '.join(data['areas']))}\n"
        f"<b>Направления:</b> {html.escape(', '.join(data['directions']))}\n"
        f"<b>Навыки:</b> {html.escape(', '.join(data['skills']))}\n\n"
        f"<b>Задачи:</b>\n{tasks_text}\n\n"
        f"<b>Дорожная карта:</b>\n{roadmap_text}\n\n"
        f"<b>Сохранить ID автора:</b> {author_text}\n"
        f"<b>Комментарий автора:</b> {comment_text}\n\n"
        "Отправить тему на рассмотрение?"
    )

    await state.set_state(SuggestionStates.waiting_confirmation)

    await message.answer(
        text,
        reply_markup=suggestion_confirm_keyboard(),
        parse_mode="HTML"
    )


@suggestion_router.callback_query(
    SuggestionStates.waiting_confirmation,
    F.data == "suggestion_confirm"
)
async def suggestion_confirm(callback: CallbackQuery, state: FSMContext, db):
    data = await state.get_data()

    topic_data = {
        "title": data["title"],
        "author_id": data.get("author_id"),
        "author_comment": data.get("author_comment"),
        "difficulty": data["difficulty"],
        "est_hours": data["est_hours"],
        "topic_description": data["topic_description"],
        "topic_status": STATUS_PENDING,
        "areas": data["areas"],
        "directions": data["directions"],
        "skills": data["skills"],
        "tasks": data.get("tasks", []),
        "roadmap_steps": data.get("roadmap_steps", [])
    }

    try:
        topic_id = await add_topic(db, topic_data)

    except Exception:
        logger.exception("Не удалось сохранить предложенную тему")

        await callback.answer(
            "Не удалось сохранить тему. Попробуйте позже.",
            show_alert=True
        )
        return

    await state.clear()
    await callback.answer("Тема отправлена на рассмотрение!")

    await safe_edit(
        callback,
        f"Тема №{topic_id} успешно отправлена на рассмотрение."
    )


# -------------------- Мои темы --------------------

@suggestion_router.callback_query(
    CatalogPage.filter(F.status == STATUS_PENDING)
)
async def pending_button(
    callback: CallbackQuery,
    callback_data: CatalogPage,
    db
):
    await show_user_topics(
        callback,
        db,
        callback_data.page,
        STATUS_PENDING
    )


@suggestion_router.callback_query(
    CatalogPage.filter(F.status == STATUS_REJECTED)
)
async def rejected_button(
    callback: CallbackQuery,
    callback_data: CatalogPage,
    db
):
    await show_user_topics(
        callback,
        db,
        callback_data.page,
        STATUS_REJECTED
    )


async def show_user_topics(callback, db, page, status):
    user_id = callback.from_user.id

    total_topics = await count_topics(
        db,
        {},
        status=status,
        user=user_id
    )

    if total_topics < 1:
        if status == STATUS_PENDING:
            text = "У вас нет тем на рассмотрении."
        else:
            text = "У вас нет отклонённых тем."

        await callback.answer()
        await safe_edit(
            callback,
            text,
            reply_markup=suggestions_keyboard()
        )
        return

    total_pages = how_many_pages(total_topics, PAGE_SIZE)

    page = max(1, min(page, total_pages))

    topics = await get_topics_page(
        db,
        page,
        PAGE_SIZE,
        status=status,
        user=user_id
    )

    keyboard = topics_keyboard(
        topics,
        page,
        total_pages,
        status
    )

    await callback.answer()

    if status == STATUS_PENDING:
        text = f"Ваши темы на рассмотрении: {page}/{total_pages}"
    else:
        text = f"Ваши отклонённые темы: {page}/{total_pages}"

    await safe_edit(
        callback,
        text,
        reply_markup=keyboard.as_markup()
    )

@suggestion_router.callback_query(F.data == "my_topics")
async def my_topics_menu(callback: CallbackQuery):
    keyboard = InlineKeyboardBuilder()

    keyboard.row(
        InlineKeyboardButton(
            text="⏳ На рассмотрении",
            callback_data=MyTopicsPage(
                page=1,
                status=STATUS_PENDING
            ).pack()
        )
    )

    keyboard.row(
        InlineKeyboardButton(
            text="✅ Опубликованные",
            callback_data=MyTopicsPage(
                page=1,
                status=1
            ).pack()
        )
    )

    keyboard.row(
        InlineKeyboardButton(
            text="❌ Отклонённые",
            callback_data=MyTopicsPage(
                page=1,
                status=STATUS_REJECTED
            ).pack()
        )
    )

    await callback.answer()

    await safe_edit(
        callback,
        "Выберите статус своих тем:",
        reply_markup=keyboard.as_markup()
    )


@suggestion_router.callback_query(MyTopicsPage.filter())
async def my_topics_page(
    callback: CallbackQuery,
    callback_data: MyTopicsPage,
    db
):
    user_id = callback.from_user.id
    status = callback_data.status

    total_topics = await count_topics(
        db,
        {},
        status=status,
        user=user_id
    )

    if total_topics < 1:
        keyboard = InlineKeyboardBuilder()

        keyboard.row(
            InlineKeyboardButton(
                text="← К моим темам",
                callback_data="my_topics"
            )
        )

        await callback.answer()

        await safe_edit(
            callback,
            "Тем с таким статусом пока нет.",
            reply_markup=keyboard.as_markup()
        )
        return

    total_pages = how_many_pages(total_topics, PAGE_SIZE)
    page = max(1, min(callback_data.page, total_pages))

    topics = await get_topics_page(
        db,
        page,
        PAGE_SIZE,
        status=status,
        user=user_id
    )

    keyboard = InlineKeyboardBuilder()

    for topic in topics:
        keyboard.row(
            InlineKeyboardButton(
                text=f"{topic['title']} ({topic['difficulty']})",
                callback_data=TopicOpen(
                    id=topic["id"],
                    page=page,
                    status=status
                ).pack()
            )
        )

    nav_buttons = []

    if page > 1:
        nav_buttons.append(
            InlineKeyboardButton(
                text="<-",
                callback_data=MyTopicsPage(
                    page=page - 1,
                    status=status
                ).pack()
            )
        )
    else:
        nav_buttons.append(
            InlineKeyboardButton(
                text="--",
                callback_data="noop"
            )
        )

    nav_buttons.append(
        InlineKeyboardButton(
            text=f"{page}/{total_pages}",
            callback_data="noop"
        )
    )

    if page < total_pages:
        nav_buttons.append(
            InlineKeyboardButton(
                text="->",
                callback_data=MyTopicsPage(
                    page=page + 1,
                    status=status
                ).pack()
            )
        )
    else:
        nav_buttons.append(
            InlineKeyboardButton(
                text="--",
                callback_data="noop"
            )
        )

    keyboard.row(*nav_buttons)

    keyboard.row(
        InlineKeyboardButton(
            text="← К статусам",
            callback_data="my_topics"
        )
    )

    status_names = {
        STATUS_PENDING: "На рассмотрении",
        STATUS_PUBLISHED: "Опубликованные",
        STATUS_REJECTED: "Отклонённые"
    }

    await callback.answer()

    await safe_edit(
        callback,
        f"Мои темы: {status_names[status]}\n"
        f"Страница {page} из {total_pages}",
        reply_markup=keyboard.as_markup()
    )