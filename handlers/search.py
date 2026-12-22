from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from database.db import Database
from handlers.states import SearchStates
from keyboards import main_keyboard
from services.url_parser import detect_marketplace, looks_like_url

router = Router()


@router.message(F.text == "🔎 Найти товар")
async def ask_search(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchStates.waiting_for_query)
    await message.answer(
        "Отправь название товара или ссылку на карточку маркетплейса.\n"
        "Поиск по фотографии добавим отдельным этапом."
    )


@router.message(SearchStates.waiting_for_query)
async def receive_search(message: Message, state: FSMContext, db: Database) -> None:
    query = (message.text or "").strip()
    if not query:
        await message.answer("Пришли текстовый запрос или ссылку.")
        return

    if message.from_user:
        await db.add_search(message.from_user.id, query)

    await state.clear()

    if looks_like_url(query):
        marketplace = detect_marketplace(query)
        if marketplace:
            await message.answer(
                f"Распознал ссылку на {marketplace}.\n\n"
                "Получение карточки и проверка актуальной цены пока не подключены. "
                "Сохрани ссылку через раздел «📌 Мои ссылки», если хочешь оставить её в списке.",
                reply_markup=main_keyboard(),
            )
        else:
            await message.answer(
                "Пока распознаю ссылки только на Wildberries, Ozon и Яндекс Маркет.",
                reply_markup=main_keyboard(),
            )
        return

    await message.answer(
        "Запрос сохранён в истории. Модуль получения предложений с маркетплейсов "
        "ещё не подключён, поэтому сейчас не могу честно показать цены или назвать "
        "самый дешёвый магазин.",
        reply_markup=main_keyboard(),
    )
