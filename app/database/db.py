from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime

import aiosqlite


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Database:
    """Small async SQLite repository. Every query is scoped by Telegram user id."""

    def __init__(self, path: str) -> None:
        self.path = path

    @asynccontextmanager
    async def _connect(self):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            yield db

    async def init(self) -> None:
        async with self._connect() as db:
            await db.execute("PRAGMA journal_mode = WAL")
            await db.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    query TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_search_history_user_created
                    ON search_history(user_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS saved_products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    marketplace TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, url)
                );
                CREATE INDEX IF NOT EXISTS idx_saved_products_user
                    ON saved_products(user_id, id DESC);
                CREATE TABLE IF NOT EXISTS tracked_products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    saved_product_id INTEGER NOT NULL
                        REFERENCES saved_products(id) ON DELETE CASCADE,
                    target_price INTEGER,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, saved_product_id)
                );
                CREATE TABLE IF NOT EXISTS price_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    saved_product_id INTEGER NOT NULL
                        REFERENCES saved_products(id) ON DELETE CASCADE,
                    price_minor INTEGER NOT NULL CHECK(price_minor > 0),
                    currency TEXT NOT NULL CHECK(length(currency) = 3),
                    observed_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_price_history_product_time
                    ON price_history(user_id, saved_product_id, id DESC);
                """
            )
            await db.commit()

    async def upsert_user(
        self, user_id: int, username: str | None, first_name: str | None
    ) -> None:
        now = utc_now()
        async with self._connect() as db:
            await db.execute(
                """INSERT INTO users(user_id, username, first_name, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET
                     username=excluded.username,
                     first_name=excluded.first_name,
                     updated_at=excluded.updated_at""",
                (user_id, username, first_name, now, now),
            )
            await db.commit()

    async def add_search(self, user_id: int, query: str) -> None:
        async with self._connect() as db:
            await db.execute(
                "INSERT INTO search_history(user_id, query, created_at) VALUES (?, ?, ?)",
                (user_id, query.strip()[:500], utc_now()),
            )
            await db.commit()

    async def get_search_history(self, user_id: int, limit: int = 10) -> list[tuple]:
        async with self._connect() as db:
            cursor = await db.execute(
                """SELECT query, created_at FROM search_history
                   WHERE user_id=? ORDER BY id DESC LIMIT ?""",
                (user_id, max(1, min(limit, 50))),
            )
            return await cursor.fetchall()

    async def add_saved_product(
        self, user_id: int, title: str, url: str, marketplace: str
    ) -> tuple[bool, int | None]:
        async with self._connect() as db:
            cursor = await db.execute(
                """INSERT OR IGNORE INTO saved_products
                   (user_id, title, url, marketplace, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, title[:200], url[:2000], marketplace, utc_now()),
            )
            await db.commit()
            if cursor.rowcount == 0:
                existing = await db.execute(
                    "SELECT id FROM saved_products WHERE user_id=? AND url=?",
                    (user_id, url[:2000]),
                )
                row = await existing.fetchone()
                return False, int(row[0]) if row else None
            return True, int(cursor.lastrowid)

    async def get_saved_products(self, user_id: int, limit: int = 30) -> list[tuple]:
        async with self._connect() as db:
            cursor = await db.execute(
                """SELECT id, title, url, marketplace FROM saved_products
                   WHERE user_id=? ORDER BY id DESC LIMIT ?""",
                (user_id, max(1, min(limit, 100))),
            )
            return await cursor.fetchall()

    async def delete_saved_product(self, user_id: int, product_id: int) -> bool:
        async with self._connect() as db:
            cursor = await db.execute(
                "DELETE FROM saved_products WHERE user_id=? AND id=?",
                (user_id, product_id),
            )
            await db.commit()
            return cursor.rowcount > 0

    async def count_saved_products(self, user_id: int) -> int:
        async with self._connect() as db:
            cursor = await db.execute(
                "SELECT COUNT(*) FROM saved_products WHERE user_id=?", (user_id,)
            )
            row = await cursor.fetchone()
            return int(row[0]) if row else 0

    async def create_tracking(
        self, user_id: int, saved_product_id: int, target_price: int | None
    ) -> bool:
        async with self._connect() as db:
            owned = await db.execute(
                "SELECT 1 FROM saved_products WHERE id=? AND user_id=?",
                (saved_product_id, user_id),
            )
            if not await owned.fetchone():
                return False
            await db.execute(
                """INSERT INTO tracked_products
                   (user_id, saved_product_id, target_price, created_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(user_id, saved_product_id) DO UPDATE SET
                     target_price=excluded.target_price, is_active=1""",
                (user_id, saved_product_id, target_price, utc_now()),
            )
            await db.commit()
            return True

    async def record_price(
        self, user_id: int, saved_product_id: int, price_minor: int, currency: str
    ) -> bool:
        currency = currency.upper()
        if (
            price_minor <= 0
            or len(currency) != 3
            or not currency.isascii()
            or not currency.isalpha()
        ):
            raise ValueError("Price must be positive and currency must be a three-letter code")
        async with self._connect() as db:
            owned = await db.execute(
                "SELECT 1 FROM saved_products WHERE id=? AND user_id=?",
                (saved_product_id, user_id),
            )
            if not await owned.fetchone():
                return False
            await db.execute(
                """INSERT INTO price_history
                   (user_id, saved_product_id, price_minor, currency, observed_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, saved_product_id, price_minor, currency, utc_now()),
            )
            await db.commit()
            return True

    async def get_latest_price(
        self, user_id: int, saved_product_id: int
    ) -> tuple[int, str, str] | None:
        async with self._connect() as db:
            cursor = await db.execute(
                """SELECT price_minor, currency, observed_at FROM price_history
                   WHERE user_id=? AND saved_product_id=?
                   ORDER BY id DESC LIMIT 1""",
                (user_id, saved_product_id),
            )
            row = await cursor.fetchone()
            return (int(row[0]), str(row[1]), str(row[2])) if row else None

    async def get_price_history(
        self, user_id: int, saved_product_id: int, limit: int = 30
    ) -> list[tuple[int, str, str]]:
        async with self._connect() as db:
            cursor = await db.execute(
                """SELECT price_minor, currency, observed_at FROM price_history
                   WHERE user_id=? AND saved_product_id=?
                   ORDER BY id DESC LIMIT ?""",
                (user_id, saved_product_id, max(1, min(limit, 100))),
            )
            rows = await cursor.fetchall()
            return [(int(row[0]), str(row[1]), str(row[2])) for row in rows]

    async def get_active_tracking(self, user_id: int) -> list[tuple]:
        async with self._connect() as db:
            cursor = await db.execute(
                """SELECT t.id, t.saved_product_id, p.title, p.url, p.marketplace,
                          t.target_price
                   FROM tracked_products AS t
                   JOIN saved_products AS p ON p.id=t.saved_product_id
                   WHERE t.user_id=? AND t.is_active=1
                   ORDER BY t.id DESC""",
                (user_id,),
            )
            return await cursor.fetchall()

    async def export_user_data(self, user_id: int) -> dict | None:
        """Return a complete, user-scoped export of all stored personal data."""
        async with self._connect() as db:
            user_cursor = await db.execute(
                """SELECT user_id, username, first_name, created_at, updated_at
                   FROM users WHERE user_id=?""",
                (user_id,),
            )
            user = await user_cursor.fetchone()
            if user is None:
                return None

            searches_cursor = await db.execute(
                """SELECT query, created_at FROM search_history
                   WHERE user_id=? ORDER BY id""",
                (user_id,),
            )
            saved_cursor = await db.execute(
                """SELECT id, title, url, marketplace, created_at FROM saved_products
                   WHERE user_id=? ORDER BY id""",
                (user_id,),
            )
            tracking_cursor = await db.execute(
                """SELECT id, saved_product_id, target_price, is_active, created_at
                   FROM tracked_products WHERE user_id=? ORDER BY id""",
                (user_id,),
            )
            prices_cursor = await db.execute(
                """SELECT h.saved_product_id, p.title, h.price_minor, h.currency,
                          h.observed_at
                   FROM price_history AS h
                   JOIN saved_products AS p ON p.id=h.saved_product_id
                   WHERE h.user_id=? ORDER BY h.id""",
                (user_id,),
            )
            searches = await searches_cursor.fetchall()
            saved = await saved_cursor.fetchall()
            tracking = await tracking_cursor.fetchall()
            prices = await prices_cursor.fetchall()

        return {
            "exported_at": utc_now(),
            "user": {
                "telegram_id": user[0],
                "username": user[1],
                "first_name": user[2],
                "created_at": user[3],
                "updated_at": user[4],
            },
            "search_history": [
                {"query": row[0], "created_at": row[1]} for row in searches
            ],
            "saved_products": [
                {
                    "id": row[0],
                    "title": row[1],
                    "url": row[2],
                    "marketplace": row[3],
                    "created_at": row[4],
                }
                for row in saved
            ],
            "tracking": [
                {
                    "id": row[0],
                    "saved_product_id": row[1],
                    "target_price_minor": row[2],
                    "is_active": bool(row[3]),
                    "created_at": row[4],
                }
                for row in tracking
            ],
            "price_history": [
                {
                    "saved_product_id": row[0],
                    "product_title": row[1],
                    "price_minor": row[2],
                    "currency": row[3],
                    "observed_at": row[4],
                }
                for row in prices
            ],
        }

    async def delete_user_data(self, user_id: int) -> bool:
        """Permanently delete a user's profile and all related data."""
        async with self._connect() as db:
            cursor = await db.execute("DELETE FROM users WHERE user_id=?", (user_id,))
            await db.commit()
            return cursor.rowcount > 0

    async def get_profile_stats(self, user_id: int) -> tuple[int, int, int]:
        async with self._connect() as db:
            saved = await db.execute(
                "SELECT COUNT(*) FROM saved_products WHERE user_id=?", (user_id,)
            )
            tracked = await db.execute(
                "SELECT COUNT(*) FROM tracked_products WHERE user_id=? AND is_active=1",
                (user_id,),
            )
            searches = await db.execute(
                "SELECT COUNT(*) FROM search_history WHERE user_id=?", (user_id,)
            )
            return (
                int((await saved.fetchone())[0]),
                int((await tracked.fetchone())[0]),
                int((await searches.fetchone())[0]),
            )
