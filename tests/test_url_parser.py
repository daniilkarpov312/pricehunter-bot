import unittest

from app.services.url_parser import detect_marketplace, looks_like_url, normalize_url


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

    def test_rejects_lookalike_hosts(self):
        self.assertIsNone(detect_marketplace("https://wildberries.ru.example.com/item"))
        self.assertIsNone(detect_marketplace("https://example-wildberries.ru/item"))
        self.assertIsNone(detect_marketplace("javascript://wildberries.ru"))

    def test_normalizes_domain_without_scheme(self):
        self.assertEqual(detect_marketplace("ozon.ru/product/1"), "Ozon")

    def test_url_validation(self):
        self.assertTrue(looks_like_url("https://ozon.ru/item"))
        self.assertFalse(looks_like_url("not a url"))
        self.assertFalse(looks_like_url("https://"))
        self.assertIsNone(normalize_url("https://user:pass@ozon.ru/item"))


if __name__ == "__main__":
    unittest.main()
