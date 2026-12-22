from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔎 Найти товар"), KeyboardButton(text="📌 Мои ссылки")],
            [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="ℹ️ Как работает")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие",
    )
