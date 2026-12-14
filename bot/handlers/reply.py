import asyncio
from typing import Any

from bot.catalog import inline_keyboard
from bot.messenger import Messenger
from bot.storage import Storage
from bot.telegram_update import callback_context, chat_id


async def send_menu(
    messenger: Messenger,
    target_chat_id: int,
    text: str,
    options: tuple[tuple[str, str], ...],
) -> None:
    await messenger.send_message(
        chat_id=target_chat_id,
        text=text,
        reply_markup=inline_keyboard(options),
    )


async def answer_callback_with_message(
    update: dict[str, Any],
    messenger: Messenger,
    text: str,
    options: tuple[tuple[str, str], ...] | None = None,
) -> None:
    context = callback_context(update)
    if context is None:
        return
    query_id, target_chat_id, message_id = context
    params: dict[str, object] = {"chat_id": target_chat_id, "text": text}
    if options is not None:
        params["reply_markup"] = inline_keyboard(options)

    results = await asyncio.gather(
        messenger.delete_message(chat_id=target_chat_id, message_id=message_id),
        messenger.send_message(**params),
        messenger.answer_callback_query(callback_query_id=query_id),
        return_exceptions=True,
    )
    for result in results:
        if isinstance(result, BaseException):
            raise result


async def send_text_for_update(
    update: dict[str, Any],
    messenger: Messenger,
    text: str,
) -> None:
    target_chat_id = chat_id(update)
    if target_chat_id is not None:
        await messenger.send_message(chat_id=target_chat_id, text=text)


async def remembered_order(storage: Storage, telegram_user_id: int) -> dict[str, str]:
    user = await storage.get_user(telegram_user_id)
    if user is None:
        return {}
    return dict(user.order)
