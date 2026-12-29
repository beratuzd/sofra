"""Language, appearance, units, and the backup."""
from __future__ import annotations

from datetime import date
from tkinter import filedialog, ttk

from .. import i18n
from ..i18n import t
from . import kit
from .look import px


class SettingsPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22)))
        self.app, self.store = app, app.store
        ttk.Label(self, text=t("nav.settings"), style="Title.TLabel").pack(anchor="w", pady=(0, px(8)))
        self._section(t("set.language"))
        kit.segments(self, i18n.LANGUAGES, i18n.language, self.language).pack(anchor="w")
        self._section(t("set.theme"))
        kit.segments(self, {k: t(f"theme.{k}") for k in ("light", "dark", "system")}, self.store.get("theme", "system"),
                     self.theme).pack(anchor="w")
        self._section(t("set.units"))
        kit.segments(self, {k: t(f"units.{k}") for k in ("own", "metric", "us")}, self.store.get("units", "own"),
                     lambda value: self.store.set("units", value)).pack(anchor="w")
        self._section(t("set.data"))
        ttk.Label(self, text=t("set.data.where"), style="Muted.TLabel").pack(anchor="w")
        ttk.Label(self, text=str(self.store.folder)).pack(anchor="w", pady=(px(2), px(10)))
        row = ttk.Frame(self)
        row.pack(anchor="w")
        kit.button(row, t("set.backup"), self.backup).pack(side="left")
        kit.button(row, t("set.restore"), self.restore, "Quiet").pack(side="left", padx=px(8))

    def _section(self, text: str) -> None:
        ttk.Label(self, text=text, style="Head.TLabel").pack(anchor="w", pady=(px(22), px(8)))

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
