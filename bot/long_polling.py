import asyncio
import logging
from typing import Any

from bot.dispatcher import Dispatcher
from bot.messenger import Messenger
from bot.telegram_messenger import POLLING_TIMEOUT

POLLING_LIMIT = 100
QUEUE_MAXSIZE = POLLING_LIMIT
RETRY_DELAY = 5
ALLOWED_UPDATES = ["message", "callback_query"]

logger = logging.getLogger(__name__)


async def produce_updates(
    messenger: Messenger,
    queue: asyncio.Queue[dict[str, Any]],
    offset: int = 0,
) -> None:
    while True:
        try:
            updates = await messenger.get_updates(
                offset=offset,
                timeout=POLLING_TIMEOUT,
                limit=POLLING_LIMIT,
                allowed_updates=ALLOWED_UPDATES.copy(),
            )
            for update in updates:
                await queue.put(update)
                update_id = update.get("update_id")
                if isinstance(update_id, int):
                    offset = max(offset, update_id + 1)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Polling failed; retrying in %s seconds", RETRY_DELAY)
            await asyncio.sleep(RETRY_DELAY)


async def consume_updates(
    dispatcher: Dispatcher,
    queue: asyncio.Queue[dict[str, Any]],
    task_group: asyncio.TaskGroup,
) -> None:
    while True:
        update = await queue.get()
        task_group.create_task(_dispatch_one(dispatcher, queue, update))


async def _dispatch_one(
    dispatcher: Dispatcher,
    queue: asyncio.Queue[dict[str, Any]],
    update: dict[str, Any],
) -> None:
    try:
        await dispatcher.dispatch(update)
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("Dispatch failed")
    finally:
        queue.task_done()


async def start_long_polling(dispatcher: Dispatcher, messenger: Messenger) -> None:
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=QUEUE_MAXSIZE)
    async with asyncio.TaskGroup() as task_group:
        task_group.create_task(produce_updates(messenger, queue))
        task_group.create_task(consume_updates(dispatcher, queue, task_group))
