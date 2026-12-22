import unittest

import bot
from app.handlers import cancel, misc, profile, saved, search, start
from app.keyboards import main_keyboard


class ApplicationSmokeTests(unittest.TestCase):
    def test_application_modules_import(self):
        self.assertTrue(callable(bot.main))
        self.assertIsNotNone(start.router)
        self.assertIsNotNone(search.router)
        self.assertIsNotNone(saved.router)
        self.assertIsNotNone(profile.router)
        self.assertIsNotNone(cancel.router)
        self.assertIsNotNone(misc.router)

    def test_main_keyboard_has_expected_rows(self):
        keyboard = main_keyboard()
        self.assertEqual(len(keyboard.keyboard), 3)


if __name__ == "__main__":
    unittest.main()
