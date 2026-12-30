"""Opens the real window with temporary data. Nothing here touches the user's own data."""
import gc
import tempfile
import tkinter as tk
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from sofra import i18n
from sofra.core import amounts, planner, samples
from sofra.core.model import Item, Meal
from sofra.core.store import Store
from sofra.core.timers import Timers


class Clock(unittest.TestCase):
    def test_timers(self):
        now = [100.0]
        timers = Timers(lambda: now[0])
        egg = timers.start("egg", 60)
        now[0] += 20
        timers.toggle(egg)
        now[0] += 500
        self.assertEqual(timers.left(egg), 40)
        timers.toggle(egg)
        now[0] += 41
        self.assertEqual(timers.ringing(), [egg])
        self.assertEqual(timers.ringing(), [])
        timers.extend(egg)
        self.assertEqual(timers.left(egg), 60)


class Window(unittest.TestCase):
    language = "tr"

    def setUp(self):
        from sofra.ui.app import App
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        store = Store(self.temp.name)
        store.settings.update(language=self.language, theme="light")
        samples.fill(store, self.language)
        try:
            self.app = App(self.temp.name)
        except tk.TclError as error:
            self.skipTest(f"no display: {error}")
        self.errors = []
        self.app.report_callback_exception = lambda kind, value, trace: self.errors.append(value)
        self.addCleanup(self._close)
        self.store = self.app.store
        self.app.update()

    def _close(self):
        try:
            self.app.destroy()
        except tk.TclError:
            pass
        gc.collect()
        i18n.use("en")
        self.assertEqual(self.errors, [])

    def recipe(self, name):
        return next(r for r in self.store.recipes.values() if r.name == name)

    def dialogs(self):
        return [w for w in self.every(self.app) if isinstance(w, tk.Toplevel) and hasattr(w, "buttons")]

    def dialog(self):
        self.assertTrue(self.dialogs(), "no dialog")
        return self.dialogs()[-1]

    def every(self, widget):
        yield widget
        for child in widget.winfo_children():
            yield from self.every(child)


class Pages(Window):
    def test_every_page_in_every_language_and_theme(self):
        recipe = next(iter(self.store.recipes))
        for code in i18n.LANGUAGES:
            for theme in ("light", "dark"):
                self.store.settings.update(language=code, theme=theme)
                i18n.use(code)
                self.app.rebuild()
                for page, options in (("recipes", {}), ("recipe", {"recipe": recipe}), ("edit", {"recipe": recipe}),
                                      ("cook", {"recipe": recipe}), ("plan", {}), ("market", {}), ("kitchen", {}), ("budget", {}),
                                      ("food", {}), ("discover", {}), ("chat", {}), ("community", {}), ("settings", {})):
                    self.app.open(page, **options)
                    self.app.update()
        self.assertEqual(self.errors, [])

    def test_nothing_is_cut_off_in_a_small_window(self):
        self.app.minsize(1000, 640)
        self.app.geometry("1000x640")
        recipe = next(iter(self.store.recipes))
        from sofra.core import pantry
        from sofra.core.planner import add_lines
        for n, name in enumerate(("süt", "domates", "kuru fasulye")):
            self.store.put(pantry.make(name, "500 g", expires=(date.today() + timedelta(days=n)).isoformat()))
        shop = self.app.current_list()
        add_lines(shop, [amounts.parse("1 kg elma"), amounts.parse("2 ekmek")])
        self.app.charge(shop)
        self.store.settings.update(budget=1000, goals={"kcal": 2000, "protein": 70, "carbs": 250, "fat": 70})
        for code in i18n.LANGUAGES:
            self.store.settings["language"] = code
            i18n.use(code)
            self.app.rebuild()
            for page, options in (("recipes", {}), ("recipe", {"recipe": recipe}), ("cook", {"recipe": recipe}),
                                  ("edit", {"recipe": recipe}), ("plan", {}), ("market", {}), ("kitchen", {}), ("budget", {}),
                                      ("food", {}), ("discover", {}), ("chat", {}), ("community", {}), ("settings", {})):
                self.app.open(page, **options)
                self.app.update()
                right = self.app.winfo_rootx() + self.app.winfo_width()
                for widget in self.every(self.app):
                    if widget.winfo_class() in ("TButton", "TRadiobutton", "TCombobox") and widget.winfo_ismapped():
                        name = (code, page, str(widget.cget("text")) if widget.winfo_class() != "TCombobox"
                                else widget.get())
                        self.assertGreaterEqual(widget.winfo_width() + 2, widget.winfo_reqwidth(), name)
                        self.assertLessEqual(widget.winfo_rootx() + widget.winfo_width(), right, name)

    def test_search(self):
        page = self.app.page
        page._set("query", "corba")
        self.assertEqual([r.name for r in page.grid_view.recipes], ["Süzme mercimek çorbası"])
        page._set("query", "zzz")
        self.app.update()
        self.assertEqual(page.grid_view.recipes, [])
        self.app.open("plan")
        self.app.open("recipes")
        self.assertEqual(self.app.page.query.get(), "zzz")  # remembered

    def test_a_click_survives_a_false_leave(self):
        from sofra.ui import kit
        pressed = []
        button = kit.button(self.app.page, "x", lambda: pressed.append(1))
        button.place(x=5, y=5)
        self.app.update()
        for x, wanted in ((5, 1), (900, 1), (5, 2)):
            button.event_generate("<Button-1>", x=5, y=5)
            button.event_generate("<Leave>", x=5, y=5, state=256)
            button.event_generate("<ButtonRelease-1>", x=x, y=5)
            self.app.update()
            self.assertEqual(len(pressed), wanted)

    def test_click_on_a_card_opens_it(self):
        grid = self.app.page.grid_view
        self.app.update()
        x, y = grid._spot(1)
        grid.canvas.event_generate("<Button-1>", x=x + 20, y=y + 20)
        self.app.update()
        self.assertEqual(self.app.where[0], "recipe")
        self.assertEqual(self.app.page.recipe.id, grid.recipes[1].id)


class Recipes(Window):
    def test_new_recipe(self):
        self.app.go("edit")
        page = self.app.page
        page.save()
        self.assertEqual(self.app.where[0], "edit")  # a name is needed
        page.fields["name"].insert(0, "Kısır")
        page.fields["ingredients"].insert("1.0", "2 su bardağı ince bulgur\n1 yemek kaşığı salça")
        page.fields["directions"].insert("1.0", "Bulguru ıslat, 15 dakika beklet.\nKarıştır.")
        page.fields["servings"].delete(0, "end")
        page.fields["servings"].insert(0, "6 kişilik")
        page.save()
        self.app.update()
        made = self.recipe("Kısır")
        self.assertEqual((made.servings, len(made.steps)), (6, 2))
        self.assertEqual(self.app.where[0], "recipe")
        self.assertIn(made.id, Store(self.temp.name).recipes)

    def test_bad_link_is_refused(self):
        self.app.go("edit", recipe=self.recipe("Menemen").id)
        self.app.page.fields["link"].insert(0, "javascript:alert(1)")
        self.app.page.save()
        self.assertEqual(self.app.where[0], "edit")

    def test_leaving_with_changes_asks(self):
        self.app.go("edit", recipe=self.recipe("Menemen").id)
        self.app.go("recipes")
        self.assertEqual(self.app.where[0], "recipes")  # nothing changed, nothing asked
        self.app.go("edit", recipe=self.recipe("Menemen").id)
        self.app.page.fields["name"].insert("end", "!")
        self.app.go("plan")
        self.assertEqual(self.app.where[0], "edit")
        self.dialog().yes.invoke()
        self.assertEqual(self.app.where[0], "plan")
        self.recipe("Menemen")

    def test_photo(self):
        from PIL import Image
        picture = Path(self.temp.name) / "in.png"
        Image.new("RGBA", (3000, 1000), "red").save(picture)
        recipe = self.recipe("Menemen")
        self.app.go("edit", recipe=recipe.id)
        self.app.page._use_photo(str(picture))
        self.app.page.save()
        self.app.update()
        first = self.store.photos / recipe.photo
        self.assertEqual(Image.open(first).size[0], 1600)
        self.app.go("edit", recipe=recipe.id)
        self.app.page._use_photo("")
        self.app.page.save()
        self.assertEqual((recipe.photo, first.exists()), ("", False))
        bad = Path(self.temp.name) / "bad.jpg"
        bad.write_text("no")
        self.app.go("edit", recipe=recipe.id)
        self.app.page._use_photo(str(bad))
        self.assertIsNone(self.app.page.photo)

    def test_scaling_and_sending_to_the_list(self):
        self.app.go("recipe", recipe=self.recipe("Menemen").id)
        page = self.app.page
        page._serve(4)
        page.ticks[0][0].set(False)
        page._serve(6)
        self.assertFalse(page.ticks[0][0].get())  # ticks survive a new amount
        page._shop()
        items = {i.name: i.amount for i in self.app.current_list().items}
        self.assertNotIn("yumurta", items)
        self.assertEqual(items["domates"], "9 adet")
        self.app.update()

    def test_cooking(self):
        recipe = self.recipe("Menemen")
        self.app.go("cook", recipe=recipe.id)
        for n in range(3):
            self.app.page.move(1)
        self.assertEqual(self.app.page.step, 3)
        self.app.open("recipes")
        self.app.go("cook", recipe=recipe.id)
        self.assertEqual(self.app.page.step, 3)  # comes back to the same step
        self.app.page._mode("all")
        self.app.page.move(1)
        self.assertEqual(self.app.where[0], "recipe")
        self.app.go("cook", recipe=recipe.id)
        self.assertEqual(self.app.page.step, 0)

    def test_note_and_delete(self):
        recipe = self.recipe("Menemen")
        self.app.go("recipe", recipe=recipe.id)
        from sofra.ui.recipe import add_note
        add_note(self.app, recipe, lambda: None)
        self.dialog().entry.insert(0, "Az tuz")
        self.dialog().go()
        self.assertTrue(recipe.notes.endswith(": Az tuz"))
        self.app.page.store.delete_recipe(recipe)
        self.app.open("recipes")

    def test_categories(self):
        from sofra.ui.recipes import CategoryDialog
        window = CategoryDialog(self.app)
        window.entry.insert(0, "Bakliyat")
        window.add()
        made = next(c for c in self.store.categories.values() if c.name == "Bakliyat")
        window.remove(made)
        next(w for w in self.dialogs() if hasattr(w, "yes")).yes.invoke()
        self.assertNotIn(made.id, self.store.categories)
        window.done()


class Planning(Window):
    def setUp(self):
        super().setUp()
        self.app.go("plan")
        self.page = self.app.page
        self.app.update()

    def test_add_and_drag(self):
        from sofra.ui.plan import MealDialog
        today = date.today()
        window = MealDialog(self.app, today, "lunch")
        window.go()
        self.assertTrue(window.winfo_exists())  # a name is needed
        window.entry.insert(0, "menemen")
        window.go()
        meal = next(iter(self.store.meals.values()))
        self.assertEqual((meal.slot, meal.recipe), ("lunch", self.recipe("Menemen").id))
        self.app.update()
        board = self.page.board

        def middle(day, slot):
            box = next(c[2] for c in board.cells if c[0] == day and c[1] == slot)
            return int(box[0] + 20), int(box[1] + 14)
        start = middle(today, "lunch")
        week = planner.week_of(today)
        goal = week[0] if today != week[0] else week[1]
        end = middle(goal, "snack")
        board.event_generate("<Button-1>", x=start[0], y=start[1])
        board.event_generate("<B1-Motion>", x=start[0] + 30, y=start[1] + 9)
        board.event_generate("<B1-Motion>", x=end[0], y=end[1])
        board.event_generate("<ButtonRelease-1>", x=end[0], y=end[1])
        self.assertEqual((meal.day, meal.slot), (goal.isoformat(), "snack"))

    def test_remove_and_undo(self):
        meal = self.store.put(Meal(date.today().isoformat(), "dinner", title="Pizza"))
        self.page.refresh()
        self.page.board._take(meal)
        self.assertEqual(self.store.meals, {})
        self.app.update()
        link = [w for w in self.app.toast.winfo_children()][-1]
        link.event_generate("<Button-1>")
        self.assertIn(meal.id, self.store.meals)

    def test_menus(self):
        from sofra.ui.plan import MenusDialog
        window = MenusDialog(self.app)
        window.keep_week()
        self.assertTrue(window.problem.winfo_ismapped() or window.problem.winfo_manager())
        window.destroy()
        self.store.put(Meal(self.page.week[2].isoformat(), "dinner", title="Pizza"))
        window = MenusDialog(self.app)
        window.keep_week()
        next(w for w in self.dialogs() if hasattr(w, "entry")).go()
        self.page.turn(1)
        window.use(next(iter(self.store.menus.values())))
        self.assertEqual(len(planner.meals_on(self.store, self.page.week[2])), 1)

    def test_months_turn_one_at_a_time(self):
        self.page._view("month")
        self.page.go_to(date(2026, 1, 31))
        seen = []
        for _ in range(13):
            self.page.turn(1)
            seen.append(self.page.keep["day"].month)
        self.assertEqual(seen, [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2])

    def test_export(self):
        self.store.put(Meal(date.today().isoformat(), "dinner", title="Pizza"))
        target = str(Path(self.temp.name) / "x.ics")
        with mock.patch("sofra.ui.plan.filedialog.asksaveasfilename", return_value=target):
            self.page.export()
        self.assertIn("SUMMARY:Akşam: Pizza", Path(target).read_text("utf-8"))


class Shopping(Window):
    def test_list(self):
        self.app.go("market")
        page = self.app.page
        page.entry.event_generate("<FocusIn>")
        page.entry.insert(0, "1,5 kg un, süt; 2 ekmek")
        page.add()
        items = {i.name: (i.amount, i.aisle) for i in page.shop.items}
        self.assertEqual(items, {"un": ("1,5 kg", "pantry"), "süt": ("", "dairy"), "ekmek": ("2", "bakery")})
        page.shop.items[0].done = True
        self.assertNotIn("un", page.as_text())
        page._by("recipe")
        page.remove(page.shop.items[1])
        self.assertEqual(len(page.shop.items), 2)
        page.new("Pazar")
        self.assertEqual(self.app.page.shop.name, "Pazar")
        self.assertEqual(self.app.page.shop.items, [])

    def test_the_example_is_never_added(self):
        self.app.go("market")
        self.app.page.add()
        self.assertEqual(self.app.page.shop.items, [])


class Settings(Window):
    def test_language_theme_and_backup(self):
        from sofra.ui import look
        self.app.go("settings")
        self.app.page.language("de")
        self.assertEqual(self.app.nav.get(), "settings")
        self.app.page.theme("dark")
        self.assertTrue(look.is_dark())
        self.assertEqual(Store(self.temp.name).settings["language"], "de")
        target = str(Path(self.temp.name) / "b.zip")
        with mock.patch("sofra.ui.settings.filedialog.asksaveasfilename", return_value=target):
            self.app.page.backup()
        self.store.delete_recipe(self.recipe("Menemen"))
        self.app.page._restore(target)
        self.recipe("Menemen")
        self.app.page._restore(__file__)
        self.app.update()

    def test_timer_dialog(self):
        self.app.new_timer()
        window = self.app.timer_dialog
        field = window.fields["timer.minutes"]
        for text, open_ in (("abc", True), ("0", True), ("2,5", False)):
            field.delete(0, "end")
            field.insert(0, text)
            window.go()
            self.assertEqual(bool(window.winfo_exists()), open_, text)
        self.assertAlmostEqual(self.app.timers.left(self.app.timers.all[0]), 150, delta=2)
        self.app.update()


class Home(Window):
    """Pantry, budget, food diary and allergies."""

    def text(self, widget=None):
        return " | ".join(str(w.cget("text")) for w in self.every(widget or self.app)
                          if w.winfo_class() in ("TLabel", "TButton", "Label", "TCheckbutton"))

    def test_pantry(self):
        self.app.go("kitchen")
        page = self.app.page
        page.entry.focus_force()
        self.app.update()
        page.entry.insert(0, "1 l süt, 1,5 kg domates; 200 g kıyma")
        page.add()
        self.app.update()
        rows = {r.name: r for r in self.store.pantry.values()}
        self.assertEqual({n: r.place for n, r in rows.items()},
                         {"süt": "fridge.dairy", "domates": "fridge.vegetables", "kıyma": "fridge.meat"})
        self.assertEqual(rows["domates"].amount, "1,5 kg")
        # open the fridge by clicking on it, then choose a shelf
        page.cabinet.event_generate("<Button-1>", x=60, y=60)
        self.app.update()
        self.assertIn("fridge", page.keep["open"])
        page.choose("fridge.meat")
        self.assertIn("kıyma", self.text(page.scroller))
        self.assertNotIn("domates", self.text(page.scroller))
        page.postpone(rows["kıyma"], 3)
        self.assertFalse(rows["kıyma"].guessed)
        page.remove(rows["kıyma"])
        self.assertNotIn(rows["kıyma"].id, self.store.pantry)
        self.app.toast.command() if hasattr(self.app.toast, "command") else None
        self.assertEqual(self.errors, [])

    def test_edit_stock(self):
        from sofra.core import pantry
        from sofra.ui.kitchen import StockDialog
        row = pantry.make("süt", "1 l")
        self.store.put(row)
        self.app.go("kitchen")
        dialog = StockDialog(self.app.page, row)
        dialog.fields["expires"].delete(0, "end")
        dialog.fields["expires"].insert(0, "31.02.2027")
        dialog.go()
        self.assertTrue(dialog.winfo_exists())
        dialog.fields["expires"].delete(0, "end")
        dialog.fields["expires"].insert(0, "28.02.2027")
        dialog.go()
        self.assertEqual((row.expires, row.guessed), ("2027-02-28", False))
        # an emptied date is guessed again
        dialog = StockDialog(self.app.page, row)
        dialog.fields["expires"].delete(0, "end")
        dialog.go()
        self.assertTrue(row.guessed and row.expires)

    def test_notice_and_suggestions(self):
        from sofra.core import pantry
        from sofra.ui.kitchen import CookableDialog
        today = date.today()
        self.store.put(pantry.make("yumurta", "6", expires=today.isoformat()))
        self.store.put(pantry.make("domates", "3", expires=(today + timedelta(days=1)).isoformat()))
        self.app.open("recipes")
        self.app.update()
        self.assertIn("yumurta", self.text(self.app.page.notice))
        dialog = CookableDialog(self.app)
        self.assertIn("Menemen", self.text(dialog))
        self.store.settings["allergies"] = ["eggs"]
        dialog.destroy()
        dialog = CookableDialog(self.app)
        self.assertNotIn("Menemen", self.text(dialog))
        dialog.destroy()
        self.store.set("notice_hidden", today.isoformat())
        self.app.open("recipes")
        self.assertFalse(hasattr(self.app.page, "notice"))

    def test_wheel(self):
        import random
        from sofra.ui.wheel import WheelDialog
        for seed in range(6):
            dialog = WheelDialog(self.app, random.Random(seed))
            dialog.after = lambda ms, run: run()  # no waiting
            dialog.spin()
            self.assertIs(dialog.under_pointer(), dialog.result)
            self.assertEqual(dialog.answer.cget("text"), dialog.result.name)
            self.assertEqual(len(set(r.id for r in dialog.on_wheel)), len(dialog.on_wheel))
            dialog.job = None
            result = dialog.result
            dialog.show()
            self.assertEqual(self.app.page.recipe, result)
        dialog = WheelDialog(self.app)
        dialog.choose(minutes=20)
        self.assertTrue(all(0 < r.minutes <= 20 for r in dialog.on_wheel))
        dialog.choose(category="favorites", minutes=0)
        self.assertEqual(len(dialog.on_wheel), sum(r.favorite for r in self.store.recipes.values()))
        dialog.destroy()

    def test_budget_follows_the_list(self):
        self.app.go("market")
        page = self.app.page
        page.entry.focus_force()
        self.app.update()
        page.entry.insert(0, "1 l süt")
        page.add()
        self.assertEqual([e.name for e in self.store.expenses.values()], ["süt"])
        self.app.go("budget")
        from sofra.ui.money import BudgetDialog, ExpenseDialog
        dialog = BudgetDialog(self.app.page)
        dialog.entry.insert(0, "1.500")
        dialog.go()
        self.assertEqual(self.store.get("budget"), 1500)
        expense = next(iter(self.store.expenses.values()))
        dialog = ExpenseDialog(self.app.page, expense)
        dialog.fields["price"].delete(0, "end")
        dialog.fields["price"].insert(0, "62,50")
        dialog.go()
        self.assertEqual((expense.price, expense.guessed), (62.5, False))
        self.assertIn("1.437,50 ₺", self.text(self.app.page))
        self.app.page.refund(expense)
        self.assertEqual((len(self.store.expenses), len(self.app.current_list().items)), (0, 0))
        self.app.page.turn(-1)
        self.app.page.turn(1)
        self.assertEqual(self.errors, [])

    def test_bought_things_go_to_the_pantry(self):
        self.app.go("market")
        page = self.app.page
        page.entry.focus_force()
        self.app.update()
        page.entry.insert(0, "1 l süt, 2 ekmek")
        page.add()
        next(i for i in page.shop.items if i.name == "süt").done = True
        page.put_away()
        self.assertEqual([r.name for r in self.store.pantry.values()], ["süt"])
        self.assertEqual([i.name for i in page.shop.items], ["ekmek"])
        self.assertEqual(sorted(e.name for e in self.store.expenses.values()), ["ekmek", "süt"])  # still paid for

    def test_food_diary(self):
        from sofra.ui.diary import EatenDialog, GoalsDialog
        self.app.go("food")
        dialog = EatenDialog(self.app, date.today())
        dialog.name.set("Menemen")
        dialog.portions.delete(0, "end")
        dialog.portions.insert(0, "1,5")
        dialog.go()
        row = next(iter(self.store.eaten.values()))
        self.assertGreater(row.kcal, 80)
        self.assertEqual(row.portions, 1.5)
        dialog = GoalsDialog(self.app.page)
        dialog.fields["kcal"].insert(0, "2000")
        dialog.go()
        self.assertEqual(self.store.get("goals"), {"kcal": 2000})
        dialog = EatenDialog(self.app, eaten=row)
        dialog.fields["fat"].delete(0, "end")
        dialog.fields["fat"].insert(0, "abc")
        dialog.go()
        self.assertTrue(dialog.winfo_exists())
        dialog.destroy()
        self.app.page.remove(row)
        self.assertFalse(self.store.eaten)

    def test_exact_facts_in_the_editor(self):
        recipe = self.recipe("Menemen")
        self.app.go("edit", recipe=recipe.id)
        page = self.app.page
        for field, value in zip(page.facts.values(), ("310", "14,5", "9", "x")):
            field.insert(0, value)
        page.save()
        self.assertEqual(self.app.where[0], "edit")
        page.facts["fat"].delete(0, "end")
        page.facts["fat"].insert(0, "24")
        page.save()
        self.assertEqual(recipe.facts, [310, 14.5, 9, 24])

    def test_allergies(self):
        self.app.go("settings")
        page = self.app.page
        page.set_allergy("eggs", True)
        page.own.focus_force()
        self.app.update()
        page.own.insert(0, "biber")
        page.add_own()
        self.assertEqual(self.app.allergies, (["eggs"], ["biber"]))
        self.app.go("recipe", recipe=self.recipe("Menemen").id)
        self.assertIn("Alerji uyarısı: Yumurta, biber", self.text(self.app.page))
        self.app.go("settings")
        self.app.page.drop_own("biber")
        self.app.page.set_allergy("eggs", False)
        self.assertEqual(self.app.allergies, ([], []))

    def test_home_things_are_not_bought_again(self):
        from sofra.core import pantry
        self.store.put(pantry.make("yumurta", "6"))
        self.app.go("recipe", recipe=self.recipe("Menemen").id)
        off = [line.name for var, line in self.app.page.ticks if not var.get()]
        self.assertEqual(off, ["yumurta"])

    def test_swaps(self):
        from sofra.ui.recipe import SwapDialog
        for recipe in self.store.recipes.values():
            SwapDialog(self.app, recipe).destroy()
        self.assertEqual(self.errors, [])

if __name__ == "__main__":
    unittest.main()


class Outside(Window):
    """Pages that use the internet, with answers made up here."""

    def wait(self, ready, seconds=5):
        import time
        end = time.time() + seconds
        while not ready():
            self.assertLess(time.time(), end, "nothing happened")
            self.app.update()
            time.sleep(.01)

    @staticmethod
    def picture():
        import io
        from PIL import Image
        data = io.BytesIO()
        Image.new("RGB", (60, 40), "orange").save(data, "PNG")
        return data.getvalue()

    def text(self, widget=None):
        return " | ".join(str(w.cget("text")) for w in self.every(widget or self.app)
                          if w.winfo_class() in ("TLabel", "TButton", "Label"))

    def test_browse_and_keep(self):
        from sofra.core import mealdb
        from sofra.core.importer import Found
        from sofra.core.model import Recipe
        from sofra.ui import discover
        dishes = [mealdb.Dish(str(n), f"Dish {n}", "https://x/a.jpg") for n in range(30)]
        with mock.patch.object(mealdb, "categories", return_value=["Beef"]), \
                mock.patch.object(mealdb, "in_category", return_value=dishes), \
                mock.patch.object(mealdb, "dish", return_value=Found(Recipe("Dish 1", ingredients="1 egg", source="TheMealDB"), "p")), \
                mock.patch.object(discover, "fetch_picture", return_value=self.picture()):
            self.app.go("discover")
            page = self.app.page
            self.wait(lambda: page.keep.get("kinds"))
            page.choose("Beef")
            self.wait(lambda: len(page.keep.get("thumbs", {})) == 24)
            page.more()
            self.assertEqual(len(page.tiles.boxes), 30)
            page.open("1")
            self.wait(self.dialogs)
            self.dialog().keep()
            kept = self.recipe("Dish 1")
            self.assertTrue((self.store.photos / kept.photo).exists())
            page.open("1")
            self.wait(self.dialogs)
            self.assertIn("disabled", self.dialog().button.state())
            self.dialog().destroy()
            # leaving while an answer is on its way does no harm
            page.choose("Beef")
            self.app.open("recipes")
            self.wait(lambda: not self.app._waiting)
        self.assertEqual(self.errors, [])

    def test_many_at_once(self):
        from sofra.core import mealdb
        from sofra.core.importer import Found
        from sofra.core.model import Recipe
        dishes = [mealdb.Dish(str(n), f"Dish {n}", "") for n in range(25)]

        def bring(part):
            return [(Found(Recipe(d.name, ingredients="1 egg", source="TheMealDB"), "", "Breakfast" if d.id == "3" else "Lamb"),
                     self.picture()) for d in part]
        with mock.patch.object(mealdb, "categories", return_value=["Beef"]), \
                mock.patch.object(mealdb, "everything", return_value=dishes), \
                mock.patch.object(mealdb, "bring", side_effect=bring) as asked:
            shelves, before = len(self.store.categories), len(self.store.recipes)
            for total in (25, 25):  # the second time there is nothing left to add
                self.app.go("discover")
                from sofra.ui.discover import ManyDialog
                ManyDialog(self.app.page).start()
                self.wait(lambda: not self.dialogs())
                self.assertEqual(len(self.store.recipes), before + total)
            self.assertEqual(asked.call_count, 3)
            self.assertEqual(len(self.store.categories), shelves + 1)  # Kahvaltı was there, Kuzu eti is new
            shelf = self.store.categories[self.recipe("Dish 3").categories[0]]
            self.assertEqual(shelf.name, "Kahvaltı")
            # stopping keeps what came, and so does a connection that breaks
            for r in [r for r in self.store.recipes.values() if r.source == "TheMealDB"]:
                self.store.recipes.pop(r.id)
            asked.side_effect = [bring(dishes[:10]), RuntimeError("broken")]
            self.app.go("discover")
            ManyDialog(self.app.page).start()
            self.wait(lambda: not self.dialogs())
            self.assertEqual(len(self.store.recipes), before + 10)
        self.assertEqual([type(r) for r in self.store.recipes.values()][-1], Recipe)

    def test_offline(self):
        self.app.go("discover")
        page = self.app.page
        page.query.focus_force()
        self.app.update()
        page.query.insert(0, "soup")
        page.search()
        self.wait(lambda: self.app.toast and self.app.toast.winfo_exists())
        self.assertIn("İnternete", self.text(self.app.toast))

    def test_from_a_website(self):
        from sofra.core import net
        html = ('<script type="application/ld+json">{"@type": "Recipe", "name": "Kısır", "image": "/k.png",'
                '"recipeIngredient": ["2 bardak bulgur"], "recipeInstructions": "Karıştır."}</script>')
        self.app.go("discover")
        page = self.app.page
        page.show("web")
        page.address.insert(0, "site.com/kisir")
        page.mark()
        self.assertEqual(self.store.get("sites"), ["https://site.com/kisir"])
        with mock.patch.object(net, "fetch", lambda a, **_: net.Answer(
                self.picture() if a.endswith("png") else html.encode(), "https://site.com/kisir")):
            page.get_page()
            self.wait(lambda: self.app.where[0] == "edit")
        editor = self.app.page
        self.assertEqual(editor.fields["name"].get(), "Kısır")
        count = len(self.store.recipes)
        self.app.go("plan")  # asks first: the draft is not saved yet
        self.assertEqual(self.app.where[0], "edit")
        self.dialog().destroy()
        editor.save()
        self.assertEqual(len(self.store.recipes), count + 1)
        self.assertTrue(self.recipe("Kısır").photo)
        self.app.go("discover")
        with mock.patch.object(net, "fetch", return_value=net.Answer(b"<p>hi", "x")):
            self.app.page.address.insert(0, "x.y")
            self.app.page.get_page()
            self.wait(lambda: "bulunamadı" in self.app.page.state_line.cget("text"))
        self.app.page.unmark("https://site.com/kisir")
        self.assertEqual(self.store.get("sites"), [])

    def test_from_text_and_file(self):
        from sofra.core import share
        self.app.go("discover")
        page = self.app.page
        page.show("text")
        page.read_text()
        self.assertTrue(page.text_problem.cget("text"))
        page.text.insert("1.0", "Omlet\nMalzemeler\n2 yumurta\nYapılışı\nÇırp.")
        page.read_text()
        self.app.page.save()
        self.assertEqual(self.recipe("Omlet").ingredients, "2 yumurta")
        file = str(Path(self.store.folder) / "x.sofra")
        share.write(self.store, [self.recipe("Omlet"), self.recipe("Menemen")], file)
        count = len(self.store.recipes)
        self.app.go("discover")
        self.app.page.show("file")
        self.app.page.read_file(file)
        self.assertEqual(len(self.store.recipes), count + 2)

    def test_barcode(self):
        from sofra.core import barcode
        from sofra.ui.kitchen import BarcodeDialog
        from tests.test_outside import bars
        self.app.go("kitchen")
        dialog = BarcodeDialog(self.app.page)
        dialog.number.insert(0, "123")
        dialog.look_up()
        self.assertIn("doğru değil", dialog.note.cget("text"))
        file = str(Path(self.store.folder) / "b.png")
        bars("4006381333931").save(file)
        with mock.patch.object(barcode, "product", return_value=""):
            dialog.read(file)
            self.wait(lambda: "bilinmiyor" in dialog.note.cget("text"))
        dialog.name.insert(0, "kuru fasulye")
        dialog.go()
        self.assertEqual([r.name for r in self.store.pantry.values()], ["kuru fasulye"])
        dialog.number.insert(0, "4006381333931")
        dialog.look_up()  # remembered, no question to the internet
        self.assertEqual(dialog.name.get(), "kuru fasulye")
        dialog.destroy()

    def test_chat(self):
        from sofra.core.assistant import AIError, Call, Reply
        from tests.test_assistant import Pretend
        self.app.go("chat")

        def say(text):
            page = self.app.page
            page.entry.focus_force()
            self.app.update()
            page.entry.insert(0, text)
            page.send()
            self.app.update()
        say("listeye süt ekle")
        self.assertIn("süt", self.app.session.log[-1].text)
        say("bana bir masal anlat")
        self.assertIn("anlayamadım", self.app.session.log[-1].text)
        self.store.settings["ai_service"] = "groq"
        self.app.open("chat")
        say("bana bir masal anlat")
        self.assertEqual(self.app.session.log[-1].who, "problem")  # no key yet
        self.app.session.reset()
        self.app.session.chat = Pretend(Reply("", [Call("1", "add_to_shopping_list", {"items": ["3 limon"]})], "tools"),
                                        Reply("Tamam, Menemen yap.", []), AIError("ai.limit"))
        say("bana bir şeyler öner olur mu")
        self.app.open("recipes")  # the answer comes while another page is open
        self.wait(lambda: not self.app.session.busy)
        self.assertIn("limon", [i.name for i in self.app.current_list().items])
        self.app.open("chat")
        self.assertIn("Menemen", self.text())
        self.app.page.use_photo(str(self._photo()))
        self.app.page.send()
        self.wait(lambda: not self.app.session.busy)
        self.assertEqual(self.app.session.log[-1].who, "problem")
        self.app.page.start_over()
        self.assertEqual(self.errors, [])

    def _photo(self):
        file = Path(self.store.folder) / "fridge.png"
        file.write_bytes(self.picture())
        return file

    def test_ai_settings(self):
        from sofra.ui import settings
        self.app.go("settings")
        page = self.app.page
        page.service("groq")
        page.key.insert(0, "gsk-1")
        with mock.patch.object(settings, "models", return_value=["a", "b"]) as asked:
            page.find_models()
            self.wait(lambda: page.model.cget("values"))
        self.assertEqual(asked.call_args[0], ("https://api.groq.com/openai/v1", "gsk-1"))
        page.model.set("b")
        self.app.go("recipes")
        self.assertEqual((self.store.secret("ai_groq"), self.store.get("ai_models")), ("gsk-1", {"groq": "b"}))
        self.assertNotIn("gsk-1", self.store.file.read_text("utf-8"))
        self.app.go("settings")
        for name in ("custom", "claude", ""):
            self.app.page.service(name)
            self.app.update()
        self.assertEqual(self.store.secret("ai_groq"), "gsk-1")

    def test_share_and_phone(self):
        from sofra.ui import pdf, recipe as recipe_page
        from sofra.ui.phone import PhoneDialog
        self.app.go("recipe", recipe=self.recipe("Menemen").id)
        page = self.app.page
        file = str(Path(self.store.folder) / "m.pdf")
        with mock.patch.object(recipe_page.filedialog, "asksaveasfilename", return_value=file), \
                mock.patch.object(pdf, "show") as shown:
            page.make_pdf()
            page.save_file()
        shown.assert_called_once_with(file)
        self.app.go("market")
        page = self.app.page
        page.shop.items.append(Item("süt", "1 l", "dairy"))
        page.refresh()
        dialog = PhoneDialog(page)
        self.assertTrue(dialog.image)
        dialog.show("live")
        self.assertTrue(dialog.image)
        dialog.server.ticks.put(page.shop.items[-1].id)
        self.wait(lambda: page.shop.items[-1].done)
        server = dialog.server
        dialog.destroy()
        with self.assertRaises(OSError):
            import socket
            socket.create_connection(("127.0.0.1", server.server.server_port), 1)
        self.assertEqual(self.errors, [])

    def test_ingredient_pictures(self):
        from sofra.core import mealdb
        file = self._photo()
        with mock.patch.object(mealdb, "picture", return_value=file):
            self.app.go("recipe", recipe=self.recipe("Menemen").id)
            page = self.app.page
            self.wait(lambda: all(hasattr(tile, "picture") for tiles in page.tiles.values() for tile in tiles))
            page._switch_pictures()
            self.assertEqual(page.tiles, {})
        self.assertEqual(self.errors, [])

    def test_reading_aloud(self):
        self.app.go("cook", recipe=self.recipe("Menemen").id)
        page = self.app.page
        page.speaker = mock.Mock()
        page._switch_voice()
        page.move(1)
        self.assertEqual([c[0] for c in page.speaker.say.call_args_list],
                         [(self.recipe("Menemen").steps[n], "tr") for n in (0, 1)])
        page._switch_voice()
        page.speaker.stop.assert_called()

    def test_price_page_and_backup(self):
        from sofra.ui import money
        self.app.go("budget")
        dialog = money.ExpenseDialog(self.app.page)
        dialog.fields["name"].insert(0, "milk")
        with mock.patch.object(money.webbrowser, "open") as opened:
            dialog.look()
        opened.assert_called_once_with("https://marketfiyati.org.tr/ara?q=s%C3%BCt")
        dialog.destroy()
        self.app._backup()
        self.assertEqual(len(list(self.store.backup_folder.glob("sofra-*.zip"))), 1)

    def test_community(self):
        from sofra.core.community import Client
        from sofra.core.model import Recipe
        from sofra.ui.community import CommentDialog, ShareDialog, SignInDialog
        from tests.test_community import start
        address = start(self, admin="admin-key-123")
        veli = Client(address)
        veli.sign_in("veli", "gizli-parola", True)
        veli.publish(Recipe("Kısır", "Kolay", "2 bardak bulgur", "Islat."), self.picture())
        self.app.go("community")
        page = self.app.page
        page.address.insert(0, "http://sofra.example.com")
        page.connect()
        self.assertIn("https://", page.line.cget("text"))
        page.address.delete(0, "end")
        page.address.insert(0, address)
        page.connect()
        self.wait(lambda: self.app.page is not page and self.app.page.tiles.boxes)
        self.assertIn("Kısır", self.text(self.app.page))
        # sharing asks for an account first
        page = self.app.page
        page.signed_in(lambda: ShareDialog(page))
        dialog = self.dialog()
        self.assertIsInstance(dialog, SignInDialog)
        dialog.kind.variable.set("join")
        dialog.fields["name"].insert(0, "berat")
        dialog.fields["password"].insert(0, "kisa")
        dialog.go()
        self.wait(lambda: "8 karakter" in dialog.line.cget("text"))
        dialog.fields["password"].insert("end", "-degil-artik")
        dialog.go()
        self.wait(lambda: self.dialogs() and isinstance(self.dialog(), ShareDialog))
        self.assertEqual(page.name, "berat")
        self.assertNotIn("kisa-degil", self.store.file.read_text("utf-8"))
        self.assertNotIn(self.store.secret("community"), self.store.file.read_text("utf-8"))
        dialog = self.dialog()
        dialog.names.set("Menemen")
        dialog.go()
        self.wait(lambda: not self.dialogs() and len(self.app.page.tiles.boxes) == 2)
        # one recipe: keep, comment, report, hide
        self.app.page.open(next(r["id"] for r in veli.recipes()[0] if r["name"] == "Kısır"))
        self.wait(lambda: hasattr(self.app.page, "save_button"))
        page = self.app.page
        page.save(self.picture())
        self.assertEqual(self.recipe("Kısır").source, "veli")
        dialog = CommentDialog(page)
        dialog.go()
        self.assertTrue(dialog.line.cget("text"))
        dialog.text.insert("1.0", "Ellerine sağlık")
        dialog.go()
        self.wait(lambda: self.app.page is not page and "Ellerine sağlık" in self.text(self.app.page))
        page = self.app.page
        page.report("recipes", page.row["id"])
        page.dialog.entry.insert(0, "deneme")
        page.dialog.go()
        self.wait(lambda: self.site.data["reports"])
        page.hide("veli")
        self.wait(lambda: self.app.page.tiles.boxes)
        self.assertNotIn("Kısır", self.text(self.app.page.tiles))
        self.app.page.unhide()
        self.wait(lambda: len(self.app.page.tiles.boxes) == 2)
        # deleting one's own, then a sign-in that is no longer good
        mine = next(r["id"] for r in veli.recipes()[0] if r["name"] == "Menemen")
        self.app.page.open(mine)
        self.wait(lambda: hasattr(self.app.page, "save_button"))
        self.app.page.delete("recipes", mine)
        self.dialog().yes.invoke()
        self.wait(lambda: hasattr(self.app.page, "tiles") and len(self.app.page.tiles.boxes) == 1)
        self.site.data["tokens"].clear()
        dialog = ShareDialog(self.app.page)
        dialog.go()
        self.wait(lambda: "Yeniden giriş" in dialog.line.cget("text"))
        dialog.destroy()
        self.assertEqual(self.app.page.name, "")
        # the person who runs the server
        from sofra.ui.community import AdminDialog
        dialog = AdminDialog(self.app.page)
        dialog.key.insert(0, "admin-key-123")
        page = self.app.page
        dialog.go()
        self.wait(lambda: self.app.page is not page and self.app.page.is_admin)
        self.app.page.show_reports()
        self.wait(self.dialogs)
        self.assertIn("deneme", self.text(self.dialog()))
        self.dialog().destroy()
        self.app.page.sign_out()
        self.app.page.disconnect()
        self.assertTrue(hasattr(self.app.page, "address"))
        self.wait(lambda: not self.app._waiting)
        self.assertEqual(self.errors, [])
