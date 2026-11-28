# Telegram pizza ordering bot

Учебный Telegram-бот для оформления заказа пиццы. Пользователь отправляет /start, затем выбирает пиццу, размер и напиток с помощью inline-кнопок. Незавершённый заказ каждого пользователя сохраняется в SQLite и переживает перезапуск процесса.

## Сценарий заказа

/start → Пицца → Размер → Напиток → Итог

Для каждого callback бот удаляет сообщение с нажатой клавиатурой, отправляет следующий экран и подтверждает callback-запрос. Повторный /start очищает предыдущий выбор и начинает новый заказ.

## Архитектура

- bot/messenger.py — абстрактный интерфейс Bot API.
- bot/telegram_messenger.py — HTTP-реализация интерфейса; запросы идут на {TELEGRAM_BASE_URL}/bot{TELEGRAM_TOKEN}/{method}.
- bot/long_polling.py — получение message и callback_query, управление offset.
- bot/dispatcher.py — получение состояния пользователя и передача обновления обработчикам.
- bot/storage.py — абстракция хранилища и модель пользователя.
- bot/sqlite_storage.py — реализация хранилища через стандартный sqlite3.
- bot/catalog.py — единый каталог callback_data и подписей кнопок.
- bot/handlers/ — регистрация пользователя, команда запуска и три этапа заказа.

Поток обработки: long polling → Dispatcher → Handler → Messenger/Storage. Обработчики зависят от интерфейсов Messenger и Storage, а не от HTTP- и SQLite-реализаций.

## Каталог кнопок

| Этап | callback_data | Подпись |
|---|---|---|
| Пицца | margherita | Маргарита |
| Пицца | pepperoni | Пепперони |
| Пицца | four_cheese | Четыре сыра |
| Пицца | hawaiian | Гавайская |
| Пицца | napoletano | Неаполетано |
| Размер | small | Маленькая (25 см) |
| Размер | medium | Средняя (33 см) |
| Размер | large | Большая (40 см) |
| Напиток | juice | Сок |
| Напиток | mors | Морс |
| Напиток | tea | Чай |
| Напиток | cola | Кола |
| Напиток | none | Без напитка |

Всего поддерживается 5 × 3 × 5 = 75 комбинаций, включая вариант без напитка.

## Переменные окружения

| Переменная | Обязательная | Значение по умолчанию |
|---|---:|---|
| TELEGRAM_TOKEN | Да | — |
| TELEGRAM_BASE_URL | Нет | https://api.telegram.org |
| DATABASE_PATH | Нет | database.sqlite3 |
| MIGRATIONS_DIR | Нет | Каталог migrations проекта |

## Локальный запуск

```bash
make install
TELEGRAM_TOKEN="<token>" uv run python -m bot
```

При необходимости можно явно указать адрес Bot API и путь к базе:

```bash
TELEGRAM_TOKEN="<token>" TELEGRAM_BASE_URL="https://api.telegram.org" DATABASE_PATH="./data/pizza.sqlite3" uv run python -m bot
```

## Проверки

```bash
make check
```

Отдельные команды:

```bash
make test
make ruff-cs-check
make ruff-cs-fix
make ruff-linter-check
make ruff-linter-fix
make mypy-check
```

## Docker

Сборка:

```bash
make build
```

Запуск с постоянным Docker volume для SQLite:

```bash
docker volume create pizza-data
docker run --rm -e TELEGRAM_TOKEN="<token>" -e TELEGRAM_BASE_URL="https://api.telegram.org" -v pizza-data:/data unn-2026-akimov-bot-test
```

Каталог базы данных находится в /data. При использовании volume файл SQLite переживает пересоздание контейнера.

## GitHub Actions и GHCR

При Pull Request в master workflow выполняет Ruff, Mypy, unit-тесты и сборку Docker-образа. После push/merge в master образ публикуется в GitHub Container Registry:

ghcr.io/akimov52/unn-2026-akimov:latest
