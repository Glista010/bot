import aiosqlite
import logging

from pathlib import Path

logger = logging.getLogger(__name__)

async def init_db(db_path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(db_path)
    try:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON;")

        schema_path = Path(__file__).resolve().parent / "schema.sql"
        sql_script = schema_path.read_text(encoding="utf-8")
        await db.executescript(sql_script)
        await db.commit()

        async with db.execute("SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%';") as cursor:
            tables_count = await cursor.fetchone()
            logger.info(f"Старт приложения: в базе данных создано таблиц: {tables_count[0]}")

        async with db.execute("PRAGMA foreign_keys;") as cursor:
            fk_row = await cursor.fetchone()
            if fk_row and fk_row[0] == 1:
                logger.info("Подтверждение: foreign_keys успешно включены.")
            else:
                logger.warning("Предупреждение: foreign_keys НЕ включены.")
        await seed_if_empty(db)

        await db.create_function("py_lower", 1, lambda s: s.lower().replace("ё", "е") if s else s)
        return db
    except Exception:
        logger.exception("Не удалось инициализировать базу данных.")
        await db.close()
        raise

async def seed_if_empty(db):
    async with db.execute("SELECT 1 FROM topics LIMIT 1") as cursor:
        row = await cursor.fetchone()
        if row is None:
            seed_path = Path(__file__).resolve().parent / "seed.sql"
            sql_seed = seed_path.read_text(encoding="utf-8")

            changes_before = db.total_changes
            await db.executescript(sql_seed)
            await db.commit()
            inserted_rows = db.total_changes - changes_before

            logger.info(f"Таблица была пустой, теперь она заполнена начальными данными ({inserted_rows} новых строк в таблицах)")
            return
    logger.info("Таблица уже была заполнена")