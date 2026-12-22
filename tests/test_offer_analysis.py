import unittest

from app.marketplaces.base import ProductOffer
from app.services.offer_analysis import analyze_offers
from app.services.product_matching import ProductIdentity


class OfferAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.identity = ProductIdentity(brand="Sony", model="WH-1000XM5")

    def offer(self, marketplace, price, **kwargs):
        return ProductOffer(
            marketplace=marketplace,
            title="Sony WH-1000XM5",
            price_minor=price,
            currency="RUB",
            url=f"https://{marketplace.lower()}.example/item/1",
            brand="Sony",
            model="WH-1000XM5",
            **kwargs,
        )

    def test_shipping_cost_changes_best_offer(self):
        offers = [
            self.offer("Ozon", 100_000, shipping_minor=10_000),
            self.offer("Wildberries", 105_000, shipping_minor=0),
        ]
        result = analyze_offers(offers, self.identity)
        self.assertEqual(result.groups[0].comparison_basis, "total_price")
        self.assertEqual(result.groups[0].best_offer.marketplace, "Wildberries")

    def test_unknown_shipping_is_never_assumed_to_be_zero(self):
        offers = [
            self.offer("Ozon", 90_000, shipping_minor=None),
            self.offer("Wildberries", 95_000, shipping_minor=0),
        ]
        result = analyze_offers(offers, self.identity)
        self.assertEqual(
            result.groups[0].comparison_basis, "item_price_shipping_incomplete"
        )
        self.assertEqual(result.groups[0].best_offer.marketplace, "Ozon")

    def test_currencies_are_separated(self):
        offers = [
            self.offer("Ozon", 10_000),
            ProductOffer(
                marketplace="Yandex",
                title="Sony WH-1000XM5",
                price_minor=50,
                currency="EUR",
                url="https://market.example/item/2",
                brand="Sony",
                model="WH-1000XM5",
            ),
        ]
        result = analyze_offers(offers, self.identity)
        self.assertEqual([group.currency for group in result.groups], ["EUR", "RUB"])
        self.assertEqual(len(result.groups), 2)

    def test_unavailable_offer_is_excluded(self):
        offers = [
            self.offer("Ozon", 90_000, in_stock=False),
            self.offer("Wildberries", 95_000, in_stock=True),
        ]
        result = analyze_offers(offers, self.identity)
        self.assertEqual(result.unavailable_count, 1)
        self.assertEqual(result.eligible_count, 1)
        self.assertEqual(result.groups[0].best_offer.marketplace, "Wildberries")

    def test_seller_rating_breaks_price_tie(self):
        offers = [
            self.offer("Ozon", 90_000, seller_rating=4.2),
            self.offer("Wildberries", 90_000, seller_rating=4.8),
        ]
        result = analyze_offers(offers, self.identity)
        self.assertEqual(result.groups[0].best_offer.marketplace, "Wildberries")

    def test_similar_but_different_model_is_excluded(self):
        offers = [
            self.offer("Ozon", 90_000),
            ProductOffer(
                marketplace="Wildberries",
                title="Sony WH-1000XM4",
                price_minor=50_000,
                currency="RUB",
                url="https://wb.example/item/2",
                brand="Sony",
                model="WH-1000XM4",
            ),
        ]
        result = analyze_offers(offers, self.identity)
        self.assertEqual(result.matched_count, 1)
        self.assertEqual(result.eligible_count, 1)

    def test_empty_result_has_no_groups(self):
        result = analyze_offers([], self.identity)
        self.assertEqual(result.groups, ())
        self.assertEqual(result.matched_count, 0)


if __name__ == "__main__":
    unittest.main()
