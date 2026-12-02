from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    waiting_text = State()
    waiting_edit = State()


class SuggestionStates(StatesGroup):
    waiting_title = State()
    waiting_difficulty = State()
    waiting_est_hours = State()
    waiting_description = State()
    waiting_areas = State()
    waiting_directions = State()
    waiting_skills = State()
    waiting_tasks = State()
    waiting_roadmap = State()
    waiting_author_choice = State()
    waiting_author_comment_choice = State()
    waiting_author_comment = State()
    waiting_confirmation = State()