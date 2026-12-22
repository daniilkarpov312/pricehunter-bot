import tempfile
import unittest
from pathlib import Path

from app.database import Database


class DatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test.sqlite3")
        self.db = Database(self.db_path)
        await self.db.init()

    async def asyncTearDown(self):
        self.temp_dir.cleanup()

    async def test_user_scoped_saved_products(self):
        await self.db.upsert_user(10, "user10", "User 10")
        await self.db.upsert_user(20, "user20", "User 20")
        await self.db.add_saved_product(10, "Phone", "https://ozon.ru/item/1", "Ozon")
        self.assertEqual(await self.db.count_saved_products(10), 1)
        self.assertEqual(await self.db.count_saved_products(20), 0)

    async def test_duplicate_url_is_not_inserted_twice(self):
        await self.db.upsert_user(10, None, None)
        first = await self.db.add_saved_product(10, "Phone", "https://ozon.ru/item/1", "Ozon")
        second = await self.db.add_saved_product(10, "Phone", "https://ozon.ru/item/1", "Ozon")
        self.assertTrue(first[0])
        self.assertFalse(second[0])
        self.assertEqual(first[1], second[1])

    async def test_delete_is_scoped_to_owner(self):
        await self.db.upsert_user(10, None, None)
        await self.db.upsert_user(20, None, None)
        _, product_id = await self.db.add_saved_product(
            10, "Phone", "https://ozon.ru/item/1", "Ozon"
        )
        self.assertFalse(await self.db.delete_saved_product(20, product_id))
        self.assertTrue(await self.db.delete_saved_product(10, product_id))

    async def test_price_history_and_tracking_are_user_scoped(self):
        await self.db.upsert_user(10, None, None)
        await self.db.upsert_user(20, None, None)
        _, product_id = await self.db.add_saved_product(
            10, "Phone", "https://ozon.ru/item/1", "Ozon"
        )
        self.assertTrue(await self.db.create_tracking(10, product_id, 90000))
        self.assertFalse(await self.db.create_tracking(20, product_id, 90000))
        self.assertTrue(await self.db.record_price(10, product_id, 100000, "rub"))
        self.assertTrue(await self.db.record_price(10, product_id, 85000, "RUB"))
        self.assertFalse(await self.db.record_price(20, product_id, 80000, "RUB"))
        latest = await self.db.get_latest_price(10, product_id)
        self.assertEqual(latest[0:2], (85000, "RUB"))
        self.assertEqual(len(await self.db.get_price_history(10, product_id)), 2)
        self.assertEqual(len(await self.db.get_active_tracking(10)), 1)

    async def test_delete_saved_product_cascades_price_history(self):
        await self.db.upsert_user(10, None, None)
        _, product_id = await self.db.add_saved_product(
            10, "Phone", "https://ozon.ru/item/1", "Ozon"
        )
        await self.db.record_price(10, product_id, 100000, "RUB")
        self.assertTrue(await self.db.delete_saved_product(10, product_id))
        self.assertIsNone(await self.db.get_latest_price(10, product_id))

    async def test_search_history_is_scoped(self):
        await self.db.upsert_user(10, None, None)
        await self.db.upsert_user(20, None, None)
        await self.db.add_search(10, "headphones")
        self.assertEqual(len(await self.db.get_search_history(10)), 1)
        self.assertEqual(len(await self.db.get_search_history(20)), 0)

    async def test_export_user_data_is_complete_and_user_scoped(self):
        await self.db.upsert_user(10, "user10", "User 10")
        await self.db.upsert_user(20, "user20", "User 20")
        await self.db.add_search(10, "headphones")
        await self.db.add_search(20, "private query")
        _, product_id = await self.db.add_saved_product(
            10, "Headphones", "https://ozon.ru/item/1", "Ozon"
        )
        await self.db.create_tracking(10, product_id, 90000)
        await self.db.record_price(10, product_id, 100000, "RUB")

        exported = await self.db.export_user_data(10)

        self.assertEqual(exported["user"]["telegram_id"], 10)
        self.assertEqual(exported["search_history"][0]["query"], "headphones")
        self.assertEqual(exported["saved_products"][0]["title"], "Headphones")
        self.assertEqual(exported["tracking"][0]["target_price_minor"], 90000)
        self.assertEqual(exported["price_history"][0]["price_minor"], 100000)
        self.assertNotIn("private query", str(exported))
        self.assertIsNone(await self.db.export_user_data(999))

    async def test_delete_user_data_removes_all_related_records(self):
        await self.db.upsert_user(10, "user10", "User 10")
        await self.db.upsert_user(20, "user20", "User 20")
        await self.db.add_search(10, "headphones")
        await self.db.add_search(20, "laptop")
        _, product_id = await self.db.add_saved_product(
            10, "Phone", "https://ozon.ru/item/1", "Ozon"
        )
        await self.db.create_tracking(10, product_id, 90000)
        await self.db.record_price(10, product_id, 100000, "RUB")

        self.assertTrue(await self.db.delete_user_data(10))
        self.assertFalse(await self.db.delete_user_data(10))
        self.assertEqual(await self.db.count_saved_products(10), 0)
        self.assertEqual(await self.db.get_search_history(10), [])
        self.assertEqual(await self.db.get_active_tracking(10), [])
        self.assertIsNone(await self.db.get_latest_price(10, product_id))

        self.assertEqual(await self.db.count_saved_products(20), 0)
        self.assertEqual(len(await self.db.get_search_history(20)), 1)


if __name__ == "__main__":
    unittest.main()
