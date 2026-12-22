from html import escape

from aiogram import F, Router
from aiogram.types import Message

from app.database import Database
from app.keyboards import main_keyboard

router = Router(name="profile")


@router.message(F.text == "👤 Профиль")
async def profile_handler(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    saved, tracked, searches = await db.get_profile_stats(message.from_user.id)
    await message.answer(
        "<b>Твой профиль PriceHunter</b>\n\n"
        f"Сохранённых товаров: {saved}\n"
        f"Запросов в истории: {searches}\n"
        f"Активных отслеживаний: {tracked}\n\n"
        "Тариф: бесплатный тестовый режим.",
        reply_markup=main_keyboard(),
    )


@router.message(F.text == "ℹ️ Как работает")
async def about_handler(message: Message) -> None:
    await message.answer(
        "<b>Как должен работать PriceHunter</b>\n\n"
        "1. Ищет товар по названию, ссылке или фото.\n"
        "2. Сопоставляет именно одну модель/артикул, а не просто похожие товары.\n"
        "3. Сравнивает проверенные предложения.\n"
        "4. Следит за ценой и присылает уведомление при снижении.\n\n"
        "Сейчас работают меню, история запросов и сохранение ссылок. "
        "Поиск каталогов, фото-распознавание и автоматический мониторинг включим после подключения "
        "доступных и разрешённых источников данных.",
        reply_markup=main_keyboard(),
    )


@router.message(F.text == "🕘 История")
async def history_handler(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    history = await db.get_search_history(message.from_user.id, limit=10)
    if not history:
        await message.answer("История пока пустая.", reply_markup=main_keyboard())
        return
    lines = ["<b>Последние запросы</b>"]
    lines.extend(f"• {escape(query)}" for query, _created_at in history)
    await message.answer("\n".join(lines), reply_markup=main_keyboard())
