from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔎 Найти товар"), KeyboardButton(text="📌 Мои товары")],
            [KeyboardButton(text="🕘 История"), KeyboardButton(text="👤 Профиль")],
            [KeyboardButton(text="ℹ️ Как работает")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Название товара или ссылка",
    )
