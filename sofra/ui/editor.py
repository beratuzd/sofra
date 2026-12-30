"""Adding or changing a recipe."""
from __future__ import annotations

import tkinter as tk
from dataclasses import replace
from tkinter import filedialog, ttk

from PIL import ImageTk

from .. import i18n
from ..core import durations
from ..core.model import DIFFICULTIES, Recipe
from ..core.nutrition import KEYS
from ..i18n import t
from . import art, kit, look
from .diary import read_fields, value_fields
from .look import font, px


class EditPage(ttk.Frame):
    def __init__(self, parent, app, recipe: str = "", draft: Recipe | None = None, picture: bytes = b""):
        super().__init__(parent)
        self.app, self.store = app, app.store
        self.is_new = not recipe
        if draft:
            for key in ("prep", "cook"):
                found = durations.minutes(getattr(draft, key))
                if found:
                    setattr(draft, key, i18n.duration(found))
        self.recipe = self.store.recipes[recipe] if recipe else draft or Recipe("")
        self.photo: str | None = None  # a new file; "" means remove
        bar = ttk.Frame(self, padding=(px(24), px(18), px(26), px(10)))
        bar.pack(fill="x")
        ttk.Label(bar, text=t("recipes.new" if self.is_new else "edit.title"), style="Title.TLabel").pack(side="left")
        kit.button(bar, t("save"), self.save, "Primary").pack(side="right")
        kit.button(bar, t("cancel"), self._cancel, "Quiet").pack(side="right", padx=px(8))
        self.scroller = kit.Scroller(self)
        self.scroller.pack(fill="both", expand=True, padx=(px(24), px(6)))
        form = ttk.Frame(self.scroller.body, padding=(0, 0, px(20), px(30)))
        form.pack(fill="both", expand=True)
        form.columnconfigure(0, weight=3, uniform="half")
        form.columnconfigure(1, weight=4, uniform="half")
        self.left, self.right = ttk.Frame(form), ttk.Frame(form)
        self.left.grid(row=0, column=0, sticky="new", padx=(0, px(28)))
        self.right.grid(row=0, column=1, sticky="new")
        self.fields: dict[str, ttk.Entry | tk.Text] = {}
        self._basics()
        self._texts()
        if picture:
            incoming = self.store.folder / "incoming.jpg"
            incoming.write_bytes(picture)
            self._use_photo(str(incoming))
        self.before = self._values() if not draft else None  # a draft is never left without asking
        self.bind_all("<Control-s>", lambda e: self.save() if self.winfo_exists() else None)
        self.fields["name"].focus_set()

    def _label(self, parent, text: str, hint: str = "") -> None:
        ttk.Label(parent, text=text, style="Bold.TLabel").pack(anchor="w", pady=(px(14), px(4)))
        if hint:
            kit.wrap(ttk.Label(parent, text=hint, style="Small.TLabel")).pack(fill="x", pady=(0, px(4)))

    def _entry(self, parent, key: str, text: str) -> ttk.Entry:
        self._label(parent, text)
        field = self.fields[key] = ttk.Entry(parent, font=font(14))
        field.insert(0, str(getattr(self.recipe, key)))
        field.pack(fill="x")
        return field

    def _basics(self) -> None:
        r, left = self.recipe, self.left
        self._entry(left, "name", t("name"))
        self.problem = ttk.Label(left, style="Danger.TLabel")
        self._entry(left, "description", t("description"))
        row = ttk.Frame(left)
        row.pack(fill="x")
        for n, (key, text) in enumerate((("prep", t("prep")), ("cook", t("cook.time")), ("servings", t("servings")))):
            cell = ttk.Frame(row)
            cell.grid(row=0, column=n, sticky="ew", padx=(0, px(10) if n < 2 else 0))
            row.columnconfigure(n, weight=1)
            self._entry(cell, key, text).configure(width=6)
        self._label(left, t("difficulty"))
        self.difficulty = kit.segments(left, {d: t(f"difficulty.{d}") if d else "–" for d in DIFFICULTIES},
                                       r.difficulty, lambda value: None)
        self.difficulty.pack(anchor="w")
        self._label(left, t("rating"))
        self.stars = kit.Stars(left, r.rating, lambda value: None, 24)
        self.stars.pack(anchor="w")
        self._label(left, t("photo"))
        self.photo_row = ttk.Frame(left)
        self.photo_row.pack(fill="x")
        self._photo()
        self._label(left, t("cat.title"))
        self.categories: dict[str, tk.BooleanVar] = {}
        for category, depth in self.store.tree():
            var = self.categories[category.id] = tk.BooleanVar(self, category.id in r.categories)
            ttk.Checkbutton(left, text="  " + category.name, variable=var).pack(anchor="w", padx=(px(22) * depth, 0))

    def _texts(self) -> None:
        for key, text, hint, height in (("ingredients", t("ingredients"), t("edit.ingredients.hint"), 10),
                                        ("directions", t("directions"), t("edit.directions.hint"), 12),
                                        ("notes", t("notes"), "", 4), ("nutrition", t("nutrition"), "", 2)):
            self._label(self.right, text, hint)
            self.fields[key] = kit.text_box(self.right, height, getattr(self.recipe, key))
            self.fields[key].frame.pack(fill="x")
        self._label(self.right, t("fact.serving"), t("fact.exact.hint"))
        self.facts = value_fields(self.right, dict(zip(KEYS, self.recipe.facts)))
        self.facts_problem = ttk.Label(self.right, text=t("fact.bad"), style="Danger.TLabel")
        self._entry(self.right, "source", t("source"))
        self._entry(self.right, "link", t("link"))
        self.link_problem = ttk.Label(self.right, text=t("link.bad"), style="Danger.TLabel")

    def _photo(self) -> None:
        for child in self.photo_row.winfo_children():
            child.destroy()
        shown = self.recipe if self.photo is None else replace(self.recipe, photo=self.photo)
        size = px(96)
        image = art.cover(shown, self.store.photos, size, size, look.P.tint, look.P.plate)
        self.thumb = ImageTk.PhotoImage(art.round_corners(image, px(10)), master=self)
        ttk.Label(self.photo_row, image=self.thumb).pack(side="left", padx=(0, px(12)))
        kit.button(self.photo_row, t("photo.choose"), self._choose_photo).pack(side="left")
        if shown.photo:
            kit.button(self.photo_row, t("photo.remove"), lambda: self._use_photo(""), "Quiet").pack(side="left")

    def _choose_photo(self) -> None:
        name = filedialog.askopenfilename(parent=self, title=t("photo.choose"), filetypes=[
            (t("photo"), "*.jpg *.jpeg *.png *.webp *.gif *.bmp")])
        if name:
            self._use_photo(name)

    def _use_photo(self, name: str) -> None:
        if name:
            from PIL import Image
            try:
                with Image.open(name) as image:
                    image.verify()
            except Exception:  # Pillow raises many kinds of errors for damaged files
                self.app.say(t("photo.bad"))
                return
        self.photo = name
        self._photo()

    def _values(self) -> dict:
        values = {key: (field.get("1.0", "end") if isinstance(field, tk.Text) else field.get()).strip()
                  for key, field in self.fields.items()}
        return values | {"difficulty": self.difficulty.variable.get(), "rating": self.stars.value,
                         "categories": [key for key, var in self.categories.items() if var.get()],
                         "photo": self.photo, "facts": [f.get().strip() for f in self.facts.values()]}

    def _cancel(self) -> None:
        if self.is_new:
            self.app.go("recipes")
        else:
            self.app.go("recipe", recipe=self.recipe.id)

    def may_leave(self, go) -> None:
        if self._values() == self.before:
            go()
        else:
            kit.confirm(self, t("edit.discard"), t("edit.drop"), go, t("edit.keep"))

    def save(self) -> None:
        values = self._values()
        self.problem.pack_forget()
        self.link_problem.pack_forget()
        if not values["name"]:
            self.fields["name"].state(["invalid"])
            self.problem.configure(text=t("name.needed"))
            self.problem.pack(anchor="w", after=self.fields["name"], pady=(px(4), 0))
            self.scroller.canvas.yview_moveto(0)
            self.fields["name"].focus_set()
            return
        if values["link"] and not values["link"].startswith(("http://", "https://")):
            self.fields["link"].state(["invalid"])
            self.link_problem.pack(anchor="w", pady=(px(4), 0))
            self.scroller.canvas.yview_moveto(1)
            return
        facts = read_fields(self.facts)
        if facts is None:
            self.facts_problem.pack(anchor="w", pady=(px(4), 0))
            return
        values["facts"] = list(facts.values()) if any(facts.values()) else []
        photo = values.pop("photo")
        digits = "".join(c for c in values["servings"] if c.isdigit())
        values["servings"] = max(1, min(200, int(digits[:4]))) if digits else 4
        for key, value in values.items():
            setattr(self.recipe, key, value)
        if photo is not None:
            self.store.set_photo(self.recipe, photo or None)
        self.store.put(self.recipe)
        self.app.remember(f"recipe {self.recipe.id}").pop("people", None)
        self.app.open("recipe", recipe=self.recipe.id)
