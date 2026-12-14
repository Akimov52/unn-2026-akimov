from typing import Any

from bot.catalog import PIZZA_PROMPT, PIZZAS, WAITING_FOR_PIZZA_TYPE
from bot.clock import Clock
from bot.handlers.handler import Handler, HandlerStatus
from bot.handlers.reply import send_menu
from bot.messenger import Messenger
from bot.storage import Storage
from bot.telegram_update import chat_id, message_text, telegram_user_id


class StartHandler(Handler):
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def can_handle(self, update: dict[str, Any], _state: str | None) -> bool:
        return message_text(update) == "/start" and telegram_user_id(update) is not None

    async def handle(
        self,
        update: dict[str, Any],
        _state: str | None,
        messenger: Messenger,
        storage: Storage,
    ) -> HandlerStatus:
        user_id = telegram_user_id(update)
        target_chat_id = chat_id(update)
        if user_id is None or target_chat_id is None:
            return HandlerStatus.STOP

        await storage.save_order(
            telegram_user_id=user_id,
            state=WAITING_FOR_PIZZA_TYPE,
            order={},
            updated_at=self._clock.now(),
        )
        await send_menu(messenger, target_chat_id, PIZZA_PROMPT, PIZZAS)
        return HandlerStatus.STOP
