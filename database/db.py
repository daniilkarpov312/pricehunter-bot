from datetime import datetime, timezone

import aiosqlite


class Database:
    def __init__(self, path: str):
        self.path = path

    async def init(self) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    query TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(user_id)
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS saved_products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    marketplace TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(user_id),
                    UNIQUE(user_id, url)
                )
            """)
            await db.commit()

    async def upsert_user(self, user_id: int, username: str | None, first_name: str | None) -> None:
        now = datetime.now(timezone.utc).isoformat()
        async with aiosqlite.connect(self.path) as db:
            await db.execute("""
                INSERT INTO users(user_id, username, first_name, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name
            """, (user_id, username, first_name, now))
            await db.commit()

    async def add_search(self, user_id: int, query: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT INTO search_history(user_id, query, created_at) VALUES (?, ?, ?)",
                (user_id, query[:500], now),
            )
            await db.commit()

    async def add_saved_product(
        self, user_id: int, title: str, url: str, marketplace: str
    ) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute("""
                INSERT OR IGNORE INTO saved_products
                    (user_id, title, url, marketplace, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, title[:200], url[:2000], marketplace, now))
            await db.commit()
            return cursor.rowcount > 0

    async def get_saved_products(self, user_id: int) -> list[tuple]:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute("""
                SELECT id, title, url, marketplace
                FROM saved_products
                WHERE user_id = ?
                ORDER BY id DESC
            """, (user_id,))
            return await cursor.fetchall()

    async def delete_saved_product(self, user_id: int, product_id: int) -> bool:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                "DELETE FROM saved_products WHERE user_id = ? AND id = ?",
                (user_id, product_id),
            )
            await db.commit()
            return cursor.rowcount > 0

    async def count_saved_products(self, user_id: int) -> int:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                "SELECT COUNT(*) FROM saved_products WHERE user_id = ?", (user_id,)
            )
            row = await cursor.fetchone()
            return int(row[0]) if row else 0
