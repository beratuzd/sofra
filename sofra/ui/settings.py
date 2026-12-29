"""Language, appearance, units, and the backup."""
from __future__ import annotations

import tkinter as tk
from datetime import date
from tkinter import filedialog, ttk

from .. import i18n
from ..core import allergy
from ..i18n import t
from . import kit, look
from .look import font, px


class SettingsPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22), px(8), 0))
        self.app, self.store = app, app.store
        ttk.Label(self, text=t("nav.settings"), style="Title.TLabel").pack(anchor="w", pady=(0, px(8)))
        scroller = kit.Scroller(self)
        scroller.pack(fill="both", expand=True)
        self.body = body = scroller.body
        self._section(t("set.language"))
        kit.segments(body, i18n.LANGUAGES, i18n.language, self.language).pack(anchor="w")
        self._section(t("set.theme"))
        kit.segments(body, {k: t(f"theme.{k}") for k in ("light", "dark", "system")}, self.store.get("theme", "system"),
                     self.theme).pack(anchor="w")
        self._section(t("set.units"))
        kit.segments(body, {k: t(f"units.{k}") for k in ("own", "metric", "us")}, self.store.get("units", "own"),
                     lambda value: self.store.set("units", value)).pack(anchor="w")
        self._section(t("allergy.title"))
        for key in ("allergy.hint", "allergy.labels"):
            kit.wrap(ttk.Label(body, text=t(key), style="Muted.TLabel")).pack(fill="x")
        self.allergies = ttk.Frame(body)
        self.allergies.pack(anchor="w", pady=(px(8), 0))
        self._allergies()
        self._section(t("set.data"))
        ttk.Label(body, text=t("set.data.where"), style="Muted.TLabel").pack(anchor="w")
        ttk.Label(body, text=str(self.store.folder)).pack(anchor="w", pady=(px(2), px(10)))
        row = ttk.Frame(body)
        row.pack(anchor="w", pady=(0, px(30)))
        kit.button(row, t("set.backup"), self.backup).pack(side="left")
        kit.button(row, t("set.restore"), self.restore, "Quiet").pack(side="left", padx=px(8))

    def _section(self, text: str) -> None:
        ttk.Label(self.body, text=text, style="Head.TLabel").pack(anchor="w", pady=(px(22), px(8)))

    def _allergies(self) -> None:
        for child in self.allergies.winfo_children():
            child.destroy()
        chosen, own = self.app.allergies
        for n, name in enumerate(allergy.ALLERGENS):
            var = tk.BooleanVar(self, name in chosen)
            ttk.Checkbutton(self.allergies, text="  " + t(f"allergen.{name}"), variable=var,
                            command=lambda a=name, v=var: self.set_allergy(a, v.get())).grid(
                row=n // 3, column=n % 3, sticky="w", padx=(0, px(28)))
        for n, word in enumerate(own):
            row = ttk.Frame(self.allergies)
            row.grid(row=3 + n, column=0, columnspan=3, sticky="w")
            ttk.Label(row, text=word, style="Bold.TLabel").pack(side="left")
            kit.icon_button(row, "close", t("delete"), lambda w=word: self.drop_own(w), look.P.muted, 16).pack(side="left")
        row = ttk.Frame(self.allergies)
        row.grid(row=20, column=0, columnspan=3, sticky="w", pady=(px(8), 0))
        self.own = kit.hint(ttk.Entry(row, width=30, font=font(14)), t("allergy.own"))
        self.own.pack(side="left")
        self.own.bind("<Return>", lambda e: self.add_own())
        kit.button(row, t("add"), self.add_own).pack(side="left", padx=px(8))

    def set_allergy(self, name: str, on: bool) -> None:
        chosen = [a for a in allergy.ALLERGENS if (a in self.app.allergies[0] if a != name else on)]
        self.store.set("allergies", chosen)

    def add_own(self) -> None:
        word, own = self.own.text(), self.app.allergies[1]
        if word and word not in own:
            self.store.set("own_allergies", [*own, word])
            self._allergies()

    def drop_own(self, word: str) -> None:
        self.store.set("own_allergies", [w for w in self.app.allergies[1] if w != word])
        self._allergies()

    def language(self, code: str) -> None:
        self.store.set("language", code)
        i18n.use(code)
        self.app.rebuild()

    def theme(self, mode: str) -> None:
        self.store.set("theme", mode)
        self.app.rebuild()

    def backup(self) -> None:
        name = filedialog.asksaveasfilename(parent=self, title=t("set.backup"), defaultextension=".zip",
                                            initialfile=f"sofra-{date.today()}.zip", filetypes=[("Sofra", "*.zip")])
        if name:
            self.store.backup(name)
            self.app.say(t("saved.as", name=name))

    def restore(self) -> None:
        name = filedialog.askopenfilename(parent=self, title=t("set.restore"), filetypes=[("Sofra", "*.zip")])
        if name:
            kit.confirm(self, t("set.restore.ask"), t("set.restore"), lambda: self._restore(name))

    def _restore(self, name: str) -> None:
        try:
            self.store.restore(name)
        except Exception:  # not a zip, no data inside, or damaged data: all mean the same to the reader
            self.app.say(t("set.restore.bad"))
            return
        i18n.use(self.store.get("language") or i18n.language)
        self.app.state_of.clear()
        self.app.rebuild()
        self.app.say(t("set.restore.done"))
