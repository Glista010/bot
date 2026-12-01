from aiogram.fsm.state import State, StatesGroup

class OrderStates(StatesGroup):
    waiting_text = State()
    waiting_edit = State()