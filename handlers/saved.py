from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from database.db import Database
from handlers.states import SaveLinkStates
from keyboards import main_keyboard
from services.url_parser import detect_marketplace, looks_like_url

router = Router()


@router.message(F.text == "📌 Мои ссылки")
async def show_saved(message: Message, db: Database, state: FSMContext) -> None:
    if not message.from_user:
        return
    products = await db.get_saved_products(message.from_user.id)
    if not products:
        text = "Здесь пока пусто. Можешь сохранить ссылку на товар."
    else:
        lines = ["Твои сохранённые ссылки:"]
        for product_id, title, url, marketplace in products[:30]:
            lines.append(f"\n{product_id}. {title} — {marketplace}\n{url}")
        text = "\n".join(lines)

    await message.answer(
        text + "\n\nСохранение ссылки не означает, что цена уже отслеживается.",
        reply_markup=main_keyboard(),
    )
    await message.answer("Чтобы добавить ссылку, нажми /save")


@router.message(F.text == "/save")
async def ask_link(message: Message, state: FSMContext) -> None:
    await state.set_state(SaveLinkStates.waiting_for_link)
    await message.answer("Пришли полную ссылку на товар с https://")


@router.message(SaveLinkStates.waiting_for_link)
async def receive_link(message: Message, state: FSMContext, db: Database) -> None:
    url = (message.text or "").strip()
    if not looks_like_url(url):
        await message.answer("Нужна полная ссылка, начинающаяся с https://")
        return

    marketplace = detect_marketplace(url)
    if not marketplace:
        await message.answer("Поддерживаются ссылки на Wildberries, Ozon и Яндекс Маркет.")
        return

    if not message.from_user:
        await state.clear()
        return

    added = await db.add_saved_product(
        message.from_user.id,
        title="Сохранённый товар",
        url=url,
        marketplace=marketplace,
    )
    await state.clear()
    await message.answer(
        "Ссылка сохранена." if added else "Эта ссылка уже есть в твоём списке.",
        reply_markup=main_keyboard(),
    )
