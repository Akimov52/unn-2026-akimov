from typing import Any

from bot.catalog import WAITING_FOR_PIZZA_TYPE
from bot.clock import Clock
from bot.handlers.handler import Handler, HandlerStatus
from bot.messenger import Messenger
from bot.storage import Storage
from bot.telegram_update import telegram_user


class EnsureUserHandler(Handler):
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def can_handle(self, update: dict[str, Any], _state: str | None) -> bool:
        return telegram_user(update) is not None

    async def handle(
        self,
        update: dict[str, Any],
        _state: str | None,
        _messenger: Messenger,
        storage: Storage,
    ) -> HandlerStatus:
        profile = telegram_user(update)
        if profile is None:
            return HandlerStatus.CONTINUE

        user_id = profile["id"]
        first_name = _optional_string(profile, "first_name") or ""
        last_name = _optional_string(profile, "last_name")
        username = _optional_string(profile, "username")
        now = self._clock.now()

        if await storage.get_user(user_id) is None:
            await storage.create_user(
                telegram_user_id=user_id,
                telegram_first_name=first_name,
                telegram_last_name=last_name,
                telegram_username=username,
                created_at=now,
                updated_at=now,
                state=WAITING_FOR_PIZZA_TYPE,
                order={},
            )
        else:
            await storage.update_profile(
                telegram_user_id=user_id,
                telegram_first_name=first_name,
                telegram_last_name=last_name,
                telegram_username=username,
                updated_at=now,
            )
        return HandlerStatus.CONTINUE


def _optional_string(profile: dict[str, Any], key: str) -> str | None:
    value = profile.get(key)
    return value if isinstance(value, str) else None
