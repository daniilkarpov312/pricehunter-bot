from aiogram import F, Router
from aiogram.types import Message

from app.database import Database
from app.handlers.search import process_search_query
from app.services.search import ProductSearchService

router = Router(name="misc")


@router.message(F.photo)
async def photo_not_ready_handler(message: Message) -> None:
    await message.answer(
        "Поиск по фотографии пока не подключён. Сейчас можешь отправить название товара или ссылку."
    )


@router.message(F.text)
async def free_text_search(
    message: Message, db: Database, product_search_service: ProductSearchService
) -> None:
    query = (message.text or "").strip()
    if not query or query.startswith("/") or not message.from_user:
        return
    await process_search_query(message, query, db, product_search_service)
