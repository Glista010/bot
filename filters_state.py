from copy import deepcopy
from aiogram.fsm.context import FSMContext

def create_filter():
    return {
        "query": "",
        "difficulty": [],
        "est_hours": [],
        "areas": [],
        "directions": [],
        "skills": [],
        "sort": "default",
        "favorite": 0,
        "statuses": [0, 1, 2]
    }

def toggle_filter(filters: dict, key: str, value) -> dict:
    new = deepcopy(filters)
    current = new.get(key)
    if isinstance(current, list):
        if value in current:
            current.remove(value)
        else:
            current.append(value)
    elif key == "sort":
        new[key] = "default" if current == value else value
    elif key == "query":
        new[key] = "" if current == value else value
    elif key == "favorite":
        new[key] = 0 if current == value else value

    return new


def reset_filter():
    return create_filter()

def has_active_filter(filters):
    default = create_filter()
    for key, default_val in default.items():
        current_val = filters.get(key, default_val)
        if key == "query" and (current_val or "").strip() != "":
            return True
        if key != "sort" and current_val != default_val:
            return True
        if key == "favorite" and current_val != 0:
            return True
    return False

async def get_user_filter(state: FSMContext):
    data = await state.get_data()
    saved_filters = data.get("filters") or {}
    filters = create_filter()
    filters.update(deepcopy(saved_filters))
    return filters

async def save_user_filter(state: FSMContext, filters):
    await state.update_data(filters=deepcopy(filters))