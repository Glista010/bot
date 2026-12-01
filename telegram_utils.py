import logging
import aiosqlite

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Message, TelegramObject, User

logger = logging.getLogger(__name__)


async def safe_edit(callback: CallbackQuery, text: str, reply_markup=None, parse_mode=None) -> None:
    if not isinstance(callback.message, Message):
        return
    try:
        await callback.message.edit_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
    except TelegramBadRequest as e:
        if "message is not modified" in str(e):
            logger.debug("Сообщение не изменилось: %s", e)
        else:
            logger.exception("Не удалось отредактировать сообщение")


class UserRegistrationMiddleware(BaseMiddleware):
    def __init__(self, db: aiosqlite.Connection):
        self.db = db
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ):
        user: User | None = data.get("event_from_user")

        if user and not user.is_bot:
            await self.db.execute(
                "INSERT OR IGNORE INTO users (tg_id, user_role, username) VALUES (?, ?, ?)",
                (user.id, 0, user.username),
            )
            await self.db.commit()

        return await handler(event, data)