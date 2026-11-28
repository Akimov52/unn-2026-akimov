import tempfile
import unittest
from pathlib import Path

from bot.sqlite_storage import SqliteStorage
from bot.storage import Storage

MIGRATIONS = str(Path(__file__).resolve().parents[1] / "migrations")


class SqliteStorageTests(unittest.TestCase):
    def test_unfinished_order_survives_reopening_database(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = str(Path(temporary_directory) / "nested" / "orders.sqlite")
            storage: Storage = SqliteStorage(database_path, MIGRATIONS)
            storage.create_user(
                telegram_user_id=12345,
                telegram_first_name="Test",
                telegram_last_name=None,
                telegram_username="tester",
                created_at=100,
                updated_at=100,
                state="waiting_for_pizza_type",
                order={},
            )
            storage.save_order(
                telegram_user_id=12345,
                state="waiting_for_drink",
                order={"type": "pepperoni", "size": "large"},
                updated_at=200,
            )

            reopened = SqliteStorage(database_path, MIGRATIONS)
            user = reopened.get_user(12345)

            self.assertIsNotNone(user)
            assert user is not None
            self.assertEqual(user.state, "waiting_for_drink")
            self.assertEqual(
                user.order,
                {"type": "pepperoni", "size": "large"},
            )
            reopened.close()
            storage.close()

    def test_get_user_returns_none_for_unknown_user(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_path = str(Path(temporary_directory) / "orders.sqlite")
            storage = SqliteStorage(database_path, MIGRATIONS)
            self.assertIsNone(storage.get_user(999))
            storage.close()


if __name__ == "__main__":
    unittest.main()
