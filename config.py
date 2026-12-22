import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str
    database_path: str
    timezone: str


def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Создайте .env на основе .env.example "
            "и добавьте токен от @BotFather."
        )

    return Settings(
        bot_token=token,
        database_path=os.getenv("DATABASE_PATH", "pricehunter.db"),
        timezone=os.getenv("TIMEZONE", "Europe/Moscow"),
    )
