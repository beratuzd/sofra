import re
import unittest
from datetime import date
from pathlib import Path

from sofra import i18n


class Texts(unittest.TestCase):
    def tearDown(self):
        i18n.use("en")

    def test_every_language_is_complete(self):
        base = i18n.TEXTS["tr"]
        for code, texts in i18n.TEXTS.items():
            self.assertEqual(texts.keys(), base.keys())
            for key, text in texts.items():
                self.assertTrue(text, (code, key))
                self.assertEqual(sorted(re.findall(r"{\w+}", text)), sorted(re.findall(r"{\w+}", base[key])),
                                 (code, key))
            self.assertEqual(len(texts["months"].split(",")), 12)
            self.assertEqual(len(texts["days"].split(",")), 7)

    def test_keys_in_the_code_exist(self):
        code = "\n".join(p.read_text("utf-8") for p in Path(i18n.__file__).parent.rglob("*.py")
                         if p.name != "i18n.py")
        used = set(re.findall(r"""\bt\(\s*["']([\w.]+)["']""", code))
        self.assertEqual(used - set(i18n.TEXTS["tr"]), set())

    def test_dates(self):
        day = date(2026, 12, 30)
        want = {"tr": "30 Aralık Çarşamba", "en": "Wednesday, December 30", "de": "Mittwoch, 30. Dezember",
                "fr": "Mercredi 30 décembre", "es": "Miércoles, 30 de diciembre"}
        for code, text in want.items():
            i18n.use(code)
            self.assertEqual(i18n.long_date(day), text)

    def test_numbers_and_dates(self):
        i18n.use("tr")
        self.assertEqual((i18n.money(1250.5), i18n.money(90)), ("1.250,50 ₺", "90 ₺"))
        self.assertEqual([i18n.read_number(x) for x in ("1.250,50", "1.250", "12,5", "12.5", "90 ₺", "x", "-4", "")],
                         [1250.5, 1250, 12.5, 12.5, 90, None, None, None])
        i18n.use("en")
        self.assertEqual((i18n.money(1250.5), i18n.read_number("1,250.50")), ("₺1,250.50", 1250.5))
        self.assertEqual([i18n.read_date(x) for x in ("31.12.2026", "1/2/27", "2026-12-31", "", "31.02.2026", "abc")],
                         ["2026-12-31", "2027-02-01", "2026-12-31", "", None, None])

    def test_duration(self):
        i18n.use("tr")
        self.assertEqual([i18n.duration(n) for n in (45, 60, 75)], ["45 dk", "1 sa", "1 sa 15 dk"])


if __name__ == "__main__":
    unittest.main()
