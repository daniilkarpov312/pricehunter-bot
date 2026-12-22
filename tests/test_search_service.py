import unittest

from app.marketplaces.base import ProductOffer
from app.marketplaces.registry import MarketplaceRegistry
from app.services.search import ProductSearchService


class FakeAdapter:
    def __init__(self, name, offers=None, error=None):
        self.name = name
        self.offers = offers or []
        self.error = error

    async def search(self, query):
        if self.error:
            raise RuntimeError("provider unavailable")
        return self.offers

    async def get_product(self, url):
        return None


class SearchServiceTests(unittest.IsolatedAsyncioTestCase):
    def test_offer_rejects_invalid_price_or_currency(self):
        with self.assertRaises(ValueError):
            ProductOffer("test", "Invalid", 0, "RUB", "https://example.com/p")
        with self.assertRaises(ValueError):
            ProductOffer("test", "Invalid", 100, "РУБ", "https://example.com/p")

    def test_currency_code_is_normalized_to_uppercase(self):
        offer = ProductOffer("test", "Phone", 1000, "rub", "https://example.com/p")
        self.assertEqual(offer.currency, "RUB")

    async def test_no_sources_returns_empty_report(self):
        report = await ProductSearchService(MarketplaceRegistry()).search("phone")
        self.assertEqual(report.offers, [])
        self.assertEqual(report.configured_sources, [])

    async def test_empty_query_does_not_call_providers(self):
        registry = MarketplaceRegistry()
        registry.register(FakeAdapter("test"))
        report = await ProductSearchService(registry).search("   ")
        self.assertEqual(report.offers, [])
        self.assertEqual(report.configured_sources, [])

    async def test_timeout_must_be_positive(self):
        with self.assertRaises(ValueError):
            ProductSearchService(MarketplaceRegistry(), timeout_seconds=0)

    async def test_one_provider_failure_does_not_break_other(self):
        registry = MarketplaceRegistry()
        registry.register(FakeAdapter("broken", error=True))
        registry.register(
            FakeAdapter(
                "working",
                offers=[
                    ProductOffer(
                        marketplace="working",
                        title="Phone",
                        price_minor=10000,
                        currency="RUB",
                        url="https://example.com/product",
                    )
                ],
            )
        )
        report = await ProductSearchService(registry).search("phone")
        self.assertEqual(len(report.offers), 1)
        self.assertIn("broken", report.failed_sources)

    async def test_currencies_are_grouped_before_price_sorting(self):
        registry = MarketplaceRegistry()
        registry.register(
            FakeAdapter(
                "test",
                offers=[
                    ProductOffer("test", "Cheap rubles", 100, "rub", "https://example.com/r"),
                    ProductOffer("test", "Euro", 500, "EUR", "https://example.com/e"),
                    ProductOffer("test", "Expensive rubles", 900, "RUB", "https://example.com/r2"),
                ],
            )
        )
        report = await ProductSearchService(registry).search("product")
        self.assertEqual([offer.currency for offer in report.offers], ["EUR", "RUB", "RUB"])
        ruble_offers = [offer for offer in report.offers if offer.currency == "RUB"]
        self.assertEqual([offer.price_minor for offer in ruble_offers], [100, 900])

    async def test_offers_are_sorted_without_mixing_currencies(self):
        registry = MarketplaceRegistry()
        registry.register(
            FakeAdapter(
                "test",
                offers=[
                    ProductOffer("test", "Euro", 500, "EUR", "https://example.com/e"),
                    ProductOffer("test", "Ruble expensive", 9000, "RUB", "https://example.com/r2"),
                    ProductOffer("test", "Ruble cheap", 7000, "RUB", "https://example.com/r1"),
                ],
            )
        )
        report = await ProductSearchService(registry).search("product")
        ruble_offers = [offer for offer in report.offers if offer.currency == "RUB"]
        self.assertEqual([offer.price_minor for offer in ruble_offers], [7000, 9000])


if __name__ == "__main__":
    unittest.main()
