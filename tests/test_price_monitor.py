import unittest

from app.services.price_monitor import should_notify_price_drop


class PriceMonitorTests(unittest.TestCase):
    def test_first_sample_does_not_notify(self):
        self.assertFalse(should_notify_price_drop(None, 9000))

    def test_price_increase_does_not_notify(self):
        self.assertFalse(should_notify_price_drop(9000, 9500))

    def test_price_drop_notifies(self):
        self.assertTrue(should_notify_price_drop(10000, 9000))

    def test_target_requires_crossing(self):
        self.assertFalse(should_notify_price_drop(10000, 9500, 9000))
        self.assertTrue(should_notify_price_drop(10000, 8500, 9000))


if __name__ == "__main__":
    unittest.main()
