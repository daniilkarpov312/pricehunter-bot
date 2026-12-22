import unittest

from app.marketplaces.base import ProductOffer
from app.services.offer_analysis import analyze_catalog_offers
from app.services.search_results import (
    _safe_product_link,
    format_minor_price,
    format_search_report,
)
from app.services.search import SearchReport


class SearchResultsTests(unittest.TestCase):
    def offer(self, marketplace, price, model="WH-1000XM5", **kwargs):
        return ProductOffer(
            marketplace=marketplace,
            title=f"Sony {model}",
            price_minor=price,
            currency="RUB",
            url=f"https://{marketplace.lower()}.example/item/1",
            brand="Sony",
            model=model,
            **kwargs,
        )

    def test_catalog_groups_exact_models_and_keeps_different_models_separate(self):
        offers = [
            self.offer("Ozon", 120_000),
            self.offer("Wildberries", 110_000),
            self.offer("Yandex Market", 90_000, model="WH-1000XM4"),
        ]
        result = analyze_catalog_offers(offers)
        self.assertEqual(len(result.products), 2)
        xm5 = next(item for item in result.products if "XM5" in item.title)
        self.assertEqual(len(xm5.analyses[0].offers), 2)
        self.assertEqual(xm5.analyses[0].best_offer.marketplace, "Wildberries")

    def test_unidentified_title_is_not_mistaken_for_exact_match(self):
        result = analyze_catalog_offers(
            [
                ProductOffer(
                    marketplace="Ozon",
                    title="Wireless headphones Sony black",
                    price_minor=5000,
                    currency="RUB",
                    url="https://ozon.example/item/1",
                )
            ]
        )
        self.assertEqual(result.products, ())
        self.assertEqual(result.unverified_count, 1)

    def test_missing_barcode_cannot_bridge_two_conflicting_barcodes(self):
        result = analyze_catalog_offers(
            [
                self.offer("Ozon", 100_000, barcode="1111111111111"),
                self.offer("Wildberries", 90_000),
                self.offer("Yandex Market", 80_000, barcode="2222222222222"),
            ]
        )
        self.assertEqual(len(result.products), 2)
        self.assertEqual(
            sorted(len(product.analyses[0].offers) for product in result.products),
            [1, 2],
        )

    def test_product_links_are_restricted_to_the_matching_marketplace(self):
        safe = ProductOffer(
            marketplace="Ozon",
            title="Phone",
            price_minor=10000,
            currency="RUB",
            url="https://www.ozon.ru/product/phone-123",
        )
        unsafe = ProductOffer(
            marketplace="Ozon",
            title="Fake",
            price_minor=10000,
            currency="RUB",
            url="https://ozon.ru.attacker.example/product/phone",
        )
        self.assertIn('href="https://www.ozon.ru/product/phone-123"', _safe_product_link(safe))
        self.assertNotIn("<a ", _safe_product_link(unsafe))

    def test_total_price_is_displayed_when_delivery_is_known_for_all(self):
        report = SearchReport(
            offers=[
                ProductOffer(
                    marketplace="Ozon",
                    title="Sony WH-1000XM5",
                    price_minor=10000,
                    currency="RUB",
                    url="https://www.ozon.ru/product/headphones-1",
                    brand="Sony",
                    model="WH-1000XM5",
                    shipping_minor=1000,
                ),
                ProductOffer(
                    marketplace="Wildberries",
                    title="Sony WH-1000XM5",
                    price_minor=10500,
                    currency="RUB",
                    url="https://www.wildberries.ru/catalog/123/detail.aspx",
                    brand="Sony",
                    model="WH-1000XM5",
                    shipping_minor=0,
                ),
            ],
            configured_sources=["Ozon", "Wildberries"],
            failed_sources={},
        )
        result = format_search_report(report)
        self.assertIn("Лучшая полная стоимость у", result)
        self.assertIn("105,00 ₽", result)

    def test_out_of_stock_exact_match_is_reported_as_unavailable(self):
        report = SearchReport(
            offers=[
                ProductOffer(
                    marketplace="Ozon",
                    title="Sony WH-1000XM5",
                    price_minor=10000,
                    currency="RUB",
                    url="https://www.ozon.ru/product/headphones-1",
                    brand="Sony",
                    model="WH-1000XM5",
                    in_stock=False,
                )
            ],
            configured_sources=["Ozon"],
            failed_sources={},
        )
        self.assertIn("все эти предложения отмечены", format_search_report(report))

    def test_price_format_uses_minor_units(self):
        self.assertEqual(format_minor_price(1234567, "RUB"), "12 345,67 ₽")
        self.assertEqual(format_minor_price(5000, "USD"), "50,00 $")

    def test_report_explains_missing_authorized_sources(self):
        result = format_search_report(
            SearchReport(offers=[], configured_sources=[], failed_sources={})
        )
        self.assertIn("ни один разрешённый источник", result)

    def test_free_mode_returns_all_three_marketplace_search_links(self):
        result = format_search_report(
            SearchReport(offers=[], configured_sources=[], failed_sources={}),
            query="Sony WH-1000XM5",
        )
        self.assertIn("https://www.wildberries.ru/catalog/0/search.aspx?search=Sony+WH-1000XM5", result)
        self.assertIn("https://www.ozon.ru/search/?text=Sony+WH-1000XM5", result)
        self.assertIn("https://market.yandex.ru/search?text=Sony+WH-1000XM5", result)
        self.assertIn("непроверенные или выдуманные суммы", result)

    def test_marketplace_search_query_is_url_encoded(self):
        result = format_search_report(
            SearchReport(offers=[], configured_sources=[], failed_sources={}),
            query="телефон & чехол",
        )
        self.assertIn("%26", result)
        self.assertIn("+%26+", result)


if __name__ == "__main__":
    unittest.main()
