import unittest

from app.marketplaces.base import ProductOffer
from app.services.comparison import offers_for_same_product
from app.services.product_matching import ProductIdentity


class ProductComparisonTests(unittest.TestCase):
    def test_only_exact_model_matches_are_kept(self):
        offers = [
            ProductOffer(
                "Ozon", "Samsung S24", 80000, "RUB", "https://ozon.ru/item/1",
                brand="Samsung", model="S24",
            ),
            ProductOffer(
                "Wildberries", "Samsung S24 Ultra", 90000, "RUB",
                "https://wildberries.ru/catalog/2",
                brand="Samsung", model="S24 Ultra",
            ),
            ProductOffer(
                "Yandex", "Samsung S24", 75000, "RUB", "https://market.yandex.ru/product/3",
                brand="Samsung", model="S24",
            ),
        ]
        matches = offers_for_same_product(
            offers, ProductIdentity(brand="Samsung", model="S24")
        )
        self.assertEqual(len(matches), 2)
        self.assertEqual([offer.price_minor for offer in matches], [75000, 80000])

    def test_title_only_does_not_match(self):
        offer = ProductOffer(
            "Ozon", "Same product name", 1000, "RUB", "https://ozon.ru/item/1"
        )
        self.assertEqual(
            offers_for_same_product([offer], ProductIdentity(title="Same product name")),
            [],
        )


if __name__ == "__main__":
    unittest.main()
