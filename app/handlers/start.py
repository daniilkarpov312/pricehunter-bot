from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.database import Database
from app.keyboards import main_keyboard

router = Router(name="start")


@router.message(CommandStart())
async def start_handler(message: Message, db: Database, state: FSMContext) -> None:
    await state.clear()
    if message.from_user:
        await db.upsert_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
        )
    await message.answer(
        "Привет! Я <b>PriceHunter</b> — помощник для поиска выгодных предложений.\n\n"
        "Можно отправить название товара или ссылку на Wildberries, Ozon либо Яндекс Маркет. "
        "Я сохраню запросы и ссылки.\n\n"
        "<b>Важно:</b> автоматическое получение цен и уведомления пока не активированы: "
        "для них нужны разрешённые источники данных маркетплейсов. Я не показываю выдуманные цены.",
        reply_markup=main_keyboard(),
    )
