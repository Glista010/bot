from typing import Any

from config import STATUS_PUBLISHED

EDITABLE_COLUMNS = {
    "title",
    "difficulty",
    "est_hours",
    "topic_description",
    "topic_status",
    "moderator_comment"
}

async def get_topics_page(db, page, page_size, filters=None, status=None, user=None):
    filters = filters or {}
    if status is None:
        status = STATUS_PUBLISHED
    user = user or 0
    offset = (page - 1) * page_size     
    async with db.cursor() as cursor:
        where_sql, params = form_condition(filters, status, user)
        params.append(page_size)
        params.append(offset)
        order_by = get_order(filters)
        sql_whole = f"SELECT id, title, difficulty, est_hours FROM topics {where_sql} ORDER BY {order_by} LIMIT ? OFFSET ?"
        await cursor.execute(sql_whole, params)
        rows = await cursor.fetchall()
        return rows

async def get_random(db, filters=None):
    filters = filters or {}
    async with db.cursor() as cursor:
        where_sql, params = form_condition(filters, STATUS_PUBLISHED, 0)
        sql_whole = f"SELECT id FROM topics {where_sql} ORDER BY RANDOM() LIMIT 1"
        await cursor.execute(sql_whole, params)
        row = await cursor.fetchone()
        return row[0]

async def count_topics(db, filters=None, status=None, user=None):
    filters = filters or {}
    if status is None:
        status = STATUS_PUBLISHED
    user = user or 0
    async with db.cursor() as cursor:
        where_sql, params = form_condition(filters, status, user)
        sql_whole = f"SELECT COUNT(*) FROM topics {where_sql}"
        await cursor.execute(sql_whole, params)
        row = await cursor.fetchone()
        return row[0]

async def get_areas(db):
    async with db.cursor() as cursor:
        await cursor.execute("SELECT id, name FROM areas ORDER BY name")
        rows = await cursor.fetchall()
        return rows

async def get_directions(db):
    async with db.cursor() as cursor:
        await cursor.execute("SELECT id, name FROM directions ORDER BY name")
        rows = await cursor.fetchall()
        return rows

async def get_skills(db):
    async with db.cursor() as cursor:
        await cursor.execute("SELECT id, name FROM skills ORDER BY name")
        rows = await cursor.fetchall()
        return rows

def how_many_pages(total, page_size):
    return (total + page_size - 1) // page_size

async def get_topic_info(db, topic_id, status=None):
    if status is None:
        status = STATUS_PUBLISHED
    async with db.cursor() as cursor:
        await cursor.execute("SELECT title, difficulty, est_hours, topic_description FROM topics WHERE id = ? AND topic_status = ?", (topic_id, status))
        topic_info = await cursor.fetchone()

        if topic_info is None:
            return None
        
        await cursor.execute("SELECT task_text, is_required FROM tasks WHERE topic_id = ? ORDER BY is_required DESC, id", (topic_id,))
        topic_tasks = await cursor.fetchall()
        await cursor.execute("SELECT step_number, step_text, is_required FROM roadmap_steps WHERE topic_id = ? ORDER BY step_number", (topic_id,))
        topic_steps = await cursor.fetchall()
        await cursor.execute("SELECT name FROM areas a JOIN topic_areas ta ON a.id = ta.area_id WHERE ta.topic_id = ? ORDER BY name", (topic_id,))
        topic_areas = await cursor.fetchall()
        await cursor.execute("SELECT name FROM directions d JOIN topic_directions td ON d.id = td.direction_id WHERE td.topic_id = ? ORDER BY name", (topic_id,))
        topic_directions = await cursor.fetchall()
        await cursor.execute("SELECT name FROM skills s JOIN topic_skills ts ON s.id = ts.skill_id WHERE ts.topic_id = ? ORDER BY name", (topic_id,))
        topic_skills = await cursor.fetchall()

        return (topic_info, topic_tasks, topic_steps, topic_areas, topic_directions, topic_skills)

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
        await cursor.execute("SELECT topic_id FROM favorites WHERE topic_id = ? AND user_id = ?", (topic_id, user_id))
        row = await cursor.fetchone()
        if row is not None:
            return True
        else:
            return False

async def edit_in_topic(db, topic_id, key, value):
    if key not in EDITABLE_COLUMNS:
        raise ValueError("Недопустимый параметр")
    async with db.execute(f"UPDATE topics SET {key} = ? WHERE id = ?", (value, topic_id)) as cursor:
        if cursor.rowcount == 0:
            raise ValueError("Тема не найдена")
    await db.commit()

async def get_something(db, topic_id, key):
    if key not in EDITABLE_COLUMNS:
        raise ValueError("Недопустимый параметр")
    async with db.execute(f"SELECT {key} FROM topics WHERE id = ?", (topic_id,)) as cursor:
        row = await cursor.fetchone()
    return row[0] if row else None

def form_condition(filters, status, user):
    conditions = []
    params = []

    statuses = filters.get("statuses")

    if statuses is not None:
        if not statuses:
            return "WHERE 1 = 0", []

        placeholders = ", ".join("?" for _ in statuses)
        conditions.append(f"topic_status IN ({placeholders})")
        params.extend(statuses)

    else:
        conditions.append("topic_status = ?")
        params.append(status)

    if user:
        conditions.append("author_id = ?")
        params.append(user)

    raw_query = (filters.get("query") or "").strip()
    if raw_query:
        clean_query = raw_query.replace("\x00", "")[:100]
        if clean_query:
            escaped_query = clean_query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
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
        conditions.append(f"id IN (SELECT topic_id FROM topic_areas WHERE area_id IN ({placeholders}))")
        params.extend(areas)

    directions = filters.get("directions")
    if directions:
        placeholders = ", ".join("?" for _ in directions)
        conditions.append(f"id IN (SELECT topic_id FROM topic_directions WHERE direction_id IN ({placeholders}))")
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
        conditions.append("id IN (SELECT topic_id FROM favorites WHERE user_id = ?)")
        params.append(favorite_user_id)

    if user:
        conditions.append("author_id = ?")
        params.append(user)
    
    where_sql = f"WHERE {' AND '.join(conditions)}"
    return where_sql, params

def get_order(filters: dict[str, Any]):
    sort_key = filters.get("sort") or "default"
    order_by = TOPIC_SORT.get(sort_key, TOPIC_SORT["default"])
    return order_by

from db.filter_consts import HOURS_RANGES, TOPIC_SORT