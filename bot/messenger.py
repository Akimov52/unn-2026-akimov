from abc import ABC, abstractmethod
from typing import Any


class Messenger(ABC):
    @abstractmethod
    async def get_updates(self, **params: object) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    async def send_message(self, **params: object) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def delete_message(self, **params: object) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def answer_callback_query(self, **params: object) -> bool:
        raise NotImplementedError
