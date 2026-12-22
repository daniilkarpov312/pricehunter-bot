import unittest

from app.services.product_matching import ProductIdentity, normalize_text, same_product


class ProductMatchingTests(unittest.TestCase):
    def test_exact_barcode_match(self):
        self.assertTrue(
            same_product(
                ProductIdentity(barcode="1234567890123"),
                ProductIdentity(barcode="1234567890123"),
            )
        )

    def test_barcode_mismatch(self):
        self.assertFalse(
            same_product(
                ProductIdentity(barcode="123"),
                ProductIdentity(barcode="124"),
            )
        )

    def test_exact_brand_and_model_match(self):
        self.assertTrue(
            same_product(
                ProductIdentity(brand="Samsung", model="Galaxy S24"),
                ProductIdentity(brand=" samsung ", model="Galaxy-S24"),
            )
        )

    def test_title_only_is_not_enough(self):
        self.assertFalse(
            same_product(
                ProductIdentity(title="Samsung phone"),
                ProductIdentity(title="Samsung phone"),
            )
        )

    def test_normalize_text(self):
        self.assertEqual(normalize_text("Samsung—Galaxy  S24"), "samsung galaxy s24")


if __name__ == "__main__":
    unittest.main()
