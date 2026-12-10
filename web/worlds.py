"""Worlds: the per-essay look shared by the homepage and the essay pages.

A world is a palette, a giant background word, a short tag line, a set of floating
object sprites, and optional depth layers cut from the essay's hero image.

Authored values live in ``config/worlds.yaml``. Images and their generated
``manifest.json`` live in ``web/img/worlds/<key>/``. This module has no dependency
on ``build.py``; the builder passes in what it needs.
"""

import functools
import hashlib
import html
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORLDS_FILE = ROOT / 'config' / 'worlds.yaml'
WORLDS_IMG = Path(__file__).resolve().parent / 'img' / 'worlds'
LOGO_FILE = Path(__file__).resolve().parent / 'img' / 'logo.svg'

# Depth factor per sprite, in sheet order. Larger moves more with the pointer.
DEPTHS = [0.35, 1.0, 0.6, 1.7, 0.45, 1.25, 0.8, 2.1, 0.55]
# Depth factor per hero layer: background, subject, nearest object.
LAYER_DEPTHS = [0.5, 0.8, 2.2]

# Palettes for essays that have no entry in worlds.yaml. One is picked by a stable
# hash of the key, so an essay keeps its palette between builds. Like every world,
# they use no blue, teal, cyan, or navy.
_DEFAULTS = [
    dict(ground='#221d1a', wordc='#2e2723', text='#f1ece1', dim='#a69d92', accent='#f2c14e', on='#1a1405',
         read=dict(bg='#181412', text='#e6e1d6', dim='#9b9288', line='rgba(230,225,214,.16)', accent='#f2c14e')),
    dict(ground='#e7dfd0', wordc='#dad0bd', text='#1c1712', dim='#685d50', accent='#a33a15', on='#fbf2e3',
         read=dict(bg='#f6f0e4', text='#1c1712', dim='#685d50', line='rgba(28,23,18,.16)', accent='#a33a15')),
    dict(ground='#24301f', wordc='#2f3f29', text='#f0ecdc', dim='#a3b099', accent='#e8a15a', on='#1d1206',
         read=dict(bg='#161e13', text='#e6e2d2', dim='#98a58f', line='rgba(230,226,210,.16)', accent='#e8a15a')),
]

_STOP = {'the', 'a', 'an', 'is', 'are', 'to', 'of', 'and', 'in', 'on', 'for', 'with', 'than', 'that',
         'not', 'isnt', 'just', 'from', 'your', 'you', 'i', 'my', 'it', 'its', 'what', 'why', 'how',
         'will', 'more', 'every', 'made', 'again', 'probably', 'actual', 'real'}

_cache: Optional[Dict[str, dict]] = None

# Used when config/worlds.yaml has no `house` entry.
_HOUSE_DEFAULT = dict(name='Riso Ink', ground='#e7e9dd', card='#f3f4ec', ink='#141812', dim='#454a3e',
                      accent='#141812', rest='#98802c', on='#f3f4ec')
_HOUSE_ROLES = ('ground', 'card', 'ink', 'dim', 'accent', 'rest', 'on')


def world_key(dirname: str) -> str:
    """Return the stable world key for an article directory name.

    Strips the date prefix (``07-slug`` or ``2026-02-17-slug``) so the key
    survives the directory rename that ``/publish`` performs.
    """
    return re.sub(r'^(?:\d{4}-\d{2}-)?\d{2}-', '', dirname)


def _load() -> Dict[str, dict]:
    global _cache
    if _cache is None:
        data = yaml.safe_load(WORLDS_FILE.read_text(encoding='utf-8')) if WORLDS_FILE.exists() else {}
        _cache = (data or {}).get('worlds') or {}
        for entry in _cache.values():
            # YAML 1.1 reads the unquoted key `on` as the boolean True.
            if True in entry:
                entry['on'] = entry.pop(True)
    return _cache


def get_house() -> dict:
    """Return the house world: the palette for every page that is not the homepage or an essay.

    Returns:
        A dict with ``name``, ``ground``, ``card``, ``ink``, ``dim``, ``accent``, ``rest``, and ``on``.
    """
    data = yaml.safe_load(WORLDS_FILE.read_text(encoding='utf-8')) if WORLDS_FILE.exists() else {}
    entry = dict((data or {}).get('house') or {})
    if True in entry:  # YAML 1.1 reads the unquoted key `on` as the boolean True.
        entry['on'] = entry.pop(True)
    return {**_HOUSE_DEFAULT, **entry}


def house_vars(house: Optional[dict] = None) -> str:
    """Return the house palette as inline CSS custom properties (``--ground`` to ``--on``)."""
    house = house or get_house()
    return ''.join(f'--{k}:{house[k]};' for k in _HOUSE_ROLES)


def _default_word(title: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z']+", title) if w.lower().replace("'", '') not in _STOP]
    words = [w for w in words if 4 <= len(w) <= 9] or words or ['Essay']
    return max(words, key=len).replace("'", '')


def get_world(dirname: str, title: str = '') -> dict:
    """Return the world for an article, falling back to a default world.

    Args:
        dirname: Article directory name (with or without the date prefix).
        title: Article title, used to pick a word when the essay has no entry.

    Returns:
        A dict with ``key``, ``word``, ``tag``, ``ground``, ``wordc``, ``text``, ``dim``,
        ``accent``, ``on``, ``read`` (bg, text, dim, line, accent), ``sprites`` (list of
        ``{f, cx, cy, w}``), ``layers`` (list of file names, empty or three), and
        ``configured`` (False for a default world).
    """
    key = world_key(dirname)
    entry = _load().get(key)
    if entry:
        world = dict(entry)
        world['configured'] = True
    else:
        pick = int(hashlib.sha256(key.encode()).hexdigest(), 16) % len(_DEFAULTS)
        world = dict(_DEFAULTS[pick])
        world.update(word=_default_word(title), tag='', configured=False)
    world['read'] = dict(world.get('read') or _DEFAULTS[0]['read'])
    world['key'] = key
    manifest = WORLDS_IMG / key / 'manifest.json'
    data = json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else {}
    world['sprites'] = data.get('sprites', [])
    world['layers'] = data.get('layers', [])
    return world


def world_vars(world: dict) -> str:
    """Return the world's page palette as inline CSS custom properties."""
    return ''.join(f'--{k}:{world[k]};' for k in ('ground', 'wordc', 'text', 'dim', 'accent', 'on'))


def read_vars(world: dict) -> str:
    """Return the world's reading-surface palette as inline CSS custom properties."""
    r = world['read']
    return (f"--rbg:{r['bg']};--rtext:{r['text']};--rdim:{r['dim']};"
            f"--rline:{r['line']};--racc:{r['accent']};")


def asset_url(world: dict, filename: str, prefix: str = '') -> str:
    """Return the URL of one of the world's images. ``prefix`` is the ``../`` path to the site root."""
    return f"{prefix}img/worlds/{world['key']}/{filename}"


def sprite_layout(world: dict, limit: int = 7) -> List[dict]:
    """Return the world's floating objects with a stable scatter.

    Each item has ``f`` (file name), ``cx`` and ``cy`` (0 to 1, the object's center on
    its source sheet, which is a good sparse layout), ``size`` (0 to 1, width as a
    fraction of the container), ``k`` (depth factor), ``r`` (rotation in degrees),
    ``dl`` (entrance delay in seconds), and ``cls`` ('near', 'far' or '').
    """
    out = []
    for j, s in enumerate(world['sprites'][:limit]):
        k = DEPTHS[j % len(DEPTHS)]
        out.append(dict(f=s['f'], cx=s['cx'], cy=s['cy'], size=s['w'] * 0.6, k=k,
                        r=(j * 37) % 50 - 25, dl=round(0.08 * j, 2),
                        cls='near' if k > 1.5 else ('far' if k < 0.5 else '')))
    return out


def layer_stack(world: dict) -> List[Tuple[str, float]]:
    """Return ``(file name, depth factor)`` per hero depth layer, or an empty list for a flat hero."""
    return list(zip(world['layers'], LAYER_DEPTHS))


# ---- Shared chrome: the top bar, the round menu button, and the full-page menu ----

_ICON_OPEN = ('<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" '
              'stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M3 7h14M3 13h14"/></svg>')
_ICON_CLOSE = ('<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" '
               'stroke-width="1.6" stroke-linecap="round" aria-hidden="true">'
               '<path d="M4.5 4.5l11 11M15.5 4.5l-11 11"/></svg>')

MENU_BUTTON = ('<button class="mbtn" id="menu-open" aria-label="Open menu" aria-expanded="false" '
               f'aria-controls="menu">{_ICON_OPEN}</button>')


@functools.lru_cache(maxsize=None)
def logo_svg() -> str:
    """Return the JG monogram as an inline SVG that takes the current text color.

    The path data comes from ``web/img/logo.svg``. The view box is cut to the
    drawing, so the mark has no empty margin and centers exactly.
    """
    src = LOGO_FILE.read_text(encoding='utf-8')
    paths = re.findall(r'<path\b[^>]*/>', src)
    box = re.search(r'viewBox="([^"]+)"', src)
    view = box.group(1) if box else '0 0 563 563'
    xs: List[float] = []
    ys: List[float] = []
    for path in paths:
        d = re.search(r'\bd="([^"]+)"', path)
        move = re.search(r'translate\(\s*(-?[\d.]+)[ ,]+(-?[\d.]+)\s*\)', path)
        # Only straight absolute segments can be measured this simply.
        if not d or re.search(r'[^MLZ\d\s,.-]', d.group(1)):
            xs, ys = [], []
            break
        dx, dy = (float(move.group(1)), float(move.group(2))) if move else (0.0, 0.0)
        nums = [float(n) for n in re.findall(r'-?\d+(?:\.\d+)?', d.group(1))]
        xs += [n + dx for n in nums[0::2]]
        ys += [n + dy for n in nums[1::2]]
    if xs and ys:
        view = f'{min(xs):g} {min(ys):g} {max(xs) - min(xs):g} {max(ys) - min(ys):g}'
    return (f'<svg viewBox="{view}" fill="currentColor" aria-hidden="true" focusable="false">'
            f'{"".join(paths)}</svg>')


def _logo_link(home_href: str) -> str:
    """Return the centered monogram of the top bar and of the open menu, as a link home."""
    return f'<a class="logo" href="{html.escape(home_href)}" aria-label="Home">{logo_svg()}</a>'


def _name_link(site_name: str, home_href: str, short_name: str = '') -> str:
    """Return the site name as a link home, with a short form that phones show.

    The link's accessible name is always the full name.
    """
    href, full = html.escape(home_href), html.escape(site_name)
    if not short_name or short_name == site_name:
        return f'<a class="n" href="{href}">{full}</a>'
    return (f'<a class="n" href="{href}" aria-label="{full}"><span class="nf">{full}</span>'
            f'<span class="ns" aria-hidden="true">{html.escape(short_name)}</span></a>')


def bar_html(site_name: str, home_href: str, extra: str = '', panel: str = '',
             short_name: str = '') -> str:
    """Return the top bar every page shows: name at the left, monogram centered, menu button at the right.

    Pair it with ``menu_html()``, ``chrome.css`` and ``chrome.js``. The bar stays on
    screen while the page scrolls. The menu needs JavaScript, so without it the
    button gives way to a link to the plain site links in the page footer, which
    must carry ``id="site-nav"``.

    Args:
        site_name: Name shown at the left. It links home.
        home_href: Link for the name and the monogram.
        extra: HTML placed left of the menu button, for example the essay's progress chip.
        panel: HTML placed after the row, for example the panel the chip opens.
        short_name: Shorter form of the name, shown at 560 px and below. Empty keeps the full name.
    """
    return (
        '<header class="tb">'
        f'{_name_link(site_name, home_href, short_name)}'
        f'{_logo_link(home_href)}'
        f'<div class="tb-r">{extra}{MENU_BUTTON}<a class="nojs" href="#site-nav">Menu ↓</a></div>'
        f'{panel}</header>')


def menu_html(site_name: str, home_href: str, entries: List[Tuple[str, str]],
              socials: List[Tuple[str, str]], place: str = '', short_name: str = '') -> str:
    """Return the full-page menu overlay. Pair it with ``bar_html()``, ``chrome.css`` and ``chrome.js``.

    Its top row repeats the bar (name, monogram, round button), so the monogram does
    not move when the menu opens.

    Args:
        site_name: Name shown at the top left of the menu.
        home_href: Link for the name.
        entries: ``(label, href)`` menu entries, in order. External links open in a new tab.
        socials: ``(label, href)`` links for the footer row.
        place: Short text at the footer's right, for example a city.
        short_name: Shorter form of the name, shown at 560 px and below, as in ``bar_html()``.
    """
    def link(label: str, href: str) -> str:
        ext = ' target="_blank" rel="noopener"' if href.startswith('http') else ''
        return f'<a href="{html.escape(href)}"{ext}>'

    rows = ''.join(
        f'{link(label, href)}<span class="m">{i:02d}</span><span class="t">{html.escape(label)}</span></a>'
        for i, (label, href) in enumerate(entries, 1))
    foot = ' · '.join(f'{link(label, href)}{html.escape(label)}</a>' for label, href in socials)
    return (
        '<div class="menu" id="menu" role="dialog" aria-modal="true" aria-label="Menu" hidden>'
        f'<div class="menu-top">{_name_link(site_name, home_href, short_name)}'
        f'{_logo_link(home_href)}'
        f'<button class="mbtn" id="menu-close" aria-label="Close menu">{_ICON_CLOSE}</button></div>'
        f'<nav class="menu-list" aria-label="Site">{rows}</nav>'
        f'<div class="menu-foot"><span>{foot}</span><span>{html.escape(place)}</span></div></div>')
