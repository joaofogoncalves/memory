#!/usr/bin/env python3
"""Static site builder for a LinkedIn post archive.

Reads markdown posts from posts/ and optional cv.md, generates a static HTML
site following the 'Brutalist Compiler' design system.

Site identity is configured in config/site.yaml (see config/site.yaml.example).

Usage: python web/build.py
"""

import hashlib
import json
import math
import os
import re
import shutil
from datetime import datetime, timezone
from email.utils import format_datetime as _fmt_rfc2822
from html import escape, unescape
from pathlib import Path
from typing import Optional

import markdown
import yaml
from dotenv import load_dotenv
from PIL import Image
from slugify import slugify

import worlds

load_dotenv(Path(__file__).resolve().parent.parent / '.env')

# ============================================================
# Brand constants
# ============================================================

# Company names always render in their own brand color — never change without explicit consent.
# Tribe AI: #65d9ee is Tribe's --color-brand (the blue). It replaced Tribe's accent orange
# (#ff7c0f) on 2026-12-09 at João's request.
BRAND_COLORS = {
    'BRIDGE IN': '#cc0000',
    'Tribe AI': '#65d9ee',
}

# Longest name first, so a name containing another is matched whole.
_BRAND_RE = re.compile(
    '|'.join(re.escape(n) for n in sorted(BRAND_COLORS, key=len, reverse=True))
)


def style_brands(html: str) -> str:
    """Apply brand color styling to every company name in BRAND_COLORS."""
    def _wrap(m: 're.Match') -> str:
        name = m.group(0)
        return f'<span style="color:{BRAND_COLORS[name]};font-weight:600">{name}</span>'
    return _BRAND_RE.sub(_wrap, html)


# Back-compat alias for existing call sites.
style_bridge_in = style_brands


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
        'hero_subline': cfg.get('hero_subline', ''),
        'hero_proof': cfg.get('hero_proof', ''),
        'show_hero_stats': bool(cfg.get('show_hero_stats', True)),
        'about_teaser': cfg.get('about_teaser', ''),
        'footer_text': cfg.get('footer_text', cfg.get('site_name', 'My Site')),
        'speaking_text': cfg.get('speaking_text', ''),
        'thesis': cfg.get('thesis', ''),
        'newsletter_url': cfg.get('newsletter_url', ''),
        'featured_posts': cfg.get('featured_posts', []) or [],
        'topics': cfg.get('topics', []) or [],
    }

SITE = _load_site_config()
SITE_NAME = SITE['site_name']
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


# Compute once at build time so every page gets the same version strings
_CSS_VER = _asset_hash(CSS_SRC / 'style.css')
_JS_VER = _asset_hash(JS_SRC / 'posts.js')

# Read critical CSS for inlining (above-the-fold styles)
_CRITICAL_CSS_PATH = CSS_SRC / 'critical.css'
_CRITICAL_CSS = _CRITICAL_CSS_PATH.read_text(encoding='utf-8') if _CRITICAL_CSS_PATH.exists() else ''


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
            'tags': [str(t) for t in (fm.get('tags', []) or [])],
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
            'tags': [str(t) for t in (fm.get('tags', []) or [])],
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

_GFONTS_URL = (
    'https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,300..900;1,300..700&'
    'family=JetBrains+Mono:wght@400;500&family=Newsreader:ital,wght@0,400;0,600;0,700;1,400&'
    'family=Space+Grotesk:wght@400;500;600&display=swap'
)

GOOGLE_FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    f'<link rel="stylesheet" href="{_GFONTS_URL}" media="print" onload="this.media=\'all\'">'
    f'<noscript><link rel="stylesheet" href="{_GFONTS_URL}"></noscript>'
)


_WORLD_FONTS_URL = (
    'https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&'
    'family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600&'
    'family=JetBrains+Mono:wght@400;500&'
    'family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..600&display=swap'
)

# Fonts for world pages (home, essays). Archivo's width axis drives the display type.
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
    img = og_image or f'{prefix}img/headshot.jpg'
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


def head_html(title: str, depth: int = 0, extra_head: str = '',
              description: str = '', og_type: str = 'website', og_image: str = '',
              jsonld: str = '', noindex: bool = False,
              large_image: bool = False, canonical_path: str = '',
              world_css: Optional[list] = None, theme_color: str = '#0e131e') -> str:
    """Generate <head> with proper relative paths.

    `world_css` switches the page to the world design (home, essays): pass the
    stylesheet file names from web/css to load, in order, for example
    ['chrome.css', 'essay.css']. The page then skips critical.css, style.css and
    posts.js, and loads the world fonts. `theme_color` sets the browser UI color.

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
    if world_css is not None:
        styles = WORLD_FONTS + ''.join(
            f'<link rel="stylesheet" href="{prefix}css/{name}?v={asset_ver("css", name)}">'
            for name in world_css)
    else:
        styles = (
            f'<style>{minify_css(_CRITICAL_CSS)}</style>\n  {GOOGLE_FONTS}\n'
            f'  <link rel="stylesheet" href="{prefix}css/style.css?v={_CSS_VER}" media="print" onload="this.media=\'all\'">\n'
            f'  <noscript><link rel="stylesheet" href="{prefix}css/style.css?v={_CSS_VER}"></noscript>\n'
            f'  <script src="{prefix}js/posts.js?v={_JS_VER}" defer></script>')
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


# Shared JG monogram path data (verbatim from web/img/logo.svg). Used inline by
# the nav logo (so currentColor + the glitch hover work) and by the self-drawing
# route loader. pathLength="1" on the loader copy keeps the stroke-draw math trivial.
_LOGO_PATH_A = 'M0,0 L225,0 L217,16 L212,26 L213,384 L225,406 L225,407 L14,407 L14,298 L22,291 L52,261 L60,254 L88,226 L89,226 L89,308 L77,325 L76,326 L75,345 L150,345 L150,62 L54,62 L42,49 L35,41 L23,27 L13,16 L6,8 Z'
_LOGO_PATH_B = 'M0,0 L211,0 L212,138 L211,150 L137,150 L143,138 L149,128 L150,62 L75,62 L75,345 L150,345 L149,262 L136,275 L129,283 L125,285 L123,289 L116,295 L115,297 L113,297 L113,193 L211,193 L211,407 L0,407 L2,402 L13,382 L13,24 L1,3 Z'

NAV_LOGO_SVG = (
    '<svg class="nav-logo" viewBox="0 0 563 563" width="24" height="24" '
    'fill="currentColor" role="img" aria-label="JG" focusable="false">'
    f'<path d="{_LOGO_PATH_A}" transform="translate(51,76)"/>'
    f'<path d="{_LOGO_PATH_B}" transform="translate(290,76)"/>'
    '</svg>'
)

# Full-screen route loader: the JG draws itself, then the overlay fades out on
# window.load. Inline <script> attaches the listener during parse; a CSS autohide
# in critical.css is the no-JS fallback so it can never get stuck. Styled via
# critical.css (inlined) so it paints on the first frame, before stylesheets load.
ROUTE_LOADER = (
    '<div id="route-loader" aria-hidden="true">'
    '<svg viewBox="0 0 563 563" width="84" height="84" focusable="false">'
    f'<path d="{_LOGO_PATH_A}" transform="translate(51,76)" pathLength="1"/>'
    f'<path d="{_LOGO_PATH_B}" transform="translate(290,76)" pathLength="1"/>'
    '</svg></div>'
    '<script>(function(){var l=document.getElementById("route-loader");if(!l)return;'
    'var hide=function(){l.classList.add("loaded");};'
    'if(document.readyState==="complete"){hide();}'
    'else{window.addEventListener("load",hide);setTimeout(hide,1800);}'
    'window.addEventListener("pageshow",function(e){if(e.persisted)hide();});})();</script>'
)


def nav_html(active: str = '', depth: int = 0, transparent: bool = False) -> str:
    prefix = '../' * depth
    cls = lambda name: ' class="active" aria-current="page"' if active == name else ''
    articles_link = (
        f'<a href="{prefix}articles/"{cls("articles")}>Articles</a>'
        if _has_public_articles() else ''
    )
    now_link = (
        f'<a href="{prefix}now/"{cls("now")}>Now</a>'
        if NOW_FILE.exists() else ''
    )
    work_link = (
        f'<a href="{prefix}work/"{cls("work")}>Work</a>'
        if WORK_FILE.exists() else ''
    )
    subscribe_link = (
        f'<a href="{SITE["newsletter_url"]}" target="_blank" rel="noopener" class="nav-cta">Subscribe</a>'
        if SITE.get('newsletter_url') else ''
    )
    nav_cls = 'nav nav--transparent' if transparent else 'nav'
    return f'''{ROUTE_LOADER}
<nav class="{nav_cls}">
  <div class="nav-inner">
    <div class="nav-brand">
      <a href="{prefix}" class="nav-logo-link" aria-label="Home">{NAV_LOGO_SVG}</a>
      <a href="https://www.tribe.ai/" target="_blank" rel="noopener" class="nav-company">Tribe AI</a>
    </div>
    <button class="nav-toggle" aria-label="Menu" aria-expanded="false" aria-controls="nav-menu">
      <span class="nav-toggle-bar"></span>
      <span class="nav-toggle-bar"></span>
      <span class="nav-toggle-bar"></span>
    </button>
    <div class="nav-links" id="nav-menu">
      <a href="{prefix}about/"{cls("about")}>About</a>
      {work_link}
      {articles_link}
      <a href="{prefix}posts/"{cls("posts")}>Posts</a>
      {now_link}
      {subscribe_link}
    </div>
  </div>
</nav>
<main>'''


def world_menu_html(depth: int = 0) -> str:
    """Return the full-page menu for world pages (home, essays).

    Pair it with ``worlds.MENU_BUTTON`` in the page's top bar, and load
    ``css/chrome.css`` and ``js/chrome.js``.
    """
    prefix = '../' * depth
    entries = [('About', f'{prefix}about/')]
    if WORK_FILE.exists():
        entries.append(('Work', f'{prefix}work/'))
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
    return worlds.menu_html(SITE_NAME, prefix or './', entries, socials, 'Lisbon')


def asset_ver(kind: str, name: str) -> str:
    """Return a short content hash for a file in web/css or web/js, for cache-busting query strings."""
    return _asset_hash((CSS_SRC if kind == 'css' else JS_SRC) / name)


SVG_LINKEDIN = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>'
SVG_GITHUB = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg>'
SVG_X = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>'
SVG_SUBSTACK = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M22.539 8.242H1.46V5.406h21.08v2.836zM1.46 10.812V24L12 18.11 22.54 24V10.812H1.46zM22.54 0H1.46v2.836h21.08V0z"/></svg>'
SVG_RSS = '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M6.18 15.64a2.18 2.18 0 010 4.36 2.18 2.18 0 010-4.36M4 4.44A15.56 15.56 0 0119.56 20h-2.83A12.73 12.73 0 004 7.27V4.44m0 5.66a9.9 9.9 0 019.9 9.9h-2.83A7.07 7.07 0 004 12.93V10.1z"/></svg>'


def footer_html() -> str:
    social_links = ''
    if LINKEDIN:
        social_links += f'<a href="{LINKEDIN}" target="_blank" rel="noopener" aria-label="LinkedIn">{SVG_LINKEDIN}</a>'
    if GITHUB:
        social_links += f'<a href="{GITHUB}" target="_blank" rel="noopener" aria-label="GitHub">{SVG_GITHUB}</a>'
    if TWITTER:
        social_links += f'<a href="{TWITTER}" target="_blank" rel="noopener" aria-label="X">{SVG_X}</a>'
    if SUBSTACK:
        social_links += f'<a href="{SUBSTACK}" target="_blank" rel="noopener" aria-label="Substack">{SVG_SUBSTACK}</a>'
    social_links += f'<a href="/feed.xml" aria-label="RSS feed">{SVG_RSS}</a>'
    links_div = f'<div class="footer-links">{social_links}</div>' if social_links else ''

    return f'''</main>
<button class="scroll-top" id="scroll-top" aria-label="Scroll to top">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>
</button>
<footer class="footer">
  <div class="footer-inner">
    <span>{escape(SITE['footer_text'])}</span>
    {links_div}
  </div>
</footer>'''


def render_tags_html(tags: list, limit: int = 5) -> str:
    """Render tag pills."""
    return ''.join(
        f'<span class="tag">{escape(str(t))}</span>'
        for t in tags[:limit]
    )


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


def newsletter_cta_html() -> str:
    """Render a minimal newsletter subscription prompt if configured."""
    url = SITE.get('newsletter_url', '')
    if not url:
        return ''
    return (
        f'<div class="newsletter-cta">'
        f'<span class="newsletter-cta-text">If this resonates →</span>'
        f'<a href="{url}" target="_blank" rel="noopener" class="newsletter-cta-link">Subscribe for more</a>'
        f'</div>'
    )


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


def render_card(post: dict, depth: int = 0) -> str:
    """Render a post card for the home/posts page."""
    prefix = '../' * depth
    url = prefix + post['url'].lstrip('/')
    if not url.endswith('/'):
        url += '/'
    tags_html = render_tags_html(post['tags'])

    thumb = ''
    if post.get('media'):
        thumb_fname = _webp_name(post['media'][0])
        thumb_src = prefix + f"posts/{post['year']}/{post['month']}/{post['slug']}/media/{thumb_fname}"
        thumb = f'<img class="card-thumb" src="{thumb_src}" alt="" loading="lazy">'

    card_cls = 'card card-with-thumb' if thumb else 'card'

    return f'''<div class="{card_cls}">
  <div class="card-body">
    <div class="card-title"><a href="{url}">{escape(post['title'])}</a></div>
    <div class="card-preview">{escape(post['preview'])}</div>
    <div class="card-footer"><div class="card-tags">{tags_html}</div><div class="card-meta"><span class="card-date">{post['date']}</span><span class="card-reading-time">{post['reading_time']}</span></div></div>
  </div>
  {thumb}
</div>'''


def render_featured_card(post: dict, depth: int = 0) -> str:
    """Render a larger featured post card."""
    prefix = '../' * depth
    url = prefix + post['url'].lstrip('/')
    if not url.endswith('/'):
        url += '/'
    tags_html = render_tags_html(post['tags'])

    image = ''
    if post.get('media'):
        img_fname = _webp_name(post['media'][0])
        img_src = prefix + f"posts/{post['year']}/{post['month']}/{post['slug']}/media/{img_fname}"
        image = f'<img class="card-image" src="{img_src}" alt="" loading="lazy">'

    return f'''<div class="card-featured">
  {image}
  <div class="card-title"><a href="{url}">{escape(post['title'])}</a></div>
  <div class="card-preview">{escape(post['preview'])}</div>
  <div class="card-footer"><div class="card-tags">{tags_html}</div><div class="card-meta"><span class="card-date">{post['date']}</span><span class="card-reading-time">{post['reading_time']}</span></div></div>
</div>'''


# ============================================================
# Page Generators
# ============================================================

def assign_post_topics(post: dict, topics: list[dict]) -> list[dict]:
    """Return topics that match this post's tags."""
    post_tags = {t.lower() for t in post.get('tags', [])}
    return [
        t for t in topics
        if post_tags & {tag.lower() for tag in (t.get('tags') or [])}
    ]


def _now_badges(content: str) -> str:
    """Extract h2 section titles from now.md and render as status badges."""
    headings = re.findall(r'^## (.+)$', content, re.MULTILINE)
    if not headings:
        return ''
    badges = ''.join(
        f'<span class="now-badge"><span class="now-badge-value">{escape(h)}</span></span>'
        for h in headings
    )
    return f'<div class="now-badges">{badges}</div>'


def generate_now(posts: list[dict] = None, topics: list[dict] = None) -> str:
    """Generate the /now page from now.md."""
    if NOW_FILE.exists():
        _, content = parse_frontmatter(NOW_FILE.read_text(encoding='utf-8'))
        md_renderer.reset()
        # The page header owns the title and updated metadata. Remove those lines
        # from the Markdown body to avoid rendering a duplicate, raw header block.
        body_content = re.sub(r'^# Now\s*\n+', '', content, count=1)
        m = re.search(r'(?m)^_[Ll]ast updated[^_]*_\s*\n*', body_content)
        last_mod = ''
        if m:
            md_renderer.reset()
            _lm = md_renderer.convert(m.group(0).strip().strip('_'))
            _lm = re.sub(r'^<p>|</p>$', '', _lm.strip())
            last_mod = f'<p class="post-stats">{_lm}</p>'
            md_renderer.reset()
            body_content = body_content[:m.start()] + body_content[m.end():]
        body_html = style_bridge_in(autolink_urls(md_renderer.convert(body_content)))
        badges_html = _now_badges(content)
    else:
        body_html = '<p class="muted">Add a <code>content/now.md</code> file to populate this page.</p>'
        badges_html = ''
        last_mod = ''

    topics_section = _topics_home_html(posts or [], topics or [])

    return f'''{head_html("Now", depth=1, description=f"What {SITE_NAME} is doing now.", canonical_path='/now/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='now', depth=1)}

<div class="page-container">
  <div class="about-header">
    <h1>Now</h1>
    {last_mod}
    {badges_html}
  </div>
  <div class="post-content now-content">
    {body_html}
  </div>
  {topics_section}
</div>

{footer_html()}
</body>
</html>'''


def generate_topics_index(posts: list[dict], topics: list[dict]) -> str:
    """Generate the /topics/ index page."""
    cards_html = ''
    for topic in topics:
        topic_posts = [p for p in posts if any(t['slug'] == topic['slug'] for t in p.get('topics', []))]
        count = len(topic_posts)
        if count == 0:
            continue
        url = f'{topic["slug"]}/'
        desc = escape(topic.get('description', ''))
        cards_html += f'''<a href="{url}" class="topic-card reveal">
  <div class="topic-card-name">{escape(topic["name"])}</div>
  <div class="topic-card-desc">{desc}</div>
  <div class="topic-card-count">{count} posts</div>
</a>\n'''

    return f'''{head_html("Topics", depth=1, description=f"Writing themes by {SITE_NAME}.", canonical_path='/topics/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='topics', depth=1)}

<div class="page-container">
  <div class="about-header">
    <h1>Topics</h1>
  </div>
  <div class="topics-grid">
    {cards_html}
  </div>
</div>

{footer_html()}
</body>
</html>'''


def generate_topic_page(topic: dict, posts: list[dict]) -> str:
    """Generate a /topics/{slug}/ page listing all posts in that topic."""
    topic_posts = [p for p in posts if any(t['slug'] == topic['slug'] for t in p.get('topics', []))]
    total = len(topic_posts)

    archive_html = ''
    current_year = ''
    for p in topic_posts:
        if p['year'] != current_year:
            current_year = p['year']
            archive_html += f'<div class="archive-year-header">{current_year}</div>\n'
        tags = render_tags_html(p['tags'], limit=3)
        url = f"../../posts/{p['year']}/{p['month']}/{p['slug']}/"
        archive_html += f'''<div class="archive-row reveal">
  <span class="archive-date">{p['date']}</span>
  <span class="archive-title"><a href="{url}">{escape(p['title'])}</a></span>
  <span class="archive-tags">{tags}</span>
</div>\n'''

    desc = escape(topic.get('description', ''))
    return f'''{head_html(topic["name"], depth=2, description=topic.get("description", ""), canonical_path=f'/topics/{topic["slug"]}/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='topics', depth=2)}

<div class="page-container">
  <div class="about-header">
    <div class="topic-breadcrumb"><a href="../../topics/">Topics</a> /</div>
    <h1>{escape(topic["name"])}</h1>
    <p class="muted">{desc}</p>
    <p class="post-stats">{total} posts</p>
  </div>
  <div class="archive-list">
    {archive_html}
  </div>
</div>

{footer_html()}
</body>
</html>'''


def render_article_card(article: dict, depth: int = 0) -> str:
    """Render an article card with hero image, title, and subtitle."""
    prefix = '../' * depth
    url = prefix + article['url'].lstrip('/')
    if not url.endswith('/'):
        url += '/'
    tags_html = render_tags_html(article['tags'])

    hero = ''
    if article.get('hero_image'):
        hero_fname = _webp_name(article['hero_image'])
        hero_src = prefix + f"articles/{article['year']}/{article['month']}/{article['slug']}/{hero_fname}"
        hero = f'<img class="article-card-hero" src="{hero_src}" alt="" loading="lazy">'

    subtitle_html = ''
    if article.get('subtitle'):
        subtitle_html = f'<div class="article-card-subtitle">{escape(article["subtitle"])}</div>'

    return f'''<a href="{url}" class="article-card">
  {hero}
  <div class="article-card-body">
    <div class="article-card-title">{escape(article['title'])}</div>
    {subtitle_html}
    <div class="card-footer"><div class="card-tags">{tags_html}</div><div class="card-meta"><span class="card-date">{article['date']}</span><span class="card-reading-time">{article['reading_time']}</span></div></div>
  </div>
</a>'''


def _render_work_entry(title: str, body_md: str, stack: str, links: str) -> str:
    """Render one work.md entry as a card."""
    body_html = ''
    if body_md:
        md_renderer.reset()
        body_html = style_bridge_in(autolink_urls(md_renderer.convert(body_md)))

    stack_html = ''
    if stack:
        pills = ''.join(
            f'<span class="work-tech">{escape(s)}</span>'
            for s in (p.strip() for p in re.split(r'\s*[,·]\s*', stack))
            if s
        )
        stack_html = f'\n  <div class="work-stack">{pills}</div>'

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
                    f'<a href="{escape(href)}" target="_blank" rel="noopener">{escape(part)}</a>'
                )
            else:
                anchors.append(f'<span>{escape(part)}</span>')
        if anchors:
            links_html = f'\n  <div class="work-links">{"".join(anchors)}</div>'

    return (
        '<article class="work-card">\n'
        f'  <h2 class="work-card-title">{escape(title)}</h2>\n'
        f'  <div class="work-card-body">{body_html}</div>'
        f'{stack_html}{links_html}\n'
        '</article>'
    )


def generate_work() -> str:
    """Generate the /work page from work.md."""
    _, content = parse_frontmatter(WORK_FILE.read_text(encoding='utf-8'))
    sections = _parse_cv_sections(content)

    intro_raw = sections.pop('_intro', '')
    if not isinstance(intro_raw, str):
        intro_raw = ''
    intro_md = '\n'.join(
        l for l in intro_raw.split('\n') if not l.strip().startswith('# ')
    ).strip()
    intro_html = f'<p class="work-intro">{escape(intro_md)}</p>' if intro_md else ''

    cards = []
    for title, text in sections.items():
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
        body_md = '\n'.join(body_lines).strip()
        cards.append(_render_work_entry(title, body_md, stack, links))

    cards_html = '\n'.join(cards)

    return f'''{head_html("Work", depth=1, description=f"Selected things {SITE_NAME} has built and shipped: agentic systems, production RAG, and open-source tools.", canonical_path='/work/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='work', depth=1)}

<div class="page-container">
  <div class="about-header">
    <h1>Work</h1>
  </div>
  {intro_html}
  <div class="work-grid">
    {cards_html}
  </div>
</div>

{footer_html()}
</body>
</html>'''


def generate_articles_archive(articles: list[dict], topics: list[dict]) -> str:
    """Generate the /articles/ archive page."""
    total = len(articles)

    cards_html = '\n'.join(render_article_card(a, depth=1) for a in articles)

    return f'''{head_html("Articles", depth=1, description=f"Long-form writing by {SITE_NAME}.", canonical_path='/articles/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='articles', depth=1)}

<div class="page-container">
  <div class="posts-header">
    <h1>Articles</h1>
    <span class="posts-count">{total} articles</span>
    <p class="posts-description">Long-form essays on AI, engineering, and the judgment that doesn't automate.</p>
  </div>

  <div class="articles-grid">
    {cards_html}
  </div>

  {newsletter_cta_html()}
</div>

{footer_html()}
</body>
</html>'''


# ---- Essay pages: the "worlds" design ----

# Sets the `js` class before first paint. Every state that hides or pins content
# is scoped to it in essay.css, so the page stays readable without JavaScript.
_ESSAY_JS_GATE = '<script>document.documentElement.classList.add("js")</script>'

# Ids already used by the essay page chrome. Section ids must not collide with them.
_ESSAY_RESERVED_IDS = {'menu', 'menu-open', 'menu-close', 'essay', 'top', 'chip', 'chip-panel', 'next-title'}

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
    bare-URL links, brand colors, WebP image names, external-link attributes), then
    reshapes the HTML for the essay design: numbered h2s with ids, framed images
    with dimensions, and scrollable tables.

    Returns:
        The body HTML and the contents list as ``(id, number, label)`` tuples.
    """
    md_renderer.reset()
    body = externalize_links(_rewrite_img_to_webp(style_bridge_in(autolink_urls(
        md_renderer.convert(expand_wide_fences(article['content']))))))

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
        f'<section class="next" style="{worlds.world_vars(world)}" aria-labelledby="next-title">'
        f'<div class="word" aria-hidden="true">{escape(world["word"])}</div>{plate}'
        f'<div class="in"><p class="lbl"><b>Next essay</b> · {number:02d} · '
        f'<time datetime="{nxt["date"]}">{_essay_date(nxt["date"])}</time> · {nxt["reading_time"]}</p>'
        f'<h2 id="next-title"><a href="{href}">{escape(nxt["title"])}</a></h2>{sub_html}'
        f'<span class="go" aria-hidden="true">Keep reading →</span></div>'
        f'<a class="cover" href="{href}" tabindex="-1" aria-hidden="true"></a></section>')


def _essay_footer_html(prefix: str, style: str) -> str:
    """Return the page footer: plain site links (the menu needs JavaScript) and social links."""
    pages = [('Home', prefix or './'), ('About', f'{prefix}about/')]
    if WORK_FILE.exists():
        pages.append(('Work', f'{prefix}work/'))
    pages.append(('Articles', f'{prefix}articles/'))
    pages.append(('Posts', f'{prefix}posts/'))
    if SITE.get('topics'):
        pages.append(('Topics', f'{prefix}topics/'))
    if NOW_FILE.exists():
        pages.append(('Now', f'{prefix}now/'))
    socials = [(label, href) for label, href in (
        ('LinkedIn', LINKEDIN), ('GitHub', GITHUB), ('X', TWITTER), ('Substack', SUBSTACK)) if href]
    if SITE.get('newsletter_url'):
        socials.append(('Subscribe', SITE['newsletter_url']))
    pages_html = ''.join(f'<a href="{href}">{label}</a>' for label, href in pages)
    socials_html = ''.join(
        f'<a href="{escape(href)}" target="_blank" rel="noopener">{label}</a>' for label, href in socials)
    socials_html += f'<a href="{prefix}feed.xml">RSS</a>'
    return (
        f'<footer class="site-foot" style="{style}">'
        f'<nav class="lbl" aria-label="Site">{pages_html}</nav>'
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
                     world_css=['chrome.css', 'essay.css'],
                     theme_color=world['ground'])

    return f'''{head}
<body id="top">
<a class="skip" href="#essay">Skip to the essay</a>
<div class="prog" aria-hidden="true"></div>
<div class="bar">
  <a class="n" href="{prefix}">{escape(SITE_NAME)}</a>
  <div class="bar-r">{chip_html}{worlds.MENU_BUTTON}</div>
  {chip_panel}
</div>
{world_menu_html(depth)}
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
<div class="sheet" id="essay">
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


def _topics_home_html(posts: list[dict], topics: list[dict]) -> str:
    """Render the top 3 topics (by post count) as cards on the home page."""
    if not topics:
        return ''
    scored = []
    for topic in topics:
        count = sum(
            1 for p in posts
            if any(t['slug'] == topic['slug'] for t in p.get('topics', []))
        )
        if count:
            scored.append((count, topic))
    if not scored:
        return ''
    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:3]

    cards_html = ''
    for count, topic in top:
        url = f'/topics/{topic["slug"]}/'
        desc = escape(topic.get('description', ''))
        cards_html += f'''<a href="{url}" class="topic-card reveal">
      <div class="topic-card-name">{escape(topic["name"])}</div>
      <div class="topic-card-desc">{desc}</div>
      <div class="topic-card-count">{count} posts</div>
    </a>\n'''

    return f'''<section class="section" aria-label="Topics">
    <div class="section-header">
      <div class="section-title">Topics</div>
      <a href="topics/" class="view-all">All topics &rarr;</a>
    </div>
    <div class="topics-grid">
      {cards_html}
    </div>
  </section>'''


# ============================================================
# Home page (direction F: each essay is a world)
# ============================================================

# Essays in the hero carousel. The ones after the first also show as bento cards.
_HOME_WORLD_COUNT = 5
_HOME_NOTE_COUNT = 6
_HOME_WORK_COUNT = 4
# Decorative words for the band under the hero. Odd entries render outlined.
_HOME_MARQUEE = ('Essays', 'Notes', 'Work', 'Judgment', 'Agents', 'Craft')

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


def _home_note_title(title: str) -> str:
    """Shorten a post title to its first sentence for the notes list.

    `extract_title()` cuts the first line of a post at 120 characters, which can
    end mid-word. A cut title with no sentence end gets trimmed to a whole word.
    """
    m = re.match(r'^(.+?[.?!]["”\']?)(?:\s|$)', title)
    if m and len(m.group(1)) >= 30:
        return m.group(1)
    if len(title) >= 120:
        return title.rsplit(' ', 1)[0].rstrip(',;:') + '…'
    return title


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
    def _wrap(m: 're.Match') -> str:
        name = m.group(0)
        color = BRAND_COLORS[name]
        return f'<span class="brand" style="--b:{color};--bt:{_chip_ink(color)}">{name}</span>'
    return _BRAND_RE.sub(_wrap, html)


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

    return f'''<article class="world{' on' if first else ''}" data-vars="{worlds.world_vars(world)}" aria-label="Essay {index + 1}: {escape(article['title'])}">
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


def _home_marquee_html() -> str:
    """Render the decorative word band under the hero. The words repeat so the band stays full."""
    parts = []
    for i, word in enumerate(_HOME_MARQUEE * 2):
        parts.append(f'<span>{word}</span>' if i % 2 else word)
    return f'<div class="marq" aria-hidden="true"><div>{" <b>✳</b> ".join(parts)}</div></div>'


def _home_thesis_section_html() -> str:
    """Render the thesis block from `thesis` in site.yaml.

    The last sentence becomes the smaller side note. In the lead, `*word*`
    renders in the accent color.
    """
    thesis = (SITE.get('thesis') or '').strip()
    if not thesis:
        return ''
    sentences = re.split(r'(?<=[.?!])\s+', thesis)
    lead, side = (' '.join(sentences[:-1]), sentences[-1]) if len(sentences) > 1 else (thesis, '')
    lead_html = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', escape(lead))
    side_html = f'<p class="p">{_home_brands(escape(side))}</p>' if side else ''
    first_name = SITE_NAME.split()[0] if SITE_NAME.split() else SITE_NAME
    return f'''<section class="thesis" aria-label="Thesis"><span class="m rv"><b>Thesis</b></span>
  <p class="q rv">{lead_html}</p>
  <div class="rv">{side_html}<p class="more"><a class="pill" href="about/">About {escape(first_name)}</a></p></div></section>'''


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


def _home_work_entries(limit: int = _HOME_WORK_COUNT) -> list[dict]:
    """Return the first entries of work.md as dicts with `title` and `stack` (up to four short items)."""
    if not WORK_FILE.exists():
        return []
    _, content = parse_frontmatter(WORK_FILE.read_text(encoding='utf-8'))
    sections = _parse_cv_sections(content)
    sections.pop('_intro', None)
    out = []
    for title, text in list(sections.items())[:limit]:
        m = re.search(r'^Stack:\s*(.+)$', text, re.IGNORECASE | re.MULTILINE)
        stack = [re.sub(r'\s*\(.*?\)', '', s).strip() for s in re.split(r'\s*[,·]\s*', m.group(1))] if m else []
        out.append({'title': title, 'stack': [s for s in stack if s][:4]})
    return out


def _home_nav_links() -> list[tuple[str, str]]:
    """Return the site's main `(label, href)` links, matching the entries of the full-page menu."""
    links = [('About', 'about/')]
    if WORK_FILE.exists():
        links.append(('Work', 'work/'))
    if _has_public_articles():
        links.append(('Articles', 'articles/'))
    links.append(('Posts', 'posts/'))
    if NOW_FILE.exists():
        links.append(('Now', 'now/'))
    if SITE.get('newsletter_url'):
        links.append(('Subscribe', SITE['newsletter_url']))
    return links


def _home_link(label: str, href: str) -> str:
    """Return an anchor. External links open in a new tab."""
    ext = ' target="_blank" rel="noopener"' if href.startswith('http') else ''
    return f'<a href="{escape(href)}"{ext}>{escape(label)}</a>'


def _home_bento_html(posts: list[dict], items: list[tuple[dict, dict]]) -> str:
    """Render the bento: name and proof, headshot, essay cards, latest notes, shipped work, subscribe."""
    arrow = '<span class="ar" aria-hidden="true">→</span>'

    # Name card. Each word of the name is a line, so home.js can reveal them one by one.
    role = _home_role_html()
    role_html = f'<span class="m tag"><b>●</b> {role}</span>' if role else ''
    lines = ''.join(f'<span class="ln" aria-hidden="true"><span>{escape(w)}</span></span>'
                    for w in SITE['hero_title'].split())
    proof = SITE.get('hero_proof', '')
    proof_html = f'<p>{_home_brands(escape(proof))}</p>' if proof else ''
    name = (f'<section class="c name rv" aria-label="About">{role_html}'
            f'<h1 aria-label="{escape(SITE["hero_title"])}">{lines}</h1>{proof_html}</section>')
    me = (f'<div class="c me rv"><img class="drift" src="img/headshot.jpg" '
          f'alt="Portrait of {escape(SITE_NAME)}" loading="lazy" decoding="async"></div>')

    # Essay cards: the essays after the first one. They share the row evenly.
    rest = items[1:]
    span = 12 // len(rest) if rest else 12
    cards = ''
    for i, (a, w) in enumerate(rest, 2):
        card_src = _home_small_image(a, w['key'], 'card')
        img = (f'<img class="drift" src="{card_src}" alt="" loading="lazy" decoding="async">'
               if card_src else '')
        cards += (
            f'<a class="c e rv" style="--span:{span}" href="{_home_href(a["url"])}">'
            f'<div class="th">{img}<span class="no" aria-hidden="true">{i:02d}</span></div>'
            f'<div class="bd"><span class="m"><b>{i:02d}</b> · {_home_date(a["date"])}'
            f'<span class="go" aria-hidden="true">Read →</span></span>'
            f'<h3><span>{_home_brands(escape(a["title"]))}</span></h3></div></a>')

    # Latest notes.
    notes = ''
    recent = sorted(posts, key=lambda p: p['date'], reverse=True)[:_HOME_NOTE_COUNT]
    if recent:
        rows = ''.join(
            f'<a class="row" style="--i:{i}" href="{_home_href(p["url"])}"><span class="m">{p["date"]}</span>'
            f'<span class="t">{_home_brands(escape(_home_note_title(p["title"])))}</span>{arrow}</a>'
            for i, p in enumerate(recent))
        notes = (f'<section class="c notes rv" aria-labelledby="notes-title"><div class="hd">'
                 f'<h2 class="m" id="notes-title"><b>Notes</b> · latest</h2>'
                 f'<a class="m all" href="posts/">All posts {arrow}</a></div>{rows}</section>')

    # Shipped work.
    work = ''
    entries = _home_work_entries()
    if entries:
        tiles = ''.join(
            f'<a class="tile" style="--i:{i}" href="work/"><h3>{escape(e["title"])}</h3>'
            f'<span class="m">{escape(" · ".join(e["stack"]))}</span>'
            f'<span class="ar" aria-hidden="true">↗</span></a>'
            for i, e in enumerate(entries))
        work = (f'<section class="c work rv" aria-labelledby="work-title"><div class="hd">'
                f'<h2 class="m" id="work-title"><b>Work</b> · shipped</h2>'
                f'<a class="m all" href="work/">All work {arrow}</a></div>'
                f'<div class="wg">{tiles}</div></section>')
    if notes and not work:
        notes = notes.replace('class="c notes rv"', 'class="c notes wide rv"', 1)
    if work and not notes:
        work = work.replace('class="c work rv"', 'class="c work wide rv"', 1)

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
    nav = ''.join(_home_link(label, href) for label, href in _home_nav_links())
    socials = ' · '.join(
        _home_link(label, href) for label, href in (
            ('LinkedIn', LINKEDIN), ('GitHub', GITHUB), ('X', TWITTER), ('Substack', SUBSTACK),
            ('RSS', 'feed.xml')) if href)
    return f'''<footer class="foot">
  <nav class="foot-nav m" id="site-nav" aria-label="Site">{nav}</nav>
  <div class="foot-row"><span class="m">{escape(SITE['footer_text'])}</span><span class="m">{socials}</span></div>
</footer>'''


def generate_home(posts: list[dict], articles: Optional[list[dict]] = None) -> str:
    """Generate the home page HTML.

    The hero is a carousel of the newest public essays, each shown as a world from
    `worlds.get_world()`. The bento below carries the name and proof line, the other
    essays, the latest notes, shipped work, and the subscribe block.

    Args:
        posts: Short-form posts from `parse_all_posts()`.
        articles: Public (non-draft) articles from `parse_all_articles()`.

    Returns:
        The complete HTML document.
    """
    newest = sorted((a for a in (articles or []) if not a.get('draft')),
                    key=lambda a: a['date'], reverse=True)[:_HOME_WORLD_COUNT]
    items = [(a, worlds.get_world(a['slug'], a['title'])) for a in newest]
    first_world = items[0][1] if items else worlds.get_world('', SITE_NAME)

    # Preload the image the first world paints largest.
    preload = ''
    if items:
        layers = worlds.layer_stack(first_world)
        lead_img = worlds.asset_url(first_world, layers[0][0]) if layers else _home_hero_src(items[0][0])
        if lead_img:
            preload = f'<link rel="preload" as="image" href="{lead_img}" fetchpriority="high">'

    extra_head = (
        f'<style>:root{{{worlds.world_vars(first_world)}}}</style>'
        f'{_HOME_JS_GATE}{preload}'
        f'<script src="js/chrome.js?v={asset_ver("js", "chrome.js")}" defer></script>'
        f'<script src="js/home.js?v={asset_ver("js", "home.js")}" defer></script>'
    )

    return f'''{head_html("Home", depth=0, description=SITE_DESCRIPTION, extra_head=extra_head,
        canonical_path='/', world_css=['chrome.css', 'home.css'], theme_color=first_world['ground'])}
<body>
<nav class="top" aria-label="Top"><a class="n" href="./">{escape(SITE_NAME)}</a>{worlds.MENU_BUTTON}<a class="m nojs" href="#site-nav">Menu ↓</a></nav>
{world_menu_html(depth=0)}
{_home_hero_html(items)}
{_home_marquee_html()}
{_home_thesis_section_html()}
{_home_bento_html(posts, items)}
{_home_footer_html()}
</body>
</html>'''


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


def _render_timeline(entries: list[dict]) -> str:
    """Render .timeline HTML from parsed experience entries."""
    nodes = []
    for e in entries:
        company_html = style_bridge_in(escape(e['company']))
        bullets_html = ''
        if e['bullets']:
            items = ''.join(f'<li>{escape(b)}</li>' for b in e['bullets'])
            bullets_html = f'\n      <ul class="timeline-highlights">{items}</ul>'
        badges_html = ''
        if e.get('badges'):
            pills = ''.join(
                f'<span class="timeline-badge">{escape(b)}</span>' for b in e['badges']
            )
            badges_html = f'\n      <div class="timeline-badges">{pills}</div>'
        nodes.append(
            f'    <div class="timeline-node">\n'
            f'      <div class="timeline-date">{escape(e["date"])}</div>\n'
            f'      <div class="timeline-company">{company_html}</div>\n'
            f'      <div class="timeline-role">{escape(e["role"])}</div>\n'
            f'      <div class="timeline-location">{escape(e["location"])}</div>'
            f'{bullets_html}'
            f'{badges_html}\n'
            f'    </div>'
        )
    return '<div class="timeline">\n\n' + '\n\n'.join(nodes) + '\n\n  </div>'


def _render_skills(text: str) -> str:
    """Render .skills-section HTML from the Top Skills list."""
    rows = []
    for line in text.split('\n'):
        line = line.strip()
        if line.startswith('- '):
            skill = escape(line[2:].strip())
            rows.append(
                f'<div class="skill-row"><span class="skill-label">{skill}</span></div>'
            )
    if not rows:
        return ''
    return '<div class="skills-section">\n    ' + '\n    '.join(rows) + '\n  </div>'


def _render_stack(text: str) -> str:
    """Render the About-page Stack block from the cv.md `## Stack` section.

    Each line is `**Label:** item, item`. Renders as labelled rows.
    """
    groups = []
    for line in (text or '').split('\n'):
        line = line.strip()
        m = re.match(r'^\*\*(.+?):\*\*\s*(.+)$', line)
        if not m:
            continue
        groups.append(
            '<div class="stack-group">'
            f'<span class="stack-label">{escape(m.group(1).strip())}</span>'
            f'<span class="stack-items">{escape(m.group(2).strip())}</span>'
            '</div>'
        )
    if not groups:
        return ''
    return (
        '<section class="about-stack">\n'
        '  <div class="about-stack-label">Stack</div>\n'
        '  <div class="stack-groups">\n    '
        + '\n    '.join(groups)
        + '\n  </div>\n</section>'
    )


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


def _render_hero(name: str, parsed: dict, summary_md: str) -> str:
    """Render the about-page hero: name, italic headline, stat callouts, context."""
    headline = parsed.get('italic', '')
    stat_pairs = parsed.get('badges', [])

    headline_html = (
        f'  <p class="about-hero-headline">{escape(headline)}</p>\n' if headline else ''
    )

    stats_html = ''
    if stat_pairs and SITE.get('show_hero_stats', True):
        items = []
        for pair in stat_pairs:
            if '/' in pair:
                value, label = [p.strip() for p in pair.split('/', 1)]
            else:
                value, label = pair, ''
            items.append(
                '<div class="about-hero-stat">'
                f'<div class="about-hero-stat-value">{escape(value)}</div>'
                f'<div class="about-hero-stat-label">{escape(label)}</div>'
                '</div>'
            )
        stats_html = '  <div class="about-hero-stats">' + ''.join(items) + '</div>\n'

    context_html = ''
    if summary_md:
        md_renderer.reset()
        rendered = style_bridge_in(autolink_urls(md_renderer.convert(summary_md)))
        context_html = f'  <div class="about-hero-context">{rendered}</div>\n'

    return (
        '<section class="about-hero">\n'
        f'  <h1 class="about-hero-name">{escape(name)}</h1>\n'
        f'{headline_html}{stats_html}{context_html}'
        '</section>'
    )


def _render_about_section(num: str, label: str, parsed: dict,
                         body_html_override: Optional[str] = None,
                         extra_class: str = '') -> str:
    """Render a numbered about-page section."""
    italic_html = ''
    if parsed.get('italic'):
        italic_html = (
            f'\n  <div class="about-section-italic">{style_brands(escape(parsed["italic"]))}</div>'
        )

    if body_html_override is not None:
        body_inner = body_html_override
    elif parsed.get('body_md'):
        md_renderer.reset()
        body_inner = style_bridge_in(autolink_urls(md_renderer.convert(parsed['body_md'])))
    else:
        body_inner = ''

    badges_html = ''
    if parsed.get('badges'):
        pills = ''.join(
            f'<span class="about-badge">{escape(b)}</span>' for b in parsed['badges']
        )
        badges_html = f'\n  <div class="about-badges">{pills}</div>'

    cls = 'about-section' + (f' {extra_class}' if extra_class else '')
    return (
        f'<section class="{cls}">\n'
        '  <div class="about-section-header">\n'
        f'    <span class="about-section-num">{escape(num)}</span>\n'
        f'    <span class="about-section-label">{escape(label)}</span>\n'
        '  </div>'
        f'{italic_html}\n'
        f'  <div class="about-section-body">{body_inner}</div>'
        f'{badges_html}\n'
        '</section>'
    )


def _extract_name_from_intro(intro: str, fallback: str) -> str:
    """Pull the name from cv.md `# Name` header; fall back to provided default."""
    for line in (intro or '').split('\n'):
        stripped = line.strip()
        if stripped.startswith('# '):
            return stripped[2:].strip()
    return fallback


def generate_about() -> str:
    """Generate the about page HTML from cv.md (if present).

    Structure:
      Hero (name, italic headline, 3 stat callouts, context paragraph)
      01 — Thesis
      02 — What I'm Building
      03 — How I Got Here  (timeline with metric badges)
      04 — Open To  (soft-pitch CTA)
      Footer CTA (social links + Download CV + small Education/Languages strip)
    """
    # Social links
    social_parts = []
    if LINKEDIN:
        social_parts.append(f'<a href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn</a>')
    if GITHUB:
        social_parts.append(f'<a href="{GITHUB}" target="_blank" rel="noopener">GitHub</a>')
    if TWITTER:
        social_parts.append(f'<a href="{TWITTER}" target="_blank" rel="noopener">X</a>')
    if SUBSTACK:
        social_parts.append(f'<a href="{SUBSTACK}" target="_blank" rel="noopener">Substack</a>')
    if CV_PDF.exists():
        social_parts.append('<a href="cv_joaofogoncalves.pdf" download>Download CV</a>')

    sep = '<span class="muted" style="margin:0 0.75rem">&middot;</span>'
    social_html = sep.join(social_parts)

    if not CV_FILE.exists():
        body = (
            '<p class="muted">Add a <code>content/cv.md</code> file '
            'to populate this page.</p>'
        )
        return f'''{head_html("About", depth=1, jsonld=jsonld_person(), canonical_path='/about/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='about', depth=1)}

<div class="page-container">
  <div class="about-header">
    <h1>About</h1>
  </div>
  {body}
  <div class="about-cta">
    <div class="about-cta-links">{social_html}</div>
  </div>
</div>

{footer_html()}
</body>
</html>'''

    cv_text = CV_FILE.read_text(encoding='utf-8')
    _, cv_content = parse_frontmatter(cv_text)
    sections = _parse_cv_sections(cv_content)

    name = _extract_name_from_intro(sections.get('_intro', ''), SITE_NAME)

    hero_parsed = _parse_about_section(sections.get('Hero', ''))
    summary_md = sections.get('Summary', '').strip()
    thesis_parsed = _parse_about_section(sections.get('Thesis', ''))
    building_parsed = _parse_about_section(sections.get('Building', ''))
    open_to_parsed = _parse_about_section(sections.get('Open To', ''))
    stack_html = _render_stack(sections.get('Stack', ''))

    hero_html = _render_hero(name, hero_parsed, summary_md)

    thesis_html = (
        _render_about_section('01', 'Thesis', thesis_parsed)
        if thesis_parsed['body_md']
        else ''
    )

    building_html = (
        _render_about_section('02', "What I'm Building", building_parsed)
        if building_parsed['body_md']
        else ''
    )

    # 03 — How I Got Here: render the timeline as the section body
    experience_text = sections.get('Experience', '')
    entries = _parse_experience_entries(experience_text)
    history_html = ''
    if entries:
        timeline_html = _render_timeline(entries)
        history_parsed = {
            'italic': 'Fifteen years before Tribe AI.',
            'body_md': '',
            'badges': [],
        }
        history_html = _render_about_section(
            '03',
            'How I Got Here',
            history_parsed,
            body_html_override=timeline_html,
        )

    # 04 — Open To: stronger CTA styling via .about-pitch variant
    open_to_html = (
        _render_about_section(
            '04',
            'Open To',
            open_to_parsed,
            extra_class='about-pitch',
        )
        if open_to_parsed['body_md']
        else ''
    )

    # Footer metadata strip: Education + Languages
    edu_text = ''
    edu_raw = sections.get('Education', '').strip()
    if edu_raw:
        edu_lines = [l for l in edu_raw.split('\n') if l.strip()]
        if edu_lines:
            uni = edu_lines[0].lstrip('#').strip()
            degree = ''
            if len(edu_lines) > 1:
                degree = edu_lines[1].split('·')[0].split('(')[0].strip()
            edu_text = uni + (f' — {degree}' if degree else '')

    languages_text = ''
    lang_raw = sections.get('Languages', '').strip()
    if lang_raw:
        langs = []
        for line in lang_raw.split('\n'):
            line = line.strip()
            if line.startswith('- '):
                lang = line[2:].split('(')[0].strip()
                if lang:
                    langs.append(lang)
        if langs:
            languages_text = ' · '.join(langs)

    meta_lines = []
    if edu_text:
        meta_lines.append(f'<div>{escape(edu_text)}</div>')
    if languages_text:
        meta_lines.append(f'<div>{escape(languages_text)}</div>')
    meta_block = ''
    if meta_lines:
        meta_block = (
            '\n  <div class="about-cta-meta">\n    '
            + '\n    '.join(meta_lines)
            + '\n  </div>'
        )

    cta_html = (
        '<div class="about-cta">\n'
        f'  <div class="about-cta-links">{social_html}</div>'
        f'{meta_block}\n'
        '</div>'
    )

    return f'''{head_html("About", depth=1, jsonld=jsonld_person(), canonical_path='/about/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='about', depth=1)}

<div class="page-container about-page">
  {hero_html}
  {stack_html}
  {thesis_html}
  {building_html}
  {history_html}
  {open_to_html}
  {cta_html}
</div>

{footer_html()}
</body>
</html>'''


def _render_list_card(post: dict, depth: int = 0) -> str:
    """Render a post as a full-width list row (spotlight-style)."""
    prefix = '../' * depth
    url = prefix + post['url'].lstrip('/')
    if not url.endswith('/'):
        url += '/'
    tags_html = render_tags_html(post['tags'])

    thumb = ''
    if post.get('media'):
        thumb_fname = _webp_name(post['media'][0])
        thumb_src = prefix + f"posts/{post['year']}/{post['month']}/{post['slug']}/media/{thumb_fname}"
        thumb = f'<div class="list-card-image"><img src="{thumb_src}" alt="" loading="lazy"></div>'

    return f'''<a href="{url}" class="list-card">
  <div class="list-card-body">
    <div class="list-card-title">{escape(post['title'])}</div>
    <div class="list-card-preview">{escape(post['preview'])}</div>
    <div class="card-footer"><div class="card-tags">{tags_html}</div><div class="card-meta"><span class="card-date">{post['date']}</span><span class="card-reading-time">{post['reading_time']}</span></div></div>
  </div>
  {thumb}
</a>'''


def generate_posts_archive(posts: list[dict]) -> str:
    """Generate the posts archive page with JS-powered filtering."""
    total = len(posts)

    # Server-render the first page for no-JS fallback
    fallback_cards = '\n'.join(_render_list_card(p, depth=1) for p in posts[:20])

    return f'''{head_html("Posts", depth=1, canonical_path='/posts/')}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
{nav_html(active='posts', depth=1)}

<div class="page-container">
  <div class="posts-header">
    <h1>Posts</h1>
    <span class="posts-count" id="posts-count">{total} posts</span>
    <p class="posts-description">Short-form notes on AI, engineering, and the work in flight.</p>
  </div>

  <div class="filters">
    <input type="text" class="search-input" id="search-input" placeholder="Search posts...">
    <div class="year-filters" id="year-filters"></div>
    <div class="tag-filters" id="tag-filters"></div>
    <div class="filter-status" id="filter-status"></div>
  </div>

  <section id="archive-section">
    <div class="posts-list" id="archive-list">
      {fallback_cards}
    </div>
    <div class="empty-state" id="empty-state">No posts match that filter.</div>
    <div class="load-more-container" id="load-more-container">
      <button class="load-more-btn" id="load-more-btn">Load more</button>
    </div>
  </section>
</div>

{footer_html()}
</body>
</html>'''


def generate_post_page(post: dict, prev_post: Optional[dict], next_post: Optional[dict], depth: int = 4) -> str:
    """Generate an individual post page."""
    # Clean and render content. Strip inline media/ image refs — they render in the
    # bottom gallery instead so the body stays text-first.
    cleaned = clean_content(post['content'])
    cleaned = re.sub(r'!\[[^\]]*\]\(media/[^)]+\)\s*', '', cleaned).strip()
    md_renderer.reset()
    body_html = md_renderer.convert(cleaned)
    body_html = externalize_links(_rewrite_img_to_webp(autolink_urls(body_html)))

    tags_html = render_tags_html(post['tags'])
    read_time = reading_time(cleaned)

    # Topic badges
    post_topics = post.get('topics', [])
    topics_html = ''
    if post_topics:
        prefix_topics = '../../../../'
        topics_html = ''.join(
            f'<a href="{prefix_topics}topics/{t["slug"]}/" class="topic-badge">{escape(t["name"])}</a>'
            for t in post_topics
        )
        topics_html = f'<div class="post-topics">{topics_html}</div>'

    # OG image: use first media if available, else headshot
    post_og_image = ''
    post_image_abs = ''
    if post.get('media'):
        media_fname = _webp_name(post['media'][0])
        post_og_image = f"posts/{post['year']}/{post['month']}/{post['slug']}/media/{media_fname}"
        if SITE_URL:
            post_image_abs = f'{SITE_URL}/{post_og_image.lstrip("/")}'

    # Fix media paths — they reference media/image-1.jpg, which is correct
    # since media/ is copied into the same directory

    # Build prev/next nav
    prefix = '../../../../'
    prev_link = ''
    next_link = ''
    if prev_post:
        prev_url = prefix + prev_post['url'].lstrip('/')
        prev_link = f'<a href="{prev_url}">← Previous</a>'
    if next_post:
        next_url = prefix + next_post['url'].lstrip('/')
        next_link = f'<a href="{next_url}">Next →</a>'

    # Media gallery: render all images at the bottom (inline refs already stripped above)
    image_exts = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
    gallery_html = ''
    if post.get('media'):
        gallery_items = []
        for fname in post['media']:
            if not fname.lower().endswith(image_exts):
                continue
            src = _webp_name(fname)
            gallery_items.append(
                f'<a class="post-media-item" href="media/{src}" target="_blank" rel="noopener">'
                f'<img src="media/{src}" alt="" loading="lazy">'
                f'</a>'
            )
        if gallery_items:
            gallery_html = f'<div class="post-media-gallery">{"".join(gallery_items)}</div>'

    backlinks = []
    if post.get('post_url'):
        backlinks.append(f'<a href="{post["post_url"]}" class="post-original-link" target="_blank" rel="noopener">View on LinkedIn →</a>')
    if post.get('x_url'):
        backlinks.append(f'<a href="{post["x_url"]}" class="post-original-link" target="_blank" rel="noopener">View on X →</a>')
    if post.get('substack_note_url'):
        backlinks.append(f'<a href="{post["substack_note_url"]}" class="post-original-link" target="_blank" rel="noopener">View on Substack →</a>')
    original_link = ''.join(backlinks)

    description = (post.get('description') or post.get('preview', ''))[:160]

    return f'''{head_html(post['title'][:60], depth=depth,
        description=description,
        og_type='article',
        og_image=post_og_image,
        large_image=bool(post_og_image),
        canonical_path=post['url'],
        jsonld=jsonld_article(post, image_url=post_image_abs))}
<body>
<div class="noise-overlay" aria-hidden="true"></div>
<div id="reading-progress" class="reading-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-hidden="true"></div>
{nav_html(active='posts', depth=depth)}

<div class="page-container">
  <div class="post-header">
    <div class="post-meta">
      <span class="post-date">{post['date']}</span>
      <span class="post-reading-time">{read_time}</span>
    </div>
    <div class="post-tags">{tags_html}</div>
  </div>

  <div class="post-content">
    {body_html}
  </div>

  {gallery_html}

  <div class="post-footer">
    {topics_html}
    <div class="post-actions">
      {original_link}
      <button class="copy-link-btn" aria-label="Copy link">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71"/></svg>
        <span>Copy link</span>
      </button>
    </div>
    {newsletter_cta_html()}
    <div class="post-nav">
      {prev_link}
      <span></span>
      {next_link}
    </div>
  </div>
</div>

{footer_html()}
<script>
document.querySelector('.copy-link-btn')?.addEventListener('click', function() {{
  navigator.clipboard.writeText(window.location.href).then(() => {{
    this.querySelector('span').textContent = 'Copied!';
    setTimeout(() => this.querySelector('span').textContent = 'Copy link', 2000);
  }});
}});
</script>
</body>
</html>'''


# ============================================================
# Build Pipeline
# ============================================================

def generate_posts_json(posts: list[dict]) -> str:
    """Generate JSON index for client-side search/filter."""
    entries = []
    for p in posts:
        entries.append({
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
            'media': _webp_name(p['media'][0]) if p['media'] else '',
        })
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
    css_text = (CSS_SRC / 'style.css').read_text(encoding='utf-8')
    (DIST_DIR / 'css' / 'style.css').write_text(minify_css(css_text), encoding='utf-8')
    # World pages (home, essays) load their own stylesheets instead of style.css.
    for extra_css in sorted(CSS_SRC.glob('*.css')):
        if extra_css.name not in ('style.css', 'critical.css'):
            (DIST_DIR / 'css' / extra_css.name).write_text(
                minify_css(extra_css.read_text(encoding='utf-8')), encoding='utf-8')
    shutil.copytree(JS_SRC, DIST_DIR / 'js')
    if IMG_SRC.exists():
        shutil.copytree(IMG_SRC, DIST_DIR / 'img')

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

    # Generate /work page
    if WORK_FILE.exists():
        print('Generating /work page...')
        work_dir = DIST_DIR / 'work'
        work_dir.mkdir(parents=True)
        (work_dir / 'index.html').write_text(generate_work(), encoding='utf-8')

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
    posts_dir.mkdir(parents=True)
    (posts_dir / 'index.html').write_text(generate_posts_archive(posts), encoding='utf-8')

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

    # Copy media files
    print('Copying media...')
    copy_media(posts)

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

    # Generate .htaccess for cache and compression headers
    htaccess = '''\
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
