"""Small building blocks shared by the pages."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageOps, ImageTk

from ..i18n import t
from . import art, look
from .look import font, px

def icon(widget: tk.Misc, name: str, size: int = 20, color: str = "", back: str = "") -> ImageTk.PhotoImage:
    root = widget._root()
    made = root.__dict__.setdefault("icons", {})
    key = (name, px(size), color or look.P.ink, back)
    if key not in made:
        made[key] = ImageTk.PhotoImage(art.icon(*key), master=root)
    return made[key]


def blank(widget: tk.Misc, size: int) -> ImageTk.PhotoImage:
    """An empty picture that keeps the place of one that is still on its way."""
    made = widget._root().__dict__.setdefault("icons", {})
    key = ("blank", px(size), "", look.P.tint)
    if key not in made:
        made[key] = ImageTk.PhotoImage(look.rounded(px(size), px(size), px(8), look.P.tint), master=widget._root())
    return made[key]


def photo(widget: tk.Misc, source, size: int, height: int = 0) -> ImageTk.PhotoImage:
    """A picture from a file, filling a rounded box."""
    with Image.open(source) as image:
        fitted = ImageOps.fit(image.convert("RGBA"), (px(size), px(height or size)), Image.LANCZOS)
    back = Image.new("RGBA", fitted.size, look.P.tint)
    back.alpha_composite(fitted)
    return ImageTk.PhotoImage(art.round_corners(back, px(8)), master=widget)


def button(parent, text: str, command, kind: str = "", picture: str = "", **options) -> ttk.Button:
    """kind: '', Primary, Quiet, Danger or Tint"""
    color = {"Primary": look.P.on_accent, "Danger": look.P.danger}.get(kind, look.P.ink)
    if picture:
        options |= {"image": icon(parent, picture, 18, color), "compound": "left"}
        text = f" {text}"
    return ttk.Button(parent, text=text, command=command, style=f"{kind}.TButton" if kind else "TButton", **options)


def icon_button(parent, name: str, tip: str, command, color: str = "", size: int = 20) -> ttk.Button:
    made = ttk.Button(parent, image=icon(parent, name, size, color), command=command, style="Icon.TButton")
    Tip(made, tip)
    return made


class Tip:
    """The name of an icon button, shown while the pointer rests on it."""

    def __init__(self, widget: tk.Widget, text: str):
        self.widget, self.text, self.window, self.job = widget, text, None, None
        widget.bind("<Enter>", self._wait, add="+")
        for event in ("<Leave>", "<ButtonPress>", "<Destroy>"):
            widget.bind(event, self._hide, add="+")

    def _wait(self, _event) -> None:
        self._hide()  # the pointer may come in twice without leaving in between
        self.job = self.widget.after(500, self._show)

    def _show(self) -> None:
        self.window = tk.Toplevel(self.widget, background=look.P.ink)
        self.window.overrideredirect(True)
        tk.Label(self.window, text=self.text, background=look.P.ink, foreground=look.P.page, font=font(12.5),
                 padx=px(8), pady=px(4)).pack()
        self.window.update_idletasks()
        x = self.widget.winfo_rootx() + (self.widget.winfo_width() - self.window.winfo_reqwidth()) // 2
        x = max(4, min(x, self.widget.winfo_screenwidth() - self.window.winfo_reqwidth() - 4))
        self.window.geometry(f"+{x}+{self.widget.winfo_rooty() + self.widget.winfo_height() + px(4)}")

    def _hide(self, _event=None) -> None:
        if self.job:
            try:
                self.widget.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None
        if self.window:
            self.window.destroy()
            self.window = None


def show_bar(bar: ttk.Scrollbar, canvas: tk.Canvas, first: str, last: str) -> None:
    """Move a scrollbar, and hide it when everything fits."""
    bar.set(first, last)
    if float(first) > 0 or float(last) < 1:
        bar.pack(side="right", fill="y", before=canvas)
    else:
        bar.pack_forget()


class Scroller(ttk.Frame):
    """A frame that scrolls. Put widgets in `.body`."""

    def __init__(self, parent, **options):
        super().__init__(parent, **options)
        self.canvas = tk.Canvas(self, background=look.P.page, highlightthickness=0, borderwidth=0,
                                yscrollincrement=px(4))
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._moved)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = ttk.Frame(self.canvas)
        self._window = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=(0, 0, e.width, e.height)))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._window, width=e.width))

    def _moved(self, first: str, last: str) -> None:
        show_bar(self.bar, self.canvas, first, last)

    def wheel(self, steps: float) -> None:
        if self.canvas.yview() != (0.0, 1.0):
            self.canvas.yview_scroll(int(-steps * 18), "units")


def install_wheel(root: tk.Tk) -> None:
    """Scroll whatever is under the pointer: the nearest parent that has a `wheel` method."""
    def turn(event: tk.Event, steps: float) -> None:
        try:
            widget = root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):  # a combobox list is not known to tkinter
            return
        while widget is not None:
            if isinstance(widget, tk.Text) and widget.yview() != (0.0, 1.0):
                return  # a text field scrolls by itself
            if hasattr(widget, "wheel"):
                widget.wheel(steps)
                return
            widget = widget.master
    per_step = 120 if root.tk.call("tk", "windowingsystem") != "aqua" else 1
    root.bind_all("<MouseWheel>", lambda e: turn(e, e.delta / per_step))
    root.bind_all("<Button-4>", lambda e: turn(e, 1))
    root.bind_all("<Button-5>", lambda e: turn(e, -1))
    root.bind_class("TCombobox", "<MouseWheel>", lambda e: None)  # no accidental changes while scrolling


def steady_buttons(root: tk.Tk) -> None:
    """A press counts when it starts and ends on the same button.

    By default Tk forgets the press as soon as it is told that the pointer left, and on Windows a transparent window
    of another program is enough for that: the click is lost although the pointer never moved."""
    for kind in ("TButton", "TRadiobutton", "TCheckbutton"):
        root.tk.eval(f"""
            bind {kind} <Button-1> {{
                %W instate !disabled {{ ttk::clickToFocus %W; %W state pressed; set ::held %W }}
            }}
            bind {kind} <ButtonRelease-1> {{
                if {{[info exists ::held] && $::held eq "%W"}} {{
                    unset ::held
                    %W state !pressed
                    if {{%x >= 0 && %y >= 0 && %x < [winfo width %W] && %y < [winfo height %W]}} {{
                        %W instate !disabled {{ %W invoke }}
                    }}
                }}
            }}""")


def text_box(parent, height: int, value: str = "") -> tk.Text:
    """A field for several lines; pack or grid its `.frame`."""
    frame = tk.Frame(parent, background=look.P.line, padx=px(1), pady=px(1))
    box = tk.Text(frame, height=height, wrap="word", font=font(14), background=look.P.raised, foreground=look.P.ink,
                  insertbackground=look.P.ink, selectbackground=look.P.accent, selectforeground=look.P.on_accent,
                  relief="flat", borderwidth=0, highlightthickness=0, padx=px(10), pady=px(8), undo=True,
                  spacing3=px(2))
    box.insert("1.0", value)
    box.edit_reset()
    box.pack(fill="both", expand=True)
    box.frame = frame
    box.bind("<FocusIn>", lambda e: frame.configure(background=look.P.accent))
    box.bind("<FocusOut>", lambda e: frame.configure(background=look.P.line))
    box.bind("<Tab>", lambda e: (box.tk_focusNext().focus_set(), "break")[1])
    return box


def hint(field: ttk.Entry, text: str) -> ttk.Entry:
    """Grey words in an empty field. Read the field with `.text()`."""
    field.hinting = False

    def show(_event=None) -> None:
        if not field.get():
            field.insert(0, text)
            field.configure(foreground=look.P.muted)
            field.hinting = True

    def hide(_event=None) -> None:
        if field.hinting:
            field.delete(0, "end")
            field.configure(foreground=look.P.ink)
            field.hinting = False
    field.text = lambda: "" if field.hinting else field.get().strip()
    field.bind("<FocusIn>", hide, add="+")
    field.bind("<FocusOut>", show, add="+")
    show()
    return field


def choice(parent, options: dict[str, str], value: str, command, width: int = 0) -> ttk.Combobox:
    """A drop-down of {key: text}. `command` gets the chosen key."""
    keys, texts = list(options), list(options.values())
    box = ttk.Combobox(parent, values=texts, state="readonly", width=width or max(map(len, texts)))
    box.current(keys.index(value) if value in keys else 0)
    box.key = lambda: keys[box.current()]

    def picked(_event) -> None:
        box.selection_clear()
        command(box.key())
    box.bind("<<ComboboxSelected>>", picked)
    return box


def segments(parent, options: dict[str, str], value: str, command) -> ttk.Frame:
    """A row of pills of which one is chosen."""
    frame = ttk.Frame(parent)
    frame.variable = tk.StringVar(frame, value)
    for key, text in options.items():
        ttk.Radiobutton(frame, text=text, value=key, variable=frame.variable, style="Segment.TRadiobutton",
                        command=lambda: command(frame.variable.get())).pack(side="left", padx=(0, px(4)))
    return frame


class Stars(tk.Canvas):
    """Five stars; with a command they can be clicked or set with the arrow keys."""

    def __init__(self, parent, value: int, command=None, size: int = 20):
        step = px(size + 3)
        super().__init__(parent, width=step * 5, height=px(size), background=look.P.page, highlightthickness=0,
                         cursor="hand2" if command else "", takefocus=bool(command))
        self.value, self.command, self.size, self.step = value, command, size, step
        self.draw(value)
        if command:
            self.bind("<Motion>", lambda e: self.draw(min(5, e.x // step + 1)))
            self.bind("<Leave>", lambda e: self.draw(self.value))
            self.bind("<Button-1>", lambda e: self.pick(min(5, e.x // step + 1)))
            self.bind("<Right>", lambda e: self.pick(min(5, self.value + 1), False))
            self.bind("<Left>", lambda e: self.pick(self.value - 1, False))
            self.bind("<FocusIn>", lambda e: self.create_line(0, px(size) - 1, step * 5, px(size) - 1,
                                                              fill=look.P.accent, tags="focus"))
            self.bind("<FocusOut>", lambda e: self.delete("focus"))

    def draw(self, value: int) -> None:
        self.delete("star")
        for n in range(5):
            name, color = ("star", look.P.star) if n < value else ("star-off", look.P.muted)
            self.create_image(n * self.step, 0, anchor="nw", image=icon(self, name, self.size, color), tags="star")

    def pick(self, value: int, toggle: bool = True) -> None:
        """Clicking the current rating clears it."""
        self.value = 0 if toggle and value == self.value else max(0, value)
        self.draw(self.value)
        self.command(self.value)


class Dialog(tk.Toplevel):
    """A window over the app. Fill `.body`, then call `.open()`."""

    def __init__(self, parent, title: str):
        super().__init__(parent.winfo_toplevel(), background=look.P.page)
        self.withdraw()
        self.title(title)
        self.resizable(False, False)
        self.body = ttk.Frame(self, padding=px(22))
        self.body.pack(fill="both", expand=True)
        self.buttons = ttk.Frame(self, padding=(px(22), 0, px(22), px(20)))
        self.buttons.pack(fill="x")
        self.bind("<Escape>", lambda e: self.destroy())

    def action(self, text: str, command, kind: str = "") -> ttk.Button:
        made = button(self.buttons, text, command, kind)
        made.pack(side="right", padx=(px(8), 0))
        return made

    def open(self, focus: tk.Widget | None = None) -> None:
        root = self.master
        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        x = root.winfo_rootx() + (root.winfo_width() - width) // 2
        y = root.winfo_rooty() + (root.winfo_height() - height) // 3
        x = max(0, min(x, self.winfo_screenwidth() - width))
        y = max(0, min(y, self.winfo_screenheight() - height - px(60)))
        self.geometry(f"+{x}+{y}")
        self.transient(root)
        self.deiconify()
        look.color_title_bar(self)
        try:
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass
        (focus or self).focus_set()


def confirm(parent, text: str, yes: str, command, no: str = "", danger: bool = True) -> Dialog:
    window = Dialog(parent, "Sofra")
    ttk.Label(window.body, text=text, wraplength=px(380), justify="left").pack(anchor="w")

    def go() -> None:
        window.destroy()
        command()
    window.yes = window.action(yes, go, "Danger" if danger else "Primary")
    window.action(no or t("cancel"), window.destroy, "Quiet")
    window.open()
    return window


def ask_name(parent, title: str, command, value: str = "", label: str = "") -> Dialog:
    window = Dialog(parent, title)
    ttk.Label(window.body, text=label or t("name")).pack(anchor="w", pady=(0, px(4)))
    window.entry = ttk.Entry(window.body, width=36, font=font(14))
    window.entry.insert(0, value)
    window.entry.select_range(0, "end")
    window.entry.pack(fill="x")
    window.problem = ttk.Label(window.body, style="Danger.TLabel")

    def go(_event=None) -> None:
        name = window.entry.get().strip()
        if not name:
            window.entry.state(["invalid"])
            window.problem.configure(text=t("name.needed"))
            window.problem.pack(anchor="w", pady=(px(4), 0))
            return
        window.destroy()
        command(name)
    window.go = go
    window.entry.bind("<Return>", go)
    window.action(t("save"), go, "Primary")
    window.action(t("cancel"), window.destroy, "Quiet")
    window.open(window.entry)
    return window


class Toast(tk.Frame):
    """A short message at the bottom that goes away by itself."""

    def __init__(self, parent: tk.Misc, text: str, action: str = "", command=None):
        super().__init__(parent, background=look.P.ink, padx=px(16), pady=px(10))
        tk.Label(self, text=text, background=look.P.ink, foreground=look.P.page, font=font(14),
                 wraplength=px(520), justify="left").pack(side="left")
        if action:
            link = tk.Label(self, text=action, background=look.P.ink, foreground=look.P.star, cursor="hand2",
                            font=font(14, "bold"))
            link.pack(side="left", padx=(px(16), 0))
            link.bind("<Button-1>", lambda e: (self.destroy(), command()))
        self.place(relx=.5, rely=1, y=-px(24), anchor="s")
        self.lift()
        self.timeout = self.after(7000 if action else 4000, self.destroy)

    def destroy(self) -> None:
        self.after_cancel(self.timeout)
        super().destroy()


def popup(widget: tk.Misc, rows: list, event: tk.Event | None = None, at: tuple[int, int] | None = None) -> tk.Menu:
    """rows: (text, command) pairs, or None for a line between groups"""
    menu = tk.Menu(widget, tearoff=False, font=font(14), relief="flat", borderwidth=0, activeborderwidth=px(4))
    for row in rows:
        if row is None:
            menu.add_separator()
        else:
            menu.add_command(label=row[0], command=row[1])
    x, y = at or (event.x_root, event.y_root) if at or event else (widget.winfo_rootx(),
                                                       widget.winfo_rooty() + widget.winfo_height())
    menu.tk_popup(x, y)
    return menu


def wrap(label: ttk.Label, margin: int = 0) -> ttk.Label:
    """Keep the text of a label as wide as the label itself."""
    label.bind("<Configure>", lambda e: label.configure(wraplength=max(px(80), e.width - margin)), add="+")
    return label
