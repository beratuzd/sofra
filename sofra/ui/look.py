"""Colors, fonts and widget styles for the light and the dark theme."""
from __future__ import annotations

import subprocess
import sys
import tkinter as tk
from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk


@dataclass(frozen=True)
class Palette:
    page: str  # behind everything
    menu: str  # the menu on the left
    raised: str  # fields, cards
    hover: str
    line: str
    ink: str
    muted: str
    accent: str
    on_accent: str
    accent_hover: str
    tint: str  # a quiet wash of the accent
    danger: str
    star: str
    plate: str
    breakfast: str
    lunch: str
    dinner: str
    snack: str


LIGHT = Palette(page="#FFFFFF", menu="#F5F3F7", raised="#FFFFFF", hover="#EEEAF2", line="#DDD7E3", ink="#231A2B",
                muted="#6E6478", accent="#6A2C75", on_accent="#FFFFFF", accent_hover="#54205D", tint="#F1E7F3",
                danger="#B3261E", star="#D98E04", plate="#FBFAFC", breakfast="#9A6700", lunch="#2F7A4B",
                dinner="#6A2C75", snack="#B14A2E")
DARK = Palette(page="#1A161E", menu="#141117", raised="#231E29", hover="#2E2836", line="#3D3547", ink="#F2EEF5",
               muted="#A89EB4", accent="#D59BE3", on_accent="#241029", accent_hover="#E4B5EF", tint="#35263B",
               danger="#FF9A8F", star="#F2B53B", plate="#E9E4EC", breakfast="#F0C05A", lunch="#7CCB97",
               dinner="#D59BE3", snack="#F29B7F")

P = LIGHT
_factor = 1.0
_family = "TkDefaultFont"
_images: dict = {}


def px(size: float) -> int:
    """Pixels at 100% display scaling, turned into pixels on this display."""
    return max(1, round(size * _factor))


def font(size: float = 14, weight: str = "normal", strike: bool = False) -> tuple:
    return (_family, -px(size), weight, "overstrike") if strike else (_family, -px(size), weight)


def is_dark() -> bool:
    return P is DARK


def crisp_windows() -> None:
    """Ask Windows not to blur the window on scaled displays. Must run before Tk starts."""
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Sofra")  # own icon in the taskbar
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def computer_is_dark() -> bool:
    try:
        if sys.platform == "win32":
            import winreg
            path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            result = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True,
                                    text=True, timeout=2)
            return "Dark" in result.stdout
    except (OSError, subprocess.SubprocessError):
        pass
    return False


def color_title_bar(window: tk.Misc) -> None:
    """Windows draws a white title bar over a dark window unless told otherwise."""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        window.update_idletasks()
        handle = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(is_dark())
        ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, 20, ctypes.byref(value), ctypes.sizeof(value))
    except (AttributeError, OSError, tk.TclError):
        pass


def rounded(width: int, height: int, radius: int, fill: str, line: str = "", stroke: int = 1) -> Image.Image:
    """A smooth rounded rectangle on a transparent background."""
    k = 4
    image = Image.new("RGBA", (width * k, height * k), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    box = (0, 0, width * k - 1, height * k - 1)
    if line:
        draw.rounded_rectangle(box, radius * k, fill=line)
        s = stroke * k
        draw.rounded_rectangle((s, s, box[2] - s, box[3] - s), max(0, radius * k - s), fill=fill)
    else:
        draw.rounded_rectangle(box, radius * k, fill=fill)
    return image.resize((width, height), Image.LANCZOS)


def setup(root: tk.Tk, mode: str) -> None:
    """Switch every style to the light or the dark theme."""
    global P, _factor, _family
    P = DARK if mode == "dark" or (mode == "system" and computer_is_dark()) else LIGHT
    _factor = max(1.0, root.winfo_fpixels("1i") / 96)
    families = set(tkfont.families(root))
    _family = next((f for f in ("Segoe UI", "Inter", "Helvetica Neue", "Noto Sans", "DejaVu Sans") if f in families),
                   tkfont.nametofont("TkDefaultFont").actual("family"))
    root.configure(background=P.page)
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(name).configure(family=_family, size=-px(14))
    for option, value in {"*Menu.background": P.raised, "*Menu.foreground": P.ink, "*Menu.activeBackground": P.tint,
                          "*Menu.activeForeground": P.ink, "*Menu.relief": "flat", "*Menu.borderWidth": 1,
                          "*Menu.activeBorderWidth": 0,
                          "*TCombobox*Listbox.background": P.raised, "*TCombobox*Listbox.foreground": P.ink,
                          "*TCombobox*Listbox.selectBackground": P.tint, "*TCombobox*Listbox.selectForeground": P.ink,
                          "*TCombobox*Listbox.font": "TkDefaultFont", "*TCombobox*Listbox.borderWidth": 0}.items():
        root.option_add(option, value)
    name = "sofra-dark" if is_dark() else "sofra-light"
    style = ttk.Style(root)
    if name not in style.theme_names():
        style.theme_create(name, parent="clam")
        style.theme_use(name)
        _styles(root, style, name)
    else:
        style.theme_use(name)


def _styles(root: tk.Tk, style: ttk.Style, theme: str) -> None:
    size, radius, edge = px(28), px(8), px(10)

    def picture(key: str, back: str, fill: str, line: str = "", stroke: int = 1) -> ImageTk.PhotoImage:
        whole = Image.new("RGBA", (size, size), back)  # the corners show what is behind the widget
        whole.alpha_composite(rounded(size, size, radius, fill, line, px(stroke)))
        _images[theme, key] = ImageTk.PhotoImage(whole.convert("RGB"), master=root)  # Tk forgets images nobody holds
        return _images[theme, key]

    def shape(element: str, back: str, normal: tuple, **states: tuple) -> None:
        """An element that stretches: its corners keep their size."""
        first = picture(element, back, *normal)
        rest = [(state, picture(f"{element}.{state}", back, *look)) for state, look in states.items()]
        style.element_create(element, "image", first, *rest, border=edge, padding=0, sticky="nsew")

    style.configure(".", background=P.page, foreground=P.ink, font="TkDefaultFont", borderwidth=0, focuscolor=P.accent,
                    troughcolor=P.page, selectbackground=P.accent, selectforeground=P.on_accent, insertcolor=P.ink)
    style.map(".", foreground=[("disabled", P.muted)])
    style.configure("Menu.TFrame", background=P.menu)
    style.configure("Line.TFrame", background=P.line)
    style.configure("Tint.TFrame", background=P.tint)
    for kind, look in {"TLabel": {}, "Muted.TLabel": {"foreground": P.muted},
                       "Small.TLabel": {"foreground": P.muted, "font": font(12.5)},
                       "Title.TLabel": {"font": font(26, "bold")}, "Head.TLabel": {"font": font(17, "bold")},
                       "Bold.TLabel": {"font": font(14, "bold")},
                       "Danger.TLabel": {"foreground": P.danger, "font": font(13)},
                       "Menu.TLabel": {"background": P.menu, "foreground": P.muted, "font": font(12.5)},
                       "Brand.TLabel": {"background": P.menu, "foreground": P.accent, "font": font(24, "bold")},
                       "Tint.TLabel": {"background": P.tint}}.items():
        style.configure(kind, **look)

    buttons = {
        # kind: (normal, hover, disabled, text, background behind the corners)
        "": ((P.raised, P.line), (P.hover, P.line), (P.page, P.line), P.ink, P.page),
        "Primary.": ((P.accent,), (P.accent_hover,), (P.line,), P.on_accent, P.page),
        "Quiet.": ((P.page,), (P.hover,), (P.page,), P.ink, P.page),
        "Danger.": ((P.raised, P.line), (P.hover, P.danger), (P.page, P.line), P.danger, P.page),
        "Tint.": ((P.tint,), (P.hover,), (P.tint,), P.ink, P.tint),
    }
    for kind, (normal, hover, disabled, ink, back) in buttons.items():
        element = f"{kind}Sofra.button"
        focus = (hover[0], P.accent, 2)
        shape(element, back, normal, disabled=disabled, pressed=hover, active=hover, focus=focus if kind != "Primary."
              else (P.accent, P.ink, 2))
        style.layout(f"{kind}TButton", [(element, {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
        style.configure(f"{kind}TButton", foreground=ink, background=back, padding=(px(14), px(8)), anchor="center",
                        relief="flat")
        style.map(f"{kind}TButton", foreground=[("disabled", P.muted)], background=[("", back)])
    style.layout("Icon.TButton", style.layout("Quiet.TButton"))
    style.configure("Icon.TButton", padding=px(7), background=P.page)
    style.map("Icon.TButton", background=[("", P.page)])
    shape("MenuButton.shape", P.menu, (P.menu,), active=(P.hover,), focus=(P.menu, P.accent, 2))
    style.layout("MenuButton.TButton", [("MenuButton.shape", {"sticky": "nsew", "children": [
        ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "w"})]})]})])
    style.configure("MenuButton.TButton", background=P.menu, foreground=P.ink, font=font(15), anchor="w",
                    padding=(px(12), px(10)))
    style.map("MenuButton.TButton", background=[("", P.menu)])
    for kind, back in (("Segment", P.page), ("Nav", P.menu)):  # radio buttons that look like pills
        element = f"{kind}.pill"
        shape(element, back, (back,), selected=(P.tint,), active=(P.hover,), focus=(back, P.accent, 2))
        style.layout(f"{kind}.TRadiobutton", [(element, {"sticky": "nsew", "children": [
            ("Radiobutton.padding", {"sticky": "nsew", "children": [("Radiobutton.label", {"sticky": "nsew"})]})]})])
        style.configure(f"{kind}.TRadiobutton", background=back, foreground=P.muted if kind == "Segment" else P.ink,
                        padding=(px(12), px(7 if kind == "Segment" else 10)))
        style.map(f"{kind}.TRadiobutton", foreground=[("selected", P.accent)], background=[("", back)])
    style.configure("Nav.TRadiobutton", font=font(15))

    shape("Sofra.field", P.page, (P.raised, P.line), invalid=(P.raised, P.danger, 2), focus=(P.raised, P.accent, 2),
          disabled=(P.page, P.line))
    style.layout("TEntry", [("Sofra.field", {"sticky": "nsew", "children": [
        ("Entry.padding", {"sticky": "nsew", "children": [("Entry.textarea", {"sticky": "nsew"})]})]})])
    style.configure("TEntry", fieldbackground=P.raised, foreground=P.ink, padding=(px(11), px(8)))
    arrow = Image.new("RGBA", (px(16) * 4, px(16) * 4), (0, 0, 0, 0))
    s = px(16) * 4
    ImageDraw.Draw(arrow).line([(s * .25, s * .4), (s * .5, s * .65), (s * .75, s * .4)], fill=P.muted,
                               width=s // 10, joint="curve")
    _images[theme, "arrow"] = ImageTk.PhotoImage(arrow.resize((px(16), px(16)), Image.LANCZOS), master=root)
    style.element_create("Sofra.arrow", "image", _images[theme, "arrow"], sticky="", padding=0)
    style.layout("TCombobox", [("Sofra.field", {"sticky": "nsew", "children": [
        ("Combobox.padding", {"sticky": "nsew", "children": [
            ("Sofra.arrow", {"side": "right", "sticky": ""}),
            ("Combobox.textarea", {"sticky": "nsew"})]})]})])
    style.configure("TCombobox", padding=(px(11), px(8)), foreground=P.ink)
    style.map("TCombobox", fieldbackground=[("", P.raised)], selectbackground=[("", P.raised)],
              selectforeground=[("", P.ink)], foreground=[("disabled", P.muted)])

    for state, key in ((False, "box"), (True, "box.on")):
        box = rounded(px(20), px(20), px(6), P.accent if state else P.raised, P.accent if state else P.muted,
                      max(1, px(1.4)))
        if state:
            k = 4
            tick = Image.new("RGBA", (px(20) * k, px(20) * k), (0, 0, 0, 0))
            w = px(20) * k
            ImageDraw.Draw(tick).line([(w * .27, w * .52), (w * .44, w * .68), (w * .74, w * .34)], fill=P.on_accent,
                                      width=w // 9, joint="curve")
            box.alpha_composite(tick.resize(box.size, Image.LANCZOS))
        _images[theme, key] = ImageTk.PhotoImage(box, master=root)
    style.element_create("Sofra.box", "image", _images[theme, "box"], ("selected", _images[theme, "box.on"]),
                         sticky="")
    style.layout("TCheckbutton", [("Checkbutton.padding", {"sticky": "nsew", "children": [
        ("Sofra.box", {"side": "left", "sticky": ""}), ("Checkbutton.label", {"side": "left", "sticky": "nsew"})]})])
    style.configure("TCheckbutton", padding=(px(2), px(5)), background=P.page)
    style.map("TCheckbutton", background=[("", P.page)], foreground=[("focus", P.accent)])

    bar = rounded(px(8), px(24), px(4), P.line)
    bar_on = rounded(px(8), px(24), px(4), P.muted)
    _images[theme, "bar"] = ImageTk.PhotoImage(bar, master=root)
    _images[theme, "bar.on"] = ImageTk.PhotoImage(bar_on, master=root)
    style.element_create("Sofra.thumb", "image", _images[theme, "bar"], ("active", _images[theme, "bar.on"]),
                         border=(0, px(5)), sticky="ns")
    style.layout("Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
        ("Sofra.thumb", {"expand": "1", "sticky": "nsew"})]})])
    style.configure("Vertical.TScrollbar", troughcolor=P.page, background=P.page, bordercolor=P.page,
                    lightcolor=P.page, darkcolor=P.page, relief="flat", width=px(10), arrowsize=px(8))
