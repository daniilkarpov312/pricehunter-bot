from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.database import Database
from app.handlers.states import SaveLinkStates
from app.keyboards import main_keyboard
from app.services.url_parser import detect_marketplace, normalize_url

router = Router(name="saved")


@router.message(F.text == "📌 Мои товары")
async def show_saved(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    products = await db.get_saved_products(message.from_user.id)
    if not products:
        await message.answer(
            "Список пока пуст. Добавить товар можно командой /save.",
            reply_markup=main_keyboard(),
        )
        return
    lines = ["<b>Сохранённые товары</b>"]
    for product_id, title, url, marketplace in products:
        lines.append(
            f"\n<b>{product_id}. {escape(title)}</b> · {escape(marketplace)}\n{escape(url)}"
        )
    lines.append("\nУдалить товар: /delete ID (например, /delete 3).")
    await message.answer(
        "\n".join(lines),
        reply_markup=main_keyboard(),
        disable_web_page_preview=True,
    )


@router.message(Command("save"))
async def ask_link(message: Message, state: FSMContext) -> None:
    await state.set_state(SaveLinkStates.waiting_for_link)
    await message.answer(
        "Пришли ссылку на товар с Wildberries, Ozon или Яндекс Маркета. "
        "Для отмены отправь /cancel."
    )


@router.message(Command("delete"))
async def delete_link(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer(
            "Формат команды: /delete ID. Посмотреть ID можно в разделе «Мои товары»."
        )
        return
    deleted = await db.delete_saved_product(message.from_user.id, int(parts[1]))
    await message.answer(
        "Товар удалён." if deleted else "Не нашёл такой товар в твоём списке.",
        reply_markup=main_keyboard(),
    )


@router.message(SaveLinkStates.waiting_for_link)
async def receive_link(
    message: Message, state: FSMContext, db: Database, max_saved_products: int
) -> None:
    raw_url = (message.text or "").strip()
    url = normalize_url(raw_url)
    marketplace = detect_marketplace(url or "")
    if not url or not marketplace:
        await message.answer(
            "Не смог распознать ссылку. Нужна ссылка на Wildberries, Ozon или Яндекс Маркет."
        )
        return
    if not message.from_user:
        await state.clear()
        return
    await db.upsert_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
    )
    if await db.count_saved_products(message.from_user.id) >= max_saved_products:
        await message.answer(f"Достигнут лимит сохранённых ссылок: {max_saved_products}.")
        await state.clear()
        return
    added, product_id = await db.add_saved_product(
        message.from_user.id, "Сохранённый товар", url, marketplace
    )
    await state.clear()
    if added:
        await message.answer(
            f"Ссылка сохранена (ID: {product_id}).\n"
            "Это закладка, а не активное отслеживание цены: получение цен ещё не подключено.",
            reply_markup=main_keyboard(),
        )
    else:
        await message.answer(
            "Эта ссылка уже есть в твоём списке.", reply_markup=main_keyboard()
        )
