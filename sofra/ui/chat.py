"""The assistant's conversation. Known commands work without the internet; the rest goes to the chosen AI service."""
from __future__ import annotations

import io
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from PIL import Image, ImageOps

from ..core import assistant, commands
from ..core.assistant import AIError, Entry
from ..i18n import t
from . import kit, look
from .look import font, px


def shrink(source) -> bytes:
    """A photo small enough to send; places and other hidden details are left behind."""
    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((1400, 1400))
        data = io.BytesIO()
        image.save(data, "JPEG", quality=85)
        return data.getvalue()


class ChatPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(px(24), px(22), px(8), px(18)))
        self.app, self.session, self.keep = app, app.session, app.remember("chat")
        self.job = None
        self.has_ai = assistant.is_ready(app.store)
        head = ttk.Frame(self)
        head.pack(fill="x", padx=(0, px(16)))
        kit.button(head, t("chat.new"), self.start_over, "Quiet", "plus").pack(side="right")
        ttk.Label(head, text=t("nav.chat"), style="Title.TLabel").pack(side="left")
        foot = ttk.Frame(self)
        foot.pack(side="bottom", fill="x", padx=(0, px(16)), pady=(px(10), 0))
        self.with_photo = ttk.Frame(foot)
        self.with_photo.pack(fill="x")
        row = ttk.Frame(foot)
        row.pack(fill="x")
        self.entry = ttk.Entry(row, font=font(15), width=10)
        self.send_button = kit.button(row, t("chat.send"), self.send, "Primary")
        self.send_button.pack(side="right", padx=(px(8), 0))
        if self.has_ai:
            kit.icon_button(row, "photo", t("chat.photo"), self.choose_photo, size=22).pack(side="right", padx=(px(4), 0))
        self.entry.pack(side="left", fill="x", expand=True)
        kit.hint(self.entry, t("chat.hint.ai" if self.has_ai else "chat.hint"))
        self.entry.bind("<Return>", lambda e: self.send())
        self.scroller = kit.Scroller(self)
        self.scroller.pack(fill="both", expand=True, pady=(px(12), 0))
        self._show_photo()
        self.draw()
        self.entry.focus_set()

    def start_over(self) -> None:
        self.session.reset()
        self.draw()

    # the conversation
    def draw(self) -> None:
        body = self.scroller.body
        for child in body.winfo_children():
            child.destroy()
        if not self.session.log:
            kit.wrap(ttk.Label(body, text=t("chat.examples"), font=font(15))).pack(fill="x")
            if not self.has_ai:
                kit.wrap(ttk.Label(body, text=t("chat.setup"), style="Muted.TLabel")).pack(fill="x", pady=(px(18), px(6)))
                kit.button(body, t("nav.settings"), lambda: self.app.go("settings")).pack(anchor="w")
        for entry in self.session.log:
            self._bubble(body, entry)
        if self.session.busy:
            ttk.Label(body, text=t("chat.thinking"), style="Muted.TLabel").pack(anchor="w", pady=px(8))
        self.send_button.state(["disabled" if self.session.busy else "!disabled"])
        if not self.job:
            self.job = self.after(20, self._to_end)

    def _to_end(self) -> None:
        self.job = None
        self.scroller.canvas.yview_moveto(1)

    def destroy(self) -> None:
        if self.job:
            self.after_cancel(self.job)
        super().destroy()

    def _bubble(self, parent, entry: Entry) -> None:
        mine = entry.who == "user"
        row = ttk.Frame(parent)
        row.pack(fill="x", padx=(0, px(16)), pady=px(5))
        back = look.P.tint if mine else look.P.page
        box = tk.Frame(row, background=back, padx=px(14) if mine else 0, pady=px(8) if mine else 0)
        box.pack(side="right" if mine else "left")
        text = tk.Text(box, wrap="word", font=font(15), background=back, relief="flat", borderwidth=0, highlightthickness=0,
                       foreground=look.P.danger if entry.who == "problem" else look.P.ink, cursor="xterm",
                       selectbackground=look.P.accent, selectforeground=look.P.on_accent, padx=0, pady=0)
        longest = max(map(len, entry.text.splitlines() or [""]))
        text.configure(width=max(4, min(62, longest + 1)))
        text.insert("1.0", entry.text)
        text.configure(state="disabled")

        def fit(_event=None) -> None:
            lines = text.count("1.0", "end", "update", "displaylines")
            text.configure(height=max(1, lines[0] if isinstance(lines, tuple) else lines or 1))
        text.bind("<Configure>", fit)
        text.configure(height=entry.text.count("\n") + 1)
        text.pack(anchor="w")
        links = tk.Frame(box, background=back)
        for n, recipe in enumerate(r for r in entry.recipes if r.id in self.app.store.recipes):
            kit.button(links, recipe.name, lambda r=recipe: self.app.go("recipe", recipe=r.id), "", "recipes").grid(
                row=n // 2, column=n % 2, sticky="w", padx=(0, px(8)), pady=(px(6), 0))
        links.pack(anchor="w")

    # asking
    def choose_photo(self) -> None:
        name = filedialog.askopenfilename(parent=self, title=t("chat.photo"),
                                          filetypes=[(t("chat.photo"), "*.jpg *.jpeg *.png *.webp")])
        if name:
            self.use_photo(name)

    def use_photo(self, name: str) -> None:
        try:
            self.keep["photo"] = (Path(name).name, shrink(name))
        except Exception:  # Pillow raises many kinds for damaged pictures
            self.app.say(t("photo.bad"))
        self._show_photo()

    def _show_photo(self) -> None:
        for child in self.with_photo.winfo_children():
            child.destroy()
        self.with_photo.configure(height=1)
        if self.keep.get("photo"):
            ttk.Label(self.with_photo, text=t("chat.photo.with", name=self.keep["photo"][0])).pack(side="left")
            kit.icon_button(self.with_photo, "close", t("delete"), lambda: (self.keep.pop("photo"), self._show_photo()),
                            look.P.muted, 16).pack(side="left")

    def send(self) -> None:
        text, photo = self.entry.text(), self.keep.get("photo")
        if self.session.busy or not text and not photo:
            return
        text = text or t("chat.photo.ask")
        self.entry.delete(0, "end")
        self.keep.pop("photo", None)
        self._show_photo()
        log = self.session.log
        log.append(Entry("user", text + (f"\n({photo[0]})" if photo else "")))
        result = None if photo else commands.run(text, self.app.actions)
        if result:
            log.append(Entry("sofra", result.text, result.recipes))
        elif not self.has_ai:
            log.append(Entry("sofra", t("chat.unknown") + "\n\n" + t("chat.examples")))
        else:
            try:
                self.session.begin(text, [photo[1]] if photo else [])
                ask(self.app)
            except AIError as problem:
                self.session.fail(problem)
        if self.winfo_exists():  # a command may have opened another page
            self.draw()


def ask(app) -> None:
    """Belongs to the app, not the page: an answer may arrive while the user is somewhere else."""
    session = app.session
    chat, facts = session.chat, session.facts()

    def redraw() -> None:
        if app.where[0] == "chat":
            app.page.draw()

    def got(reply) -> None:
        if session.chat is chat:  # otherwise the conversation was started over
            if session.take(reply):
                ask(app)
            redraw()

    def failed(problem: Exception) -> None:
        if session.chat is chat:
            session.fail(problem if isinstance(problem, AIError) else AIError("ai.answer", str(problem)[:200]))
            redraw()
    app.work(app, lambda: chat.request(facts), got, failed)
