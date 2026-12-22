from aiogram import F, Router
from aiogram.types import Message

from database.db import Database
from keyboards import main_keyboard

router = Router()


@router.message(F.text == "👤 Профиль")
async def profile_handler(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    count = await db.count_saved_products(message.from_user.id)
    await message.answer(
        f"Твой профиль PriceHunter\n\n"
        f"Сохранённых ссылок: {count}\n"
        "Тариф: бесплатный (тестовый режим).\n"
        "Автоматическое отслеживание цен пока не включено.",
        reply_markup=main_keyboard(),
    )


@router.message(F.text == "ℹ️ Как работает")
async def about_handler(message: Message) -> None:
    await message.answer(
        "PriceHunter должен находить один и тот же товар на разных площадках, "
        "сравнивать проверенные цены и помогать следить за их изменением.\n\n"
        "Главное правило: сравнивать точную модель/артикул, а не просто похожие товары. "
        "Сейчас это каркас проекта — реальные источники цен ещё проверяются.",
        reply_markup=main_keyboard(),
    )
