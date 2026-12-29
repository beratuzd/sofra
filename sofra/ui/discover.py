"""Recipes from outside: TheMealDB, a web page, pasted text, or a file from another Sofra."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import filedialog, ttk
from urllib.parse import urlsplit

from ..core import importer, mealdb, net, share
from ..core.importer import Found
from ..i18n import t
from . import kit, look
from .look import font, px

TILE, PAGE = 168, 24


def fetch_picture(address: str) -> bytes:
    """A picture is a bonus: without it the recipe still comes."""
    try:
        return net.fetch(address).data if address else b""
    except net.NetError:
        return b""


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
        self.kinds = ttk.Combobox(row, state="readonly", width=16, values=self.keep.get("kinds", []))
        self.kinds.set(self.keep.get("kind") or t("find.category"))
        self.kinds.bind("<<ComboboxSelected>>", lambda e: self.choose(self.kinds.get()))
        self.kinds.pack(side="right", padx=px(8))
        self.query.pack(side="left", fill="x", expand=True)
        kit.hint(self.query, t("find.search"))
        self.query.bind("<Return>", lambda e: self.search())
        ttk.Label(self.body, text=t("find.credit"), style="Small.TLabel").pack(side="bottom", anchor="w", pady=px(8))
        self.state_line = kit.wrap(ttk.Label(self.body, style="Muted.TLabel", font=font(15)))
        self.state_line.pack(fill="x", pady=(px(12), 0))
        self.scroller = kit.Scroller(self.body)
        self.scroller.pack(fill="both", expand=True, pady=(px(4), 0))
        self.tiles = ttk.Frame(self.scroller.body)
        self.tiles.pack(anchor="nw")
        self.scroller.canvas.bind("<Configure>", lambda e: self._arrange(e.width), add="+")
        self.state_line.configure(text=t("find.start"))
        if "kinds" not in self.keep:
            self.app.work(self.kinds, mealdb.categories, self._got_kinds, lambda problem: None)
        if self.keep.get("dishes") is not None:
            self.fill(self.keep["dishes"])

    def _got_kinds(self, names: list[str]) -> None:
        self.keep["kinds"] = names
        self.kinds.configure(values=names)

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
        self.keep.setdefault("thumbs", {})
        for child in self.tiles.winfo_children():
            child.destroy()
        self.state_line.configure(text="" if dishes else t("find.none"))
        self.shown, self.boxes = 0, []
        self.more()

    def more(self) -> None:
        dishes = self.keep["dishes"]
        waiting = []
        for dish in dishes[self.shown:self.shown + PAGE]:
            box = ttk.Frame(self.tiles)
            face = tk.Label(box, image=kit.blank(self, TILE), background=look.P.page, cursor="hand2", borderwidth=0)
            face.pack()
            name = ttk.Label(box, text=dish.name, font=font(14, "bold"), wraplength=px(TILE), cursor="hand2")
            name.pack(anchor="w", pady=(px(4), 0))
            for part in (face, name):
                part.bind("<Button-1>", lambda e, d=dish: self.open(d))
            self.boxes.append(box)
            waiting.append((dish, face))
        self.shown += PAGE
        if getattr(self, "more_button", None):
            self.more_button.destroy()
        self.more_button = None
        if self.shown < len(dishes):
            self.more_button = kit.button(self.scroller.body, t("find.more"), self.more)
            self.more_button.pack(anchor="w", pady=px(12))
        self.columns = 0
        self._arrange(self.scroller.canvas.winfo_width())
        for _ in range(4):
            self._thumb(waiting)

    def _arrange(self, width: int) -> None:
        columns = max(1, width // px(TILE + 18))
        if columns != getattr(self, "columns", 0) and getattr(self, "boxes", None):
            self.columns = columns
            for n, box in enumerate(self.boxes):
                box.grid(row=n // columns, column=n % columns, sticky="n", padx=(0, px(18)), pady=(0, px(18)))

    def _thumb(self, waiting: list) -> None:
        """Four of these run side by side, each taking the next picture when it is done."""
        if not waiting:
            return
        dish, face = waiting.pop(0)
        kept = self.keep["thumbs"]

        def show(data: bytes) -> None:
            import io
            if data:
                try:
                    face.picture = kit.photo(face, io.BytesIO(data), TILE)
                    face.configure(image=face.picture)
                    kept[dish.id] = data
                except Exception:  # Pillow raises many kinds for damaged pictures
                    pass
            self._thumb(waiting)
        if dish.id in kept:
            data = kept[dish.id]
            self.app.work(face, lambda: data, show)
        else:
            self.app.work(face, lambda: fetch_picture(f"{dish.picture}/medium" if dish.picture else ""), show)

    def open(self, dish: mealdb.Dish) -> None:
        self._ask(lambda: self._whole(mealdb.dish(dish.id)), self.preview)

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
        have = any(r.name == recipe.name and r.source == recipe.source for r in app.store.recipes.values())
        self.button = self.action(t("find.keep"), self.keep, "Primary")
        self.action(t("close"), self.destroy, "Quiet")
        if have:
            self.button.state(["disabled"])
            ttk.Label(self.buttons, text=t("find.have"), style="Muted.TLabel").pack(side="left")
        self.open()

    def keep(self) -> None:
        recipe = share.keep(self.app.store, self.found.recipe, self.data)
        self.destroy()
        self.app.say(t("find.kept", name=recipe.name), t("wheel.open"), lambda: self.app.go("recipe", recipe=recipe.id))
