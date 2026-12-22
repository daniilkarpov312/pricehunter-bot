from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.database import Database
from app.handlers.states import SearchStates
from app.keyboards import main_keyboard
from app.services.search import ProductSearchService
from app.services.search_results import format_search_report
from app.services.url_parser import detect_marketplace, normalize_url

router = Router(name="search")


async def process_search_query(
    message: Message,
    query: str,
    db: Database,
    search_service: ProductSearchService,
) -> None:
    query = query.strip()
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

    normalized = normalize_url(query)
    if normalized:
        marketplace = detect_marketplace(normalized)
        if marketplace:
            await message.answer(
                f"Распознал ссылку на <b>{marketplace}</b>.\n\n"
                "Сохранить её можно командой /save. Получение карточки по ссылке "
                "будет доступно после подключения разрешённого источника данных.",
                reply_markup=main_keyboard(),
            )
        else:
            await message.answer(
                "Это ссылка, но пока поддерживаются только Wildberries, Ozon и Яндекс Маркет.",
                reply_markup=main_keyboard(),
            )
        return

    report = await search_service.search(query)
    await message.answer(
        format_search_report(report, query=query),
        reply_markup=main_keyboard(),
        disable_web_page_preview=True,
    )


@router.message(F.text == "🔎 Найти товар")
async def ask_search(message: Message, state: FSMContext) -> None:
    await state.set_state(SearchStates.waiting_for_query)
    await message.answer(
        "Отправь название товара или ссылку на карточку Wildberries, Ozon либо Яндекс Маркета. "
        "Для отмены отправь /cancel."
    )


@router.message(SearchStates.waiting_for_query, F.text & ~F.text.startswith("/"))
async def receive_search(
    message: Message,
    state: FSMContext,
    db: Database,
    product_search_service: ProductSearchService,
) -> None:
    await state.clear()
    await process_search_query(message, message.text or "", db, product_search_service)
