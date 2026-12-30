"""The community server with real requests, but only on this computer."""
import base64
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from PIL import Image

from sofra import server
from sofra.core import net
from sofra.core.community import Client, CommunityError, address_of, incoming
from sofra.core.model import Recipe


def picture(size=(80, 60), kind="PNG", **options) -> bytes:
    data = io.BytesIO()
    Image.new("RGB", size, "tomato").save(data, kind, **options)
    return data.getvalue()


def start(case: unittest.TestCase, **options) -> str:
    """A server for one test; returns its address."""
    home = tempfile.TemporaryDirectory()
    case.addCleanup(home.cleanup)
    made = server.make(home.name, port=0, **options)
    thread = threading.Thread(target=made.serve_forever, kwargs={"poll_interval": .05}, daemon=True)
    thread.start()
    case.addCleanup(lambda: (made.shutdown(), made.server_close(), thread.join()))
    online = mock.patch.dict(os.environ)
    online.start()
    case.addCleanup(online.stop)
    del os.environ["SOFRA_OFFLINE"]
    os.environ["no_proxy"] = "127.0.0.1"
    case.site = made.RequestHandlerClass.site
    return f"http://127.0.0.1:{made.server_port}"


class Community(unittest.TestCase):
    def setUp(self):
        self.now = [1_800_000_000.0]
        self.address = start(self, admin="long-admin-key", clock=lambda: self.now[0])
        self.ali = Client(self.address)
        self.ali.sign_in("Ali", "gizli-parola", True)

    def refused(self, key, call, *values):
        with self.assertRaises(CommunityError) as caught:
            call(*values)
        self.assertEqual(caught.exception.key, key)

    def test_accounts(self):
        other = Client(self.address)
        self.refused("com.no.taken", other.sign_in, "ALI", "baska-parola", True)
        self.refused("com.no.name", other.sign_in, "a b", "baska-parola", True)
        self.refused("com.no.password", other.sign_in, "veli", "kisa", True)
        self.refused("com.no.wrong", other.sign_in, "ali", "yanlis-parola")
        self.refused("com.no.wrong", other.sign_in, "nobody", "yanlis-parola")
        self.assertEqual(other.sign_in("ali", "gizli-parola"), "Ali")
        other.sign_out()
        self.refused("com.no.signin", other.publish, Recipe("x", ingredients="y"))
        self.ali.publish(Recipe("x", ingredients="y"))  # the other sign-in still works
        text = self.site.file.read_text("utf-8")
        self.assertNotIn("gizli-parola", text)
        self.assertNotIn(self.ali.token, text)
        self.now[0] += 91 * 86400
        self.refused("com.no.signin", self.ali.publish, Recipe("x", ingredients="y"))

    def test_guessing_is_slowed_down(self):
        other = Client(self.address)
        for _ in range(5):
            self.refused("com.no.wrong", other.sign_in, "ali", "yanlis-parola")
        self.refused("com.no.slow", other.sign_in, "ali", "gizli-parola")
        self.now[0] += 301
        self.assertTrue(other.sign_in("ali", "gizli-parola"))

    def test_new_accounts_are_limited(self):
        for n in range(4):
            Client(self.address).sign_in(f"kisi{n}", "gizli-parola", True)
        self.refused("com.no.slow", Client(self.address).sign_in, "kisi9", "gizli-parola", True)

    def test_recipes(self):
        recipe = Recipe("Kısır", "Kolay", "2 bardak bulgur", "Islat.\nKarıştır.", notes="private note", rating=5, servings=6,
                        prep="20 min", link="https://a.b/", facts=[100, 2, 3, 4])
        key = self.ali.publish(recipe, picture())
        guest = Client(self.address)
        rows, more = guest.recipes("kisir")
        self.assertEqual(([(r["name"], r["by"]) for r in rows], more), ([("Kısır", "Ali")], False))
        self.assertEqual(guest.recipes("pizza")[0], [])
        self.assertEqual(len(guest.recipes("bulgur ali")[0]), 1)
        row = guest.recipe(key)
        copy = incoming(row)
        self.assertEqual((copy.name, copy.steps, copy.servings, copy.minutes, copy.facts, copy.source),
                         ("Kısır", ["Islat.", "Karıştır."], 6, 20, [100, 2, 3, 4], "Ali"))
        self.assertNotIn("private note", json.dumps(row))
        with Image.open(io.BytesIO(guest.photo(row["photo"]))) as image:
            self.assertEqual(image.format, "JPEG")
        self.refused("com.no.signin", guest.publish, recipe)
        self.refused("com.no.empty", self.ali.publish, Recipe("only a name"))
        self.refused("com.no.long", self.ali.publish, Recipe("x" * 200, ingredients="y"))
        self.refused("com.no.missing", guest.recipe, "999")
        self.refused("com.no.missing", guest.recipe, "../people")

    def test_pages(self):
        for n in range(30):
            self.ali.publish(Recipe(f"r{n}", ingredients="x"))
        first, more = self.ali.recipes()
        second, rest = self.ali.recipes(page=2)
        self.assertEqual((len(first), more, len(second), rest, first[0]["name"]), (24, True, 6, False, "r29"))
        self.refused("com.no.slow", self.ali.publish, Recipe("too many", ingredients="x"))

    def test_comments_and_deleting(self):
        veli = Client(self.address)
        veli.sign_in("veli", "gizli-parola", True)
        key = self.ali.publish(Recipe("Kısır", ingredients="x"), picture())
        veli.comment(key, "Eline sağlık <b>", picture())
        row = veli.recipe(key)
        comment = row["comments"][0]
        self.assertEqual((comment["by"], comment["text"]), ("veli", "Eline sağlık <b>"))
        self.refused("com.no.empty", veli.comment, key, "   ")
        self.refused("com.no.forbidden", veli.delete, "recipes", key)
        self.refused("com.no.forbidden", self.ali.delete, "comments", comment["id"])
        self.refused("com.no.missing", veli.delete, "people", "ali")
        self.assertEqual(len(list(self.site.photos.iterdir())), 2)
        self.ali.delete("recipes", key)
        self.assertEqual((self.site.data["comments"], list(self.site.photos.iterdir())), ({}, []))

    def test_reports_and_admin(self):
        key = self.ali.publish(Recipe("Kötü", ingredients="x"))
        veli = Client(self.address)
        veli.sign_in("veli", "gizli-parola", True)
        veli.report("recipes", key, "kaba")
        self.refused("com.no.forbidden", veli.reports)
        self.refused("com.no.forbidden", Client(self.address).reports)
        admin = Client(self.address, "long-admin-key")
        self.assertEqual([(r["about"], r["by"], r["reason"]) for r in admin.reports()], [("Ali", "veli", "kaba")])
        admin.delete("recipes", key)
        self.assertEqual(admin.recipes()[0], [])

    def test_photos_are_drawn_again(self):
        exif = Image.Exif()
        exif[0x010F] = "SECRET-CAMERA"
        key = self.ali.publish(Recipe("a", ingredients="x"), picture((3000, 2000), "JPEG", exif=exif))
        data = self.ali.photo(self.ali.recipe(key)["photo"])
        self.assertNotIn(b"SECRET-CAMERA", data)
        with Image.open(io.BytesIO(data)) as image:
            self.assertLessEqual(max(image.size), 1400)
        for bad in (b"<svg onload=1>", b"GIF89a", picture()[:40]):
            self.refused("com.no.photo", self.ali.publish, Recipe("a", ingredients="x"), bad)
        with mock.patch.object(server, "PIXELS", 100):
            self.refused("com.no.size", self.ali.publish, Recipe("a", ingredients="x"), picture())
        for name in ("../community.json", "%2e%2e%2fcommunity.json", "x.jpg", ""):
            self.assertEqual(self.ali.photo(name), b"")

    def test_odd_requests(self):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def status(path, data=None, method=None, **headers):
            try:
                with opener.open(urllib.request.Request(self.address + path, data, headers, method=method), timeout=5) as answer:
                    return answer.status
            except urllib.error.HTTPError as problem:
                problem.close()
                return problem.code
        self.assertEqual(status("/api/info"), 200)
        self.assertEqual(status("/"), 404)
        self.assertEqual(status("/api/recipes?page=abc&q="), 200)
        self.assertEqual(status("/api/recipes?page=999999999999"), 200)
        self.assertEqual(status("/api/enter", b"[1, 2]"), 400)
        self.assertEqual(status("/api/enter", b"not json"), 400)
        self.assertEqual(status("/api/enter", b'{"name": 3, "password": null}'), 400)
        self.assertEqual(status("/api/recipes", b"{}", Authorization="Bearer x"), 401)
        self.assertEqual(status("/api/recipes", b"{}", Authorization="Basic " + base64.b64encode(b"a:b").decode()), 401)
        self.assertEqual(status("/api/recipes/1", method="PUT"), 501)
        self.assertEqual(status("/photos/..%2fcommunity.json"), 404)

    def test_data_survives_a_restart(self):
        key = self.ali.publish(Recipe("Kısır", ingredients="x"))
        again = server.Site(self.site.folder, clock=lambda: self.now[0])
        self.assertEqual((again.recipe(key)["name"], again.who(self.ali.token)), ("Kısır", "Ali"))

    def test_address_behind_a_proxy(self):
        handler = mock.Mock(behind_proxy=True, headers={"X-Forwarded-For": "1.1.1.1, 2.2.2.2"}, client_address=("9.9.9.9", 1))
        self.assertEqual(server.Handler.address.fget(handler), "2.2.2.2")
        handler.behind_proxy = False
        self.assertEqual(server.Handler.address.fget(handler), "9.9.9.9")


class Addresses(unittest.TestCase):
    def test_forms(self):
        for text, wanted in ((" sofra.example.com/ ", "https://sofra.example.com"), ("192.168.1.5:8765", "http://192.168.1.5:8765"),
                             ("localhost:8765", "http://localhost:8765"), ("https://a.b/sofra", "https://a.b/sofra"),
                             ("http://ev.local:1", "http://ev.local:1")):
            self.assertEqual(address_of(text), wanted)
        for text, key in (("http://sofra.example.com", "com.unsafe"), ("http://8.8.8.8", "com.unsafe"), ("", "com.address"),
                          ("ftp://a.b", "com.address"), ("https://u:p@a.b", "com.address"), ("https://a.b:x", "com.address")):
            with self.assertRaises(CommunityError, msg=text) as caught:
                address_of(text)
            self.assertEqual(caught.exception.key, key, text)

    def test_keys_do_not_follow_redirects(self):
        request = urllib.request.Request("https://a.b/x", headers={"Authorization": "Bearer key"})
        follow = net._Redirects()
        for target, kept in (("https://a.b/y", True), ("https://evil.example/y", False), ("http://a.b/y", False)):
            fresh = follow.redirect_request(request, None, 302, "", {}, target)
            self.assertEqual(fresh.has_header("Authorization"), kept, target)

    def test_answers_that_are_not_recipes(self):
        client = Client("https://a.b")
        for data in (b"[]", b"<html>", b'{"recipes": 3}', b'{"recipes": [1, {"id": null}]}'):
            with mock.patch.object(net, "fetch", return_value=net.Answer(data, "")):
                try:
                    rows, _ = client.recipes()
                    self.assertTrue(all(isinstance(r["name"], str) for r in rows))
                except (CommunityError, net.NetError):
                    pass
        with self.assertRaises(CommunityError):
            incoming({"name": 3})
