from typing import Any

from bot.catalog import (
    DRINK_PROMPT,
    DRINKS,
    PIZZA_PROMPT,
    PIZZAS,
    SIZE_PROMPT,
    SIZES,
    WAITING_FOR_DRINK,
    WAITING_FOR_PIZZA_SIZE,
    WAITING_FOR_PIZZA_TYPE,
    choice,
)
from bot.clock import Clock
from bot.handlers.handler import Handler, HandlerStatus
from bot.handlers.reply import answer_callback_with_message, remembered_order, send_menu
from bot.messenger import Messenger
from bot.storage import Storage
from bot.telegram_update import callback_data, chat_id, telegram_user_id


class PizzaSizeHandler(Handler):
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def can_handle(self, update: dict[str, Any], state: str | None) -> bool:
        return state == WAITING_FOR_PIZZA_SIZE and telegram_user_id(update) is not None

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

        selected = choice(SIZES, callback_data(update))
        if selected is not None:
            order = await remembered_order(storage, user_id)
            if "type" not in order:
                await storage.save_order(
                    user_id,
                    WAITING_FOR_PIZZA_TYPE,
                    {},
                    self._clock.now(),
                )
                if "callback_query" in update:
                    await answer_callback_with_message(update, messenger, PIZZA_PROMPT, PIZZAS)
                else:
                    await send_menu(messenger, target_chat_id, PIZZA_PROMPT, PIZZAS)
                return HandlerStatus.STOP

            order["size"] = selected
            await storage.save_order(
                telegram_user_id=user_id,
                state=WAITING_FOR_DRINK,
                order=order,
                updated_at=self._clock.now(),
            )
            if "callback_query" in update:
                await answer_callback_with_message(update, messenger, DRINK_PROMPT, DRINKS)
            else:
                await send_menu(messenger, target_chat_id, DRINK_PROMPT, DRINKS)
            return HandlerStatus.STOP

        if "callback_query" in update:
            await answer_callback_with_message(update, messenger, SIZE_PROMPT, SIZES)
        else:
            await send_menu(messenger, target_chat_id, SIZE_PROMPT, SIZES)
        return HandlerStatus.STOP
