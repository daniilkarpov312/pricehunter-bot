import unittest

from app.handlers.saved import format_saved_product_messages


class SavedProductMessageTests(unittest.TestCase):
    def test_long_lists_are_split_into_safe_messages(self):
        products = [
            (
                index,
                f"Товар {index}",
                f"https://ozon.ru/product/{index}?q=" + ("x" * 1700),
                "Ozon",
            )
            for index in range(1, 21)
        ]
        messages = format_saved_product_messages(products)
        self.assertGreater(len(messages), 1)
        self.assertTrue(
            all(len(message.encode("utf-16-le")) // 2 <= 3500 for message in messages)
        )
        combined = "\n".join(messages)
        for index in range(1, 21):
            self.assertIn(f"{index}. Товар {index}", combined)

    def test_single_message_contains_delete_help(self):
        messages = format_saved_product_messages(
            [(1, "Наушники", "https://ozon.ru/product/1", "Ozon")]
        )
        self.assertEqual(len(messages), 1)
        self.assertIn("/delete ID", messages[0])

    def test_rejects_unreasonably_small_message_limit(self):
        with self.assertRaises(ValueError):
            format_saved_product_messages([], max_length=100)


if __name__ == "__main__":
    unittest.main()
