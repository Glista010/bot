from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton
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

class AdminStatusToggle(CallbackData, prefix="astatus"):
    status: int

class TopicDelete(CallbackData, prefix="topic_delete"):
    id: int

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
        keyboard.row(InlineKeyboardButton(text=text, callback_data=TopicOpen(id=topic["id"], page=current_page, status=status).pack()))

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
    keyboard.row(InlineKeyboardButton(text="Показать", callback_data=CatalogPage(page=1, status=STATUS_PUBLISHED).pack()))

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

    keyboard.row(InlineKeyboardButton(text="Список тем на рассмотрении", callback_data=CatalogPage(page=1, status=STATUS_PENDING).pack()))
    keyboard.row(InlineKeyboardButton(text="Список отколненных тем", callback_data=CatalogPage(page=1, status=STATUS_REJECTED).pack()))
    keyboard.row(InlineKeyboardButton(text="Предложить тему", callback_data="suggestion"))

    return keyboard.as_markup()

def edit_begin_keyboard(options, topic_id, user_status):
    keyboard = InlineKeyboardBuilder()
    for object in options:
        if not (user_status == 1 and object == "author_comment") and not (user_status == 0  and object not in ["moderator_comment", "topic_status"]):
            keyboard.row(InlineKeyboardButton(text=options[object], callback_data=TopicEdit(id=topic_id, object=object).pack()))
    return keyboard.as_markup()

def edit_toggable_keyboard(options, check, id):
    keyboard = InlineKeyboardBuilder()
    for value, label in options:
        prefix = "✅ " if value == check else ""
        keyboard.row(InlineKeyboardButton(text=f"{prefix}{label}", callback_data=EditToggle(id=id, object=label, value=value).pack()))

def admin_status_keyboard(selected):
    keyboard = InlineKeyboardBuilder()

    options = [(0, "На рассмотрении"), (1, "Опубликованные"), (2, "Отклонённые")]

    for status, name in options:
        prefix = "✅ " if status in selected else "❌ "
        keyboard.row(InlineKeyboardButton(text=prefix + name, callback_data=AdminStatusToggle(status=status).pack()))
    keyboard.row(InlineKeyboardButton(text="Показать каталог", callback_data="admin_catalog"))

    return keyboard.as_markup()

def delete_confirm_keyboard(topic_id):
    keyboard = InlineKeyboardBuilder()
    keyboard.row(InlineKeyboardButton(text="Да, удалить", callback_data=TopicDelete(id=topic_id).pack()))
    keyboard.row(InlineKeyboardButton(text="Отмена", callback_data="delete_cancel"))
    return keyboard.as_markup()