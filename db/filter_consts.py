#Диапазоны для времени для sql-запросов
HOURS_RANGES = {
    "short": ("est_hours <= ?", [15]),
    "medium": ("est_hours > ? AND est_hours <= ?", [15, 30]),
    "long": ("est_hours > ? AND est_hours <= ?", [30, 50]),
    "long_long": ("est_hours > ?", [50])
}

#Данные для inline-клавиатур
ALL_FILTERS = {
    "difficulty": "сложность",
    "est_hours": "время",
    "areas": "области",
    "directions": "направления",
    "skills": "навыки",
    "sort": "метод сортировки",
    "favorite": ""
}
NUMERIC_FILTERS = {"difficulty", "areas", "directions", "skills", "favorite"}
STATIC_FILTERS = {
    "difficulty": {
        "title": "Сложность",
        "columns": 2,
        "options": [(1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5")],
    },
    "est_hours": {
        "title": "Время на проект",
        "columns": 1,
        "options": [
            ("short", "До 15 часов"),
            ("medium", "От 15 до 30 часов"),
            ("long", "От 30 до 50 часов"),
            ("long_long", "От 50 часов")
        ],
    },
    "sort": {
        "title": "Сортировка по:",
        "columns": 1,
        "options": [
            ("default", "Нет"),
            ("difficulty_asc", "По сложности (возр.)"),
            ("difficulty_desc", "По сложности (убыв.)"),
            ("est_hours_asc", "По времени (возр.)"),
            ("est_hours_desc", "По времени (убыв.)"),
            ("title_asc", "По названию")
        ],
    },
}

from db.queries import get_areas, get_directions, get_skills

DB_FILTERS = {
    "areas": get_areas,
    "directions": get_directions,
    "skills": get_skills,
}

#Белый список сортировки
TOPIC_SORT = {
    "default": "id",
    "difficulty_asc": "difficulty ASC, id",
    "difficulty_desc": "difficulty DESC, id",
    "est_hours_asc": "est_hours ASC, id",
    "est_hours_desc": "est_hours DESC, id",
    "title_asc": "title ASC, id",
}
