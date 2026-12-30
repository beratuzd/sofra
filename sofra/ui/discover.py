"""Recipes from outside: TheMealDB, a web page, pasted text, or a file from another Sofra."""
from __future__ import annotations

import webbrowser
from tkinter import filedialog, ttk
from urllib.parse import urlsplit

from ..core import importer, mealdb, net, share
from ..core.importer import Found
from ..i18n import kind_name, t
from . import kit, look
from .look import font, px
from .tiles import Tile, Tiles

PAGE = 24
LOAD = 10  # recipes brought and saved together


def fetch_picture(address: str) -> bytes:
    """A picture is a bonus: without it the recipe still comes."""
    try:
        return net.fetch(address).data if address else b""
    except net.NetError:
        return b""


def owned(store) -> set[tuple[str, str]]:
    return {(r.name, r.source) for r in store.recipes.values()}


class DiscoverPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22), px(8), 0))
        self.app, self.store, self.keep = app, app.store, app.remember("discover")
        ttk.Label(self, text=t("nav.discover"), style="Title.TLabel").pack(anchor="w")
        kit.segments(self, {k: t(f"find.{k}") for k in ("browse", "web", "text", "file")},
                     self.keep.get("tab", "browse"), self.show).pack(anchor="w", pady=(px(10), px(14)))
        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)
        self.show(self.keep.get("tab", "browse"))

    def show(self, tab: str) -> None:
        self.keep["tab"] = tab
        for child in self.body.winfo_children():
            child.destroy()
        getattr(self, f"_{tab}")()

    # TheMealDB
    def _browse(self) -> None:
        row = ttk.Frame(self.body)
        row.pack(fill="x", padx=(0, px(16)))
        self.query = ttk.Entry(row, font=font(14), width=10)
        self.query.insert(0, self.keep.get("query", ""))
        kit.button(row, t("find.surprise"), self.surprise, "", "wheel").pack(side="right")
        kit.button(row, t("find.all"), lambda: ManyDialog(self), "", "plus").pack(side="right", padx=(0, px(8)))
        self.kinds = ttk.Combobox(row, state="readonly", width=16,
                                  values=[kind_name(k) for k in self.keep.get("kinds", [])])
        self.kinds.set(kind_name(self.keep["kind"]) if self.keep.get("kind") else t("find.category"))
        self.kinds.bind("<<ComboboxSelected>>", lambda e: self.choose(self.keep["kinds"][self.kinds.current()]))
        self.kinds.pack(side="right", padx=px(8))
        self.query.pack(side="left", fill="x", expand=True)
        kit.hint(self.query, t("find.search"))
        self.query.bind("<Return>", lambda e: self.search())
        ttk.Label(self.body, text=t("find.credit"), style="Small.TLabel").pack(side="bottom", anchor="w", pady=px(8))
        self.state_line = kit.wrap(ttk.Label(self.body, style="Muted.TLabel", font=font(15)))
        self.state_line.pack(fill="x", pady=(px(12), 0))
        self.tiles = Tiles(self.body, self.app, self._thumb, self.open, self.keep.setdefault("thumbs", {}))
        self.tiles.pack(fill="both", expand=True, pady=(px(4), 0))
        self.state_line.configure(text=t("find.start"))
        if "kinds" not in self.keep:
            self.app.work(self.kinds, mealdb.categories, self._got_kinds, lambda problem: None)
        if self.keep.get("dishes") is not None:
            self.fill(self.keep["dishes"])

    def _got_kinds(self, names: list[str]) -> None:
        self.keep["kinds"] = names
        self.kinds.configure(values=[kind_name(k) for k in names])

    def _ask(self, job, done) -> None:
        """One question at a time: a newer one makes the older answer unimportant."""
        self.turn = turn = object()
        line = self.state_line
        line.configure(text=t("net.wait"))

        def failed(problem: Exception) -> None:
            if self.turn is turn:
                line.configure(text="")
                self.app.report(problem)
        self.app.work(line, job, lambda answer: done(answer) if self.turn is turn else None, failed)

    def search(self) -> None:
        words = self.query.text()
        if words:
            self.keep.update(query=words, kind="")
            self.kinds.set(t("find.category"))
            self._ask(lambda: mealdb.search(words), self.fill)

    def choose(self, kind: str) -> None:
        self.kinds.selection_clear()
        self.keep.update(query="", kind=kind)
        self._ask(lambda: mealdb.in_category(kind), self.fill)

    def surprise(self) -> None:
        self._ask(lambda: self._whole(mealdb.surprise()), self.preview)

    @staticmethod
    def _whole(found: Found | None) -> tuple[Found, bytes] | None:
        return (found, fetch_picture(found.photo)) if found else None

    def fill(self, dishes: list[mealdb.Dish]) -> None:
        self.keep["dishes"] = dishes
        self.state_line.configure(text="" if dishes else t("find.none"))
        self.shown = 0
        self.tiles.clear()
        self.more()

    def more(self) -> None:
        dishes = self.keep["dishes"]
        part = dishes[self.shown:self.shown + PAGE]
        self.shown += PAGE
        self.tiles.add([Tile(d.id, d.name) for d in part], self.more if self.shown < len(dishes) else None)

    def _thumb(self, key: str) -> bytes:
        picture = next((d.picture for d in self.keep["dishes"] if d.id == key), "")
        return fetch_picture(f"{picture}/medium" if picture else "")

    def open(self, key: str) -> None:
        self._ask(lambda: self._whole(mealdb.dish(key)), self.preview)

    def preview(self, answer: tuple[Found, bytes] | None) -> None:
        self.state_line.configure(text="" if answer else t("find.none"))
        if answer:
            DishDialog(self.app, *answer)

    # a web page
    def _web(self) -> None:
        body = self.body
        ttk.Label(body, text=t("find.address")).pack(anchor="w", pady=(0, px(4)))
        row = ttk.Frame(body)
        row.pack(fill="x", padx=(0, px(16)))
        self.address = ttk.Entry(row, font=font(14), width=10)
        self.address.insert(0, self.keep.get("address", ""))
        self.get = kit.button(row, t("find.get"), self.get_page, "Primary")
        self.get.pack(side="right")
        kit.icon_button(row, "star-off", t("find.mark"), self.mark, size=22).pack(side="right", padx=px(4))
        self.address.pack(side="left", fill="x", expand=True)
        self.address.bind("<Return>", lambda e: self.get_page())
        self.address.focus_set()
        self.state_line = kit.wrap(ttk.Label(body, style="Muted.TLabel"))
        self.state_line.pack(fill="x", pady=(px(8), 0))
        ttk.Label(body, text=t("find.marks"), style="Head.TLabel").pack(anchor="w", pady=(px(24), px(6)))
        self.marks = ttk.Frame(body)
        self.marks.pack(fill="x", padx=(0, px(16)))
        self._show_marks()

    def _show_marks(self) -> None:
        for child in self.marks.winfo_children():
            child.destroy()
        marks = self.store.get("sites", [])
        if not marks:
            ttk.Label(self.marks, text=t("find.marks.none"), style="Muted.TLabel").pack(anchor="w")
        for address in marks:
            row = ttk.Frame(self.marks)
            row.pack(fill="x")
            kit.icon_button(row, "delete", t("delete"), lambda a=address: self.unmark(a), look.P.muted, 18).pack(side="right")
            kit.button(row, t("find.site.open"), lambda a=address: webbrowser.open(a), "Quiet").pack(side="right")
            ttk.Label(row, text=address.split("://", 1)[1].rstrip("/"), font=font(15)).pack(side="left")

    def mark(self) -> None:
        address = self.address.get().strip()
        if not address:
            return
        address = address if "://" in address else "https://" + address
        marks = self.store.get("sites", [])
        if address.startswith(("https://", "http://")) and urlsplit(address).netloc and address not in marks:
            self.store.set("sites", [*marks, address])
        self._show_marks()

    def unmark(self, address: str) -> None:
        self.store.set("sites", [a for a in self.store.get("sites", []) if a != address])
        self._show_marks()

    def get_page(self) -> None:
        address = self.address.get().strip()
        if not address:
            return
        self.keep["address"] = address
        self.get.state(["disabled"])
        self.state_line.configure(text=t("net.wait"), foreground=look.P.muted)

        def job() -> tuple[Found, bytes]:
            found = importer.from_address(address)
            return found, fetch_picture(found.photo)

        def failed(problem: Exception) -> None:
            self.get.state(["!disabled"])
            from .app import explain
            text = t("find.web.none") if isinstance(problem, importer.NoRecipe) else explain(problem)
            self.state_line.configure(text=text, foreground=look.P.danger)
        self.app.work(self.get, job, lambda answer: self.edit(*answer), failed)

    def edit(self, found: Found, picture: bytes = b"") -> None:
        """Whatever was read is shown in the editor first: nothing is saved unseen."""
        self.keep.pop("address", None)
        self.app.go("edit", draft=found.recipe, picture=picture)

    # text and files
    def _text(self) -> None:
        kit.wrap(ttk.Label(self.body, text=t("find.text.hint"), style="Muted.TLabel")).pack(fill="x", pady=(0, px(8)))
        foot = ttk.Frame(self.body)
        foot.pack(side="bottom", fill="x", pady=px(14))
        kit.button(foot, t("find.text.go"), self.read_text, "Primary").pack(side="left")
        self.text_problem = ttk.Label(foot, style="Danger.TLabel")
        self.text_problem.pack(side="left", padx=px(12))
        self.text = kit.text_box(self.body, 10, self.keep.get("text", ""))
        self.text.frame.pack(fill="both", expand=True, padx=(0, px(16)))
        self.text.bind("<KeyRelease>", lambda e: self.keep.update(text=self.text.get("1.0", "end").strip()))
        self.text.focus_set()

    def read_text(self) -> None:
        try:
            recipe = importer.from_text(self.text.get("1.0", "end"))
        except importer.NoRecipe:
            self.text_problem.configure(text=t("find.text.none"))
            return
        self.keep.pop("text", None)
        self.edit(Found(recipe))

    def _file(self) -> None:
        kit.wrap(ttk.Label(self.body, text=t("find.file.hint"), style="Muted.TLabel")).pack(fill="x", pady=(0, px(10)))
        kit.button(self.body, t("find.file.go"), self.choose_file, "Primary").pack(anchor="w")

    def choose_file(self) -> None:
        name = filedialog.askopenfilename(parent=self, title=t("find.file.go"), filetypes=[("Sofra", f"*{share.SUFFIX}")])
        if name:
            self.read_file(name)

    def read_file(self, name: str) -> None:
        try:
            rows = share.read(self.store, name)
        except share.BadFile:
            self.app.say(t("find.file.bad"))
            return
        if len(rows) == 1:
            self.app.go("recipe", recipe=rows[0].id)
        else:
            self.app.go("recipes")
        self.app.say(t("find.file.done", n=len(rows)))


class DishDialog(kit.Dialog):
    """A recipe that is not in the collection yet."""

    def __init__(self, app, found: Found, picture: bytes):
        import io
        recipe = found.recipe
        super().__init__(app, recipe.name)
        self.app, self.found, self.data = app, found, picture
        top = ttk.Frame(self.body)
        top.pack(fill="x")
        if picture:
            try:
                self.face = kit.photo(self, io.BytesIO(picture), 190)
                ttk.Label(top, image=self.face).pack(side="left", padx=(0, px(18)))
            except Exception:  # a damaged picture is left out, here and when the recipe is kept
                self.data = b""
        side = ttk.Frame(top)
        side.pack(side="left", fill="both", expand=True)
        ttk.Label(side, text=recipe.name, font=font(22, "bold"), wraplength=px(360)).pack(anchor="w")
        ttk.Label(side, text=recipe.description, style="Muted.TLabel").pack(anchor="w", pady=(px(4), 0))
        scroller = kit.Scroller(self.body, width=px(600), height=px(300))
        scroller.pack_propagate(False)
        scroller.pack(fill="both", expand=True, pady=(px(14), 0))
        for title, text in ((t("ingredients"), recipe.ingredients), (t("directions"), recipe.directions)):
            ttk.Label(scroller.body, text=title, style="Head.TLabel").pack(anchor="w", pady=(px(8), px(4)))
            kit.wrap(ttk.Label(scroller.body, text=text), px(12)).pack(fill="x")
        have = (recipe.name, recipe.source) in owned(app.store)
        self.button = self.action(t("find.keep"), self.keep, "Primary")
        self.action(t("close"), self.destroy, "Quiet")
        if have:
            self.button.state(["disabled"])
            ttk.Label(self.buttons, text=t("find.have"), style="Muted.TLabel").pack(side="left")
        self.open()

    def keep(self) -> None:
        recipe = share.keep(self.app.store, self.found.recipe, self.data, kind_name(self.found.kind))
        self.destroy()
        self.app.say(t("find.kept", name=recipe.name), t("wheel.open"), lambda: self.app.go("recipe", recipe=recipe.id))


class ManyDialog(kit.Dialog):
    """Adds many dishes at once. They are saved a few at a time, so stopping keeps what is there already."""

    def __init__(self, page: DiscoverPage):
        super().__init__(page.app, t("find.all"))
        self.app, self.store, self.added = page.app, page.app.store, 0
        self.listed = page.keep.get("dishes") or []
        self.waiting: list[mealdb.Dish] = []
        self.which = "every"
        self.head = ttk.Label(self.body, text=t("find.all.ask"), font=font(16, "bold"))
        self.head.pack(anchor="w")
        self.options = ttk.Frame(self.body)
        self.options.pack(fill="x", pady=(px(10), 0))
        choices = {"every": t("find.all.every")}
        if self.listed:
            choices["these"] = t("find.all.these", n=len(self.listed))
        kit.segments(self.options, choices, self.which, lambda v: setattr(self, "which", v)).pack(anchor="w")
        self.line = ttk.Label(self.body, text=t("find.all.note"), style="Muted.TLabel", wraplength=px(440), justify="left")
        self.line.pack(anchor="w", pady=(px(12), 0))
        self.bar = ttk.Progressbar(self.body, length=px(440), mode="determinate")
        self.start_button = self.action(t("add"), self.start, "Primary")
        self.close_button = self.action(t("cancel"), self.close, "Quiet")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        self.open(self.start_button)

    def start(self) -> None:
        self.start_button.destroy()
        self.options.destroy()
        self.head.configure(text=t("find.all.busy"))
        self.close_button.configure(text=t("find.all.stop"))
        self.line.configure(text=t("find.all.look"))
        self.bar.pack(fill="x", pady=(px(12), 0))
        if self.which == "every":
            self.app.work(self, mealdb.everything, self.got, self.failed)
        else:
            self.got(self.listed)

    def got(self, dishes: list[mealdb.Dish]) -> None:
        have = owned(self.store)
        self.waiting = [d for d in dishes if (d.name, "TheMealDB") not in have]
        self.bar.configure(maximum=max(1, len(self.waiting)))
        self.next()

    def next(self) -> None:
        total = int(self.bar.cget("maximum"))
        if not self.waiting:
            self.close()
            return
        self.line.configure(text=t("find.all.count", done=total - len(self.waiting), total=total))
        part = self.waiting[:LOAD]
        self.app.work(self, lambda: mealdb.bring(part), self.keep_these, self.failed)

    def keep_these(self, rows: list[tuple[Found, bytes]]) -> None:
        for found, picture in rows:
            share.keep(self.store, found.recipe, picture, kind_name(found.kind), save=False)
        self.store.save()
        self.added += len(rows)
        del self.waiting[:LOAD]
        self.bar.configure(value=float(self.bar.cget("maximum")) - len(self.waiting))
        self.next()

    def failed(self, problem: Exception) -> None:
        """What came so far stays; asking again goes on from there."""
        self.close()
        self.app.report(problem)

    def close(self) -> None:
        self.destroy()
        if self.added:
            self.app.go("recipes")
            self.app.say(t("find.all.done", n=self.added))
