from html import escape
import json

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, Message

from app.database import Database
from app.handlers.states import DeleteAccountStates
from app.keyboards import main_keyboard
from app.marketplaces.registry import registry

router = Router(name="profile")


@router.message(Command("delete_me"))
async def ask_delete_account(message: Message, state: FSMContext) -> None:
    await state.set_state(DeleteAccountStates.waiting_for_confirmation)
    await message.answer(
        "⚠️ <b>Удаление аккаунта PriceHunter</b>\n\n"
        "Будут безвозвратно удалены профиль, история запросов, сохранённые ссылки, "
        "отслеживания и история цен. Это действие нельзя отменить.\n\n"
        "Чтобы подтвердить, отправь ровно: <code>УДАЛИТЬ МОИ ДАННЫЕ</code>. "
        "Для отмены отправь /cancel."
    )


@router.message(DeleteAccountStates.waiting_for_confirmation)
async def confirm_delete_account(
    message: Message, state: FSMContext, db: Database
) -> None:
    if (message.text or "").strip() != "УДАЛИТЬ МОИ ДАННЫЕ":
        await state.clear()
        await message.answer(
            "Удаление отменено. Данные аккаунта сохранены.",
            reply_markup=main_keyboard(),
        )
        return
    if not message.from_user:
        await state.clear()
        return
    deleted = await db.delete_user_data(message.from_user.id)
    await state.clear()
    if deleted:
        await message.answer(
            "Твои данные PriceHunter удалены. Чтобы начать заново, отправь /start."
        )
    else:
        await message.answer(
            "Аккаунт уже не найден. Чтобы начать заново, отправь /start."
        )


@router.message(Command("privacy"))
async def privacy_handler(message: Message) -> None:
    await message.answer(
        "<b>Данные и конфиденциальность PriceHunter</b>\n\n"
        "Для работы бота сохраняются Telegram ID, имя пользователя и имя профиля, "
        "история поисковых запросов и добавленные тобой ссылки на товары. "
        "В будущем, после запуска мониторинга, здесь также могут храниться настройки "
        "отслеживания и история цен.\n\n"
        "Данные используются для работы функций бота и разделяются по Telegram ID. "
        "Не отправляй боту пароли, платёжные данные или приватные ссылки.\n\n"
        "Удалить профиль и связанные записи можно командой /delete_me. "
        "Перед удалением бот попросит отдельное подтверждение.\n\n"
        "Контакт для вопросов по данным: владелец бота."
    )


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
        "<b>Как работает PriceHunter</b>\n\n"
        "1. Ищет товар в подключённых каталогах Wildberries, Ozon и Яндекс Маркета.\n"
        "2. Группирует только предложения с подтверждённым штрихкодом или точной моделью.\n"
        "3. Сравнивает цену, доставку и рейтинг продавца, когда эти данные доступны.\n"
        "4. Показывает лучшие варианты и ссылки на карточки.\n\n"
        "Механизм поиска и анализа уже встроен. Реальные каталоги пока не подключены: "
        "для этого нужно получить разрешённый доступ к данным площадок. "
        "Фото-поиск и автоматический мониторинг цены будут отдельными этапами.",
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


@router.message(Command("export_data"))
async def export_data_handler(message: Message, db: Database) -> None:
    """Send the requesting user a JSON copy of their stored data."""
    if not message.from_user:
        return
    data = await db.export_user_data(message.from_user.id)
    if data is None:
        await message.answer("Профиль не найден. Сначала отправь /start.")
        return
    payload = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    document = BufferedInputFile(payload, filename="pricehunter-data-export.json")
    await message.answer_document(
        document,
        caption="Экспорт твоих данных PriceHunter: профиль, запросы, ссылки, настройки отслеживания и записи истории цен.",
    )


@router.message(Command("help"))
async def help_handler(message: Message) -> None:
    await message.answer(
        "<b>Команды PriceHunter</b>\n\n"
        "/start — открыть главное меню\n"
        "/save — сохранить ссылку на товар\n"
        "/delete ID — удалить сохранённую ссылку\n"
        "/privacy — какие данные хранит бот\n"
        "/export_data — получить копию своих данных\n"
        "/delete_me — запросить удаление данных\n"
        "/status — состояние подключённых источников\n"
        "/cancel — отменить текущее действие",
        reply_markup=main_keyboard(),
    )


@router.message(Command("status"))
async def status_handler(message: Message) -> None:
    sources = registry.available_names()
    if sources:
        source_text = "\n".join(f"• {escape(name)}" for name in sources)
        status_text = f"Подключено адаптеров: {len(sources)}.\n{source_text}"
    else:
        status_text = "Адаптеры маркетплейсов не подключены."
    await message.answer(
        "<b>Состояние PriceHunter</b>\n\n"
        "Механизм поиска, группировки одинаковых моделей и ранжирования предложений готов.\n"
        f"{status_text}\n\n"
        "Без подключённых источников бот не может получить актуальные цены. "
        "Фото-поиск и автоматические уведомления также пока не активны.",
        reply_markup=main_keyboard(),
    )
