import unittest

from sofra.core import allergy, amounts, foods


class Foods(unittest.TestCase):
    def test_find(self):
        for name, key in {"domates": "tomato", "domates salçası": "tomato_paste", "2 onions": "onion",
                          "kırmızı soğanı": "onion", "Zwiebeln": "onion", "oignon émincé": "onion", "tavuk suyu": "stock",
                          "tavuk göğsü, kuşbaşı": "chicken", "black pepper": "black_pepper", "green peppers": "pepper",
                          "pul biber": "chili", "yeşil biber": "pepper", "su": "water", "sucuk": "sausage",
                          "taze fasulye": "green_beans", "kuru fasulye": "beans", "maden suyu": "soda",
                          "Sahne": "cream", "mısır unu": "corn_flour", "toz şeker": "sugar", "etimek": None,
                          "unsalted butter": "butter", "limonata": None, "zeytinyağı": "olive_oil"}.items():
            food = foods.find(name)
            self.assertEqual(food.key if food else None, key, name)

    def test_something_else(self):
        """A food in the name does not always make it that food."""
        for name, key in {"Coconut Milk": "", "Fish Sauce": "", "Rice Vinegar": "vinegar", "Egg Noodles": "pasta",
                          "Red Pepper Paste": "tomato_paste", "hindistan cevizi sütü": "", "Milk": "milk"}.items():
            food = foods.find(name)
            self.assertEqual(food.key if food else "", key, name)
        self.assertNotEqual(foods.identity("Coconut Milk"), foods.identity("süt"))

    def test_table_is_sound(self):
        self.assertGreater(len(foods.FOODS), 90)
        for food in foods.FOODS.values():
            energy = food.protein * 4 + food.carbs * 4 + food.fat * 9
            if food.key not in ("cocoa", "vanilla") and food.place != "cupboard.spices":  # fiber and alcohol do not fit the simple sum
                self.assertLess(abs(energy - food.kcal), max(60, food.kcal * .32), food.key)
            self.assertTrue(food.days > 0 and food.price > 0 and food.density > 0 and food.piece > 0, food.key)
            for language in foods.LANGUAGES:
                self.assertEqual(foods.find(food.name(language)).key, food.key, (food.key, language))

    def test_same_food_in_two_languages(self):
        self.assertEqual(foods.identity("yoğurt"), foods.identity("greek yogurt"))
        self.assertEqual(foods.identity("Safran"), "safran")

    def test_grams(self):
        for row, want in {"2 adet soğan": 260, "1 su bardağı un": 110, "500 g kıyma": 500, "3 diş sarımsak": 15,
                          "1 yemek kaşığı zeytinyağı": 13.65, "tuz": None, "2 bilinmeyen": None}.items():
            got = foods.grams(amounts.parse(row))
            if want is None:
                self.assertIsNone(got)
            else:
                self.assertAlmostEqual(got, want, places=1, msg=row)


class Allergies(unittest.TestCase):
    def check(self, name, *want, own=()):
        self.assertEqual(sorted(allergy.find(name, allergy.ALLERGENS, own)), sorted(want), name)

    def test_found(self):
        self.check("200 ml süt", "dairy")
        self.check("2 yumurtayı çırp", "eggs")
        self.check("un", "gluten")
        self.check("peynirli börek", "dairy", "gluten")
        self.check("soya sosu", "soy", "gluten")
        self.check("tahinli helva", "sesame")
        self.check("ceviz içi", "nuts")
        self.check("pesto", "dairy", "nuts")
        self.check("peanut butter", "peanuts")
        self.check("worcestershire sauce", "fish")
        self.check("Garnelen", "shellfish")
        self.check("fıstık", "nuts", "peanuts")
        self.check("butter for greasing the flour-dusted tin", "dairy", "gluten")
        self.check("simit", "gluten", "sesame")

    def test_not_found(self):
        for name in ("coconut milk", "hindistan cevizi sütü", "mısır unu", "patlıcan", "eggplant", "nutmeg", "su",
                     "kakao yağı", "domates", "2 onions", "tavuk but", "zeytinyağı", "unutma"):
            self.check(name)

    def test_almond_milk_is_nuts_only(self):
        self.check("almond milk", "nuts")
        self.check("badem unu", "nuts")

    def test_own_words(self):
        self.assertEqual(allergy.find("2 kivi, soyulmuş", (), ("Kivi",)), ["Kivi"])
        self.assertEqual(allergy.find("elma", (), ("Kivi",)), [])


if __name__ == "__main__":
    unittest.main()
