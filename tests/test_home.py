import random
from datetime import date, timedelta

from sofra.core import amounts, budget, foods, nutrition, pantry, planner, samples, swaps
from sofra.core.model import Eaten, Expense, Recipe, ShopList
from tests.test_store import Case

DAY = date(2026, 12, 30)


class Pantry(Case):
    def put(self, name, days, amount=""):
        return self.store.put(pantry.make(name, amount, DAY, (DAY + timedelta(days=days)).isoformat()))

    def test_guesses(self):
        milk = pantry.make("süt", bought=DAY)
        self.assertEqual((milk.place, milk.guessed, pantry.days_left(milk, DAY)), ("fridge.dairy", True, 5))
        self.assertEqual(pantry.make("ampul").expires, "")
        milk.place = "freezer"
        pantry.guess(milk)
        self.assertEqual(pantry.days_left(milk, DAY), 180)
        given = pantry.make("süt", bought=DAY, expires="2027-01-20")
        self.assertFalse(given.guessed)

    def test_states(self):
        for days, want in ((-1, "past"), (0, "now"), (2, "now"), (3, "soon"), (5, "soon"), (6, "fine")):
            self.assertEqual(pantry.state(self.put("süt", days), DAY), want)

    def test_postpone(self):
        row = pantry.make("süt", expires=(date.today() - timedelta(days=9)).isoformat())
        pantry.postpone(row, 3)
        self.assertEqual((pantry.days_left(row), row.guessed), (3, False))

    def test_matches_across_languages_and_skips_past(self):
        recipe = Recipe("x", ingredients="2 eggs\n1 cup yogurt\n1 onion, diced\nsalt\n1 l water")
        self.put("yumurta", 20)
        self.put("yoğurt", 1)
        self.put("soğan", -2)
        found = pantry.match(self.store, recipe, DAY)
        self.assertEqual((found.have, found.missing), (["eggs", "yogurt"], ["onion"]))
        self.assertEqual([s.name for s in found.saves], ["yoğurt"])

    def test_notice_respects_allergies(self):
        samples.fill(self.store, "tr")
        self.assertIsNone(pantry.notice(self.store, DAY))
        self.put("yumurta", 1)
        self.put("domates", 4)
        names = [r.name for r in pantry.notice(self.store, DAY).recipes]
        self.assertEqual(names[0], "Menemen")
        self.store.set("allergies", ["eggs"])
        names = [r.name for r in pantry.notice(self.store, DAY).recipes]
        self.assertNotIn("Menemen", names)
        self.assertTrue(names)

    def test_draw(self):
        self.assertIsNone(pantry.draw([]))
        rows = [Recipe("a"), Recipe("b", rating=5, favorite=True)]
        rng = random.Random(1)
        got = [pantry.draw(rows, rng).name for _ in range(400)]
        self.assertTrue(got.count("b") > got.count("a") > 20)


class Budget(Case):
    def shop(self, text):
        shop = self.store.put(ShopList("x"))
        planner.add_lines(shop, amounts.parse_all(text))
        budget.charge(self.store, shop)
        return shop

    def test_estimate(self):
        self.assertEqual(budget.estimate("domates", "2 kg"), 110)
        self.assertEqual(budget.estimate("un", "2 su bardağı"), budget.estimate("un", "900 g"))  # one pack
        self.assertEqual(budget.estimate("un", "1,5 kg"), 2 * budget.estimate("un", "1 kg"))
        self.assertEqual(budget.estimate("ampul", "", "household"), 120)

    def test_bare_numbers(self):
        self.assertEqual(budget.estimate("ekmek", "2"), 2 * budget.estimate("ekmek", "1"))
        self.assertEqual(budget.estimate("yumurta", "6"), budget.estimate("yumurta", "10"))  # one box

    def test_charge_and_refund(self):
        shop = self.shop("1 kg domates\n1 l süt")
        self.assertEqual(budget.list_total(self.store, shop), 55 + 48)
        budget.charge(self.store, shop)
        self.assertEqual(len(self.store.expenses), 2)  # charged once
        shop.items[0].amount = "2 kg"
        budget.charge(self.store, shop)
        self.assertEqual(budget.list_total(self.store, shop), 110 + 48)
        gone = shop.items.pop(0)
        budget.charge(self.store, shop)
        self.assertNotIn(gone.name, [e.name for e in self.store.expenses.values()])
        bought = shop.items.pop(0)
        budget.keep(self.store, [bought])
        budget.charge(self.store, shop)
        self.assertEqual([e.name for e in self.store.expenses.values()], ["süt"])

    def test_a_typed_price_stays(self):
        shop = self.shop("1 l süt")
        expense = next(iter(self.store.expenses.values()))
        expense.price, expense.guessed = 61.5, False
        shop.items[0].amount = "3 l"
        budget.charge(self.store, shop)
        self.assertEqual(expense.price, 61.5)

    def test_other_lists_are_left_alone(self):
        self.shop("1 l süt")
        self.shop("1 kg domates")
        self.assertEqual(len(self.store.expenses), 2)

    def test_period(self):
        for day in ("2026-12-01", "2026-12-31", "2027-01-01"):
            self.store.put(Expense(day, "x", 10, "dairy"))
        self.assertEqual(len(budget.spent(self.store, DAY)), 2)
        self.store.set("budget_period", "week")
        self.assertEqual(budget.period(self.store, DAY), (date(2026, 12, 28), date(2027, 1, 3)))
        self.assertEqual(budget.by_aisle(budget.spent(self.store, DAY)), [("dairy", 20)])
        self.store.set("budget_period", "month")
        self.assertEqual(budget.period(self.store, date(2028, 2, 5))[1], date(2028, 2, 29))


class Nutrition(Case):
    def test_estimate(self):
        recipe = Recipe("x", ingredients="200 g pirinç\n1 yemek kaşığı tereyağı\ntuz", servings=2)
        facts = nutrition.of_recipe(recipe)
        self.assertAlmostEqual(facts.values[0], (730 + 717 * .1425) / 2, delta=1)
        self.assertEqual((facts.exact, facts.unknown), (False, []))
        recipe.facts = [500, 20, 60, 10]
        self.assertTrue(nutrition.of_recipe(recipe).exact)
        self.assertIsNone(nutrition.of_recipe(Recipe("y", ingredients="3 adet zıpzıp\nbir şey")))

    def test_samples_are_plausible(self):
        samples.fill(self.store, "tr")
        for recipe in self.store.recipes.values():
            facts = nutrition.of_recipe(recipe)
            self.assertTrue(60 < facts.values[0] < 1100, (recipe.name, facts))
            self.assertEqual(facts.unknown, [], recipe.name)

    def test_diary(self):
        self.store.put(Eaten("2026-12-30", "dinner", "a", 400, 10, 50, 12, 1.5))
        self.store.put(Eaten("2026-12-30", "breakfast", "b", 100))
        self.assertEqual([e.name for e in nutrition.on_day(self.store, DAY)], ["b", "a"])
        self.assertEqual(nutrition.total(nutrition.on_day(self.store, DAY))["kcal"], 700)
        self.assertEqual([v for _, v in nutrition.week(self.store, DAY)], [0] * 6 + [700])


class Swapping(Case):
    def test_table(self):
        for key, rows in swaps.SWAPS.items():
            self.assertIn(key, foods.FOODS)
            for row in rows:
                for part in row.parts:
                    self.assertIn(part.line.name, foods.FOODS)
                    self.assertTrue(part.text("tr"))

    def test_safe_ones_come_first(self):
        first = swaps.for_name("1 su bardağı süzme yoğurt", ["dairy"])[0]
        self.assertEqual(first.parts[0].line.name, "tofu")
        self.assertTrue(first.avoids(["dairy"]))
        self.assertFalse(swaps.for_name("yoğurt", [])[0].avoids([]))
        self.assertEqual(swaps.for_name("ampul"), [])
        self.assertEqual(first.parts[0].text("tr"), "200 g tofu")

    def test_recipe(self):
        recipe = Recipe("x", ingredients="2 yumurta\n1 adet yumurta sarısı\n100 g tereyağı\ntuz")
        self.assertEqual([name for name, _ in swaps.for_recipe(recipe)], ["yumurta", "tereyağı"])
