import unittest

from services.url_parser import detect_marketplace, looks_like_url


class MarketplaceUrlParserTests(unittest.TestCase):
    def test_supported_marketplaces(self):
        cases = {
            "https://www.wildberries.ru/catalog/123/detail.aspx": "Wildberries",
            "https://ozon.ru/product/example": "Ozon",
            "https://market.yandex.ru/product--example/123": "Яндекс Маркет",
            "https://beru.ru/product/example": "Яндекс Маркет",
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                self.assertEqual(detect_marketplace(url), expected)

    def test_rejects_unrelated_or_malformed_urls(self):
        self.assertIsNone(detect_marketplace("https://example.com/item"))
        self.assertIsNone(detect_marketplace("not a url"))
        self.assertIsNone(detect_marketplace("javascript://wildberries.ru"))

    def test_url_validation(self):
        self.assertTrue(looks_like_url("https://ozon.ru/item"))
        self.assertFalse(looks_like_url("ozon.ru/item"))
        self.assertFalse(looks_like_url("https://"))


if __name__ == "__main__":
    unittest.main()
