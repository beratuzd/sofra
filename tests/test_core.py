import unittest
from fractions import Fraction as F

from sofra.core import aisles, amounts, durations
from sofra.core.text import fold


def text(line):
    return amounts.format_line(line)


class Parsing(unittest.TestCase):
    def check(self, row, low, unit, name):
        line = amounts.parse(row)
        self.assertEqual((line.low, line.unit, line.name), (low, unit, name), row)

    def test_languages(self):
        self.check("2 su bardağı un", F(2), "glass", "un")
        self.check("1 yemek kaşığı zeytinyağı", F(1), "tbsp", "zeytinyağı")
        self.check("1,5 kg patates", F(3, 2), "kg", "patates")
        self.check("yarım demet maydanoz", F(1, 2), "bunch", "maydanoz")
        self.check("1 buçuk su bardağı süt", F(3, 2), "glass", "süt")
        self.check("3 diş sarımsak", F(3), "clove", "sarımsak")
        self.check("1 1/2 cups flour, sifted", F(3, 2), "cup", "flour, sifted")
        self.check("200g butter", F(200), "g", "butter")
        self.check("½ tsp salt", F(1, 2), "tsp", "salt")
        self.check("1½ cups of milk", F(3, 2), "cup", "milk")
        self.check("2 EL Olivenöl", F(2), "tbsp", "Olivenöl")
        self.check("3 cuillères à soupe de sucre", F(3), "tbsp", "sucre")
        self.check("2 cucharadas de aceite", F(2), "tbsp", "aceite")
        self.check("2 eggs", F(2), "", "eggs")
        self.check("4 large eggs", F(4), "", "large eggs")
        self.check("salt to taste", None, "", "salt to taste")

    def test_range_and_heading(self):
        line = amounts.parse("2-3 lb potatoes")
        self.assertEqual((line.low, line.high, line.unit), (2, 3, "lb"))
        self.assertTrue(amounts.parse("For the sauce:").is_heading)

    def test_word_that_starts_like_a_unit(self):
        self.check("2 limon", F(2), "", "limon")
        self.check("1 greyfurt", F(1), "", "greyfurt")
        self.check("3 lemons", F(3), "", "lemons")


class Amounts(unittest.TestCase):
    def test_scaling_keeps_the_written_unit(self):
        self.assertEqual(text(amounts.scale(amounts.parse("1 su bardağı un"), 1.5)), "1 ½ su bardağı un")
        self.assertEqual(text(amounts.scale(amounts.parse("250 g un"), 4)), "1000 g un")
        self.assertEqual(text(amounts.scale(amounts.parse("1 egg"), F(1, 3))), "⅓ egg")

    def test_conversion(self):
        self.assertEqual(text(amounts.convert(amounts.parse("1 lb beef"), "metric")), "454 g beef")
        self.assertEqual(text(amounts.convert(amounts.parse("1 cup milk"), "metric")), "240 ml milk")
        self.assertEqual(text(amounts.convert(amounts.parse("500 g rice"), "us")), "1 ⅛ lb rice")
        self.assertEqual(text(amounts.convert(amounts.parse("1 tsp salt"), "metric")), "1 tsp salt")
        self.assertEqual(text(amounts.convert(amounts.parse("3 cloves garlic"), "metric")), "3 cloves garlic")

    def test_oven(self):
        self.assertEqual(amounts.convert_oven("Heat to 425°F.", "metric"), "Heat to 220°C.")
        self.assertEqual(amounts.convert_oven("180 derece fırında", "us"), "355°F fırında")
        self.assertEqual(amounts.convert_oven("180-200°C", "us"), "355–390°F")
        self.assertEqual(amounts.convert_oven("180°C", "metric"), "180°C")
        self.assertEqual(amounts.convert_oven("180 dakika", "us"), "180 dakika")

    def test_combine(self):
        rows = ["200 g un", "1 kg un", "2 onions, diced", "1 onions", "tuz", "tuz", "1 cup milk", "3 cloves garlic"]
        got = [text(x) for x in amounts.combine([amounts.parse(r) for r in rows])]
        self.assertEqual(got, ["1.2 kg un", "3 onions", "tuz", "1 cup milk", "3 cloves garlic"])


class Durations(unittest.TestCase):
    def seconds(self, sentence):
        return [s for _, _, s in durations.find(sentence)]

    def test_find(self):
        self.assertEqual(self.seconds("20 dakika pişirin"), [1200])
        self.assertEqual(self.seconds("1 saat 20 dakika bekletin"), [4800])
        self.assertEqual(self.seconds("Simmer 10-12 minutes, then rest for 5 min."), [720, 300])
        self.assertEqual(self.seconds("yarım saat dinlendirin"), [1800])
        self.assertEqual(self.seconds("45 Minuten backen, 2 Stunden kühlen"), [2700, 7200])
        self.assertEqual(self.seconds("1 heure et 15 minutes"), [4500])
        self.assertEqual(self.seconds("10 dakikada bir karıştırın"), [600])
        self.assertEqual(self.seconds("Add 2 ham slices and 3 minced shallots"), [])

    def test_total(self):
        self.assertEqual(durations.minutes("1 hr 15 min"), 75)
        self.assertEqual(durations.minutes("25"), 25)
        self.assertEqual(durations.clock(3725), "1:02:05")


class Aisles(unittest.TestCase):
    def test_find(self):
        for name, aisle in {"domates": "produce", "domates salçası": "pantry", "Soğanı": "produce",
                            "kırmızı biber": "spices", "2% milk": "dairy", "ET": "meat", "etimek": "other",
                            "chicken stock": "pantry", "tavuk göğsü": "meat", "su": "drinks",
                            "İRMİK": "pantry"}.items():
            self.assertEqual(aisles.find_aisle(name), aisle, name)

    def test_fold(self):
        self.assertEqual(fold("IŞIK İğne"), fold("ışık iğne"))


if __name__ == "__main__":
    unittest.main()
