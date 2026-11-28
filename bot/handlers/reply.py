from typing import Any

from bot.catalog import inline_keyboard
from bot.messenger import Messenger
from bot.storage import Storage, User
from bot.telegram_update import callback_context, chat_id


def send_menu(
    messenger: Messenger,
    target_chat_id: int,
    text: str,
    options: tuple[tuple[str, str], ...],
) -> None:
    messenger.send_message(
        chat_id=target_chat_id,
        text=text,
        reply_markup=inline_keyboard(options),
    )


def answer_callback_with_message(
    update: dict[str, Any],
    messenger: Messenger,
    text: str,
    options: tuple[tuple[str, str], ...] | None = None,
) -> None:
    context = callback_context(update)
    if context is None:
        return
    query_id, target_chat_id, message_id = context
    messenger.delete_message(chat_id=target_chat_id, message_id=message_id)

    params: dict[str, object] = {"chat_id": target_chat_id, "text": text}
    if options is not None:
        params["reply_markup"] = inline_keyboard(options)
    messenger.send_message(**params)
    messenger.answer_callback_query(callback_query_id=query_id)


def send_text_for_update(
    update: dict[str, Any],
    messenger: Messenger,
    text: str,
) -> None:
    target_chat_id = chat_id(update)
    if target_chat_id is not None:
        messenger.send_message(chat_id=target_chat_id, text=text)


def remembered_order(storage: Storage, telegram_user_id: int) -> dict[str, str]:
    user = storage.get_user(telegram_user_id)
    if user is None:
        return {}
    return dict(user.order)


def user_for_update(storage: Storage, update: dict[str, Any]) -> User | None:
    from bot.telegram_update import telegram_user_id

    user_id = telegram_user_id(update)
    if user_id is None:
        return None
    return storage.get_user(user_id)
