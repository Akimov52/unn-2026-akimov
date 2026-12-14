from typing import Any

import aiohttp

from bot.messenger import Messenger

POLLING_TIMEOUT = 30
REQUEST_TIMEOUT = 40


class TelegramMessenger(Messenger):
    def __init__(
        self,
        token: str,
        base_url: str,
        session: aiohttp.ClientSession,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/bot{token}"
        self._session = session

    async def get_updates(self, **params: object) -> list[dict[str, Any]]:
        result = await self._request("getUpdates", params)
        if not isinstance(result, list):
            raise RuntimeError("Telegram API returned an invalid updates list")
        return result

    async def send_message(self, **params: object) -> dict[str, Any]:
        result = await self._request("sendMessage", params)
        if not isinstance(result, dict):
            raise RuntimeError("Telegram API returned an invalid message result")
        return result

    async def delete_message(self, **params: object) -> bool:
        result = await self._request("deleteMessage", params)
        if not isinstance(result, bool):
            raise RuntimeError("Telegram API returned an invalid delete result")
        return result

    async def answer_callback_query(self, **params: object) -> bool:
        result = await self._request("answerCallbackQuery", params)
        if not isinstance(result, bool):
            raise RuntimeError("Telegram API returned an invalid callback result")
        return result

    async def _request(self, method: str, params: dict[str, object]) -> Any:
        async with self._session.post(
            f"{self._url}/{method}",
            json=params,
            timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
        ) as response:
            payload: Any = await response.json()

        if not isinstance(payload, dict) or not payload.get("ok", False):
            description = (
                payload.get("description", "Telegram API request failed")
                if isinstance(payload, dict)
                else "Telegram API returned an invalid response"
            )
            raise RuntimeError(str(description))

        return payload.get("result")
