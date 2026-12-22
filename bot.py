from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from app.database import Database
from app.handlers import cancel, misc, profile, saved, search, start
from app.marketplaces.registry import registry
from app.services.search import ProductSearchService
from config import ensure_database_directory, load_settings


async def main() -> None:
    settings = load_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    ensure_database_directory(settings.database_path)
    db = Database(settings.database_path)
    await db.init()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp["db"] = db
    dp["max_saved_products"] = settings.max_saved_products
    dp["product_search_service"] = ProductSearchService(registry)

    dp.include_router(cancel.router)
    dp.include_router(start.router)
    dp.include_router(search.router)
    dp.include_router(saved.router)
    dp.include_router(profile.router)
    dp.include_router(misc.router)

    await bot.set_my_commands([
        BotCommand(command="start", description="Запустить бота"),
        BotCommand(command="save", description="Сохранить товар"),
        BotCommand(command="delete", description="Удалить сохранённый товар"),
        BotCommand(command="privacy", description="Информация о данных"),
        BotCommand(command="export_data", description="Скачать мои данные"),
        BotCommand(command="help", description="Справка по командам"),
        BotCommand(command="status", description="Состояние источников цен"),
        BotCommand(command="delete_me", description="Удалить мои данные"),
        BotCommand(command="cancel", description="Отменить действие"),
    ])

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("PriceHunter stopped")
