import asyncio
import tempfile
import unittest
from pathlib import Path
from typing import Any

from bot.catalog import (
    DRINK_PROMPT,
    DRINKS,
    FINISHED,
    PIZZA_PROMPT,
    PIZZAS,
    SIZE_PROMPT,
    SIZES,
    WAITING_FOR_DRINK,
    WAITING_FOR_PIZZA_TYPE,
    format_order,
    inline_keyboard,
)
from bot.clock import Clock
from bot.dispatcher import Dispatcher
from bot.handlers import get_handlers
from bot.long_polling import start_long_polling
from bot.messenger import Messenger
from bot.sqlite_storage import SqliteStorage
from bot.storage import Storage, User


class FixedClock(Clock):
    def now(self) -> int:
        return 20261214


class MemoryStorage(Storage):
    def __init__(self) -> None:
        self.users: dict[int, User] = {}
        self.updates: list[dict[str, Any]] = []

    async def add_update(self, update: dict[str, Any], created_at: int) -> None:
        self.updates.append(update)
        _ = created_at

    async def get_user(self, telegram_user_id: int) -> User | None:
        return self.users.get(telegram_user_id)

    async def create_user(
        self,
        telegram_user_id: int,
        telegram_first_name: str,
        telegram_last_name: str | None,
        telegram_username: str | None,
        created_at: int,
        updated_at: int,
        state: str,
        order: dict[str, str],
    ) -> User:
        user = User(
            id=len(self.users) + 1,
            telegram_user_id=telegram_user_id,
            telegram_first_name=telegram_first_name,
            telegram_last_name=telegram_last_name,
            telegram_username=telegram_username,
            created_at=created_at,
            updated_at=updated_at,
            state=state,
            order=dict(order),
        )
        self.users[telegram_user_id] = user
        return user

    async def update_profile(
        self,
        telegram_user_id: int,
        telegram_first_name: str,
        telegram_last_name: str | None,
        telegram_username: str | None,
        updated_at: int,
    ) -> None:
        user = self.users[telegram_user_id]
        self.users[telegram_user_id] = User(
            id=user.id,
            telegram_user_id=user.telegram_user_id,
            telegram_first_name=telegram_first_name,
            telegram_last_name=telegram_last_name,
            telegram_username=telegram_username,
            created_at=user.created_at,
            updated_at=updated_at,
            state=user.state,
            order=dict(user.order),
        )

    async def save_order(
        self,
        telegram_user_id: int,
        state: str,
        order: dict[str, str],
        updated_at: int,
    ) -> None:
        user = self.users[telegram_user_id]
        self.users[telegram_user_id] = User(
            id=user.id,
            telegram_user_id=user.telegram_user_id,
            telegram_first_name=user.telegram_first_name,
            telegram_last_name=user.telegram_last_name,
            telegram_username=user.telegram_username,
            created_at=user.created_at,
            updated_at=updated_at,
            state=state,
            order=dict(order),
        )

    async def add_test_user(
        self,
        user_id: int,
        state: str = WAITING_FOR_PIZZA_TYPE,
        order: dict[str, str] | None = None,
    ) -> None:
        await self.create_user(
            telegram_user_id=user_id,
            telegram_first_name=f"User {user_id}",
            telegram_last_name=None,
            telegram_username=None,
            created_at=1,
            updated_at=1,
            state=state,
            order={} if order is None else order,
        )


class RecordingMessenger(Messenger):
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object]]] = []

    async def get_updates(self, **params: object) -> list[dict[str, Any]]:
        self.calls.append(("get_updates", params))
        return []

    async def send_message(self, **params: object) -> dict[str, Any]:
        self.calls.append(("send_message", params))
        return {}

    async def delete_message(self, **params: object) -> bool:
        self.calls.append(("delete_message", params))
        return True

    async def answer_callback_query(self, **params: object) -> bool:
        self.calls.append(("answer_callback_query", params))
        return True


def callback_update(
    update_id: int,
    callback_value: str,
    user_id: int = 7001,
    message_id: int = 55,
) -> dict[str, Any]:
    return {
        "update_id": update_id,
        "callback_query": {
            "id": f"callback-{update_id}",
            "from": {"id": user_id, "first_name": f"User {user_id}"},
            "message": {
                "message_id": message_id,
                "chat": {"id": -100000 - user_id, "type": "supergroup"},
            },
            "data": callback_value,
        },
    }


def start_update(update_id: int, user_id: int) -> dict[str, Any]:
    return {
        "update_id": update_id,
        "message": {
            "message_id": 100 + update_id,
            "from": {"id": user_id, "first_name": f"User {user_id}"},
            "chat": {"id": -100000 - user_id, "type": "supergroup"},
            "text": "/start",
        },
    }


class AsyncPizzaBotTests(unittest.IsolatedAsyncioTestCase):
    def make_dispatcher(
        self,
        storage: MemoryStorage,
        messenger: Messenger,
    ) -> Dispatcher:
        dispatcher = Dispatcher(messenger, storage)
        dispatcher.add_handlers(*get_handlers(FixedClock()))
        return dispatcher

    async def test_start_resets_order_and_only_sends_pizza_menu(self) -> None:
        storage = MemoryStorage()
        await storage.add_test_user(
            7001,
            WAITING_FOR_DRINK,
            {"type": "pepperoni", "size": "large"},
        )
        messenger = RecordingMessenger()
        dispatcher = self.make_dispatcher(storage, messenger)

        await dispatcher.dispatch(start_update(1, 7001))

        user = await storage.get_user(7001)
        self.assertIsNotNone(user)
        assert user is not None
        self.assertEqual(user.state, WAITING_FOR_PIZZA_TYPE)
        self.assertEqual(user.order, {})
        self.assertEqual(len(messenger.calls), 1)
        self.assertEqual(messenger.calls[0][0], "send_message")
        self.assertEqual(
            messenger.calls[0][1],
            {
                "chat_id": -107001,
                "text": PIZZA_PROMPT,
                "reply_markup": inline_keyboard(PIZZAS),
            },
        )

    async def test_all_75_catalog_combinations_are_accepted(self) -> None:
        for pizza_value, _pizza_name in PIZZAS:
            for size_value, _size_name in SIZES:
                for drink_value, _drink_name in DRINKS:
                    with self.subTest(pizza=pizza_value, size=size_value, drink=drink_value):
                        storage = MemoryStorage()
                        await storage.add_test_user(7001)
                        messenger = RecordingMessenger()
                        dispatcher = self.make_dispatcher(storage, messenger)

                        await dispatcher.dispatch(callback_update(1, pizza_value, message_id=11))
                        await dispatcher.dispatch(callback_update(2, size_value, message_id=12))
                        await dispatcher.dispatch(callback_update(3, drink_value, message_id=13))

                        user = await storage.get_user(7001)
                        self.assertIsNotNone(user)
                        assert user is not None
                        expected_order = {
                            "type": pizza_value,
                            "size": size_value,
                            "drink": drink_value,
                        }
                        self.assertEqual(user.state, FINISHED)
                        self.assertEqual(user.order, expected_order)
                        sent_texts = [
                            params["text"]
                            for name, params in messenger.calls
                            if name == "send_message"
                        ]
                        self.assertEqual(sent_texts[-1], format_order(expected_order))
                        self.assertEqual(len(messenger.calls), 9)
                        for index in range(0, 9, 3):
                            self.assertEqual(
                                {name for name, _ in messenger.calls[index : index + 3]},
                                {"delete_message", "send_message", "answer_callback_query"},
                            )

    async def test_unknown_callback_is_acknowledged_without_crashing(self) -> None:
        storage = MemoryStorage()
        await storage.add_test_user(7001)
        messenger = RecordingMessenger()
        dispatcher = self.make_dispatcher(storage, messenger)

        await dispatcher.dispatch(callback_update(1, "unknown-option"))

        self.assertEqual(len(messenger.calls), 3)
        self.assertEqual(
            {name for name, _ in messenger.calls},
            {"delete_message", "send_message", "answer_callback_query"},
        )

    async def test_other_text_repeats_current_menu(self) -> None:
        storage = MemoryStorage()
        await storage.add_test_user(7001)
        messenger = RecordingMessenger()
        dispatcher = self.make_dispatcher(storage, messenger)
        update = start_update(1, 7001)
        update["message"]["text"] = "hello"

        await dispatcher.dispatch(update)

        self.assertEqual(len(messenger.calls), 1)
        self.assertEqual(messenger.calls[0][0], "send_message")
        self.assertEqual(messenger.calls[0][1]["text"], PIZZA_PROMPT)

    async def test_two_different_users_can_start_while_both_responses_are_pending(self) -> None:
        storage = MemoryStorage()
        gate = asyncio.Event()
        two_sends_started = asyncio.Event()

        class BlockingMessenger(RecordingMessenger):
            async def send_message(self, **params: object) -> dict[str, Any]:
                self.calls.append(("send_message", params))
                if len([name for name, _ in self.calls if name == "send_message"]) == 2:
                    two_sends_started.set()
                await gate.wait()
                return {}

        messenger = BlockingMessenger()
        dispatcher = self.make_dispatcher(storage, messenger)
        first = asyncio.create_task(dispatcher.dispatch(start_update(1, 1001)))
        second = asyncio.create_task(dispatcher.dispatch(start_update(2, 2002)))

        await asyncio.wait_for(two_sends_started.wait(), timeout=1)
        self.assertEqual(
            [params["chat_id"] for name, params in messenger.calls if name == "send_message"],
            [-101001, -102002],
        )
        self.assertFalse(first.done())
        self.assertFalse(second.done())

        gate.set()
        await asyncio.gather(first, second)

    async def test_same_user_updates_are_serialized_while_next_poll_is_already_running(
        self,
    ) -> None:
        storage = MemoryStorage()
        await storage.add_test_user(7001)
        first_callback_gate = asyncio.Event()
        first_three_started = asyncio.Event()
        next_poll_started = asyncio.Event()
        second_three_started = asyncio.Event()
        stop_polling = asyncio.Event()

        class PollingMessenger(RecordingMessenger):
            def __init__(self) -> None:
                super().__init__()
                self.poll_params: list[dict[str, object]] = []
                self.first_action_count = 0
                self.second_action_count = 0

            async def get_updates(self, **params: object) -> list[dict[str, Any]]:
                self.poll_params.append(params)
                if len(self.poll_params) == 1:
                    return [
                        callback_update(40, "margherita", message_id=140),
                        callback_update(41, "medium", message_id=141),
                    ]
                if len(self.poll_params) == 2:
                    next_poll_started.set()
                    await stop_polling.wait()
                    return []
                raise AssertionError("A second getUpdates request was started too early")

            async def _callback_action(
                self,
                name: str,
                params: dict[str, object],
            ) -> None:
                self.calls.append((name, params))
                is_first = (
                    params.get("message_id") == 140
                    or params.get("callback_query_id") == "callback-40"
                    or params.get("text") == SIZE_PROMPT
                )
                is_second = (
                    params.get("message_id") == 141
                    or params.get("callback_query_id") == "callback-41"
                    or params.get("text") == DRINK_PROMPT
                )
                if is_first:
                    self.first_action_count += 1
                    if self.first_action_count == 3:
                        first_three_started.set()
                    await first_callback_gate.wait()
                elif is_second:
                    self.second_action_count += 1
                    if self.second_action_count == 3:
                        second_three_started.set()

            async def delete_message(self, **params: object) -> bool:
                await self._callback_action("delete_message", params)
                return True

            async def send_message(self, **params: object) -> dict[str, Any]:
                await self._callback_action("send_message", params)
                return {}

            async def answer_callback_query(self, **params: object) -> bool:
                await self._callback_action("answer_callback_query", params)
                return True

        messenger = PollingMessenger()
        dispatcher = self.make_dispatcher(storage, messenger)
        polling_task = asyncio.create_task(start_long_polling(dispatcher, messenger))
        try:
            await asyncio.wait_for(first_three_started.wait(), timeout=1)
            await asyncio.wait_for(next_poll_started.wait(), timeout=1)

            self.assertEqual(len(messenger.poll_params), 2)
            self.assertEqual(messenger.poll_params[0]["offset"], 0)
            self.assertEqual(messenger.poll_params[1]["offset"], 42)
            self.assertEqual(messenger.poll_params[1]["timeout"], 30)
            self.assertEqual(messenger.poll_params[1]["limit"], 100)
            self.assertEqual(
                messenger.poll_params[1]["allowed_updates"],
                ["message", "callback_query"],
            )
            self.assertFalse(second_three_started.is_set())

            first_callback_gate.set()
            await asyncio.wait_for(second_three_started.wait(), timeout=1)
            user = await storage.get_user(7001)
            self.assertIsNotNone(user)
            assert user is not None
            self.assertEqual(user.state, WAITING_FOR_DRINK)
            self.assertEqual(user.order, {"type": "margherita", "size": "medium"})
        finally:
            polling_task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await polling_task

    async def test_empty_poll_repeats_same_offset_without_duplicate_poll(self) -> None:
        entered_second_poll = asyncio.Event()
        hold_second_poll = asyncio.Event()

        class EmptyPollingMessenger(RecordingMessenger):
            async def get_updates(self, **params: object) -> list[dict[str, Any]]:
                self.calls.append(("get_updates", params))
                if len(self.calls) == 1:
                    return []
                if len(self.calls) == 2:
                    entered_second_poll.set()
                    await hold_second_poll.wait()
                    return []
                raise AssertionError("There must not be overlapping getUpdates calls")

        messenger = EmptyPollingMessenger()
        dispatcher = self.make_dispatcher(MemoryStorage(), messenger)
        polling_task = asyncio.create_task(start_long_polling(dispatcher, messenger))
        try:
            await asyncio.wait_for(entered_second_poll.wait(), timeout=1)
            self.assertEqual(len(messenger.calls), 2)
            self.assertEqual(messenger.calls[0][1]["offset"], 0)
            self.assertEqual(messenger.calls[1][1]["offset"], 0)
        finally:
            polling_task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await polling_task

    async def test_sqlite_keeps_unfinished_order_after_reopening(self) -> None:
        migrations = Path(__file__).resolve().parents[1] / "migrations"
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = str(Path(temporary_directory) / "nested" / "orders.sqlite")
            storage = await SqliteStorage.create(database_path, str(migrations))
            await storage.create_user(
                telegram_user_id=12345,
                telegram_first_name="Test",
                telegram_last_name=None,
                telegram_username="tester",
                created_at=100,
                updated_at=100,
                state=WAITING_FOR_PIZZA_TYPE,
                order={},
            )
            await storage.save_order(
                telegram_user_id=12345,
                state=WAITING_FOR_DRINK,
                order={"type": "pepperoni", "size": "large"},
                updated_at=200,
            )
            await storage.aclose()

            reopened = await SqliteStorage.create(database_path, str(migrations))
            try:
                user = await reopened.get_user(12345)
                self.assertIsNotNone(user)
                assert user is not None
                self.assertEqual(user.state, WAITING_FOR_DRINK)
                self.assertEqual(user.order, {"type": "pepperoni", "size": "large"})
            finally:
                await reopened.aclose()


if __name__ == "__main__":
    unittest.main()
