from typing import Any


def telegram_user(update: dict[str, Any]) -> dict[str, Any] | None:
    message = update.get("message")
    if isinstance(message, dict):
        user = message.get("from")
        if _is_user(user):
            return user

    callback = update.get("callback_query")
    if isinstance(callback, dict):
        user = callback.get("from")
        if _is_user(user):
            return user
    return None


def telegram_user_id(update: dict[str, Any]) -> int | None:
    user = telegram_user(update)
    if user is None:
        return None
    user_id = user.get("id")
    return user_id if isinstance(user_id, int) else None


def message_text(update: dict[str, Any]) -> str | None:
    message = update.get("message")
    if not isinstance(message, dict):
        return None
    text = message.get("text")
    return text if isinstance(text, str) else None


def chat_id(update: dict[str, Any]) -> int | None:
    message = update.get("message")
    if isinstance(message, dict):
        value = _message_chat_id(message)
        if value is not None:
            return value

    callback = update.get("callback_query")
    if isinstance(callback, dict):
        origin = callback.get("message")
        if isinstance(origin, dict):
            return _message_chat_id(origin)
    return None


def callback_data(update: dict[str, Any]) -> str | None:
    callback = update.get("callback_query")
    if not isinstance(callback, dict):
        return None
    value = callback.get("data")
    return value if isinstance(value, str) else None


def callback_context(update: dict[str, Any]) -> tuple[str, int, int] | None:
    callback = update.get("callback_query")
    if not isinstance(callback, dict):
        return None
    query_id = callback.get("id")
    message = callback.get("message")
    if not isinstance(query_id, str) or not isinstance(message, dict):
        return None
    message_id = message.get("message_id")
    target_chat = _message_chat_id(message)
    if not isinstance(message_id, int) or target_chat is None:
        return None
    return query_id, target_chat, message_id


def _message_chat_id(message: dict[str, Any]) -> int | None:
    chat = message.get("chat")
    if not isinstance(chat, dict):
        return None
    value = chat.get("id")
    return value if isinstance(value, int) else None


def _is_user(user: object) -> bool:
    return isinstance(user, dict) and isinstance(user.get("id"), int)
