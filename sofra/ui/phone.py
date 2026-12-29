"""The shopping list for a phone, as a code to scan."""
from __future__ import annotations

import io
from tkinter import ttk

from PIL import Image, ImageTk

from .. import i18n
from ..core.phonelink import ListServer
from ..i18n import t
from . import kit
from .look import font, px

ROOM = 1200  # bytes; denser codes are hard to scan from a screen


class PhoneDialog(kit.Dialog):
    def __init__(self, page):
        super().__init__(page.app, t("phone.title"))
        self.page, self.server, self.job = page, None, None
        kit.segments(self.body, {k: t(f"phone.{k}") for k in ("text", "live")}, "text", self.show).pack(anchor="w")
        self.picture = ttk.Label(self.body, anchor="center")
        self.picture.pack(pady=px(14))
        self.note = ttk.Label(self.body, wraplength=px(400), justify="left")
        self.note.pack(anchor="w")
        self.link = ttk.Entry(self.body, font=font(13), width=48, state="readonly")
        self.action(t("close"), self.destroy, "Primary")
        self.show("text")
        self.open()

    def show(self, kind: str) -> None:
        self._stop()
        self.link.pack_forget()
        if kind == "text":
            left = any(not i.done for i in self.page.shop.items)
            text = self.page.as_text()
            fits = len(text.encode()) <= ROOM
            self.note.configure(text=t("phone.text.hint" if left and fits else "phone.long" if left else "phone.empty"))
            self._code(text if left and fits else "")
            return
        self.server = ListServer(i18n.language)
        self._follow()
        self.note.configure(text=t("phone.live.hint") + "\n" + t("phone.firewall"))
        self._code(self.server.link)
        self.link.configure(state="normal")
        self.link.delete(0, "end")
        self.link.insert(0, self.server.link)
        self.link.configure(state="readonly")
        self.link.pack(fill="x", pady=(px(10), 0))

    def _code(self, text: str) -> None:
        self.image = None
        if text:
            import segno
            data = io.BytesIO()
            segno.make(text, error="l", micro=False).save(data, kind="png", scale=1, border=4)
            with Image.open(data) as small:
                size = px(300) // small.width * small.width or small.width
                self.image = ImageTk.PhotoImage(small.convert("RGB").resize((size, size), Image.NEAREST), master=self)
        self.picture.configure(image=self.image or "")

    def _follow(self) -> None:
        """Take over what was tapped on the phone, and give it the list as it is now."""
        shop, changed = self.page.shop, False
        while not self.server.ticks.empty():
            key = self.server.ticks.get()
            for item in shop.items:
                if item.id == key:
                    item.done, changed = not item.done, True
        if changed:
            self.page.store.save()
            self.page.refresh()
        self.server.show(shop.name, self.page.groups())
        self.job = self.after(300, self._follow)

    def _stop(self) -> None:
        if self.job:
            self.after_cancel(self.job)
            self.job = None
        if self.server:
            self.server.close()
            self.server = None

    def destroy(self) -> None:
        self._stop()
        super().destroy()


def open_dialog(page) -> None:
    try:
        import segno  # noqa: only to know whether it is there
    except ImportError:
        page.app.say(t("share.library", command="pip install segno"))
        return
    PhoneDialog(page)
