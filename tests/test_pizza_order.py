import unittest
from typing import Any
from unittest.mock import Mock, call

from bot.catalog import (
    DRINK_PROMPT,
    DRINKS,
    FINISHED,
    PIZZA_PROMPT,
    PIZZAS,
    SIZE_PROMPT,
    SIZES,
    WAITING_FOR_DRINK,
    WAITING_FOR_PIZZA_SIZE,
    WAITING_FOR_PIZZA_TYPE,
    inline_keyboard,
    label,
)
from bot.clock import Clock
from bot.dispatcher import Dispatcher
from bot.handlers import get_handlers
from bot.messenger import Messenger
from bot.storage import Storage, User


class FixedClock(Clock):
    def now(self) -> int:
        return 20261128


class MemoryStorage(Storage):
    def __init__(self) -> None:
        self.users: dict[int, User] = {}
        self.updates: list[dict[str, Any]] = []

    def add_update(self, update: dict[str, Any], created_at: int) -> None:
        self.updates.append(update)
        _ = created_at

    def get_user(self, telegram_user_id: int) -> User | None:
        return self.users.get(telegram_user_id)

    def create_user(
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

    def update_profile(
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

    def save_order(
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


def callback_update(callback_value: str, user_id: int = 7001) -> dict[str, Any]:
    return {
        "update_id": 1,
        "callback_query": {
            "id": "callback-123",
            "from": {"id": user_id, "first_name": "Test"},
            "message": {
                "message_id": 55,
                "chat": {"id": -100200, "type": "supergroup"},
            },
            "data": callback_value,
        },
    }


def start_update(user_id: int = 7001) -> dict[str, Any]:
    return {
        "update_id": 2,
        "message": {
            "message_id": 56,
            "from": {"id": user_id, "first_name": "Test"},
            "chat": {"id": -100200, "type": "supergroup"},
            "text": "/start",
        },
    }


def assert_callback_calls(
    test: unittest.TestCase,
    messenger: Mock,
    prompt: str,
    options: tuple[tuple[str, str], ...] | None,
) -> None:
    send_kwargs: dict[str, object] = {
        "chat_id": -100200,
        "text": prompt,
    }
    if options is not None:
        send_kwargs["reply_markup"] = inline_keyboard(options)
    test.assertEqual(
        messenger.method_calls,
        [
            call.delete_message(chat_id=-100200, message_id=55),
            call.send_message(**send_kwargs),
            call.answer_callback_query(callback_query_id="callback-123"),
        ],
    )


class PizzaOrderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.storage = MemoryStorage()
        self.messenger = Mock(spec=Messenger)
        self.dispatcher = Dispatcher(self.messenger, self.storage)
        self.dispatcher.add_handlers(*get_handlers(FixedClock()))

    def _create_user(self, state: str, order: dict[str, str] | None = None) -> None:
        self.storage.create_user(
            telegram_user_id=7001,
            telegram_first_name="Test",
            telegram_last_name=None,
            telegram_username="tester",
            created_at=1,
            updated_at=1,
            state=state,
            order={} if order is None else order,
        )

    def test_start_restarts_order_and_sends_only_pizza_menu(self) -> None:
        self._create_user(
            WAITING_FOR_DRINK,
            {"type": "pepperoni", "size": "large"},
        )

        self.dispatcher.dispatch(start_update())

        user = self.storage.get_user(7001)
        self.assertIsNotNone(user)
        assert user is not None
        self.assertEqual(user.state, WAITING_FOR_PIZZA_TYPE)
        self.assertEqual(user.order, {})
        self.messenger.send_message.assert_called_once_with(
            chat_id=-100200,
            text=PIZZA_PROMPT,
            reply_markup=inline_keyboard(PIZZAS),
        )
        self.messenger.delete_message.assert_not_called()
        self.messenger.answer_callback_query.assert_not_called()

    def test_all_75_catalog_combinations_are_accepted(self) -> None:
        for pizza_value, pizza_label in PIZZAS:
            for size_value, size_label in SIZES:
                for drink_value, drink_label in DRINKS:
                    with self.subTest(
                        pizza=pizza_value,
                        size=size_value,
                        drink=drink_value,
                    ):
                        self.storage = MemoryStorage()
                        self.messenger = Mock(spec=Messenger)
                        self.dispatcher = Dispatcher(self.messenger, self.storage)
                        self.dispatcher.add_handlers(*get_handlers(FixedClock()))
                        self._create_user(WAITING_FOR_PIZZA_TYPE)

                        self.dispatcher.dispatch(callback_update(pizza_value))
                        user = self.storage.get_user(7001)
                        self.assertIsNotNone(user)
                        assert user is not None
                        self.assertEqual(user.state, WAITING_FOR_PIZZA_SIZE)
                        self.assertEqual(user.order, {"type": pizza_value})
                        assert_callback_calls(self, self.messenger, SIZE_PROMPT, SIZES)

                        self.messenger.reset_mock()
                        self.dispatcher.dispatch(callback_update(size_value))
                        user = self.storage.get_user(7001)
                        self.assertIsNotNone(user)
                        assert user is not None
                        self.assertEqual(user.state, WAITING_FOR_DRINK)
                        self.assertEqual(
                            user.order,
                            {"type": pizza_value, "size": size_value},
                        )
                        assert_callback_calls(self, self.messenger, DRINK_PROMPT, DRINKS)

                        self.messenger.reset_mock()
                        self.dispatcher.dispatch(callback_update(drink_value))
                        user = self.storage.get_user(7001)
                        self.assertIsNotNone(user)
                        assert user is not None
                        self.assertEqual(user.state, FINISHED)
                        self.assertEqual(
                            user.order,
                            {
                                "type": pizza_value,
                                "size": size_value,
                                "drink": drink_value,
                            },
                        )
                        self.assertEqual(
                            self.messenger.method_calls,
                            [
                                call.delete_message(chat_id=-100200, message_id=55),
                                call.send_message(
                                    chat_id=-100200,
                                    text=(
                                        f"Ваш заказ:\nПицца: {pizza_label}\n"
                                        f"Размер: {size_label}\nНапиток: {drink_label}"
                                    ),
                                ),
                                call.answer_callback_query(
                                    callback_query_id="callback-123"
                                ),
                            ],
                        )

    def test_unknown_callback_is_acknowledged_and_current_menu_is_repeated(self) -> None:
        self._create_user(WAITING_FOR_PIZZA_SIZE, {"type": "margherita"})

        self.dispatcher.dispatch(callback_update("not-a-real-option"))

        user = self.storage.get_user(7001)
        self.assertIsNotNone(user)
        assert user is not None
        self.assertEqual(user.state, WAITING_FOR_PIZZA_SIZE)
        self.assertEqual(user.order, {"type": "margherita"})
        assert_callback_calls(self, self.messenger, SIZE_PROMPT, SIZES)

    def test_non_start_text_repeats_current_menu_without_callback_calls(self) -> None:
        self._create_user(WAITING_FOR_PIZZA_TYPE)
        update = start_update()
        update["message"]["text"] = "hello"

        self.dispatcher.dispatch(update)

        self.messenger.send_message.assert_called_once_with(
            chat_id=-100200,
            text=PIZZA_PROMPT,
            reply_markup=inline_keyboard(PIZZAS),
        )
        self.messenger.delete_message.assert_not_called()
        self.messenger.answer_callback_query.assert_not_called()

    def test_callback_after_completed_order_is_acknowledged(self) -> None:
        self._create_user(
            FINISHED,
            {"type": "margherita", "size": "medium", "drink": "tea"},
        )

        self.dispatcher.dispatch(callback_update("small"))

        self.assertEqual(
            self.messenger.method_calls,
            [
                call.delete_message(chat_id=-100200, message_id=55),
                call.send_message(
                    chat_id=-100200,
                    text="Заказ уже оформлен. Отправьте /start, чтобы начать новый.",
                ),
                call.answer_callback_query(callback_query_id="callback-123"),
            ],
        )

    def test_catalog_labels_match_button_text(self) -> None:
        self.assertEqual(label(PIZZAS, "four_cheese"), "Четыре сыра")
        self.assertEqual(label(SIZES, "large"), "Большая (40 см)")
        self.assertEqual(label(DRINKS, "none"), "Без напитка")


if __name__ == "__main__":
    unittest.main()
