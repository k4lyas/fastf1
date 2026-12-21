import asyncio
import logging
import os
import socket
import sys
import traceback

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramConflictError
from aiogram.types import BotCommand

from bot.config import BOT_TOKEN, LOCK_PATH, LOG_FILE
from bot.handlers import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def acquire_single_instance_lock():
    """Защита от повторного запуска процесса с одним и тем же токеном."""
    lock_file = open(LOCK_PATH, "a+")
    try:
        lock_file.seek(0)
        if os.name == "nt":
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (OSError, PermissionError):
        sys.stderr.write(
            "Бот уже запущен (обнаружен работающий процесс f1.py). Выход.\n"
        )
        sys.exit(1)
    return lock_file


def create_bot() -> Bot:
    session = AiohttpSession()
    # Принудительно используем только IPv4 для стабильности с VPN
    session._connector_init["family"] = socket.AF_INET
    return Bot(token=BOT_TOKEN, session=session)


async def start_health_server():
    """Лёгкий HTTP-сервер для Render Web Service (запускается только если задан PORT)."""
    port = os.getenv("PORT")
    if not port:
        return None

    from aiohttp import web

    async def handle(_request):
        return web.Response(text="OK")

    app = web.Application()
    app.router.add_get("/", handle)
    app.router.add_get("/health", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(port))
    await site.start()
    logger.info(f"Health-check сервер запущен на порту {port}")
    return runner


async def main():
    dp = Dispatcher()
    dp.include_router(router)

    health_runner = await start_health_server()
    try:
        while True:
            bot = create_bot()
            try:
                logger.info("Подключение к серверам Telegram...")
                await bot.delete_webhook(drop_pending_updates=False)
                await bot.set_my_commands(
                    [
                        BotCommand(command="weekend", description="Результаты Гран-при"),
                        BotCommand(command="calendar", description="Календарь сезона"),
                        BotCommand(command="drivers", description="Личный зачёт пилотов"),
                        BotCommand(
                            command="constructors", description="Кубок конструкторов"
                        ),
                    ]
                )
                logger.info("Бот успешно запущен и готов к работе!")
                await dp.start_polling(bot, polling_timeout=10)
                logger.warning(
                    "Опрос Telegram завершился. Переподключение через 5 секунд..."
                )
            except TelegramConflictError:
                logger.error(
                    "Конфликт polling: другой экземпляр бота уже запущен с этим токеном! "
                    "Повтор через 10 секунд..."
                )
                await asyncio.sleep(5)
            except Exception as e:
                logger.warning(f"Ошибка связи с Telegram ({e}). Повтор через 5 секунд...")
                logger.debug(traceback.format_exc())
            finally:
                try:
                    await bot.session.close()
                except Exception:
                    pass
            await asyncio.sleep(5)
    finally:
        if health_runner is not None:
            await health_runner.cleanup()


if __name__ == "__main__":
    _lock_file = acquire_single_instance_lock()
    asyncio.run(main())
