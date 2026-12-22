from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from database.db import Database
from keyboards import main_keyboard

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message, db: Database) -> None:
    if message.from_user:
        await db.upsert_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
        )

    await message.answer(
        "Привет! Я PriceHunter — помощник для поиска выгодных предложений.\n\n"
        "Планирую поддерживать Wildberries, Ozon и Яндекс Маркет. "
        "Сейчас подготовлены меню, база и обработка ссылок; получение актуальных "
        "цен ещё подключается. Я не буду показывать непроверенные цены.",
        reply_markup=main_keyboard(),
    )
