# Асинхронный Telegram-бот заказа пиццы

Учебный бот для заказа пиццы. Пользователь выбирает пиццу, размер и напиток inline-кнопками. Проект использует `asyncio`, `aiohttp` и `aiosqlite`: новые обновления принимаются независимо от HTTP-ответов на предыдущие действия.

## Сценарий заказа

`/start → Пицца → Размер → Напиток → Итог`

Повторный `/start` очищает сохранённый заказ и показывает меню пицц. На callback-запрос бот параллельно отправляет три метода Bot API: `deleteMessage`, `sendMessage` и `answerCallbackQuery`.

## Архитектура

- `bot/telegram_messenger.py` — асинхронный HTTP-клиент Telegram Bot API на общем `aiohttp.ClientSession`.
- `bot/long_polling.py` — один producer long polling, ограниченная `asyncio.Queue` и consumer, который запускает обработку каждого обновления отдельной задачей.
- `bot/dispatcher.py` — маршрутизация обновлений. `asyncio.Lock` сериализует шаги одного пользователя; разные пользователи обрабатываются одновременно.
- `bot/messenger.py` и `bot/storage.py` — асинхронные абстрактные интерфейсы.
- `bot/sqlite_storage.py` — асинхронная реализация хранилища через `aiosqlite`.
- `bot/catalog.py` — каталог кнопок, callback_data и подписей.
- `bot/handlers/` — обработчики команды запуска и этапов заказа.

Producer не ждёт завершения обработки обновлений: после получения пачки он ставит её в очередь и сразу отправляет следующий `getUpdates`. Пока запрос `getUpdates` не завершился, второй poll не запускается. Offset сдвигается после передачи каждого update в очередь.

## Каталог кнопок

| Этап | callback_data | Подпись |
|---|---|---|
| Пицца | `margherita` | Маргарита |
| Пицца | `pepperoni` | Пепперони |
| Пицца | `four_cheese` | Четыре сыра |
| Пицца | `hawaiian` | Гавайская |
| Пицца | `napoletano` | Неаполетано |
| Размер | `small` | Маленькая (25 см) |
| Размер | `medium` | Средняя (33 см) |
| Размер | `large` | Большая (40 см) |
| Напиток | `juice` | Сок |
| Напиток | `mors` | Морс |
| Напиток | `tea` | Чай |
| Напиток | `cola` | Кола |
| Напиток | `none` | Без напитка |

Всего поддерживается 75 комбинаций.

## Переменные окружения

| Переменная | Обязательная | Значение по умолчанию |
|---|---:|---|
| `TELEGRAM_TOKEN` | Да | — |
| `TELEGRAM_BASE_URL` | Нет | `https://api.telegram.org` |
| `DATABASE_PATH` | Нет | `database.sqlite3` |
| `MIGRATIONS_DIR` | Нет | каталог `migrations` проекта |

## Локальный запуск

```bash
make install
TELEGRAM_TOKEN="<token>" uv run python -m bot
```

## Проверки

```bash
make check
```

Отдельно доступны `make test`, `make ruff-cs-check`, `make ruff-linter-check` и `make mypy-check`.

## Docker

```bash
make build
docker volume create pizza-data
docker run --rm -it \
  -e TELEGRAM_TOKEN="<token>" \
  -e TELEGRAM_BASE_URL="https://api.telegram.org" \
  -v pizza-data:/data \
  unn-2026-akimov-bot-test
```

SQLite хранится в `/data/pizza.sqlite3`; Docker volume позволяет сохранить незавершённый заказ между перезапусками контейнера.
