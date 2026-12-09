#!/usr/bin/env python3
"""Site-only themed copies of the renderer charts.

Published chart files never change. For each chart that has a spec, this module
renders extra files into a ``media/site/`` folder next to the original:

    media/site/<name>.<hash8>.webp      wide variant, laid out at the width the page shows it
    media/site/<name>.<hash8>.m.webp    column-width variant, only for charts in a wide breakout
    media/site/<name>.<hash8>.n.webp    narrow variant for phones

Charts in an essay take the essay's world (the reading palette in
``config/worlds.yaml``). Charts in a short-form post take the house theme. The
variants have no title, caption, or signature baked in: ``chart_figures()`` sets
those in HTML when the site is built.

The hash covers the spec, the template file, the theme, and the renderer version,
so a changed palette or spec gives a new file name and the old one is deleted.

Rendering needs Node (``charts/render.mjs``) and is run by hand; the variants are
committed. The site build only reads them:

    uv run python web/charts.py            # render what is stale
    uv run python web/charts.py --check    # list stale charts, exit 1 if any
    uv run python web/charts.py --all      # render everything again
"""

import argparse
import hashlib
import json
import logging
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml
from PIL import Image

import worlds

logger = logging.getLogger('site.charts')

ROOT = Path(__file__).resolve().parent.parent
CHARTS_DIR = ROOT / 'charts'
CONTENT_DIR = ROOT / 'content'
SPEC_MAP_FILE = CHARTS_DIR / 'spec-map.yaml'

# Folder for variants, inside a post's or article's media/ folder. A subfolder keeps
# them out of has_media(), post thumbnails, and RSS.
SITE_SUBDIR = 'site'
# The narrow variant is served at and below this viewport width.
NARROW_MEDIA = '(max-width: 640px)'
# A chart in a "::: wide" or "::: full" block is laid out at the breakout width. At and below
# this viewport width the essay page has one reading column and no breakout (the one-column
# breakpoint in web/css/essay.css), so the page serves a variant laid out at the column width.
MID_MEDIA = '(max-width: 1240px)'
# Theme for charts in short-form posts, and for social exports.
HOUSE_THEME = 'house'
# Templates that are social cards, not charts. They stay on their published files.
CARD_TEMPLATES = {'article-card', 'quote-card', 'quote-classic'}
# Templates with no narrow layout. The page scrolls their wide variant sideways instead.
SCROLL_TEMPLATES = {'timeline'}
# Templates whose spec holds numbers worth a data table.
TABLE_TEMPLATES = {'bar', 'line', 'stacked-bar', 'radar', 'stat-compare'}
# render.mjs size presets: (wide in a "::: wide" or "::: full" block, wide elsewhere, narrow).
PRESET_BREAKOUT = 'site-wide'
PRESET_COLUMN = 'site'
PRESET_NARROW = 'site-narrow'
# Bump when the output of this step changes for a reason the hash does not see
# (encoding settings, preset choice).
VARIANT_VERSION = '2'

_IMAGE_EXTS = ('.webp', '.png', '.jpg', '.jpeg')
_VARIANT_RE = re.compile(r'^(?P<stem>.+)\.(?P<hash>[0-9a-f]{8})(?P<size>\.[nm])?\.webp$')


@dataclass(frozen=True)
class Chart:
    """One published chart image that has a spec.

    Attributes:
        kind: 'article' or 'post'.
        owner_dir: The article or post directory.
        image: File name of the published image in ``media/``.
        spec_path: The chart spec (JSON).
        template: Renderer template name.
        wide: True when the page shows the image in a wide breakout.
    """
    kind: str
    owner_dir: Path
    image: str
    spec_path: Path
    template: str
    wide: bool

    @property
    def media_dir(self) -> Path:
        return self.owner_dir / 'media'

    @property
    def stem(self) -> str:
        return Path(self.image).stem

    @property
    def has_narrow(self) -> bool:
        return self.template not in SCROLL_TEMPLATES

    @property
    def has_mid(self) -> bool:
        """True when the chart needs a column-width variant next to its breakout-width one."""
        return self.wide

    @property
    def label(self) -> str:
        return f'{self.owner_dir.relative_to(CONTENT_DIR)}/{self.image}'


# ============================================================
# Discovery
# ============================================================

_spec_map_cache: Optional[dict] = None
_charts_cache: Optional[List[Chart]] = None
_hash_cache: Dict[Chart, str] = {}


def _spec_map() -> dict:
    """Load ``charts/spec-map.yaml``: the pairs and overrides that file names alone do not give."""
    global _spec_map_cache
    if _spec_map_cache is None:
        data = yaml.safe_load(SPEC_MAP_FILE.read_text(encoding='utf-8')) if SPEC_MAP_FILE.exists() else {}
        _spec_map_cache = data or {}
    return _spec_map_cache


def _wide_images(markdown_file: Path) -> set:
    """Return the media file names that a markdown file shows inside a ``::: wide`` or ``::: full`` block."""
    if not markdown_file.exists():
        return set()
    wide, inside = set(), False
    for line in markdown_file.read_text(encoding='utf-8').splitlines():
        stripped = line.strip()
        if re.match(r'^:::\s*(wide|full)\b', stripped):
            inside = True
        elif stripped == ':::':
            inside = False
        elif inside:
            wide.update(re.findall(r'!\[[^\]]*\]\(media/([^)\s]+)\)', line))
    return wide


def _article_charts() -> List[Chart]:
    """Find article charts: a spec next to an image with the same base name."""
    overrides = _spec_map().get('articles') or {}
    out = []
    for spec_path in sorted((CONTENT_DIR / 'articles').glob('**/media/*.json')):
        media_dir = spec_path.parent
        owner = media_dir.parent
        image = next((spec_path.stem + ext for ext in _IMAGE_EXTS if (media_dir / (spec_path.stem + ext)).exists()), None)
        if not image:
            continue
        try:
            spec = json.loads(spec_path.read_text(encoding='utf-8'))
        except ValueError:
            logger.warning('Chart spec is not valid JSON: %s', spec_path)
            continue
        override = overrides.get(f'{worlds.world_key(owner.name)}/{spec_path.stem}') or {}
        template = override.get('template') or spec.get('template')
        if not template:
            logger.warning('Chart spec has no template (add one to charts/spec-map.yaml): %s', spec_path)
            continue
        if template in CARD_TEMPLATES:
            continue
        out.append(Chart('article', owner, image, spec_path, template, image in _wide_images(owner / 'article.md')))
    return out


def _post_charts() -> List[Chart]:
    """Find post charts. Only the pairs listed in ``charts/spec-map.yaml`` count."""
    out = []
    for key, entry in (_spec_map().get('posts') or {}).items():
        owner = CONTENT_DIR / 'posts' / Path(key).parent
        image = Path(key).name
        spec_ref = entry.get('spec', '')
        spec_path = ROOT / spec_ref if spec_ref.startswith('content/') else owner / 'media' / spec_ref
        if not (owner / 'media' / image).exists() or not spec_path.exists():
            logger.warning('charts/spec-map.yaml entry points at a missing file: %s', key)
            continue
        template = entry.get('template') or json.loads(spec_path.read_text(encoding='utf-8')).get('template')
        if not template or template in CARD_TEMPLATES:
            logger.warning('charts/spec-map.yaml entry has no chart template: %s', key)
            continue
        out.append(Chart('post', owner, image, spec_path, template, False))
    return out


def discover_charts() -> List[Chart]:
    """Return every chart that can have site variants, articles first."""
    global _charts_cache
    if _charts_cache is None:
        _charts_cache = _article_charts() + _post_charts()
    return _charts_cache


def plate_images() -> set:
    """Return the article charts and diagrams that have no spec, as ``<article slug>/<image stem>`` keys."""
    return set(_spec_map().get('plates') or [])


# ============================================================
# Theme, hash, and file names
# ============================================================

def theme_for(chart: Chart):
    """Return the theme input for a chart, in the form ``render.mjs`` takes.

    An article chart gets its world's reading palette. A post chart gets the house theme.
    """
    if chart.kind == 'article':
        world = worlds.get_world(chart.owner_dir.name)
        read = world['read']
        return {
            'name': f"world:{world['key']}",
            'read': {'bg': read['bg'], 'text': read['text'], 'dim': read['dim'], 'accent': read['accent']},
        }
    return HOUSE_THEME


def _renderer_version() -> str:
    package = json.loads((CHARTS_DIR / 'package.json').read_text(encoding='utf-8'))
    return str(package.get('version', '0'))


def variant_hash(chart: Chart) -> str:
    """Return the 8-character hash that names a chart's current variants.

    Covers the spec, the template file, the theme (its input and ``charts/theme.js``,
    which derives the rest), the renderer version, and this module's variant settings.
    """
    if chart not in _hash_cache:
        h = hashlib.sha256()
        h.update(chart.spec_path.read_bytes())
        h.update((CHARTS_DIR / 'templates' / f'{chart.template}.html').read_bytes())
        h.update((CHARTS_DIR / 'theme.js').read_bytes())
        h.update(json.dumps(theme_for(chart), sort_keys=True).encode('utf-8'))
        settings = [chart.template, _preset(chart), PRESET_COLUMN if chart.has_mid else '-',
                    PRESET_NARROW if chart.has_narrow else '-', _renderer_version(), VARIANT_VERSION]
        h.update('|'.join(settings).encode('utf-8'))
        _hash_cache[chart] = h.hexdigest()[:8]
    return _hash_cache[chart]


def _preset(chart: Chart) -> str:
    return PRESET_BREAKOUT if chart.wide else PRESET_COLUMN


def _variants(chart: Chart) -> Dict[str, Tuple[str, Path]]:
    """Return ``{'wide' | 'mid' | 'narrow': (size preset, path)}`` for the variants a chart should have."""
    site = chart.media_dir / SITE_SUBDIR
    base = f'{chart.stem}.{variant_hash(chart)}'
    out = {'wide': (_preset(chart), site / f'{base}.webp')}
    if chart.has_mid:
        out['mid'] = (PRESET_COLUMN, site / f'{base}.m.webp')
    if chart.has_narrow:
        out['narrow'] = (PRESET_NARROW, site / f'{base}.n.webp')
    return out


def variant_files(chart: Chart) -> List[Tuple[str, Path]]:
    """Return ``(size preset, path)`` for each variant a chart should have."""
    return list(_variants(chart).values())


def is_current(chart: Chart) -> bool:
    """Return True when every variant of the chart exists under its current hash."""
    return all(path.exists() for _, path in variant_files(chart))


def _stale_files(chart: Chart) -> List[Path]:
    """Return variant files of this chart that carry an older hash."""
    site = chart.media_dir / SITE_SUBDIR
    if not site.exists():
        return []
    current = variant_hash(chart)
    out = []
    for f in site.iterdir():
        m = _VARIANT_RE.match(f.name)
        if m and m.group('stem') == chart.stem and m.group('hash') != current:
            out.append(f)
    return out


# ============================================================
# Rendering (needs Node)
# ============================================================

def render(charts: List[Chart], force: bool = False) -> int:
    """Render the stale variants of the given charts and delete files with old hashes.

    Args:
        charts: Charts to bring up to date.
        force: Render every variant, current or not.

    Returns:
        The number of charts that failed to render.
    """
    jobs = []
    todo = [c for c in charts if force or not is_current(c)]
    for chart in todo:
        for preset, path in variant_files(chart):
            jobs.append({
                'template': chart.template,
                'data': str(chart.spec_path),
                'output': str(path),
                'size': preset,
                'theme': theme_for(chart),
                'lossless': True,
            })
    if not jobs:
        print('Chart variants are up to date.')
        return 0
    print(f'Rendering {len(jobs)} variants for {len(todo)} charts...')
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump(jobs, f)
        batch = f.name
    try:
        result = subprocess.run(['node', str(CHARTS_DIR / 'render.mjs'), '--batch', batch], cwd=ROOT)
    finally:
        Path(batch).unlink(missing_ok=True)
    failed = 0
    for chart in todo:
        if is_current(chart):
            for old in _stale_files(chart):
                old.unlink()
        else:
            failed += 1
            print(f'  FAILED {chart.label}')
    if result.returncode and not failed:
        failed = 1
    return failed


# ============================================================
# Build hook
# ============================================================

def copy_site_variants(src_media: Path, dst_media: Path) -> None:
    """Copy a ``media/site/`` folder into the built site as is. Does nothing when there is none."""
    src = src_media / SITE_SUBDIR
    if not src.is_dir():
        return
    dst = dst_media / SITE_SUBDIR
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.is_file() and f.suffix == '.webp':
            shutil.copy2(f, dst / f.name)


def _fmt(value) -> str:
    """Format a number for a data table: integers without a decimal point."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _table(head: List[str], rows: List[List[str]]) -> str:
    th = ''.join(f'<th scope="col">{escape(h)}</th>' for h in head)
    body = ''.join(
        '<tr>' + ''.join(f'<th scope="row">{escape(c)}</th>' if i == 0 else f'<td>{escape(c)}</td>'
                         for i, c in enumerate(row)) + '</tr>'
        for row in rows)
    # The class on the opening tag and the space in the closing tag keep this table out of the
    # essay builder's plain '<table>' and '</table>' rewrites, which would wrap it a second time.
    return f'<table class="chart-table"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table >'


def data_table_html(spec: dict, template: str) -> str:
    """Return a ``<table>`` with a chart's numbers, or '' when the template has no usable data."""
    unit = spec.get('unit') or ''
    try:
        if template == 'bar':
            rows = [[b['label'], _fmt(b['value']) + unit] for b in spec.get('bars', [])]
            return _table(['', 'Value'], rows) if rows else ''
        if template == 'line':
            series = spec.get('series', [])
            rows = [[str(label)] + [_fmt(s['values'][i]) + unit if i < len(s['values']) else '' for s in series]
                    for i, label in enumerate(spec.get('labels', []))]
            return _table([''] + [s['label'] for s in series], rows) if rows else ''
        if template == 'stacked-bar':
            rows = [[r['label']] + [_fmt(v) for v in r['values']] + [_fmt(sum(r['values']))] for r in spec.get('rows', [])]
            return _table([''] + [s['label'] for s in spec.get('series', [])] + ['Total'], rows) if rows else ''
        if template == 'radar':
            rows = [[c['label']] + [_fmt(v) for v in c['values']] + [_fmt(sum(c['values']))] for c in spec.get('charts', [])]
            return _table([''] + list(spec.get('axes', [])) + ['Total'], rows) if rows else ''
        if template == 'stat-compare':
            rows = [[side.get('label', ''), str(side.get('value', '')), side.get('description', '')]
                    for side in (spec.get('left') or {}, spec.get('right') or {}) if side]
            return _table(['', 'Value', 'What it measures'], rows) if rows else ''
    except (KeyError, TypeError, IndexError):
        logger.warning('Could not build a data table for a %s spec', template)
    return ''


def _image_size(path: Path) -> Tuple[int, int]:
    with Image.open(path) as im:
        return im.size


_clear_cache: Dict[Path, bool] = {}


def _has_clear_areas(path: Path) -> bool:
    """Return True when an image has see-through pixels, so its plate needs a light backing."""
    if path not in _clear_cache:
        clear = False
        try:
            with Image.open(path) as im:
                if im.mode in ('RGBA', 'LA') or 'transparency' in im.info:
                    clear = im.convert('RGBA').getchannel('A').getextrema()[0] < 250
        except OSError:
            pass
        _clear_cache[path] = clear
    return _clear_cache[path]


def _plate_source(media_dir: Path, name: str) -> Optional[Path]:
    """Return the published file behind an image name whose extension the build may have rewritten."""
    for ext in (Path(name).suffix,) + _IMAGE_EXTS:
        candidate = media_dir / (Path(name).stem + ext)
        if candidate.is_file():
            return candidate
    return None


def _figure_html(chart: Chart, alt: str, url_prefix: str, extra_note: str = '') -> str:
    """Return the ``<figure>`` for a chart whose variants are current."""
    spec = json.loads(chart.spec_path.read_text(encoding='utf-8'))
    files = _variants(chart)
    base = f'{url_prefix}media/{SITE_SUBDIR}/'
    if not alt:
        # A chart is content, so it never ships with an empty alt. Fall back to the spec.
        alt = escape(spec.get('alt') or ' '.join(filter(None, ['Chart:', spec.get('title', '')])), quote=True)
    wide_path = files['wide'][1]
    w, h = _image_size(wide_path)
    img = (f'<img src="{base}{wide_path.name}" alt="{alt}" width="{w}" height="{h}" '
           f'loading="lazy" decoding="async">')
    # Sources from the narrowest screen up. The browser takes the first whose media query matches.
    sources, scroll_w = '', w // 2
    for key, media in (('narrow', NARROW_MEDIA), ('mid', MID_MEDIA)):
        if key in files:
            path = files[key][1]
            sw, sh = _image_size(path)
            sources += f'<source media="{media}" srcset="{base}{path.name}" width="{sw}" height="{sh}">'
            if key == 'mid':
                scroll_w = sw // 2
    picture = f'<picture>{sources}{img}</picture>' if sources else img
    if not chart.has_narrow:
        # No narrow layout: on a narrow screen the figure scrolls sideways at the size the chart was drawn.
        picture = (f'<div class="chart-scroll" role="region" aria-label="Chart. Scrolls sideways on narrow screens." '
                   f'tabindex="0" style="--chart-w:{scroll_w}px">{picture}</div>')

    title, subtitle = spec.get('title', ''), spec.get('subtitle', '')
    head = ''
    if title or subtitle:
        head = '<figcaption class="chart-head">'
        if title:
            head += f'<strong class="chart-title">{escape(title)}</strong>'
        if subtitle:
            head += f'<span class="chart-sub">{escape(subtitle)}</span>'
        head += '</figcaption>'
    notes = [escape(n) for n in (spec.get('caption', ''), spec.get('source', '')) if n]
    if extra_note:
        notes.append(extra_note)
    note = f'<p class="chart-note">{" ".join(notes)}</p>' if notes else ''
    table = data_table_html(spec, chart.template) if chart.template in TABLE_TEMPLATES else ''
    details = ''
    if table:
        details = ('<details class="chart-data"><summary>Data table</summary>'
                   f'<div class="chart-tbl" role="region" aria-label="Chart data" tabindex="0">{table}</div></details>')
    cls = f'chart chart--{chart.template}' + ('' if chart.has_narrow else ' chart--scroll')
    return f'<figure class="{cls}">{head}{picture}{note}{details}</figure>'


_warned: set = set()

# An image alone in a paragraph (with an optional italic caption), alone in a link, or bare.
_IMG_RE = re.compile(
    r'<p>\s*(?P<p_img><img\b[^>]*>)\s*(?:<br\s*/?>\s*)?(?:<em>(?P<em>.*?)</em>)?\s*</p>'
    r'|<a\b[^>]*>\s*(?P<a_img><img\b[^>]*>)\s*</a>'
    r'|(?P<img><img\b[^>]*>)',
    re.DOTALL)


def chart_figures(html: str, media_dir: Path, url_prefix: str = '', kind: str = 'article') -> str:
    """Swap chart images in rendered body HTML for their themed site variants.

    Each ``<img>`` whose file has current variants becomes a ``<figure class="chart">``:
    a ``<picture>`` (narrow source up to 640 px, a column-width source up to 1240 px for
    charts in a wide breakout, wide ``<img>`` with dimensions, lazy loading, and the
    original alt text), a caption built from the spec's title and
    subtitle, the spec's caption as a note, and a data table when the spec has numbers.
    An image alone in a ``<p>`` or an ``<a>`` is replaced together with that wrapper.

    An image whose variants are missing or stale is left as it is, with a warning.
    Images listed under ``plates`` in ``charts/spec-map.yaml`` (charts with no spec)
    get a ``data-plate`` attribute so the page can frame them on purpose
    (``data-plate="clear"`` when the image has see-through areas). The styles for
    both are in ``web/css/charts.css``.

    Args:
        html: Rendered body HTML. Image ``src`` values read ``<url_prefix>media/<file>``,
            with JPG and PNG names already rewritten to ``.webp``.
        media_dir: The post's or article's ``media/`` folder in ``content/``.
        url_prefix: What comes before ``media/`` in the image URLs. Empty for page-relative URLs.
        kind: 'article' or 'post'. Charts of the other kind are ignored.

    Returns:
        The HTML with chart images replaced.
    """
    media_dir = Path(media_dir).resolve()
    by_stem = {c.stem: c for c in discover_charts() if c.kind == kind and c.media_dir.resolve() == media_dir}
    slug = worlds.world_key(media_dir.parent.name)
    plates = {key.split('/', 1)[1] for key in plate_images() if key.split('/', 1)[0] == slug} if kind == 'article' else set()
    if not by_stem and not plates:
        return html
    src_re = re.compile(r'\ssrc="' + re.escape(url_prefix) + r'media/([^"/]+)"')

    def _replace(m: 're.Match') -> str:
        tag = m.group('p_img') or m.group('a_img') or m.group('img')
        src = src_re.search(tag)
        if not src:
            return m.group(0)
        name = src.group(1)
        chart = by_stem.get(Path(name).stem)
        if chart is None:
            if Path(name).stem in plates and 'data-plate' not in tag:
                source = _plate_source(media_dir, name)
                mark = ' data-plate="clear"' if source and _has_clear_areas(source) else ' data-plate'
                return m.group(0).replace(tag, tag[:4] + mark + tag[4:], 1)
            return m.group(0)
        if not is_current(chart):
            if chart not in _warned:
                _warned.add(chart)
                logger.warning('No current site variant for %s. Run: uv run python web/charts.py', chart.label)
            return m.group(0)
        alt = re.search(r'\salt="([^"]*)"', tag)
        return _figure_html(chart, alt.group(1) if alt else '', url_prefix, m.group('em') or '')

    return _IMG_RE.sub(_replace, html)


# ============================================================
# CLI
# ============================================================

def main(argv: Optional[List[str]] = None) -> int:
    """Render stale chart variants, or list them with ``--check``."""
    parser = argparse.ArgumentParser(description='Render site variants of the renderer charts.')
    parser.add_argument('--check', action='store_true', help='List stale charts without rendering. Exit 1 if any.')
    parser.add_argument('--all', action='store_true', help='Render every variant again.')
    parser.add_argument('--only', default='', help='Only charts whose path contains this text.')
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')

    charts = [c for c in discover_charts() if args.only in c.label]
    articles = sum(1 for c in charts if c.kind == 'article')
    print(f'{len(charts)} charts with a spec ({articles} in articles, {len(charts) - articles} in posts).')
    if args.check:
        stale = [c for c in charts if not is_current(c)]
        for c in stale:
            print(f'  stale  {c.label}')
        orphans = [f for c in charts for f in _stale_files(c)]
        for f in orphans:
            print(f'  old    {f.relative_to(CONTENT_DIR)}')
        if stale:
            print(f'{len(stale)} stale. Run: uv run python web/charts.py')
            return 1
        print('All chart variants are current.')
        return 0
    return 1 if render(charts, force=args.all) else 0


if __name__ == '__main__':
    sys.exit(main())
