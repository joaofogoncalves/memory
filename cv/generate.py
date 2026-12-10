#!/usr/bin/env python3
"""Generate the CV PDF from cv.md, in the site's house world (Riso Ink).

Reads cv.md as the source of truth so the PDF and the website's About page
never drift apart. About-only sections (Hero, Thesis, Building, Open To) are
deliberately skipped — they belong to the narrative pages, not the printed CV.

The colors come from ``house:`` in config/worlds.yaml, so the CV follows the
About page that links to it. Mustard (``rest``) is for rules and marks only,
never for text. Company names render as chips in their brand colors, as on the site.
"""

import os
import re
import sys

import yaml
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ---------- paths ----------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(SCRIPT_DIR, "fonts")
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUTPUT = os.path.join(PROJECT_ROOT, "content", "cv_joaofogoncalves.pdf")
CV_MD = os.path.join(PROJECT_ROOT, "content", "cv.md")

# ---------- register fonts ----------
HEADING_FONT = "Archivo"
pdfmetrics.registerFont(TTFont(HEADING_FONT, os.path.join(FONT_DIR, "ArchivoSemiExpanded-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Inter", os.path.join(FONT_DIR, "Inter-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Inter-SemiBold", os.path.join(FONT_DIR, "Inter-SemiBold.ttf")))
pdfmetrics.registerFont(TTFont("JetBrainsMono", os.path.join(FONT_DIR, "JetBrainsMono-Regular.ttf")))

# ---------- colors ----------
# Riso Ink, used when config/worlds.yaml can't be read.
_HOUSE_DEFAULT = {"ground": "#e7e9dd", "ink": "#141812", "dim": "#454a3e", "rest": "#98802c"}


def _load_house() -> dict:
    """Return the house world's colors from config/worlds.yaml, or the defaults."""
    house = dict(_HOUSE_DEFAULT)
    try:
        with open(os.path.join(PROJECT_ROOT, "config", "worlds.yaml"), encoding="utf-8") as f:
            data = (yaml.safe_load(f) or {}).get("house") or {}
        house.update({k: data[k] for k in house if isinstance(data.get(k), str)})
    except (OSError, yaml.YAMLError):
        pass
    return house


def _mix(a: str, b: str, t: float) -> HexColor:
    """Return color ``a`` mixed into color ``b``; ``t`` is the share of ``a``."""
    ca, cb = HexColor(a), HexColor(b)
    return HexColor("#%02x%02x%02x" % tuple(
        round(255 * (x * t + y * (1 - t))) for x, y in zip(ca.rgb(), cb.rgb())))


_HOUSE = _load_house()
BG      = HexColor(_HOUSE["ground"])
TEXT    = HexColor(_HOUSE["ink"])
MUTED   = HexColor(_HOUSE["dim"])
MARK    = HexColor(_HOUSE["rest"])                    # rules and marks only, never text
OUTLINE = _mix(_HOUSE["ink"], _HOUSE["ground"], 0.2)  # the site's --line

# Brand chips: fill and text color per company. Keep in step with BRAND_COLORS and
# BRAND_INK in web/build.py, and never change one without the owner's consent.
BRANDS = {
    "BRIDGE IN": ("#cc0000", "#ffffff"),
    "Tribe AI": ("#65d9ee", "#10414e"),
    "Valispace": ("#eeaf30", "#2a1c00"),
    "Altium": ("#171719", "#ffffff"),
}
CHIP_FONT = "Inter-SemiBold"
CHIP_PAD = 2.4      # points of fill left and right of the name
CHIP_RADIUS = 1.6
# Stands in for the space inside a brand name while text is wrapped, so a name never
# splits across two lines.
_JOIN = "\ue000"
_BRAND_RE = re.compile(
    r"(?<!\w)(" + "|".join(re.escape(n.replace(" ", _JOIN))
                           for n in sorted(BRANDS, key=len, reverse=True)) + r")(?!\w)")


def _protect(text: str) -> str:
    """Join the words of each brand name so the wrapper keeps the name whole."""
    for name in BRANDS:
        if " " in name:
            text = text.replace(name, name.replace(" ", _JOIN))
    return text


def _segments(text: str) -> list[tuple[str, bool]]:
    """Split text into ``(piece, is_brand)`` runs. Brand pieces come back with real spaces."""
    out = []
    for i, piece in enumerate(_BRAND_RE.split(_protect(text))):
        if piece:
            out.append((piece.replace(_JOIN, " "), i % 2 == 1))
    return out


def text_width(c, text: str, font: str, size: float) -> float:
    """Return the drawn width of text, counting each brand name as a chip."""
    width = 0.0
    for piece, is_brand in _segments(text):
        if is_brand:
            width += c.stringWidth(piece, CHIP_FONT, size) + 2 * CHIP_PAD
        else:
            width += c.stringWidth(piece, font, size)
    return width

# ---------- page geometry ----------
W, H = A4
MARGIN = 15 * mm
LEFT   = MARGIN
RIGHT  = W - MARGIN
TOP    = H - MARGIN
BOT    = MARGIN
CONTENT_W = RIGHT - LEFT

# ---------- font sizes ----------
NAME_SIZE     = 25
SUBTITLE_SIZE = 9.5
SECTION_SIZE  = 10
BODY_SIZE     = 9
COMPANY_SIZE  = 9
DATE_SIZE     = 8
SKILL_SIZE    = 8
CONTACT_SIZE  = 7.5
BULLET_SIZE   = 9

BODY_LEADING   = BODY_SIZE * 1.4
BULLET_LEADING = BULLET_SIZE * 1.35

# Sections in cv.md that belong to the About page narrative — never render
# them in the printed CV.
ABOUT_ONLY_SECTIONS = {"Hero", "Thesis", "Building", "Open To"}

# Header contact line. Kept here because cv.md only lists email/LinkedIn under
# `## Contact` and the printed CV header uses LinkedIn + GitHub + site URL.
CONTACT_LINKS = [
    "linkedin.com/in/joaofogoncalves",
    "github.com/joaofogoncalves",
    "joaofogoncalves.com",
]

_MONTH_ABBR = {
    "January": "Jan", "February": "Feb", "March": "Mar", "April": "Apr",
    "May": "May", "June": "Jun", "July": "Jul", "August": "Aug",
    "September": "Sep", "October": "Oct", "November": "Nov", "December": "Dec",
}


def _abbr_date(date_str: str) -> str:
    """Convert 'November 2025 – Present' → 'Nov 2025 – Present'."""
    out = date_str
    for full, short in _MONTH_ABBR.items():
        out = out.replace(full, short)
    return out


# ---------- markdown parsing ----------

def _parse_intro(intro_text: str) -> tuple[str, str, str]:
    """Pull name, title, and location from the pre-section intro block."""
    name = title = location = ""
    for line in intro_text.split("\n"):
        s = line.strip()
        if not s:
            continue
        if s.startswith("# "):
            name = s[2:].strip()
        elif s.startswith("**") and s.endswith("**"):
            title = s.strip("*").strip()
        elif name and not location and not s.startswith("#"):
            location = s
    return name, title, location


def parse_cv(md_text: str) -> dict:
    """Parse cv.md into name, title, location, and a section dict."""
    sections: dict[str, str] = {}
    current = None
    intro_lines: list[str] = []
    buf: list[str] = []

    for line in md_text.split("\n"):
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            current = line[3:].strip()
            buf = []
        elif current is None:
            intro_lines.append(line)
        else:
            buf.append(line)

    if current is not None:
        sections[current] = "\n".join(buf).strip()

    name, title, location = _parse_intro("\n".join(intro_lines))
    return {
        "name": name,
        "title": title,
        "location": location,
        "sections": sections,
    }


def parse_experience(text: str) -> list[dict]:
    """Parse Experience section into entries.

    Each entry: company, role, dates, location, bullets.
    Compact role = single bullet (rendered in the Earlier Career section).
    """
    entries = []
    for raw in re.split(r'\n---\n', text):
        raw = raw.strip()
        if not raw:
            continue
        lines = raw.split("\n")

        m = re.match(r'^###\s+(.+?)\s+[—–]\s+(.+)$', lines[0])
        if not m:
            continue
        company = m.group(1).strip()
        role = m.group(2).strip()

        dates = location = ""
        for line in lines[1:]:
            s = line.strip()
            if not s:
                continue
            dm = re.match(r'^\*\*(.+?)\*\*\s*[·•]\s*(.+)$', s)
            if dm:
                dates = _abbr_date(dm.group(1))
                location = dm.group(2).strip()
                break

        bullets = [ln.strip()[2:] for ln in lines if ln.strip().startswith("- ")]

        entries.append({
            "company": company,
            "role": role,
            "dates": dates,
            "location": location,
            "bullets": bullets,
        })
    return entries


def parse_list_items(text: str) -> list[str]:
    """Pull `- item` lines from a section body."""
    items = []
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("- "):
            items.append(s[2:].strip())
    return items


def _strip_completion_badge(skill: str) -> str:
    """Drop the trailing 'Completion Badge' tail from cert names for compactness."""
    return re.sub(r'\s+Completion Badge$', '', skill).strip()


# ---------- drawing primitives ----------

def draw_bg(c):
    c.setFillColor(BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)


def wrap_lines(c, text, font, size, max_width):
    words = _protect(text).split()
    lines, current = [], ""
    for w in words:
        test = (current + " " + w).strip()
        if text_width(c, test, font, size) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return [line.replace(_JOIN, " ") for line in lines]


class CVBuilder:
    def __init__(self, cv: dict):
        self.cv = cv
        self.c = canvas.Canvas(OUTPUT, pagesize=A4)
        self.c.setTitle(f"{cv['name']} — CV")
        self.c.setAuthor(cv["name"])
        self.y = TOP
        self.page = 1
        self._separator_due = False
        draw_bg(self.c)

    def new_page(self):
        self.c.showPage()
        self.page += 1
        draw_bg(self.c)
        self.y = TOP

    def check_space(self, needed):
        if self.y - needed < BOT:
            self.new_page()

    def draw_header(self):
        y = self.y - 3

        # Line 1: the name, in ink over a mustard offset, as on the About page.
        self.c.setFont(HEADING_FONT, NAME_SIZE)
        self.c.setFillColor(MARK)
        self.c.drawString(LEFT + 1.1, y - 1.1, self.cv["name"])
        self.c.setFillColor(TEXT)
        self.c.drawString(LEFT, y, self.cv["name"])
        y -= 16

        # Line 2: title, then the location. Company names render as chips.
        x = self._draw_string_with_brand(LEFT, y, self.cv["title"], "Inter", SUBTITLE_SIZE, TEXT)
        if self.cv.get("location"):
            self.c.setFont("Inter", SUBTITLE_SIZE)
            self.c.setFillColor(MUTED)
            self.c.drawString(x, y, "  ·  " + self.cv["location"])
        y -= 12

        # Line 3: Contact links
        contact = "  ·  ".join(CONTACT_LINKS)
        self.c.setFont("JetBrainsMono", CONTACT_SIZE)
        self.c.setFillColor(MUTED)
        self.c.drawString(LEFT, y, contact)

        self.y = y - 6

    def draw_section_title(self, title):
        self.check_space(34)
        self._separator_due = False
        self.y -= 7
        # A mustard rule above the heading, then a square mark and the title in ink.
        self.c.setStrokeColor(MARK)
        self.c.setLineWidth(1.1)
        self.c.line(LEFT, self.y, RIGHT, self.y)
        self.y -= 12
        self.c.setFillColor(MARK)
        self.c.rect(LEFT, self.y + 0.4, 5.2, 5.2, fill=1, stroke=0)
        self.c.setFont(HEADING_FONT, SECTION_SIZE)
        self.c.setFillColor(TEXT)
        x = LEFT + 10
        for ch in title.upper():
            self.c.drawString(x, self.y, ch)
            x += self.c.stringWidth(ch, HEADING_FONT, SECTION_SIZE) * 1.06
        self.y -= 15

    def _entry_separator(self, width: float, gap: float):
        """Draw the hairline between two entries, unless a page break already separates them."""
        if self._separator_due and self.y < TOP:
            self.c.setStrokeColor(OUTLINE)
            self.c.setLineWidth(width)
            self.c.line(LEFT, self.y, RIGHT, self.y)
            self.y -= gap
        self._separator_due = True

    def draw_summary(self, text):
        lines = wrap_lines(self.c, text, "Inter", BODY_SIZE, CONTENT_W)
        for line in lines:
            self.check_space(BODY_LEADING)
            self.c.setFont("Inter", BODY_SIZE)
            self.c.setFillColor(TEXT)
            self._draw_string_with_brand(LEFT, self.y, line, "Inter", BODY_SIZE, TEXT)
            self.y -= BODY_LEADING

    def _draw_string_with_brand(self, x: float, y: float, text: str,
                                font: str, size: float, base_color) -> float:
        """Draw a string with each company name as a chip in its brand color.

        Returns:
            The x position after the last character.
        """
        for piece, is_brand in _segments(text):
            if not is_brand:
                self.c.setFont(font, size)
                self.c.setFillColor(base_color)
                self.c.drawString(x, y, piece)
                x += self.c.stringWidth(piece, font, size)
                continue
            fill, ink = BRANDS[piece]
            width = self.c.stringWidth(piece, CHIP_FONT, size)
            self.c.setFillColor(HexColor(fill))
            self.c.roundRect(x, y - size * 0.3, width + 2 * CHIP_PAD, size * 1.22,
                             CHIP_RADIUS, fill=1, stroke=0)
            self.c.setFont(CHIP_FONT, size)
            self.c.setFillColor(HexColor(ink))
            self.c.drawString(x + CHIP_PAD, y, piece)
            x += width + 2 * CHIP_PAD
        return x

    def estimate_entry_height(self, bullets):
        height = 13
        bc_w = self.c.stringWidth("•  ", "Inter", BULLET_SIZE)
        bullet_width = CONTENT_W - 8 - bc_w
        for b in bullets:
            lines = wrap_lines(self.c, b, "Inter", BULLET_SIZE, bullet_width)
            height += len(lines) * BULLET_LEADING + 0.5
        height += 4
        return height

    def draw_experience(self, entry: dict, last: bool):
        bullets = entry["bullets"]
        needed = self.estimate_entry_height(bullets)
        self.check_space(needed + (10 if self._separator_due else 0))
        self._entry_separator(0.5, 10)

        y = self.y

        # Company — Role
        company = entry["company"]
        x = self._draw_string_with_brand(LEFT, y, company, "Inter-SemiBold", COMPANY_SIZE, TEXT)
        self.c.setFont("Inter", COMPANY_SIZE)
        self.c.setFillColor(TEXT)
        self.c.drawString(x, y, " — " + entry["role"])

        # Date right-aligned
        date_loc = f"{entry['dates']}  ·  {entry['location']}"
        self.c.setFont("JetBrainsMono", DATE_SIZE)
        self.c.setFillColor(MUTED)
        dw = self.c.stringWidth(date_loc, "JetBrainsMono", DATE_SIZE)
        self.c.drawString(RIGHT - dw, y, date_loc)

        y -= BODY_LEADING + 1.5

        # Bullets
        bullet_char = "•  "
        bc_w = self.c.stringWidth(bullet_char, "Inter", BULLET_SIZE)
        bullet_width = CONTENT_W - 8 - bc_w
        for b in bullets:
            lines = wrap_lines(self.c, b, "Inter", BULLET_SIZE, bullet_width)
            for j, line in enumerate(lines):
                bx = LEFT + 8 + bc_w
                if j == 0:
                    self.c.setFont("Inter", BULLET_SIZE)
                    self.c.setFillColor(TEXT)
                    self.c.drawString(LEFT + 8, y, bullet_char)
                self._draw_string_with_brand(bx, y, line, "Inter", BULLET_SIZE, TEXT)
                y -= BULLET_LEADING
            y -= 0.5

        self.y = y - 5

    def draw_compact_role(self, entry: dict, last: bool):
        self.check_space(38)
        self._entry_separator(0.4, 10)
        y = self.y

        company = entry["company"]
        x = self._draw_string_with_brand(LEFT, y, company, "Inter-SemiBold", COMPANY_SIZE, TEXT)
        self.c.setFont("Inter", COMPANY_SIZE)
        self.c.setFillColor(TEXT)
        self.c.drawString(x, y, " — " + entry["role"])

        self.c.setFont("JetBrainsMono", DATE_SIZE)
        self.c.setFillColor(MUTED)
        dw = self.c.stringWidth(entry["dates"], "JetBrainsMono", DATE_SIZE)
        self.c.drawString(RIGHT - dw, y, entry["dates"])

        y -= BODY_LEADING + 0.5

        description = entry["bullets"][0] if entry["bullets"] else ""
        if description:
            lines = wrap_lines(self.c, description, "Inter", BULLET_SIZE, CONTENT_W - 8)
            for line in lines:
                self._draw_string_with_brand(LEFT + 8, y, line, "Inter", BULLET_SIZE, MUTED)
                y -= BULLET_LEADING

        self.y = y - 4

    def draw_education(self, school, degree, dates):
        self.check_space(20)
        self.c.setFont("Inter-SemiBold", COMPANY_SIZE)
        self.c.setFillColor(TEXT)
        self.c.drawString(LEFT, self.y, school)

        self.c.setFont("Inter", BODY_SIZE)
        self.c.setFillColor(TEXT)
        x = LEFT + self.c.stringWidth(school, "Inter-SemiBold", COMPANY_SIZE)
        self.c.drawString(x, self.y, "  —  " + degree)

        self.c.setFont("JetBrainsMono", DATE_SIZE)
        self.c.setFillColor(MUTED)
        dw = self.c.stringWidth(dates, "JetBrainsMono", DATE_SIZE)
        self.c.drawString(RIGHT - dw, self.y, dates)
        self.y -= BODY_LEADING + 2

    def draw_detail_rows(self, rows):
        """Draw ``(label, items)`` rows under one mustard rule: label at the left, items at the right.

        The rows follow the detail rows of a post page on the site.
        """
        label_w = 34 * mm
        leading = SKILL_SIZE * 1.45
        wrapped = [(label, wrap_lines(self.c, "  ·  ".join(items), "JetBrainsMono", SKILL_SIZE,
                                      CONTENT_W - label_w)) for label, items in rows]
        self.check_space(16 + sum(len(lines) * leading + 11 for _, lines in wrapped))
        self._separator_due = False
        self.y -= 7
        self.c.setStrokeColor(MARK)
        self.c.setLineWidth(1.1)
        self.c.line(LEFT, self.y, RIGHT, self.y)
        self.y -= 13
        for i, (label, lines) in enumerate(wrapped):
            if i:
                self.c.setStrokeColor(OUTLINE)
                self.c.setLineWidth(0.4)
                self.c.line(LEFT, self.y + leading - 3, RIGHT, self.y + leading - 3)
                self.y -= 5
            self.c.setFont(HEADING_FONT, SKILL_SIZE - 0.5)
            self.c.setFillColor(TEXT)
            x = LEFT
            for ch in label.upper():
                self.c.drawString(x, self.y, ch)
                x += self.c.stringWidth(ch, HEADING_FONT, SKILL_SIZE - 0.5) * 1.06
            for line in lines:
                self.c.setFont("JetBrainsMono", SKILL_SIZE)
                self.c.setFillColor(MUTED)
                self.c.drawString(LEFT + label_w, self.y, line)
                self.y -= leading
            self.y -= 3

    def build(self):
        sections = self.cv["sections"]

        self.draw_header()

        if "Summary" in sections and sections["Summary"]:
            self.draw_section_title("Summary")
            self.draw_summary(sections["Summary"])

        if "Experience" in sections and sections["Experience"]:
            entries = parse_experience(sections["Experience"])
            detailed = [e for e in entries if len(e["bullets"]) >= 2]
            earlier = [e for e in entries if len(e["bullets"]) <= 1]

            if detailed:
                self.draw_section_title("Experience")
                for i, e in enumerate(detailed):
                    self.draw_experience(e, last=(i == len(detailed) - 1))

            if earlier:
                self.draw_section_title("Earlier Career")
                for i, e in enumerate(earlier):
                    self.draw_compact_role(e, last=(i == len(earlier) - 1))

        if "Education" in sections and sections["Education"]:
            self.draw_section_title("Education")
            edu_text = sections["Education"]
            edu_lines = [l for l in edu_text.split("\n") if l.strip()]
            if edu_lines:
                school = edu_lines[0].lstrip("#").strip()
                degree_line = edu_lines[1] if len(edu_lines) > 1 else ""
                # Format: "Computer Science (incomplete) · September 2001 – May 2009"
                if "·" in degree_line:
                    degree, dates = [p.strip() for p in degree_line.split("·", 1)]
                else:
                    degree, dates = degree_line.strip(), ""
                self.draw_education(school, degree, _abbr_date(dates))

        rows = []
        for label in ("Languages", "Top Skills", "Certifications"):
            items = parse_list_items(sections.get(label) or "")
            if label == "Certifications":
                items = [_strip_completion_badge(c) for c in items]
            if items:
                rows.append((label, items))
        if rows:
            self.draw_detail_rows(rows)

        self.c.save()
        size_kb = os.path.getsize(OUTPUT) / 1024
        print(f"PDF saved to {OUTPUT} ({size_kb:.0f} KB, {self.page} page(s))")


def main():
    if not os.path.exists(CV_MD):
        print(f"ERROR: cv.md not found at {CV_MD}", file=sys.stderr)
        sys.exit(1)

    with open(CV_MD, "r", encoding="utf-8") as f:
        md = f.read()

    cv = parse_cv(md)
    if not cv["name"]:
        print(f"ERROR: could not parse name from cv.md (expected '# Name' header)", file=sys.stderr)
        sys.exit(1)

    # Filter About-only sections out so they never accidentally render in the PDF
    cv["sections"] = {
        k: v for k, v in cv["sections"].items()
        if k not in ABOUT_ONLY_SECTIONS
    }

    CVBuilder(cv).build()


if __name__ == "__main__":
    main()
