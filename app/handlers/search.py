from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.database import Database
from app.handlers.states import SearchStates
from app.keyboards import main_keyboard
from app.services.url_parser import detect_marketplace, normalize_url

router = Router(name="search")


@router.message(F.text == "🔎 Найти товар")
async def ask_search(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchStates.waiting_for_query)
    await message.answer(
        "Отправь название товара или ссылку на карточку маркетплейса. Для отмены отправь /cancel."
    )


@router.message(SearchStates.waiting_for_query, F.text & ~F.text.startswith("/"))
async def receive_search(message: Message, state: FSMContext, db: Database) -> None:
    query = (message.text or "").strip()
    if not query:
        await message.answer("Пришли название товара или ссылку текстом.")
        return
    if message.from_user:
        await db.upsert_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
        )
        await db.add_search(message.from_user.id, query)
    await state.clear()

    normalized = normalize_url(query)
    if normalized:
        marketplace = detect_marketplace(normalized)
        if marketplace:
            await message.answer(
                f"Распознал ссылку на <b>{marketplace}</b>.\n\n"
                "Получение карточки и актуальной цены пока не подключено. "
                "Чтобы сохранить ссылку, используй команду /save.",
                reply_markup=main_keyboard(),
            )
        else:
            await message.answer(
                "Это ссылка, но пока я поддерживаю только Wildberries, Ozon и Яндекс Маркет.",
                reply_markup=main_keyboard(),
            )
        return

    await message.answer(
        "Запрос записан в историю. Поиск по каталогам пока не активирован: "
        "официальные API продавцов не дают универсального публичного поиска по всем товарам. "
        "Подключать обход ограничений и выдавать его за надёжный источник я не буду.",
        reply_markup=main_keyboard(),
    )
