import html

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext

from keyboards import SUGGEST
from states import SuggestionStates
from config import STATUS_PENDING

suggestion_router = Router()

def suggestion_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Предложить тему", callback_data="suggestion")],
        [InlineKeyboardButton(text="📋 Мои предложения", callback_data="my_topics")]
    ])


@suggestion_router.message(F.text == SUGGEST)
async def cmd_suggestions(message: Message):
    await message.answer(
        "Меню предложений:",
        reply_markup=suggestion_keyboard()
    )


@suggestion_router.callback_query(F.data == "suggestion")
async def start_suggestion(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(SuggestionStates.title)

    await callback.message.answer(
        "Введите название вашей темы:"
    )
    await callback.answer()


@suggestion_router.message(SuggestionStates.title)
async def enter_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await state.set_state(SuggestionStates.difficulty)
    await message.answer("Выберите сложность от 1 до 5:")


@suggestion_router.message(SuggestionStates.difficulty)
async def enter_difficulty(message: Message, state: FSMContext):
    if not message.text or not message.text.isdigit():
        await message.answer("Введите число от 1 до 5.")
        return

    value = int(message.text)

    if value not in range(1, 6):
        await message.answer("Допустимы значения от 1 до 5.")
        return

    await state.update_data(difficulty=value)
    await state.set_state(SuggestionStates.est_hours)

    await message.answer("Сколько часов примерно займёт проект?")


@suggestion_router.message(SuggestionStates.est_hours)
async def enter_hours(message: Message, state: FSMContext):
    if not message.text or not message.text.isdigit():
        await message.answer("Введите целое положительное число.")
        return

    hours = int(message.text)

    await state.update_data(est_hours=hours)
    await state.set_state(SuggestionStates.description)

    await message.answer("Введите описание проекта:")


@suggestion_router.message(SuggestionStates.description)
async def enter_description(message: Message, state: FSMContext):
    await state.update_data(topic_description=message.text.strip())
    await state.set_state(SuggestionStates.areas)

    await message.answer(
        "Введите области проекта через запятую.\n"
        "Используйте названия из каталога областей."
    )


@suggestion_router.message(SuggestionStates.areas)
async def enter_areas(message: Message, state: FSMContext):
    await state.update_data(areas=message.text.strip())
    await state.set_state(SuggestionStates.directions)

    await message.answer(
        "Введите направления проекта через запятую."
    )


@suggestion_router.message(SuggestionStates.directions)
async def enter_directions(message: Message, state: FSMContext):
    await state.update_data(directions=message.text.strip())
    await state.set_state(SuggestionStates.skills)

    await message.answer(
        "Введите необходимые навыки через запятую."
    )


@suggestion_router.message(SuggestionStates.skills)
async def enter_skills(message: Message, state: FSMContext):
    await state.update_data(skills=message.text.strip())
    await state.set_state(SuggestionStates.tasks)

    await message.answer(
        "Введите задачи проекта, каждую с новой строки.\n\n"
        "Формат:\n"
        "! Обязательная задача\n"
        "+ Дополнительная задача"
    )


@suggestion_router.message(SuggestionStates.tasks)
async def enter_tasks(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("Введите хотя бы одну задачу.")
        return

    tasks = []

    for line in message.text.splitlines():
        line = line.strip()

        if not line:
            continue

        if line.startswith("!"):
            tasks.append({
                "text": line[1:].strip(),
                "required": 1
            })
        elif line.startswith("+"):
            tasks.append({
                "text": line[1:].strip(),
                "required": 0
            })
        else:
            await message.answer("Каждая задача должна начинаться с ! или +.")
            return

    if not tasks or any(not task["text"] for task in tasks):
        await message.answer("Добавьте корректные задачи.")
        return

    await state.update_data(tasks=tasks)
    await state.set_state(SuggestionStates.roadmap)

    await message.answer(
        "Введите этапы Roadmap, каждый с новой строки."
    )


@suggestion_router.message(SuggestionStates.roadmap)
async def enter_roadmap(message: Message, state: FSMContext):
    steps = [
        line.strip()
        for line in (message.text or "").splitlines()
        if line.strip()
    ]

    if not steps:
        await message.answer("Введите хотя бы один этап.")
        return

    await state.update_data(roadmap=steps)
    await state.set_state(SuggestionStates.save_author)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="Да",
                callback_data="author_yes"
            ),
            InlineKeyboardButton(
                text="Нет",
                callback_data="author_no"
            )
        ]
    ])

    await message.answer(
        "Сохранять ваш Telegram ID в качестве автора темы?",
        reply_markup=keyboard
    )


@suggestion_router.callback_query(SuggestionStates.save_author, F.data.in_({"author_yes", "author_no"}))
async def choose_author(callback: CallbackQuery, state: FSMContext):
    save_author = callback.data == "author_yes"

    await state.update_data(save_author=save_author)
    await state.set_state(SuggestionStates.author_comment_choice)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Оставить комментарий", callback_data="comment_yes"),
            InlineKeyboardButton(text="Без комментария", callback_data="comment_no")
        ]
    ])

    await callback.message.answer("Хотите оставить комментарий для модератора?", reply_markup=keyboard)
    await callback.answer()


@suggestion_router.callback_query(SuggestionStates.author_comment_choice, F.data.in_({"comment_yes", "comment_no"}))
async def choose_comment(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.data == "comment_yes":
        await state.set_state(SuggestionStates.author_comment)
        await callback.message.answer(
            "Введите комментарий для модератора:"
        )
    else:
        await state.update_data(author_comment=None)
        await show_confirmation(callback.message, state)


@suggestion_router.message(SuggestionStates.author_comment)
async def enter_author_comment(message: Message, state: FSMContext):
    await state.update_data(author_comment=message.text.strip())
    await show_confirmation(message, state)


async def show_confirmation(message: Message, state: FSMContext):
    data = await state.get_data()

    text = (
        "Проверьте введённые данные:\n\n"
        f"Название: {html.escape(data['title'])}\n"
        f"Сложность: {data['difficulty']}\n"
        f"Время: {data['est_hours']} ч.\n"
        f"Описание: {html.escape(data['topic_description'])}\n"
        f"Области: {html.escape(data['areas'])}\n"
        f"Направления: {html.escape(data['directions'])}\n"
        f"Навыки: {html.escape(data['skills'])}\n"
        f"Количество задач: {len(data['tasks'])}\n"
        f"Этапов Roadmap: {len(data['roadmap'])}\n"
        f"Сохранять ID: {'Да' if data['save_author'] else 'Нет'}\n\n"
        "Отправить тему на рассмотрение?"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Отправить", callback_data="suggestion_confirm")],
        [InlineKeyboardButton(text="Отменить", callback_data="suggestion_cancel")]
    ])

    await state.set_state(SuggestionStates.confirmation)
    await message.answer(
        text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@suggestion_router.callback_query(SuggestionStates.confirmation, F.data == "suggestion_cancel")
async def cancel_suggestion(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Создание темы отменено.")
    await callback.answer()


@suggestion_router.callback_query(SuggestionStates.confirmation, F.data == "suggestion_confirm")
async def confirm_suggestion(callback: CallbackQuery, state: FSMContext, db):
    data = await state.get_data()
    author_id = callback.from_user.id if data["save_author"] else None
    try:
        async with db.execute(
            """
            INSERT INTO topics (
                title, author_id, author_comment,
                difficulty, est_hours, topic_description,
                topic_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["title"],
                author_id,
                data.get("author_comment"),
                data["difficulty"],
                data["est_hours"],
                data["topic_description"],
                STATUS_PENDING
            )
        ) as cursor:
            topic_id = cursor.lastrowid

        for table, relation, key in [
            ("areas", "topic_areas", "areas"),
            ("directions", "topic_directions", "directions"),
            ("skills", "topic_skills", "skills")
        ]:
            names = [
                name.strip()
                for name in data[key].split(",")
                if name.strip()
            ]

            for name in names:
                async with db.execute(
                    f"SELECT id FROM {table} WHERE name = ? COLLATE NOCASE",
                    (name,)
                ) as cursor:
                    row = await cursor.fetchone()

                if row is None:
                    raise ValueError(f"Неизвестное значение: {name}")

                id_column = {
                    "areas": "area_id",
                    "directions": "direction_id",
                    "skills": "skill_id"
                }[table]

                await db.execute(
                    f"INSERT INTO {relation} (topic_id, {id_column}) "
                    f"VALUES (?, ?)",
                    (topic_id, row["id"])
                )

        for task in data["tasks"]:
            await db.execute(
                """
                INSERT INTO tasks (topic_id, task_text, is_required)
                VALUES (?, ?, ?)
                """,
                (topic_id, task["text"], task["required"])
            )

        for number, step in enumerate(data["roadmap"], start=1):
            await db.execute(
                """
                INSERT INTO roadmap_steps (
                    topic_id, step_number, step_text, is_required
                )
                VALUES (?, ?, ?, 1)
                """,
                (topic_id, number, step)
            )

        await db.commit()

    except Exception:
        await db.rollback()
        await callback.answer(
            "Не удалось сохранить тему. Проверьте введённые данные.",
            show_alert=True
        )
        return

    await state.clear()

    await callback.message.answer(
        "✅ Тема успешно отправлена на рассмотрение!"
    )
    await callback.answer()