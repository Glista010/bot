import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from config import (
    ADMIN_IDS,
    STATUS_PENDING,
    STATUS_PUBLISHED,
    STATUS_REJECTED
)

from keyboards import (
    TopicEditMenu,
    TopicEdit,
    EditToggle,
    TopicDelete,
    TopicDeleteConfirm,
    edit_begin_keyboard,
    edit_toggable_keyboard,
    delete_confirmation_keyboard
)

from telegram_utils import safe_edit
from states import OrderStates

from db.queries import (
    edit_in_topic,
    get_something,
    replace_topic_names,
    replace_topic_tasks,
    replace_topic_roadmap,
    delete_topic
)


logger = logging.getLogger(__name__)

edit_router = Router()


# -------------------- Параметры редактирования --------------------

EDIT_LIST = {
    "title": "Название темы",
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
    "difficulty": [
        (1, "1"),
        (2, "2"),
        (3, "3"),
        (4, "4"),
        (5, "5")
    ],

    "topic_status": [
        (STATUS_PENDING, "Тема на рассмотрении"),
        (STATUS_PUBLISHED, "Опубликованная тема"),
        (STATUS_REJECTED, "Отказано в публикации")
    ]
}


RELATION_TABLES = {
    "areas": ("areas", "topic_areas", "area_id"),
    "directions": ("directions", "topic_directions", "direction_id"),
    "skills": ("skills", "topic_skills", "skill_id")
}


def is_admin(user_id):
    return user_id in ADMIN_IDS


def parse_names(text):
    return list(dict.fromkeys(
        item.strip()
        for item in text.split(",")
        if item.strip()
    ))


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


def parse_roadmap(text):
    raw_steps = parse_required_list(text)

    return [
        (number, step_text, is_required)
        for number, (step_text, is_required)
        in enumerate(raw_steps, start=1)
    ]


# -------------------- Открытие меню редактирования --------------------

@edit_router.callback_query(TopicEditMenu.filter())
async def edit_begin(
    callback: CallbackQuery,
    callback_data: TopicEditMenu
):
    if not is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    keyboard = edit_begin_keyboard(
        EDIT_LIST,
        callback_data.id,
        callback_data.user_status
    )

    await callback.answer()

    await safe_edit(
        callback,
        "Выберите параметр для редактирования:",
        reply_markup=keyboard
    )


# -------------------- Выбор параметра --------------------

@edit_router.callback_query(TopicEdit.filter())
async def edit_object(
    callback: CallbackQuery,
    callback_data: TopicEdit,
    state: FSMContext,
    db
):
    if not is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    key = callback_data.object

    if key not in EDIT_LIST:
        await callback.answer("Неизвестный параметр", show_alert=True)
        return

    if key in TOGGLE_OPTIONS:
        parametr = await get_something(
            db,
            callback_data.id,
            key
        )

        keyboard = edit_toggable_keyboard(
            TOGGLE_OPTIONS[key],
            parametr,
            callback_data.id,
            key
        )

        await callback.answer()

        await safe_edit(
            callback,
            f"Выберите новое значение для параметра «{EDIT_LIST[key]}»:",
            reply_markup=keyboard
        )

        return

    prompts = {
        "title": "Введите новое название темы:",
        "est_hours": "Введите новое количество часов:",
        "topic_description": "Введите новое описание темы:",
        "moderator_comment": (
            "Введите новый комментарий модератора.\n"
            "Чтобы очистить комментарий, отправьте -"
        ),
        "areas": (
            "Введите новые области через запятую.\n"
            "Например: Разработка ПО, Информационная безопасность"
        ),
        "directions": (
            "Введите новые направления через запятую.\n"
            "Например: Backend, Web-разработка"
        ),
        "skills": (
            "Введите новые навыки через запятую.\n"
            "Например: Python, SQL, Git"
        ),
        "tasks": (
            "Введите новые задачи, каждую с новой строки.\n\n"
            "! — обязательная задача\n"
            "+ — дополнительная задача\n\n"
            "Чтобы очистить список, отправьте -"
        ),
        "roadmap_steps": (
            "Введите новые шаги дорожной карты, каждый с новой строки.\n\n"
            "! — обязательный шаг\n"
            "+ — дополнительный шаг\n\n"
            "Чтобы очистить список, отправьте -"
        )
    }

    await state.update_data(
        edit_topic_id=callback_data.id,
        edit_key=key
    )

    await state.set_state(OrderStates.waiting_edit)

    await callback.answer()

    await callback.message.answer(
        prompts[key]
    )


# -------------------- Сохранение текстового значения --------------------

@edit_router.message(OrderStates.waiting_edit, F.text)
async def waiting_edit(
    message: Message,
    db,
    state: FSMContext
):
    if not is_admin(message.from_user.id):
        await state.clear()
        await message.answer("Недостаточно прав.")
        return

    data = await state.get_data()

    topic_id = data.get("edit_topic_id")
    key = data.get("edit_key")

    if topic_id is None or key not in EDIT_LIST:
        await state.clear()
        await message.answer("Не удалось определить редактируемый параметр.")
        return

    value = message.text.strip()

    try:
        if key == "title":
            if len(value) < 3 or len(value) > 150:
                await message.answer(
                    "Название должно содержать от 3 до 150 символов:"
                )
                return

            await edit_in_topic(
                db,
                topic_id,
                key,
                value
            )

        elif key == "est_hours":
            try:
                hours = int(value)
            except ValueError:
                await message.answer("Введите целое число часов:")
                return

            if hours < 1 or hours > 10000:
                await message.answer(
                    "Количество часов должно быть от 1 до 10000:"
                )
                return

            await edit_in_topic(
                db,
                topic_id,
                key,
                hours
            )

        elif key == "topic_description":
            if len(value) < 10 or len(value) > 4000:
                await message.answer(
                    "Описание должно содержать от 10 до 4000 символов:"
                )
                return

            await edit_in_topic(
                db,
                topic_id,
                key,
                value
            )

        elif key == "moderator_comment":
            if value == "-":
                value = None

            elif len(value) > 2000:
                await message.answer(
                    "Комментарий не должен превышать 2000 символов:"
                )
                return

            await edit_in_topic(
                db,
                topic_id,
                key,
                value
            )

        elif key in RELATION_TABLES:
            names = [] if value == "-" else parse_names(value)

            if len(names) > 50:
                await message.answer("Можно указать не более 50 значений:")
                return

            if any(len(name) > 100 for name in names):
                await message.answer(
                    "Каждое значение должно быть не длиннее 100 символов:"
                )
                return

            table_name, link_table, link_column = RELATION_TABLES[key]

            await replace_topic_names(
                db,
                topic_id,
                table_name,
                link_table,
                link_column,
                names
            )

        elif key == "tasks":
            if value == "-":
                tasks = []
            else:
                tasks = parse_required_list(value)

            if len(tasks) > 50:
                await message.answer("Можно добавить не более 50 задач:")
                return

            if any(len(text) > 500 for text, required in tasks):
                await message.answer(
                    "Одна задача не должна превышать 500 символов:"
                )
                return

            await replace_topic_tasks(
                db,
                topic_id,
                tasks
            )

        elif key == "roadmap_steps":
            if value == "-":
                steps = []
            else:
                steps = parse_roadmap(value)

            if len(steps) > 50:
                await message.answer("Можно добавить не более 50 шагов:")
                return

            if any(len(text) > 500 for number, text, required in steps):
                await message.answer(
                    "Один шаг не должен превышать 500 символов:"
                )
                return

            await replace_topic_roadmap(
                db,
                topic_id,
                steps
            )

        else:
            await message.answer("Этот параметр нельзя редактировать.")
            return

    except Exception:
        logger.exception(
            "Ошибка редактирования темы %s, параметр %s",
            topic_id,
            key
        )

        await message.answer(
            "Не удалось сохранить изменения. Попробуйте ещё раз."
        )
        return

    await state.clear()

    await message.answer(
        "Параметр успешно обновлён."
    )


# -------------------- Переключение значений --------------------

@edit_router.callback_query(EditToggle.filter())
async def edit_toggle(
    callback: CallbackQuery,
    callback_data: EditToggle,
    db
):
    if not is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    key = callback_data.object

    if key not in TOGGLE_OPTIONS:
        await callback.answer("Недопустимый параметр", show_alert=True)
        return

    try:
        value = int(callback_data.value)

        allowed_values = [
            option[0]
            for option in TOGGLE_OPTIONS[key]
        ]

        if value not in allowed_values:
            await callback.answer("Недопустимое значение", show_alert=True)
            return

        await edit_in_topic(
            db,
            callback_data.id,
            key,
            value
        )

        keyboard = edit_toggable_keyboard(
            TOGGLE_OPTIONS[key],
            value,
            callback_data.id,
            key
        )

        await callback.answer("Параметр обновлён")

        await safe_edit(
            callback,
            "Параметр успешно обновлён. Можно выбрать другое значение:",
            reply_markup=keyboard
        )

    except Exception:
        logger.exception(
            "Ошибка переключения параметра %s темы %s",
            key,
            callback_data.id
        )

        await callback.answer(
            "Не удалось обновить параметр",
            show_alert=True
        )


# -------------------- Удаление темы --------------------

@edit_router.callback_query(TopicDelete.filter())
async def topic_delete_request(
    callback: CallbackQuery,
    callback_data: TopicDelete
):
    if not is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    await callback.answer()

    await safe_edit(
        callback,
        "Вы действительно хотите удалить эту тему?\n"
        "Все связанные с ней задачи, этапы дорожной карты, оценки и избранное также будут удалены.",
        reply_markup=delete_confirmation_keyboard(callback_data.id)
    )


@edit_router.callback_query(TopicDeleteConfirm.filter())
async def topic_delete_confirm(
    callback: CallbackQuery,
    callback_data: TopicDeleteConfirm,
    db
):
    if not is_admin(callback.from_user.id):
        await callback.answer("Недостаточно прав", show_alert=True)
        return

    if callback_data.confirm == 0:
        await callback.answer("Удаление отменено")

        await safe_edit(
            callback,
            "Удаление темы отменено."
        )
        return

    try:
        deleted = await delete_topic(
            db,
            callback_data.id
        )

    except Exception:
        logger.exception(
            "Ошибка удаления темы %s",
            callback_data.id
        )

        await callback.answer(
            "Не удалось удалить тему",
            show_alert=True
        )
        return

    await callback.answer()

    if deleted:
        await safe_edit(
            callback,
            "Тема успешно удалена."
        )
    else:
        await safe_edit(
            callback,
            "Тема уже была удалена или не существует."
        )