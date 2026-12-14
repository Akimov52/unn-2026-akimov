from typing import Any

from bot.catalog import FINISHED, menu_for_state
from bot.handlers.handler import Handler, HandlerStatus
from bot.handlers.reply import answer_callback_with_message, send_menu, send_text_for_update
from bot.messenger import Messenger
from bot.storage import Storage
from bot.telegram_update import chat_id, message_text, telegram_user_id


class FallbackHandler(Handler):
    def can_handle(self, update: dict[str, Any], _state: str | None) -> bool:
        return telegram_user_id(update) is not None and (
            "callback_query" in update or "message" in update
        )

    async def handle(
        self,
        update: dict[str, Any],
        state: str | None,
        messenger: Messenger,
        _storage: Storage,
    ) -> HandlerStatus:
        if "callback_query" in update:
            menu = menu_for_state(state)
            if menu is not None:
                prompt, options = menu
                await answer_callback_with_message(update, messenger, prompt, options)
            elif state == FINISHED:
                await answer_callback_with_message(
                    update,
                    messenger,
                    "Заказ уже оформлен. Отправьте /start, чтобы начать новый.",
                )
            else:
                await answer_callback_with_message(
                    update,
                    messenger,
                    "Отправьте /start, чтобы начать заказ.",
                )
            return HandlerStatus.STOP

        text = message_text(update)
        if text is not None:
            menu = menu_for_state(state)
            target_chat_id = chat_id(update)
            if menu is not None and target_chat_id is not None:
                prompt, options = menu
                await send_menu(messenger, target_chat_id, prompt, options)
            elif state == FINISHED:
                await send_text_for_update(
                    update,
                    messenger,
                    "Заказ уже оформлен. Отправьте /start, чтобы начать новый.",
                )
            else:
                await send_text_for_update(
                    update,
                    messenger,
                    "Чтобы оформить заказ, отправьте /start.",
                )
        return HandlerStatus.STOP
