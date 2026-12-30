"""Everything that comes from or goes to somewhere else. The internet is played by the tests themselves."""
import io
import json
import os
import stat
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

from sofra import i18n
from sofra.core import barcode, budget, importer, mealdb, net, samples, share, speech
from sofra.core.model import Expense, Item, Recipe
from sofra.core.phonelink import ListServer
from sofra.core.store import Store


def answers(pages: dict):
    """Stands in for net.fetch; a missing page is a 404."""
    asked = []

    def fetch(address, body=None, headers=None, limit=0, timeout=0):
        asked.append(address)
        for part, content in pages.items():
            if part in address:
                if isinstance(content, Exception):
                    raise content
                return net.Answer(content if isinstance(content, bytes) else content.encode(), address)
        raise net.NetError("status", 404)
    fetch.asked = asked
    return mock.patch.object(net, "fetch", fetch), asked


def page(data, extra="") -> str:
    return f'<html><head><script type="application/ld+json">{json.dumps(data)}</script></head><body>{extra}</body></html>'


class Web(unittest.TestCase):
    FULL = {"@context": "https://schema.org", "@graph": [{"@type": "WebPage"}, {
        "@type": ["Recipe", "NewsArticle"], "name": "Ev yap&#305;m&#305; Mant&#305;", "description": "<p>Kayseri usul&uuml;</p>",
        "recipeIngredient": ["3 su barda&#287;&#305; un", " 1  yumurta ", "2 litre su ((s\u0131cak))"],
        "recipeInstructions": [{"@type": "HowToSection", "name": "Hamur", "itemListElement": [
            {"@type": "HowToStep", "text": "1. Unu ve yumurtay&#305; yo&#287;ur."}, {"@type": "HowToStep", "text": "Dinlendir."}]},
            {"@type": "HowToStep", "name": "Kapat."}],
        "prepTime": "PT1H15M", "cookTime": "PT20M", "recipeYield": ["4", "4 ki&#351;ilik"],
        "image": [{"@type": "ImageObject", "url": "/img/manti.jpg"}],
        "nutrition": {"calories": "420 kcal", "proteinContent": "18,5 g", "carbohydrateContent": "60 g", "fatContent": "12 g"}}]}

    def test_page_with_json(self):
        found = importer.from_page(page(self.FULL), "https://www.ornek.com/tarif/manti")
        r = found.recipe
        self.assertEqual((r.name, r.description), ("Ev yapımı Mantı", "Kayseri usulü"))
        self.assertEqual(r.ingredients, "3 su bardağı un\n1 yumurta\n2 litre su (sıcak)")
        self.assertEqual(r.steps, ["Unu ve yumurtayı yoğur.", "Dinlendir.", "Kapat."])
        self.assertEqual((r.minutes, r.servings, r.facts), (95, 4, [420, 18.5, 60, 12]))
        self.assertEqual((r.source, r.link, found.photo),
                         ("ornek.com", "https://www.ornek.com/tarif/manti", "https://www.ornek.com/img/manti.jpg"))

    def test_other_shapes(self):
        rows = page([{"@type": "Recipe", "name": "Soup", "recipeIngredient": "water\nsalt", "recipeYield": 6,
                      "recipeInstructions": "Step 1\nBoil the water.<br>Step 2: Add salt.", "totalTime": "PT30M",
                      "image": "https://x.org/a.png"}])
        r = importer.from_page("<script>if (a < b) {}</script>" + rows, "https://x.org/").recipe
        self.assertEqual((r.ingredients, r.steps, r.minutes, r.servings, r.facts),
                         ("water\nsalt", ["Boil the water.", "Add salt."], 30, 6, []))
        broken = '<script type="application/ld+json">{oops</script>' + rows
        self.assertEqual(importer.from_page(broken).recipe.name, "Soup")

    def test_marked_up_page(self):
        text = """<div itemscope itemtype="https://schema.org/Recipe"><h1 itemprop="name">Pilav</h1>
            <img itemprop="image" src="p.jpg"><meta itemprop="cookTime" content="PT25M">
            <ul><li itemprop="recipeIngredient">2 bardak <b>pirinç</b></li><li itemprop="recipeIngredient">tuz</li></ul>
            <div itemprop="recipeInstructions"><p>Kavur.</p><p>Haşla.</p></div></div>"""
        found = importer.from_page(text, "https://p.com/x/")
        self.assertEqual((found.recipe.name, found.recipe.ingredients), ("Pilav", "2 bardak pirinç\ntuz"))
        self.assertEqual((found.recipe.steps, found.recipe.minutes, found.photo),
                         (["Kavur.", "Haşla."], 25, "https://p.com/x/p.jpg"))

    def test_page_without_a_recipe(self):
        for text in ("", "<p>hello", page({"@type": "Recipe", "name": "x"}), page([1, None, "a", {"@graph": None}])):
            with self.assertRaises(importer.NoRecipe):
                importer.from_page(text)

    def test_address(self):
        patch, asked = answers({"ornek.com": page(self.FULL)})
        with patch:
            self.assertEqual(importer.from_address(" ornek.com/manti ").recipe.name, "Ev yapımı Mantı")
            self.assertEqual(asked, ["https://ornek.com/manti"])

    def test_only_web_addresses(self):
        with mock.patch.dict(os.environ):
            del os.environ["SOFRA_OFFLINE"]
            for address in ("file:///etc/passwd", "ftp://a.b/c", "http://", "https://a b"):
                with self.assertRaises(net.NetError) as caught:
                    net.fetch(address)
                self.assertEqual(caught.exception.kind, "address", address)

    def test_errors_of_the_network(self):
        with mock.patch.dict(os.environ):
            del os.environ["SOFRA_OFFLINE"]
            for problem, kind in ((urllib.error.URLError("no"), "offline"), (TimeoutError(), "offline"),
                                  (urllib.error.HTTPError("u", 403, "no", {}, io.BytesIO(b"why")), "status")):
                with mock.patch.object(net._OPENER, "open", side_effect=problem), self.assertRaises(net.NetError) as caught:
                    net.fetch("https://a.b/")
                self.assertEqual(caught.exception.kind, kind)
            self.assertEqual((caught.exception.status, caught.exception.text), (403, "why"))


class Pasted(unittest.TestCase):
    def test_with_headings(self):
        r = importer.from_text("Kısır\nKolay ve doyurucu\n6 kişilik\n\nMalzemeler:\n• 2 bardak bulgur\n- 1 limon\n\n"
                               "Yapılışı\n1) Bulguru ıslat.\n2) Karıştır.\nNot:\nSoğuk yenir.")
        self.assertEqual((r.name, r.description, r.servings), ("Kısır", "Kolay ve doyurucu", 6))
        self.assertEqual((r.ingredients, r.steps, r.notes),
                         ("2 bardak bulgur\n1 limon", ["Bulguru ıslat.", "Karıştır."], "Soğuk yenir."))

    def test_headings_in_other_languages(self):
        for first, second in (("Ingredients", "Method"), ("ZUTATEN", "Zubereitung:"), ("Ingrédients :", "Préparation"),
                              ("Ingredientes", "Elaboración")):
            r = importer.from_text(f"Name\n{first}\n1 egg\n{second}\nCook it.")
            self.assertEqual((r.ingredients, r.directions), ("1 egg", "Cook it."), first)

    def test_without_headings(self):
        r = importer.from_text("Pancakes\n200 g flour\n½ l milk\n- salt\n1. Mix everything.\nFry in a hot pan until golden.")
        self.assertEqual(r.ingredients, "200 g flour\n½ l milk\nsalt")
        self.assertEqual(r.steps, ["Mix everything.", "Fry in a hot pan until golden."])

    def test_nothing_useful(self):
        for text in ("", "   \n ", "only a name"):
            with self.assertRaises(importer.NoRecipe):
                importer.from_text(text)


class MealDB(unittest.TestCase):
    MEAL = {"idMeal": "1", "strMeal": "Tahini Lentils", "strCategory": "Vegetarian", "strArea": "Moroccan",
            "strInstructions": "STEP 1\r\nMix the tahini.\r\n▢ Heat the oil.\r\n" + "Stir it well for a while now. " * 14,
            "strMealThumb": "https://t/x.jpg", "strIngredient1": "Tahini", "strMeasure1": "50g", "strIngredient2": "Lemon",
            "strMeasure2": "zest and juice of 1", "strIngredient3": "Olive Oil", "strMeasure3": "2 tblsp ",
            "strIngredient4": "", "strMeasure4": " ", "strIngredient5": None, "strSource": ""}

    def test_recipe(self):
        found = mealdb.to_recipe(self.MEAL)
        self.assertEqual(found.recipe.ingredients, "50g Tahini\nLemon, zest and juice of 1\n2 tbsp Olive Oil")
        self.assertEqual(found.recipe.steps[:2], ["Mix the tahini.", "Heat the oil."])
        self.assertTrue(all(len(s) < 320 for s in found.recipe.steps))
        self.assertIn("themealdb.com/meal/1", found.recipe.link)

    def test_questions(self):
        patch, _ = answers({"search.php?s=lentil": json.dumps({"meals": [self.MEAL]}),
                            "search.php?s=zzz": '{"meals": null}', "filter.php": '{"meals": "no data found"}',
                            "list.php": '{"meals": [{"strCategory": "Beef"}]}', "lookup.php?i=1": json.dumps({"meals": [self.MEAL]})})
        with patch:
            self.assertEqual([d.name for d in mealdb.search("lentil")], ["Tahini Lentils"])
            self.assertEqual((mealdb.search("zzz"), mealdb.in_category("x"), mealdb.categories()), ([], [], ["Beef"]))
            self.assertEqual(mealdb.dish("1").recipe.name, "Tahini Lentils")

    def test_everything(self):
        """More than one question is needed, and an impatient server is asked again."""
        long = [{"idMeal": str(n), "strMeal": f"Dish {n}", "strMealThumb": ""} for n in range(100, 200)]
        rest = [*long, {"idMeal": "7", "strMeal": "Zesty", "strMealThumb": ""}]
        patch, asked = answers({"search.php?f=t": json.dumps({"meals": [self.MEAL]}), "search.php": '{"meals": null}',
                                "list.php?c=list": '{"meals": [{"strCategory": "Beef"}]}',
                                "list.php?a=list": '{"meals": [{"strArea": "Turkish"}]}',
                                "filter.php?c=Beef": json.dumps({"meals": long}),
                                "filter.php?a=Turkish": json.dumps({"meals": rest}),
                                "lookup.php": '{"meals": null}', "x.jpg/large": b"picture"})
        with patch:
            dishes = mealdb.everything()
            self.assertEqual(len(dishes), 102)
            whole = next(d for d in dishes if d.id == "1")
            count = len(asked)
            rows = mealdb.bring([whole, next(d for d in dishes if d.id == "7")])
            self.assertEqual([(f.recipe.name, f.kind, p) for f, p in rows], [("Tahini Lentils", "Vegetarian", b"picture")])
            self.assertEqual(len(asked), count + 2)  # what is known already is not asked for again
        problems = [net.NetError("status", 429), net.NetError("status", 503), None]

        def job():
            problem = problems.pop(0)
            if problem:
                raise problem
            return "fine"
        with mock.patch.object(mealdb.time, "sleep") as sleep:
            self.assertEqual(mealdb._patiently(job), "fine")
            self.assertEqual(sleep.call_count, 2)
            problems[:] = [net.NetError("status", 404)]
            self.assertRaises(net.NetError, mealdb._patiently, job)
            self.assertEqual(sleep.call_count, 2)

    def test_pictures(self):
        self.assertEqual([mealdb.picture_names(x) for x in ("domates", "pul biber", "dragon fruit, sliced", "Romano Pepper")],
                         [["tomato"], ["red_pepper_flakes"], ["dragon_fruit"], ["romano_pepper", "red_pepper"]])
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home) / "pictures"
            patch, asked = answers({"/tomato-small.png": b"\x89PNG..."})
            with patch:
                self.assertTrue(mealdb.picture("domates", folder).exists())
                mealdb.picture("domates", folder)
                self.assertEqual(len(asked), 1)  # kept after the first time
                self.assertIsNone(mealdb.picture("unicorn", folder))
                count = len(asked)
                self.assertIsNone(mealdb.picture("unicorn", folder))
                self.assertEqual(len(asked), count)
            self.assertIsNone(mealdb.picture("elma", folder))  # offline: asked again later
            self.assertFalse((folder / "apple.none").exists())


def bars(code: str, unit: int = 3, height: int = 120) -> Image.Image:
    left, first = barcode._LEFT, barcode._FIRST
    flip = str.maketrans("01", "10")
    if len(code) == 13:
        half = [left[int(d)] if k == "L" else left[int(d)].translate(flip)[::-1] for d, k in zip(code[1:7], first[int(code[0])])]
        rest = code[7:]
    else:
        half, rest = [left[int(d)] for d in code[:4]], code[4:]
    bits = "101" + "".join(half) + "01010" + "".join(left[int(d)].translate(flip) for d in rest) + "101"
    image = Image.new("L", ((len(bits) + 24) * unit, height + 60), 255)
    draw = ImageDraw.Draw(image)
    for n, bit in enumerate(bits):
        if bit == "1":
            draw.rectangle(((n + 12) * unit, 30, (n + 13) * unit - 1, 30 + height), fill=0)
    return image


class Barcodes(unittest.TestCase):
    CODES = ("8690504012344", "4006381333931", "5901234123457", "0012345678905", "96385074")

    def test_check_digit(self):
        self.assertEqual([barcode.is_valid(c) for c in ("4006381333931", "4006381333930", "96385074", "123", "", "٤٠٠٦٣٨١٣")],
                         [True, False, True, False, False, False])

    def test_reads_clean_bars(self):
        for code in filter(barcode.is_valid, self.CODES):
            self.assertEqual(barcode.read(bars(code)), code)
        self.assertGreaterEqual(sum(map(barcode.is_valid, self.CODES)), 4)

    def test_reads_photos(self):
        from PIL import ImageEnhance, ImageFilter
        flat = bars("4006381333931", 4)
        for angle in (0, 4, 90, 180, 268):
            photo = Image.new("L", (1000, 900), 190)
            turned = flat.rotate(angle, expand=True, fillcolor=255)
            photo.paste(turned, ((1000 - turned.width) // 2, (900 - turned.height) // 2))
            photo = ImageEnhance.Contrast(photo.filter(ImageFilter.GaussianBlur(1.2))).enhance(.6)
            self.assertEqual(barcode.read(photo), "4006381333931", angle)

    def test_no_bars(self):
        noise = Image.effect_noise((600, 400), 90)
        self.assertEqual((barcode.read(noise), barcode.read(Image.new("RGB", (300, 300), "white"))), ("", ""))

    def test_name(self):
        patch, asked = answers({"/4006381333931": '{"status": 1, "product": {"product_name": "Milk", "product_name_tr": " Süt  1 l"}}',
                                "/96385074": '{"status": 0}'})
        with patch:
            self.assertEqual([barcode.product(c) for c in ("4006381333931", "96385074", "5901234123457")], ["Süt 1 l", "", ""])


class Kept(unittest.TestCase):
    def setUp(self):
        i18n.use("tr")
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.store = Store(Path(self.home.name) / "a")
        samples.fill(self.store, "tr")

    def test_recipe_file(self):
        other = Store(Path(self.home.name) / "b")
        recipe = next(iter(self.store.recipes.values()))
        recipe.facts, recipe.favorite = [100, 1, 2, 3], True
        photo = Path(self.home.name) / "x.png"
        Image.new("RGB", (40, 30), "red").save(photo)
        self.store.set_photo(recipe, photo)
        file = Path(self.home.name) / "r.sofra"
        share.write(self.store, [recipe], file)
        (copy,) = share.read(other, file)
        self.assertEqual((copy.name, copy.ingredients, copy.facts), (recipe.name, recipe.ingredients, [100, 1, 2, 3]))
        self.assertNotEqual(copy.id, recipe.id)
        self.assertFalse(copy.favorite)
        self.assertTrue((other.photos / copy.photo).exists())

    def test_bad_files(self):
        file = Path(self.home.name) / "bad.sofra"
        count = len(self.store.recipes)
        for text in ("", "{}", '{"recipes": []}', '{"recipes": [{"name": "ok"}, {"name": ""}]}', '{"recipes": [3]}',
                     '{"recipes": [{"name": "x", "picture": "%%%"}]}', "[1]"):
            file.write_text(text)
            with self.assertRaises(share.BadFile, msg=text):
                share.read(self.store, file)
        self.assertEqual(len(self.store.recipes), count)
        file.write_text(json.dumps({"recipes": [{"name": "ok", "servings": "many", "link": "javascript:x", "facts": [1],
                                                 "picture": "aGVsbG8="}]}))
        (recipe,) = share.read(self.store, file)
        self.assertEqual((recipe.servings, recipe.link, recipe.facts, recipe.photo), (4, "", [], ""))

    def test_text_and_mail(self):
        recipe = Recipe("Çay & simit", ingredients="Üstü:\n1 çay", directions="Demle.\nİç.")
        text = share.as_text(recipe, "Malzemeler", "Yapılışı", "Notlar")
        self.assertEqual(text, "Çay & simit\n\nMalzemeler\nÜstü:\n- 1 çay\n\nYapılışı\n1. Demle.\n2. İç.")
        link = share.mail_link(recipe.name, text)
        query = urllib.parse.parse_qs(link.split("?", 1)[1])
        self.assertEqual((query["subject"], query["body"]), ([recipe.name], [text]))
        self.assertLess(len(share.mail_link("x", "ş" * 9000)), 7200)

    def test_pdf(self):
        from sofra.ui import pdf
        file = Path(self.home.name) / "r.pdf"
        for recipe in (*self.store.recipes.values(), Recipe("Boş"),
                       Recipe("Uzun", ingredients="1 kg un\n" * 90, directions="Karıştır ve bekle. " * 30 + "\nBitir.\n" * 50)):
            pdf.write(recipe, self.store.photos, file, 3)
            self.assertTrue(file.read_bytes().startswith(b"%PDF"))
        with mock.patch.object(pdf, "_FONTS", ()):
            pdf.write(recipe, self.store.photos, file)

    def test_secrets_stay_out_of_backups(self):
        self.store.set_secret("ai_claude", "sk-very-secret")
        self.assertEqual(Store(self.store.folder).secret("ai_claude"), "sk-very-secret")
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE((self.store.folder / "secrets.json").stat().st_mode), 0o600)
        file = Path(self.home.name) / "b.zip"
        self.store.backup(file)
        import zipfile
        with zipfile.ZipFile(file) as archive:
            self.assertFalse(any(b"sk-very-secret" in archive.read(n) for n in archive.namelist()))
        self.assertNotIn("sk-very-secret", self.store.file.read_text("utf-8"))
        self.store.set_secret("ai_claude", "")
        self.assertEqual(self.store.secret("ai_claude"), "")

    def test_daily_backup(self):
        folder = self.store.backup_folder
        folder.mkdir(parents=True)
        (folder / "sofra-old notes.zip").write_text("mine")
        for n in range(8):
            self.assertTrue(self.store.daily_backup(date(2026, 1, 1) + timedelta(days=n)))
        self.assertIsNone(self.store.daily_backup(date(2026, 1, 8)))
        names = sorted(p.name for p in folder.iterdir())
        self.assertEqual(names, [f"sofra-2026-01-0{n}.zip" for n in range(4, 9)] + ["sofra-old notes.zip"])
        Store(Path(self.home.name) / "c").restore(folder / names[0])
        self.store.set("auto_backup", False)
        self.assertIsNone(self.store.daily_backup(date(2026, 2, 1)))

    def test_paid_prices_are_learned(self):
        shop = next(iter(self.store.lists.values()), None) or self.store.put(__import__(
            "sofra.core.model", fromlist=["ShopList"]).ShopList("x"))
        budget.learn(self.store, Expense("2026-01-01", "süt", 80, amount="1 l"))
        shop.items.append(Item("süt", "2 l"))
        budget.charge(self.store, shop)
        self.assertAlmostEqual(next(iter(self.store.expenses.values())).price, 160, delta=6)


class Phone(unittest.TestCase):
    def test_list_on_a_phone(self):
        server = ListServer("tr", "127.0.0.1")
        self.addCleanup(server.close)
        milk = Item("süt <b>", "1 l")
        server.show("Liste", [("Süt & yumurta", [milk])])
        base = f"http://127.0.0.1:{server.server.server_port}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        text = opener.open(base + server.path, timeout=5).read().decode()
        self.assertIn("süt &lt;b&gt;", text)
        self.assertIn("Süt &amp; yumurta", text)
        opener.open(base + server.path, f"item={milk.id}".encode(), timeout=5).read()
        self.assertEqual(server.ticks.get(timeout=2), milk.id)
        for path, data, status in (("/", None, 404), ("/guess", None, 404), ("/guess", b"item=1", 404),
                                   (server.path, b"x" * 3000, 400)):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                opener.open(base + path, data, timeout=5)
            self.assertEqual(caught.exception.code, status)
            caught.exception.close()
        self.assertTrue(server.ticks.empty())
        self.assertTrue(server.link.endswith(server.path))


class Voice(unittest.TestCase):
    def test_text_never_becomes_a_command(self):
        for system in ("win32", "linux"):
            with mock.patch("sys.platform", system), mock.patch("shutil.which", return_value="/x/espeak-ng"):
                order = speech.command("tr")
                self.assertTrue(order)
                self.assertNotIn("Karıştır", " ".join(order))
        with mock.patch("sys.platform", "win32"):
            import base64
            self.assertIn("'tr*'", base64.b64decode(speech.command("tr")[-1]).decode("utf-16-le"))

    def test_speaker(self):
        with mock.patch.object(speech, "command", return_value=[sys.executable, "-c", "import time; time.sleep(30)"]):
            speaker = speech.Speaker()
            self.assertTrue(speaker.say("bir", "tr"))
            first = speaker.running
            self.assertTrue(speaker.say("iki", "tr"))
            self.assertIsNotNone(first.poll())
            start = time.time()
            speaker.stop()
            self.assertLess(time.time() - start, 5)
        with mock.patch.object(speech, "command", return_value=None):
            self.assertFalse(speech.Speaker().say("x", "tr"))
