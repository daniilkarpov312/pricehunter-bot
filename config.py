from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    database_path: str
    timezone: str
    log_level: str
    max_saved_products: int


def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Создайте .env на основе .env.example "
            "и добавьте токен от @BotFather."
        )

    return Settings(
        bot_token=token,
        database_path=os.getenv("DATABASE_PATH", "data/pricehunter.sqlite3"),
        timezone=os.getenv("TIMEZONE", "Europe/Moscow"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        max_saved_products=max(1, int(os.getenv("MAX_SAVED_PRODUCTS", "20"))),
    )


def ensure_database_directory(database_path: str) -> None:
    path = Path(database_path)
    if path.parent != Path("."):
        path.parent.mkdir(parents=True, exist_ok=True)
