"""A recipe as a PDF page to print."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from .. import i18n
from ..core import amounts, nutrition
from ..core.model import Recipe
from ..i18n import t
from . import art

_FONTS = (("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
          ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
          ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
          ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
          ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
          ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
           "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"))
INK, SOFT, ACCENT = (35, 26, 43), (109, 100, 119), (107, 42, 117)


def write(recipe: Recipe, photos: Path, target: str | Path, people: int = 0, units: str = "own", names=dict) -> None:
    from fractions import Fraction

    from fpdf import FPDF
    pdf = FPDF(format="A4")
    pdf.set_margins(18, 18)
    pdf.set_auto_page_break(True, 18)
    pdf.set_title(recipe.name)
    pdf.add_page()
    pair = next((p for p in _FONTS if all(Path(x).exists() for x in p)), None)
    if pair:
        pdf.add_font("Sofra", "", pair[0])
        pdf.add_font("Sofra", "B", pair[1])
    family = "Sofra" if pair else "Helvetica"

    def clean(text: str) -> str:
        return text if pair else text.encode("latin-1", "replace").decode("latin-1")

    def line(text: str, size: float, color=INK, bold: bool = False, width: float = 0, gap: float = 0) -> None:
        pdf.set_font(family, "B" if bold else "", size)
        pdf.set_text_color(*color)
        pdf.multi_cell(width or pdf.epw, size * .52, clean(text), align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(gap)
    side, top, people = 52, pdf.get_y(), people or recipe.servings
    picture = art.cover(recipe, photos, 700, 700, "#F1E7F4", "#FFFFFF")
    pdf.image(picture.convert("RGB"), x=pdf.w - 18 - side, y=top, w=side)
    room = pdf.epw - side - 8
    line(recipe.name, 24, bold=True, width=room, gap=1)
    if recipe.description:
        line(recipe.description, 11, SOFT, width=room, gap=2)
    facts = [t("servings.n", n=people)]
    if recipe.minutes:
        facts.append(i18n.duration(recipe.minutes))
    if recipe.difficulty:
        facts.append(t(f"difficulty.{recipe.difficulty}"))
    line("  ·  ".join(facts), 11, SOFT, width=room)
    pdf.set_y(max(pdf.get_y(), top + side) + 7)

    if recipe.ingredients.strip():
        line(t("ingredients"), 14, ACCENT, True, gap=1)
        factor, half, cells = Fraction(people, max(1, recipe.servings)), (pdf.epw - 8) / 2, []

        def flush() -> None:
            """Two columns, filled row by row."""
            pdf.set_font(family, "", 11)
            pdf.set_text_color(*INK)
            for n in range(0, len(cells), 2):
                pair_ = [clean("•  " + c) for c in cells[n:n + 2]]
                height = max(len(pdf.multi_cell(half, 5.8, c, align="L", dry_run=True, output="LINES")) for c in pair_) * 5.8
                if pdf.will_page_break(height):
                    pdf.add_page()
                y = pdf.get_y()
                for m, cell in enumerate(pair_):
                    pdf.set_xy(pdf.l_margin + m * (half + 8), y)
                    pdf.multi_cell(half, 5.8, cell, align="L")
                pdf.set_xy(pdf.l_margin, y + height + .6)
            cells.clear()
        for row in amounts.parse_all(recipe.ingredients):
            if row.is_heading:
                flush()
                line(row.name, 11, bold=True)
            else:
                cells.append(amounts.format_line(
                    amounts.tidy(amounts.convert(amounts.scale(row, factor), units)), **names()))
        flush()
        pdf.ln(5)
    if recipe.steps:
        line(t("directions"), 14, ACCENT, True, gap=1)
        for n, step in enumerate(recipe.steps, 1):
            line(f"{n}.  {amounts.convert_oven(step, units)}", 11, gap=2)
        pdf.ln(3)
    if recipe.notes.strip():
        line(t("notes"), 14, ACCENT, True, gap=1)
        line(recipe.notes, 11, gap=5)
    values = nutrition.of_recipe(recipe)
    if values:
        text = ", ".join(f"{t(f'fact.{k}')} {i18n.number(v)}{' kcal' if k == 'kcal' else ' g'}"
                         for k, v in zip(nutrition.KEYS, values.values))
        line(f"{t('fact.serving')}{'' if values.exact else ' (' + t('fact.about') + ')'}: {text}", 9, SOFT, gap=1)
    if recipe.link or recipe.source:
        line(recipe.link or recipe.source, 9, SOFT)
    pdf.output(str(target))


def show(path: str | Path) -> None:
    """Open a file with the program the computer uses for it."""
    if sys.platform == "win32":
        os.startfile(path)  # noqa: only there on Windows
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
