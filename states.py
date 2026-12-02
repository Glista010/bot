from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    waiting_text = State()
    waiting_edit = State()


class SuggestionStates(StatesGroup):
    title = State()
    difficulty = State()
    est_hours = State()
    description = State()
    areas = State()
    directions = State()
    skills = State()
    tasks = State()
    roadmap = State()
    save_author = State()
    author_comment_choice = State()
    author_comment = State()
    confirmation = State()