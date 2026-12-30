"""The community page: recipes shared on a server that somebody the user knows runs."""
from __future__ import annotations

import io
import tkinter as tk
from datetime import date
from tkinter import filedialog, ttk

from .. import i18n
from ..core import share
from ..core.community import Client, CommunityError, address_of, incoming
from ..i18n import t
from . import kit, look
from .chat import shrink
from .look import font, px
from .tiles import Tile, Tiles

RUN = "python -m sofra.server --host 0.0.0.0"


def when(stamp: str) -> str:
    try:
        return i18n.short_date(date.fromtimestamp(int(stamp)).isoformat())
    except (ValueError, OverflowError, OSError):
        return ""


class CommunityPage(ttk.Frame):
    def __init__(self, parent, app, recipe: str = ""):
        super().__init__(parent, padding=(px(24), px(22), px(8), px(12)))
        self.app, self.store, self.keep = app, app.store, app.remember("community")
        self.client = None
        try:
            if self.store.get("community"):
                self.client = Client(self.store.get("community"), self.store.secret("community"))
        except CommunityError:
            pass  # the kept address no longer fits: ask for it again
        self.turn = None
        if not self.client:
            self._welcome()
        elif recipe:
            self._one(recipe)
        else:
            self._all()

    @property
    def name(self) -> str:
        """Who is signed in; '' for nobody."""
        return self.store.get("community_name", "") if self.client and self.client.token else ""

    @property
    def is_admin(self) -> bool:
        return bool(self.name) and self.store.get("community_admin", False)

    def _ask(self, job, done, line: ttk.Label | None = None) -> None:
        """A slow question; a newer one makes the older answer unimportant."""
        self.turn = turn = object()
        if line:
            line.configure(text=t("net.wait"), foreground=look.P.muted)

        def finished(answer) -> None:
            if self.turn is turn:
                if line and line.winfo_exists():
                    line.configure(text="")
                done(answer)

        def failed(problem: Exception) -> None:
            if self.turn is turn:
                self._problem(problem, line)
        self.app.work(self, job, finished, failed)

    def _problem(self, problem: Exception, line: ttk.Label | None = None) -> None:
        from .app import explain
        if isinstance(problem, CommunityError) and problem.key == "com.no.signin":
            self._forget()
        if line and line.winfo_exists():
            line.configure(text=explain(problem), foreground=look.P.danger)
        else:
            self.app.say(explain(problem))

    def _forget(self) -> None:
        self.store.set_secret("community", "")
        self.store.settings.update(community_name="", community_admin=False)
        self.store.save()
        if self.client:
            self.client.token = ""

    # before there is a server
    def _welcome(self) -> None:
        ttk.Label(self, text=t("nav.community"), style="Title.TLabel").pack(anchor="w")
        kit.wrap(ttk.Label(self, text=t("com.intro"), font=font(15))).pack(fill="x", pady=(px(12), px(18)), padx=(0, px(16)))
        ttk.Label(self, text=t("com.server")).pack(anchor="w", pady=(0, px(4)))
        row = ttk.Frame(self)
        row.pack(anchor="w")
        self.address = ttk.Entry(row, width=44, font=font(15))
        self.address.pack(side="left")
        self.address.bind("<Return>", lambda e: self.connect())
        kit.button(row, t("com.connect"), self.connect, "Primary").pack(side="left", padx=px(8))
        self.line = kit.wrap(ttk.Label(self))
        self.line.pack(fill="x", pady=(px(8), 0))
        kit.wrap(ttk.Label(self, text=t("com.run", command=RUN), style="Muted.TLabel")).pack(fill="x", pady=(px(18), 0))
        self.address.focus_set()

    def connect(self) -> None:
        try:
            address = address_of(self.address.get())
        except CommunityError as problem:
            self._problem(problem, self.line)
            return

        def done(_answer) -> None:
            self.store.set("community", address)
            self.app.open("community")
        self._ask(lambda: Client(address).check(), done, self.line)

    def disconnect(self) -> None:
        self._forget()
        self.store.set("community", "")
        self.app.state_of.pop("community", None)
        self.app.open("community")

    # everything that is shared
    def _all(self) -> None:
        head = ttk.Frame(self)
        head.pack(fill="x", padx=(0, px(16)))
        self.account = kit.icon_button(head, "more", t("com.signin"), self._menu, size=22)
        self.account.pack(side="right", padx=(px(4), 0))
        kit.button(head, t("com.share"), lambda: self.signed_in(lambda: ShareDialog(self)), "Primary", "share").pack(side="right")
        ttk.Label(head, text=t("nav.community"), style="Title.TLabel").pack(side="left")
        ttk.Label(head, text=self.name, style="Muted.TLabel").pack(side="left", padx=px(12), pady=(px(9), 0))
        self.query = ttk.Entry(self, font=font(14))
        self.query.insert(0, self.keep.get("query", ""))
        self.query.pack(fill="x", pady=(px(14), 0), padx=(0, px(16)))
        kit.hint(self.query, t("com.search"))
        self.query.bind("<Return>", lambda e: self.search())
        self.line = kit.wrap(ttk.Label(self))
        self.line.pack(fill="x", pady=px(8))
        self.photos: dict[str, str] = {}
        self.tiles = Tiles(self, self.app, lambda key: self.client.photo(self.photos.get(key, "")), self.open,
                           self.keep.setdefault("thumbs", {}))
        self.tiles.pack(fill="both", expand=True)
        self.search()

    def search(self) -> None:
        self.keep["query"] = self.query.text()
        self.page, self.total = 0, 0
        self.tiles.clear()
        self.more()

    def more(self) -> None:
        client, words, page = self.client, self.keep.get("query", ""), self.page + 1

        def got(answer: tuple[list[dict], bool]) -> None:
            rows, more = answer
            self.page = page
            hidden = self.store.get("hidden_people", [])
            rows = [r for r in rows if r["by"] not in hidden]
            self.total += len(rows)
            self.photos.update({r["id"]: r["photo"] for r in rows})
            self.tiles.add([Tile(r["id"], r["name"], r["by"]) for r in rows], self.more if more else None)
            if not self.total and not more:
                self.line.configure(text=t("find.none" if words else "com.none"), foreground=look.P.muted)
        self._ask(lambda: client.recipes(words, page), got, self.line)

    def open(self, key: str) -> None:
        self.app.open("community", recipe=key)

    def _menu(self) -> None:
        rows = []
        if self.name:
            rows.append((t("com.signout"), self.sign_out))
            if self.is_admin:
                rows.append((t("com.reports"), self.show_reports))
        else:
            rows += [(t("com.signin"), lambda: SignInDialog(self)), (t("com.join"), lambda: SignInDialog(self, fresh=True)),
                     (t("com.admin"), lambda: AdminDialog(self))]
        hidden = self.store.get("hidden_people", [])
        if hidden:
            rows.append((t("com.unhide", n=len(hidden)), self.unhide))
        self.menu = kit.popup(self.account, [*rows, None, (t("com.disconnect"), self.disconnect)])

    def unhide(self) -> None:
        self.store.set("hidden_people", [])
        self.app.open("community")

    def signed_in(self, command) -> None:
        """Do something that needs an account, asking for it first when nobody is signed in."""
        if self.name and not self.is_admin:
            command()
        else:
            SignInDialog(self, command)

    def sign_out(self) -> None:
        client = Client(self.client.address, self.client.token)
        self.app.work(self.app, client.sign_out, lambda answer: None, lambda problem: None)
        self._forget()
        self.app.open("community")

    def welcome_back(self, client: Client, name: str, admin: bool = False) -> None:
        self.client = client
        self.store.set_secret("community", client.token)
        self.store.settings.update(community_name=name, community_admin=admin)
        self.store.save()

    def show_reports(self) -> None:
        self._ask(self.client.reports, lambda rows: ReportsDialog(self, rows), self.line)

    # one shared recipe
    def _one(self, key: str) -> None:
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=(0, px(16)))
        kit.button(bar, t("nav.community"), lambda: self.app.open("community"), "Quiet", "back").pack(side="left")
        self.bar = bar
        self.line = kit.wrap(ttk.Label(self))
        self.line.pack(fill="x", pady=(px(8), 0))
        client = self.client

        def job() -> tuple[dict, dict[str, bytes]]:
            row = client.recipe(key)
            names = [row["photo"], *(c["photo"] for c in row["comments"])]
            return row, {name: client.photo(name) for name in names if name}
        self._ask(job, lambda answer: self._show(*answer), self.line)

    def _show(self, row: dict, photos: dict[str, bytes]) -> None:
        try:
            recipe = incoming(row)
        except CommunityError as problem:
            self._problem(problem, self.line)
            return
        self.row, self.recipe, self.pictures = row, recipe, []
        mine = row["by"] == self.name and not self.is_admin
        if mine or self.is_admin:
            kit.icon_button(self.bar, "delete", t("delete"), lambda: self.delete("recipes", row["id"]), size=22).pack(side="right")
        if not mine:
            kit.icon_button(self.bar, "more", t("com.report"), self._recipe_menu, size=22).pack(side="right")
        self.save_button = kit.button(self.bar, t("find.keep"), lambda: self.save(photos.get(row["photo"], b"")), "Primary")
        self.save_button.pack(side="right", padx=px(8))
        scroller = kit.Scroller(self)
        scroller.pack(fill="both", expand=True, pady=(px(4), 0))
        body = scroller.body
        head = ttk.Frame(body)
        head.pack(fill="x")
        picture = self._picture(photos.get(row["photo"], b""), 210)
        if picture:
            ttk.Label(head, image=picture).pack(side="left", padx=(0, px(24)))
        side = ttk.Frame(head)
        side.pack(side="left", fill="both", expand=True)
        kit.wrap(ttk.Label(side, text=recipe.name, font=font(30, "bold"))).pack(fill="x")
        ttk.Label(side, text=f"{row['by']}, {when(row['at'])}", style="Muted.TLabel").pack(anchor="w", pady=(px(4), 0))
        if recipe.description:
            kit.wrap(ttk.Label(side, text=recipe.description, font=font(15))).pack(fill="x", pady=(px(10), 0))
        facts = [t("servings.n", n=recipe.servings), i18n.duration(recipe.minutes) if recipe.minutes else ""]
        ttk.Label(side, text="  ·  ".join(filter(None, facts)), style="Muted.TLabel").pack(anchor="w", pady=(px(10), 0))
        columns = ttk.Frame(body)
        columns.pack(fill="x", pady=(px(20), 0), padx=(0, px(20)))
        columns.columnconfigure(0, weight=2, uniform="c")
        columns.columnconfigure(1, weight=5, uniform="c")
        steps = "\n\n".join(f"{n}.  {step}" for n, step in enumerate(recipe.steps, 1))
        for n, (title, text) in enumerate(((t("ingredients"), recipe.ingredients), (t("directions"), steps))):
            cell = ttk.Frame(columns)
            cell.grid(row=0, column=n, sticky="new", padx=(0, px(24)))
            ttk.Label(cell, text=title, style="Head.TLabel").pack(anchor="w", pady=(0, px(6)))
            kit.wrap(ttk.Label(cell, text=text, font=font(15))).pack(fill="x")
        ttk.Label(body, text=t("com.comments"), style="Head.TLabel").pack(anchor="w", pady=(px(24), px(6)))
        hidden = self.store.get("hidden_people", [])
        comments = [c for c in row["comments"] if c["by"] not in hidden]
        if not comments:
            ttk.Label(body, text=t("com.comments.none"), style="Muted.TLabel").pack(anchor="w")
        for comment in comments:
            self._comment(body, comment, photos)
        kit.button(body, t("com.comment"), lambda: self.signed_in(lambda: CommentDialog(self))).pack(anchor="w", pady=px(12))

    def _picture(self, data: bytes, size: int):
        try:
            made = kit.photo(self, io.BytesIO(data), size) if data else None
        except Exception:  # Pillow raises many kinds for damaged pictures
            made = None
        self.pictures.append(made)
        return made

    def _comment(self, parent, comment: dict, photos: dict[str, bytes]) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(0, px(12)), padx=(0, px(20)))
        head = ttk.Frame(row)
        head.pack(fill="x")
        ttk.Label(head, text=comment["by"], style="Bold.TLabel").pack(side="left")
        ttk.Label(head, text=when(comment["at"]), style="Small.TLabel").pack(side="left", padx=px(8))
        if comment["by"] == self.name or self.is_admin:
            kit.icon_button(head, "delete", t("delete"), lambda: self.delete("comments", comment["id"]), look.P.muted,
                            16).pack(side="left")
        if comment["by"] != self.name:
            kit.icon_button(head, "warning", t("com.report"), lambda: self.report("comments", comment["id"]), look.P.muted,
                            16).pack(side="left")
        kit.wrap(ttk.Label(row, text=comment["text"])).pack(fill="x")
        picture = self._picture(photos.get(comment["photo"], b""), 150)
        if picture:
            ttk.Label(row, image=picture).pack(anchor="w", pady=(px(6), 0))

    def _recipe_menu(self) -> None:
        name = self.row["by"]
        self.menu = kit.popup(self, [(t("com.report"), lambda: self.report("recipes", self.row["id"])),
                                     (t("com.hide", name=name), lambda: self.hide(name))],
                              at=self.winfo_toplevel().winfo_pointerxy())

    def hide(self, name: str) -> None:
        self.store.set("hidden_people", [*self.store.get("hidden_people", []), name])
        self.app.open("community")
        self.app.say(t("com.hidden", name=name), t("undo"), lambda: self.app.page.unhide_last())

    def unhide_last(self) -> None:
        self.store.set("hidden_people", self.store.get("hidden_people", [])[:-1])
        self.app.open("community")

    def save(self, photo: bytes) -> None:
        recipe = share.keep(self.store, incoming(self.row), photo)
        self.save_button.state(["disabled"])
        self.app.say(t("find.kept", name=recipe.name), t("wheel.open"), lambda: self.app.go("recipe", recipe=recipe.id))

    def delete(self, table: str, key: str) -> None:
        def go() -> None:
            client = self.client
            self._ask(lambda: client.delete(table, key), lambda answer: self.app.open(
                "community", **({} if table == "recipes" else {"recipe": self.row["id"]})))
        kit.confirm(self, t("com.delete.ask"), t("delete"), go)

    def report(self, table: str, key: str) -> None:
        def go() -> None:
            def send(reason: str) -> None:
                client = self.client
                self._ask(lambda: client.report(table, key, reason), lambda answer: self.app.say(t("com.reported")))
            self.dialog = kit.ask_name(self, t("com.report"), send, label=t("com.report.why"))
        self.signed_in(go)


class SignInDialog(kit.Dialog):
    def __init__(self, page: CommunityPage, then=None, fresh: bool = False):
        super().__init__(page.app, t("com.signin"))
        self.page, self.then = page, then
        self.kind = kit.segments(self.body, {"enter": t("com.signin"), "join": t("com.join")}, "join" if fresh else "enter",
                                 lambda kind: self.hint.configure(text=t("com.password.hint") if kind == "join" else ""))
        self.kind.pack(anchor="w")
        self.fields = {}
        for key, dots in (("name", ""), ("password", "•")):
            ttk.Label(self.body, text=t(f"com.{key}")).pack(anchor="w", pady=(px(12), px(4)))
            self.fields[key] = ttk.Entry(self.body, width=34, font=font(14), show=dots)
            self.fields[key].pack(fill="x")
            self.fields[key].bind("<Return>", lambda e: self.go())
        self.hint = ttk.Label(self.body, style="Small.TLabel", text=t("com.password.hint") if fresh else "", wraplength=px(320))
        self.hint.pack(anchor="w", pady=(px(4), 0))
        self.line = ttk.Label(self.body, wraplength=px(320))
        self.line.pack(anchor="w", pady=(px(4), 0))
        self.button = self.action(t("com.signin"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.open(self.fields["name"])

    def go(self) -> None:
        name, password = self.fields["name"].get().strip(), self.fields["password"].get()
        if "disabled" in self.button.state():
            return
        client, fresh = Client(self.page.client.address), self.kind.variable.get() == "join"
        self.button.state(["disabled"])
        self.line.configure(text=t("net.wait"), foreground=look.P.muted)

        def done(known: str) -> None:
            self.page.welcome_back(client, known)
            self.destroy()
            if self.then:
                self.then()
            else:
                self.page.app.open("community")

        def failed(problem: Exception) -> None:
            from .app import explain
            self.button.state(["!disabled"])
            self.line.configure(text=explain(problem), foreground=look.P.danger)
        self.page.app.work(self, lambda: client.sign_in(name, password, fresh), done, failed)


class AdminDialog(kit.Dialog):
    """The person who runs the server signs in with the key the server was started with."""

    def __init__(self, page: CommunityPage):
        super().__init__(page.app, t("com.admin"))
        self.page = page
        ttk.Label(self.body, text=t("com.admin")).pack(anchor="w", pady=(0, px(4)))
        self.key = ttk.Entry(self.body, width=40, font=font(14), show="•")
        self.key.pack(fill="x")
        self.key.bind("<Return>", lambda e: self.go())
        self.line = ttk.Label(self.body, wraplength=px(320))
        self.line.pack(anchor="w", pady=(px(6), 0))
        self.action(t("com.signin"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.open(self.key)

    def go(self) -> None:
        client = Client(self.page.client.address, self.key.get().strip())

        def done(_rows) -> None:
            self.page.welcome_back(client, t("com.admin"), True)
            self.destroy()
            self.page.app.open("community")

        def failed(problem: Exception) -> None:
            from .app import explain
            self.line.configure(text=explain(problem), foreground=look.P.danger)
        self.page.app.work(self, client.reports, done, failed)


class ShareDialog(kit.Dialog):
    def __init__(self, page: CommunityPage, recipe=None):
        super().__init__(page.app, t("com.share"))
        self.page, self.store = page, page.store
        self.rows = self.store.search()
        self.names = ttk.Combobox(self.body, state="readonly", width=44, font=font(14), values=[r.name for r in self.rows])
        self.names.pack(fill="x")
        if self.rows:
            self.names.current(self.rows.index(recipe) if recipe in self.rows else 0)
        ttk.Label(self.body, text=t("com.share.what"), style="Muted.TLabel", wraplength=px(420), justify="left").pack(
            anchor="w", pady=(px(12), 0))
        self.line = ttk.Label(self.body, wraplength=px(420))
        self.line.pack(anchor="w", pady=(px(6), 0))
        self.button = self.action(t("share"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        if not self.rows:
            self.button.state(["disabled"])
        self.open(self.names)

    def go(self) -> None:
        recipe, client = self.rows[self.names.current()], self.page.client
        self.button.state(["disabled"])
        self.line.configure(text=t("net.wait"), foreground=look.P.muted)
        file = self.store.photos / recipe.photo if recipe.photo else None

        def done(_key: str) -> None:
            self.destroy()
            self.page.app.open("community")
            self.page.app.say(t("com.shared", name=recipe.name))

        def failed(problem: Exception) -> None:
            self.button.state(["!disabled"])
            self.page._problem(problem, self.line)
        self.page.app.work(self, lambda: client.publish(recipe, shrink(file) if file and file.exists() else b""), done, failed)


class CommentDialog(kit.Dialog):
    def __init__(self, page: CommunityPage):
        super().__init__(page.app, t("com.comment"))
        self.page, self.photo = page, b""
        self.text = kit.text_box(self.body, 5)
        self.text.configure(width=44)
        self.text.frame.pack()
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=(px(8), 0))
        kit.button(row, t("chat.photo"), self.choose, "Quiet", "photo").pack(side="left")
        self.note = ttk.Label(row, style="Muted.TLabel")
        self.note.pack(side="left", padx=px(8))
        self.line = ttk.Label(self.body, wraplength=px(380))
        self.line.pack(anchor="w")
        self.button = self.action(t("chat.send"), self.go, "Primary")
        self.action(t("cancel"), self.destroy, "Quiet")
        self.open(self.text)

    def choose(self) -> None:
        name = filedialog.askopenfilename(parent=self, title=t("chat.photo"),
                                          filetypes=[(t("chat.photo"), "*.jpg *.jpeg *.png *.webp")])
        if name:
            try:
                self.photo = shrink(name)
                self.note.configure(text=t("chat.photo.with", name=name.replace("\\", "/").split("/")[-1]))
            except Exception:  # Pillow raises many kinds for damaged pictures
                self.line.configure(text=t("photo.bad"), foreground=look.P.danger)

    def go(self) -> None:
        text, client, key, photo = self.text.get("1.0", "end").strip(), self.page.client, self.page.row["id"], self.photo
        if not text:
            self.line.configure(text=t("com.no.empty"), foreground=look.P.danger)
            return
        self.button.state(["disabled"])

        def done(_answer) -> None:
            self.destroy()
            self.page.app.open("community", recipe=key)

        def failed(problem: Exception) -> None:
            self.button.state(["!disabled"])
            self.page._problem(problem, self.line)
        self.page.app.work(self, lambda: client.comment(key, text, photo), done, failed)


class ReportsDialog(kit.Dialog):
    def __init__(self, page: CommunityPage, rows: list[dict]):
        super().__init__(page.app, t("com.reports"))
        if not rows:
            ttk.Label(self.body, text=t("com.reports.none"), style="Muted.TLabel").pack(anchor="w")
        else:
            scroller = kit.Scroller(self.body, width=px(520), height=px(380))
            scroller.pack_propagate(False)
            scroller.pack()
            for row in reversed(rows):
                box = tk.Frame(scroller.body, background=look.P.page, pady=px(6))
                box.pack(fill="x")
                kit.wrap(ttk.Label(box, text=f"{row.get('about')}: {row.get('text')}", style="Bold.TLabel")).pack(fill="x")
                kit.wrap(ttk.Label(box, text=f"{row.get('by')}, {when(str(row.get('at')))}: {row.get('reason')}",
                                   style="Muted.TLabel")).pack(fill="x")
        self.action(t("close"), self.destroy, "Primary")
        self.open()
