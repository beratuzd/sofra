"""The window: menu on the left, a page on the right, timers at the bottom."""
from __future__ import annotations

import gc
import queue
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import ImageTk

from .. import i18n
from ..core import budget, net, samples
from ..core.actions import Actions
from ..core.assistant import Session
from ..core.community import CommunityError
from ..core.durations import clock
from ..core.model import Recipe, ShopList
from ..core.store import Store
from ..core.timers import Timers
from ..i18n import t
from . import art, kit, look
from .look import px


TABS = ("recipes", "discover", "plan", "market", "kitchen", "budget", "food", "chat", "community", "settings")


def is_open(widget: tk.Misc) -> bool:
    """Still the same widget: Tk may give a closed one's name to another."""
    try:
        return bool(widget.winfo_exists()) and widget.nametowidget(str(widget)) is widget
    except (tk.TclError, KeyError):
        return False


def explain(problem: Exception) -> str:
    if isinstance(problem, CommunityError):
        return t(problem.key)
    if isinstance(problem, net.NetError):
        return t(f"net.{problem.kind}", status=problem.status)
    return t("error", text=problem)


class App(tk.Tk):
    def __init__(self, folder=None):
        look.crisp_windows()
        super().__init__(className="Sofra")
        self.title("Sofra")
        plate = art.plate(Recipe("mercimek biber limon", id="sofra"), 64, look.LIGHT.plate)
        self.icon = ImageTk.PhotoImage(plate, master=self)
        self.iconphoto(True, self.icon)
        self.store = Store(folder)
        self.timers = Timers()
        self._ticks = 0
        self.state_of: dict[str, dict] = {}  # what each page wants to remember while the app is open
        self.page: ttk.Frame | None = None
        self.where = ("recipes", {})
        self.toast: kit.Toast | None = None
        i18n.use(self.store.get("language") or i18n.computer_language())
        if self.store.is_new:
            samples.fill(self.store, i18n.language)
        if not self.store.lists:
            self.store.put(ShopList(t("shop.first")))
        look.setup(self, self.store.get("theme", "system"))
        width = min(px(1240), self.winfo_screenwidth() - px(40))
        height = min(px(800), self.winfo_screenheight() - px(90))
        left = (self.winfo_screenwidth() - width) // 2  # placed by itself, it may end up partly under the taskbar
        self.geometry(f"{width}x{height}+{left}+{max(0, (self.winfo_screenheight() - height - px(80)) // 2)}")
        self.minsize(min(px(1000), width), min(px(640), height))
        kit.install_wheel(self)
        kit.steady_buttons(self)
        self.protocol("WM_DELETE_WINDOW", self.leave)
        self.actions = Actions(self.store, lambda recipe: self.go("recipe", recipe=recipe.id), self.start_timer,
                               self.current_list, self.names)
        self.session = Session(self.actions)
        self._answers: queue.SimpleQueue = queue.SimpleQueue()
        self._waiting, self._looking = 0, False
        self._build()
        self._tick()
        if self.store.recovered:
            self.say(t("data.recovered"))
        elif not self.store.is_new:
            self._next_backup = self.after(2500, self._backup)

    def _build(self) -> None:
        self.menu = ttk.Frame(self, style="Menu.TFrame", padding=(px(12), px(18)))
        self.menu.pack(side="left", fill="y")
        ttk.Label(self.menu, text="Sofra", style="Brand.TLabel").pack(anchor="w", padx=px(12), pady=(0, px(16)))
        self.nav = tk.StringVar(self)
        for name in TABS[:-1]:
            self._nav_button(name).pack(fill="x", pady=px(1))
        self._nav_button("settings").pack(side="bottom", fill="x")
        ttk.Button(self.menu, text="  " + t("nav.timer"), image=kit.icon(self, "timer", 20, back=look.P.menu),
                   compound="left", style="MenuButton.TButton", command=self.new_timer).pack(side="bottom", fill="x")
        ttk.Frame(self, style="Line.TFrame", width=px(1)).pack(side="left", fill="y")
        self.right = ttk.Frame(self)
        self.right.pack(side="left", fill="both", expand=True)
        self.timer_bar = ttk.Frame(self.right, style="Tint.TFrame", padding=(px(20), px(8)))
        self.stage = ttk.Frame(self.right)
        self.stage.pack(fill="both", expand=True)
        self._timer_rows: dict = {}
        self._show_timers()
        look.color_title_bar(self)
        self.open(self.where[0], **self.where[1])

    def _nav_button(self, name: str) -> ttk.Radiobutton:
        return ttk.Radiobutton(self.menu, text="  " + t(f"nav.{name}"), value=name, variable=self.nav,
                               image=[kit.icon(self, name, 20, back=look.P.menu), "selected",
                                      kit.icon(self, name, 20, look.P.accent, look.P.tint)],
                               compound="left", style="Nav.TRadiobutton", command=lambda: self.go(name))

    def rebuild(self) -> None:
        """After a change of language or theme."""
        for child in self.winfo_children():
            child.destroy()
        look.setup(self, self.store.get("theme", "system"))
        self.page = None
        self._build()

    # moving between pages
    def go(self, name: str, **options) -> None:
        """Open a page, unless the current one has something to finish first."""
        self.nav.set(self.where[0] if self.where[0] in TABS else "recipes")
        guard = getattr(self.page, "may_leave", None)
        if guard:
            guard(lambda: self.open(name, **options))
        else:
            self.open(name, **options)

    def open(self, name: str, **options) -> None:
        from .chat import ChatPage
        from .community import CommunityPage
        from .cooking import CookPage
        from .diary import FoodPage
        from .discover import DiscoverPage
        from .editor import EditPage
        from .kitchen import KitchenPage
        from .market import MarketPage
        from .money import BudgetPage
        from .plan import PlanPage
        from .recipe import RecipePage
        from .recipes import RecipesPage
        from .settings import SettingsPage
        kinds = {"recipes": RecipesPage, "recipe": RecipePage, "edit": EditPage, "cook": CookPage,
                 "plan": PlanPage, "market": MarketPage, "kitchen": KitchenPage, "budget": BudgetPage,
                 "food": FoodPage, "discover": DiscoverPage, "chat": ChatPage,
                 "community": CommunityPage, "settings": SettingsPage}
        if self.page:
            self.page.destroy()
        self.where = (name, options)
        self.nav.set(name if name in TABS else "recipes")
        self.page = kinds[name](self.stage, self, **options)
        self.page.pack(fill="both", expand=True)
        if self.toast and self.toast.winfo_exists():
            self.toast.destroy()  # it was about the page before

    def leave(self) -> None:
        guard = getattr(self.page, "may_leave", None)
        if guard:
            guard(self.destroy)
        else:
            self.destroy()

    def remember(self, page: str) -> dict:
        return self.state_of.setdefault(page, {})

    def say(self, text: str, action: str = "", command=None) -> None:
        if self.toast and self.toast.winfo_exists():
            self.toast.destroy()
        self.toast = kit.Toast(self.stage, text, action, command)

    def report_callback_exception(self, kind, value, trace) -> None:
        sys.__excepthook__(kind, value, trace)
        try:
            self.say(t("error", text=value))
        except tk.TclError:
            messagebox.showerror("Sofra", str(value))

    def _backup(self) -> None:
        try:
            self.store.daily_backup()
        except OSError:
            self.say(t("set.auto.failed"), t("nav.settings"), lambda: self.go("settings"))

    # slow work, such as the internet, happens in another thread
    def work(self, owner: tk.Misc, job, done, failed=None) -> None:
        """Run `job()` aside, then `done(result)` or `failed(problem)` here, unless `owner` was closed meanwhile."""
        def run() -> None:
            try:
                answer = (owner, done, job())
            except Exception as problem:
                answer = (owner, failed or self.report, problem)
            self._answers.put(answer)
        self._waiting += 1
        threading.Thread(target=run, daemon=True).start()
        if not self._looking:
            self._looking = True
            self._next_look = self.after(40, self._collect)

    def _collect(self) -> None:
        try:
            while not self._answers.empty():
                owner, command, value = self._answers.get()
                self._waiting -= 1
                if is_open(owner):
                    command(value)
        finally:
            self._looking = self._waiting > 0
            if self._looking:
                self._next_look = self.after(40, self._collect)

    def report(self, problem: Exception) -> None:
        self.say(explain(problem))

    # what the pages share
    def current_list(self) -> ShopList:
        chosen = self.store.lists.get(self.store.get("list", ""))
        return chosen or next(iter(self.store.lists.values()))

    def charge(self, shop: ShopList) -> None:
        """Call after every change to a list: keeps the budget in step and saves."""
        budget.charge(self.store, shop)
        self.store.save()

    @property
    def allergies(self) -> tuple[list[str], list[str]]:
        return self.store.get("allergies", []), self.store.get("own_allergies", [])

    def names(self) -> dict:
        """How amounts are written in the current language."""
        return {"unit_name": i18n.unit_name, "comma": i18n.comma()}

    def plan_recipe(self, recipe: Recipe) -> None:
        from .plan import MealDialog
        MealDialog(self, recipe=recipe)

    # timers
    def new_timer(self) -> None:
        window = kit.Dialog(self, t("timer.new"))
        fields = {}
        for row, (key, value) in enumerate((("name", t("nav.timer")), ("timer.minutes", "10"))):
            ttk.Label(window.body, text=t(key)).grid(row=row * 2, column=0, sticky="w",
                                                     pady=(px(12) if row else 0, px(4)))
            fields[key] = ttk.Entry(window.body, width=30, font=look.font(14))
            fields[key].insert(0, value)
            fields[key].grid(row=row * 2 + 1, column=0, sticky="ew")
        problem = ttk.Label(window.body, style="Danger.TLabel")

        def go(_event=None) -> None:
            try:
                minutes = float(fields["timer.minutes"].get().replace(",", "."))
            except ValueError:
                minutes = 0
            if not 0 < minutes <= 1440:
                fields["timer.minutes"].state(["invalid"])
                problem.configure(text=t("timer.bad"))
                problem.grid(row=4, column=0, sticky="w", pady=(px(4), 0))
                return
            self.start_timer(fields["name"].get().strip() or t("nav.timer"), minutes * 60)
            window.destroy()
        window.bind("<Return>", go)
        window.fields, window.go = fields, go
        window.action(t("timer.start"), go, "Primary")
        window.action(t("cancel"), window.destroy, "Quiet")
        fields["timer.minutes"].select_range(0, "end")
        window.open(fields["timer.minutes"])
        self.timer_dialog = window

    def start_timer(self, name: str, seconds: float) -> None:
        self.timers.start(name, seconds)
        self._show_timers()

    def _show_timers(self) -> None:
        for child in self.timer_bar.winfo_children():
            child.destroy()
        self._timer_rows = {}
        if not self.timers.all:
            self.timer_bar.pack_forget()
            return
        self.timer_bar.pack(side="bottom", fill="x", before=self.stage)
        for n, timer in enumerate(self.timers.all):
            row = ttk.Frame(self.timer_bar, style="Tint.TFrame")
            row.grid(row=n // 2, column=n % 2, sticky="w", padx=(0, px(28)), pady=px(2))
            time = ttk.Label(row, style="Tint.TLabel", font=look.font(19, "bold"), width=7)
            time.pack(side="left")
            ttk.Label(row, text=timer.name if len(timer.name) < 30 else timer.name[:28] + "…",
                      style="Tint.TLabel").pack(side="left", padx=(0, px(8)))

            def act(what, timer=timer) -> None:
                what(timer)
                self._show_timers()
            kit.button(row, t("timer.resume" if timer.ends is None else "timer.pause"),
                       lambda a=act: a(self.timers.toggle), "Tint").pack(side="left")
            kit.button(row, t("timer.more"), lambda a=act: a(self.timers.extend), "Tint").pack(side="left")
            kit.button(row, t("close"), lambda a=act: a(self.timers.remove), "Tint").pack(side="left")
            self._timer_rows[timer.id] = time
        self._paint_timers()

    def _paint_timers(self) -> None:
        for timer in self.timers.all:
            label = self._timer_rows.get(timer.id)
            if label:
                left = self.timers.left(timer)
                label.configure(text=clock(left + .9 if left else 0),
                                foreground=look.P.danger if left <= 0 else look.P.accent)

    def _tick(self) -> None:
        for timer in self.timers.ringing():
            self.bell()
            for n in range(1, 4):
                self.after(n * 700, self.bell)
            self.say(t("timer.over", name=timer.name))
            if self.state() == "iconic":
                self.deiconify()
            self.lift()
        self._paint_timers()
        self._ticks += 1
        if not gc.isenabled() and self._ticks % 80 == 0:
            gc.collect()
        self._next_tick = self.after(250, self._tick)

    def destroy(self) -> None:
        for name in ("_next_tick", "_next_look", "_next_backup"):
            if hasattr(self, name):
                self.after_cancel(getattr(self, name))
        super().destroy()


def main() -> None:
    gc.disable()  # else it may run in a helper thread, and Tk's things must be thrown away in this one; see _tick
    App().mainloop()
