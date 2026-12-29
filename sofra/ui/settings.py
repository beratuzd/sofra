"""Language, appearance, units, and the backup."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from datetime import date
from tkinter import filedialog, ttk

from .. import i18n
from ..core import allergy
from ..core.assistant import CLAUDE_MODELS, SERVICES, AIError, models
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
        self._section(t("set.ai"))
        kit.wrap(ttk.Label(body, text=t("set.ai.hint"), style="Muted.TLabel")).pack(fill="x", pady=(0, px(8)))
        kit.segments(body, {"": t("set.ai.off"), **{k: v[0] or t("set.ai.custom") for k, v in SERVICES.items()}},
                     self.store.get("ai_service", ""), self.service).pack(anchor="w")
        self.ai = ttk.Frame(body)
        self.ai.pack(anchor="w")
        self._ai()
        self._section(t("set.data"))
        ttk.Label(body, text=t("set.data.where"), style="Muted.TLabel").pack(anchor="w")
        ttk.Label(body, text=str(self.store.folder)).pack(anchor="w", pady=(px(2), px(10)))
        row = ttk.Frame(body)
        row.pack(anchor="w", pady=(0, px(8)))
        kit.button(row, t("set.backup"), self.backup).pack(side="left")
        kit.button(row, t("set.restore"), self.restore, "Quiet").pack(side="left", padx=px(8))
        self.auto = tk.BooleanVar(self, self.store.get("auto_backup", True))
        ttk.Checkbutton(body, text="  " + t("set.auto"), variable=self.auto,
                        command=lambda: self.store.set("auto_backup", self.auto.get())).pack(anchor="w")
        row = ttk.Frame(body)
        row.pack(anchor="w", pady=(0, px(30)))
        ttk.Label(row, text=t("set.auto.where") + ":", style="Muted.TLabel").pack(side="left")
        self.where = ttk.Label(row, text=str(self.store.backup_folder))
        self.where.pack(side="left", padx=px(6))
        kit.button(row, t("set.auto.change"), self.choose_folder, "Quiet").pack(side="left")

    def _section(self, text: str) -> None:
        ttk.Label(self.body, text=text, style="Head.TLabel").pack(anchor="w", pady=(px(22), px(8)))

    def choose_folder(self) -> None:
        name = filedialog.askdirectory(parent=self, title=t("set.auto.where"), initialdir=str(self.store.backup_folder.parent))
        if name:
            self.store.set("backup_folder", name)
            self.where.configure(text=name)

    # the AI service
    def service(self, name: str) -> None:
        self._keep_key()
        self.store.set("ai_service", name)
        self.app.session.reset()
        self._ai()

    def _ai(self) -> None:
        for child in self.ai.winfo_children():
            child.destroy()
        self.key = self.address = None
        name = self.store.get("ai_service", "")
        if not name:
            return
        if name == "custom":
            ttk.Label(self.ai, text=t("set.ai.address")).pack(anchor="w", pady=(px(10), px(4)))
            self.address = ttk.Entry(self.ai, width=52, font=font(14))
            self.address.insert(0, self.store.get("ai_address", ""))
            self.address.pack(anchor="w")
            self.address.bind("<FocusOut>", lambda e: self._keep_key())
        ttk.Label(self.ai, text=t("set.ai.key")).pack(anchor="w", pady=(px(10), px(4)))
        row = ttk.Frame(self.ai)
        row.pack(anchor="w")
        self.key = ttk.Entry(row, width=44, font=font(14), show="•")
        self.key.insert(0, self.store.secret(f"ai_{name}"))
        self.key.pack(side="left")
        self.key.bind("<FocusOut>", lambda e: self._keep_key())
        if SERVICES[name][2]:
            kit.button(row, t("set.ai.key.get"), lambda: webbrowser.open(SERVICES[name][2]), "Quiet").pack(
                side="left", padx=px(8))
        ttk.Label(self.ai, text=t("set.ai.key.hint"), style="Small.TLabel").pack(anchor="w", pady=(px(3), 0))
        ttk.Label(self.ai, text=t("set.ai.model")).pack(anchor="w", pady=(px(10), px(4)))
        row = ttk.Frame(self.ai)
        row.pack(anchor="w")
        chosen = self.store.get("ai_models", {}).get(name, "")
        self.model = ttk.Combobox(row, width=38, font=font(14), values=CLAUDE_MODELS if name == "claude" else [])
        self.model.set(chosen or (CLAUDE_MODELS[0] if name == "claude" else ""))
        self.model.pack(side="left")
        for event in ("<<ComboboxSelected>>", "<FocusOut>"):
            self.model.bind(event, lambda e: self._keep_key())
        if name != "claude":
            kit.button(row, t("set.ai.models"), self.find_models).pack(side="left", padx=px(8))
        self.ai_note = ttk.Label(self.ai, style="Danger.TLabel", wraplength=px(560))
        self.ai_note.pack(anchor="w", pady=(px(4), 0))

    def _keep_key(self) -> None:
        name = self.store.get("ai_service", "")
        if not name or not self.key or not self.key.winfo_exists():
            return
        before = (self.store.secret(f"ai_{name}"), self.store.get("ai_models", {}).get(name, ""),
                  self.store.get("ai_address", ""))
        now = (self.key.get().strip(), self.model.get().strip(),
               self.address.get().strip() if self.address else before[2])
        if now != before:
            self.store.set_secret(f"ai_{name}", now[0])
            self.store.settings["ai_models"] = {**self.store.get("ai_models", {}), name: now[1]}
            self.store.set("ai_address", now[2])
            self.app.session.reset()

    def may_leave(self, go) -> None:
        self._keep_key()
        go()

    def find_models(self) -> None:
        self._keep_key()
        name = self.store.get("ai_service", "")
        base, key = self.store.get("ai_address", "") if name == "custom" else SERVICES[name][1], self.store.secret(f"ai_{name}")
        self.ai_note.configure(text=t("net.wait"), foreground=look.P.muted)
        box = self.model

        def got(names: list[str]) -> None:
            self.ai_note.configure(text="")
            box.configure(values=names)
            if names and box.get() not in names:
                box.event_generate("<Button-1>", x=box.winfo_width() - px(10), y=px(10))

        def failed(problem: Exception) -> None:
            text = t(problem.key) + (f" ({problem.detail})" if problem.detail else "") if isinstance(problem, AIError) \
                else str(problem)
            self.ai_note.configure(text=text, foreground=look.P.danger)
        self.app.work(box, lambda: models(base, key), got, failed)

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
