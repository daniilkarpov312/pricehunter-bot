from aiogram import F, Router
from aiogram.types import Message

from app.database import Database
from app.keyboards import main_keyboard

router = Router(name="misc")


@router.message(F.photo)
async def photo_not_ready_handler(message: Message) -> None:
    await message.answer(
        "Поиск по фотографии пока не подключён. Сейчас можешь отправить название товара или ссылку."
    )


@router.message(F.text)
async def free_text_search(message: Message, db: Database) -> None:
    query = (message.text or "").strip()
    if not query or query.startswith("/") or not message.from_user:
        return
    await db.upsert_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
    )
    await db.add_search(message.from_user.id, query)
    await message.answer(
        "Запрос записан в историю. Автоматический поиск по каталогам пока не активирован: "
        "ожидаем подтверждённые источники данных маркетплейсов.",
        reply_markup=main_keyboard(),
    )
