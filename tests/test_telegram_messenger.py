import json
import unittest
from unittest.mock import patch

from bot.telegram_messenger import TelegramMessenger


class FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self._body


class TelegramMessengerTests(unittest.TestCase):
    def test_get_updates_uses_configured_base_url_and_token(self) -> None:
        messenger = TelegramMessenger(
            token="test-token",
            base_url="https://test.example/custom-api/",
        )

        with patch(
            "bot.telegram_messenger.urllib.request.urlopen",
            return_value=FakeResponse(b'{"ok": true, "result": []}'),
        ) as urlopen:
            updates = messenger.get_updates(
                offset=0,
                timeout=30,
                limit=100,
                allowed_updates=["message", "callback_query"],
            )

        self.assertEqual(updates, [])
        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://test.example/custom-api/bottest-token/getUpdates",
        )
        self.assertEqual(request.method, "POST")
        self.assertEqual(
            json.loads(request.data),
            {
                "offset": 0,
                "timeout": 30,
                "limit": 100,
                "allowed_updates": ["message", "callback_query"],
            },
        )

    def test_callback_api_methods_use_correct_method_names(self) -> None:
        messenger = TelegramMessenger("token", "https://example.test")
        cases = [
            (
                messenger.delete_message,
                {"chat_id": 10, "message_id": 20},
                "deleteMessage",
                b'{"ok": true, "result": true}',
            ),
            (
                messenger.answer_callback_query,
                {"callback_query_id": "query-1"},
                "answerCallbackQuery",
                b'{"ok": true, "result": true}',
            ),
        ]
        for method, params, api_method, body in cases:
            with self.subTest(api_method=api_method):
                with patch(
                    "bot.telegram_messenger.urllib.request.urlopen",
                    return_value=FakeResponse(body),
                ) as urlopen:
                    self.assertTrue(method(**params))
                request = urlopen.call_args.args[0]
                self.assertEqual(request.full_url, f"https://example.test/bottoken/{api_method}")
                self.assertEqual(json.loads(request.data), params)


if __name__ == "__main__":
    unittest.main()
