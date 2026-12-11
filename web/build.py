#!/usr/bin/env python3
"""Static site builder for the post archive, the essays, and the personal pages.

Reads markdown from content/ (posts, articles, cv.md, now.md, work.md) and writes
a static HTML site. The home page and each essay take the essay's "world"; every
other page takes the house world (see web/worlds.py and config/worlds.yaml).

Site identity is configured in config/site.yaml (see config/site.yaml.example).

Usage: python web/build.py
"""

import hashlib
import json
import math
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from email.utils import format_datetime as _fmt_rfc2822
from html import escape, unescape
from pathlib import Path
from typing import Optional
from urllib.parse import quote, urlparse

import markdown
import yaml
from dotenv import load_dotenv
from PIL import Image, ImageOps
from slugify import slugify

# charts.py and worlds.py sit next to this file. Put this folder on the path so they also
# resolve when another package imports this module as `web.build` (the scraper does).
sys.path.insert(0, str(Path(__file__).resolve().parent))

import charts  # noqa: E402
import worlds  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / '.env')

# ============================================================
# Brand constants
# ============================================================

# Company names always render in their own brand color — never change without explicit consent.
# Tribe AI: #65d9ee is Tribe's --color-brand (the blue). It replaced Tribe's accent orange
# (#ff7c0f) on 2026-12-09 at João's request.
# Valispace: #eeaf30 is the amber of its logo and site CSS, read from its site on 2026-12-09.
# Altium: #171719 is the near-black grey of its site header, with white text. João chose it on
# 2026-12-10 over the gold of the logo (#aa9660), which sat too close to the house mustard.
BRAND_COLORS = {
    'BRIDGE IN': '#cc0000',
    'Tribe AI': '#65d9ee',
    'Valispace': '#eeaf30',
    'Altium': '#171719',
}

# Text color on a brand chip, for the brands where _chip_ink() would pick a poor tone.
# Dark brown on the amber (8.5:1), and white on Altium's grey (17:1).
BRAND_INK = {
    'Valispace': '#2a1c00',
    'Altium': '#ffffff',
}

# Longest name first, so a name containing another is matched whole. The lookarounds keep
# a name inside a longer word, a path, or a domain (Valispace.com) as plain text.
_BRAND_RE = re.compile(
    r'(?<!\w)(?<!\w/)(?:'
    + '|'.join(re.escape(n) for n in sorted(BRAND_COLORS, key=len, reverse=True))
    + r')(?!\w|\.\w)'
)
_HTML_TAG_RE = re.compile(r'(<[^>]*>)')
_HTML_TAG_NAME_RE = re.compile(r'</?\s*([a-zA-Z][\w-]*)')
# Text inside these elements is code or metadata, so brand names in it stay plain.
_BRAND_SKIP_TAGS = frozenset(('code', 'pre', 'script', 'style', 'svg', 'title', 'textarea', 'option'))


# ============================================================
# Configuration
# ============================================================

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / 'content' / 'posts'
CV_FILE = ROOT / 'content' / 'cv.md'
CV_PDF = ROOT / 'content' / 'cv_joaofogoncalves.pdf'
NOW_FILE = ROOT / 'content' / 'now.md'
WORK_FILE = ROOT / 'content' / 'work.md'
ARTICLES_DIR = ROOT / 'content' / 'articles'
WEB_DIR = Path(__file__).resolve().parent
# SITE_DIST overrides the output directory, for example to build two variants side by side.
DIST_DIR = Path(os.environ['SITE_DIST']).resolve() if os.environ.get('SITE_DIST') else WEB_DIR / 'dist'
CSS_SRC = WEB_DIR / 'css'
JS_SRC = WEB_DIR / 'js'
IMG_SRC = WEB_DIR / 'img'

SITE_CONFIG_FILE = ROOT / 'config' / 'site.yaml'

def _load_site_config() -> dict:
    """Load site identity from config/site.yaml, falling back to env vars."""
    cfg = {}
    if SITE_CONFIG_FILE.exists():
        cfg = yaml.safe_load(SITE_CONFIG_FILE.read_text(encoding='utf-8')) or {}
    return {
        'site_name': cfg.get('site_name', os.environ.get('SITE_NAME', 'My Site')),
        'site_description': cfg.get('site_description', os.environ.get('SITE_DESCRIPTION', '')),
        'linkedin': cfg.get('linkedin', ''),
        'github': cfg.get('github', ''),
        'twitter': cfg.get('twitter', ''),
        'twitter_handle': cfg.get('twitter_handle', ''),
        'substack': cfg.get('substack', ''),
        'hero_title': cfg.get('hero_title', cfg.get('site_name', 'My Site')),
        'hero_proof': cfg.get('hero_proof', ''),
        'show_hero_stats': bool(cfg.get('show_hero_stats', True)),
        'footer_text': cfg.get('footer_text', cfg.get('site_name', 'My Site')),
        'speaking_text': cfg.get('speaking_text', ''),
        'thesis': cfg.get('thesis', ''),
        'newsletter_url': cfg.get('newsletter_url', ''),
        'featured_posts': cfg.get('featured_posts', []) or [],
        'topics': cfg.get('topics', []) or [],
        'tag_aliases': {
            str(k).strip().lower(): str(v).strip().lower()
            for k, v in (cfg.get('tag_aliases') or {}).items()
        },
    }

SITE = _load_site_config()
SITE_NAME = SITE['site_name']
# The top bar shows this shorter form on phones. Default: the first word of the name.
SITE_SHORT_NAME = (SITE.get('site_short_name') or SITE_NAME.split()[0]).strip()
SITE_URL = os.environ.get('SITE_URL', '').rstrip('/')
SITE_DESCRIPTION = SITE['site_description']
LINKEDIN = SITE['linkedin']
GITHUB = SITE['github']
TWITTER = SITE['twitter']
TWITTER_HANDLE = SITE['twitter_handle']
SUBSTACK = SITE['substack']

md_renderer = markdown.Markdown(
    extensions=['fenced_code', 'codehilite', 'tables', 'smarty', 'md_in_html'],
    extension_configs={
        'codehilite': {
            'css_class': 'highlight',
            'guess_lang': False,
            'linenums': False,
        },
    },
    output_format='html',
)


def _asset_hash(path: Path, length: int = 8) -> str:
    """Return a short SHA-256 hash of a file's contents for cache-busting."""
    if not path.exists():
        return '0'
    return hashlib.sha256(path.read_bytes()).hexdigest()[:length]


def minify_css(text: str) -> str:
    """Lightweight CSS minifier — strip comments and collapse whitespace."""
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\s*([{}:;,])\s*', r'\1', text)
    text = text.replace(';}', '}')
    return text.strip()


def autolink_urls(html: str) -> str:
    """Convert bare URLs in HTML text nodes into clickable links."""
    def replace_url(m):
        prefix = m.group(1)
        url = m.group(2)
        # Skip if already inside an href or src attribute
        if prefix in ('="', "='"):
            return m.group(0)
        return f'{prefix}<a href="{url}" target="_blank" rel="noopener">{url}</a>'

    return re.sub(
        r'(="|=\'|>|^|\s)(https?://[^\s<>"\']+)',
        replace_url,
        html
    )


def externalize_links(html: str) -> str:
    """Add target="_blank" rel="noopener" to external <a> tags that lack it."""
    def repl(m):
        attrs = m.group(1)
        if 'target=' in attrs:
            return m.group(0)
        # Preserve existing rel (e.g. rel="nofollow") and append noopener
        if 'rel=' in attrs:
            new_attrs = re.sub(
                r'rel=(["\'])([^"\']*)\1',
                lambda r: f'rel={r.group(1)}{r.group(2)} noopener{r.group(1)}' if 'noopener' not in r.group(2) else r.group(0),
                attrs,
            )
            return f'<a{new_attrs} target="_blank">'
        return f'<a{attrs} target="_blank" rel="noopener">'

    return re.sub(r'<a([^>]*\shref="https?://[^"]*"[^>]*)>', repl, html)


def expand_wide_fences(md_text: str) -> str:
    """Convert `::: wide` / `::: full` / `:::` fences into div wrappers.

    Used in articles to opt inline images or tables out of the 720px content
    column. Inner markdown is processed via the `md_in_html` extension.
    """
    pattern = re.compile(
        r'^:::[ \t]*(wide|full)[ \t]*\r?\n(.*?)\r?\n^:::[ \t]*\r?\n?',
        re.DOTALL | re.MULTILINE,
    )
    def repl(m):
        cls = m.group(1)
        inner = m.group(2)
        return f'<div class="breakout breakout--{cls}" markdown="1">\n\n{inner}\n\n</div>\n'
    return pattern.sub(repl, md_text)


# ============================================================
# Post Parsing
# ============================================================

def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split YAML frontmatter from markdown content."""
    if not text.startswith('---'):
        return {}, text
    parts = text.split('---', 2)
    if len(parts) < 3:
        return {}, text
    fm = yaml.safe_load(parts[1]) or {}
    content = parts[2].strip()
    return fm, content


def clean_content(content: str) -> str:
    """Remove noise from post content for rendering."""
    # Remove the date heading (# Month DD, YYYY)
    content = re.sub(r'^#\s+\w+\s+\d{1,2},\s+\d{4}\s*\n', '', content)

    # Remove raw hashtag lines (hashtag\n#Tag patterns)
    content = re.sub(r'(?m)^hashtag\s*\n', '', content)

    # Remove standalone hashtag lines like "#AI " that were part of raw format
    # But keep the **Hashtags:** line and ## headings
    content = re.sub(r'(?m)^#(?!#)(\w+)\s*$', '', content)

    # Remove the **Hashtags:** line (we show tags separately)
    content = re.sub(r'\*\*Hashtags?:\*\*[^\n]*\n?', '', content)

    # Remove the "View original post" link at the bottom (we add our own)
    content = re.sub(r'\[View original post on LinkedIn\]\([^)]+\)\s*$', '', content)

    # Remove trailing separators
    content = re.sub(r'---\s*$', '', content.rstrip())

    # Clean up excessive blank lines
    content = re.sub(r'\n{3,}', '\n\n', content)

    return content.strip()


def extract_title(content: str) -> str:
    """Get the first meaningful line as the post title."""
    # Remove date heading first
    text = re.sub(r'^#\s+\w+\s+\d{1,2},\s+\d{4}\s*\n', '', content)

    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        # Skip markdown headings that are just "Media" or formatting
        if line.startswith('## ') and line.strip('# ').lower() in ('media', 'repost'):
            continue
        if line.startswith('---'):
            continue
        if line.startswith('!['):
            continue
        if line.startswith('hashtag'):
            continue
        if line.startswith('#') and not line.startswith('## '):
            # A hashtag line like #AI
            continue
        if line.startswith('**Hashtags'):
            continue
        if line.startswith('[View original'):
            continue
        # Strip markdown bold/italic
        clean = re.sub(r'[*_`]', '', line)
        # Strip repost emoji
        clean = clean.replace('🔄 Repost', '').strip()
        if clean:
            return clean[:120]
    return 'Untitled'


def extract_preview(content: str, max_chars: int = 250) -> str:
    """Extract preview text (first ~250 chars of body after title)."""
    text = re.sub(r'^#\s+\w+\s+\d{1,2},\s+\d{4}\s*\n', '', content)

    lines = []
    found_title = False
    for line in text.split('\n'):
        stripped = line.strip()
        if not stripped:
            if found_title:
                continue
            continue
        if not found_title:
            # Skip the title line
            if stripped.startswith('##') or stripped.startswith('![') or stripped.startswith('---'):
                continue
            if stripped.startswith('hashtag') or stripped.startswith('**Hashtag'):
                continue
            if stripped.startswith('[View original'):
                continue
            found_title = True
            continue
        # Now collect body lines
        if stripped.startswith('##') or stripped.startswith('![') or stripped.startswith('---'):
            break
        if stripped.startswith('hashtag') or stripped.startswith('**Hashtag'):
            break
        if stripped.startswith('[View original'):
            break
        if stripped.startswith('#') and len(stripped) < 30:
            continue  # likely a hashtag
        clean = re.sub(r'[*_`]', '', stripped)
        if clean:
            lines.append(clean)
        if len(' '.join(lines)) > max_chars:
            break

    preview = ' '.join(lines)
    if len(preview) > max_chars:
        preview = preview[:max_chars].rsplit(' ', 1)[0] + '...'
    return preview


def has_media(post_dir: Path) -> list[str]:
    """Return list of renderable media filenames in post's media/ dir.

    Excludes non-renderable build artifacts like chart spec JSON files.
    """
    media_dir = post_dir / 'media'
    if not media_dir.exists():
        return []
    renderable_exts = ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.mp4', '.mov', '.svg')
    return [
        f.name for f in sorted(media_dir.iterdir())
        if f.is_file() and f.suffix.lower() in renderable_exts
    ]


def canonical_tags(tags: list) -> list[str]:
    """Map tags through ``tag_aliases`` in site.yaml and drop duplicates.

    Args:
        tags: Tags as written in frontmatter.

    Returns:
        The tags with each alias replaced by its canonical tag, in the original
        order, with repeats (compared in lowercase) removed.
    """
    aliases = SITE.get('tag_aliases', {})
    seen: set[str] = set()
    result: list[str] = []
    for tag in tags or []:
        tag = str(tag)
        tag = aliases.get(tag.lower(), tag)
        if tag.lower() in seen:
            continue
        seen.add(tag.lower())
        result.append(tag)
    return result


def parse_all_posts() -> list[dict]:
    """Scan all posts, parse, filter to original + article."""
    posts = []

    for post_file in POSTS_DIR.rglob('post.md'):
        text = post_file.read_text(encoding='utf-8')
        fm, content = parse_frontmatter(text)

        post_type = fm.get('post_type', '')
        if post_type not in ('original', 'article'):
            continue

        date_val = fm.get('date', '')
        if hasattr(date_val, 'strftime'):
            date_str = date_val.strftime('%Y-%m-%d')
        else:
            date_str = str(date_val)

        # Build the slug from directory name
        post_dir = post_file.parent
        slug = post_dir.name
        year = date_str[:4]
        month = date_str[5:7]

        title = extract_title(content)
        preview = extract_preview(content)
        media_files = has_media(post_dir)

        # URL path for this post
        url_path = f'/posts/{year}/{month}/{slug}/'

        read_time = reading_time(content)

        try:
            mtime_iso = datetime.fromtimestamp(
                post_file.stat().st_mtime, tz=timezone.utc
            ).date().isoformat()
        except Exception:
            mtime_iso = date_str
        date_modified = mtime_iso if mtime_iso > date_str else date_str

        word_count = len(content.split())

        posts.append({
            'date': date_str,
            'date_modified': date_modified,
            'year': year,
            'month': month,
            'slug': slug,
            'title': title,
            'description': str(fm.get('description', '') or '').strip(),
            'preview': preview,
            'reading_time': read_time,
            'word_count': word_count,
            'tags': canonical_tags(fm.get('tags', []) or []),
            'post_type': post_type,
            'post_url': fm.get('post_url', ''),
            'x_url': fm.get('x_url', ''),
            'substack_note_url': fm.get('substack_note_url', ''),
            'url': url_path,
            'media': media_files,
            'source_dir': str(post_dir),
            'content': content,
            'reactions': int(fm.get('reactions', 0) or 0),
            'comments': int(fm.get('comments', 0) or 0),
            'source_urls': fm.get('source_urls') or [],
            'media_descriptions': fm.get('media_descriptions') or {},
        })

    # Sort by date descending
    posts.sort(key=lambda p: p['date'], reverse=True)
    return posts


def parse_all_articles() -> list[dict]:
    """Scan articles/ directory, parse article.md files."""
    if not ARTICLES_DIR.exists():
        return []
    articles = []

    for article_file in ARTICLES_DIR.rglob('article.md'):
        text = article_file.read_text(encoding='utf-8')
        fm, content = parse_frontmatter(text)

        title = fm.get('title', 'Untitled')
        subtitle = fm.get('subtitle', '')

        date_val = fm.get('date', '')
        if hasattr(date_val, 'strftime'):
            date_str = date_val.strftime('%Y-%m-%d')
        else:
            date_str = str(date_val)

        article_dir = article_file.parent
        slug = article_dir.name
        year = date_str[:4]
        month = date_str[5:7]

        # Preview from first paragraph of content
        preview = ''
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#') or line.startswith('!'):
                continue
            preview = re.sub(r'[*_`\[\]]', '', line)[:250]
            break

        media_files = has_media(article_dir)
        hero_image = fm.get('hero_image', '')

        # Reading time from frontmatter or computed
        rt = fm.get('reading_time')
        if rt:
            read_time = f'{rt} min read'
        else:
            read_time = reading_time(content)

        # Draft handling: drafts get an obfuscated URL and are excluded from
        # listings, feeds, sitemap, and topics. The token is stable per article
        # so review links don't change between builds.
        is_draft = bool(fm.get('draft', False))
        draft_token = ''
        if is_draft:
            explicit = fm.get('draft_token', '')
            if explicit:
                draft_token = str(explicit).strip()
            else:
                draft_token = hashlib.sha256(slug.encode('utf-8')).hexdigest()[:16]
            url_path = f'/articles/drafts/{draft_token}/'
        else:
            url_path = f'/articles/{year}/{month}/{slug}/'

        # dateModified from file mtime if newer than the publish date
        try:
            mtime_iso = datetime.fromtimestamp(
                article_file.stat().st_mtime, tz=timezone.utc
            ).date().isoformat()
        except Exception:
            mtime_iso = date_str
        date_modified = mtime_iso if mtime_iso > date_str else date_str

        word_count = len(content.split())

        articles.append({
            'date': date_str,
            'date_modified': date_modified,
            'year': year,
            'month': month,
            'slug': slug,
            'title': title,
            'subtitle': subtitle,
            'description': str(fm.get('description', '') or '').strip(),
            'preview': preview,
            'reading_time': read_time,
            'word_count': word_count,
            'tags': canonical_tags(fm.get('tags', []) or []),
            'substack_url': fm.get('substack_url', ''),
            'hero_image': hero_image,
            'url': url_path,
            'media': media_files,
            'source_dir': str(article_dir),
            'content': content,
            'draft': is_draft,
            'draft_token': draft_token,
        })

    articles.sort(key=lambda a: a['date'], reverse=True)
    return articles


# ============================================================
# HTML Templates
# ============================================================

_WORLD_FONTS_URL = (
    'https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&'
    'family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600&'
    'family=JetBrains+Mono:wght@400;500&'
    'family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&display=swap'
)

# Fonts for every page. Archivo's width axis drives the display type.
WORLD_FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    f'<link rel="stylesheet" href="{_WORLD_FONTS_URL}">'
)


def ga_snippet() -> str:
    """Return deferred Google Analytics snippet (loads after page is interactive)."""
    ga_id = os.environ.get('GA_MEASUREMENT_ID', '').strip()
    if not ga_id:
        return ''
    return (
        f'<script>\n'
        f'  window.addEventListener("load", function() {{\n'
        f'    setTimeout(function() {{\n'
        f'      var s = document.createElement("script");\n'
        f'      s.src = "https://www.googletagmanager.com/gtag/js?id={ga_id}";\n'
        f'      document.head.appendChild(s);\n'
        f'      s.onload = function() {{\n'
        f'        window.dataLayer = window.dataLayer || [];\n'
        f'        function gtag(){{dataLayer.push(arguments);}}\n'
        f"        gtag('js', new Date());\n"
        f"        gtag('config', '{ga_id}');\n"
        f'      }};\n'
        f'    }}, 100);\n'
        f'  }});\n'
        f'  </script>'
    )


FAVICON = (
    '<link rel="icon" type="image/x-icon" href="{prefix}img/favicon.ico">\n'
    '  <link rel="icon" type="image/png" sizes="192x192" href="{prefix}img/favicon-192.png">\n'
    '  <link rel="apple-touch-icon" href="{prefix}img/apple-touch-icon.png">'
)


def reading_time(text: str) -> str:
    """Estimate reading time from word count."""
    words = len(text.split())
    minutes = max(1, round(words / 230))
    return f'{minutes} min read'


def og_tags(title: str, description: str = '', og_type: str = 'website',
            og_image: str = '', depth: int = 0, large_image: bool = False,
            canonical_url: str = '') -> str:
    """Generate Open Graph and Twitter Card meta tags.

    `large_image` switches the Twitter card to summary_large_image — use it
    whenever the og_image is a real hero (not the default headshot fallback).
    """
    prefix = '../' * depth
    desc = escape(description or SITE_DESCRIPTION)
    has_real_image = bool(og_image)
    # `og_image` is a site-root path. The fallback is too when the URL gets a host, so
    # the absolute URL carries no "../" segments; without SITE_URL it stays page-relative.
    img = og_image or ('img/headshot.jpg' if SITE_URL else f'{prefix}img/headshot.jpg')
    if SITE_URL and not img.startswith('http'):
        img = f'{SITE_URL}/{img.lstrip("/")}'
    card_type = 'summary_large_image' if (large_image and has_real_image) else 'summary'
    lines = [
        f'<meta property="og:title" content="{escape(title)}">',
        f'<meta property="og:description" content="{desc}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:image" content="{img}">',
    ]
    if large_image and has_real_image:
        # Standard hero dims used by /article (1440×900). Helps platforms that
        # respect og:image:width/height for layout decisions.
        lines.append('<meta property="og:image:width" content="1440">')
        lines.append('<meta property="og:image:height" content="900">')
    if canonical_url:
        lines.append(f'<meta property="og:url" content="{canonical_url}">')
    lines.append(f'<meta name="twitter:card" content="{card_type}">')
    lines.append(f'<meta name="twitter:site" content="{TWITTER_HANDLE}">')
    if has_real_image:
        lines.append(f'<meta name="twitter:image" content="{img}">')
    if SITE_URL:
        lines.append(f'<meta property="og:site_name" content="{SITE_NAME}">')
    return '\n  '.join(lines)


def head_html(title: str, world_css: list, theme_color: str, depth: int = 0,
              extra_head: str = '', description: str = '', og_type: str = 'website',
              og_image: str = '', jsonld: str = '', noindex: bool = False,
              large_image: bool = False, canonical_path: str = '') -> str:
    """Generate <head> with proper relative paths.

    `world_css` lists the stylesheet file names from web/css to load, in order,
    for example ['chrome.css', 'essay.css']. The world fonts load before them.
    `theme_color` sets the browser UI color.

    `canonical_path` is the site-root-relative path of the current page
    (e.g. "/articles/2026/05/foo/"). When SITE_URL is set, it produces a
    <link rel="canonical"> and a matching og:url.
    """
    prefix = '../' * depth
    ga = ga_snippet()
    desc = escape(description or SITE_DESCRIPTION)
    canonical_url = ''
    canonical_link = ''
    if SITE_URL and canonical_path:
        canonical_url = f'{SITE_URL}{canonical_path}'
        canonical_link = f'<link rel="canonical" href="{canonical_url}">'
    og = og_tags(title, description, og_type, og_image, depth,
                 large_image=large_image, canonical_url=canonical_url)
    rss_link = f'<link rel="alternate" type="application/rss+xml" title="{escape(SITE_NAME)}" href="{prefix}feed.xml">'
    robots = '<meta name="robots" content="noindex, nofollow">' if noindex else ''
    styles = WORLD_FONTS + ''.join(
        f'<link rel="stylesheet" href="{prefix}css/{name}?v={asset_ver("css", name)}">'
        for name in world_css)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="{theme_color}">
  <title>{escape(title)} — {SITE_NAME}</title>
  <meta name="description" content="{desc}">
  {robots}
  {canonical_link}
  {FAVICON.format(prefix=prefix)}
  {rss_link}
  {og}
  {ga}
  {styles}
  {extra_head}
  {jsonld}
</head>'''


def _has_public_articles() -> bool:
    """True if at least one non-draft article.md exists."""
    if not ARTICLES_DIR.exists():
        return False
    for f in ARTICLES_DIR.rglob('article.md'):
        try:
            fm, _ = parse_frontmatter(f.read_text(encoding='utf-8'))
            if not fm.get('draft', False):
                return True
        except Exception:
            continue
    return False


def world_menu_html(depth: int = 0) -> str:
    """Return the full-page menu. ``site_bar_html()`` places it after the top bar."""
    prefix = '../' * depth
    entries = [('About', f'{prefix}about/')]
    if WORK_FILE.exists():
        entries.append(('Projects', f'{prefix}projects/'))
    if _has_public_articles():
        entries.append(('Articles', f'{prefix}articles/'))
    entries.append(('Posts', f'{prefix}posts/'))
    if NOW_FILE.exists():
        entries.append(('Now', f'{prefix}now/'))
    if SITE.get('newsletter_url'):
        entries.append(('Subscribe', SITE['newsletter_url']))
    socials = [(label, href) for label, href in (
        ('LinkedIn', LINKEDIN), ('GitHub', GITHUB), ('X', TWITTER), ('Substack', SUBSTACK),
        ('RSS', f'{prefix}feed.xml')) if href]
    return worlds.menu_html(SITE_NAME, prefix or './', entries, socials, 'Lisbon', short_name=SITE_SHORT_NAME)


def site_bar_html(depth: int = 0, skip_href: str = '#main', skip_label: str = 'Skip to content',
                  extra: str = '', panel: str = '') -> str:
    """Return the skip link, the top bar, and the full-page menu. Every page starts with it.

    The bar is the same on the home page, essays, and house pages: the site name at
    the left, the JG monogram centered, and the round menu button at the right. It
    stays on screen while the page scrolls. Markup comes from ``worlds.bar_html()``;
    styles and behavior are in ``css/chrome.css`` and ``js/chrome.js``, which the page
    must load. The menu needs JavaScript. Without it the bar links to ``#site-nav``,
    the plain site links in the page footer.

    A section that sets ``data-bar="name"`` changes the bar's colors while it is under
    the bar: ``chrome.js`` writes the name to the bar's ``data-over`` attribute, and
    the page's CSS maps it to ``--tb-bg`` and ``--tb-fg``.

    Args:
        depth: Directory depth of the page below the site root.
        skip_href: Target of the skip link.
        skip_label: Text of the skip link.
        extra: HTML placed left of the menu button, for example the essay's progress chip.
        panel: HTML placed after the bar's row, for example the panel the chip opens.
    """
    home = '../' * depth or './'
    return (
        f'<a class="skip" href="{skip_href}">{escape(skip_label)}</a>\n'
        f'{worlds.bar_html(SITE_NAME, home, extra=extra, panel=panel, short_name=SITE_SHORT_NAME)}\n'
        f'{world_menu_html(depth)}')


def footer_links(depth: int = 0, home: bool = True) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Return the footer links every page family shows: the site's pages, then the social links.

    The full-page menu needs JavaScript, so each footer carries plain links to every
    part of the site. The three footers (home, essay, house) build from this list, so
    they stay the same.

    Args:
        depth: Directory depth of the page below the site root.
        home: Include the link to the home page. The home page itself leaves it out.

    Returns:
        Two lists of ``(label, href)``. An href that starts with ``http`` is external.
    """
    prefix = '../' * depth
    pages = [('Home', prefix or './')] if home else []
    pages.append(('About', f'{prefix}about/'))
    if WORK_FILE.exists():
        pages.append(('Projects', f'{prefix}projects/'))
    if _has_public_articles():
        pages.append(('Articles', f'{prefix}articles/'))
    pages.append(('Posts', f'{prefix}posts/'))
    if SITE.get('topics'):
        pages.append(('Topics', f'{prefix}topics/'))
    if NOW_FILE.exists():
        pages.append(('Now', f'{prefix}now/'))
    if SITE.get('newsletter_url'):
        pages.append(('Subscribe', SITE['newsletter_url']))
    socials = [(label, href) for label, href in (
        ('LinkedIn', LINKEDIN), ('GitHub', GITHUB), ('X', TWITTER), ('Substack', SUBSTACK),
        ('RSS', f'{prefix}feed.xml')) if href]
    return pages, socials


def footer_link(label: str, href: str) -> str:
    """Return a footer anchor. External links open in a new tab."""
    ext = ' target="_blank" rel="noopener"' if href.startswith('http') else ''
    return f'<a href="{escape(href)}"{ext}>{escape(label)}</a>'


def asset_ver(kind: str, name: str) -> str:
    """Return a short content hash for a file in web/css or web/js, for cache-busting query strings."""
    return _asset_hash((CSS_SRC if kind == 'css' else JS_SRC) / name)


def compute_featured_posts(posts: list[dict], days: int = 90, top_n: int = 6) -> list[str]:
    """Rank posts by engagement score in the last `days` days, return top slug list.

    Score = reactions + (comments * 3). Comments weighted higher as a stronger signal.
    Only considers posts with at least some engagement data captured.
    """
    from datetime import date as _date, timedelta
    cutoff = (_date.today() - timedelta(days=days)).isoformat()
    candidates = [
        p for p in posts
        if p['date'] >= cutoff and (p['reactions'] > 0 or p['comments'] > 0)
    ]
    candidates.sort(key=lambda p: p['reactions'] + p['comments'] * 3, reverse=True)
    return [p['slug'] for p in candidates[:top_n]]


def update_site_yaml_featured(slugs: list[str]) -> None:
    """Overwrite the featured_posts list in config/site.yaml in-place."""
    if not SITE_CONFIG_FILE.exists():
        return
    text = SITE_CONFIG_FILE.read_text(encoding='utf-8')
    slug_lines = '\n'.join(f'  - "{s}"' for s in slugs)
    new_block = f'featured_posts:\n{slug_lines}'
    # Replace existing featured_posts block (handles both populated and empty list)
    text = re.sub(
        r'featured_posts:.*?(?=\n\S|\Z)',
        new_block,
        text,
        flags=re.DOTALL,
    )
    SITE_CONFIG_FILE.write_text(text, encoding='utf-8')


def jsonld_person() -> str:
    """Generate JSON-LD Person schema for the About page."""
    same_as = [u for u in [LINKEDIN, GITHUB, TWITTER] if u]
    data: dict = {
        '@context': 'https://schema.org',
        '@type': 'Person',
        'name': SITE_NAME,
        'description': SITE_DESCRIPTION,
        'url': SITE_URL or '/',
        'jobTitle': 'Engineering Leader',
        'knowsAbout': [
            'Agentic engineering', 'LLM orchestration', 'Multi-agent systems',
            'RAG', 'Context engineering', 'Forward-deployed engineering',
            'LLMOps', 'DevOps', 'Kubernetes', 'CI/CD', 'Production AI systems',
        ],
    }
    if same_as:
        data['sameAs'] = same_as
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def jsonld_article(post: dict, image_url: str = '') -> str:
    """Generate JSON-LD Article schema for a post or article page.

    Accepts an absolute `image_url` (the article hero or post media). When
    omitted, falls back to the site headshot so the schema still validates.
    """
    url = f'{SITE_URL}{post["url"]}' if SITE_URL else post['url']
    description = (
        post.get('description')
        or post.get('subtitle')
        or post.get('preview', '')
    )[:200]

    same_as = [u for u in [LINKEDIN, GITHUB, TWITTER] if u]
    author: dict = {
        '@type': 'Person',
        'name': SITE_NAME,
        'url': SITE_URL or '/',
    }
    if same_as:
        author['sameAs'] = same_as

    publisher: dict = {
        '@type': 'Person',
        'name': SITE_NAME,
        'url': SITE_URL or '/',
    }

    if not image_url and SITE_URL:
        image_url = f'{SITE_URL}/img/headshot.jpg'

    data: dict = {
        '@context': 'https://schema.org',
        '@type': 'Article',
        'headline': post['title'][:110],
        'description': description,
        'url': url,
        'datePublished': post['date'],
        'dateModified': post.get('date_modified', post['date']),
        'inLanguage': 'en',
        'mainEntityOfPage': {'@type': 'WebPage', '@id': url},
        'author': author,
        'publisher': publisher,
    }
    if image_url:
        data['image'] = image_url
    if post.get('word_count'):
        data['wordCount'] = post['word_count']
    if post.get('tags'):
        data['keywords'] = ', '.join(post['tags'])
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


_FAQ_HEADING_RE = re.compile(
    r'^##\s+(?:FAQ|Frequently asked questions|Common questions)\s*$',
    re.IGNORECASE | re.MULTILINE,
)


def _extract_faq_pairs(content: str) -> list[tuple[str, str]]:
    """Pull (question, answer) pairs out of a markdown FAQ section.

    Looks for a heading like `## FAQ` (or `## Frequently asked questions`)
    and treats every following H3 (`### …?`) as a question, with the
    paragraphs underneath it as the answer. Stops at the next H2.
    """
    match = _FAQ_HEADING_RE.search(content)
    if not match:
        return []

    section = content[match.end():]
    next_h2 = re.search(r'^##\s+\S', section, re.MULTILINE)
    if next_h2:
        section = section[:next_h2.start()]

    pairs: list[tuple[str, str]] = []
    current_q: Optional[str] = None
    answer_lines: list[str] = []

    def _flush() -> None:
        if current_q is None:
            return
        answer = '\n'.join(answer_lines).strip()
        # Strip markdown emphasis/links/inline-code lightly so the answer reads
        # cleanly when surfaced as a Google FAQ snippet.
        answer = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', answer)
        answer = re.sub(r'[*_`]', '', answer)
        if current_q and answer:
            pairs.append((current_q, answer))

    for line in section.split('\n'):
        h3 = re.match(r'^###\s+(.+?)\s*$', line)
        if h3:
            _flush()
            q = h3.group(1).strip()
            current_q = q if q.endswith('?') else None
            answer_lines = []
            continue
        if current_q is not None:
            answer_lines.append(line)
    _flush()

    return pairs


def jsonld_faq(content: str) -> str:
    """Generate FAQPage JSON-LD if the article has a recognizable FAQ section."""
    pairs = _extract_faq_pairs(content)
    if not pairs:
        return ''
    data = {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': [
            {
                '@type': 'Question',
                'name': q,
                'acceptedAnswer': {'@type': 'Answer', 'text': a},
            }
            for q, a in pairs
        ],
    }
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def generate_rss(articles: list[dict]) -> str:
    """Generate RSS 2.0 feed XML for the last 20 articles."""
    items_sorted = sorted(articles, key=lambda a: a['date'], reverse=True)
    base = SITE_URL or ''
    items = []
    for a in items_sorted[:20]:
        url = f'{base}{a["url"]}'
        try:
            dt = datetime.strptime(a['date'], '%Y-%m-%d').replace(tzinfo=timezone.utc)
            pub_date = _fmt_rfc2822(dt)
        except Exception:
            pub_date = a['date']

        cleaned = clean_content(a['content'])
        md_renderer.reset()
        content_html = md_renderer.convert(expand_wide_fences(cleaned))

        # Hero image and subtitle live in frontmatter, not the body, so they
        # don't reach RSS readers via the normal markdown render. Prepend them
        # to the description so feeds carry the same lead-in as the page.
        prefix_parts = []
        if a.get('hero_image'):
            prefix_parts.append(
                f'<p><img src="{_webp_name(a["hero_image"])}" alt=""></p>'
            )
        if a.get('subtitle'):
            prefix_parts.append(
                f'<p><em>{escape(a["subtitle"])}</em></p>'
            )
        content_html = ''.join(prefix_parts) + content_html

        content_html = _rewrite_img_to_webp(content_html)
        # Article URL ends with /, so relative media/foo.webp resolves correctly
        content_html = _absolutize_img_src(content_html, url if url.endswith('/') else url + '/')
        # Escape CDATA end sequence within content
        content_html = content_html.replace(']]>', ']]]]><![CDATA[>')

        items.append(
            f'  <item>\n'
            f'    <title>{escape(a["title"])}</title>\n'
            f'    <link>{url}</link>\n'
            f'    <guid isPermaLink="true">{url}</guid>\n'
            f'    <pubDate>{pub_date}</pubDate>\n'
            f'    <description><![CDATA[{content_html}]]></description>\n'
            f'  </item>'
        )

    site_url = base or '/'
    feed_url = f'{base}/feed.xml' if base else '/feed.xml'
    items_xml = '\n'.join(items)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        '  <channel>\n'
        f'    <title>{escape(SITE_NAME)}</title>\n'
        f'    <link>{site_url}/</link>\n'
        f'    <description>{escape(SITE_DESCRIPTION)}</description>\n'
        '    <language>en</language>\n'
        f'    <atom:link href="{feed_url}" rel="self" type="application/rss+xml"/>\n'
        f'{items_xml}\n'
        '  </channel>\n'
        '</rss>'
    )


def generate_sitemap(posts: list[dict], articles: Optional[list[dict]] = None) -> str:
    """Generate sitemap.xml with all pages."""
    base = SITE_URL or ''
    static_pages = [
        (f'{base}/', '1.0', ''),
        (f'{base}/about/', '0.7', ''),
        (f'{base}/posts/', '0.8', ''),
    ]
    if articles:
        static_pages.append((f'{base}/articles/', '0.8', ''))
    # The pages build() writes only when their source exists.
    if WORK_FILE.exists():
        static_pages.append((f'{base}/projects/', '0.7', ''))
    if NOW_FILE.exists():
        static_pages.append((f'{base}/now/', '0.5', ''))
    if SITE.get('topics'):
        static_pages.append((f'{base}/topics/', '0.5', ''))
        for topic in SITE['topics']:
            static_pages.append((f'{base}/topics/{topic["slug"]}/', '0.5', ''))
    # One static archive page per year of posts (generate_posts_year_pages).
    for year in sorted({p['year'] for p in posts}, reverse=True):
        static_pages.append((f'{base}/posts/{year}/', '0.5', ''))
    url_entries = []
    for loc, priority, lastmod in static_pages:
        entry = f'  <url>\n    <loc>{loc}</loc>\n    <priority>{priority}</priority>\n  </url>'
        url_entries.append(entry)
    for p in posts:
        loc = f'{base}{p["url"]}'
        entry = (
            f'  <url>\n'
            f'    <loc>{loc}</loc>\n'
            f'    <lastmod>{p["date"]}</lastmod>\n'
            f'    <priority>0.8</priority>\n'
            f'  </url>'
        )
        url_entries.append(entry)
    for a in (articles or []):
        loc = f'{base}{a["url"]}'
        entry = (
            f'  <url>\n'
            f'    <loc>{loc}</loc>\n'
            f'    <lastmod>{a["date"]}</lastmod>\n'
            f'    <priority>0.9</priority>\n'
            f'  </url>'
        )
        url_entries.append(entry)
    body = '\n'.join(url_entries)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{body}\n'
        '</urlset>'
    )


# ============================================================
# Page Generators
# ============================================================

def assign_post_topics(post: dict, topics: list[dict]) -> list[dict]:
    """Return topics that match this post's tags."""
    post_tags = {t.lower() for t in canonical_tags(post.get('tags', []))}
    return [
        t for t in topics
        if post_tags & {tag.lower() for tag in canonical_tags(t.get('tags') or [])}
    ]


# ---- House pages: Work, Now, Topics, and the Articles archive ----
# These pages share web/css/house-pages.css. Only they load it, through `styles=`.

_PAGES_CSS = 'house-pages.css'
# Ids the house shell and these pages use. An id made from content must not collide with them.
_PAGES_RESERVED_IDS = {'main', 'menu', 'menu-open', 'menu-close', 'site-nav', 'essays', 'posts',
                       'posts-more', 'posts-more-bar', 'now-topics'}
_PAGES_ARROW = '<span class="ar" aria-hidden="true">→</span>'
_plate_cache: dict = {}  # Small plate images already written to dist, keyed by world key.


def _pages_count(n: int, word: str) -> str:
    """Return a count with its noun, for example '1 essay' or '5 essays'."""
    return f'{n} {word}' if n == 1 else f'{n} {word}s'


def _pages_anchor(text: str, used: set) -> str:
    """Return a unique element id made from ``text`` and add it to ``used``."""
    base = slugify(text) or 'section'
    anchor, n = base, 2
    while anchor in used or anchor in _PAGES_RESERVED_IDS:
        anchor, n = f'{base}-{n}', n + 1
    used.add(anchor)
    return anchor


def _pages_jump_html(label: str, links: list[tuple[str, str, str]], aria: str, cls: str = '') -> str:
    """Return a row of small links after a label, or '' when there are no links.

    Args:
        label: Lead word of the row, for example 'On this page'.
        links: ``(href, text, small)`` per link. ``small`` is a number or count shown dimmed.
        aria: Accessible name of the ``<nav>``.
        cls: Extra classes. 'ruled' draws the head rule above the row, 'nums' puts ``small`` first,
            and 'end' sets the row apart at the end of a page.
    """
    if not links:
        return ''
    items = ''.join(
        f'<li><a class="tag" href="{escape(href)}">{escape(text)}'
        f'{" <i>" + escape(small) + "</i>" if small else ""}</a></li>'
        for href, text, small in links)
    classes = f'jump {cls}'.strip()
    return (f'<nav class="{classes}" aria-label="{escape(aria)}">'
            f'<p class="lbl"><b>{escape(label)}</b></p><ul>{items}</ul></nav>')


# ---- Now ----

def _now_badges(sections: list[tuple[str, str, str]]) -> str:
    """Return the section titles of now.md as a row of links to the sections.

    Args:
        sections: ``(number, title, anchor)`` per section, in page order.
    """
    return _pages_jump_html('On this page', [(f'#{anchor}', title, num) for num, title, anchor in sections],
                            'On this page', cls='nums nowjump')


def _now_updated(line: str) -> tuple[str, str]:
    """Split the "_Last updated: ..._" line of now.md into plain text and trailing links.

    Returns:
        The text before the first link, and the rest as inline HTML ('' when the line has no link).
    """
    raw = line.strip().strip('_').strip()
    parts = re.split(r'\s+[—–-]\s+(?=\[)', raw, maxsplit=1)
    md_renderer.reset()
    text = unescape(re.sub(r'<[^>]+>', '', md_renderer.convert(parts[0]))).strip()
    links = ''
    if len(parts) > 1:
        md_renderer.reset()
        inline = re.sub(r'^<p>|</p>$', '', md_renderer.convert(parts[1]).strip())
        links = externalize_links(inline).replace('<a ', '<a class="ext" ').replace(
            '</a>', ' <span aria-hidden="true">↗</span></a>')
    return text, links


def _now_section_html(num: str, title: str, anchor: str, text_md: str) -> str:
    """Render one section of now.md: its first paragraph as a large statement, the rest beside it."""
    body = house_md(text_md)
    m = re.match(r'\s*<p>(.*?)</p>\s*', body, re.DOTALL)
    lead, rest = (m.group(1), body[m.end():]) if m else ('', body)
    lead_html = f'<div class="nowl prose rv"><p>{lead}</p></div>' if lead else ''
    rest_html = f'<div class="prose rv" style="--d:.12s">{rest}</div>' if rest.strip() else ''
    solo = '' if lead_html and rest_html else ' solo'
    return (
        f'<section class="sec" id="{anchor}" aria-labelledby="h-{anchor}">\n'
        f'{house_section_head(num, title, f"h-{anchor}")}\n'
        f'<div class="nowb{solo}">{lead_html}{rest_html}</div>\n</section>')


def _now_topics_html(posts: list[dict], topics: list[dict], num: str) -> str:
    """Render the three topics with the most writing as a numbered section of the Now page.

    Returns '' when no topic has writing.
    """
    entries = sorted(_topic_entries(posts, topics), key=lambda e: len(e[1]) + len(e[2]), reverse=True)[:3]
    if not entries:
        return ''
    top = max(len(essays) + len(notes) for _, essays, notes in entries)
    rows = ''.join(
        _topic_row_html(i, topic, essays, notes, f'../topics/{topic["slug"]}/',
                        (len(essays) + len(notes)) / top, heading='h3')
        for i, (topic, essays, notes) in enumerate(entries, 1))
    return (
        '<section class="sec" id="now-topics" aria-labelledby="h-now-topics">\n'
        f'{house_section_head(num, "Topics", "h-now-topics")}\n'
        f'<ol class="tlist">{rows}</ol>\n'
        f'<div class="row"><a class="pill" href="../topics/">All topics {_PAGES_ARROW}</a></div>\n</section>')


def generate_now(posts: Optional[list[dict]] = None, topics: Optional[list[dict]] = None) -> str:
    """Generate the /now page from ``content/now.md`` in the house world.

    Layout: the page head carries the "Last updated" line. A row of links lists the
    sections. Each ``##`` section of now.md is a numbered section with its first
    paragraph set large and the rest beside it. The last section lists the three
    topics with the most writing. Without now.md the page shows a short placeholder.

    Args:
        posts: Short-form posts from ``parse_all_posts()``, for the topic counts.
        topics: Topics from site.yaml.

    Returns:
        The complete HTML document.
    """
    updated, updated_links, intro_html = '', '', ''
    blocks: list[tuple[str, str]] = []  # (title, markdown)
    if NOW_FILE.exists():
        _, content = parse_frontmatter(NOW_FILE.read_text(encoding='utf-8'))
        # The page head owns the title and the "Last updated" line, so both leave the body.
        content = re.sub(r'\A\s*# [^\n]*\n+', '', content, count=1)
        m = re.search(r'(?m)^_[Ll]ast updated[^_]*_\s*\n*', content)
        if m:
            updated, updated_links = _now_updated(m.group(0))
            content = content[:m.start()] + content[m.end():]
        sections = _parse_cv_sections(content)
        intro = sections.pop('_intro', '')
        if isinstance(intro, str) and intro.strip():
            intro_html = f'<div class="prose nowi rv">{house_md(intro)}</div>'
        blocks = list(sections.items())
    else:
        intro_html = ('<div class="prose nowi"><p>Add a <code>content/now.md</code> file to populate '
                      'this page.</p></div>')

    used: set = set()
    numbered = [(f'{i:02d}', title, _pages_anchor(title, used), text)
                for i, (title, text) in enumerate(blocks, 1)]
    sections_html = '\n'.join(_now_section_html(num, title, anchor, text) for num, title, anchor, text in numbered)
    topics_num = f'{len(numbered) + 1:02d}'
    topics_html = _now_topics_html(posts or [], topics or [], topics_num)

    jump = [(num, title, anchor) for num, title, anchor, _ in numbered]
    if topics_html:
        jump.append((topics_num, 'Topics', 'now-topics'))
    # Wide screens get the contents rail of the About page; phones keep the chips.
    rail = ''
    if jump:
        items = ''.join(f'<li><a href="#{anchor}"><span>{num}</span>{escape(title)}</a></li>'
                        for num, title, anchor in jump)
        rail = (f'<aside class="rail nowrail" aria-label="On this page">'
                f'{house_label("On this page", lead="Now")}<ol>{items}</ol></aside>')

    body = (
        f'{house_page_head("Now", "Now", updated, meta_html=updated_links)}\n'
        f'{_now_badges(jump)}\n'
        f'<div class="sheet">\n{rail}\n<div class="col">\n'
        f'<div class="pg">\n{intro_html}\n{sections_html}\n{topics_html}\n</div>\n</div>\n</div>')
    return house_page('Now', body, depth=1, description=f'What {SITE_NAME} is doing now.',
                      canonical_path='/now/', styles=(_PAGES_CSS,))


# ---- Topics ----

def _topic_items(topic: dict, posts: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return the public essays and the posts whose tags match ``topic``, each newest first."""
    essays = [a for a in _essay_sequence() if assign_post_topics(a, [topic])]
    notes = [p for p in posts if assign_post_topics(p, [topic])]
    return essays, notes


def _topic_entries(posts: list[dict], topics: list[dict]) -> list[tuple[dict, list[dict], list[dict]]]:
    """Return ``(topic, essays, notes)`` for every topic that has writing, in site.yaml order."""
    entries = []
    for topic in topics:
        essays, notes = _topic_items(topic, posts)
        if essays or notes:
            entries.append((topic, essays, notes))
    return entries


def _topic_counts(essays: list[dict], notes: list[dict]) -> str:
    """Return a topic's counts as text, for example '5 essays · 73 posts'."""
    parts = []
    if essays:
        parts.append(_pages_count(len(essays), 'essay'))
    if notes:
        parts.append(_pages_count(len(notes), 'post'))
    return ' · '.join(parts)


def _topic_row_html(index: int, topic: dict, essays: list[dict], notes: list[dict], href: str,
                    share: float, heading: str = 'h2') -> str:
    """Render a topic as a row that links to its page.

    The bar along the top of the row is as long as the topic's share of the writing.
    Each essay in the topic shows as its world mark.

    Args:
        index: Number of the row, starting at 1.
        topic: Topic dict from site.yaml (name, slug, description).
        essays: Essays in the topic.
        notes: Posts in the topic.
        href: Link to the topic page, relative to the current page.
        share: Length of the bar, 0 to 1.
        heading: Heading element for the topic name.
    """
    marks = ''.join(house_world_mark(worlds.get_world(a['slug'], a['title'])) for a in essays)
    marks_html = f'<span class="marks" aria-hidden="true">{marks}</span>' if marks else ''
    desc = topic.get('description', '')
    desc_html = f'<p class="td">{escape(desc)}</p>' if desc else ''
    return (
        f'<li class="topic rv" style="--w:{max(share, 0.04) * 100:.1f}%;--d:{(index - 1) * 0.06:.2f}s">'
        f'<a href="{escape(href)}"><span class="num" aria-hidden="true">{index:02d}</span>'
        f'<{heading} class="ht"><span>{escape(topic["name"])}</span></{heading}>{desc_html}'
        f'<p class="tc">{marks_html}<span class="lbl">{_topic_counts(essays, notes)}</span></p>'
        f'<span class="go" aria-hidden="true">→</span></a></li>')


def generate_topics_index(posts: list[dict], topics: list[dict]) -> str:
    """Generate the /topics/ index page in the house world.

    Layout: one row per topic that has writing, in site.yaml order, with its number,
    name, description, the world marks of its essays, and its counts. The bar on each
    row shows the topic's share of the writing.

    Args:
        posts: Short-form posts from ``parse_all_posts()``.
        topics: Topics from site.yaml.

    Returns:
        The complete HTML document.
    """
    entries = _topic_entries(posts, topics)
    top = max((len(essays) + len(notes) for _, essays, notes in entries), default=1)
    rows = ''.join(
        _topic_row_html(i, topic, essays, notes, f'{topic["slug"]}/', (len(essays) + len(notes)) / top)
        for i, (topic, essays, notes) in enumerate(entries, 1))
    list_html = (f'<ol class="tlist">{rows}</ol>' if rows
                 else '<p class="empty">No topic has writing yet.</p>')

    meta = [f'<b class="plain">{len(entries)}</b> {"topic" if len(entries) == 1 else "topics"}']
    if _essay_sequence():
        meta.append(f'<a class="lk" href="../articles/">{_pages_count(len(_essay_sequence()), "essay")}</a>')
    meta.append(f'<a class="lk" href="../posts/">{_pages_count(len(posts), "post")}</a>')

    description = f'Writing themes by {SITE_NAME}.'
    body = (
        f'{house_page_head("Topics", "Topics", description, meta_html=" · ".join(meta))}\n'
        f'<div class="pg first">\n{list_html}\n</div>')
    return house_page('Topics', body, depth=1, description=description, canonical_path='/topics/',
                      styles=(_PAGES_CSS,))


# A topic page shows its newest posts and keeps the rest behind one "Show all" button.
# The list is cut after a whole month, with about _TOPIC_POSTS_SHOWN posts showing and
# between _TOPIC_POSTS_MIN and _TOPIC_POSTS_MAX. When one month is too large for that,
# the cut falls inside it, at _TOPIC_POSTS_SHOWN.
_TOPIC_POSTS_SHOWN = 20
_TOPIC_POSTS_MIN = 12
_TOPIC_POSTS_MAX = 24
# A topic with fewer posts than this left over shows all of them.
_TOPIC_POSTS_MIN_REST = 6
# Hides the older posts and shows the button. Without JavaScript nothing is hidden. After
# the reveal, focus moves to the first post that appeared.
_TOPIC_MORE_SCRIPT = (
    '<script>(function(){var more=document.getElementById("posts-more"),'
    'bar=document.getElementById("posts-more-bar");if(!more||!bar)return;'
    'more.hidden=true;bar.hidden=false;'
    'bar.querySelector("button").addEventListener("click",function(){'
    'more.hidden=false;bar.remove();var a=more.querySelector("a");'
    'if(a)a.focus({preventScroll:true});});})();</script>')


def _topic_notes_html(notes: list[dict], depth: int) -> str:
    """Return a topic's posts as the rows of the Posts list, by month.

    The rows come from ``house_post_rows()``. They sit under the section heading, so the
    month headings are ``<h3>`` and the post titles ``<h4>``.

    A long list is cut near ``_TOPIC_POSTS_SHOWN`` posts, after a whole month when the
    months allow it. The older posts follow in a second list, which an inline script
    hides behind a "Show all" button. Without JavaScript both lists show.

    Args:
        notes: The topic's posts, newest first.
        depth: Directory depth of the page below the site root.
    """
    total = len(notes)
    per_month: dict = {}
    for p in notes:
        per_month[p['date'][:7]] = per_month.get(p['date'][:7], 0) + 1

    def rows(items: list[dict]) -> str:
        return house_post_rows(items, depth=depth, month_totals=per_month, heading_level=3)

    cut = 0
    while cut < total and cut < _TOPIC_POSTS_SHOWN:
        month_end = cut + per_month[notes[cut]['date'][:7]]
        if month_end > _TOPIC_POSTS_MAX:
            # This month does not fit. Stop before it, or inside it when too little shows yet.
            if cut < _TOPIC_POSTS_MIN:
                cut = _TOPIC_POSTS_SHOWN
            break
        cut = month_end
    if total - cut < _TOPIC_POSTS_MIN_REST:
        return f'<ol class="plist">{rows(notes)}</ol>'

    rest = rows(notes[cut:])
    if notes[cut - 1]['date'][:7] == notes[cut]['date'][:7]:
        # The cut is inside a month. Its heading is already in the first list.
        rest = re.sub(r'\A<li class="mon">.*?</li>\s*', '', rest, count=1, flags=re.DOTALL)
    return (
        f'<ol class="plist">{rows(notes[:cut])}</ol>\n'
        '<div class="tmore" id="posts-more-bar" hidden>'
        f'<p class="lbl">Showing the newest <b class="plain">{cut}</b> of {total} posts</p>'
        '<button class="pill" type="button" aria-expanded="false" aria-controls="posts-more">'
        f'Show all {total} posts <span class="ar" aria-hidden="true">↓</span></button></div>\n'
        f'<ol class="plist" id="posts-more">{rest}</ol>\n'
        f'{_TOPIC_MORE_SCRIPT}')


def generate_topic_page(topic: dict, posts: list[dict]) -> str:
    """Generate a /topics/{slug}/ page in the house world.

    Layout: a head with a link back to the index, the topic name, its description,
    and its counts. Then a numbered section of essays, each shown as a tile in its
    world, and a numbered section of posts by month, in the rows of the Posts
    list. A long list shows its newest months, and a button reveals the rest in
    place. A last row links to the other topics.

    Args:
        topic: Topic dict from site.yaml (name, slug, description, tags).
        posts: Short-form posts from ``parse_all_posts()``.

    Returns:
        The complete HTML document.
    """
    essays, notes = _topic_items(topic, posts)
    numbers = {a['slug']: i for i, a in enumerate(_essay_sequence(), 1)}

    blocks: list[tuple[str, str, str]] = []  # (anchor, title, body)
    if essays:
        tiles = ''.join(
            render_article_card(a, depth=2, number=numbers.get(a['slug'], 0), heading='h3', delay=(i % 3) * 0.06)
            for i, a in enumerate(essays))
        blocks.append(('essays', 'Essays', f'<ul class="sheetg">{tiles}</ul>'))
    if notes:
        blocks.append(('posts', 'Posts', _topic_notes_html(notes, depth=2)))

    sections_html = '\n'.join(
        f'<section class="sec" id="{anchor}" aria-labelledby="h-{anchor}">\n'
        f'{house_section_head(f"{i:02d}", title, f"h-{anchor}")}\n{body}\n</section>'
        for i, (anchor, title, body) in enumerate(blocks, 1))
    if not blocks:
        sections_html = '<p class="empty">No writing in this topic yet.</p>'

    counts = []
    if essays:
        counts.append(f'<a class="lk" href="#essays">{_pages_count(len(essays), "essay")}</a>')
    if notes:
        counts.append(f'<a class="lk" href="#posts">{_pages_count(len(notes), "post")}</a>')
    desc = topic.get('description', '')
    crumb = ('<p class="lbl top tcrumb"><a class="tback" href="../"><span class="ar" aria-hidden="true">←</span> '
             'Topics</a><i aria-hidden="true">·</i><a class="tback" href="../../articles/">Articles</a>'
             '<i aria-hidden="true">·</i><b>Topic</b></p>')
    head = house_page_head('Topic', topic['name'], desc, meta_html=' · '.join(counts),
                           label_html=crumb, cls='tphead')

    others = [
        (f'../{t["slug"]}/', t['name'], str(len(e) + len(n)))
        for t, e, n in _topic_entries(posts, SITE.get('topics') or []) if t['slug'] != topic['slug']]
    others_html = _pages_jump_html('Other topics', others, 'Other topics', cls='ruled end')

    body = f'{head}\n<div class="pg tposts">\n{sections_html}\n{others_html}\n</div>'
    return house_page(topic['name'], body, depth=2, description=desc,
                      canonical_path=f'/topics/{topic["slug"]}/', styles=(_PAGES_CSS,))


# ---- Articles archive ----

def _plate_image_html(article: dict, world: dict, prefix: str, lazy: bool = True) -> str:
    """Return an essay's small plate (its hero image, 800 px wide) in its wrapper, or ''.

    The file is the card image the home page uses, written by ``_home_small_image()``.
    A hero with see-through areas is a diagram, and that helper drops the
    transparency. Such a hero gets its own copy that keeps it.

    Args:
        article: Article dict from ``parse_all_articles()``.
        world: The essay's world, from ``worlds.get_world()``.
        prefix: The ``../`` path from the current page to the site root.
        lazy: Load the image when it nears the view. Pass False for an image at the top of a page.
    """
    hero = article.get('hero_image')
    if not hero:
        return ''
    source = Path(article['source_dir']) / hero
    key = world['key']
    cached = _plate_cache.get(key)
    if not cached or (cached[0].startswith('img/home/') and not (DIST_DIR / cached[0]).exists()):
        src, clear = '', _has_transparency(source)
        if clear:
            try:
                out_dir = DIST_DIR / 'img' / 'home'
                out_dir.mkdir(parents=True, exist_ok=True)
                with Image.open(source) as img:
                    img = img.convert('RGBA')
                    if img.width > 800:
                        img = img.resize((800, round(img.height * 800 / img.width)), Image.LANCZOS)
                    img.save(out_dir / f'{key}-plate.webp', 'WEBP', quality=80)
                src = f'img/home/{key}-plate.webp'
            except Exception:
                clear = False
        if not src:
            src = _home_small_image(article, key, 'card')
        size = _image_size(source)
        attrs = ''
        if size and src.startswith('img/home/'):
            width, height = size
            if width > 800:
                width, height = 800, round(height * 800 / width)
            attrs = f' width="{width}" height="{height}"'
        _plate_cache[key] = (src, attrs, clear)
    src, attrs, clear = _plate_cache[key]
    if not src:
        return ''
    loading = 'loading="lazy"' if lazy else 'fetchpriority="high"'
    return (f'<div class="pw{" clear" if clear else ""}"><img class="pl" src="{prefix}{escape(src)}" alt=""'
            f'{attrs} {loading} decoding="async"></div>')


def render_article_card(article: dict, depth: int = 0, number: int = 0, lead: bool = False,
                        heading: str = 'h2', delay: float = 0.0) -> str:
    """Render an essay as a tile in its world, for the Articles archive and the topic pages.

    The frame at the top is in the essay's world colors: its number, its word as a small label, its
    plate (the hero image) and its tag line. Below it, in the house colors, are the
    date, the reading time, the title, the subtitle and the tags.

    Args:
        article: Article dict from ``parse_all_articles()``.
        depth: Directory depth of the current page below the site root.
        number: The essay's number in ``_essay_sequence()`` order (1 is the newest). 0 hides it.
        lead: Render the wide tile that leads the archive.
        heading: Heading element for the title.
        delay: Delay of the scroll reveal, in seconds.

    Returns:
        An ``<li>`` for a ``<ul class="sheetg">``.
    """
    prefix = '../' * depth
    url = prefix + article['url'].lstrip('/')
    if not url.endswith('/'):
        url += '/'
    world = worlds.get_world(article['slug'], article['title'])
    word = escape(world['word'])

    num = f'<b>{number:02d}</b>' if number else ''
    # The lead tile is at the top of the archive, so its plate loads at once.
    plate_html = _plate_image_html(article, world, prefix, lazy=not lead)
    tag_line = f'<p class="ft">{escape(world["tag"])}</p>' if world.get('tag') else ''
    frame = (
        f'<div class="fr{"" if plate_html else " blank"}">'
        f'<p class="fl">{num}<span>{word}</span></p>{plate_html}{tag_line}</div>')

    latest = '<p class="lbl"><b>Latest</b></p>' if lead else ''
    when = (f'<p class="lbl"><time datetime="{escape(article["date"])}">{house_date(article["date"])}</time>'
            f' · {escape(article["reading_time"])}</p>')
    blurb = article.get('subtitle') or article.get('description') or ''
    blurb_html = f'<p class="es">{house_brands(escape(blurb))}</p>' if blurb else ''
    style = (f'--wg:{world["ground"]};--wt:{world["text"]};'
             f'--wa:{world["accent"]};--wo:{world["on"]};--d:{delay:.2f}s')
    return (
        f'<li class="ess{" lead" if lead else ""} rv" style="{style}">'
        f'<a class="card{" hot" if lead else ""}" href="{escape(url)}">{frame}'
        f'<div class="eb">{latest}{when}'
        f'<{heading} class="et hn"><span>{house_brands(escape(article["title"]))}</span></{heading}>'
        f'{blurb_html}{house_tags(article["tags"], limit=3)}</div></a></li>')


def generate_articles_archive(articles: list[dict], topics: list[dict]) -> str:
    """Generate the /articles/ archive page in the house world.

    Layout: a contact sheet of the essays, newest first. Each essay is a tile in its
    world. The newest one leads as a wide tile. A row of links under the page head
    goes to the essays of each topic, and the subscribe block closes the page.

    Args:
        articles: Public (non-draft) articles from ``parse_all_articles()``.
        topics: Topics from site.yaml.

    Returns:
        The complete HTML document.
    """
    numbers = {a['slug']: i for i, a in enumerate(_essay_sequence(), 1)}
    ordered = sorted(articles, key=lambda a: (a['date'], a['slug']), reverse=True)
    total = len(ordered)

    tiles = ''.join(
        render_article_card(a, depth=1, number=numbers.get(a['slug'], i + 1), lead=(i == 0 and total > 1),
                            delay=((i - 1) % 3) * 0.06 if i else 0.0)
        for i, a in enumerate(ordered))
    sheet = (f'<ol class="sheetg" aria-label="Essays, newest first">{tiles}</ol>' if tiles
             else '<p class="empty">No essays yet.</p>')

    by_topic = []
    for topic in topics or []:
        count = sum(1 for a in ordered if assign_post_topics(a, [topic]))
        if count:
            by_topic.append((f'../topics/{topic["slug"]}/#essays', topic['name'], str(count)))
    topics_html = _pages_jump_html('By topic', by_topic, 'Essays by topic', cls='ruled')

    years = sorted({a['year'] for a in ordered})
    span = (years[0] if len(years) == 1 else f'{years[0]} – {years[-1]}') if years else ''
    meta = (f'<b class="plain">{total}</b> {"essay" if total == 1 else "essays"}'
            ' · <a class="lk" href="../posts/">Short-form lives in Posts</a>')
    body = (
        house_page_head('Articles', 'Articles',
                        "Long-form essays on AI, engineering, and the judgment that doesn't automate.",
                        meta_html=meta, label_parts=tuple(p for p in ('Long-form', span) if p))
        + f'\n{topics_html}\n<div class="pg first">\n{sheet}\n</div>\n{house_subscribe_html()}')
    return house_page('Articles', body, depth=1, description=f'Long-form writing by {SITE_NAME}.',
                      canonical_path='/articles/', styles=(_PAGES_CSS,))


# ---- Projects ----

def _render_project_entry(title: str, body_md: str, stack: str, links: str,
                          number: int = 0, anchor: str = '') -> str:
    """Render one work.md entry as a numbered card.

    Args:
        title: The entry's ``##`` heading.
        body_md: The entry's text, in markdown.
        stack: The value of its ``Stack:`` line: items separated by commas or middle dots.
        links: The value of its ``Link:`` line: links separated by middle dots.
        number: Number of the entry, starting at 1. 0 hides it.
        anchor: Element id of the card.

    Returns:
        An ``<li>`` for the ``<ol class="projs">`` of the Projects page.
    """
    anchor = anchor or slugify(title) or 'entry'
    body_html = f'<div class="prose">{house_md(body_md)}</div>' if body_md else ''

    stack_html = ''
    items = [s for s in (p.strip() for p in re.split(r'\s*[,·]\s*', stack)) if s] if stack else []
    if items:
        stack_html = f'<div class="proj-s"><p class="lbl">Stack</p>{house_tags(items, limit=len(items), label="Stack")}</div>'

    links_html = ''
    if links:
        anchors = []
        for part in (p.strip() for p in re.split(r'\s*·\s*', links)):
            if not part:
                continue
            m = re.search(r'((?:https?://)?[\w.-]+\.[a-z]{2,}(?:/\S*)?)', part, re.IGNORECASE)
            if m:
                raw = m.group(1)
                href = raw if raw.lower().startswith('http') else f'https://{raw}'
                anchors.append(
                    f'<a class="pill act" href="{escape(href)}" target="_blank" rel="noopener">'
                    f'<span>{escape(part)}</span> <span class="ar" aria-hidden="true">↗</span></a>')
            else:
                anchors.append(f'<span class="lbl">{escape(part)}</span>')
        if anchors:
            label = 'Link' if len(anchors) == 1 else 'Links'
            links_html = f'<div class="proj-s"><p class="lbl">{label}</p><p class="proj-a">{"".join(anchors)}</p></div>'

    num = f'<span class="num" aria-hidden="true">{number:02d}</span>' if number else ''
    return (
        f'<li class="proj card rv" id="{anchor}" style="--d:{max(number - 1, 0) * 0.06:.2f}s">'
        f'<article aria-labelledby="h-{anchor}">\n'
        f'  <div class="proj-h">{num}<h2 class="ht" id="h-{anchor}">{escape(title)}</h2></div>\n'
        f'  <div class="proj-b">{body_html}{stack_html}{links_html}</div>\n'
        '</article></li>')


def generate_projects() -> str:
    """Generate the /projects page from ``content/work.md`` in the house world.

    The page was called Work and lived at /work. The source file keeps its name, and
    ``generate_work_redirect()`` keeps the old URL alive.

    Layout: the page head carries the intro line of work.md. Each ``## Title`` entry
    is a numbered card: its name on the left, its text, stack, and links on the right.

    Returns:
        The complete HTML document.
    """
    _, content = parse_frontmatter(WORK_FILE.read_text(encoding='utf-8'))
    sections = _parse_cv_sections(content)

    intro_raw = sections.pop('_intro', '')
    if not isinstance(intro_raw, str):
        intro_raw = ''
    intro = '\n'.join(l for l in intro_raw.split('\n') if not l.strip().startswith('# ')).strip()

    used: set = set()
    cards = []
    for number, (title, text) in enumerate(sections.items(), 1):
        body_lines, stack, links = [], '', ''
        for line in text.split('\n'):
            s = line.strip()
            ms = re.match(r'^Stack:\s*(.+)$', s, re.IGNORECASE)
            ml = re.match(r'^Links?:\s*(.+)$', s, re.IGNORECASE)
            if ms:
                stack = ms.group(1).strip()
            elif ml:
                links = ml.group(1).strip()
            else:
                body_lines.append(line)
        cards.append(_render_project_entry(title, '\n'.join(body_lines).strip(), stack, links,
                                           number=number, anchor=_pages_anchor(title, used)))

    list_html = (f'<ol class="projs">\n{chr(10).join(cards)}\n</ol>' if cards
                 else '<p class="empty">No entries yet.</p>')
    meta = (f'<b class="plain">{len(cards)}</b> {"project" if len(cards) == 1 else "projects"}'
            ' · <a class="lk" href="../about/#path">Career history on About</a>')
    body = (
        f'{house_page_head("Projects", "Projects", intro, meta_html=meta, label_parts=("Shipped",))}\n'
        f'<div class="pg first">\n{list_html}\n</div>')
    return house_page(
        'Projects', body, depth=1,
        description=(f'Selected things {SITE_NAME} has built and shipped: agentic systems, '
                     'production RAG, and open-source tools.'),
        canonical_path='/projects/', styles=(_PAGES_CSS,))


def generate_work_redirect() -> str:
    """Return the page at the old /work/ URL: it sends the visitor to /projects/.

    The ``.htaccess`` rule answers /work/ with a permanent redirect where Apache reads
    it. This page covers every other server. The script keeps the ``#anchor`` of the
    old link, and the meta refresh covers visitors without JavaScript. Search engines
    get ``noindex`` and a canonical link to /projects/.

    Returns:
        The complete HTML document.
    """
    target = f'{SITE_URL}/projects/' if SITE_URL else '../projects/'
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f'<title>Projects — {escape(SITE_NAME)}</title>\n'
        '<meta name="robots" content="noindex">\n'
        f'<link rel="canonical" href="{target}">\n'
        "<script>location.replace('../projects/' + location.hash)</script>\n"
        '<meta http-equiv="refresh" content="0; url=../projects/">\n'
        '</head>\n<body>\n<main><h1>Projects</h1>\n'
        '<p>This page moved to <a href="../projects/">Projects</a>.</p></main>\n</body>\n</html>\n')


# ---- Essay pages: the "worlds" design ----

# Sets the `js` class before first paint. Every state that hides or pins content
# is scoped to it in essay.css, so the page stays readable without JavaScript.
_ESSAY_JS_GATE = '<script>document.documentElement.classList.add("js")</script>'

# Ids already used by the essay page chrome. Section ids must not collide with them.
_ESSAY_RESERVED_IDS = {'menu', 'menu-open', 'menu-close', 'essay', 'top', 'chip', 'chip-panel', 'next-title',
                       'site-nav'}

# Margin objects on wide screens: horizontal offset (%), width (rem) and drift factor, cycled.
_SPEC_X = [8, 46, 20, 54, 4, 38, 26]
_SPEC_W = [7.5, 6, 8.5, 6.5, 8, 6, 7]
_SPEC_K = [0.6, 1.1, 1.6]

_ICON_LINK = ('<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
              'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
              '<path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71"/>'
              '<path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71"/></svg>')

_essay_sequence_cache: Optional[list] = None
_image_size_cache: dict = {}  # Image facts read from disk, keyed by path.


def _essay_sequence() -> list[dict]:
    """Return the public essays, newest first, for numbering and the next-essay link.

    Drafts are left out, so a draft never appears as anyone's next essay.
    """
    global _essay_sequence_cache
    if _essay_sequence_cache is None:
        public = [a for a in parse_all_articles() if not a.get('draft')]
        public.sort(key=lambda a: (a['date'], a['slug']), reverse=True)
        _essay_sequence_cache = public
    return _essay_sequence_cache


def _essay_date(date_str: str) -> str:
    """Format an ISO date as '7 Dec 2026'. Returns the input when it does not parse."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        return date_str
    return f'{dt.day} {dt.strftime("%b %Y")}'


def _image_size(path: Path) -> Optional[tuple[int, int]]:
    """Return (width, height) of an image file, or None when it cannot be read."""
    key = str(path)
    if key not in _image_size_cache:
        try:
            with Image.open(path) as im:
                _image_size_cache[key] = im.size
        except Exception:
            _image_size_cache[key] = None
    return _image_size_cache[key]


def _has_transparency(path: Path) -> bool:
    """Return True when an image file has see-through pixels."""
    key = f'alpha:{path}'
    if key not in _image_size_cache:
        try:
            with Image.open(path) as im:
                if im.mode in ('RGBA', 'LA'):
                    _image_size_cache[key] = im.getchannel('A').getextrema()[0] < 255
                else:
                    _image_size_cache[key] = im.mode == 'P' and 'transparency' in im.info
        except Exception:
            _image_size_cache[key] = False
    return _image_size_cache[key]


def _size_attrs(path: Path) -> str:
    """Return ' width="W" height="H"' for an image file, or '' when the size is unknown."""
    size = _image_size(path)
    return f' width="{size[0]}" height="{size[1]}"' if size else ''


def _media_source(article: dict, src: str) -> Optional[Path]:
    """Find the source file behind a body image `src` such as 'media/chart.webp'.

    The build converts JPG and PNG to WebP, so the lookup matches on the file stem.
    """
    if not src.startswith('media/'):
        return None
    media_dir = Path(article['source_dir']) / 'media'
    stem = os.path.splitext(src[len('media/'):])[0]
    for fname in article.get('media', []):
        if os.path.splitext(fname)[0] == stem:
            return media_dir / fname
    return None


def _essay_body(article: dict, world: dict, prefix: str) -> tuple[str, list[tuple[str, str, str]]]:
    """Render the article markdown for the reading sheet.

    Runs the same pipeline the article page always used (wide fences, markdown,
    bare-URL links, brand chips, WebP image names, external-link attributes), then
    reshapes the HTML for the essay design: numbered h2s with ids, framed images
    with dimensions, and scrollable tables.

    Returns:
        The body HTML and the contents list as ``(id, number, label)`` tuples.
    """
    md_renderer.reset()
    body = externalize_links(_rewrite_img_to_webp(house_brands(autolink_urls(
        md_renderer.convert(expand_wide_fences(article['content']))))))

    # Charts that have a spec become figures that serve the themed site variants.
    body = charts.chart_figures(body, Path(article['source_dir']) / 'media', kind='article')

    # Images: lazy loading and intrinsic dimensions, so the page does not jump as they load.
    def _img(m: 're.Match') -> str:
        attrs = m.group(1).rstrip().rstrip('/')
        src = re.search(r'\ssrc="([^"]*)"', attrs)
        extra = ''
        if 'loading=' not in attrs:
            extra += ' loading="lazy"'
        if 'decoding=' not in attrs:
            extra += ' decoding="async"'
        source = _media_source(article, src.group(1)) if src else None
        if source and 'width=' not in attrs:
            extra += _size_attrs(source)
        # Images with see-through areas were drawn with dark ink. They get a light backing.
        if source and 'class=' not in attrs and _has_transparency(source):
            extra += ' class="clear"'
        return f'<img{attrs}{extra}>'
    body = re.sub(r'<img\b([^>]*)>', _img, body)

    # A paragraph that holds only an image becomes a figure. An italic line in the
    # same paragraph becomes its caption.
    def _figure(m: 're.Match') -> str:
        caption = f'<figcaption>{m.group(2)}</figcaption>' if m.group(2) else ''
        return f'<figure class="fig">{m.group(1)}{caption}</figure>'
    body = re.sub(r'<p>\s*(<img\b[^>]*>)\s*(?:<br\s*/?>\s*)?(?:<em>(.*?)</em>)?\s*</p>',
                  _figure, body, flags=re.DOTALL)

    # Tables scroll sideways inside their own box on narrow screens.
    body = body.replace('<table>', '<div class="tbl" role="region" aria-label="Table" tabindex="0"><table>')
    body = body.replace('</table>', '</table></div>')

    # Numbered h2s with stable ids. On narrow screens each heading also carries one
    # of the world's objects, which sits in the gap above the heading rule.
    sprites = worlds.sprite_layout(world, limit=9)
    starts_with_heading = body.lstrip().startswith('<h2')
    toc: list[tuple[str, str, str]] = []
    used = set(_ESSAY_RESERVED_IDS)

    def _h2(m: 're.Match') -> str:
        n = len(toc) + 1
        inner = re.sub(r'^\s*\d+[.)]\s+', '', m.group(1).strip())
        label = re.sub(r'<[^>]+>', '', inner).strip()
        base = slugify(label, max_length=60) or f'section-{n}'
        sid, i = base, 2
        while sid in used:
            sid, i = f'{base}-{i}', i + 1
        used.add(sid)
        toc.append((sid, f'{n:02d}', label))
        ornament = ''
        if sprites and not (n == 1 and starts_with_heading):
            s = sprites[(n - 1) % len(sprites)]
            size = _size_attrs(worlds.WORLDS_IMG / world['key'] / s['f'])
            ornament = (f'<img class="orn" src="{worlds.asset_url(world, s["f"], prefix)}" alt="" aria-hidden="true"'
                        f'{size} loading="lazy" decoding="async" data-k="{_SPEC_K[n % len(_SPEC_K)]}" '
                        f'style="--r:{(n * 13) % 40 - 20}deg">')
        return f'<h2 id="{sid}"><span class="num">{n:02d}</span><span>{inner}</span>{ornament}</h2>'
    body = re.sub(r'<h2>(.*?)</h2>', _h2, body, flags=re.DOTALL)
    return body, toc


def _essay_toc_html(toc: list[tuple[str, str, str]]) -> str:
    """Return the contents list as an ordered list of plain anchor links."""
    if not toc:
        return ''
    rows = ''.join(f'<li><a href="#{sid}"><span>{num}</span>{label}</a></li>' for sid, num, label in toc)
    return f'<ol>{rows}</ol>'


def _essay_plate_html(article: dict, world: dict, prefix: str) -> str:
    """Return the hero plate: the essay's hero image, plus depth layers when the world has them.

    The hero image loads first and has its dimensions set. Depth layers load lazily
    and essay.js shows them together once all of them are ready.
    """
    if not article.get('hero_image'):
        return ''
    hero_src = _webp_name(article['hero_image'])
    size = _size_attrs(Path(article['source_dir']) / article['hero_image'])
    layers = worlds.layer_stack(world)
    layers_html = ''.join(
        f'<img class="pl" src="{worlds.asset_url(world, fname, prefix)}" alt="" aria-hidden="true"'
        f'{_size_attrs(worlds.WORLDS_IMG / world["key"] / fname)} loading="lazy" decoding="async" style="--k:{k}">'
        for fname, k in layers)
    cls = 'plate layered' if layers else 'plate'
    # A hero with see-through areas is a diagram. It shows whole on the light backing instead of cropped.
    if _has_transparency(Path(article['source_dir']) / article['hero_image']):
        cls += ' plate--clear'
    return (f'<div class="{cls}"><img class="base" src="{hero_src}" alt=""{size} '
            f'fetchpriority="high" decoding="async">{layers_html}</div>')


# Places for the hero objects, so they float around the plate instead of hiding behind it.
# Positions are a percentage of the plate box. Each slot has an anchor on a plate edge, the
# outward direction, and whether an object there sits in front of the plate. `angle` is the
# slot's bearing from the plate center, in degrees, used to match slots to the sheet layout.
# The `copy` slot is not on the plate: that object floats above the title block.
_HERO_SLOTS = [
    dict(name='top-right', angle=-72, x=66, y=0, out=(0, -1), front=False),
    dict(name='bottom-left', angle=117, x=24, y=100, out=(0, 1), front=False),
    dict(name='right', angle=-11, x=100, y=40, out=(1, 0), front=True),
    dict(name='copy', angle=170, x=0, y=0, out=(0, 0), front=False),
    dict(name='top-left', angle=-112, x=30, y=0, out=(0, -1), front=False),
    dict(name='bottom-right', angle=72, x=66, y=100, out=(0, 1), front=True),
    dict(name='corner', angle=-140, x=1, y=4, out=(0, 0), front=True),
]
# The same idea for the stacked hero on phones and upright tablets: fewer, smaller objects.
_HERO_SLOTS_NARROW = [
    dict(name='top', angle=-70, x=66, y=0, out=(0, -1), front=False),
    dict(name='right', angle=10, x=98, y=62, out=(0, 0), front=True),
    dict(name='bottom', angle=120, x=22, y=100, out=(0, 1), front=True),
    dict(name='corner', angle=-140, x=4, y=4, out=(0, 0), front=True),
    dict(name='left', angle=175, x=1, y=60, out=(0, 0), front=True),
]


def _match_slots(sprites: list[dict], slots: list[dict]) -> list[tuple[dict, dict]]:
    """Pair each sprite with a slot, keeping the sheet's arrangement around the plate.

    Sprites and slots are both ordered by bearing from the plate center. The pairing
    is the rotation of one ring against the other with the smallest total turn. A
    blurred foreground object is steered away from the slot above the title.

    Args:
        sprites: Items from ``worlds.sprite_layout``. At most ``len(slots)`` are used.
        slots: Slot dicts, in order of preference when there are fewer sprites than slots.

    Returns:
        ``(sprite, slot)`` pairs.
    """
    sprites = sprites[:len(slots)]
    if not sprites:
        return []
    ring = sorted(slots[:len(sprites)], key=lambda sl: sl['angle'])
    ordered = sorted(sprites, key=lambda s: math.degrees(math.atan2(s['cy'] - 0.5, s['cx'] - 0.5)))

    def turn(s: dict, slot: dict) -> float:
        bearing = math.degrees(math.atan2(s['cy'] - 0.5, s['cx'] - 0.5))
        diff = abs(bearing - slot['angle']) % 360
        cost = min(diff, 360 - diff)
        if slot['name'] == 'copy' and s['cls'] == 'near':
            cost += 120
        return cost

    n = len(ordered)
    best = min(range(n), key=lambda shift: sum(turn(ordered[(i + shift) % n], ring[i]) for i in range(n)))
    return [(ordered[(i + best) % n], ring[i]) for i in range(n)]


def _slot_position(slot: dict, width: float, height: float, front: bool) -> tuple[float, float]:
    """Return the center of an object in a slot, in percent of the plate box.

    An object behind the plate is pushed out until most of it clears the plate edge.
    An object in front only needs to overlap the edge.
    """
    reach = 0.16 if front else 0.42
    return (slot['x'] + slot['out'][0] * width * reach, slot['y'] + slot['out'][1] * height * reach)


def _essay_sprites_html(world: dict, prefix: str) -> tuple[str, str]:
    """Return the world's objects for the hero, laid out around the plate.

    On wide screens up to six objects sit in slots around the plate edges, some in
    front of the plate and some behind, and one floats above the title block. On the
    stacked hero up to five small ones sit around the plate. ``worlds.sprite_layout``
    stays the source of order, depth, rotation and entrance delay.

    Returns:
        The markup for the objects inside the orbit, and the markup for the object
        that belongs to the title block. Either can be empty.
    """
    sprites = worlds.sprite_layout(world)
    if not sprites:
        return '', ''
    for s in sprites:
        iw, ih = _image_size(worlds.WORLDS_IMG / world['key'] / s['f']) or (1, 1)
        # Height in percent of the plate height, per percent of plate width. The plate is 16:10.
        s['ratio'] = ih / iw * 1.6

    def box(s: dict, scale: float, lo: float, hi: float, max_height: float) -> tuple[float, float]:
        width = min(hi, max(lo, s['size'] * scale))
        width = min(width, max_height / s['ratio'])
        return width, width * s['ratio']

    wide = {id(s): slot for s, slot in _match_slots(sprites, _HERO_SLOTS)}
    on_plate = [s for s in sprites if wide.get(id(s), {}).get('name') != 'copy']
    # Phones get the sharp objects first; a blurred one only when nothing else is left.
    narrow_pick = sorted(on_plate, key=lambda s: s['cls'] == 'near')[:len(_HERO_SLOTS_NARROW)]
    narrow = {id(s): slot for s, slot in _match_slots(narrow_pick, _HERO_SLOTS_NARROW)}

    orbit, copy = [], ''
    for s in sprites:
        slot = wide.get(id(s))
        if slot is None:
            continue
        src = worlds.asset_url(world, s['f'], prefix)
        size = _size_attrs(worlds.WORLDS_IMG / world['key'] / s['f'])
        motion = f'--k:{s["k"]};--r:{s["r"]}deg;--dl:{0.25 + s["dl"]:.2f}s'
        if slot['name'] == 'copy':
            width_rem = min(7.5, max(5.0, s['size'] * 50))
            width_rem = min(width_rem, 6.6 / (s['ratio'] / 1.6))
            copy = (f'<img class="sp sp--copy {s["cls"]}" src="{src}" alt="" aria-hidden="true"{size} '
                    f'loading="lazy" decoding="async" style="--w:{width_rem:.2f}rem;{motion}">')
            continue
        front = slot['front'] or s['cls'] == 'near'
        width, height = box(s, 100, 10, 16.5, 23)
        x, y = _slot_position(slot, width, height, front)
        style = f'--x:{x:.1f}%;--y:{y:.1f}%;--w:{width:.1f}%;'
        classes = ['sp', s['cls']] + (['front'] if front else [])
        nslot = narrow.get(id(s))
        if nslot:
            nfront = nslot['front'] or s['cls'] == 'near'
            nwidth, nheight = box(s, 105, 12, 17, 26)
            nx, ny = _slot_position(nslot, nwidth, nheight, nfront)
            style += f'--nx:{nx:.1f}%;--ny:{ny:.1f}%;--nw:{nwidth:.1f}%;'
            classes.append('nfront' if nfront else 'nback')
        else:
            classes.append('sp--wide')
        orbit.append(
            f'<img class="{" ".join(c for c in classes if c)}" src="{src}" alt="" aria-hidden="true"{size} '
            f'loading="lazy" decoding="async" style="{style}{motion}">')
    return ''.join(orbit), copy


def _essay_spec_html(article: dict, world: dict, prefix: str) -> str:
    """Return the objects that drift down the right margin of the reading sheet on wide screens.

    Positions are a percentage of the sheet height, so the objects spread over the
    whole essay whatever its length. The count follows the word count.
    """
    sprites = worlds.sprite_layout(world, limit=9)
    if not sprites:
        return ''
    count = min(14, max(3, round(article.get('word_count', 0) / 420)))
    out = []
    for i in range(count):
        s = sprites[i % len(sprites)]
        size = _size_attrs(worlds.WORLDS_IMG / world['key'] / s['f'])
        out.append(
            f'<img src="{worlds.asset_url(world, s["f"], prefix)}" alt=""{size} loading="lazy" decoding="async" '
            f'data-k="{_SPEC_K[i % len(_SPEC_K)]}" style="--x:{_SPEC_X[i % len(_SPEC_X)]}%;'
            f'--y:{(i + 0.5) / count * 100:.1f}%;--w:{_SPEC_W[i % len(_SPEC_W)]}rem;--r:{(i * 13) % 40 - 20}deg">')
    return f'<div class="spec" aria-hidden="true">{"".join(out)}</div>'


def _essay_next_html(nxt: dict, number: int, world: dict, prefix: str) -> str:
    """Return the full-bleed 'Next essay' block, in the next essay's world colors."""
    href = prefix + nxt['url'].lstrip('/')
    plate = ''
    if nxt.get('hero_image'):
        img_src = f"{href}{_webp_name(nxt['hero_image'])}"
        size = _size_attrs(Path(nxt['source_dir']) / nxt['hero_image'])
        np_cls = 'np plate--clear' if _has_transparency(Path(nxt['source_dir']) / nxt['hero_image']) else 'np'
        plate = f'<div class="{np_cls}"><img src="{img_src}" alt=""{size} loading="lazy" decoding="async"></div>'
    sub = nxt.get('subtitle') or nxt.get('description') or ''
    sub_html = f'<p>{escape(sub)}</p>' if sub else ''
    return (
        f'<section class="next" data-bar="next" style="{worlds.world_vars(world)}" aria-labelledby="next-title">'
        f'<div class="word" aria-hidden="true">{escape(world["word"])}</div>{plate}'
        f'<div class="in"><p class="lbl"><b>Next essay</b> · {number:02d} · '
        f'<time datetime="{nxt["date"]}">{_essay_date(nxt["date"])}</time> · {nxt["reading_time"]}</p>'
        f'<h2 id="next-title"><a href="{href}">{escape(nxt["title"])}</a></h2>{sub_html}'
        f'<span class="go" aria-hidden="true">Keep reading →</span></div>'
        f'<a class="cover" href="{href}" tabindex="-1" aria-hidden="true"></a></section>')


def _essay_footer_html(prefix: str, style: str) -> str:
    """Return the page footer: plain site links (the menu needs JavaScript) and social links.

    Without JavaScript the top bar's "Menu" link jumps here.
    """
    pages, socials = footer_links(len(prefix) // 3)
    pages_html = ''.join(footer_link(label, href) for label, href in pages)
    socials_html = ' · '.join(footer_link(label, href) for label, href in socials)
    return (
        f'<footer class="site-foot" data-bar="next" style="{style}">'
        f'<nav class="lbl" id="site-nav" aria-label="Site">{pages_html}</nav>'
        f'<div class="site-foot-row"><span class="lbl">{escape(SITE["footer_text"])}</span>'
        f'<span class="lbl site-foot-links">{socials_html}</span></div></footer>')


def generate_article_page(article: dict, topics: list[dict], depth: Optional[int] = None) -> str:
    """Generate an individual article page in the essay "worlds" design.

    The page opens with a hero in the essay's world colors. The article body sits
    on a reading sheet that slides up over the hero, with a contents rail, a
    reading-progress readout, and a block that leads to the next essay.

    Args:
        article: Parsed article from ``parse_all_articles``, with ``topics`` assigned.
        topics: Site topics. Unused here; the article already carries its own.
        depth: Directory depth of the page below the site root. Defaults to 4 for
            public articles and 3 for drafts.

    Returns:
        The complete HTML document.
    """
    is_draft = bool(article.get('draft'))
    # Public articles live at /articles/YYYY/MM/slug/ (depth=4).
    # Drafts live at /articles/drafts/{token}/ (depth=3).
    if depth is None:
        depth = 3 if is_draft else 4
    prefix = '../' * depth

    world = worlds.get_world(article['slug'], article['title'])
    body_html, toc = _essay_body(article, world, prefix)
    toc_html = _essay_toc_html(toc)
    # The drop cap is set in a heavy sans, where a capital I is a plain bar.
    # An essay that opens with I or J gets a serif drop cap instead.
    first_para = re.search(r'<p>(.*?)</p>', body_html, re.DOTALL)
    first_letter = re.search(r'[^\W_]', unescape(re.sub(r'<[^>]+>', '', first_para.group(1)))) if first_para else None
    body_cls = 'body body--serifcap' if first_letter and first_letter.group(0) in 'IJ' else 'body'

    # Numbering and the next essay: newest essay is 01, the next one is the next older
    # public essay, and the oldest wraps around to the newest. Drafts get no number.
    sequence = _essay_sequence()
    position = next((i for i, a in enumerate(sequence) if a['slug'] == article['slug']), None)
    number_label = 'Draft' if position is None else f'{position + 1:02d}'
    nxt = None
    if sequence:
        next_position = 0 if position is None else (position + 1) % len(sequence)
        if sequence[next_position]['slug'] != article['slug']:
            nxt = sequence[next_position]
    if nxt:
        next_world = worlds.get_world(nxt['slug'], nxt['title'])
        next_html = _essay_next_html(nxt, next_position + 1, next_world, prefix)
    else:
        next_world = world
        next_html = ''

    # OG image (relative path used for the meta tag; absolute used for JSON-LD)
    og_image = ''
    image_url_abs = ''
    if article.get('hero_image'):
        hero_fname = _webp_name(article['hero_image'])
        if is_draft:
            og_image = f"articles/drafts/{article['draft_token']}/{hero_fname}"
        else:
            og_image = f"articles/{article['year']}/{article['month']}/{article['slug']}/{hero_fname}"
        if SITE_URL and not is_draft:
            image_url_abs = f'{SITE_URL}/{og_image.lstrip("/")}'

    description = (
        article.get('description')
        or article.get('subtitle')
        or article.get('preview', '')
    )[:160]

    canonical_path = '' if is_draft else article['url']

    article_jsonld = ''
    if not is_draft:
        article_jsonld = jsonld_article(article, image_url=image_url_abs)
        faq_jsonld = jsonld_faq(article['content'])
        if faq_jsonld:
            article_jsonld = article_jsonld + '\n  ' + faq_jsonld

    # World colors for this page, plus the colors the top bar takes over the next-essay block.
    page_vars = (f'<style>:root{{{worlds.world_vars(world)}{worlds.read_vars(world)}'
                 f'--nground:{next_world["ground"]};--ntext:{next_world["text"]};}}</style>')

    # Hero
    title_len = len(article['title'])
    title_cls = ' class="xl"' if title_len >= 65 else (' class="l"' if title_len >= 55 else '')
    draft_note = ('<div class="draft-note">Draft. Unlisted review link. Do not share publicly.</div>'
                  if is_draft else '')
    tag_html = f'<p class="tag">{escape(world["tag"])}</p>' if world.get('tag') else ''
    subtitle_html = f'<p class="sub">{escape(article["subtitle"])}</p>' if article.get('subtitle') else ''
    plate_html = _essay_plate_html(article, world, prefix)
    orbit_sprites, copy_sprite = _essay_sprites_html(world, prefix) if plate_html else ('', '')
    orbit_html = f'<div class="orbit">{orbit_sprites}{plate_html}</div>' if plate_html else ''
    hero_cls = 'hero' if plate_html else 'hero hero--bare'
    meta_html = (f'<p class="lbl"><b>{number_label}</b> · Essay · '
                 f'<time datetime="{article["date"]}">{_essay_date(article["date"])}</time> · '
                 f'{article["reading_time"]}</p>')

    # Contents rail (wide screens) and the progress chip that opens the same list (narrow screens)
    mini_html = ''
    if article.get('hero_image'):
        mini_html = (f'<div class="mini"><img src="{_webp_name(article["hero_image"])}" alt="" '
                     f'loading="lazy" decoding="async"></div>')
    rail_cls = 'rail rail--long' if len(toc) > 9 else 'rail'
    rail_nav = (f'<p class="lbl"><b>{number_label}</b> · In this essay</p>'
                f'<nav aria-label="Contents">{toc_html}</nav>' if toc else '')
    rail_html = (f'<aside class="{rail_cls}">{mini_html}{rail_nav}'
                 f'<div class="read"><p class="lbl">Read</p><div class="pct">00%</div></div></aside>')
    chip_panel = (f'<nav class="chip-panel" id="chip-panel" aria-label="Contents" hidden>'
                  f'<p class="lbl"><b>{number_label}</b> · In this essay</p>{toc_html}</nav>' if toc else '')
    chip_attrs = ' aria-expanded="false" aria-controls="chip-panel"' if toc else ' disabled'
    chip_html = (f'<button class="chip" id="chip" type="button" aria-label="Contents and reading progress"'
                 f'{chip_attrs}><span class="chip-sec"></span><span class="chip-pct">00%</span></button>')

    # End row: tags, topics, Substack link, copy link, subscribe
    tags_html = ''.join(f'<li>{escape(str(t))}</li>' for t in article['tags'][:5])
    tags_html = f'<ul class="tags" aria-label="Tags">{tags_html}</ul>' if tags_html else ''
    topics_html = ''.join(
        f'<a href="{prefix}topics/{t["slug"]}/" class="topic">{escape(t["name"])}</a>'
        for t in article.get('topics', []))
    if topics_html:
        topics_html = f'<p class="topics"><span class="lbl">Filed under</span>{topics_html}</p>'
    substack_link = ''
    if article.get('substack_url'):
        substack_link = (f'<a href="{article["substack_url"]}" target="_blank" rel="noopener">'
                         'Also published on Substack →</a>')
    subscribe_html = ''
    if SITE.get('newsletter_url'):
        subscribe_html = (f'<a class="pill" href="{SITE["newsletter_url"]}" target="_blank" rel="noopener">'
                          'If this resonates, subscribe →</a>')
    end_html = (
        f'<div class="endrow">{tags_html}{subscribe_html}</div>'
        f'<div class="endmeta">{topics_html}<p class="actions">{substack_link}'
        f'<button class="copy-link" type="button">{_ICON_LINK}<span>Copy link</span></button>'
        f'<a href="#top">Back to top ↑</a></p></div>')

    head = head_html(article['title'][:60], depth=depth,
                     description=description,
                     og_type='article',
                     og_image=og_image,
                     large_image=bool(og_image),
                     canonical_path=canonical_path,
                     jsonld=article_jsonld,
                     noindex=is_draft,
                     extra_head=page_vars + _ESSAY_JS_GATE,
                     world_css=['chrome.css', 'essay.css', 'charts.css'],
                     theme_color=world['ground'])

    return f'''{head}
<body id="top">
{site_bar_html(depth, '#essay', 'Skip to the essay', extra=chip_html, panel=chip_panel)}
<div class="prog" aria-hidden="true"></div>
<main>
<article class="wrap">
<header class="{hero_cls}">
  <div class="word" aria-hidden="true">{escape(world['word'])}</div>
  {orbit_html}
  <div class="copy">
    {copy_sprite}
    {draft_note}
    {meta_html}
    <h1{title_cls}>{escape(article['title'])}</h1>
    {tag_html}
    {subtitle_html}
  </div>
  <div class="foot">
    <div class="by"><span class="av"><img src="{prefix}img/headshot.jpg" alt="" width="80" height="80" decoding="async"></span><span><span class="lbl">Written by</span><strong>{escape(SITE_NAME)}</strong></span></div>
    <a class="lbl cue" href="#essay">Scroll to read ↓</a>
  </div>
</header>
<div class="sheet" id="essay" data-bar="read">
  {rail_html}
  <div class="{body_cls}">
    {draft_note}
    {body_html}
    {end_html}
  </div>
  {_essay_spec_html(article, world, prefix)}
</div>
</article>
</main>
{next_html}
{_essay_footer_html(prefix, worlds.world_vars(next_world))}
<script src="{prefix}js/chrome.js?v={asset_ver('js', 'chrome.js')}" defer></script>
<script src="{prefix}js/essay.js?v={asset_ver('js', 'essay.js')}" defer></script>
</body>
</html>'''


# ============================================================
# Home page (direction F: each essay is a world)
# ============================================================

# Essays in the hero carousel. The bento cards show the essays after them.
_HOME_WORLD_COUNT = 5
_HOME_CARD_COUNT = 4
_HOME_NOTE_COUNT = 4
_HOME_NOTE_CHARS = 150      # A note's text is cut at a clause end before this length.
_HOME_PROJECT_COUNT = 4
_HOME_PROJECT_CHARS = 72    # The same for a project's one-line description.
# Words for the band under the hero, each with the page it links to. Odd entries render
# outlined. 'topic:<slug>' is that topic's page. A word whose page does not exist
# (no essays, no work.md, no such topic in site.yaml) stays plain text.
_HOME_MARQUEE = (
    ('Essays', 'articles/'), ('Notes', 'posts/'), ('Projects', 'projects/'),
    ('Judgment', 'topic:leadership'), ('Agents', 'topic:ai-engineering'),
    ('Craft', 'topic:building-software'),
)

# Sets `js` on <html> before first paint. home.css hides not-yet-revealed blocks and
# shows the carousel controls only under that class, so the page is complete without
# JavaScript. If home.js never starts, the class comes off again.
_HOME_JS_GATE = (
    '<script>(function(){var d=document.documentElement;d.classList.add("js");'
    'setTimeout(function(){if(!window.__homeReady)d.classList.remove("js");},4000);'
    '})();</script>'
)


def _home_date(date_str: str) -> str:
    """Format an ISO date as '7 Dec 2026'. Returns the input unchanged if it does not parse."""
    try:
        d = datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        return date_str
    return f'{d.day} {d:%b %Y}'


def _home_href(url_path: str) -> str:
    """Turn a site-root path such as '/posts/2026/12/x/' into a link relative to the home page."""
    href = url_path.lstrip('/')
    return href if href.endswith('/') else href + '/'


def _home_clause(text: str, limit: int) -> str:
    """Shorten plain text to at most `limit` characters, cutting at a clause end where it can.

    Text that fits comes back whole. Longer text is cut at the last comma, semicolon,
    colon, or spaced dash before the limit, so what remains reads as a whole phrase.
    When no clause ends in the second half of that span, the cut falls after the last
    whole word. A cut text ends in an ellipsis.

    Args:
        text: Plain text, on one line or several.
        limit: Maximum length, not counting the ellipsis.

    Returns:
        The text, whole or cut.
    """
    text = ' '.join(text.split())
    if len(text) <= limit:
        return text
    head = text[:limit + 1]
    ends = [m.start() for m in re.finditer(r'[,;:](?=\s)|\s[—–]\s', head) if m.start() >= limit * 0.4]
    cut = head[:ends[-1]] if ends else head.rsplit(' ', 1)[0]
    # A phrase cut after a word such as "and" or "the" reads unfinished, so those words go too.
    cut = re.sub(r'(?:\s+(?:a|an|and|as|at|but|by|for|in|of|on|or|than|that|the|to|with))+$', '', cut,
                 flags=re.IGNORECASE)
    return cut.rstrip(' ,;:—–') + '…'


def _home_note_text(post: dict) -> str:
    """Return the text of a post's row in the notes list: its headline, cut at a clause end.

    The headline is the one the Posts list and the post page show (`_post_view()`),
    so a note reads the same everywhere.
    """
    return _home_clause(_post_view(post)['headline'], _HOME_NOTE_CHARS)


def _chip_ink(hex_color: str) -> str:
    """Return a readable text color for a chip filled with `hex_color`."""
    r, g, b = (int(hex_color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
    if (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 < 0.4:
        return '#ffffff'
    # A dark tone of the brand color reads better on it than plain black.
    return '#{:02x}{:02x}{:02x}'.format(int(r * 0.16), int(g * 0.3), int(b * 0.33))


def _home_brands(html: str) -> str:
    """Render every company name in BRAND_COLORS as a chip filled with its brand color.

    The home page changes its page color per world, so brand-colored text could
    lose contrast. A chip carries its own background and stays readable.
    """
    return house_brands(html)


def _hex_rgb(color: str) -> tuple[int, int, int]:
    """Return the (r, g, b) of a six-digit hex color."""
    value = color.lstrip('#')
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _mix(a: tuple, b: tuple, share: float) -> tuple[float, float, float]:
    """Mix `share` of color `b` into color `a`, the way CSS `color-mix(in srgb, ...)` does."""
    return tuple(x + (y - x) * share for x, y in zip(a, b))


def _contrast(a: tuple, b: tuple) -> float:
    """Return the WCAG contrast ratio of two (r, g, b) colors."""
    def luminance(color: tuple) -> float:
        channels = [v / 255 for v in color]
        channels = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _fit_contrast(color: tuple, background: tuple, toward: tuple, ratio: float = 4.6) -> str:
    """Return `color` as hex, moved toward `toward` only as far as `ratio` on `background` needs.

    A color that already holds the ratio comes back unchanged. If no step reaches
    the ratio, the result is `toward`.
    """
    for step in range(21):
        candidate = _mix(color, toward, step / 20)
        if _contrast(candidate, background) >= ratio:
            break
    return '#{:02x}{:02x}{:02x}'.format(*(round(v) for v in candidate))


def _home_world_vars(world: dict) -> str:
    """Return a world's palette for the home page, with text colors that stay readable on its cards.

    home.css tints the bento cards 6% toward the text color. In a world with little
    room between its page color and its text, the secondary and accent colors then
    fall below 4.5:1 on a card. These extra properties carry the nearest colors that
    hold it; in most worlds they equal the palette:

        --cdim   secondary text on a card      --cacc  accent-colored text on a card
        --csoft  the proof line on the name card
        --soft   the essay blurb on the page color
    """
    ground, text, dim, accent = (_hex_rgb(world[k]) for k in ('ground', 'text', 'dim', 'accent'))
    panel = _mix(ground, text, 0.06)
    extra = {
        'cdim': _fit_contrast(dim, panel, text),
        'cacc': _fit_contrast(accent, panel, text),
        'csoft': _fit_contrast(_mix(ground, text, 0.80), panel, text),
        'soft': _fit_contrast(_mix(ground, text, 0.82), ground, text),
    }
    return worlds.world_vars(world) + ''.join(f'--{k}:{v};' for k, v in extra.items())


def _home_hero_src(article: dict) -> str:
    """Return the home-relative URL of an article's optimized hero image, or '' if it has none."""
    if not article.get('hero_image'):
        return ''
    return (f"articles/{article['year']}/{article['month']}/{article['slug']}/"
            f"{_webp_name(article['hero_image'])}")


def _home_small_image(article: dict, key: str, kind: str) -> str:
    """Write a small version of an article's hero image into dist and return its URL.

    The home page shows hero images far below their 1440 px source size: as
    picker thumbnails in the carousel and as bento cards. Small copies keep the
    page from loading several full hero images. The source files under content/
    are only read. Falls back to the full hero image if the copy cannot be written.

    Args:
        article: Article dict from `parse_all_articles()`.
        key: World key, used in the file name.
        kind: 'thumb' for a 144 px square crop, 'card' for an 800 px wide copy.

    Returns:
        A URL relative to the home page, or '' when the article has no hero image.
    """
    hero = article.get('hero_image')
    if not hero:
        return ''
    try:
        out_dir = DIST_DIR / 'img' / 'home'
        out_dir.mkdir(parents=True, exist_ok=True)
        name = f'{key}-{kind}.webp'
        with Image.open(Path(article['source_dir']) / hero) as img:
            img = img.convert('RGB')
            if kind == 'thumb':
                side = min(img.size)
                left, top = (img.width - side) // 2, (img.height - side) // 2
                img = img.crop((left, top, left + side, top + side)).resize((144, 144), Image.LANCZOS)
            elif img.width > 800:
                img = img.resize((800, round(img.height * 800 / img.width)), Image.LANCZOS)
            img.save(out_dir / name, 'WEBP', quality=80)
        return f'img/home/{name}'
    except Exception:
        return _home_hero_src(article)


def _home_world_html(index: int, article: dict, world: dict) -> str:
    """Render one essay as a world in the hero carousel.

    The first world carries real `src` attributes and the `on` class, so it shows
    without JavaScript. Later worlds carry `data-src`, and home.js loads them when
    the browser is idle or when the visitor switches to them.
    """
    first = index == 0
    src = 'src' if first else 'data-src'
    href = _home_href(article['url'])

    sprites = ''.join(
        f'<img class="{("sp " + s["cls"]).strip()}" {src}="{worlds.asset_url(world, s["f"])}" alt="" decoding="async" '
        f'data-k="{s["k"]}" data-r="{s["r"]}" '
        f'style="--x:{s["cx"] * 100:.1f}%;--y:{s["cy"] * 100:.1f}%;--w:{s["size"] * 100:.1f}%;'
        f'--r:{s["r"]}deg;--dl:{s["dl"]:.2f}s">'
        for s in worlds.sprite_layout(world)
    )

    layers = worlds.layer_stack(world)
    hero_src = _home_hero_src(article)
    priority = ' fetchpriority="high"' if first else ''
    if layers:
        imgs = ''.join(
            f'<img class="pl" style="--k:{k}" {src}="{worlds.asset_url(world, f)}" alt="" decoding="async"'
            f'{priority if j == 0 else ""}>'
            for j, (f, k) in enumerate(layers))
        plate = f'<a class="plate layered" href="{href}" tabindex="-1" aria-hidden="true">{imgs}</a>'
    elif hero_src:
        plate = (f'<a class="plate" href="{href}" tabindex="-1" aria-hidden="true">'
                 f'<img {src}="{hero_src}" alt="" decoding="async"{priority}></a>')
    else:
        # No hero image: the plate becomes a type block.
        plate = (f'<a class="plate blank" href="{href}" tabindex="-1" aria-hidden="true">'
                 f'<span>{escape(world["word"])}</span></a>')

    tag = f'<div class="tag">{escape(world["tag"])}</div>' if world.get('tag') else ''
    blurb = article.get('subtitle') or article.get('description') or article.get('preview') or ''
    blurb_html = f'<p class="s">{_home_brands(escape(blurb))}</p>' if blurb else ''

    return f'''<article class="world{' on' if first else ''}" data-vars="{_home_world_vars(world)}" aria-label="Essay {index + 1}: {escape(article['title'])}">
    <div class="word" aria-hidden="true">{escape(world['word'])}</div>
    <div class="orbit">{sprites}{plate}</div>
    <div class="copy"><span class="m"><b>{index + 1:02d}</b> · {_home_date(article['date'])} · {escape(article['reading_time'])}</span>
      <h2>{_home_brands(escape(article['title']))}</h2>{tag}{blurb_html}
      <div class="row"><a class="pill fill" href="{href}">Read the essay</a><a class="pill" href="articles/">All essays</a></div></div>
  </article>'''


def _home_hero_html(items: list[tuple[dict, dict]]) -> str:
    """Render the hero: one world per essay, the picker rail, and a live region for screen readers."""
    if not items:
        return ''
    total = len(items)
    worlds_html = ''.join(_home_world_html(i, a, w) for i, (a, w) in enumerate(items))
    thumbs = ''.join(
        f'<button class="th{" on" if i == 0 else ""}" type="button" data-i="{i}" '
        f'aria-label="Essay {i + 1}: {escape(a["title"])}" aria-pressed="{"true" if i == 0 else "false"}">'
        f'<img src="{_home_small_image(a, w["key"], "thumb")}" alt="" width="144" height="144" '
        f'decoding="async"></button>'
        for i, (a, w) in enumerate(items))
    picker = ''
    if total > 1:
        picker = (
            '<div class="picker" role="group" aria-label="Choose an essay">'
            '<button class="arr prev" type="button" aria-label="Previous essay">←</button>'
            f'{thumbs}'
            '<button class="arr next" type="button" aria-label="Next essay">→</button>'
            f'<div class="count" aria-hidden="true"><span class="m"><b>01</b> / {total:02d}</span><i></i></div></div>')
    return f'''<header class="hero" id="hero" style="--prog:{1 / total:.3f}">
  {worlds_html}
  <div class="rail">{picker}
    <div class="by"><span class="m">Written by</span><p>{escape(SITE_NAME)}</p></div></div>
  <p class="sr" id="hero-live" aria-live="polite"></p>
</header>'''


def _home_marquee_html(has_essays: bool) -> str:
    """Render the word band under the hero.

    Each word links to its page when that page exists (see `_HOME_MARQUEE`). The
    band holds the words twice so home.js can loop it as the page scrolls. The
    second copy is hidden from screen readers, and its links leave the tab order,
    so each page is announced and reached once.

    Args:
        has_essays: Whether the site has public essays, so the archive exists.

    Returns:
        The band's HTML.
    """
    topics = {t.get('slug'): t.get('name', '') for t in SITE.get('topics') or []}

    def href_for(target: str) -> tuple[str, str]:
        """Return the href and, for a topic, the topic's name. The href is '' when the page does not exist."""
        if target.startswith('topic:'):
            slug = target.split(':', 1)[1]
            return (f'topics/{slug}/', topics[slug]) if slug in topics else ('', '')
        if target == 'articles/' and not has_essays:
            return '', ''
        if target == 'projects/' and not WORK_FILE.exists():
            return '', ''
        return target, ''

    def copy(hidden: bool) -> str:
        """Return one pass over the words. Each word, the separator included, is one flex item."""
        parts = []
        tab = ' tabindex="-1"' if hidden else ''
        for i, (word, target) in enumerate(_HOME_MARQUEE):
            cls = ' class="o"' if i % 2 else ''
            href, topic = href_for(target)
            if href:
                label = f' aria-label="{escape(word)}: {escape(topic)}"' if topic and not hidden else ''
                parts.append(f'<a{cls} href="{href}"{label}{tab}>{escape(word)}</a>')
            else:
                parts.append(f'<span{cls}>{escape(word)}</span>')
            parts.append('<b aria-hidden="true">✳</b>')
        attrs = ' aria-hidden="true"' if hidden else ''
        return f'<span class="set"{attrs}>{"".join(parts)}</span>'

    return f'<div class="marq"><div class="strip">{copy(False)}{copy(True)}</div></div>'


def _home_thesis_html() -> tuple[str, str]:
    """Split `thesis` in site.yaml into the headline and the side note, as HTML.

    The last sentence becomes the side note. In the headline, `*word*` renders in
    the accent color. A one-sentence thesis has no side note.

    Returns:
        ``(headline, side_note)``. Both are '' when site.yaml has no thesis.
    """
    thesis = (SITE.get('thesis') or '').strip()
    if not thesis:
        return '', ''
    sentences = re.split(r'(?<=[.?!])\s+', thesis)
    lead, side = (' '.join(sentences[:-1]), sentences[-1]) if len(sentences) > 1 else (thesis, '')
    lead_html = _home_brands(re.sub(r'\*([^*]+)\*', r'<em>\1</em>', escape(lead)))
    return lead_html, _home_brands(escape(side)) if side else ''


def _home_role_html() -> str:
    """Return the 'Role · Company · City' line for the name card, read from the newest role in cv.md."""
    if not CV_FILE.exists():
        return ''
    _, cv_content = parse_frontmatter(CV_FILE.read_text(encoding='utf-8'))
    entries = _parse_experience_entries(_parse_cv_sections(cv_content).get('Experience', ''))
    if not entries:
        return ''
    current = entries[0]
    city = re.split(r'\s*[,·]\s*', current.get('location', ''))[0]
    parts = [escape(p) for p in (current['role'], current['company'], city) if p]
    return _home_brands(' · '.join(parts))


def _home_project_entries(limit: int = _HOME_PROJECT_COUNT) -> list[dict]:
    """Return the first entries of work.md for the projects block.

    Args:
        limit: How many entries to return.

    Returns:
        Dicts with `title`, `desc` (the first sentence of the entry's first
        paragraph, as plain text cut at a clause end, or ''), and `stack` (up to
        four short items).
    """
    if not WORK_FILE.exists():
        return []
    _, content = parse_frontmatter(WORK_FILE.read_text(encoding='utf-8'))
    sections = _parse_cv_sections(content)
    sections.pop('_intro', None)
    out = []
    for title, text in list(sections.items())[:limit]:
        m = re.search(r'^Stack:\s*(.+)$', text, re.IGNORECASE | re.MULTILINE)
        stack = [re.sub(r'\s*\(.*?\)', '', s).strip() for s in re.split(r'\s*[,·]\s*', m.group(1))] if m else []
        paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
        first = next((p for p in paragraphs if not re.match(r'(?:Stack|Link):', p, re.IGNORECASE)), '')
        first = _plain_text(first)
        sentence = re.match(r'(.+?[.!?])(?:\s|$)', first)
        desc = _home_clause(sentence.group(1) if sentence else first, _HOME_PROJECT_CHARS)
        out.append({'title': title, 'desc': desc, 'stack': [s for s in stack if s][:4]})
    return out


def _home_bento_html(posts: list[dict], more: list[tuple[dict, dict]], first_number: int) -> str:
    """Render the bento: thesis and proof, portrait and name, more essays, latest notes, shipped projects, subscribe.

    Args:
        posts: Short-form posts from `parse_all_posts()`.
        more: ``(article, world)`` pairs for the essay cards: the public essays
            that follow the ones in the hero carousel, newest first. May be empty.
        first_number: The essay number of the first card (the count of essays in
            the carousel plus one), so the cards keep the numbers the essay pages use.

    Returns:
        The bento's HTML.
    """
    arrow = '<span class="ar" aria-hidden="true">→</span>'

    # Lead card: role, the thesis as the headline with its last sentence as a side note,
    # the proof line, and the About link. The name sits small under the portrait.
    role = _home_role_html()
    role_html = f'<span class="m tag"><b>●</b> {role}</span>' if role else ''
    lead, side = _home_thesis_html()
    lead_html = f'<p class="q">{lead}</p>' if lead else ''
    side_html = f'<p class="side">{side}</p>' if side else ''
    proof = SITE.get('hero_proof', '')
    proof_html = f'<p class="pf">{_home_brands(escape(proof))}</p>' if proof else ''
    first_name = SITE_NAME.split()[0] if SITE_NAME.split() else SITE_NAME
    name = (f'<section class="c name rv" aria-label="About">{role_html}{lead_html}{side_html}'
            f'<div class="ft">{proof_html}<a class="pill" href="about/">About {escape(first_name)}</a></div></section>')
    me = (f'<div class="c me rv"><img class="drift" src="img/headshot.jpg" '
          f'alt="Portrait of {escape(SITE_NAME)}" loading="lazy" decoding="async">'
          f'<h1 class="who">{escape(SITE["hero_title"])}</h1></div>')

    # More essays: the ones after the carousel. They share the row evenly; a lone card takes half.
    cards = ''
    if more:
        span = 12 // len(more) if len(more) > 1 else 6
        for i, (a, w) in enumerate(more, first_number):
            card_src = _home_small_image(a, w['key'], 'card')
            img = (f'<img class="drift" src="{card_src}" alt="" loading="lazy" decoding="async">'
                   if card_src else '')
            cards += (
                f'<a class="c e rv" style="--span:{span}" href="{_home_href(a["url"])}">'
                f'<div class="th">{img}<span class="no" aria-hidden="true">{i:02d}</span></div>'
                f'<div class="bd"><span class="m"><b>{i:02d}</b> · {_home_date(a["date"])}'
                f'<span class="go" aria-hidden="true">Read →</span></span>'
                f'<h3><span>{_home_brands(escape(a["title"]))}</span></h3></div></a>')
        cards = (f'<section class="more" aria-labelledby="more-title"><div class="hd rv">'
                 f'<h2 class="m" id="more-title"><b>More essays</b></h2>'
                 f'<a class="m all" href="articles/">All essays {arrow}</a></div>{cards}</section>')

    # Latest notes.
    notes = ''
    recent = sorted(posts, key=lambda p: p['date'], reverse=True)[:_HOME_NOTE_COUNT]
    if recent:
        rows = ''.join(
            f'<a class="row" style="--i:{i}" href="{_home_href(p["url"])}">'
            f'<time class="m" datetime="{p["date"]}">{_home_date(p["date"])}</time>'
            f'<span class="t">{_home_brands(escape(_home_note_text(p)))}</span>{arrow}</a>'
            for i, p in enumerate(recent))
        notes = (f'<section class="c notes rv" aria-labelledby="notes-title"><div class="hd">'
                 f'<h2 class="m" id="notes-title"><b>Notes</b> · latest</h2>'
                 f'<a class="m all" href="posts/">All posts {arrow}</a></div>{rows}</section>')

    # Shipped projects.
    work = ''
    entries = _home_project_entries()
    if entries:
        tiles = ''.join(
            f'<a class="tile" style="--i:{i}" href="projects/"><h3>{escape(e["title"])}</h3>'
            + (f'<p class="d">{_home_brands(escape(e["desc"]))}</p>' if e['desc'] else '') +
            f'<span class="m">{escape(" · ".join(e["stack"]))}</span>'
            f'<span class="ar" aria-hidden="true">↗</span></a>'
            for i, e in enumerate(entries))
        work = (f'<section class="c projects rv" aria-labelledby="projects-title"><div class="hd">'
                f'<h2 class="m" id="projects-title"><b>Projects</b> · shipped</h2>'
                f'<a class="m all" href="projects/">All projects {arrow}</a></div>'
                f'<div class="wg">{tiles}</div></section>')
    if notes and not work:
        notes = notes.replace('class="c notes rv"', 'class="c notes wide rv"', 1)
    if work and not notes:
        work = work.replace('class="c projects rv"', 'class="c projects wide rv"', 1)

    # Subscribe block. The link stretches over the whole block.
    sub = ''
    if SITE.get('newsletter_url'):
        sub = (f'<section class="c sub rv" aria-labelledby="sub-title">'
               f'<h2 id="sub-title" aria-label="Stay in the loop">'
               f'<span aria-hidden="true">Stay in<br>the loop</span></h2>'
               f'<a href="{escape(SITE["newsletter_url"])}" target="_blank" rel="noopener"><span class="btn">Subscribe {arrow}</span></a>'
               f'</section>')

    return f'''<main class="bento" id="main">
  {name}
  {me}
  {cards}
  {notes}
  {work}
  {sub}
</main>'''


def _home_footer_html() -> str:
    """Render the home footer. It carries plain site links, so navigation works without JavaScript."""
    pages, social_links = footer_links(depth=0, home=False)
    nav = ''.join(footer_link(label, href) for label, href in pages)
    socials = ' · '.join(footer_link(label, href) for label, href in social_links)
    return f'''<footer class="foot">
  <nav class="foot-nav m" id="site-nav" aria-label="Site">{nav}</nav>
  <div class="foot-row"><span class="m">{escape(SITE['footer_text'])}</span><span class="m">{socials}</span></div>
</footer>'''


def generate_home(posts: list[dict], articles: Optional[list[dict]] = None) -> str:
    """Generate the home page HTML.

    The hero is a carousel of the newest public essays, each shown as a world from
    `worlds.get_world()`. Under it, the word band links to the site's sections. The
    bento carries the thesis, proof line, portrait, and name; cards for the essays
    that follow the carousel; the latest notes; shipped projects; and the subscribe block.

    Args:
        posts: Short-form posts from `parse_all_posts()`.
        articles: Public (non-draft) articles from `parse_all_articles()`.

    Returns:
        The complete HTML document.
    """
    # Same order as `_essay_sequence()`, so the numbers match the essay pages.
    public = sorted((a for a in (articles or []) if not a.get('draft')),
                    key=lambda a: (a['date'], a['slug']), reverse=True)
    items = [(a, worlds.get_world(a['slug'], a['title'])) for a in public[:_HOME_WORLD_COUNT]]
    more = [(a, worlds.get_world(a['slug'], a['title']))
            for a in public[_HOME_WORLD_COUNT:_HOME_WORLD_COUNT + _HOME_CARD_COUNT]]
    first_world = items[0][1] if items else worlds.get_world('', SITE_NAME)

    # Preload the image the first world paints largest.
    preload = ''
    if items:
        layers = worlds.layer_stack(first_world)
        lead_img = worlds.asset_url(first_world, layers[0][0]) if layers else _home_hero_src(items[0][0])
        if lead_img:
            preload = f'<link rel="preload" as="image" href="{lead_img}" fetchpriority="high">'

    extra_head = (
        f'<style>:root{{{_home_world_vars(first_world)}}}</style>'
        f'{_HOME_JS_GATE}{preload}'
        f'<script src="js/chrome.js?v={asset_ver("js", "chrome.js")}" defer></script>'
        f'<script src="js/home.js?v={asset_ver("js", "home.js")}" defer></script>'
    )

    return f'''{head_html("Home", depth=0, description=SITE_DESCRIPTION, extra_head=extra_head,
        canonical_path='/', world_css=['chrome.css', 'home.css'], theme_color=first_world['ground'])}
<body>
{site_bar_html(depth=0)}
{_home_hero_html(items)}
{_home_marquee_html(bool(public))}
{_home_bento_html(posts, more, len(items) + 1)}
{_home_footer_html()}
</body>
</html>'''


# ============================================================
# House world: the shell and shared pieces
#
# Every page that is not the home page or an essay uses one fixed look, the
# "house world". Its palette comes from `house:` in config/worlds.yaml through
# worlds.get_house(). Styles are in web/css/house.css, behavior in web/js/house.js.
#
# A house page is built like this:
#
#     body = house_page_head('Projects', 'Projects', 'What I shipped.') + '<div class="wrap">...</div>'
#     return house_page('Projects', body, depth=1, canonical_path='/projects/')
#
# Pieces, all returning HTML strings:
#     house_page()          whole document: head, top bar, menu, <main>, footer
#     house_head()          <head> only, when a page needs its own body structure
#     site_bar_html()       skip link, top bar, full-page menu (shared with home and essays)
#     house_footer_html()   footer with plain links to every part of the site
#     house_page_head()     label, big title, description (class "phead")
#     house_section_head()  numbered section heading (classes "sec-h", "num")
#     house_label()         small uppercase label (class "lbl")
#     house_tags()          tag chips (classes "tags", "tag")
#     house_brands()        company names as brand chips (class "brand")
#     house_md()            markdown to HTML, with links and brand chips handled
#     house_subscribe_html() subscribe block (classes "subwrap", "sub")
#     house_world_mark()    an essay's world as a two-color disc (class "wmark")
#     house_date()          '2026-12-07' as '7 Dec 2026'
#     house_post_rows()     list rows for posts, with month headings (in the Posts section)
# The class conventions are documented at the top of each section of house.css.
# ============================================================

HOUSE = worlds.get_house()
# No chromatic accent: house.css then marks links and highlights without color.
HOUSE_MONO = HOUSE['accent'].lower() == HOUSE['ink'].lower()

# Sets the `js` class before first paint. house.css hides not-yet-revealed blocks
# only under that class, so pages are complete without JavaScript.
_HOUSE_JS_GATE = '<script>document.documentElement.classList.add("js")</script>'

_MONTH_ABBR = ('', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
_MONTH_NAMES = ('', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                'September', 'October', 'November', 'December')


def house_date(date_str: str) -> str:
    """Format an ISO date as '7 Dec 2026'. Returns the input unchanged if it is not a date."""
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', str(date_str))
    if not m or not 1 <= int(m.group(2)) <= 12:
        return str(date_str)
    return f'{int(m.group(3))} {_MONTH_ABBR[int(m.group(2))]} {m.group(1)}'


def house_head(title: str, depth: int = 0, description: str = '', og_type: str = 'website',
               og_image: str = '', jsonld: str = '', noindex: bool = False,
               large_image: bool = False, canonical_path: str = '', extra_head: str = '',
               scripts: tuple = (), styles: tuple = ()) -> str:
    """Return the <head> of a house page.

    Wraps ``head_html()`` with the house stylesheets (``chrome.css``, ``house.css``),
    sets the palette and the ``house`` class on ``<html>``, and loads ``chrome.js``
    and ``house.js``. The other arguments are passed to ``head_html()`` unchanged.

    Args:
        title: Page title, without the site name.
        depth: Directory depth of the page below the site root.
        extra_head: Extra markup for the end of ``<head>``.
        scripts: Names of more files in web/js to load with ``defer``, for example ``('posts.js',)``.
        styles: Names of more files in web/css to load after ``house.css``, in order,
            for example ``('house-pages.css',)`` or ``('charts.css',)``.

    Returns:
        The document up to and including ``</head>``.
    """
    prefix = '../' * depth
    script_tags = ''.join(
        f'<script src="{prefix}js/{name}?v={asset_ver("js", name)}" defer></script>'
        for name in ('chrome.js', 'house.js', *scripts))
    head = head_html(
        title, depth=depth, description=description, og_type=og_type, og_image=og_image,
        jsonld=jsonld, noindex=noindex, large_image=large_image, canonical_path=canonical_path,
        extra_head=f'{_HOUSE_JS_GATE}{script_tags}{extra_head}',
        world_css=['chrome.css', 'house.css', *styles], theme_color=HOUSE['ground'])
    cls = 'house mono' if HOUSE_MONO else 'house'
    return head.replace('<html lang="en">', f'<html lang="en" class="{cls}" style="{worlds.house_vars(HOUSE)}">', 1)


def house_footer_html(depth: int = 0) -> str:
    """Return the footer of a house page: plain links to every part of the site, and social links."""
    pages, social_links = footer_links(depth)
    nav = ''.join(footer_link(label, href) for label, href in pages)
    socials = ' · '.join(footer_link(label, href) for label, href in social_links)
    return (
        '<footer class="foot">\n'
        f'  <nav class="foot-nav lbl" id="site-nav" aria-label="Site">{nav}</nav>\n'
        f'  <div class="foot-row"><span class="lbl">{escape(SITE["footer_text"])}</span>'
        f'<span class="lbl">{socials}</span></div>\n'
        '</footer>')


def house_page(title: str, body_html: str, depth: int = 0, **head_args) -> str:
    """Return a complete house page: head, top bar, menu, ``<main>``, and footer.

    Args:
        title: Page title, without the site name.
        body_html: Content of ``<main>``.
        depth: Directory depth of the page below the site root.
        **head_args: Passed to ``house_head()`` (description, canonical_path, jsonld, scripts,
            styles, ...).
    """
    return (
        f'{house_head(title, depth=depth, **head_args)}\n<body>\n'
        f'{site_bar_html(depth)}\n<main id="main">\n{body_html}\n</main>\n'
        f'{house_footer_html(depth)}\n</body>\n</html>')


def house_md(md_text: str) -> str:
    """Render markdown for a house page.

    Bare URLs become links, external links open in a new tab, and company names
    become brand chips.
    """
    md_renderer.reset()
    return house_brands(externalize_links(autolink_urls(md_renderer.convert(md_text))))


def house_label(*parts: str, lead: str = '', cls: str = '') -> str:
    """Return a small uppercase label: an optional lead word, then parts joined by middle dots.

    ``lead`` and ``parts`` are HTML, so escape plain text before passing it.
    """
    items = ([f'<b>{lead}</b>'] if lead else []) + [p for p in parts if p]
    classes = f'lbl {cls}'.strip()
    return f'<p class="{classes}">{" · ".join(items)}</p>'


def house_tags(tags: list, limit: int = 5, label: str = 'Tags') -> str:
    """Return tag chips as a list, or '' when there are no tags."""
    items = ''.join(f'<li class="tag">{escape(str(t))}</li>' for t in list(tags)[:limit])
    return f'<ul class="tags" aria-label="{escape(label)}">{items}</ul>' if items else ''


def house_brands(html: str) -> str:
    """Render every company name in BRAND_COLORS as a chip filled with its brand color.

    Only text is changed. Names inside a tag (an ``alt``, ``title``, or ``href`` value),
    inside code, or inside a chip that already exists stay as they are, so the function
    is safe on whole HTML bodies and safe to apply twice.

    Args:
        html: Escaped text or an HTML fragment.

    Returns:
        The same HTML with each brand name wrapped in ``<span class="brand">``.
    """
    if not _BRAND_RE.search(html):
        return html

    def _wrap(m: 're.Match') -> str:
        name = m.group(0)
        color = BRAND_COLORS[name]
        ink = BRAND_INK.get(name) or _chip_ink(color)
        return f'<span class="brand" style="--b:{color};--bt:{ink}">{name}</span>'

    out = []
    skip = 0          # Depth inside elements whose text stays plain.
    in_chip = False   # Inside a chip from an earlier pass.
    for part in _HTML_TAG_RE.split(html):
        if not part.startswith('<'):
            out.append(part if skip or in_chip else _BRAND_RE.sub(_wrap, part))
            continue
        out.append(part)
        m = _HTML_TAG_NAME_RE.match(part)
        if not m:
            continue
        tag, closing = m.group(1).lower(), part.startswith('</')
        if tag in _BRAND_SKIP_TAGS and not part.endswith('/>'):
            skip = max(0, skip - 1) if closing else skip + 1
        elif tag == 'span' and not closing and 'class="brand"' in part:
            in_chip = True
        elif tag == 'span' and closing:
            in_chip = False
    return ''.join(out)


def house_page_head(lead: str, title: str, description: str = '', meta_html: str = '',
                    label_parts: tuple = (), label_html: str = '', cls: str = '') -> str:
    """Return the head of a list or index page: label, big title, description, and a meta line.

    Args:
        lead: Lead word of the label above the title, for example 'Posts'.
        title: The page's ``<h1>``.
        description: One sentence, shown in italic serif beside the title.
        meta_html: HTML for a small label line under the description.
        label_parts: More label parts after the lead word (plain text).
        label_html: A whole label element to use in place of ``lead`` and
            ``label_parts``, for example a ``<p class="lbl top">`` with a back link.
        cls: More classes for the ``<header>``.
    """
    about = ''
    if description or meta_html:
        desc = f'<p class="desc">{escape(description)}</p>' if description else ''
        meta = f'<p class="lbl">{meta_html}</p>' if meta_html else ''
        about = f'<div class="about">{desc}{meta}</div>'
    label = label_html or house_label(*(escape(p) for p in label_parts), lead=escape(lead), cls='top')
    return (f'<header class="phead{" " + cls if cls else ""} rv">\n  {label}\n'
            f'  <h1 class="ht">{escape(title)}</h1>\n  {about}\n</header>')


def house_section_head(num: str, title: str, anchor: str, aside_html: str = '') -> str:
    """Return a numbered section heading. Put it first inside ``<section class="sec" aria-labelledby=...>``.

    Args:
        num: Section number as shown, for example '02'.
        title: Heading text.
        anchor: Id of the ``<h2>``, for ``aria-labelledby``.
        aside_html: Optional italic note at the right of the heading (HTML).
    """
    aside = f'<p class="aside">{aside_html}</p>' if aside_html else ''
    return (f'<div class="sec-h"><span class="num" aria-hidden="true">{escape(num)}</span>'
            f'<h2 class="ht" id="{escape(anchor)}">{escape(title)}</h2>{aside}</div>')


def house_subscribe_html(kicker: str = 'Essays and notes by email') -> str:
    """Return the subscribe block, or '' when site.yaml has no ``newsletter_url``."""
    url = SITE.get('newsletter_url', '')
    if not url:
        return ''
    return (
        '<div class="subwrap"><aside class="sub rv" aria-label="Subscribe">'
        f'<div><p>{escape(kicker)}</p><h2>Stay in<br>the loop</h2></div>'
        f'<a href="{escape(url)}" target="_blank" rel="noopener">'
        '<span class="btn">Subscribe <span aria-hidden="true">→</span></span></a></aside></div>')


def house_world_mark(world: dict) -> str:
    """Return an essay's world as a small two-color disc (its ground and its accent)."""
    return (f'<i class="wmark" style="--wg:{world["ground"]};--wa:{world["accent"]}" '
            'aria-hidden="true"></i>')


def _fmt_date_range(date_str: str) -> str:
    """Convert 'January 2024 – November 2025' → 'JAN 2024 — NOV 2025'."""
    parts = re.split(r'\s*[–—]\s*', date_str.strip())
    out = []
    for p in parts:
        p = p.strip()
        if p.lower() == 'present':
            out.append('PRESENT')
        else:
            m = re.match(r'^(\w+)\s+(\d{4})$', p)
            if m:
                out.append(f'{m.group(1)[:3].upper()} {m.group(2)}')
            else:
                out.append(p.upper())
    return ' — '.join(out)


def _parse_cv_sections(content: str) -> dict:
    """Split cv.md body into a dict of section_name → section_text."""
    sections: dict = {}
    current: Optional[str] = None
    buf: list = []

    for line in content.split('\n'):
        if line.startswith('## '):
            if current is not None:
                sections[current] = '\n'.join(buf).strip()
            current = line[3:].strip()
            buf = []
        elif current is None:
            # Pre-section content (title, tagline…) goes under '_intro'
            sections.setdefault('_intro', [])
            sections['_intro'].append(line)  # type: ignore[union-attr]
        else:
            buf.append(line)

    if current is not None:
        sections[current] = '\n'.join(buf).strip()
    if '_intro' in sections and isinstance(sections['_intro'], list):
        sections['_intro'] = '\n'.join(sections['_intro']).strip()
    return sections


def _parse_experience_entries(text: str) -> list[dict]:
    """Parse the Experience section text into a list of entry dicts.

    Recognized lines beneath the `### Company — Role` header:
      - `**Date Range** · Location` — date and location
      - `[badges] item · item · item` — pill row rendered under bullets
      - `- bullet` — highlight bullets
    """
    entries = []
    for raw in re.split(r'\n---\n', text):
        raw = raw.strip()
        if not raw:
            continue
        lines = raw.split('\n')

        # Header line: ### Company — Role
        m = re.match(r'^###\s+(.+?)\s+[—–]\s+(.+)$', lines[0])
        if not m:
            continue
        company = m.group(1).strip()
        role = m.group(2).strip()

        date_str = location = ''
        badges: list[str] = []
        for line in lines[1:]:
            stripped = line.strip()
            if not stripped:
                continue
            dm = re.match(r'^\*\*(.+?)\*\*\s*[·•]\s*(.+)$', stripped)
            if dm and not date_str:
                date_str = _fmt_date_range(dm.group(1))
                location = dm.group(2).strip()
                continue
            bm = re.match(r'^\[badges\]\s*(.+)$', stripped, re.IGNORECASE)
            if bm:
                badges = [b.strip() for b in re.split(r'\s*[·•]\s*', bm.group(1)) if b.strip()]
                continue

        bullets = [ln[2:].strip() for ln in lines if ln.startswith('- ')]

        entries.append({
            'company': company,
            'role': role,
            'date': date_str,
            'location': location,
            'bullets': bullets,
            'badges': badges,
        })
    return entries


def _parse_about_section(text: str) -> dict:
    """Parse a section into italic sub-headline, body markdown, and badges.

    Recognized lines:
      - `*italic concept line*` — single-line italic header (first one wins)
      - `[badges] item · item · item` — pill row
      - `[stats] value / label · value / label` — stat-pair row (hero only)
    Everything else is body markdown.
    """
    italic = ''
    badges: list[str] = []
    body_lines: list[str] = []

    seen_body = False
    for line in (text or '').split('\n'):
        stripped = line.strip()
        m = re.match(r'^\*([^*]+?)\*$', stripped)
        if m and not italic and not seen_body:
            italic = m.group(1).strip()
            continue
        bm = re.match(r'^\[(?:badges|stats)\]\s*(.+)$', stripped, re.IGNORECASE)
        if bm:
            badges = [b.strip() for b in re.split(r'\s*[·•]\s*', bm.group(1)) if b.strip()]
            continue
        if stripped:
            seen_body = True
        body_lines.append(line)

    body_md = '\n'.join(body_lines).strip()
    return {'italic': italic, 'body_md': body_md, 'badges': badges}


def _extract_name_from_intro(intro: str, fallback: str) -> str:
    """Pull the name from cv.md `# Name` header; fall back to provided default."""
    for line in (intro or '').split('\n'):
        stripped = line.strip()
        if stripped.startswith('# '):
            return stripped[2:].strip()
    return fallback


# ============================================================
# About page (house world)
# ============================================================

# Shown beside the timeline heading.
_ABOUT_HISTORY_NOTE = 'Fifteen years before Tribe AI.'
# The name fills the width. These are the font sizes, in percent of the width, that fit a
# 14-letter name on one line and a 9-letter word on its own line. Other lengths scale from them.
_ABOUT_NAME_FIT = (12.25, 14, 16.0)
_ABOUT_WORD_FIT = (18.4, 9, 26.0)


def _about_emphasis(text: str, clause: bool = False) -> str:
    """Escape ``text`` and wrap its closing words in the highlight span.

    The highlight is the last sentence. With ``clause``, a last sentence that
    contains ", and " is cut there, so only its final clause is highlighted.
    A text of one sentence gets no highlight.
    Text wrapped in ``==...==`` is highlighted instead, wherever it sits.
    """
    marked = re.fullmatch(r'(.*?)==(.+?)==(.*)', text.strip(), re.DOTALL)
    if marked:
        return (f'{escape(marked.group(1))}<em class="hl">{escape(marked.group(2))}</em>'
                f'{escape(marked.group(3))}')
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    if len(sentences) < 2:
        return escape(text.strip())
    last = sentences[-1]
    head = text.strip()[:-len(last)]
    if clause and ', and ' in last:
        cut = last.rfind(', and ') + len(', and ')
        head, last = head + last[:cut], last[cut:]
    return f'{escape(head)}<em class="hl">{escape(last)}</em>'


def _about_intro(intro: str) -> tuple[str, str]:
    """Return ``(tagline, location)`` from the lines under the ``# Name`` heading of cv.md."""
    tagline = location = ''
    for line in (intro or '').split('\n'):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        m = re.match(r'^\*\*(.+?)\*\*$', stripped)
        if m and not tagline:
            tagline = m.group(1).strip()
        elif not location:
            location = stripped
    return tagline, location


def _about_contact(text: str) -> dict:
    """Parse the ``## Contact`` list of cv.md (``- Label: value``) into a dict keyed by lowercase label."""
    out = {}
    for line in (text or '').split('\n'):
        m = re.match(r'^-\s*([^:]+):\s*(.+)$', line.strip())
        if m:
            out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


def _about_block(raw: str) -> dict:
    """Parse one block of the Building section.

    Recognized lines:
      - ``*Company, dates.*``  first italic line: the company and when
      - ``[badges] a · b``     chips
      - ``[stats] 30 / label · 97% / label``  a row of numbers
    Everything else is body markdown.
    """
    italic = ''
    badges: list[str] = []
    stats: list[tuple[str, str]] = []
    body: list[str] = []
    for line in raw.split('\n'):
        stripped = line.strip()
        m = re.match(r'^\*([^*]+?)\*$', stripped)
        if m and not italic and not any(b.strip() for b in body):
            italic = m.group(1).strip()
            continue
        bm = re.match(r'^\[(badges|stats)\]\s*(.+)$', stripped, re.IGNORECASE)
        if bm:
            items = [b.strip() for b in re.split(r'\s*[·•]\s*', bm.group(2)) if b.strip()]
            if bm.group(1).lower() == 'badges':
                badges = items
            else:
                stats = [tuple(p.strip() for p in (i.split('/', 1) + [''])[:2]) for i in items]
            continue
        body.append(line)
    company, _, when = italic.partition(',')
    return {'company': company.strip(), 'when': when.strip().rstrip('.'),
            'body_md': '\n'.join(body).strip(), 'badges': badges, 'stats': stats}


def _about_jobs_html(text: str, entries: list[dict]) -> str:
    """Render the Building section: one card per block, blocks separated by ``---`` lines."""
    roles = {}
    for e in entries:
        roles.setdefault(e['company'], e['role'])
    cards = []
    for raw in re.split(r'\n-{3,}\s*\n', text):
        block = _about_block(raw)
        if not block['body_md']:
            continue
        current = 'present' in block['when'].lower()
        label = house_label(escape(block['when']), lead='Now' if current else '')
        company = f'<h3 class="ht">{house_brands(escape(block["company"]))}</h3>' if block['company'] else ''
        role = roles.get(block['company'], '')
        role_html = f'<p class="jrole">{escape(role)}</p>' if role else ''
        stats_html = ''
        if block['stats']:
            cells = ''.join(f'<li><b class="ht">{escape(v)}</b><span>{escape(l)}</span></li>'
                            for v, l in block['stats'])
            stats_html = f'\n  <ul class="rcpt wide">{cells}</ul>'
        cards.append(
            f'<article class="job card{" now" if current else ""} rv">\n'
            f'  <div class="job-h">{label}{company}{role_html}</div>\n'
            f'  <div><div class="prose">{house_md(block["body_md"])}</div>'
            f'{house_tags(block["badges"], limit=8, label="Highlights")}</div>{stats_html}\n'
            '</article>')
    return '\n'.join(cards)


def _about_timeline_html(entries: list[dict]) -> str:
    """Render the experience timeline.

    Roles with two or more bullets get a full row: the first bullet as the lead,
    the badges, and the other bullets behind a disclosure. Roles with one bullet
    go in a compact "Earlier career" list. cv/generate.py splits the PDF the same way.
    """
    rows, early = [], []
    for e in entries:
        when = escape(e['date'].replace(' \u2014 ', ' \u2013 '))
        if len(e['bullets']) >= 2:
            rest = e['bullets'][1:]
            more = f'{len(rest)} more point{"s" if len(rest) != 1 else ""}'
            items = ''.join(f'<li>{house_brands(escape(b))}</li>' for b in rest)
            rows.append(
                f'<li class="role" style="--i:{len(rows)}">'
                f'<p class="when lbl">{when}<span>{escape(e["location"])}</span></p>'
                f'<div class="what"><h3 class="ht">{house_brands(escape(e["company"]))}</h3>'
                f'<p class="rl">{escape(e["role"])}</p></div>'
                f'<div class="how"><p class="lead">{house_brands(escape(e["bullets"][0]))}</p>'
                f'{house_tags(e["badges"], limit=8, label="Highlights")}'
                f'<details><summary><span>{more}</span></summary><ul class="dash">{items}</ul></details>'
                '</div></li>')
        else:
            years = re.findall(r'\d{4}', e['date'])
            span = ' – '.join(dict.fromkeys(years)) if years else when
            text = escape(e['bullets'][0]) if e['bullets'] else ''
            early.append(
                f'<li style="--i:{len(early)}"><span class="lbl">{span}</span>'
                f'<b>{escape(e["company"])}<small>{escape(e["role"])}</small></b><p>{text}</p></li>')
    out = f'<ol class="roles rv">\n{"".join(rows)}\n</ol>' if rows else ''
    if early:
        years = sorted(y for e in entries if len(e['bullets']) < 2 for y in re.findall(r'\d{4}', e['date']))
        span = f' · {years[0]} – {years[-1]}' if years else ''
        out += (f'\n<h3 class="lbl early-h"><b>Earlier career</b>{span}</h3>\n'
                f'<ul class="early rv">\n{"".join(early)}\n</ul>')
    return out


def _about_stack_html(sections: dict) -> str:
    """Render the Stack section: the stack table, top skills, education, and languages."""
    rows = []
    for line in sections.get('Stack', '').split('\n'):
        m = re.match(r'^\*\*(.+?):\*\*\s*(.+)$', line.strip())
        if m:
            rows.append(f'<tr><th scope="row" class="lbl">{escape(m.group(1).strip())}</th>'
                        f'<td>{escape(m.group(2).strip())}</td></tr>')
    table = f'<table class="rv"><tbody>{"".join(rows)}</tbody></table>' if rows else ''

    side = []
    skills = [l.strip()[2:].strip() for l in sections.get('Top Skills', '').split('\n') if l.strip().startswith('- ')]
    if skills:
        side.append(f'<div><h3 class="lbl">Top skills</h3>{house_tags(skills, limit=12, label="Top skills")}</div>')
    edu = [l.strip() for l in sections.get('Education', '').split('\n') if l.strip()]
    if edu:
        detail = f'<small>{escape(edu[1])}</small>' if len(edu) > 1 else ''
        side.append(f'<div><h3 class="lbl">Education</h3><p>{escape(edu[0].lstrip("#").strip())}{detail}</p></div>')
    langs = [l.strip()[2:].strip() for l in sections.get('Languages', '').split('\n') if l.strip().startswith('- ')]
    if langs:
        side.append(f'<div><h3 class="lbl">Languages</h3><p>{escape(" · ".join(langs))}</p></div>')
    side_html = f'<div class="side rv" style="--d:.12s">{"".join(side)}</div>' if side else ''
    if not table and not side_html:
        return ''
    solo = '' if table and side_html else ' solo'
    return f'<div class="stack{solo}">{table}{side_html}</div>'


def _about_open_html(parsed: dict, buttons_html: str) -> str:
    """Render the Open To block: the italic line as a statement, then the body.

    A paragraph that opens with a short phrase and a colon ("What I won't: ...")
    becomes a labelled part. ``speaking_text`` from site.yaml adds a "Speaking" part.
    """
    plain, parts = [], []
    for para in re.split(r'\n\s*\n', parsed.get('body_md', '')):
        para = para.strip()
        if not para:
            continue
        m = re.match(r'^([A-Z][^:.\n]{2,30}):\s+(.+)$', para, re.DOTALL)
        if m:
            text = m.group(2).strip()
            parts.append((m.group(1).strip(), text[:1].upper() + text[1:]))
        elif parts:
            parts.append(('', para))
        else:
            plain.append(para)
    if SITE.get('speaking_text'):
        parts.append(('Speaking', SITE['speaking_text']))
    body = f'<div class="prose">{house_md(chr(10).join(p + chr(10) for p in plain))}</div>' if plain else ''
    for label, text in parts:
        head = f'<p class="lbl">{escape(label)}</p>' if label else ''
        body += f'<div class="part prose">{head}{house_md(text)}</div>'
    statement = f'<h3>{house_brands(escape(parsed["italic"]))}</h3>' if parsed.get('italic') else ''
    buttons = f'<div class="row">{buttons_html}</div>' if buttons_html else ''
    return (f'<div class="opento rv"><div class="lead-col">{statement}{buttons}</div>'
            f'<div>{body}</div></div>')


def generate_about() -> str:
    """Generate the About page from ``content/cv.md`` in the house world.

    Layout: a hero (name, the Hero statement, the Summary, the portrait, a fact list,
    and the stats when ``show_hero_stats`` is on), then numbered sections with a
    contents rail: Thesis, What I'm building, How I got here (timeline with badges),
    Stack (stack, top skills, education, languages), and Open to.

    Sections that cv.md does not have are left out, and the numbering follows.
    Without cv.md the page shows a short placeholder.

    Returns:
        The complete HTML document.
    """
    arrow = '<span class="ar" aria-hidden="true">→</span>'
    cv_button = ('<a class="pill" href="cv_joaofogoncalves.pdf" download>Download CV '
                 '<span aria-hidden="true">(PDF)</span></a>') if CV_PDF.exists() else ''
    linkedin_button = (f'<a class="pill" href="{escape(LINKEDIN)}" target="_blank" rel="noopener">LinkedIn</a>'
                       if LINKEDIN else '')
    head_args = dict(jsonld=jsonld_person(), canonical_path='/about/')

    if not CV_FILE.exists():
        body = (
            f'{house_page_head("About", "About")}\n'
            '<div class="wrap"><div class="prose"><p>Add a <code>content/cv.md</code> file to populate '
            f'this page.</p></div><div class="row">{linkedin_button}{cv_button}</div></div>')
        return house_page('About', body, depth=1, **head_args)

    _, cv_content = parse_frontmatter(CV_FILE.read_text(encoding='utf-8'))
    sections = _parse_cv_sections(cv_content)
    name = _extract_name_from_intro(sections.get('_intro', ''), SITE_NAME)
    tagline, location = _about_intro(sections.get('_intro', ''))
    entries = _parse_experience_entries(sections.get('Experience', ''))
    hero = _parse_about_section(sections.get('Hero', ''))
    thesis = _parse_about_section(sections.get('Thesis', ''))
    open_to = _parse_about_section(sections.get('Open To', ''))
    contact = _about_contact(sections.get('Contact', ''))
    current = entries[0] if entries and 'PRESENT' in entries[0]['date'] else None

    email_button = (f'<a class="pill fill" href="mailto:{escape(contact["email"])}">Email me {arrow}</a>'
                    if contact.get('email') else '')
    buttons = f'{email_button}{cv_button}{linkedin_button}'

    # ---- Hero ----
    role = current['role'] if current else tagline.split('·')[0].strip()
    label_parts = [('<b>About</b>', False)]  # (html, hidden on phones)
    if role:
        label_parts.append((f'<span class="long">{escape(role)}</span>', True))
    if current:
        label_parts.append((house_brands(escape(current['company'])), False))
    if location:
        label_parts.append((f'<span>{escape(location)}</span>', False))
    label_html = label_parts[0][0] + ''.join(
        f'<i{" class=" + chr(34) + "long" + chr(34) if narrow_hidden else ""} aria-hidden="true">·</i>{part}'
        for part, narrow_hidden in label_parts[1:])

    words = name.split()
    n1 = min(_ABOUT_NAME_FIT[0] * _ABOUT_NAME_FIT[1] / max(len(name), 1), _ABOUT_NAME_FIT[2])
    n2 = min(_ABOUT_WORD_FIT[0] * _ABOUT_WORD_FIT[1] / max(max(len(w) for w in words), 1), _ABOUT_WORD_FIT[2])
    name_html = ' '.join(f'<span class="ln"><span>{escape(w)}</span></span>' for w in words)

    say = f'<p class="say">{_about_emphasis(hero["italic"], clause=True)}</p>' if hero['italic'] else ''
    summary = sections.get('Summary', '').strip()
    ctx = f'<div class="ctx">{house_md(summary)}</div>' if summary else ''
    row = f'<div class="row">{buttons}</div>' if buttons else ''
    pitch = f'<div class="pitch rv" style="--d:.25s">{say}{ctx}{row}</div>'

    has_photo = (IMG_SRC / 'headshot.jpg').exists()
    photo = ''
    if has_photo:
        place = escape(location.split(',')[0]) if location else ''
        photo = (
            '<figure class="photo rv"><div class="ph">'
            f'<img src="../img/headshot.jpg" alt="Portrait of {escape(name)}" width="1024" height="1024"></div>'
            f'<figcaption class="lbl"><span>{escape(name)}</span><span>{place}</span></figcaption></figure>')

    facts = []
    if current:
        since = re.match(r'^([A-Z]{3}) (\d{4})', current['date'])
        small = f'<small>Since {since.group(1).title()} {since.group(2)}</small>' if since else ''
        facts.append(('Now', f'{escape(current["role"])} at {house_brands(escape(current["company"]))}{small}'))
    before = entries[1:3] if current else entries[:2]
    if before:
        small = (f'<small>{escape(before[1]["role"])} at {house_brands(escape(before[1]["company"]))}</small>'
                 if len(before) > 1 else '')
        facts.append(('Before', f'{escape(before[0]["role"])} at {house_brands(escape(before[0]["company"]))}{small}'))
    based = [p.strip() for p in (current['location'] if current else location).split('·') if p.strip()]
    if based:
        small = f'<small>{escape(" · ".join(based[1:]))}</small>' if len(based) > 1 else ''
        facts.append(('Based', f'{escape(based[0])}{small}'))
    if open_to['italic'] and open_to['body_md']:
        facts.append(('Open to', f'<a class="lk" href="#open-to">{escape(open_to["italic"].rstrip("."))}</a>'))
    facts_html = ''
    if facts:
        rows = ''.join(f'<div><dt class="lbl">{k}</dt><dd>{v}</dd></div>' for k, v in facts)
        facts_html = f'<dl class="facts rv" style="--d:.4s">{rows}</dl>'

    stats_html = ''
    if hero['badges'] and SITE.get('show_hero_stats', True):
        cells = []
        for i, pair in enumerate(hero['badges']):
            value, _, label = pair.partition('/')
            cells.append(
                f'<li class="stat card{" hot" if i == 0 else ""} rv" style="--d:{0.05 + i * 0.07:.2f}s">'
                f'<b class="ht">{escape(value.strip())}</b><span class="lbl">{escape(label.strip())}</span></li>')
        stats_html = f'\n  <ul class="stats" aria-label="Key numbers">{"".join(cells)}</ul>'

    hero_html = (
        '<header class="hero">\n'
        f'  <p class="lbl hero-lbl">{label_html}</p>\n'
        f'  <div class="name rv" style="--n1:{n1:.2f};--n2:{n2:.2f}"><h1>{name_html}</h1></div>\n'
        f'  <div class="hero-row{"" if has_photo else " no-photo"}">{pitch}{photo}{facts_html}</div>'
        f'{stats_html}\n</header>')

    # ---- Numbered sections ----
    blocks: list[tuple[str, str, str, str]] = []  # (anchor, title, aside, body)
    if thesis['body_md']:
        quote = f'<p class="q rv">{_about_emphasis(thesis["italic"])}</p>' if thesis['italic'] else ''
        blocks.append(('thesis', 'Thesis', '',
                       f'<div class="thesis{"" if quote else " solo"}">{quote}'
                       f'<div class="prose rv" style="--d:.12s">{house_md(thesis["body_md"])}</div></div>'))
    jobs_html = _about_jobs_html(sections.get('Building', ''), entries)
    if jobs_html:
        blocks.append(('building', "What I'm building", '', jobs_html))
    if entries:
        blocks.append(('path', 'How I got here', house_brands(escape(_ABOUT_HISTORY_NOTE)),
                       _about_timeline_html(entries)))
    stack_html = _about_stack_html(sections)
    if stack_html:
        blocks.append(('stack', 'Stack', '', stack_html))
    if open_to['body_md']:
        blocks.append(('open-to', 'Open to', '', _about_open_html(open_to, buttons.replace(
            f'Email me {arrow}', f'{escape(contact.get("email", ""))} {arrow}'))))

    rail_items, section_html = [], []
    for i, (anchor, title, aside, body) in enumerate(blocks, 1):
        num = f'{i:02d}'
        rail_items.append(f'<li><a href="#{anchor}"><span>{num}</span>{escape(title)}</a></li>')
        section_html.append(
            f'<section class="sec" id="{anchor}" aria-labelledby="h-{anchor}">\n'
            f'{house_section_head(num, title, f"h-{anchor}", aside)}\n{body}\n</section>')
    rail_cv = cv_button.replace('Download CV <span aria-hidden="true">(PDF)</span>',
                                'CV (PDF) <span class="ar" aria-hidden="true">↓</span>')
    rail = (
        '<aside class="rail" aria-label="On this page">'
        f'{house_label("On this page", lead="About")}<ol>{"".join(rail_items)}</ol>{rail_cv}</aside>'
    ) if rail_items else ''

    body = (
        f'{hero_html}\n<div class="sheet">\n{rail}\n<div class="col">\n'
        + '\n'.join(section_html) + '\n</div>\n</div>')
    return house_page('About', body, depth=1, **head_args)


# ============================================================
# Posts (house world): the list, year pages, posts.json, and post pages
#
# Shared by all of them:
#     _post_view()      headline, body, and list preview of a post
#     _post_media()     the post's media as built (real file names, sizes, alt text,
#                       and the themed variant of a chart: see web/charts.py)
#     _post_essay()     the site's own article a post points to, if any
#     house_post_rows() list rows with month headings (also usable on other list pages)
# web/js/posts.js renders the same row markup from posts.json. Keep the two in step.
# ============================================================

POSTS_PAGE_SIZE = 20  # Rows in the static list, and rows that "Older posts" adds.
_POST_LINE_MAX = 160  # A first line up to this length is the whole headline.
_POST_SENTENCE_MAX = 300  # A longer first line gives its first sentence, up to this length.
_POST_LONG_HEADLINE = 150  # Headlines longer than this are set smaller,
_POST_XLONG_HEADLINE = 220  # and longer than this, smaller again on the post page.
_POST_IMAGE_EXTS = ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.svg')
_POST_VIDEO_EXTS = ('.mp4', '.mov')
_POST_OG_EXTS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
_POST_THUMB_EXTS = ('.jpg', '.jpeg', '.png', '.webp')
_POST_THUMB_WIDTH = 800  # List rows show an image at up to about 560 px wide.
_POST_NO_TEXT = 'A post without text'
_OWN_ARTICLE_RE = re.compile(r'/articles/\d{4}/\d{2}/([a-z0-9-]+)/?$')
_SENTENCE_END_RE = re.compile(r'[.!?]["”’)]*(?=\s+["“‘(]?[A-Z0-9]|\s*$)')
_ABBREVIATION_RE = re.compile(r'(?:\b[A-Z]|\b(?:e\.g|i\.e|vs|etc|Mr|Mrs|Ms|Dr|St|Inc|Ltd|No|U\.S|U\.K|a\.m|p\.m))$')
_ALT_MAX = 250  # Longest alt text built from a media description.
# Words that mark a sentence of a media description as being about the look of the image.
_ALT_LOOK_RE = re.compile(
    r'\b(?:backgrounds?|palette|typography|aesthetic|composition|crop(?:ped)?|layout|styl(?:e|ed|ing)|tones?|'
    r'lighting|theme|on-brand|duplicate|reused|badge|checkmark|chrome|interface|(?:dark|light)[ -]mode|'
    r'text-only|text-heavy|text-dense|image-heavy|monochrom\w*|gradient|colou?rs?|minimal(?:ist)?|'
    r'landscape|feel|atmosphere|mood|metaphor|polished)\b', re.IGNORECASE)
# Remarks in the first sentence of a media description that do not belong in alt text.
_ALT_NOTE_RE = re.compile(
    r"\s+in (?:the site's |the )?(?:brutalist )?(?:dark|light)[ -](?:mode|theme)|,? (?:dark|light) mode\b"
    r'|^(?:Same|Identical|Another)\s+|^AI-generated\s+', re.IGNORECASE)
_HOUSE_ESSAYS: Optional[dict] = None


def _cut_words(text: str, limit: int, tail: str = '…') -> str:
    """Cut text at a word boundary so that it fits in ``limit`` characters."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(' ', 1)[0].rstrip(' ,;:') + tail


def _first_sentence(line: str) -> str:
    """Return the first sentence of a line, or '' when no sentence end is found.

    A period after an initial or a common abbreviation does not end the sentence,
    and neither does one in the first 25 characters.
    """
    for m in _SENTENCE_END_RE.finditer(line):
        if m.start() < 25 or _ABBREVIATION_RE.search(line[:m.start()]):
            continue
        return line[:m.end()]
    return ''


def _plain_text(md_text: str) -> str:
    """Reduce markdown to plain text on one line, for previews."""
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', md_text)
    text = re.sub(r'(?m)^\s*(?:#{1,6}|[-*+>]|\d+[.)])\s+', '', text)
    text = re.sub(r'\*\*|__|[*`]', '', text)
    return ' '.join(text.split())


def _post_view(post: dict) -> dict:
    """Split a post into the headline shown as its title and the body that follows.

    Posts have no title of their own. The headline is the first line when it is short,
    or else its first sentence, and the body then starts after it, so nothing is shown
    twice. When the first line cannot be split cleanly (it holds a link or markup, or
    its first sentence is very long), the headline is a shortened copy and the body
    stays whole.

    Returns:
        A dict with ``headline``, ``size`` ('', 'long', or 'xlong': set a long
        headline smaller), ``body_md``, and ``lede`` (plain text after the headline,
        for list previews). The result is cached on the post.
    """
    if '_view' in post:
        return post['_view']
    body = clean_content(post['content'])
    # Media render in the figure, so the inline references and the scraper's "Media" heading go.
    body = re.sub(r'!\[[^\]]*\]\(media/[^)]+\)\s*', '', body)
    body = re.sub(r'(?:^|\n)##\s+Media\s*(?:\S+\s*[*_]Media not available locally[*_]\s*)?$', '', body.rstrip())
    body = re.sub(r'(?:^|\n)-{3,}\s*$', '', body.rstrip()).strip()
    # Closing lines made only of hashtags go too. The tags show in the detail rows.
    body = re.sub(r'(?:(?:^|\n)[ \t]*(?:#\w+[ \t]*)+)+$', '', body).strip()

    # The scraper puts an inline hashtag at the start of a new line, so a line that
    # stops mid-sentence continues on a next line that starts with a hashtag.
    lines = body.split('\n')
    taken = 1
    while (taken < len(lines) and re.match(r'#[A-Za-z]', lines[taken].lstrip())
           and not re.search(r'[.!?:]["”’)]*\s*$', lines[taken - 1])):
        taken += 1
    first = ' '.join(line.strip() for line in lines[:taken])
    rest = '\n'.join(lines[taken:])
    plain = _plain_text(first)
    body_md = body
    if not body or body.lower() == '(no text content)':
        headline, body_md = _POST_NO_TEXT, ''
    elif re.fullmatch(r'https?://\S+', first):
        headline = f'A link to {urlparse(first).netloc.removeprefix("www.")}'
    elif re.search(r'\]\(|https?://', first) or re.match(r'(?:#{1,6}|[-+>]|\d+[.)])\s', first):
        headline = _cut_words(plain, _POST_LINE_MAX)
    elif len(plain) <= _POST_LINE_MAX:
        headline, body_md = plain, rest.strip()
    else:
        sentence = '' if re.search(r'[*`]', first) else _first_sentence(first)
        if sentence and len(sentence) <= _POST_SENTENCE_MAX:
            headline = sentence
            body_md = f'{first[len(sentence):].strip()}\n{rest}'.strip()
        else:
            headline = _cut_words(plain, _POST_LINE_MAX)
    if body_md and _post_essay(post):
        body_md = _drop_essay_pointer(body_md)
    lede = _plain_text(body_md)
    if len(lede) > 250:
        lede = lede[:250].rsplit(' ', 1)[0] + '...'
    post['_view'] = {
        'headline': headline,
        'size': ('xlong' if len(headline) > _POST_XLONG_HEADLINE
                 else 'long' if len(headline) > _POST_LONG_HEADLINE else ''),
        'body_md': body_md,
        'lede': lede,
    }
    return post['_view']


def _drop_essay_pointer(body_md: str) -> str:
    """Drop a closing paragraph that only points at the post's essay, such as "Full piece: <URL>".

    The post page shows that essay as a card right below the body, so the line would
    say it twice. A closing paragraph with more to say than a short label stays.
    """
    head, _, last = body_md.rstrip().rpartition('\n\n')
    urls = re.findall(r'https?://\S+', last)
    if len(urls) == 1 and _own_article(urls[0].rstrip('.,)')):
        if len(last.replace(urls[0], '').strip()) <= 60:
            return head.rstrip()
    return body_md


def _built_media_name(media_dir: Path, fname: str) -> str:
    """Return the name a media file has in the built site.

    ``_optimize_image()`` turns a JPG or PNG into WebP only when that is smaller, so
    the built name cannot be derived from the source name. This reads the built
    folder, which ``build()`` fills before it generates pages. When the folder is
    not there, it falls back to ``_webp_name()``.
    """
    webp = _webp_name(fname)
    if webp != fname and not (media_dir / webp).exists() and (media_dir / fname).exists():
        return fname
    return webp


def _media_size(path: Path, rotated_by_exif: bool) -> tuple[int, int]:
    """Return the pixel size of an image file, or (0, 0) when it cannot be read."""
    try:
        if path.suffix.lower() == '.svg':
            m = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"',
                          path.read_text(encoding='utf-8', errors='ignore')[:2000])
            return (round(float(m.group(1))), round(float(m.group(2)))) if m else (0, 0)
        with Image.open(path) as img:
            width, height = img.size
            # A browser applies the EXIF rotation of a JPEG. The WebP copy has none.
            if rotated_by_exif and img.getexif().get(0x0112) in (5, 6, 7, 8):
                width, height = height, width
        return width, height
    except Exception:
        return 0, 0


def _sentences(text: str) -> list[str]:
    """Split text into sentences. A sentence never ends inside a pair of straight quotes."""
    out, start = [], 0
    for m in _SENTENCE_END_RE.finditer(text):
        if _ABBREVIATION_RE.search(text[:m.start()]) or text[start:m.end()].count('"') % 2:
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def _post_small_image(built_dir: Path, name: str) -> Optional[tuple[str, int, int]]:
    """Write a list-size copy of a built post image and return its name and size.

    Lists show a post's image far below the size of a large original, so rows load
    this copy instead. It is made from the built file in dist, with the rotation a
    browser would apply, and written to ``media/thumb/`` next to it. The files
    under content/ are not touched.

    Args:
        built_dir: The post's ``media/`` folder in dist.
        name: Built file name of the image.

    Returns:
        ``(path below media/, width, height)``, or None when the copy cannot be
        written or would not be smaller than the built file.
    """
    src = built_dir / name
    if os.path.splitext(name)[1].lower() not in _POST_THUMB_EXTS or not src.is_file():
        return None
    try:
        out = built_dir / 'thumb' / (Path(name).stem + '.webp')
        out.parent.mkdir(exist_ok=True)
        with Image.open(src) as img:
            img = ImageOps.exif_transpose(img)
            img = img.convert('RGBA' if 'A' in img.getbands() or 'transparency' in img.info else 'RGB')
            height = round(img.height * _POST_THUMB_WIDTH / img.width)
            img.resize((_POST_THUMB_WIDTH, height), Image.LANCZOS).save(out, 'WEBP', quality=80)
        if out.stat().st_size >= src.stat().st_size:
            out.unlink()
            return None
        return f'thumb/{out.name}', _POST_THUMB_WIDTH, height
    except Exception:
        return None


def _media_alt(description: str) -> str:
    """Return alt text from a ``media_descriptions`` entry.

    The entries were written for the /taste skill, so they describe how an image
    looks as much as what it shows. The alt text keeps the first sentence, without
    the remarks that only fit those notes ("in dark mode", "AI-generated", "Same"),
    and adds the sentences after it that say what the image shows, up to
    ``_ALT_MAX`` characters. A sentence about the look alone is left out, unless it
    quotes text from the image.
    """
    text = ' '.join(str(description or '').split())
    if not text:
        return ''
    sentences = _sentences(text)
    first = _ALT_NOTE_RE.sub('', sentences[0]).strip()
    alt = _cut_words(first[:1].upper() + first[1:], _ALT_MAX)
    for sentence in sentences[1:]:
        if '"' not in sentence and _ALT_LOOK_RE.search(sentence):
            continue
        if len(alt) + 1 + len(sentence) > _ALT_MAX:
            break
        alt = f'{alt} {sentence}'
    return alt


def _post_media(post: dict) -> list[dict]:
    """Return a post's media as built, in file order.

    An image that is a chart with current site variants (see web/charts.py) also
    gets the themed variant as its thumbnail, so lists show no chart in the colors
    it was published in. Any other image wider than ``_POST_THUMB_WIDTH`` gets a
    smaller copy as its thumbnail (see ``_post_small_image()``).

    Returns:
        One dict per file with ``name`` (built file name), ``kind`` ('image' or
        'video'), ``og`` (usable as a social preview image), ``alt``, ``w`` and
        ``h`` (0 when unknown), ``chart`` (True when the image is a chart with a
        spec), and ``thumb``, ``tw``, ``th`` (the file to show in lists, relative
        to ``media/``, and its size). The result is cached on the post.
    """
    if '_media' in post:
        return post['_media']
    src_dir = Path(post['source_dir']) / 'media'
    built_dir = DIST_DIR / 'posts' / post['year'] / post['month'] / post['slug'] / 'media'
    descriptions = post.get('media_descriptions') or {}
    items = []
    for fname in post['media']:
        ext = os.path.splitext(fname)[1].lower()
        kind = 'video' if ext in _POST_VIDEO_EXTS else 'image' if ext in _POST_IMAGE_EXTS else ''
        if not kind:
            continue
        name = _built_media_name(built_dir, fname)
        width, height = (0, 0) if kind == 'video' else _media_size(src_dir / fname, name == fname)
        item = {'name': name, 'kind': kind, 'og': ext in _POST_OG_EXTS,
                'alt': _media_alt(descriptions.get(fname, '')), 'w': width, 'h': height,
                'chart': False, 'thumb': name, 'tw': width, 'th': height}
        chart = _post_chart(src_dir, fname) if kind == 'image' else None
        if chart:
            item['chart'] = True
            if charts.is_current(chart):
                wide = charts.variant_files(chart)[0][1]
                item['thumb'] = f'{charts.SITE_SUBDIR}/{wide.name}'
                item['tw'], item['th'] = _media_size(wide, False)
        if item['thumb'] == name and width > _POST_THUMB_WIDTH:
            small = _post_small_image(built_dir, name)
            if small:
                item['thumb'], item['tw'], item['th'] = small
        items.append(item)
    post['_media'] = items
    return items


def _post_chart(media_dir: Path, fname: str) -> Optional['charts.Chart']:
    """Return the chart behind a post image, or None when the image has no chart spec."""
    media_dir = media_dir.resolve()
    stem = Path(fname).stem
    return next((c for c in charts.discover_charts()
                 if c.kind == 'post' and c.stem == stem and c.media_dir.resolve() == media_dir), None)


def _post_thumb(post: dict) -> str:
    """Return the list thumbnail of a post: its first image, as a path below ``media/``.

    For a chart this is the themed site variant (``site/<name>.<hash>.webp``).
    Returns '' when the post has no image.
    """
    return next((m['thumb'] for m in _post_media(post) if m['kind'] == 'image'), '')


def _post_thumb_ratio(post: dict) -> float:
    """Return width over height of the post's list thumbnail, or 0 when unknown."""
    item = next((m for m in _post_media(post) if m['kind'] == 'image'), None)
    return round(item['tw'] / item['th'], 2) if item and item['tw'] and item['th'] else 0


def _essays_by_key() -> dict:
    """Return the published articles keyed by ``worlds.world_key()`` of their folder name."""
    global _HOUSE_ESSAYS
    if _HOUSE_ESSAYS is None:
        _HOUSE_ESSAYS = {worlds.world_key(a['slug']): a
                         for a in parse_all_articles() if not a.get('draft')}
    return _HOUSE_ESSAYS


def _own_article(url: str) -> Optional[dict]:
    """Return the published article a URL points to, or None.

    The match is on the path (``/articles/YYYY/MM/<folder>/``) and the folder name
    without its date prefix, so links survive the rename that ``/publish`` performs.
    """
    m = _OWN_ARTICLE_RE.search(urlparse(str(url)).path)
    return _essays_by_key().get(worlds.world_key(m.group(1))) if m else None


def _link_own_articles(html: str, prefix: str) -> str:
    """Point links to the site's own articles at their current pages.

    Posts link to articles by absolute URL, and some of those URLs carry a folder
    name from before the article was published. A bare URL becomes the article's
    title; a link with its own text keeps the text.
    """
    def bare(m: 're.Match') -> str:
        article = _own_article(unescape(m.group(1)))
        if not article:
            return m.group(0)
        return f'<a href="{prefix}{article["url"].lstrip("/")}">{escape(article["title"])}</a>'

    def named(m: 're.Match') -> str:
        article = _own_article(unescape(m.group(1)))
        return f'<a href="{prefix}{article["url"].lstrip("/")}">' if article else m.group(0)

    html = re.sub(r'<a href="(https?://[^"]+)"[^>]*>\1</a>', bare, html)
    return re.sub(r'<a href="(https?://[^"]+)"[^>]*>', named, html)


def _post_essay(post: dict) -> Optional[dict]:
    """Return the site's own article that a post points to, with its world, or None.

    A post points to an article when its ``source_urls`` or its body link to one.

    Returns:
        ``{'article': <article dict>, 'world': <worlds.get_world() dict>}`` or None.
        The result is cached on the post.
    """
    if '_essay' not in post:
        urls = [str(u) for u in post.get('source_urls') or []]
        urls += re.findall(r'https?://[^\s)\]>"\']+', post['content'])
        article = next((a for a in map(_own_article, urls) if a), None)
        post['_essay'] = ({'article': article,
                           'world': worlds.get_world(article['slug'], article['title'])}
                          if article else None)
    return post['_essay']


def _post_sources(post: dict) -> list[tuple[str, str]]:
    """Return the post's ``source_urls`` as (label, url), without links to the site's own articles."""
    out, seen = [], {}
    for url in post.get('source_urls') or []:
        url = str(url)
        parts = urlparse(url)
        if not parts.netloc or _own_article(url):
            continue
        label = parts.netloc.removeprefix('www.')
        if label in ('x.com', 'twitter.com', 'github.com'):
            # The account says more than the host.
            first = parts.path.strip('/').split('/')[0]
            label = f'{label}/{first}' if first else label
        seen[label] = seen.get(label, 0) + 1
        out.append((label if seen[label] == 1 else f'{label} ({seen[label]})', url))
    return out


def house_post_rows(posts: list[dict], depth: int = 0, lead: bool = False,
                    month_totals: Optional[dict] = None, heading_level: int = 2) -> str:
    """Return list rows for posts, newest first, with a heading before each month.

    Put the result inside ``<ol class="plist">``. posts.js renders the same markup.

    Args:
        posts: The posts to list, already in order.
        depth: Directory depth of the page below the site root.
        lead: Show the first post large, as the latest one.
        month_totals: Post counts by 'YYYY-MM' for the month headings. Defaults to
            the counts within ``posts``.
        heading_level: Heading level of the month headings (2 gives ``<h2>``). Post
            titles are one level below. Pass 3 when the rows sit under an ``<h2>``.
    """
    prefix = '../' * depth
    if month_totals is None:
        month_totals = {}
        for p in posts:
            month_totals[p['date'][:7]] = month_totals.get(p['date'][:7], 0) + 1
    month_tag, title_tag = f'h{heading_level}', f'h{heading_level + 1}'
    rows, last_month = [], ''
    for i, post in enumerate(posts):
        year, month, day = post['date'][:4], post['date'][5:7], post['date'][8:10]
        key = f'{year}-{month}'
        if key != last_month:
            last_month = key
            total = month_totals.get(key, 0)
            rows.append(
                f'<li class="mon"><{month_tag} class="lbl"><b>{_MONTH_NAMES[int(month)]} {year}</b></{month_tag}>'
                f'<span class="lbl">{total} {"post" if total == 1 else "posts"}</span></li>')
        view = _post_view(post)
        media = _post_media(post)
        thumb_name = _post_thumb(post)
        base = f'{prefix}posts/{post["year"]}/{post["month"]}/{post["slug"]}/'
        is_lead = lead and i == 0
        # The lead row shows its image near its own shape. Other rows crop to one shape.
        ratio = _post_thumb_ratio(post)
        shape = f' style="--ar:{min(max(ratio, 1.2), 2.8)}"' if is_lead and ratio else ''
        thumb = (f'<div class="th"{shape}><img src="{base}media/{escape(thumb_name)}" alt="" loading="lazy" '
                 'decoding="async"></div>') if thumb_name else ''
        essay = _post_essay(post)
        from_essay = (
            f'<p class="from">{house_world_mark(essay["world"])}<span>From the essay '
            f'<em>{escape(essay["article"]["title"])}</em></span></p>') if essay else ''
        latest = '<p class="lbl new"><b>Latest</b></p>' if is_lead else ''
        lede = f'<p class="pv">{escape(view["lede"])}</p>' if view['lede'] else ''
        note = post['reading_time'] + (' · Video' if any(m['kind'] == 'video' for m in media) else '')
        classes = ('post' + (' lead' if is_lead else '') + ('' if thumb else ' bare')
                   + (' long' if view['size'] else ''))
        rows.append(
            f'<li class="{classes} rv"><a class="card" href="{base}">'
            f'<div class="dt"><b class="ht">{day}</b><span class="lbl">{_MONTH_ABBR[int(month)]} {year}</span></div>'
            f'<div class="bd">{latest}<{title_tag} class="ti hn"><span>{escape(view["headline"])}</span></{title_tag}>'
            f'{lede}{from_essay}'
            f'<div class="mt">{house_tags(post["tags"])}<span class="lbl">{escape(note)}</span></div></div>'
            f'{thumb}<span class="go" aria-hidden="true">→</span></a></li>')
    return '\n'.join(rows)


def _posts_years(posts: list[dict]) -> list[str]:
    """Return the years that have posts, newest first."""
    return sorted({p['year'] for p in posts}, reverse=True)


def _posts_year_nav(years: list[str], current: str, root: str) -> str:
    """Return the year navigation. ``root`` is the path to /posts/, '' on the list itself."""
    def link(label: str, year: str) -> str:
        here = ' aria-current="true"' if year == current else ''
        href = f'{root}{year}/' if year else (root or './')
        return f'<a href="{href}" data-year="{year}"{here}>{label}</a>'
    return ('<nav class="years" aria-label="Year">' + link('All', '')
            + ''.join(link(y, y) for y in years) + '</nav>')


def generate_posts_archive(posts: list[dict]) -> str:
    """Generate the Posts list page in the house world.

    The page holds the newest posts as static rows and links to one static page
    per year, so every post is reachable without JavaScript. With JavaScript,
    web/js/posts.js loads posts.json and adds search, tag filters, year filters,
    and "Older posts" across all posts. The filters live in the URL
    (``?year=``, ``?tag=a,b``, ``?q=``).

    Returns:
        The complete HTML document.
    """
    total = len(posts)
    years = _posts_years(posts)
    month_totals: dict = {}
    tag_counts: dict = {}
    for p in posts:
        month_totals[p['date'][:7]] = month_totals.get(p['date'][:7], 0) + 1
        for tag in {str(t).lower() for t in p['tags']}:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
    top_tags = sorted(tag_counts.items(), key=lambda kv: -kv[1])[:15]
    chips = ''.join(
        f'<button type="button" class="chip" data-tag="{escape(tag)}" aria-pressed="false">'
        f'{escape(tag)}<i>{count}</i></button>' for tag, count in top_tags)

    span = f'{years[-1]} – {years[0]}' if len(years) > 1 else (years[0] if years else '')
    articles_link = ' · <a class="lk" href="../articles/">Long-form lives in Articles</a>' if _has_public_articles() else ''
    head = house_page_head(
        'Posts', 'Posts', 'Short-form notes on AI, engineering, and the work in flight.',
        meta_html=f'<b class="plain">{total}</b> posts{articles_link}',
        label_parts=tuple(p for p in ('Short-form', span) if p))

    first = posts[:POSTS_PAGE_SIZE]
    last_year = first[-1]['year'] if first else ''
    more_static = (
        f'<a class="pill static" href="{last_year}/">All posts from {last_year} '
        '<span class="ar" aria-hidden="true">→</span></a>') if total > len(first) else ''
    body = f'''{head}

<form class="filters" role="search" aria-label="Filter posts">
  <label class="search"><span class="sr">Search posts</span>
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><circle cx="7" cy="7" r="4.6"/><path d="M10.6 10.6L14 14"/></svg>
    <input type="search" id="q" placeholder="Search all {total} posts" autocomplete="off">
  </label>
  {_posts_year_nav(years, '', '')}
  <div class="chips" role="group" aria-label="Filter by tag">{chips}</div>
</form>
<p class="lbl fstat" id="status" role="status" hidden></p>

<ol class="plist" id="plist" data-src="posts.json" data-root="../" data-page="{POSTS_PAGE_SIZE}">
{house_post_rows(first, depth=1, lead=True, month_totals=month_totals)}
</ol>
<p class="none" id="none" hidden>No posts match that filter.</p>

<div class="more">
  <p class="lbl" id="shown">Showing <b class="plain">{len(first)}</b> of {total}</p>
  <button type="button" class="pill" id="more" hidden>Older posts <span class="ar" aria-hidden="true">↓</span></button>
  {more_static}
</div>

{house_subscribe_html()}'''
    return house_page('Posts', body, depth=1, canonical_path='/posts/', scripts=('posts.js',))


def generate_posts_year_pages(posts: list[dict]) -> dict[str, str]:
    """Generate one static page per year, each listing every post of that year.

    The pages make all posts reachable without JavaScript. The Posts list links
    to them from its year navigation; posts.js turns those links into filters.

    Returns:
        A dict of year ('2025') to the complete HTML document for /posts/<year>/.
    """
    years = _posts_years(posts)
    pages = {}
    for year in years:
        in_year = [p for p in posts if p['year'] == year]
        count = len(in_year)
        head = house_page_head(
            'Posts', year, f'Every post from {year}, newest first.',
            meta_html=(f'<b class="plain">{count}</b> {"post" if count == 1 else "posts"} · '
                       '<a class="lk" href="../">Search all posts</a>'),
            label_parts=('Short-form',))
        body = f'''{head}

<div class="filters only-years">
  {_posts_year_nav(years, year, '../')}
</div>

<ol class="plist">
{house_post_rows(in_year, depth=2)}
</ol>

{house_subscribe_html()}'''
        pages[year] = house_page(
            f'Posts from {year}', body, depth=2, canonical_path=f'/posts/{year}/',
            description=f'Short-form posts by {SITE_NAME} from {year}.')
    return pages


def _post_chart_html(link_html: str, media_dir: Path, number: int, eager: bool) -> tuple[str, float]:
    """Swap a linked chart image for its themed figure and label it "Fig. N".

    ``charts.chart_figures()`` writes the figure: the spec's title and subtitle as
    text, the themed image for the screen width, the spec's note, and a data table.
    The link to the published file goes, because that file has the colors it was
    published in.

    Args:
        link_html: The ``<a><img></a>`` markup of the image.
        media_dir: The post's ``media/`` folder in ``content/``.
        number: Figure number within the post.
        eager: Load the image right away, for the first media of a page.

    Returns:
        The figure and its image's width over height, or ('', 0) when the chart
        has no current variants and the published image must stay.
    """
    figure = charts.chart_figures(link_html, media_dir, kind='post')
    if figure == link_html:
        return '', 0
    label = f'<b>Fig. {number}</b>'
    if '<p class="chart-note">' in figure:
        figure = re.sub(r'<p class="chart-note">(.*?)</p>',
                        lambda m: f'<p class="chart-note">{label}<span>{m.group(1)}</span></p>',
                        figure, count=1, flags=re.DOTALL)
    else:
        at = figure.find('<details class="chart-data">')
        at = at if at != -1 else figure.rfind('</figure>')
        figure = f'{figure[:at]}<p class="chart-note">{label}</p>{figure[at:]}'
    if eager:
        figure = figure.replace(' loading="lazy"', '', 1)
    size = re.search(r'<img\b[^>]*\swidth="(\d+)" height="(\d+)"', figure)
    return figure, (int(size.group(1)) / int(size.group(2)) if size else 0)


def _post_figure_html(post: dict) -> str:
    """Return the post's media as one figure, or '' when the post has none.

    Every image and video of a post page goes through this function. A chart with
    site variants shows as its themed figure (see ``_post_chart_html()``). Other
    images link to the full-size file. One image keeps its shape; with three or
    more, the first is large and the rest are tiles, unless one of them is a chart.
    """
    media = _post_media(post)
    if not media:
        return ''
    media_dir = Path(post['source_dir']) / 'media'
    frames = []
    images = [m for m in media if m['kind'] == 'image']
    videos = [m for m in media if m['kind'] == 'video']
    charts_shown = 0
    for i, item in enumerate(media):
        src = f'media/{escape(item["name"])}'
        if item['kind'] == 'video':
            video_label = (f'Video {videos.index(item) + 1} of {len(videos)}' if len(videos) > 1
                           else 'Video from this post')
            # The time fragment makes Safari show the first frame. Without it, a video with
            # no poster is a black box there until it plays.
            frames.append(f'<div class="frame video"><video controls preload="metadata" playsinline '
                          f'aria-label="{video_label}" src="{src}#t=0.001"></video></div>')
            continue
        size = f' width="{item["w"]}" height="{item["h"]}"' if item['w'] and item['h'] else ''
        ratio = f' style="--ar:{item["w"] / item["h"]:.4f}"' if item['w'] and item['h'] else ''
        number = f' {images.index(item) + 1}' if len(images) > 1 else ''
        # The alt text names the link. Without it, the link needs its own name.
        label = '' if item['alt'] else f' aria-label="Open image{number} at full size"'
        loading = '' if i == 0 else ' loading="lazy"'
        link = (f'<a href="{src}"{label}>'
                f'<img src="{src}" alt="{escape(item["alt"])}"{size}{loading} decoding="async"></a>')
        if item['chart']:
            # The description is about the published image and its colors. The themed
            # figure takes its alt text from the chart spec.
            bare = re.sub(r'\salt="[^"]*"', ' alt=""', link, count=1)
            figure, shape = _post_chart_html(bare, media_dir, charts_shown + 1, eager=i == 0)
            if figure:
                charts_shown += 1
                shape_attr = f' style="--ar:{shape:.4f}"' if shape else ''
                frames.append(f'<div class="cframe"{shape_attr}>{figure}</div>')
                continue
        frames.append(f'<div class="frame"{ratio}>{link}</div>')
    count = len(frames)
    caption = ''
    if count > 1:
        videos = count - len(images)
        parts = ([f'{len(images)} images'] if len(images) > 1 else ['1 image'] if images else []) + (
            [f'{videos} videos'] if videos > 1 else ['1 video'] if videos else [])
        # Charts do not link anywhere, so the hint shows only when every image does.
        hint = ' Select an image to open it at full size.' if images and not charts_shown else ''
        caption = f'<figcaption><b>Media</b><span>{" and ".join(parts)}.{hint}</span></figcaption>'
    classes = ('nfig rv' + (' many' if count > 1 else '')
               + (' tiles' if count > 2 and not charts_shown else ''))
    return (f'<figure class="{classes}" aria-label="Media"><div class="frames">{"".join(frames)}</div>'
            f'{caption}</figure>')


def _post_essay_card(essay: dict, prefix: str) -> str:
    """Return the "Full piece" card that links a post to the article it points to."""
    article, world = essay['article'], essay['world']
    base = f'{prefix}articles/{article["year"]}/{article["month"]}/{article["slug"]}/'
    hero = ''
    if article.get('hero_image'):
        folder, _, fname = article['hero_image'].rpartition('/')
        built = _built_media_name(DIST_DIR / 'articles' / article['year'] / article['month']
                                  / article['slug'] / folder, fname)
        hero = (f'<img src="{base}{folder + "/" if folder else ""}{escape(built)}" alt="" '
                'loading="lazy" decoding="async">')
    tagline = (f'<span class="lbl tagline"><i aria-hidden="true"></i>{escape(world["tag"])}</span>'
               if world.get('tag') else '')
    return (
        f'<a class="essay card rv" href="{base}" style="--wg:{world["ground"]};--wa:{world["accent"]}">'
        f'<span class="world">{hero}</span><span>'
        f'<span class="lbl"><b>Full piece</b> · Essay · {escape(article["reading_time"])}</span>'
        f'<h2><span>{escape(article["title"])}</span></h2>{tagline}</span></a>')


def _post_meta_html(post: dict, prefix: str) -> str:
    """Return the post's detail rows: tags, topics, sources, and where else it was posted."""
    rows = []
    if post['tags']:
        tags = ''.join(
            f'<li><a class="tag" href="{prefix}posts/?tag={quote(str(t).lower())}">{escape(str(t))}</a></li>'
            for t in post['tags'])
        rows.append(('Tags', f'<ul class="tags">{tags}</ul>'))
    if post.get('topics'):
        label = 'Topic' if len(post['topics']) == 1 else 'Topics'
        rows.append((label, ''.join(
            f'<a href="{prefix}topics/{t["slug"]}/">{escape(t["name"])}</a>' for t in post['topics'])))
    sources = _post_sources(post)
    if sources:
        rows.append(('Source' if len(sources) == 1 else 'Sources', ''.join(
            f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(label)} ↗</a>'
            for label, url in sources)))
    also = ''.join(
        f'<a href="{escape(str(post[key]))}" target="_blank" rel="noopener">{label} ↗</a>'
        for key, label in (('post_url', 'LinkedIn'), ('x_url', 'X'), ('substack_note_url', 'Substack'))
        if post.get(key))
    # house.js shows the button where the clipboard works.
    copy = '<button type="button" class="copy" data-copy-link hidden>Copy link</button>'
    rows.append(('Also on' if also else 'Share', also + copy))
    return ('<dl class="meta rv">'
            + ''.join(f'<div><dt class="lbl">{k}</dt><dd>{v}</dd></div>' for k, v in rows) + '</dl>')


def generate_post_page(post: dict, prev_post: Optional[dict], next_post: Optional[dict], depth: int = 4) -> str:
    """Generate an individual post page in the house world.

    Layout: a label line back to the list, then the headline and body on the left
    and the media on the right (see ``_post_figure_html()``). Below the body: the
    "Full piece" card when the post points to one of the site's articles, the
    detail rows, the newer and older posts, and the subscribe block.

    Args:
        post: The post to render.
        prev_post: The next newer post, or None for the latest.
        next_post: The next older post, or None for the first.
        depth: Directory depth of the page below the site root.

    Returns:
        The complete HTML document.
    """
    prefix = '../' * depth
    view = _post_view(post)
    md_renderer.reset()
    # A line that starts with a hashtag is text. Markdown would make it a heading.
    body_md = re.sub(r'(?m)^([ \t]*(?:[-*+] |\d+[.)] )?)#(?=\w)', r'\1\\#', view['body_md'])
    body_html = externalize_links(autolink_urls(md_renderer.convert(body_md)))
    body_html = _link_own_articles(body_html, prefix)
    if not body_html.strip() and view['headline'] == _POST_NO_TEXT:
        where = (f' <a href="{escape(str(post["post_url"]))}" target="_blank" rel="noopener">See it on LinkedIn</a>.'
                 if post.get('post_url') else '')
        body_html = f'<p>This post was shared without any text.{where}</p>'

    # Social preview: the first image that works as one. Videos and SVGs do not.
    media = _post_media(post)
    og_name = next((m['name'] for m in media if m['og']), '')
    og_image = f"posts/{post['year']}/{post['month']}/{post['slug']}/media/{og_name}" if og_name else ''
    og_image_abs = f'{SITE_URL}/{og_image}' if og_image and SITE_URL else ''

    figure = _post_figure_html(post)
    essay = _post_essay(post)
    essay_card = _post_essay_card(essay, prefix) if essay else ''

    avatar = (f'<span class="av"><img src="{prefix}img/headshot.jpg" alt="" width="64" height="64"></span>'
              if (IMG_SRC / 'headshot.jpg').exists() else '')
    dot = '<i aria-hidden="true">·</i>'
    crumb = (
        f'<p class="lbl crumb"><a class="back" href="{prefix}posts/"><span class="ar" aria-hidden="true">←</span> '
        f'Posts</a>{dot}<b class="plain">Post</b>{dot}<time datetime="{post["date"]}">{house_date(post["date"])}</time>'
        f'{dot}<span>{escape(reading_time(clean_content(post["content"])))}</span></p>')

    def neighbor(other: Optional[dict], label: str, arrow: str, cls: str, none_text: str) -> str:
        if not other:
            return f'<div class="card none-card"><span class="lbl">{label}</span><span class="off">{none_text}</span></div>'
        mark = f'<span class="ar" aria-hidden="true">{arrow}</span>'
        lead_in = (f'{mark} <b class="plain">{label}</b>' if cls == 'prev' else f'<b class="plain">{label}</b>')
        tail = '' if cls == 'prev' else f' {mark}'
        return (f'<a class="card {cls} rv" href="{prefix}{other["url"].lstrip("/")}">'
                f'<span class="lbl">{lead_in} · {house_date(other["date"])}{tail}</span>'
                f'<span class="ti hn">{escape(_post_view(other)["headline"])}</span></a>')

    grid_cls = 'ngrid' + ('' if figure else ' solo')
    # A one-line post is all headline, so it has no body block.
    body_block = (f'<div class="nbody rv" style="--d:.15s">\n{body_html}\n    </div>'
                  if body_html.strip() else '')
    body = f'''<article class="note">
  {crumb}
  <div class="{grid_cls}">
    <header class="nhead rv">
      <h1 class="hn{" " + view["size"] if view["size"] else ""}">{escape(view["headline"])}</h1>
      <p class="dek">{avatar}<span class="lbl">By <a href="{prefix}about/">{escape(SITE_NAME)}</a></span></p>
    </header>
    {figure}
    {body_block}
    <div class="ntail">
      {essay_card}
      {_post_meta_html(post, prefix)}
    </div>
  </div>
  <nav class="pn" aria-label="More posts">
    {neighbor(prev_post, 'Newer', '←', 'prev', 'This is the latest post.')}
    {neighbor(next_post, 'Older', '→', 'next', 'This is the first post.')}
  </nav>
  {house_subscribe_html('If this resonates')}
</article>'''
    return house_page(
        post['title'][:60], body, depth=depth, styles=('charts.css',),
        description=(post.get('description') or post.get('preview', ''))[:160],
        og_type='article', og_image=og_image, large_image=bool(og_image),
        canonical_path=post['url'], jsonld=jsonld_article(post, image_url=og_image_abs))


# ============================================================
# Build Pipeline
# ============================================================

def generate_posts_json(posts: list[dict]) -> str:
    """Generate the JSON index that web/js/posts.js searches, filters, and renders rows from.

    Each entry keeps the fields the index has always had (``date``, ``title``,
    ``preview``, ``reading_time``, ``tags``, ``url``, ``slug``, ``year``, ``month``,
    ``type``, ``media``). ``media`` is the built name of the first media file.
    Added for the house list: ``headline``, ``thumb`` (first image), and, when
    they apply, ``thumb_ar`` (its width over its height), ``lede`` (preview text
    that follows the headline), ``video``, and ``essay`` (title and world colors
    of the article the post points to).
    """
    entries = []
    for p in posts:
        view = _post_view(p)
        media = _post_media(p)
        entry = {
            'date': p['date'],
            'title': p['title'],
            'preview': p['preview'],
            'reading_time': p['reading_time'],
            'tags': p['tags'],
            'url': p['url'],
            'slug': p['slug'],
            'year': p['year'],
            'month': p['month'],
            'type': p['post_type'],
            'media': media[0]['name'] if media else '',
            'headline': view['headline'],
            'thumb': _post_thumb(p),
        }
        if _post_thumb_ratio(p):
            entry['thumb_ar'] = _post_thumb_ratio(p)
        if view['lede'] != p['preview']:
            entry['lede'] = view['lede']
        if any(m['kind'] == 'video' for m in media):
            entry['video'] = True
        essay = _post_essay(p)
        if essay:
            entry['essay'] = {'title': essay['article']['title'],
                              'wg': essay['world']['ground'], 'wa': essay['world']['accent']}
        entries.append(entry)
    return json.dumps(entries, ensure_ascii=False, indent=None)


def _webp_name(fname: str) -> str:
    """Return the WebP filename for a given image, or the original if not convertible."""
    stem, suffix = os.path.splitext(fname)
    if suffix.lower() in ('.jpg', '.jpeg', '.png'):
        return stem + '.webp'
    return fname


def _rewrite_img_to_webp(html: str) -> str:
    """Rewrite img src references from .jpg/.png to .webp in rendered HTML."""
    def _replace(m):
        prefix = m.group(1)
        stem = m.group(2)
        return f'{prefix}{stem}.webp"'
    return re.sub(
        r'(<img[^>]+src="[^"]*?)([^"/]+)\.(jpg|jpeg|png)"',
        _replace,
        html,
    )


def _absolutize_img_src(html: str, base_url: str) -> str:
    """Resolve relative <img src> paths against base_url. Used for RSS where
    feed readers can't resolve paths relative to the article page."""
    def _replace(m):
        prefix = m.group(1)
        src = m.group(2)
        if src.startswith(('http://', 'https://', '//', '/', 'data:')):
            return m.group(0)
        return f'{prefix}{base_url}{src}"'
    return re.sub(r'(<img[^>]+src=")([^"]+)"', _replace, html)


def _optimize_image(src: Path, dst_dir: Path) -> None:
    """Copy image to dst_dir, converting JPG/PNG to WebP when beneficial."""
    suffix = src.suffix.lower()
    if suffix in ('.jpg', '.jpeg', '.png'):
        webp_dst = dst_dir / (src.stem + '.webp')
        if not webp_dst.exists():
            try:
                img = Image.open(src)
                img.save(webp_dst, 'WEBP', quality=82)
                # Only keep WebP if it's actually smaller
                if webp_dst.stat().st_size >= src.stat().st_size:
                    webp_dst.unlink()
                    shutil.copy2(src, dst_dir / src.name)
            except Exception:
                # Fall back to plain copy on any image error
                if webp_dst.exists():
                    webp_dst.unlink()
                shutil.copy2(src, dst_dir / src.name)
    else:
        shutil.copy2(src, dst_dir / src.name)


def copy_media(posts: list[dict]):
    """Copy media directories from source posts into dist, optimizing images."""
    for p in posts:
        if not p['media']:
            continue
        src_media = Path(p['source_dir']) / 'media'
        dst_media = DIST_DIR / 'posts' / p['year'] / p['month'] / p['slug'] / 'media'
        if dst_media.exists():
            continue
        dst_media.mkdir(parents=True, exist_ok=True)
        for fname in p['media']:
            src = src_media / fname
            if src.exists():
                _optimize_image(src, dst_media)
        charts.copy_site_variants(src_media, dst_media)


def copy_article_media(articles: list[dict]):
    """Copy media directories from source articles into dist, optimizing images."""
    for a in articles:
        if not a['media']:
            continue
        src_media = Path(a['source_dir']) / 'media'
        if a.get('draft'):
            dst_media = DIST_DIR / 'articles' / 'drafts' / a['draft_token'] / 'media'
        else:
            dst_media = DIST_DIR / 'articles' / a['year'] / a['month'] / a['slug'] / 'media'
        if dst_media.exists():
            continue
        dst_media.mkdir(parents=True, exist_ok=True)
        for fname in a['media']:
            src = src_media / fname
            if src.exists():
                _optimize_image(src, dst_media)
        charts.copy_site_variants(src_media, dst_media)


def build():
    """Main build function."""
    print('Parsing posts...')
    posts = parse_all_posts()
    print(f'  Found {len(posts)} original/article posts')

    print('Parsing articles...')
    all_articles = parse_all_articles()
    articles = [a for a in all_articles if not a.get('draft')]
    draft_articles = [a for a in all_articles if a.get('draft')]
    print(f'  Found {len(articles)} articles ({len(draft_articles)} drafts)')

    # Assign topics to each post and article
    topics = SITE.get('topics', [])
    for post in posts:
        post['topics'] = assign_post_topics(post, topics)
    for article in all_articles:
        article['topics'] = assign_post_topics(article, topics)

    # Clean dist
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    # Copy static assets (minify CSS)
    print('Copying assets...')
    (DIST_DIR / 'css').mkdir(parents=True)
    for css_file in sorted(CSS_SRC.glob('*.css')):
        (DIST_DIR / 'css' / css_file.name).write_text(
            minify_css(css_file.read_text(encoding='utf-8')), encoding='utf-8')
    shutil.copytree(JS_SRC, DIST_DIR / 'js')
    if IMG_SRC.exists():
        shutil.copytree(IMG_SRC, DIST_DIR / 'img')

    # Copy post media first. Pages read the built file names from the output folder,
    # because an image only becomes WebP when that is smaller (see _built_media_name).
    print('Copying media...')
    copy_media(posts)

    # Generate home page
    print('Generating home page...')
    (DIST_DIR / 'index.html').write_text(generate_home(posts, articles), encoding='utf-8')

    # Generate about page
    print('Generating about page...')
    about_dir = DIST_DIR / 'about'
    about_dir.mkdir(parents=True)
    (about_dir / 'index.html').write_text(generate_about(), encoding='utf-8')
    if CV_PDF.exists():
        shutil.copy2(CV_PDF, about_dir / 'cv_joaofogoncalves.pdf')

    # Generate the /projects page, and keep its old /work URL alive
    if WORK_FILE.exists():
        print('Generating /projects page...')
        projects_dir = DIST_DIR / 'projects'
        projects_dir.mkdir(parents=True)
        (projects_dir / 'index.html').write_text(generate_projects(), encoding='utf-8')
        work_dir = DIST_DIR / 'work'
        work_dir.mkdir(parents=True)
        (work_dir / 'index.html').write_text(generate_work_redirect(), encoding='utf-8')

    # Generate /now page
    if NOW_FILE.exists():
        print('Generating /now page...')
        now_dir = DIST_DIR / 'now'
        now_dir.mkdir(parents=True)
        (now_dir / 'index.html').write_text(generate_now(posts, topics), encoding='utf-8')

    # Generate /topics pages
    if topics:
        print(f'Generating /topics pages ({len(topics)} topics)...')
        topics_dir = DIST_DIR / 'topics'
        topics_dir.mkdir(parents=True)
        (topics_dir / 'index.html').write_text(generate_topics_index(posts, topics), encoding='utf-8')
        for topic in topics:
            topic_dir = topics_dir / topic['slug']
            topic_dir.mkdir(parents=True)
            (topic_dir / 'index.html').write_text(generate_topic_page(topic, posts), encoding='utf-8')

    # Generate articles section
    if articles or draft_articles:
        articles_dir = DIST_DIR / 'articles'
        articles_dir.mkdir(parents=True, exist_ok=True)

        if articles:
            print(f'Generating articles section ({len(articles)} articles)...')
            (articles_dir / 'index.html').write_text(
                generate_articles_archive(articles, topics), encoding='utf-8')

            for article in articles:
                article_dir = articles_dir / article['year'] / article['month'] / article['slug']
                article_dir.mkdir(parents=True, exist_ok=True)
                html = generate_article_page(article, topics)
                (article_dir / 'index.html').write_text(html, encoding='utf-8')

        if draft_articles:
            print(f'Generating draft articles ({len(draft_articles)} drafts, unlisted)...')
            drafts_root = articles_dir / 'drafts'
            drafts_root.mkdir(parents=True, exist_ok=True)
            for article in draft_articles:
                draft_dir = drafts_root / article['draft_token']
                draft_dir.mkdir(parents=True, exist_ok=True)
                html = generate_article_page(article, topics)
                (draft_dir / 'index.html').write_text(html, encoding='utf-8')
                print(f'  Draft: /articles/drafts/{article["draft_token"]}/  ({article["slug"]})')

        print('Copying article media...')
        copy_article_media(articles + draft_articles)

    # Generate posts archive
    print('Generating posts archive...')
    posts_dir = DIST_DIR / 'posts'
    posts_dir.mkdir(parents=True, exist_ok=True)
    (posts_dir / 'index.html').write_text(generate_posts_archive(posts), encoding='utf-8')
    # One static page per year, so every post is reachable without JavaScript.
    for year, html in generate_posts_year_pages(posts).items():
        (posts_dir / year).mkdir(parents=True, exist_ok=True)
        (posts_dir / year / 'index.html').write_text(html, encoding='utf-8')

    # Generate posts.json
    (posts_dir / 'posts.json').write_text(generate_posts_json(posts), encoding='utf-8')

    # Generate individual post pages
    print(f'Generating {len(posts)} post pages...')
    for i, post in enumerate(posts):
        prev_post = posts[i - 1] if i > 0 else None
        next_post = posts[i + 1] if i < len(posts) - 1 else None

        post_dir = posts_dir / post['year'] / post['month'] / post['slug']
        post_dir.mkdir(parents=True, exist_ok=True)
        html = generate_post_page(post, prev_post, next_post)
        (post_dir / 'index.html').write_text(html, encoding='utf-8')

    # Generate RSS feed
    print('Generating RSS feed...')
    (DIST_DIR / 'feed.xml').write_text(generate_rss(articles), encoding='utf-8')

    # Generate sitemap
    print('Generating sitemap...')
    (DIST_DIR / 'sitemap.xml').write_text(generate_sitemap(posts, articles), encoding='utf-8')

    # Generate robots.txt — disallow drafts tree (noindex meta also set per-page)
    robots = 'User-agent: *\nAllow: /\nDisallow: /articles/drafts/\n'
    if SITE_URL:
        robots += f'Sitemap: {SITE_URL}/sitemap.xml\n'
    (DIST_DIR / 'robots.txt').write_text(robots, encoding='utf-8')

    # Generate .htaccess: the redirect for the old /work URL, cache headers, and compression
    htaccess = '''\
# The Work page is now Projects. Browsers keep the #anchor of the old link.
RedirectMatch 301 ^/work/?$ /projects/

# Cache static assets aggressively (CSS/JS use ?v= cache busters)
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType text/css "access plus 1 year"
  ExpiresByType application/javascript "access plus 1 year"
  ExpiresByType image/webp "access plus 1 year"
  ExpiresByType image/png "access plus 1 year"
  ExpiresByType image/jpeg "access plus 1 year"
  ExpiresByType image/x-icon "access plus 1 year"
  ExpiresByType image/svg+xml "access plus 1 year"
  ExpiresByType application/pdf "access plus 1 year"
  ExpiresByType font/woff2 "access plus 1 year"
  ExpiresByType text/html "access plus 0 seconds"
  ExpiresByType application/xml "access plus 1 hour"
  ExpiresByType application/json "access plus 1 hour"
</IfModule>

# Gzip compression
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/css application/javascript application/json application/xml text/xml image/svg+xml
</IfModule>
'''
    (DIST_DIR / '.htaccess').write_text(htaccess, encoding='utf-8')

    print(f'\nBuild complete! Output in {DIST_DIR}')
    print(f'  {len(posts)} post pages')
    print(f'  {len(articles)} article pages')
    print(f'  Global files: home, about, posts, articles, posts.json, feed.xml, sitemap.xml')


if __name__ == '__main__':
    build()
