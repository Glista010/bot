from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardButton
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.filters.callback_data import CallbackData

from config import STATUS_PUBLISHED, STATUS_PENDING, STATUS_REJECTED

CATALOG = "📚Каталог"
SEARCH = "🔎Поиск"
SUGGEST = "✍️Предложить тему"

class CatalogPage(CallbackData, prefix="page"):
    page: int
    status: int

class TopicOpen(CallbackData, prefix="topic_open"):
    id: int
    page: int
    status: int

class TopicSave(CallbackData, prefix="topic_save"):
    topic_id: int
    action: str

class TopicEdit(CallbackData, prefix="topic_edit"):
    id: int
    object: str

class TopicEditMenu(CallbackData, prefix="topic_edit_menu"):
    id: int
    user_status: int

class EditToggle(CallbackData, prefix="etoggle"):
    id: int
    object: str
    value: str

class FilterOpen(CallbackData, prefix="fopen"):
    name: str

class FilterToggle(CallbackData, prefix="ftoggle"):
    name: str
    value: str

class AdminPage(CallbackData, prefix="admin_page"):
    page: int

class AdminStatusToggle(CallbackData, prefix="admin_status"):
    status: int

class TopicDelete(CallbackData, prefix="topic_delete"):
    id: int

class TopicDeleteConfirm(CallbackData, prefix="topic_delete_confirm"):
    id: int
    confirm: int

class MyTopicsPage(CallbackData, prefix="my_topics"):
    page: int
    status: int

def main_menu():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=CATALOG)],
            [KeyboardButton(text=SEARCH)],
            [KeyboardButton(text=SUGGEST)]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите раздел..."
    )

    return keyboard

def topics_keyboard(topics, current_page, total_pages, status=None):
    if status is None:
        status = STATUS_PUBLISHED

    keyboard = InlineKeyboardBuilder()

    for topic in topics:
        text = f"{topic['title']} ({topic['difficulty']})"

        keyboard.row(InlineKeyboardButton(text=text, callback_data=TopicOpen(id=topic["id"], page=current_page, status=topic["topic_status"] if "topic_status" in topic.keys() else status).pack()))

    nav_buttons = []

    if current_page > 1:
        nav_buttons.append(InlineKeyboardButton(text="<-", callback_data=CatalogPage(page=current_page - 1, status=status).pack()))
    else:
        nav_buttons.append(InlineKeyboardButton(text="--", callback_data="noop"))

    nav_buttons.append(InlineKeyboardButton(text=f"{current_page}/{total_pages}", callback_data="noop"))

    if current_page < total_pages:
        nav_buttons.append(InlineKeyboardButton(text="->", callback_data=CatalogPage(page=current_page + 1, status=status).pack()))
    else:
        nav_buttons.append(InlineKeyboardButton(text="--", callback_data="noop"))

    keyboard.row(*nav_buttons)

    return keyboard


def filters_menu_keyboard(user_id):
    keyboard = InlineKeyboardBuilder()

    keyboard.row(InlineKeyboardButton(text="Сложность", callback_data=FilterOpen(name="difficulty").pack()))
    keyboard.row(InlineKeyboardButton(text="Время выполнения", callback_data=FilterOpen(name="est_hours").pack()))
    keyboard.row(InlineKeyboardButton(text="Сортировка", callback_data=FilterOpen(name="sort").pack()))
    keyboard.row(InlineKeyboardButton(text="Области", callback_data=FilterOpen(name="areas").pack()))
    keyboard.row(InlineKeyboardButton(text="Направления", callback_data=FilterOpen(name="directions").pack()))
    keyboard.row(InlineKeyboardButton(text="Навыки", callback_data=FilterOpen(name="skills").pack()))
    prefix = "✅ " if user_id != 0 else ""
    keyboard.row(InlineKeyboardButton(text=f"{prefix}Только избранные темы", callback_data=FilterToggle(name="favorite", value=str(-1)).pack()))
    keyboard.row(InlineKeyboardButton(text="Сбросить фильтры", callback_data="reset_filters"))
    keyboard.row(InlineKeyboardButton(text="Показать",callback_data=CatalogPage(page=1, status=STATUS_PUBLISHED).pack()))

    return keyboard.as_markup()

def filter_keyboard(key, options, selected_values, columns):
    keyboard = InlineKeyboardBuilder()
    for value, label in options:
        prefix = "✅ " if value in selected_values else ""
        keyboard.row(InlineKeyboardButton(text=f"{prefix}{label}", callback_data=FilterToggle(name=key, value=str(value)).pack()))
    keyboard.adjust(columns)
    keyboard.row(InlineKeyboardButton(text="← К фильтрам", callback_data="open_filters"))
    return keyboard.as_markup()

def suggestions_keyboard():
    keyboard = InlineKeyboardBuilder()

    keyboard.row(
        InlineKeyboardButton(
            text="Мои темы",
            callback_data="my_topics"
        )
    )

    keyboard.row(
        InlineKeyboardButton(
            text="Предложить тему",
            callback_data="suggestion"
        )
    )

    return keyboard.as_markup()

def yes_no_keyboard(yes_callback, no_callback):
    keyboard = InlineKeyboardBuilder()
    keyboard.row(InlineKeyboardButton(text="Да", callback_data=yes_callback), InlineKeyboardButton(text="Нет", callback_data=no_callback))
    return keyboard.as_markup()

def suggestion_confirm_keyboard():
    keyboard = InlineKeyboardBuilder()
    keyboard.row(InlineKeyboardButton(text="Отправить на рассмотрение", callback_data="suggestion_confirm"))
    keyboard.row(InlineKeyboardButton(text="Отменить", callback_data="suggestion_cancel"))
    return keyboard.as_markup()

def edit_begin_keyboard(options, topic_id, user_status):
    keyboard = InlineKeyboardBuilder()
    for object_name, label in options.items():
        keyboard.row(InlineKeyboardButton(text=label, callback_data=TopicEdit(id=topic_id, object=object_name).pack()))
    keyboard.row(InlineKeyboardButton(text="Удалить тему", callback_data=TopicDelete(id=topic_id).pack()))
    return keyboard.as_markup()


def edit_toggable_keyboard(options, check, topic_id, object_name):
    keyboard = InlineKeyboardBuilder()
    for value, label in options:
        prefix = "✅ " if str(value) == str(check) else ""
        keyboard.row(InlineKeyboardButton(text=f"{prefix}{label}", callback_data=EditToggle(id=topic_id,object=object_name, value=str(value)).pack()))
    keyboard.row(InlineKeyboardButton(text="← Назад", callback_data=TopicEditMenu(id=topic_id, user_status=1).pack()))
    return keyboard.as_markup()


def delete_confirmation_keyboard(topic_id):
    keyboard = InlineKeyboardBuilder()
    keyboard.row(InlineKeyboardButton(text="Да, удалить", callback_data=TopicDeleteConfirm(id=topic_id, confirm=1).pack()),
        InlineKeyboardButton(text="Отмена", callback_data=TopicDeleteConfirm(id=topic_id, confirm=0).pack()))
    return keyboard.as_markup()

def admin_status_keyboard(selected_statuses):
    keyboard = InlineKeyboardBuilder()
    statuses = [
        (STATUS_PENDING, "На рассмотрении"),
        (STATUS_PUBLISHED, "Опубликованные"),
        (STATUS_REJECTED, "Отклонённые")
    ]
    for status, label in statuses:
        prefix = "✅ " if status in selected_statuses else "▫️ "
        keyboard.row(InlineKeyboardButton(text=f"{prefix}{label}", callback_data=AdminStatusToggle(status=status).pack()))

    keyboard.row(InlineKeyboardButton(text="Показать темы", callback_data=AdminPage(page=1).pack()))
    keyboard.row(InlineKeyboardButton(text="Включить все статусы", callback_data="admin_status_all"))
    return keyboard.as_markup()

def admin_topics_keyboard(topics, current_page, total_pages):
    keyboard = InlineKeyboardBuilder()
    status_names = {
        STATUS_PENDING: "⏳",
        STATUS_PUBLISHED: "✅",
        STATUS_REJECTED: "❌"
    }

    for topic in topics:
        status_icon = status_names.get(topic["topic_status"], "?")
        keyboard.row(InlineKeyboardButton(text=f"{status_icon} {topic['title']} ({topic['difficulty']})", 
                                          callback_data=TopicOpen(id=topic["id"], page=current_page, status=topic["topic_status"]).pack()))

    nav_buttons = []

    if current_page > 1:
        nav_buttons.append(InlineKeyboardButton(text="<-", callback_data=AdminPage(page=current_page - 1).pack()))
    else:
        nav_buttons.append(InlineKeyboardButton(text="--", callback_data="noop"))

    nav_buttons.append(InlineKeyboardButton(text=f"{current_page}/{total_pages}", callback_data="noop"))

    if current_page < total_pages:
        nav_buttons.append(InlineKeyboardButton(text="->", callback_data=AdminPage(page=current_page + 1).pack()))
    else:
        nav_buttons.append(InlineKeyboardButton(text="--", callback_data="noop"))

    keyboard.row(*nav_buttons)

    keyboard.row(InlineKeyboardButton(text="Фильтр статусов", callback_data="admin_status_menu"))
    return keyboard.as_markup()