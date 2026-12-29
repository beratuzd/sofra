import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from sofra.core import amounts, planner, samples
from sofra.core.model import Meal, Recipe, ShopList
from sofra.core.store import Store


class Case(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(self.temp.name)

    def again(self):
        return Store(self.temp.name)


class Saving(Case):
    def test_round_trip(self):
        samples.fill(self.store, "tr")
        recipe = self.store.search("mercimek")[0]
        self.store.put(Meal("2026-12-30", "dinner", recipe.id))
        shop = self.store.put(ShopList("Pazar"))
        planner.shop_for(self.store, shop, [date(2026, 12, 30)])
        other = self.again()
        self.assertEqual(other.recipes, self.store.recipes)
        self.assertEqual(other.meals, self.store.meals)
        self.assertEqual(other.lists, self.store.lists)

    def test_broken_file_falls_back(self):
        self.store.put(Recipe("One"))
        self.store.put(Recipe("Two"))
        self.store.file.write_text("{ not json", "utf-8")
        other = self.again()
        self.assertTrue(other.recovered)
        self.assertEqual([r.name for r in other.recipes.values()], ["One"])

    def test_unknown_fields_are_ignored(self):
        self.store.put(Recipe("One"))
        data = json.loads(self.store.file.read_text("utf-8"))
        data["recipes"][0]["from_the_future"] = 1
        self.store.file.write_text(json.dumps(data), "utf-8")
        self.assertEqual(len(self.again().recipes), 1)

    def test_backup(self):
        self.store.put(Recipe("One"))
        target = Path(self.temp.name) / "b.zip"
        self.store.backup(target)
        self.store.delete_recipe(next(iter(self.store.recipes.values())))
        self.store.restore(target)
        self.assertEqual([r.name for r in self.again().recipes.values()], ["One"])

    def test_bad_backup_changes_nothing(self):
        self.store.put(Recipe("One"))
        bad = Path(self.temp.name) / "x.zip"
        bad.write_text("no")
        with self.assertRaises(Exception):
            self.store.restore(bad)
        self.assertEqual(len(self.store.recipes), 1)


class Searching(Case):
    def setUp(self):
        super().setUp()
        samples.fill(self.store, "tr")

    def names(self, *args, **kw):
        return [r.name for r in self.store.search(*args, **kw)]

    def test_accents_and_scope(self):
        self.assertEqual(self.names("coban"), ["Çoban salata"])
        self.assertEqual(self.names("yumurta", scope="name"), [])
        self.assertEqual(self.names("yumurta", scope="ingredients"), ["Fırın sütlaç", "Menemen"])

    def test_nested_category(self):
        mains = next(c for c in self.store.categories.values() if c.name == "Ana yemekler")
        meat = next(c for c in self.store.categories.values() if c.name == "Etli")
        self.assertEqual(len(self.names(category=mains.id)), 2)
        self.assertEqual(self.names(category=meat.id), ["Fırında tavuk ve patates"])
        self.store.delete_category(mains)
        self.assertEqual(meat.parent, "")

    def test_order(self):
        self.assertEqual(self.names()[0], "Süzme mercimek çorbası")  # pinned
        self.assertEqual(self.names(sort="time")[1], "Çoban salata")
        self.assertEqual(len(self.names(rating=5)), 3)
        self.assertEqual(len(self.names(only="favorite")), 2)

    def test_deleting_keeps_the_plan_readable(self):
        recipe = self.store.search("menemen")[0]
        meal = self.store.put(Meal("2026-12-30", "breakfast", recipe.id))
        self.store.delete_recipe(recipe)
        self.assertEqual(planner.meal_name(self.store, meal), "Menemen")


class Planning(Case):
    def test_dates(self):
        self.assertEqual(planner.week_of(date(2026, 12, 30))[0], date(2026, 12, 28))
        for month in range(1, 13):
            grid = planner.month_grid(date(2026, month, 15))
            self.assertEqual(len(grid) % 7, 0)
            self.assertEqual(grid[0].weekday(), 0)
            self.assertIn(date(2026, month, 28), grid)
            self.assertIn((date(2026, month, 28)).replace(day=28), grid)
        self.assertEqual(planner.month_grid(date(2027, 2, 1))[-1], date(2027, 2, 28))

    def test_menu(self):
        self.store.put(Meal("2026-12-28", "dinner", title="Çorba"))
        self.store.put(Meal("2026-12-30", "lunch", title="Salata"))
        menu = planner.menu_from(self.store, "Hafta", planner.week_of(date(2026, 12, 28)))
        planner.place_menu(self.store, menu, date(2027, 1, 4))
        self.assertEqual([m.title for m in planner.meals_on(self.store, date(2027, 1, 6))], ["Salata"])

    def test_shopping_joins_amounts(self):
        shop = ShopList("x")
        planner.add_lines(shop, amounts.parse_all("500 g un\n2 adet soğan"), "A")
        planner.add_lines(shop, amounts.parse_all("1 kg un\n1 adet soğan, doğranmış\ntuz"), "B")
        self.assertEqual([(i.name, i.amount, i.recipe) for i in shop.items],
                         [("un", "1.5 kg", "A, B"), ("soğan", "3 adet", "A, B"), ("tuz", "", "B")])
        shop.items[0].done = True
        planner.add_lines(shop, amounts.parse_all("100 g un"))
        self.assertEqual(shop.items[-1].amount, "100 g")

    def test_calendar_file(self):
        self.store.put(Meal("2026-12-30", "dinner", title="Köfte, pilav; " + "çok " * 40))
        text = planner.calendar_file(self.store, [date(2026, 12, 30)])
        self.assertIn("Köfte\\, pilav\\;", text)
        self.assertIn("DTSTART:20261230T190000", text)
        self.assertTrue(all(len(row.encode()) <= 75 for row in text.split("\r\n")))


if __name__ == "__main__":
    unittest.main()
