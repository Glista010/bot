from typing import Any

from config import STATUS_PUBLISHED
from db.filter_consts import HOURS_RANGES, TOPIC_SORT

async def get_topics_page(db, page, page_size, filters=None, status=None, user=None):
    filters = filters or {}
    if status is None:
        status = STATUS_PUBLISHED
    offset = (page - 1) * page_size
    async with db.cursor() as cursor:
        where_sql, params = form_condition(filters, status, user)
        params.extend([page_size, offset])
        order_by = get_order(filters)
        sql_whole = f"""
            SELECT id, title, difficulty, est_hours, topic_status
            FROM topics
            {where_sql}
            ORDER BY {order_by}
            LIMIT ? OFFSET ?
        """
        await cursor.execute(sql_whole, params)
        rows = await cursor.fetchall()
        return rows

async def get_random(db, filters=None):
    filters = filters or {}
    async with db.cursor() as cursor:
        where_sql, params = form_condition(filters, STATUS_PUBLISHED, None)
        sql_whole = f"""
            SELECT id
            FROM topics
            {where_sql}
            ORDER BY RANDOM()
            LIMIT 1
        """
        await cursor.execute(sql_whole, params)
        row = await cursor.fetchone()
        if row is None:
            return None
        return row["id"]


async def count_topics(db, filters=None, status=None, user=None):
    filters = filters or {}
    if status is None:
        status = STATUS_PUBLISHED
    async with db.cursor() as cursor:
        where_sql, params = form_condition(filters, status, user)
        sql_whole = f"SELECT COUNT(*) FROM topics {where_sql}"
        await cursor.execute(sql_whole, params)
        row = await cursor.fetchone()
        return row[0]

def how_many_pages(total, page_size):
    return (total + page_size - 1) // page_size

async def get_areas(db):
    async with db.cursor() as cursor:
        await cursor.execute("SELECT id, name FROM areas ORDER BY name")
        return await cursor.fetchall()

async def get_directions(db):
    async with db.cursor() as cursor:
        await cursor.execute("SELECT id, name FROM directions ORDER BY name")
        return await cursor.fetchall()

async def get_skills(db):
    async with db.cursor() as cursor:
        await cursor.execute("SELECT id, name FROM skills ORDER BY name")
        return await cursor.fetchall()

async def get_topic_info(db, topic_id, status=None):
    if status is None:
        status = STATUS_PUBLISHED
    async with db.cursor() as cursor:
        await cursor.execute("""
            SELECT
                t.title,
                t.difficulty,
                t.est_hours,
                t.topic_description,
                t.author_id,
                t.author_comment,
                t.moderator_comment,
                t.topic_status,
                t.created_at,
                u.username AS author_username
            FROM topics t
            LEFT JOIN users u ON u.tg_id = t.author_id
            WHERE t.id = ? AND t.topic_status = ?
        """, (topic_id, status))

        topic_info = await cursor.fetchone()
        if topic_info is None:
            return None
        
        await cursor.execute("""
            SELECT task_text, is_required
            FROM tasks
            WHERE topic_id = ?
            ORDER BY is_required DESC, id
        """, (topic_id,))
        topic_tasks = await cursor.fetchall()

        await cursor.execute("""
            SELECT step_number, step_text, is_required
            FROM roadmap_steps
            WHERE topic_id = ?
            ORDER BY step_number
        """, (topic_id,))
        topic_steps = await cursor.fetchall()

        await cursor.execute("""
            SELECT a.name
            FROM areas a
            JOIN topic_areas ta ON a.id = ta.area_id
            WHERE ta.topic_id = ?
            ORDER BY a.name
        """, (topic_id,))
        topic_areas = await cursor.fetchall()

        await cursor.execute("""
            SELECT d.name
            FROM directions d
            JOIN topic_directions td ON d.id = td.direction_id
            WHERE td.topic_id = ?
            ORDER BY d.name
        """, (topic_id,))
        topic_directions = await cursor.fetchall()

        await cursor.execute("""
            SELECT s.name
            FROM skills s
            JOIN topic_skills ts ON s.id = ts.skill_id
            WHERE ts.topic_id = ?
            ORDER BY s.name
        """, (topic_id,))
        topic_skills = await cursor.fetchall()

        return (topic_info, topic_tasks, topic_steps, topic_areas, topic_directions, topic_skills)

async def get_topic_admin_info(db, topic_id):
    async with db.cursor() as cursor:
        await cursor.execute("""
            SELECT
                t.title,
                t.difficulty,
                t.est_hours,
                t.topic_description,
                t.author_id,
                t.author_comment,
                t.moderator_comment,
                t.topic_status,
                t.created_at,
                u.username AS author_username
            FROM topics t
            LEFT JOIN users u ON u.tg_id = t.author_id
            WHERE t.id = ?
        """, (topic_id,))

        return await cursor.fetchone()

async def get_or_create_names(db, table_name, names):
    allowed_tables = {"areas", "directions", "skills"}

    if table_name not in allowed_tables:
        raise ValueError("Недопустимое имя таблицы")

    result = []

    async with db.cursor() as cursor:
        for name in names:
            name = name.strip()

            if not name:
                continue

            await cursor.execute(f"SELECT id FROM {table_name} WHERE py_lower(name) = py_lower(?)", (name,))

            row = await cursor.fetchone()

            if row is None:
                await cursor.execute(f"INSERT OR IGNORE INTO {table_name} (name) VALUES (?)", (name,))
                await cursor.execute(f"SELECT id FROM {table_name} WHERE py_lower(name) = py_lower(?)", (name,))
                row = await cursor.fetchone()
            if row is not None:
                result.append(row["id"])
    return result

async def add_topic(db, topic_data):
    try:
        async with db.cursor() as cursor:
            await cursor.execute("""
                INSERT INTO topics (
                    title,
                    author_id,
                    author_comment,
                    difficulty,
                    est_hours,
                    topic_description,
                    topic_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                topic_data["title"],
                topic_data["author_id"],
                topic_data["author_comment"],
                topic_data["difficulty"],
                topic_data["est_hours"],
                topic_data["topic_description"],
                topic_data["topic_status"]
            ))

            topic_id = cursor.lastrowid

            areas = await get_or_create_names(db, "areas", topic_data["areas"])
            directions = await get_or_create_names(db, "directions", topic_data["directions"])
            skills = await get_or_create_names(db, "skills", topic_data["skills"])

            for area_id in areas:
                await cursor.execute("INSERT INTO topic_areas (topic_id, area_id) VALUES (?, ?)", (topic_id, area_id))

            for direction_id in directions:
                await cursor.execute("INSERT INTO topic_directions (topic_id, direction_id) VALUES (?, ?)", (topic_id, direction_id))

            for skill_id in skills:
                await cursor.execute("INSERT INTO topic_skills (topic_id, skill_id) VALUES (?, ?)", (topic_id, skill_id))

            for task_text, is_required in topic_data["tasks"]:
                await cursor.execute("INSERT INTO tasks (topic_id, task_text, is_required) VALUES (?, ?, ?)", (topic_id, task_text, is_required))

            for number, step_text, is_required in topic_data["roadmap_steps"]:
                await cursor.execute("INSERT INTO roadmap_steps (topic_id, step_number, step_text, is_required) VALUES (?, ?, ?, ?)", (topic_id, number, step_text, is_required))

            await db.commit()
            return topic_id

    except Exception:
        await db.rollback()
        raise

async def add_favorite(db, topic_id, user_id):
    async with db.cursor() as cursor:
        await cursor.execute("INSERT OR IGNORE INTO favorites (topic_id, user_id) VALUES (?, ?)", (topic_id, user_id))
        await db.commit()

async def remove_favorite(db, topic_id, user_id):
    async with db.cursor() as cursor:
        await cursor.execute("DELETE FROM favorites WHERE topic_id = ? AND user_id = ?", (topic_id, user_id))
        await db.commit()


async def is_favorite(db, topic_id, user_id):
    async with db.cursor() as cursor:
        await cursor.execute("SELECT 1 FROM favorites WHERE topic_id = ? AND user_id = ?", (topic_id, user_id))
        row = await cursor.fetchone()
        return row is not None

EDITABLE_COLUMNS = {
    "title",
    "difficulty",
    "est_hours",
    "topic_description",
    "topic_status",
    "moderator_comment"
}

async def edit_in_topic(db, topic_id, key, value):
    if key not in EDITABLE_COLUMNS:
        raise ValueError("Это поле нельзя редактировать")

    async with db.cursor() as cursor:
        await cursor.execute(
            f"UPDATE topics SET {key} = ? WHERE id = ?",
            (value, topic_id)
        )
        await db.commit()
        return cursor.rowcount > 0

async def get_something(db, topic_id, key):
    allowed_columns = EDITABLE_COLUMNS | {
        "author_id",
        "author_comment",
        "created_at"
    }

    if key not in allowed_columns:
        raise ValueError("Недопустимое поле")

    async with db.cursor() as cursor:
        await cursor.execute(
            f"SELECT {key} FROM topics WHERE id = ?",
            (topic_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return row[0]


async def replace_topic_names(db, topic_id, table_name, link_table, link_column, names):
    allowed = {
        ("areas", "topic_areas", "area_id"),
        ("directions", "topic_directions", "direction_id"),
        ("skills", "topic_skills", "skill_id")
    }

    if (table_name, link_table, link_column) not in allowed:
        raise ValueError("Недопустимая таблица")

    try:
        async with db.cursor() as cursor:
            await cursor.execute(
                f"DELETE FROM {link_table} WHERE topic_id = ?",
                (topic_id,)
            )

            ids = await get_or_create_names(db, table_name, names)

            for item_id in ids:
                await cursor.execute(
                    f"INSERT INTO {link_table} (topic_id, {link_column}) VALUES (?, ?)",
                    (topic_id, item_id)
                )

            await db.commit()

    except Exception:
        await db.rollback()
        raise


async def replace_topic_tasks(db, topic_id, tasks):
    try:
        async with db.cursor() as cursor:
            await cursor.execute(
                "DELETE FROM tasks WHERE topic_id = ?",
                (topic_id,)
            )

            for task_text, is_required in tasks:
                await cursor.execute("INSERT INTO tasks (topic_id, task_text, is_required) VALUES (?, ?, ?)", (topic_id, task_text, is_required))
            await db.commit()

    except Exception:
        await db.rollback()
        raise


async def replace_topic_roadmap(db, topic_id, steps):
    try:
        async with db.cursor() as cursor:
            await cursor.execute("DELETE FROM roadmap_steps WHERE topic_id = ?", (topic_id,))
            for number, step_text, is_required in steps:
                await cursor.execute("INSERT INTO roadmap_steps (topic_id, step_number, step_text, is_required) VALUES (?, ?, ?, ?)", (topic_id, number, step_text, is_required))
            await db.commit()
    except Exception:
        await db.rollback()
        raise


async def delete_topic(db, topic_id):
    async with db.cursor() as cursor:
        await cursor.execute(
            "DELETE FROM topics WHERE id = ?",
            (topic_id,)
        )
        await db.commit()
        return cursor.rowcount > 0

def form_condition(filters: dict[str, Any], status, user):
    conditions = []
    params = []

    if isinstance(status, (list, tuple, set)):
        statuses = list(status)

        if statuses:
            placeholders = ", ".join("?" for _ in statuses)
            conditions.append(f"topic_status IN ({placeholders})")
            params.extend(statuses)
        else:
            conditions.append("1 = 0")

    elif status is not None:
        conditions.append("topic_status = ?")
        params.append(status)

    raw_query = (filters.get("query") or "").strip()

    if raw_query:
        clean_query = raw_query.replace("\x00", "")[:100]

        if clean_query:
            escaped_query = (clean_query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_"))
            conditions.append("(py_lower(title) LIKE ? ESCAPE '\\' OR py_lower(topic_description) LIKE ? ESCAPE '\\')")
            params.append(f"%{escaped_query.lower()}%")
            params.append(f"%{escaped_query.lower()}%")

    difficulty = filters.get("difficulty")

    if difficulty:
        placeholders = ", ".join("?" for _ in difficulty)
        conditions.append(f"difficulty IN ({placeholders})")
        params.extend(difficulty)

    hours = filters.get("est_hours")

    if hours:
        hour_conds = []

        for h in hours:
            if h in HOURS_RANGES:
                sql_part, sql_params = HOURS_RANGES[h]
                hour_conds.append(f"({sql_part})")
                params.extend(sql_params)

        if hour_conds:
            conditions.append("(" + " OR ".join(hour_conds) + ")")

    areas = filters.get("areas")

    if areas:
        placeholders = ", ".join("?" for _ in areas)
        conditions.append(
            f"id IN (SELECT topic_id FROM topic_areas WHERE area_id IN ({placeholders}))"
        )
        params.extend(areas)

    directions = filters.get("directions")

    if directions:
        placeholders = ", ".join("?" for _ in directions)
        conditions.append(
            f"id IN (SELECT topic_id FROM topic_directions WHERE direction_id IN ({placeholders}))"
        )
        params.extend(directions)

    skills = filters.get("skills")

    if skills:
        placeholders = ", ".join("?" for _ in skills)
        conditions.append(
            f"id IN (SELECT topic_id FROM topic_skills WHERE skill_id IN ({placeholders}))"
        )
        params.extend(skills)

    favorite_user_id = filters.get("favorite")

    if favorite_user_id:
        conditions.append(
            "id IN (SELECT topic_id FROM favorites WHERE user_id = ?)"
        )
        params.append(favorite_user_id)

    if user:
        conditions.append("author_id = ?")
        params.append(user)

    if not conditions:
        return "", params

    where_sql = f"WHERE {' AND '.join(conditions)}"

    return where_sql, params


def get_order(filters: dict[str, Any]):
    sort_key = filters.get("sort") or "default"
    return TOPIC_SORT.get(sort_key, TOPIC_SORT["default"])

from db.filter_consts import HOURS_RANGES, TOPIC_SORT