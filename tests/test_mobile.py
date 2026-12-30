"""The phone version, in a window as large as a phone. Everything happens through taps."""
import gc
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from sofra import i18n
from sofra.core import barcode, pantry, samples
from sofra.core.assistant import Reply, Call
from sofra.core.model import Recipe
from sofra.core.store import Store
from sofra.mobile import TABS, Mobile
from tests.test_assistant import Pretend


class Phone(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        store = Store(self.home.name)
        samples.fill(store, "tr")
        store.set("language", "tr")
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"no display: {error}")
        self.errors = []
        root.report_callback_exception = lambda kind, value, trace: self.errors.append(value)
        self.app = Mobile(root, self.home.name, (400, 780))
        self.store = self.app.store
        root.update()
        self.addCleanup(self.close)

    def close(self):
        self.app.close()
        gc.collect()
        i18n.use("en")
        self.assertEqual(self.errors, [])

    def every(self, widget=None):
        widget = widget or self.app.root
        yield widget
        for child in widget.winfo_children():
            yield from self.every(child)

    def labels(self):
        return [w for w in self.every() if isinstance(w, tk.Label)]

    def screen(self):
        return " | ".join(str(w.cget("text")) for w in self.labels())

    def tap(self, text):
        """Tap the first thing that shows this text, with real mouse events."""
        rows = [w for w in self.labels() if text in str(w.cget("text"))]
        rows.sort(key=lambda w: not hasattr(w, "on_tap"))
        label = next((w for w in rows if w.cget("text") == text), rows[0] if rows else None)
        self.assertIsNotNone(label, f"{text!r} is not in {self.screen()}")
        label.event_generate("<ButtonPress-1>", x=4, y=4)
        label.event_generate("<ButtonRelease-1>", x=4, y=4)
        self.app.root.update()

    def write(self, text):
        field = next(w for w in self.every(self.app.body) if isinstance(w, tk.Entry))
        field.delete(0, "end")
        field.insert(0, text)
        field.go()
        self.app.root.update()

    def wait(self, ready):
        end = time.time() + 5
        while not ready():
            self.assertLess(time.time(), end, "nothing happened")
            self.app.root.update()
            time.sleep(.01)

    def test_works_without_pillow(self):
        code = ("import sys\nclass No:\n def find_spec(self, name, *a):\n  if name.split('.')[0] in ('PIL', 'fpdf', 'segno', "
                "'anthropic'): raise ImportError(name)\nsys.meta_path.insert(0, No())\nimport tkinter as tk\n"
                "from sofra.mobile import Mobile\nr = tk.Tk()\nm = Mobile(r, sys.argv[1], (400, 780))\n"
                "[ (m.go(*s), r.update()) for s in (('more',), ('chat',), ('kitchen',), ('recipe', next(iter(m.store.recipes)))) ]\n"
                "m.close()\nprint('fine')")
        done = subprocess.run([sys.executable, "-c", code, self.home.name], capture_output=True, text=True, timeout=60,
                              cwd=Path(__file__).parent.parent)
        self.assertEqual(done.stdout.strip(), "fine", done.stderr[-800:])

    def test_every_screen_in_every_language(self):
        recipe = next(iter(self.store.recipes))
        self.store.put(pantry.make("süt", "1 l", expires=date.today().isoformat()))
        self.store.settings["allergies"] = ["dairy", "gluten"]
        self.app.actions.plan(date.today().isoformat(), "dinner", recipe)
        self.app.actions.add_to_list(["2 ekmek", "1 kg domates"])
        stock, meal = next(iter(self.store.pantry)), next(iter(self.store.meals))
        for code in i18n.LANGUAGES:
            for theme in ("light", "dark"):
                self.store.settings.update(language=code, theme=theme)
                i18n.use(code)
                self.app.build()
                for screen in (*((name,) for name in TABS), ("recipe", recipe), ("cookable",), ("day", recipe), ("meal", meal),
                               ("title", date.today().isoformat()), ("stock", stock), ("more",), ("ai",), ("restore",),
                               ("product", "96385074", "")):
                    self.app.go(*screen)
                    self.app.root.update()
                    for w in self.labels():  # nothing is wider than the screen
                        self.assertLessEqual(w.winfo_rootx() + w.winfo_reqwidth(), self.app.root.winfo_rootx() + 404,
                                             (code, screen, w.cget("text")))

    def test_recipe(self):
        self.tap("Menemen")
        self.assertEqual(self.app.trail[-1][0], "recipe")
        self.tap("+")
        self.assertIn("3 porsiyon", self.screen())
        self.tap("yumurta")  # got it already
        self.tap("malzemeyi listeye ekle")
        names = [i.name for i in self.app.list().items]
        self.assertIn("domates", names)
        self.assertNotIn("yumurta", names)
        self.tap("⏱")
        self.assertEqual(len(self.app.timers.all), 1)
        self.tap("Bunu yedim" if "Bunu yedim" in self.screen() else i18n.t("food.ate"))
        self.assertEqual(len(self.store.eaten), 1)
        self.write("Biberi bol koy")
        self.assertIn("Biberi bol koy", self.screen())
        self.app.back()
        self.assertEqual(self.app.trail, [("recipes",)])

    def test_search_and_plan(self):
        self.write("corba")
        self.assertIn("Süzme mercimek çorbası", self.screen())
        self.assertNotIn("Menemen", self.screen())
        self.tap("×")
        self.tap("Menemen")
        self.tap("Plana ekle")
        self.tap("Öğle")
        tomorrow = date.today() + timedelta(days=1)
        self.tap(i18n.long_date(tomorrow))
        (meal,) = self.store.meals.values()
        self.assertEqual((meal.day, meal.slot), (tomorrow.isoformat(), "lunch"))
        self.app.kept["week"] = tomorrow
        self.app.tab("plan")
        self.tap("Menemen")
        self.tap("Sil")
        self.assertFalse(self.store.meals)
        self.tap("Yemek ekle")
        self.write("Dışarıda yemek")
        self.assertEqual([m.title for m in self.store.meals.values()], ["Dışarıda yemek"])

    def test_hundreds_of_recipes(self):
        for n in range(130):
            self.app.store.recipes[f"x{n}"] = Recipe(f"zz {n:03}", id=f"x{n}")
        self.app.show()
        self.assertIn("1–60 / ", self.screen())
        self.app.kept["from"] = 120
        self.app.show()
        self.assertIn("121–", self.screen())
        self.assertIn("zz 129", self.screen())

    def test_list(self):
        self.tap("Market")
        self.write("1 l süt, 2 ekmek")
        self.assertEqual([(i.name, i.amount) for i in self.app.list().items], [("süt", "1 l"), ("ekmek", "2")])
        self.assertEqual(len(self.store.expenses), 2)
        self.tap("süt")
        self.tap("dolaba taşı")
        self.assertEqual([r.name for r in self.store.pantry.values()], ["süt"])
        self.assertEqual([i.name for i in self.app.list().items], ["ekmek"])

    def test_pantry(self):
        self.tap("Dolap")
        self.write("6 yumurta, 500 g kıyma")
        self.tap("kıyma")
        self.tap("+3 gün")
        row = next(r for r in self.store.pantry.values() if r.name == "kıyma")
        self.assertFalse(row.guessed)
        self.app.fields["expires"].delete(0, "end")
        self.app.fields["expires"].insert(0, "bozuk")
        self.tap("Kaydet")
        self.assertEqual(self.app.trail[-1][0], "stock")
        self.app.fields["expires"].delete(0, "end")
        self.app.fields["expires"].insert(0, "31.12.2027")
        self.tap("Kaydet")
        self.assertEqual(row.expires, "2027-12-31")
        self.tap("kıyma")
        self.tap("Bitti")
        self.assertEqual([r.name for r in self.store.pantry.values()], ["yumurta"])

    def test_barcode_number(self):
        self.tap("Dolap")
        with mock.patch.object(barcode, "product", return_value="Süt"):
            self.write("4006381333931")
            self.wait(lambda: self.app.trail[-1][0] == "product")
        self.write("süt")
        self.assertEqual([r.name for r in self.store.pantry.values()], ["süt"])
        self.write("4006381333931")
        self.assertEqual([r.name for r in self.store.pantry.values()], ["süt", "süt"])

    def test_assistant(self):
        self.tap("Yardımcı")
        self.write("yarına menemen ekle")
        self.assertEqual(len(self.store.meals), 1)
        self.assertIn("planlandı", self.screen())
        self.store.settings["ai_service"] = "groq"
        self.app.session.chat = Pretend(Reply("", [Call("1", "add_to_shopping_list", {"items": ["limon"]})], "tools"),
                                        Reply("Limonu ekledim.", []))
        self.app.show()
        self.write("salata için ne eksik sence")
        self.wait(lambda: not self.app.session.busy)
        self.assertIn("Limonu ekledim.", self.screen())
        self.assertEqual([i.name for i in self.app.list().items], ["limon"])

    def test_dragging_scrolls_and_does_not_tap(self):
        for n in range(15):
            self.store.put(Recipe(f"Tarif {n}"))
        self.app.show()
        self.app.root.update()
        label = next(w for w in self.labels() if w.cget("text") == "Menemen")
        x, y = label.winfo_rootx() + 5, label.winfo_rooty() + 5
        label.event_generate("<ButtonPress-1>", x=5, y=5, rootx=x, rooty=y)
        for step in range(1, 9):
            label.event_generate("<B1-Motion>", x=5, y=5 - step * 15, rootx=x, rooty=y - step * 15)
        self.app.root.update()
        label.event_generate("<ButtonRelease-1>", x=5, y=-115, rootx=x, rooty=y - 120)
        self.assertEqual(self.app.trail, [("recipes",)])
        self.assertGreater(self.app.canvas.canvasy(0), 40)

    def test_keyboard_does_not_wipe_what_is_typed(self):
        self.app.tab("market")
        field = next(w for w in self.every(self.app.body) if isinstance(w, tk.Entry))
        field.insert(0, "yarım kalan")
        self.app._resized(mock.Mock(widget=self.app.root, width=400, height=380))
        self.assertNotIn("build", self.app.jobs)
        self.assertEqual(field.get(), "yarım kalan")
        self.app._resized(mock.Mock(widget=self.app.root, width=780, height=380))
        self.assertIn("build", self.app.jobs)

    def test_settings_and_backup(self):
        self.app.go("more")
        self.tap("Yumurta")
        self.write("kivi")
        self.assertEqual(self.app.allergies, (["eggs"], ["kivi"]))
        self.tap("Koyu")
        self.assertEqual(self.store.get("theme"), "dark")
        self.tap("English")
        self.assertIn("Recipes", self.screen())
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(Mobile, "beside", Path(folder)):
            self.app.backup()
            file = next(Path(folder).glob("sofra-*.zip"))
            self.store.recipes.clear()
            self.app.go("restore")
            self.app.root.update()
            self.tap(file.name)
            self.tap(i18n.t("set.restore"))
            self.assertGreater(len(self.store.recipes), 3)
            Path(folder, "bad.zip").write_text("x")
            self.app.restore(str(Path(folder, "bad.zip")))
            self.assertGreater(len(self.store.recipes), 3)

    def test_ai_key(self):
        self.app.go("ai")
        self.app.root.update()
        self.tap("Groq")
        self.app.fields["key"].insert(0, "gsk-1")
        with mock.patch("sofra.core.assistant.models", return_value=["a", "b"]):
            self.tap("Modelleri getir")
            self.wait(lambda: self.app.trail[-1][0] == "models")
        self.tap("b")
        self.assertEqual((self.store.secret("ai_groq"), self.store.get("ai_models")), ("gsk-1", {"groq": "b"}))
