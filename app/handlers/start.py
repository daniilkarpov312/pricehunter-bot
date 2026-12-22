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
        "Отправь название товара, и я проверю подключённые источники Wildberries, Ozon "
        "и Яндекс Маркета, затем сгруппирую одинаковые модели и сравню цены. "
        "Можно также сохранить ссылку на товар.\n\n"
        "<b>Сейчас:</b> механизм поиска и анализа подключён к боту, но реальные "
        "источники каталогов ещё не активированы. Поэтому я не показываю выдуманные цены.",
        reply_markup=main_keyboard(),
    )
