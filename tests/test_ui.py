"""Opens the real window with temporary data. Nothing here touches the user's own data."""
import tempfile
import tkinter as tk
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from sofra import i18n
from sofra.core import planner, samples
from sofra.core.model import Meal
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
                                      ("cook", {"recipe": recipe}), ("plan", {}), ("market", {}), ("settings", {})):
                    self.app.open(page, **options)
                    self.app.update()
        self.assertEqual(self.errors, [])

    def test_nothing_is_cut_off_in_a_small_window(self):
        self.app.minsize(1000, 640)
        self.app.geometry("1000x640")
        recipe = next(iter(self.store.recipes))
        for code in i18n.LANGUAGES:
            self.store.settings["language"] = code
            i18n.use(code)
            self.app.rebuild()
            for page, options in (("recipes", {}), ("recipe", {"recipe": recipe}), ("cook", {"recipe": recipe}),
                                  ("plan", {}), ("market", {}), ("settings", {})):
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


if __name__ == "__main__":
    unittest.main()
