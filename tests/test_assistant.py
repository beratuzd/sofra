"""Typed commands, and the assistant with a pretend AI service."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from types import SimpleNamespace as Space
from unittest import mock

from sofra import i18n
from sofra.core import assistant, commands, net, pantry, samples
from sofra.core.actions import Actions, Mistake
from sofra.core.assistant import AIError, Call, ClaudeChat, OpenChat, Reply, Session
from sofra.core.model import ShopList
from sofra.core.store import Store


class Base(unittest.TestCase):
    language = "tr"

    def setUp(self):
        i18n.use(self.language)
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.store = Store(home.name)
        samples.fill(self.store, self.language)
        if not self.store.lists:
            self.store.put(ShopList("Liste"))
        self.timers, self.shown = [], []
        self.act = Actions(self.store, self.shown.append, lambda name, s: self.timers.append((name, s)),
                           names=lambda: {"unit_name": i18n.unit_name, "comma": i18n.comma()})

    def say(self, text):
        return commands.run(text, self.act)

    def next(self, weekday):
        days = (weekday - date.today().weekday() - 1) % 7 + 1
        return (date.today() + timedelta(days=days)).isoformat()

    def planned(self):
        return [(m.day, m.slot, self.store.recipes[m.recipe].name if m.recipe else m.title)
                for m in self.store.meals.values()]

    def items(self):
        return [(i.name, i.amount) for shop in self.store.lists.values() for i in shop.items]


class Turkish(Base):
    def test_plan(self):
        for text in ("salıya menemen ekle", "Menemeni salıya ekle", "salı günü akşama menemen yap", "SALIYA MENEMEN EKLE!"):
            self.store.meals.clear()
            self.say(text)
            self.assertEqual(self.planned(), [(self.next(1), "dinner", "Menemen")], text)
        self.store.meals.clear()
        self.say("yarın kahvaltıya menemen ekle")
        self.say("cumartesi öğlene pizza siparişi ekle")
        self.assertEqual(self.planned(), [((date.today() + timedelta(days=1)).isoformat(), "breakfast", "Menemen"),
                                          (self.next(5), "lunch", "pizza siparişi")])

    def test_list_and_pantry(self):
        self.say("listeye süt ve 2 ekmek ekle")
        self.say("1,5 kg domates, limon alışveriş listesine yaz")
        self.assertEqual(self.items(), [("süt", ""), ("ekmek", "2"), ("domates", "1,5 kg"), ("limon", "")])
        self.assertEqual(len(self.store.expenses), 4)
        self.assertIn("süt", self.say("listede ne var?").text)
        self.say("dolaba 6 yumurta ekle")
        self.say("evde 1 l süt var")
        self.assertEqual([(r.name, r.amount) for r in self.store.pantry.values()], [("yumurta", "6"), ("süt", "1 l")])
        self.assertIn("yumurta", self.say("evde ne var").text)
        self.assertIn("Menemen", [r.name for r in self.say("ne pişirebilirim?").recipes])

    def test_timer(self):
        self.say("10 dakikalık sayaç kur")
        self.say("1 saat 20 dakika sayaç")
        self.say("yumurta için 7 dk sayaç kur")
        self.assertEqual([s for _, s in self.timers], [600, 4800, 420])
        self.assertEqual(self.timers[2][0], "yumurta")
        self.say("sayaç kur")
        self.assertEqual(len(self.timers), 3)

    def test_recipes(self):
        self.say("menemen tarifini aç")
        self.assertEqual([r.name for r in self.shown], ["Menemen"])
        self.assertIn("bulamadım", self.say("ejderha çorbası aç").text)
        found = {r.name for r in self.say("20 dk'dan kısa tarifleri göster").recipes}
        self.assertEqual(found, {r.name for r in self.store.recipes.values() if 0 < r.minutes <= 20})
        self.assertEqual([r.name for r in self.say("çorba göster").recipes], ["Süzme mercimek çorbası"])
        self.assertTrue(all(r.favorite for r in self.say("favorileri göster").recipes))
        self.assertIn("Fırın sütlaç", [r.name for r in self.say("tatlı bul").recipes])
        self.assertTrue(self.say("bana sürpriz yap").recipes)

    def test_diary_money_dates(self):
        self.say("2 porsiyon menemen yedim")
        (row,) = self.store.eaten.values()
        self.assertEqual((row.name, row.portions), ("Menemen", 2))
        self.assertGreater(row.kcal, 50)
        self.assertIn("₺", self.say("bütçe ne durumda").text)
        self.store.put(pantry.make("domates", "3", expires=(date.today() + timedelta(days=1)).isoformat()))
        self.assertIn("domates", self.say("bitmek üzere olanlar").text)
        self.assertIn("Planda", self.say("bu hafta ne var").text)

    def test_unknown(self):
        for text in ("", "merhaba", "bana bir masal anlat", "tavuk kaç derecede pişer", "listem çok uzun"):
            self.assertIsNone(self.say(text), text)
        self.assertIn("salıya", self.say("yardım").text)


class English(Base):
    language = "en"

    def test_commands(self):
        name = next(r.name for r in self.store.recipes.values() if "eggs" in r.name)
        self.say("add tomato and pepper eggs on friday")
        self.say("plan pizza for tomorrow for lunch")
        self.assertEqual(self.planned(), [(self.next(4), "dinner", name),
                                          ((date.today() + timedelta(days=1)).isoformat(), "lunch", "pizza")])
        self.say("add milk, 6 eggs and bread to my shopping list")
        self.assertEqual(self.items(), [("milk", ""), ("eggs", "6"), ("bread", "")])
        self.say("put 1 kg rice in the pantry")
        self.assertEqual([(r.name, r.amount) for r in self.store.pantry.values()], [("rice", "1 kg")])
        self.say("set a timer for 10 minutes")
        self.say("5 minute timer for tea")
        self.assertEqual([s for _, s in self.timers], [600, 300])
        self.assertEqual(self.timers[1][0], "tea")
        self.assertTrue(self.say("what can I cook?"))
        self.assertTrue(self.say("surprise me").recipes)
        self.assertTrue(all(0 < r.minutes <= 30 for r in self.say("show recipes under 30 minutes").recipes))
        self.assertEqual(self.say("open lentil soup").text, "Red lentil soup is open.")
        self.say("I ate red lentil soup")
        self.assertEqual(len(self.store.eaten), 1)
        self.assertIsNone(self.say("how long do I boil an egg"))


class Pretend:
    def __init__(self, *replies):
        self.replies, self.messages = list(replies), []

    def user(self, text, pictures):
        self.messages.append(("user", text, len(pictures)))

    def results(self, rows):
        self.messages.append(("results", rows))

    def request(self, facts):
        self.messages.append(("sofra",))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class Assistant(Base):
    def talk(self, *replies, text="hi"):
        session = Session(self.act)
        session.chat = Pretend(*replies)
        session.begin(text, [])
        while session.take(session.chat.request(session.facts())):
            pass
        return session

    def test_tools(self):
        menemen = self.act.named("menemen")
        session = self.talk(
            Reply("", [Call("1", "find_recipes", {"words": "yumurta"}), Call("2", "see_pantry", {})], "tools"),
            Reply("", [Call("3", "plan_meal", {"day": "2027-01-05", "recipe": menemen.id}),
                       Call("4", "plan_meal", {"day": "soon"}), Call("5", "delete_everything", {}),
                       Call("6", "start_timer", {"hours": 3}), Call("7", "log_food", "not json")], "tools"),
            Reply("Salıya Menemen koydum.", []))
        first, second = [m[1] for m in session.chat.messages if m[0] == "results"]
        self.assertIn("Menemen", json.dumps(json.loads(first[0][1]), ensure_ascii=False))
        self.assertEqual([failed for _, _, failed in second], [False, True, True, True, True])
        self.assertEqual(self.planned(), [("2027-01-05", "dinner", "Menemen")])
        self.assertEqual((session.log[-1].text, session.log[-1].recipes), ("Salıya Menemen koydum.", [menemen]))
        self.assertFalse(session.busy)

    def test_every_tool_exists(self):
        self.assertEqual({tool["name"] for tool in assistant.TOOLS}, set(assistant._DO))
        import inspect
        for tool in assistant.TOOLS:
            known = inspect.signature(getattr(Actions, assistant._DO[tool["name"]])).parameters
            self.assertLessEqual(set(tool["parameters"]["properties"]), set(known), tool["name"])
            self.assertFalse(any(word in tool["name"] for word in ("delete", "remove", "clear")))

    def test_a_failed_turn_is_forgotten(self):
        for reply in (Reply("", [], "refusal"),):
            session = self.talk(reply)
            self.assertEqual((session.chat.messages, session.log[-1].who), ([], "problem"))
        endless = [Reply("", [Call("1", "see_pantry", {})], "tools")] * assistant.ROUNDS
        session = self.talk(*endless)
        self.assertEqual((session.chat.messages, session.busy), ([], False))

    def test_save_recipe(self):
        self.act.save_recipe("Omlet", ["2 yumurta"], ["Çırp.", "Pişir."], servings=1, cook_minutes=5)
        self.assertEqual(self.act.named("omlet").minutes, 5)
        with self.assertRaises(Mistake):
            self.act.save_recipe("", [], [])

    def test_open_format(self):
        sent = []

        def fetch(address, body=None, headers=None, **_):
            sent.append((address, body, headers))
            return net.Answer(json.dumps({"choices": [{"finish_reason": "tool_calls", "message": {
                "role": "assistant", "content": None, "tool_calls": [
                    {"id": "a", "function": {"name": "see_pantry", "arguments": "{\"soon\": true}"}},
                    {"id": "b", "function": {"name": "see_plan", "arguments": "{oops"}}]}}]}).encode(), address)
        chat = OpenChat("https://ai.example/v1/", "m", "KEY")
        chat.user("hi", [b"jpg"])
        with mock.patch.object(net, "fetch", fetch):
            reply = chat.request("facts")
        self.assertEqual([(c.name, c.values) for c in reply.calls], [("see_pantry", {"soon": True}), ("see_plan", "{oops")])
        self.assertEqual((sent[0][0], sent[0][2]), ("https://ai.example/v1/chat/completions", {"Authorization": "Bearer KEY"}))
        self.assertEqual(sent[0][1]["messages"][0]["role"], "system")
        self.assertEqual(len(chat.messages), 2)
        with self.assertRaises(AIError):
            OpenChat("http://ai.example/v1", "m", "KEY")  # the key would travel in the open
        OpenChat("http://localhost:11434/v1", "m", "")
        for status, key in ((401, "ai.key"), (404, "ai.model"), (429, "ai.limit"), (500, "ai.answer")):
            problem = net.NetError("status", status, '{"error": {"message": "because"}}')
            with mock.patch.object(net, "fetch", side_effect=problem), self.assertRaises(AIError) as caught:
                chat.request("")
            self.assertEqual((caught.exception.key, caught.exception.detail), (key, "because"))
        with mock.patch.object(net, "fetch", return_value=net.Answer(b'{"data": [{"id": "models/b"}, {"id": "a"}]}', "")):
            self.assertEqual(assistant.models("https://x.y/v1", "k"), ["a", "b"])

    def test_claude(self):
        try:
            import anthropic
        except ImportError:
            self.skipTest("the anthropic library is not installed")
        import inspect
        allowed = set(inspect.signature(anthropic.resources.beta.messages.Messages.create).parameters)
        asked = []

        def create(**values):
            self.assertLessEqual(set(values), allowed)
            asked.append(values)
            return Space(stop_reason="tool_use", content=[
                Space(type="thinking", thinking="…"), Space(type="text", text="Bakıyorum."),
                Space(type="tool_use", id="t1", name="see_pantry", input={})])
        chat = ClaudeChat("", "", Space(beta=Space(messages=Space(create=create))))
        chat.user("hi", [b"jpg"])
        reply = chat.request("facts")
        self.assertEqual((reply.text, reply.calls), ("Bakıyorum.", [Call("t1", "see_pantry", {})]))
        self.assertEqual(asked[0]["model"], "claude-opus-5-6")
        self.assertEqual(len(chat.messages[1]["content"]), 3)  # thinking goes back unchanged
        chat.results([("t1", "[]", False)])
        self.assertEqual(chat.messages[-1]["content"][0]["tool_use_id"], "t1")
        chat.client.beta.messages.create = lambda **_: Space(stop_reason="refusal", content=[])
        self.assertEqual(chat.request("").stop, "refusal")
        with mock.patch.dict("os.environ", {"HOME": "/nonexistent", "ANTHROPIC_API_KEY": "", "ANTHROPIC_AUTH_TOKEN": ""}):
            with self.assertRaises(AIError):
                ClaudeChat("", "").request("")

    def test_connecting(self):
        with self.assertRaises(AIError):
            assistant.connect(self.store)
        self.store.settings["ai_service"] = "groq"
        with self.assertRaises(AIError) as caught:
            assistant.connect(self.store)
        self.assertEqual(caught.exception.key, "ai.key")
        self.store.set_secret("ai_groq", "k")
        self.store.settings["ai_models"] = {"groq": "m"}
        self.assertIsInstance(assistant.connect(self.store), OpenChat)
