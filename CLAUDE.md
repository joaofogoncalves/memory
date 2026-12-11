# LinkedIn Post Archiver - Claude Code Instructions

## Project Overview

This is a Python application that archives LinkedIn posts locally as clean markdown files with media downloads, and publishes them as a static website. It uses a **Playwright browser crawler** (primary method) or OAuth 2.0 API (legacy fallback) to fetch posts and preserve them in an organized folder structure. A static site generator converts the archive into a deployable website.

**Purpose:** Create a permanent, offline archive of the user's LinkedIn content that they control - focusing on what they wrote, not engagement metrics. Optionally publish as a personal website positioned for thought leadership.

**Status:** Production-ready. Archiving, site generation, and deployment all working.

---

## Technology Stack

- **Python 3.14+** (managed by [uv](https://docs.astral.sh/uv/) — see `pyproject.toml`)
- **Playwright** - Browser automation for crawling LinkedIn (primary method)
- **LinkedIn API v2** - OAuth 2.0 (legacy fallback, limited by API restrictions)
- **Static Site** - Vanilla HTML/CSS/JS, no frameworks
- **Node** - only for the chart renderer and the world image tools (`charts/`, `design/tools/`); the site build and deploy need Python only
- **Core Libraries:**
  - `playwright` / `playwright-stealth` - Browser-based post crawling
  - `requests` - HTTP client for API calls and media downloads
  - `requests-oauthlib` - OAuth 2.0 implementation (legacy)
  - `PyYAML` - Configuration management
  - `Pillow` - Image validation and processing
  - `python-slugify` - URL-safe slug generation
  - `python-dateutil` - Date parsing
  - `python-dotenv` - Environment variable loading
  - `reportlab` - Native PDF generation (CV PDF)
  - `tqdm` - Progress bars
  - `coloredlogs` - Enhanced console output

---

## Directory Structure

```
linkedin-post-archiver/  # Project root
├── scraper/                          # Main application package
│   ├── __init__.py                   # Package initialization
│   ├── main.py                       # CLI entry point & orchestration
│   ├── browser_crawler.py            # Playwright browser crawler (primary)
│   ├── auth.py                       # OAuth 2.0 authentication flow (legacy)
│   ├── linkedin_client.py            # LinkedIn API wrapper (legacy)
│   ├── post_fetcher.py               # Parse API responses into Post objects
│   ├── export_parser.py              # Import from LinkedIn data export
│   ├── media_downloader.py           # Download and validate media files
│   ├── markdown_generator.py         # Generate markdown output
│   ├── models.py                     # Data models (LinkedInPost, Media)
│   └── utils.py                      # Helper functions + checkpoint management
│
├── web/                              # Static site generator
│   ├── build.py                      # Site generator (posts, articles, cv.md → HTML)
│   ├── worlds.py                     # Loads essay worlds and the house world from config/worlds.yaml; the shared top bar and menu markup
│   ├── charts.py                     # Themed site copies of charts: renders them, and swaps them into pages
│   ├── resolve_links.py              # Resolve lnkd.in shortened URLs
│   ├── deploy.sh                     # Deploy to Opalstack via rsync
│   ├── css/
│   │   ├── chrome.css                # Every page: skip link, the shared top bar (name, monogram, menu button), full-page menu
│   │   ├── home.css                  # Homepage (worlds hero + bento)
│   │   ├── essay.css                 # Essay pages (worlds hero, reading sheet, code colors)
│   │   ├── house.css                 # House world (Riso Ink): shell, components, About, Posts list, post page
│   │   ├── house-pages.css           # House world: Projects, Now, Topics, Articles archive
│   │   └── charts.css                # Chart figures, data tables, and plates (essay and post pages)
│   ├── js/
│   │   ├── chrome.js                 # Every page: the top bar's band and colors, and the full-page menu
│   │   ├── home.js                   # Homepage: world switching, object parallax, bento reveals
│   │   ├── essay.js                  # Essay pages: progress, contents, parallax, copy buttons
│   │   ├── house.js                  # House pages: scroll reveals, contents rail, copy link
│   │   └── posts.js                  # Posts list: search, tag and year filters, "Older posts"
│   ├── img/
│   │   ├── headshot.jpg              # Author photo (tracked; public on the site)
│   │   ├── logo.svg                  # JG monogram (inlined in the top bar at build time, and in the chart signature)
│   │   ├── favicons                  # favicon.ico, favicon-192.png, apple-touch-icon.png
│   │   └── worlds/<key>/             # One folder per essay world: item-N.webp, plate-0..2.webp, manifest.json
│   └── dist/                         # Generated site output (git-ignored)
│
├── charts/                           # Chart/diagram renderer (Node + Playwright + Chart.js)
│   ├── render.mjs                    # CLI: JSON + template + theme → .webp/.png (run from repo root)
│   ├── theme.js                      # Themes: legacy-navy, house, and per-world themes from a reading palette
│   ├── spec-map.yaml                 # Which spec made which post image, template overrides, charts with no spec
│   ├── templates/                    # Standalone HTML templates (bar, flow, quadrant, quote-card, …)
│   ├── examples/                     # Sample JSON payloads per template
│   ├── README.md                     # Templates, flags, themes, sizes, site variants
│   ├── package.json + lock           # npm project ("charts") — playwright, sharp, yargs
│   ├── node_modules/                 # (git-ignored)
│   └── out/                          # Scratch output (git-ignored)
│
├── config/
│   ├── config.yaml                   # Scraper configuration (tracked)
│   ├── site.yaml                     # Site personalization (tracked; public identity only)
│   ├── site.yaml.example             # Site config template (tracked)
│   └── worlds.yaml                   # The house world (`house:`) and per-essay worlds (`worlds:`): word, tag line, palettes (tracked)
│
├── content/                          # Personal content you author & own (tracked)
│   ├── cv.md                         # Professional CV + About-page narrative sections
│   ├── cv_joaofogoncalves.pdf        # Generated CV PDF (tracked asset; build copies to dist/about/)
│   ├── now.md                        # /now page content
│   ├── now.md.example                # /now template
│   ├── work.md                       # /projects page content (case studies; the file keeps its old name)
│   ├── pitches.md                    # /pitch output: living doc with all pitch variants
│   ├── posts/                        # Short-form posts (authored via /post + historical scrape)
│   │   └── YYYY/MM/DD-slug/          # post.md (+ linkedin.md, x-thread.md, substack-note.md) + media/ (+ media/site/)
│   └── articles/                     # Long-form articles
│       └── YYYY/MM/DD-slug/          # article.md, image-prompts.md, media/ (charts + specs), media/site/ (themed chart variants)
│
├── style/                            # Voice/visual guides feeding the writing skills (tracked)
│   ├── writing_style.md              # LinkedIn writing style guide (primary for /post)
│   ├── article_style.md              # Long-form article style supplement
│   ├── growth.md                     # Growth feedback loop: metrics log, weekly review, what the data says
│   ├── pitch_style.md                # Self-positioning guide (/cover-letter, /outreach, /pitch, About)
│   ├── profile.md                    # Voice profile (generated by /profile)
│   └── taste.md                      # Visual taste profile (generated by /taste)
│
├── cv/                               # CV PDF generator (self-contained)
│   ├── generate.py                   # reportlab-based PDF builder (reads content/cv.md)
│   └── fonts/                        # Bundled fonts (Archivo, Inter, JetBrains Mono)
│
├── .claude/
│   ├── settings.json                 # Plugin configuration
│   └── commands/                     # Claude Code custom skills
│       ├── article.md                # /article - long-form article writer
│       ├── cover-letter.md           # /cover-letter - tailored cover letter for a JD
│       ├── humanize.md               # /humanize - strip AI tells from a draft (two-pass audit in your voice)
│       ├── interview-prep.md         # /interview-prep - prep doc for a specific interview
│       ├── outreach.md               # /outreach - recruiter / HM / founder DMs + emails
│       ├── pdf.md                    # /pdf - CV PDF generator (generic + JD-tailored)
│       ├── pitch.md                  # /pitch - elevator/talk/bio/LinkedIn variants
│       ├── post.md                   # /post - short-form post writer (site + LinkedIn, X, Substack Note)
│       ├── profile.md                # /profile - voice profile generator
│       ├── publish.md                # /publish - promote draft to published
│       ├── sync.md                   # /sync - scrape + curate recent posts
│       └── taste.md                  # /taste - visual taste profile generator
│
├── design/                           # Redesign record and world tools (tracked)
│   ├── README.md                     # What the mockups are and how to view them
│   ├── directions/                   # Static mockups: homepage and essay directions (F was chosen), house-*.html
│   ├── house-src/                    # Sources of the house mockups (a record; the pages come from web/build.py)
│   ├── chart-examples/               # Palette and house-theme candidates made for the chart decisions
│   ├── tools/                        # gen_image.py, cut_world.mjs, preview_world.mjs + README.md: a world's images
│   └── chart-plan.md                 # The chart theming plan, with a "What was built" section
│
├── docs/                             # Project documentation (tracked)
│   ├── CONTRIBUTING.md               # Contribution guidelines
│   ├── RATE_LIMITS.md                # LinkedIn API rate limit docs
│   └── stitch-prompt.md              # Original website design brief
│
├── applications/                     # Job-search artifacts (git-ignored; see "Job-Search Toolkit")
│   └── {company-slug}/
│       ├── cover-letter.md           # /cover-letter output
│       ├── outreach.md               # /outreach output (3 variants)
│       ├── interview-prep.md         # /interview-prep output
│       ├── notes.md                  # User-maintained: JD copy, contacts, dates
│       └── cv.pdf                    # /pdf tailored mode output (was cv-{slug}.pdf at root)
│
├── cache/                            # Browser profile + token cache (git-ignored)
├── logs/                             # Application logs (git-ignored)
├── .venv/                            # uv-managed virtual environment (git-ignored)
│
├── scripts/                          # Standalone scripts
│   ├── pipeline.sh                   # Full pipeline: scrape → resolve → build → deploy
│   └── verify_setup.py               # Setup verification script
├── pyproject.toml                    # Python project metadata + dependencies (uv)
├── uv.lock                           # Resolved dependency lockfile (uv)
├── .python-version                   # Pins Python 3.14 for uv
├── .env                              # Credentials (git-ignored, created by user)
├── .env.example                      # Credentials template
├── .gitignore                        # Git exclusions
│
├── README.md                         # Full documentation
├── LICENSE                           # MIT License
└── CLAUDE.md                         # This file
```

---

## Key Design Decisions

### 1. Browser Crawler (Primary Method)
- Playwright-based browser automation replaces LinkedIn API as the primary crawling method
- Uses `playwright-stealth` to avoid LinkedIn bot detection
- Manual login with headed browser; session saved to `cache/browser_profile`
- Intelligent scrolling with random delays (5-12s, configurable)
- Post extraction via DOM selectors
- Automatic checkpointing to resume interrupted crawls
- Filters out self-reposts to avoid duplicates
- `--profile-url` falls back to `LINKEDIN_PROFILE_URL` from `.env` if not passed
- **Why:** LinkedIn API is too restrictive (limited scopes, rate limits, restricted historical access)

### 2. OAuth 2.0 Flow (Legacy Fallback)
- Uses local HTTP server on port 8080 to catch OAuth callback
- Token cached in `cache/token.json` for reuse
- Browser automatically opens for user authorization
- Supports re-authentication with `--reauth` flag

### 3. Rate Limiting (API path)
- 1.5 second delay between API requests (configurable)
- Exponential backoff on 429 rate limit errors: 1s → 2s → 4s → 8s
- Max 3 retries per request
- All rate limiting handled in `linkedin_client.py`

### 4. Post Organization (authored-first model)
- Structure: `content/posts/YYYY/MM/DD-slug/`
- Directory name: `DD-first-words-of-post` (zero-padded day + slug, max 60 chars). `YYYY/MM` come from the path; `build.py` reads the date from frontmatter and uses the directory name as the URL slug, so the date isn't repeated in the name.
- Duplicate slugs handled with numeric suffixes (-2, -3, etc.)
- Media stored in `media/` subdirectory per post
- **Site is canonical for short-form posts.** Authored via `/post`, which saves `post.md` (canonical body) plus `linkedin.md`, `x-thread.md`, and `substack-note.md` (paste-ready variants for manual posting). `content/posts/` is tracked in git — these are authored artifacts the user owns, not just a scraped mirror.
- The historical `content/posts/` archive (scraped from LinkedIn before this model existed) lives alongside newly-authored posts; both are rendered the same way by the site builder.
- **Authored-post frontmatter** differs slightly from scraped: `authored: true`, empty `post_url:` and `x_url:` initially (filled in after posting manually), `source_urls:`, `angle:`, `template:`.

### 5. Idempotent Operation with Merge Mode
- Safe to re-run; the scraper never overwrites existing post bodies.
- On re-crawl, scraped posts are matched to existing local posts by (a) exact `post_url` match or (b) content fingerprint within ±14 days. Matched posts get **engagement-only updates**: `reactions:` and `comments:` are refreshed in-place; an empty `post_url:` on an authored post is filled in with the LinkedIn permalink.
- Posts with no match are added as new. This catches anything posted manually on LinkedIn outside the `/post` workflow.
- Media downloads still skip existing files.

### 6. Error Handling
- All errors logged to `logs/scraper.log`
- Failed posts logged but don't stop the entire process
- Media download failures noted in logs but don't fail post creation

### 7. Static Site Generator
- `web/build.py` reads markdown posts and articles and generates a complete static site
- Site identity (name, bio, social links) loaded from `config/site.yaml`
- **One design system, two kinds of page.** Every page shares the fonts, one top bar (section 8), and the full-page menu (`site_bar_html()`, `chrome.css`, `chrome.js`). The colors come from a world:
  - **World pages**: the homepage and every essay page take the palette of an essay's world (sections 8 and 18).
  - **House pages**: every other page (About, Projects, Now, Topics, the Articles archive, the Posts list and its year pages, post pages) uses one fixed world, the **house world**, whose theme is **Riso Ink** (section 18). They are built with the `house_*` helpers and styled by `house.css` and `house-pages.css`.
- The old brutalist dark navy and teal theme is gone, with `style.css`, `critical.css`, and `nav_html()`. No page uses it.
- Pages: Home, About, /projects (the old `/work/` URL redirects to it), Posts (searchable) with one static page per year, post pages, Articles archive, essay pages, /topics index, /topics/{slug}, /now
- Only shows `post_type: original` or `article` (filters out reposts)
- Posts list: static rows for the newest posts, plus search, tag filters, and year filters across all posts through `web/js/posts.js` and `posts.json`. Selected tags combine with OR (a post needs any one of them); the year and the search then narrow that result
- Every page is complete without JavaScript, and nothing moves under `prefers-reduced-motion`
- Charts that have a spec show as themed figures, from files that `web/charts.py` renders ahead of the build (section 17). The build itself needs no Node.
- Output to `web/dist/` (git-ignored). CSS is minified on copy; JS and CSS links carry a content hash.
- Also generates: `feed.xml` (RSS 2.0), `sitemap.xml`, `robots.txt`, `posts/posts.json`, `.htaccess`, and a redirect page at `work/index.html`
- JSON-LD structured data on every post and essay page (Article schema), FAQPage on essays with a `## FAQ` section, and Person schema on the About page
- RSS autodiscovery `<link>` in every page `<head>`

### 8. Homepage Design (worlds)
- **Hero carousel**: the five newest public essays, each shown as a "world". Switching essay recolors the whole page (CSS custom properties `--ground, --wordc, --text, --dim, --accent, --on`) and shows the world's giant background word, the essay's hero image as a tilted plate (flat, or three pointer-reactive depth layers), and floating object sprites. Picker thumbnails, arrow buttons, arrow keys, and a horizontal swipe (touch and pen) switch worlds. No autoplay. On phones the picker sizes itself from the row's width, so it fits down to a 320 px screen.
- **Top bar**: one bar, the same on every page of the site and always on screen (`position: fixed`, with and without JavaScript): the site name at the left, the JG monogram centered, and the round menu button at the right. The name and the monogram link home. `site_bar_html()` in `web/build.py` returns the skip link, the bar, and the menu for every page family; the markup comes from `worlds.bar_html()`, and `worlds.logo_svg()` inlines the monogram from `web/img/logo.svg` so it takes the text color.
  - The button opens a full-page menu (`world_menu_html()`), which lists About, Projects, Articles, Posts, Now, and Subscribe, each only when it exists. Without JavaScript the button gives way to a "Menu ↓" link to the plain links in the footer (`#site-nav`).
  - A band behind the bar, in the color of what is under it (`--tb-bg`, default `--ground`), keeps the bar legible. It is fully opaque in its upper part and fades out at its lower edge. It appears after the first 8 px of scroll. The bar's text uses `--tb-fg` (default `--text`; house pages set it to their ink). On the homepage both follow the current world.
  - A section can give the bar its own colors with `data-bar="name"`: `chrome.js` writes the name of the section under the bar to the bar's `data-over` attribute, and the page's CSS maps it. Only essays use this (the reading sheet, and the next-essay block and footer).
  - Sizes are `--tb-pad`, `--tb-top`, and `--tb-btn` in `chrome.css`. At 560 px and below the bar shows the short name (`site_short_name` in `site.yaml`, default the first word of the name); the link keeps the full name as its accessible name.
  - Anchors and keyboard focus stop below the bar on every page: `chrome.css` sets one `scroll-padding-top` on `html`, equal to the bar's height. Don't add `scroll-margin-top` to a section for the bar. On house pages a link target skips its scroll reveal, so a deep link such as `/projects/#name` lands in place.
- **Marquee**: a display-type marquee (Essays, Notes, Projects, ...). Each word links to its page (the Articles archive, the Posts list, Projects, or a topic page); a word whose page doesn't exist stays plain text. The band holds still under hover and keyboard focus, and the copy that makes the loop is hidden from assistive technology and the tab order. There is no separate thesis block: the `thesis` from `site.yaml` is the headline of the bento's lead card.
- **Bento**: a lead card with the role line (from the newest role in `cv.md`), the `thesis` as the headline with its last sentence as a side note, `hero_proof`, and an About button; the headshot with the name under it (the page's `h1`); under "More essays", cards for the four essays after the carousel (06 to 09), so no essay shows twice; the four latest notes as text rows; up to four projects from `work.md`, each with a one-line description, under "Projects · shipped" (linking to `/projects/`); and a subscribe block (when `newsletter_url` is set). At 1320 px and below, notes and projects each take the full width. Cards, rows, and tiles have hover and keyboard-focus effects; blocks reveal on scroll.
- **Fallbacks**: without JavaScript the first world and all content show, and the footer carries plain nav links. Under `prefers-reduced-motion` there is no parallax, drift, or reveal.
- **Company names** in `BRAND_COLORS` (`web/build.py`) render as chips filled with their brand color, because colored text is unreadable on some worlds: BRIDGE IN (`#cc0000`), Tribe AI (`#65d9ee`), Valispace (`#eeaf30`), and Altium (`#171719`, its near-black grey, with white text). `BRAND_INK` sets the chip's text color for Valispace and Altium; the others get theirs from `_chip_ink()`. One function, `house_brands()`, makes the chips on every surface: the homepage, house pages, and essay bodies. It changes text only, never an attribute value, code, or a name inside a longer word, a URL path, or a domain. The "Tribe AI" chip is the one place the site uses blue. Never change a brand color without the owner's consent.
- CSS in `web/css/home.css`. The build writes small thumbnail and card copies of each hero to `dist/img/home/`.

### 9. Thought Leadership Features
- **Topics**: tag-to-theme mapping in `site.yaml` generates the `/topics/` index and `/topics/{slug}/` pages (house pages)
  - The index has one row per topic that has writing: its number, name, description, the world marks of its essays, its counts, and a bar for its share of the writing
  - A topic page lists the topic's essays as tiles in their worlds, then its posts by month in the rows of the Posts list. Its head links back to both Topics and Articles, because the Articles archive links to topic pages
  - `tag_aliases` in `site.yaml` maps duplicate tags to one canonical tag at parse time (`canonical_tags()`), for posts, articles, and the topics' own tag lists. Frontmatter is not changed
  - A post page lists its topics in its detail rows. The Articles archive links to each topic's essays.
  - The footer of every page links to Topics when `topics:` is configured (`footer_links()`). The full-page menu does not.
- **Now page**: `/now/` generated from `content/now.md` (tracked). Each `##` section becomes a numbered section, and the last section lists the three topics with the most writing. Wide screens show the contents rail the About page uses; narrower ones show jump chips. Both list every section, Topics included. A link on the "Last updated" line shows small and underlined with an outbound arrow. The menu entry appears when `now.md` exists.
- **Projects page**: `/projects/` generated from `content/work.md` (tracked; the page was called Work and the file kept its name). A case-study index of shipped projects (agentic apps, production RAG, OSS tools). Each `## Title` entry renders as a numbered card with its `Stack:` items and `Link:` anchors. The menu entry appears when `work.md` exists, and the homepage bento shows the first four entries. The old `/work/` URL redirects to `/projects/` in two ways: a `RedirectMatch 301` rule in the generated `.htaccess`, and a stub page at `work/index.html` (`generate_work_redirect()`) that keeps the `#anchor`, for servers that don't read `.htaccess`. The sitemap lists `/projects/` only.
- **Subscribe**: when `newsletter_url` is set, a subscribe block closes the Articles archive, the Posts list and its year pages, and post pages (`house_subscribe_html()`), the homepage bento has one, essay pages carry a subscribe pill, and the menu has a Subscribe entry
- **A post that points to an essay**: when a post's `source_urls` or body link to one of the site's articles, the post row shows "From the essay" with the essay's world mark, and the post page shows a "Full piece" card
- **Engagement capture**: the browser crawler extracts reaction and comment counts into post frontmatter
- **Featured posts**: after each scrape, the scraper ranks posts by `reactions + comments×3` over the last 90 days and writes the top 6 slugs to `featured_posts` in `site.yaml`. No page reads that list today (the old "Start Here" block is gone), so it is only a record.

### 10. Deployment (Opalstack)
- `web/deploy.sh` builds the site and deploys via rsync over SSH
- Credentials loaded from `.env` (OPAL_* variables)
- Deletes stale files on remote
- **CI deploy**: `.github/workflows/deploy.yml` builds and deploys on manual trigger only (workflow_dispatch from the Actions tab). Config comes from repository variables (`SITE_URL`, `GA_MEASUREMENT_ID`, `OPAL_SSH_USER`, `OPAL_SSH_HOST`, `OPAL_SSH_PORT`, `OPAL_APP_PATH`) and one secret (`OPAL_SSH_PASSWORD`, used via sshpass). This workflow only builds and deploys — scraping is a separate workflow.
- **CI scrape**: `.github/workflows/scrape.yml` (manual trigger) runs the browser crawler headlessly and opens a PR with the results on branch `automated/linkedin-scrape`. Auth comes from the `LINKEDIN_LI_AT` secret (LinkedIn session cookie, injected into the browser context by `browser_crawler.py`); the profile comes from the `LINKEDIN_PROFILE_URL` variable. The PR always needs review — new posts scraped outside `/post` may include noise or duplicates. Requires "Allow GitHub Actions to create and approve pull requests" in repo Actions settings.

### 11. Full Pipeline Automation
- `scripts/pipeline.sh` runs the complete workflow: scrape → resolve links → build → deploy
- Requires `LINKEDIN_PROFILE_URL` in `.env`
- Flags: `--skip-scrape` (rebuild/deploy only), `--dry-run` (no deploy)
- After scrape, `featured_posts` in `site.yaml` is auto-updated with top performers
- The pipeline does not render chart variants. Run `uv run python web/charts.py` by hand after adding or changing a chart, and commit `media/site/` (section 17)

### 12. CV PDF Generator
- `cv/generate.py` — self-contained reportlab script that generates `content/cv_joaofogoncalves.pdf` from `content/cv.md`
- The CV is in the house world, Riso Ink, like the About page that links to it. It reads the colors from `house:` in `config/worlds.yaml`: grey-green page, ink text, and mustard for rules and marks only
- Company names render as chips in their brand colors (`BRANDS` in `cv/generate.py`; keep it in step with `BRAND_COLORS` and `BRAND_INK` in `web/build.py`)
- Fonts bundled in `cv/fonts/`: Archivo SemiExpanded Bold (name and headings), Inter, and JetBrains Mono. All are under the SIL Open Font License
- A4 layout, 15mm margins, targets 2 pages max. Languages, Top Skills, and Certifications share one block of detail rows
- Recent roles get full bullet detail; older roles ("Earlier Career") are compact single-line descriptions
- The `/pdf` skill supports tailored mode: pass a job description URL/text and the CV is reframed for that role
- `content/cv_joaofogoncalves.pdf` is tracked in git as a persistent asset; `build.py` copies it to `dist/about/` during build
- **Why:** Native PDF generation avoids Playwright/browser dependency and is faster and more portable

### 13. Writing Style Guide
- `style/writing_style.md` — authoritative style guide for LinkedIn post writing
- Defines structure, tone, language rules, length targets, and anti-patterns
- The `/post` skill uses it as primary reference (takes precedence over `style/profile.md` where they conflict)
- `style/profile.md` supplements with vocabulary, topic expertise, and deeper voice patterns

### 14. Articles Section
- `content/articles/` directory stores original long-form content (tracked in git, same as `content/posts/` now)
- Structure: `content/articles/YYYY/MM/DD-slug/article.md` with `media/` subdirectory (directory name is the zero-padded day + slug; `build.py` derives year/month/date from frontmatter and uses the directory name as the URL slug, so the date isn't repeated in the name)
- Article frontmatter: `title`, `subtitle`, `description`, `date`, `tags`, `substack_url`, `hero_image`, `reading_time`, `draft` (default true on creation)
- Draft mode: **new articles always start with `draft: true`** (set by `/article`). Drafts publish at an obfuscated `/articles/drafts/<token>/` URL (stable sha256 of the directory name, 16 chars), excluded from home, archive, topics, RSS, and sitemap; pages carry `noindex, nofollow` and the drafts tree is disallowed in `robots.txt`.
- To promote a draft: run `/publish <slug>` — removes `draft: true`, updates `date:` to today, and renames the directory to match the new date so the path stays `content/articles/YYYY/MM/DD-slug/`.
- `style/article_style.md` — supplements `style/writing_style.md` with long-form patterns (section headers, citations, pacing)
- Same core voice as LinkedIn posts, scaled up for longer format
- Build workflow: write article locally → render chart variants (`uv run python web/charts.py`) → build site → deploy → optionally cross-post to Substack → update `substack_url`
- The `/article` skill handles drafting; the `/publish` skill promotes a draft (flips the draft flag, updates the date, renames the directory). Cross-posting to Substack uses Substack's own **Import** tool pointed at the canonical site URL — no paste artifact is generated, since the import pulls body, formatting, and images directly from the deployed page. The essay page also carries floating objects, depth layers, `<picture>` chart figures, and data tables, so the imported draft needs a check (the `/publish` confirm step lists what to look for). `/post` handles the LinkedIn + X promotion posts (decoupled).
- Articles appear on: home page (the worlds hero carousel and the bento essay cards; articles are the primary content on the home page), the `/articles/` archive (a contact sheet of tiles, each in its essay's world, the newest one wide), topic pages, `/articles/YYYY/MM/DD-slug/` pages, RSS feed, sitemap
- **Distribution stack**: site is canonical (SEO + long-term home) → Substack for email + discovery (articles via Substack's Import-from-URL tool, short-form Notes via `substack-note.md`) → LinkedIn + X for short-form cold reach (via `/post`). Each surface gets a surface-native treatment; no platform sees a generic cross-post.
- **Why separate from posts:** articles are long-form authored content with different frontmatter (title, subtitle, hero_image, reading_time). Short-form posts now also live in the site as canonical, but have their own structure optimized for short-form rhythm.

### 15. Image Specs
Inline images display on an essay page at **720px content width** (2x retina = 1440px source), or 880px in a `::: wide` block, whole and uncropped. The hero and post images are cropped as below. **Keep subjects centered with breathing room** for safe cropping.

| Context | Display Size | Crop |
|---------|-------------|------|
| Homepage and essay plate | 16:10, rounded, tilted about 2°; about 560px wide on a 1440px homepage, up to 880px on the essay page | of a 16:10 hero: image zoomed 1.05 to 1.14 inside the plate and shifted by the pointer, so each edge loses up to about 8% (the nearest depth layer up to about 12%) |
| Homepage picker thumbnail | 54px circle | centered square: the middle 62.5% of the hero's width |
| Homepage essay card | 16:11 | the middle 76% of the hero's width, about 83% of its height |
| Articles archive and topic page tile | the hero as a small 16:10 plate (an 800px copy) on the essay's ground color | the whole hero (4:3 on phones, which cuts the sides) |
| Open Graph image of an essay, LinkedIn and X | the hero file itself; link previews about 1.91:1 | about the middle 84% of the height |
| Posts list and topic page row | 16:9 thumbnail of the post's first image, about 290px wide on a desktop | `object-fit: cover`; a square or portrait image loses its top and bottom |
| Posts list, latest post | the first image, large, near its own shape | none between 1.2:1 and 2.8:1 |
| Post page | every image in `media/`, in file-name order, in a frame beside the text | none; with three or more images, the ones after the first are 4:3 tiles |
| Open Graph image of a post | the first image file | none |
| Chart figure (essay or post page) | a themed variant drawn at the width shown: 720px in the column, 880px in a `::: wide` block, 360px up to 640px viewports | none; a `timeline` scrolls sideways on phones |
| Inline essay image without a spec | 720px × auto, in a rounded frame on the reading surface | none |

**Hero safe area:** the subject sits centered, inside the middle 60% of the width and the middle 80% of the height (x 290 to 1150, y 90 to 810 at 1440×900), and out of that box's corners. The outer 10% on every side holds only setting. `node design/tools/preview_world.mjs` renders a hero as the plate on its ground color with the homepage and link-preview crops.

**Standard source sizes** (used by `/post` and `/article` skills):
- **Hero/illustration**: 1440×900px (16:10) · JPG or PNG, opaque — works everywhere
- **Square diagram**: 1200×1200px (1:1) · PNG — sharp text
- **Screenshots**: native resolution, crop to content · PNG
- **Rendered charts and cards**: a `--size` preset of the renderer: `social-wide` 1600×900 (default), `social-square` 1200×1200, `social-portrait` 1080×1350, all at 2x

**Hero images are NOT bound by the site color scheme.** Heroes are mood pieces: cinematic, editorial photographs of a real scene, in whatever palette and light best serve the article's concept. Think NYT Magazine / Wired long-read opener. Each hero is designed together with its world: the ground color and the hero's color direction are chosen as a pair so the plate stands apart from the page (dark hero on a pale ground, bright hero on a dark ground). The `/article` skill holds the hero defaults, each with its reason and its exceptions: three depth planes (background, subject, one near object), subject in the safe area, one directional light, present-day, anonymous people, no text, no blue or teal cast, opaque, and a scene that differs from the newest four heroes.

**Everything else you make has a palette.** A rendered chart takes a renderer theme (section 17). An AI-prompted diagram for an essay is briefed in the essay's reading palette, and one for a post in Riso Ink. Nothing you make uses blue, teal, cyan, or navy. `style/taste.md` records what past images looked like and is not a palette source.

### 16. Job-Search Toolkit (soft-hunt-shaped)

The user is in a soft-hunt posture (open to conversations, not actively job-hunting). The toolkit is shaped around four operating principles borrowed from James Gardner's "817 Applications" site:

- **Lead with proof, not promises** — every artifact opens with a specific accomplishment, never an introduction
- **Target conversations, not applications** — outreach is substantive and low-volume, not blast
- **Build in public** — the site itself is the proof; artifacts link back to it
- **Quiet ask, not marketing CTA** — closes invite a conversation, never sell

**The toolkit:**

| Surface | Skill | Output | Notes |
|---|---|---|---|
| Personal narrative (always-on) | n/a (manual) | About page (rendered from `content/cv.md`: Hero, Summary, Thesis, Building, Experience, Stack, Open To) | A hero with the portrait and a fact list, then numbered sections with a contents rail: Thesis, What I'm building, How I got here (timeline with badges), Stack, Open to. |
| Generic CV (always-on) | `/pdf` (no args) | `content/cv_joaofogoncalves.pdf` | Reads `content/cv.md` as source of truth; tracked in git. The About page links to it ("Download CV"). |
| Self-pitch variants (always-on) | `/pitch` (optional variant arg) | `content/pitches.md` (tracked) | 9 variants in one file: 30s/60s/2min elevator, LinkedIn headline + About, talk abstract, 3 speaker bios. |
| Tailored CV (per JD) | `/pdf {JD URL}` | `applications/{slug}/cv.pdf` | Reframes existing proofs for the specific role; never fabricates. |
| Cover letter (per JD) | `/cover-letter {JD URL}` | `applications/{slug}/cover-letter.md` | 250–350 words, three paragraphs, proof-led opener. |
| Recruiter / HM / founder outreach | `/outreach {recipient}` | `applications/{slug}/outreach.md` | LinkedIn DM (~80w) + email cold (~150w) + follow-up (~50w). Requires a specific hook about the recipient. |
| Interview prep | `/interview-prep {JD URL} [company URL]` | `applications/{slug}/interview-prep.md` | TL;DR + tailored "tell me about yourself" + behavioral STARs + technical talking points + questions to ask back + company research |

**The canonical content flow:**

`content/cv.md` is the source of truth for everything. Its sections split into two audiences:

- **CV-only sections** (`Summary`, `Experience`, `Education`, `Languages`, `Top Skills`, `Certifications`) — render in `content/cv_joaofogoncalves.pdf` and `applications/{slug}/cv.pdf`.
- **About-only sections** (`Hero`, `Thesis`, `Building`, `Open To`) — render only on the website's About page. The `/pdf` skill and `cv/generate.py` explicitly skip them. In the italic line of `Hero` and of `Thesis`, `==phrase==` picks the highlighted words; without the marker, the last sentence (or its last clause) is highlighted.
- **Both** — the Experience section is read by both. Rich `[badges] item · item · item` lines under each role render as pills on the About page; they're skipped in the PDF.

**Experience grouping in PDF**: roles with 2+ bullets → detailed `EXPERIENCE` section. Roles with 1 bullet → compact `EARLIER CAREER` section. The user controls grouping by editing bullet counts in `cv.md`.

**Style guides:**

- `style/pitch_style.md` — primary authority for any artifact where João is the subject (About page, cover letters, outreach, interview prep, pitches). Codifies the four principles above plus length targets per surface and an anti-pattern checklist.
- `style/writing_style.md` — for LinkedIn posts (still primary for `/post`)
- `style/article_style.md` — for long-form essays (still primary for `/article`)

**Why `applications/` is git-ignored**: cover letters and outreach often contain confidential JD text and recipient contact details; tailored CVs reference specific company contexts. Default-ignored to keep them local. The user can override per-folder if they want a tracked record.

### 17. Chart Renderer (`charts/`) and Site Variants
- `charts/render.mjs` — a Node + Playwright + Chart.js CLI that renders JSON specs into `.webp`/`.png` visuals from the standalone HTML templates in `charts/templates/`. `charts/README.md` is the reference for templates, data shapes, flags, themes, and sizes
- Invoked from the repo root: `node charts/render.mjs --data <spec>.json --output <file> --theme <theme> --size <preset>`. The template comes from the spec's `template` key, or from `--template`
- Self-contained npm project: `charts/package.json` + `charts/node_modules/` (deps: `playwright`, `sharp`, `yargs`). First-time setup, run from `charts/`: `npm install && npx playwright install chromium`. Rendering needs network access (fonts and Chart.js load from CDNs)
- Templates: `bar`, `stacked-bar`, `radar`, `cards`, `stat-compare`, `quadrant`, `line`, `feature-compare`, `grid-diff`, `flow`, `timeline`, `article-card`, `quote-card`, `quote-classic`
- **Themes** (`charts/theme.js`; templates hold no colors):
  - `house`: Riso Ink. Post charts on the site, and every file that goes to a feed
  - a world theme, built from an essay's reading palette (`read` in `config/worlds.yaml`): that essay's charts on the site
  - `legacy-navy`: the old dark navy and teal. Still the CLI default, so always pass `--theme`. Nothing new uses it
  - A chart highlights one item in the theme's accent and backs the color with labels. Specs name color roles (`accent`, `rest`, `rest2`, `ink`, `dim`) or no color; old hex values in specs are mapped to roles at render time
- **Sizes** (`--size`): `social-wide` (1600×900), `social-square` (1200×1200), and `social-portrait` (1080×1350) are exact frames with the title, source line, and signature baked in. `site` (720px), `site-wide` (880px), and `site-narrow` (360px) are bare layouts for the page, which `web/charts.py` uses
- **Two files per chart.** The skills save the *published file* (`media/<name>.webp`, house theme, a social size) next to its spec (`media/<name>.json`). It goes to LinkedIn, X, Substack, RSS, and Open Graph, and it never changes after publishing. The site shows *site variants* instead: `media/site/<name>.<hash8>.webp` (wide), `.n.webp` (phones), and `.m.webp` (column width, for charts in a `::: wide` block)
- **`web/charts.py`** renders the variants and is run by hand: `uv run python web/charts.py` (render what is stale, delete old hashes), `--check` (list stale charts, exit 1 if any), `--all`, `--only <text>`. The hash covers the spec, the template, the theme, and the renderer version in `charts/package.json`, so a changed spec or world palette gives a new file name
- **Which charts get variants:** an article chart when a spec with a `template` key sits next to its image with the same base name; a post chart only when `charts/spec-map.yaml` lists it under `posts:`. The cards (`article-card`, `quote-card`, `quote-classic`) never do. `spec-map.yaml` also holds template overrides for old article specs and the list of older charts with no spec (`plates:`), which the page frames as they are
- **At build time** `charts.chart_figures()` swaps each chart image for a `<figure class="chart">`: a `<picture>` with the variants, the spec's title and subtitle as text, its caption and source as a note, and a data table for `bar`, `line`, `stacked-bar`, `radar`, and `stat-compare`. A missing or stale variant leaves the published image in place and logs a warning. Styles are in `web/css/charts.css`
- Scratch output goes to `charts/out/` (git-ignored)
- **Why:** charts render as crisp, consistent, on-brand visuals — they outperform generic AI illustrations for any structural or data-driven argument. The site variants keep published files fixed while the pages change their look

### 18. Worlds and the House World
- A **world** is an essay's look: a page palette, a reading-surface palette, one giant background word, a tag line, 6 to 9 floating object sprites, and optionally the hero image cut into three depth layers.
- Authored values live under `worlds:` in `config/worlds.yaml`, keyed by the article directory name **without its date prefix** (so a `/publish` rename doesn't break it). Images and a generated `manifest.json` live in `web/img/worlds/<key>/`.
- `web/worlds.py` loads them: `get_world(dirname, title)`, `world_vars()`, `read_vars()`, `sprite_layout()`, `layer_stack()`. An essay with no entry gets a default world (palette picked by a stable hash, word taken from the title, no sprites or layers), so a new essay renders correctly before it has a world.
- **Essay pages** (`generate_article_page()`, `web/css/essay.css`, `web/js/essay.js`): a sticky hero in the world's colors; a reading sheet that slides over it, with a contents rail, numbered headings, and the essay's objects in the margin; build-time code highlighting (Pygments via `codehilite`) colored from the reading palette; charts drawn in the reading palette (section 17); a "Next essay" block in the next world's colors. Narrow screens get a contents-and-progress chip in the top bar, shown while the reading sheet is under the bar. Works without JavaScript and under reduced motion.
- **The house world** is the look of every page that is not the homepage or an essay. It is one entry, `house:` in `config/worlds.yaml`, loaded by `worlds.get_house()` and set on `<html class="house">` as CSS custom properties by `worlds.house_vars()`. Its theme is **Riso Ink**: grey-green stock (`ground` `#e7e9dd`), a lighter card color, near-black ink, and no chromatic accent. The accent equals the ink, so links and emphasis use underlines, weight, and solid ink blocks, and `build.py` adds the class `mono` to `<html>`. Mustard (`rest` `#98802c`) is the second color, for rules, bars, and large marks only, never for text. The same roles are the chart renderer's `house` theme.
- **Essays on house pages** keep a trace of their world: a tile with the hero as a small plate on the essay's ground color (Articles archive, topic pages), a two-color world mark (`house_world_mark()`, on topic rows and "From the essay" lines), and a "Full piece" card on post pages.
- **Creating a world for a new essay**: `/article` proposes the world, writes the entry to `config/worlds.yaml`, and offers to generate the images (its Step 5c); `/publish` checks that the world is complete before it publishes. The procedure is in `design/tools/README.md`. One object sheet (about $0.05) and an optional three-layer split of the hero (about $0.15) with Nano Banana 3; needs `GEMINI_API_KEY` in `.env`. `design/tools/preview_world.mjs` shows a hero as a plate on its ground before it is published.
- **Published hero images and published chart files are never regenerated, re-encoded, or replaced.** They are in use on social networks and in feeds. Depth layers are derived copies under `web/img/worlds/`, and themed charts are derived copies under `media/site/`.
- **One top bar on every page**: world pages and house pages share the bar described in section 8 (name left, monogram centered, menu button right). It is always visible and takes its colors from the page's world or from the house world.
- **No blue**: no palette, chart, or generated image uses blue, teal, cyan, or navy. The one exception is the "Tribe AI" brand chip.
- **Present-day imagery**: heroes and floating objects show present-day things. Nothing antique, vintage, or steampunk.
- `design/` holds the mockups the redesign started from. They are a record; the pages come from `web/build.py`.

---

## Code Conventions

### Imports
- Standard library imports first
- Third-party imports second
- Local imports last
- Alphabetical within each group

### Logging
- Use module-level logger: `logger = logging.getLogger('linkedin_scraper.module_name')`
- Log levels:
  - DEBUG: Detailed debugging info
  - INFO: Progress updates and success messages
  - WARNING: Non-critical issues (e.g., media download failed)
  - ERROR: Critical failures that prevent operation

### Type Hints
- All function parameters and return types annotated
- Use `Optional[Type]` for nullable values
- Use `List[Type]`, `Dict[Key, Value]` for collections

### Docstrings
- Google-style docstrings for all public functions
- Include Args, Returns, and Raises sections where applicable

### Error Messages
- User-facing errors: Clear, actionable messages
- Debug errors: Include technical details and stack traces
- Always log exceptions with `logger.error(f"...", exc_info=True)`

---

## Working with the Code

### Environment (uv)

The project uses [`uv`](https://docs.astral.sh/uv/) to manage Python and dependencies. Configuration is in `pyproject.toml`; the resolved env lives in `.venv/` (auto-created on first `uv sync` or `uv run`).

**First-time setup:**
```bash
uv sync                                  # install Python 3.14 env + deps
uv run playwright install chromium       # install Playwright browser
```

**Run any script via `uv run` — no manual venv activation needed:**
```bash
uv run python -m scraper.main --crawl
uv run python web/build.py
```

If you prefer to activate the venv directly: `source .venv/bin/activate`.

### Running the Application

**Browser login (first time):**
```bash
uv run python -m scraper.main --browser-login
```

**Archive all posts (browser crawler):**
```bash
uv run python -m scraper.main --crawl
# Uses LINKEDIN_PROFILE_URL from .env automatically
# Or pass explicitly: --profile-url https://www.linkedin.com/in/username
```

**Test with limited posts:**
```bash
uv run python -m scraper.main --crawl --limit 10
```

**Legacy API authentication:**
```bash
uv run python -m scraper.main --auth
```

**Force re-authentication (API):**
```bash
uv run python -m scraper.main --reauth --fetch
```

### Static Site Workflow

**Build the website:**
```bash
uv run python web/build.py
```

**Render themed chart variants** (after adding or changing a chart spec, or an essay's reading palette; needs Node and the `charts/` install):
```bash
uv run python web/charts.py            # render what is stale, delete old hashes
uv run python web/charts.py --check    # list stale charts, exit 1 if any
```
Commit the files it writes under `content/**/media/site/`. The build and the deploy only read them.

**Resolve lnkd.in shortened URLs in posts:**
```bash
uv run python web/resolve_links.py          # apply changes
uv run python web/resolve_links.py --dry-run  # preview only
```

**Deploy to Opalstack:**
```bash
bash web/deploy.sh
```

### Full Pipeline (automated)

```bash
# One command — scrape + resolve + build + deploy
bash scripts/pipeline.sh

# Rebuild and deploy without scraping (e.g. after editing now.md or site.yaml)
bash scripts/pipeline.sh --skip-scrape

# Scrape and resolve but don't deploy (safe for testing)
bash scripts/pipeline.sh --dry-run
```

### Manual Pipeline (step by step)

```bash
# 1. Crawl new posts (also auto-updates featured_posts in site.yaml)
uv run python -m scraper.main --crawl --profile-url https://www.linkedin.com/in/yourprofile

# 2. Resolve shortened URLs
uv run python web/resolve_links.py

# 3. Check that chart variants are current (render with web/charts.py if not)
uv run python web/charts.py --check

# 4. Build and deploy website
bash web/deploy.sh
```

### Development Workflow

1. **Make code changes** in appropriate module
2. **Test changes** with `--limit 5` for quick validation
3. **Check logs** in `logs/scraper.log` for debugging
4. **Verify output** in `content/posts/` directory
5. **Update documentation** if adding features

### Adding New Features

**To add a new post type:**
1. Update `models.py` - Add to `post_type` enum
2. Update `post_fetcher.py` - Add parsing logic in `_determine_post_type()`
3. Update `markdown_generator.py` - Add formatting logic if needed

**To add new media type:**
1. Update `models.py` - Add to Media `type` validation
2. Update `media_downloader.py` - Add download method
3. Update `markdown_generator.py` - Add markdown formatting

**To add new CLI option:**
1. Update `main.py` - Add argument to parser
2. Update `LinkedInArchiver.run()` - Handle new option
3. Update `README.md` - Document new option

**To add a new house page:**
1. Build the body with the `house_*` helpers in `web/build.py` (the comment above `HOUSE = worlds.get_house()` lists them) and return `house_page(...)`
2. Put page-specific rules in `web/css/house-pages.css` and load it with `styles=(_PAGES_CSS,)`
3. Add the page to `world_menu_html()` (the menu), `footer_links()` (all three footers), and `generate_sitemap()`

**To add a new chart template:**
1. Add `charts/templates/<name>.html` with no color values (read the theme from CSS variables and `window.__chart.T`), with a site layout and a narrow layout. The renderer builds the social frame around them
2. Document the data shape in `charts/README.md`, and add an example to `charts/examples/`
3. If the spec holds numbers, add the template to `TABLE_TEMPLATES` and `data_table_html()` in `web/charts.py`

---

## Configuration Management

### config/config.yaml

**LinkedIn API Settings (legacy):**
```yaml
linkedin:
  api_version: v2
  rate_limit_delay: 1.5    # Increase if hitting rate limits
  max_retries: 3           # Number of retry attempts
  timeout: 30              # HTTP request timeout
```

**Browser Crawler Settings:**
```yaml
browser:
  profile_dir: cache/browser_profile
  scroll_delay_min: 5.0    # Min seconds between scrolls
  scroll_delay_max: 12.0   # Max seconds between scrolls
  action_delay_min: 1.5    # Min seconds between actions
  action_delay_max: 4.0    # Max seconds between actions
  max_stale_scrolls: 10    # Stop after N scrolls with no new posts
```

**Output Settings:**
```yaml
output:
  base_dir: content/posts  # Relative to project root, or absolute path
  date_format: "%Y/%m"     # Directory structure format
```

**Media Settings:**
```yaml
media:
  download_images: true
  download_videos: true
  download_documents: true
  max_video_size_mb: 500   # Skip videos larger than this
```

**Logging:**
```yaml
logging:
  level: INFO              # DEBUG for verbose output
  file: logs/scraper.log
```

### config/site.yaml (tracked — public identity only)

Site identity for the static site generator. Tracked in this repo (it holds only public-facing identity — name, bio, social links, thesis — and is needed for the build). For a fresh clone, copy from `config/site.yaml.example`:

```yaml
# Identity
site_name: "Your Name"
site_short_name: ""             # The top bar shows it on phones; default is the first word of site_name
site_description: "Your tagline."
linkedin: "https://linkedin.com/in/your-profile"
github: "https://github.com/your-username"
twitter: "https://x.com/your-handle"
twitter_handle: "@your-handle"

substack: "https://your-name.substack.com"

# Home page
hero_title: "Your Name"         # The name under the portrait in the bento
hero_proof: "One line of proof under the name."
footer_text: "Your Name · Your City"

# Thought leadership features (all optional)
thesis: "Your 2-3 sentence POV statement. Headline of the bento's lead card; the last sentence becomes the side note; *word* takes the accent color."
newsletter_url: ""              # Substack/Beehiiv URL — shows the subscribe blocks and the menu entry if set
speaking_text: ""               # Adds a "Speaking" part to the About page's Open to section
show_hero_stats: true           # Show the [stats] row of cv.md's Hero section on the About page

# Featured posts — rewritten after each scrape from top engagement (last 90 days).
# No page reads this list today.
featured_posts:
  - "DD-post-slug"

# Topics — generates /topics/ index and /topics/{slug}/ pages
# Tags must match post frontmatter tags (lowercase), after tag_aliases is applied
topics:
  - name: "Theme Name"
    slug: theme-slug
    description: "One sentence description."
    tags: [tag1, tag2, tag3]
```

**Note:** `about_teaser` and `hero_subline` in old site.yaml configs are ignored. The homepage shows `thesis` as the headline of the bento's lead card, with `hero_proof` under it.

`tag_aliases:` (optional) is a map of alias to canonical tag, both lowercase, for tags that differ only in spelling (`softwareengineering: software-engineering`). The build applies it when it parses posts and articles.

### config/worlds.yaml (tracked)

The colors of the whole site. `house:` is the house world (seven roles: `ground`, `card`, `ink`, `dim`, `accent`, `rest`, `on`). `worlds:` has one entry per essay, newest first, keyed by the article directory name without its date prefix: `word`, `tag`, the page palette (`ground`, `wordc`, `text`, `dim`, `accent`, `on`), and the reading palette (`read`: `bg`, `text`, `dim`, `line`, `accent`). The comments in the file explain each field, and `design/tools/README.md` has the contrast targets. A change to an essay's `read` palette makes its chart variants stale: run `uv run python web/charts.py`.

### content/now.md (tracked)

Content for the `/now` page. Copy from `content/now.md.example` and fill in:
- What you're currently building
- What you're thinking about
- What you're reading
- What changed recently

The Now entry in the menu and the footers appears automatically when `now.md` exists.

### .env File

**Pipeline (required for `bash scripts/pipeline.sh`):**
```env
LINKEDIN_PROFILE_URL=https://www.linkedin.com/in/yourprofile
```

**LinkedIn API credentials (required for API path, optional for browser crawler):**
```env
LINKEDIN_CLIENT_ID=your_client_id
LINKEDIN_CLIENT_SECRET=your_client_secret
LINKEDIN_REDIRECT_URI=http://localhost:8080/callback
```

**Website (optional):**
```env
SITE_URL=https://yoursite.com
GA_MEASUREMENT_ID=G-XXXXXXXXXX
```

**Opalstack deployment (optional):**
```env
OPAL_SSH_USER=your_opalstack_username
OPAL_SSH_HOST=opal1.opalstack.com
OPAL_SSH_PORT=22
OPAL_APP_PATH=/home/your_user/apps/your_app_name
```

**Important:** Never commit `.env` file. It's git-ignored.

---

## LinkedIn API Integration (Legacy)

### Authentication Endpoints

- **Authorization:** `https://www.linkedin.com/oauth/v2/authorization`
- **Token Exchange:** `https://www.linkedin.com/oauth/v2/accessToken`

### Required OAuth Scopes

- `openid` - OpenID Connect authentication
- `profile` - User profile data
- `email` - User email (optional)
- `w_member_social` - Access to posts and shares

### API Endpoints Used

1. **User Profile:** `GET /v2/userinfo`
   - Returns: name, sub (person ID), email

2. **User Posts:** `GET /v2/ugcPosts?q=authors&authors=List({personURN})`
   - Pagination: `start` and `count` parameters
   - Max 50 posts per request

### Rate Limits

- **Developer Apps:** ~500 requests per day
- **Official Limit:** Not publicly documented
- **Best Practice:** 1-2 second delay between requests

### Common API Errors

- **401 Unauthorized:** Token expired, re-authenticate
- **403 Forbidden:** Insufficient permissions
- **404 Not Found:** Invalid URN or endpoint
- **429 Too Many Requests:** Rate limited, exponential backoff
- **500 Internal Server Error:** LinkedIn issue, retry

---

## Data Models

### LinkedInPost

```python
@dataclass
class LinkedInPost:
    id: str                              # LinkedIn post URN
    post_url: str                        # Public post URL
    content: str                         # Post text content
    created_at: datetime                 # Publication timestamp
    post_type: str                       # 'original', 'repost', 'article', 'poll'
    media: List[Media]                   # Attached media files
    hashtags: List[str]                  # Extracted hashtags
    original_post_url: Optional[str]     # For reposts
    repost_commentary: Optional[str]     # User's repost comment
    slug: Optional[str]                  # URL-safe identifier
    reactions: int                       # LinkedIn reaction count at scrape time
    comments: int                        # LinkedIn comment count at scrape time
```

Engagement fields (`reactions`, `comments`) are captured by the browser crawler from the LinkedIn feed DOM and written to post frontmatter. They drive the featured-posts ranking that the scraper writes to `site.yaml`.

### Media

```python
@dataclass
class Media:
    type: str                    # 'image', 'video', 'document'
    url: str                     # Remote media URL
    local_path: Optional[str]    # Relative path to downloaded file
    filename: Optional[str]      # Local filename
```

---

## Claude Code Custom Skills

### /article - Long-Form Article Writer
- Writes long-form articles (1,000-3,500 words) for the website's articles section
- Follows `article_style.md` (supplement) + `writing_style.md` (primary) + `profile.md` (voice)
- Workflow: gather input → research sources → pick target audience → propose angles → outline → draft → pair the hero with a ground color → image prompts and chart specs → propose the essay's world → save and render chart variants → generate critique prompt → final checklist.
- Asks for **target audience** up front (engineering leaders, product/business, generalists, mixed) — threads through angle selection, drafting depth, and visual choices
- Saves to `content/articles/YYYY/MM/DD-slug/article.md`
- Generates image prompts. An AI-prompted section diagram is briefed in the essay's reading palette, and only when no chart template fits. The hero prompt is built from a skeleton (shot, scene, light, three planes, color direction tied to the ground, exclusions) after a variety check against the newest four published heroes (Step 5a). The hero is free of any site palette, and it is permanent once published
- Optionally generates two or three hero candidates for a draft that has no hero (about $0.05 each, to a scratch folder), previews each as a plate on the ground with `design/tools/preview_world.mjs`, and saves only the chosen one to the new article's `media/hero.jpg`. It never overwrites a hero
- Chart specs: `media/<name>.json` renders to `media/<name>.webp` (same base name). Every spec carries the `template` key and no hex colors. The published file is rendered with `--theme house --size social-wide` (or square or portrait), with the title baked in: it is what RSS and promo posts use. After the article and its world are saved, the skill runs `uv run python web/charts.py --only <slug>` and `--check`, so the essay page shows each chart in the essay's world
- **Proposes the essay's world** (Step 5c): word, tag line, page palette, and reading palette, checked against the existing worlds (unique word, no blue/teal/cyan/navy, clearly different from the newest four, WCAG contrast targets computed). On approval it adds the entry to `config/worlds.yaml`, then offers to generate the object sheet (about $0.05; the objects echo things in the hero's scene) and, when the hero file exists, the three-layer hero split (about $0.15 more) with `design/tools/`; this needs `GEMINI_API_KEY` in `.env`. The split runs while the essay is a draft, so a hero that can't be split can still be regenerated. The hero is only read. If the user declines or the key is missing, the essay still renders: with the configured palette and no objects, or with a default world when there is no entry
- Generates a **critique prompt** (`critique-prompt.md`) — user pastes into another AI for a sharp second-opinion review before publishing
- Does NOT handle Substack — cross-posting happens at publish time via Substack's Import-from-URL tool (pointed at the canonical site URL), not a generated paste file
- Decoupled from LinkedIn/X: reminds user to run `/post` for the short-form promo on LinkedIn and X after article is finalized
- Ends with a checklist: world entry, objects, hero as a plate, split, charts current, draft preview
- Article frontmatter: title, subtitle, description, date, tags, substack_url, hero_image, reading_time, draft (always true on creation)

### /publish - Promote Draft to Published
- Stops if the article is already published (re-dating would move the essay's and the hero's public URL)
- Checks the essay's world before changing anything: entry in `config/worlds.yaml`, sprites and layers in `web/img/worlds/<key>/`, and a hero image. If something is missing it says what the page shows without it, points to `design/tools/README.md`, and asks whether to publish as it is or stop. It reminds the user that this is the last moment the hero can change (plate preview, layer split). It never creates a world or touches the hero
- Checks the essay's charts with `uv run python web/charts.py --check`. If the essay's variants are stale, it renders them again (`--only <slug>`), which only writes under `media/site/`
- Removes `draft: true` from an article's frontmatter and updates `date:` to today
- Renames the directory (`content/articles/YYYY/MM/DD-slug/`) via `git mv` so the new date is reflected in the path. The world key drops the date prefix, so the rename doesn't break the world
- Does not generate a Substack paste file — Substack's **Import** tool pulls the published article straight from its canonical URL (body, formatting, images). The confirm step reminds the user to deploy first, then import and set the Substack canonical URL back to the site.
- Pass a slug fragment as arg, or run with no args to pick from a list of drafts
- Reminds user to rebuild/deploy after (deploy must happen before the Substack import, since the import reads the live page), and to check the imported draft for what the essay page adds: floating objects, depth layers, chart `<picture>` figures with their titles as text, and data tables
- The confirm step states the expected side effects: the essay becomes number 01, older essays shift up by one, and the homepage's five worlds change. The public URL is `/articles/YYYY/MM/DD-slug/` (the full directory name)

### /pdf - CV PDF Generator
- Generates a styled PDF version of the CV in the house world, Riso Ink, the same look as the About page that links to it
- Generic mode (no args): renders `cv.md` as-is → `cv_joaofogoncalves.pdf`
- Tailored mode (JD URL or text): reframes CV for a specific role → `applications/{company-slug}/cv.pdf`
- Uses `document-skills:pdf` skill for native PDF creation (no HTML/browser)
- Design spec defined in `.claude/commands/pdf.md`

### /profile - Voice Profile Generator
- Analyzes recent LinkedIn posts (60-day window by default)
- Filters to `post_type: original` or `article` only
- Extracts writing patterns: opening hooks, sentence rhythm, vocabulary, rhetorical devices
- Generates `profile.md` — a voice profile system prompt for AI-assisted writing
- Uses tiered recency weighting (recent posts weighted higher)

### /taste - Visual Taste Profile Generator
- Analyzes images attached to posts (`media/image-*` in `.jpg`, `.jpeg`, `.png`, or `.webp`)
- Batch processes uncached images (describes them, stores descriptions in post frontmatter)
- Generates `taste.md` — a visual taste profile for image selection
- Requires 80%+ of images described before generating
- Uses tiered recency weighting for visual patterns
- The profile keeps three things apart: hero images (observation; the rules are in `/article`), charts and diagrams (colors come from renderer themes, never from the profile), and the site's look (worlds plus the house world, read from `config/worlds.yaml`)
- Describes palettes as the images show them and never as a directive. `style/taste.md` was last generated on 2026-05-12 and carries hand corrections from 2026-12-09 until the next run

### /post - Short-Form Post Authoring
- Authors short-form content with the site as canonical home, and generates LinkedIn + X + Substack Note variants for manual posting
- Writes four artifacts under `content/posts/YYYY/MM/DD-slug/`:
  - `post.md` — canonical site version (with `authored: true` in frontmatter, empty `post_url`/`x_url`/`substack_note_url` fields filled in later after posting)
  - `linkedin.md`: LinkedIn paste-ready variant (concrete first line, intentional line breaks, 0-2 hashtags, no emojis, source URLs on the last lines of the body, as decided on 2026-11-02)
  - `x-thread.md` — X paste-ready variant (single long post by default — X allows long-form now; for posts with an external URL, append one short reply tweet with just the link; no hashtags)
  - `substack-note.md`: Substack Note paste-ready variant (its own 250-299 character piece: no emoji, no tags, no Substack link; one Note a day)
- Uses `writing_style.md` (primary) and `profile.md` (supplementary) for voice
- Fetches source material from URLs, proposes 2-3 angles, drafts after user picks one
- Auto-detects template: short-form commentary, article reaction, or long-form thought piece
- X: single long post by default, or a quote-post of the source with a short original line; João posts by hand
- Image-default: posts ship with a visual unless there's an explicit reason to skip (data shows ~5x engagement uplift)
- Length target: 100-150 words is the peak engagement zone; 100-250 acceptable; under 100 underperforms
- Offers 3 visual options, one of which is always a chart spec. An AI-prompted diagram is briefed in Riso Ink, and an illustration as a present-day photograph with no blue cast
- Chart specs: the chart in slot N is `media/image-N.webp` with its spec at `media/image-N.json` (same base name). Every spec carries the `template` key and no hex colors
- Charts and cards render with `--theme house` at a social size: `social-wide` by default, `social-square` for LinkedIn carousels and square charts, `social-portrait` for charts with many rows. That file, with title and signature baked in, is what goes to every network
- For a chart, the skill adds a line under `posts:` in `charts/spec-map.yaml` and runs `uv run python web/charts.py --only <slug>` and `--check`, so the post page shows a themed figure with a data table. Cards get no site variant. An article promo card only reads the hero; the hero file is never changed
- After posting manually on each surface, the user fills in `post_url:`, `x_url:`, and `substack_note_url:` in `post.md` frontmatter. On the next scraper run, engagement counts (reactions, comments) are merged in automatically via the scraper's merge mode.
- Suggested posting order: site → LinkedIn (cold reach) → X (parallel cold reach) → Substack Note (warm conversion to subscribers)

### /sync - Refresh Engagement + Catch Stragglers
- Runs the browser crawler with `--limit 10` to refresh engagement counts on existing posts (handled silently by the scraper's merge mode) and surface any genuinely-new posts that were written outside `/post`
- **Merge-mode** means re-scraping does not duplicate posts — matched posts (by `post_url` or content fingerprint within 14 days) only get `reactions:` and `comments:` refreshed; bodies are never overwritten
- For genuinely-new posts (things posted manually on LinkedIn without running `/post`), applies light noise curation: milestone posts, empty/placeholder posts, one-line reactions, pure reposts — flags each with a reason, user confirms drops via AskUserQuestion
- **No longer does self-article-promo detection** — in the authored-first model, promo posts for articles are authored via `/post` and are canonical site content, not noise
- Run before `scripts/pipeline.sh --skip-scrape` to keep engagement data fresh and catch stragglers

### /humanize - Strip AI Tells from a Draft
- Editing pass (not a rewrite) that removes the characteristic "AI writing" patterns from a piece of text and cleans it in João's voice
- Adapted from the open-source [humanizer skill](https://github.com/blader/humanizer) — mined for its pattern catalogue and two-pass audit discipline, but calibrated to `writing_style.md` + `profile.md` rather than a generic default voice
- Input modes: pasted text, a file path, or a post/article slug (located via Glob)
- **Authoritative home for the AI-tell catalogue** — `/post` and `/article` run the same audit inline during drafting and reference `humanize.md`
- Catalogue covers hard tells (em dashes, trailing `-ing` "analysis" clauses, copula avoidance like "serves as", significance inflation, "not X but Y", filler), soft tells (synonym cycling, false ranges, compulsive rule-of-three, vague attribution, signposting in both transitional and imperative forms, title-case headings), **cadence tells judged by density across the whole piece** (antithesis/staccato cadence, aphorism-formula section closers, anaphora), and chatbot communication tells
- **Preserves on a budget** the deliberate signature moves the style guides are built around (the "same X, completely different Y" contrast, body tricolons, single-line emphasis beats); punchline closers, emoji and em dashes are hard tells, and posts also get a concrete-first-sentence and clear-position check. The discriminator is *density across the whole piece*, never per-instance: a move is a signature in ones and twos and a tell in dozens. This closes the blind spot a corpus-level review exposed: a per-instance "is this one earned?" answers yes every time and never notices it's the fifth.
- Two-pass: rewrite (fix tells, preserve meaning/structure/length) → audit the rewrite for residual tells → output cleaned text + a short "what changed and why" report
- For file inputs, offers to apply changes via Edit (body only — frontmatter, hashtags, media untouched); never writes back without confirmation

### /cover-letter - Tailored Cover Letter
- Generates a 250–350 word cover letter for a specific job description (URL or text)
- Reads `cv.md`, `pitch_style.md`, `profile.md`, `writing_style.md`, `config/site.yaml`
- **Lead-with-proof discipline**: opens with a specific accomplishment that maps to the role, not a generic introduction. Anti-patterns (passionate, leverage, "I would bring…") are explicitly rejected by a voice-check step.
- Saves to `applications/{company-slug}/cover-letter.md` with frontmatter (company, role, contact, date, jd_source)
- Optional: also produce a styled PDF via `document-skills:pdf` matching the CV's Riso Ink look
- Recommended companion runs: `/pdf {JD URL}` for tailored CV, `/outreach` for the recruiter DM

### /outreach - Recruiter / Hiring Manager / Founder Outreach
- Drafts three length-tiered variants of cold outreach for one specific recipient: LinkedIn DM (~80 words), email cold (~150 words), follow-up (~50 words for 5–7 days later)
- Operationalizes "Target conversations, not applications": each variant must lead with relevance to the recipient (a specific hook — their work, their post, their thesis), not with a request
- LinkedIn URLs are usually blocked by WebFetch — falls back to asking the user for the recipient's context if so
- Saves to `applications/{company-slug}/outreach.md`
- The hook is a hard requirement: if the user can't supply something specific about the recipient, the skill stops and asks. Generic outreach is worse than no outreach.

### /interview-prep - Interview Prep Document
- Given a JD (URL or text) and optional company URL, generates a focused prep doc designed to read in 30 minutes the night before
- Sections: TL;DR refresher, "Tell me about yourself" pitch tailored to the role, 5–7 behavioral questions with STAR-shaped answer notes pulled from cv.md, 5–7 technical/role questions with talking points, 5–7 substantive questions to ask back, optional company research summary, failure-mode list (specific things to avoid in this interview)
- Reads recent `content/articles/*` for thesis material to surface in answers
- Saves to `applications/{company-slug}/interview-prep.md`
- The embedded "Tell me about yourself" pitch follows `pitch_style.md`; the prep doc itself is plain working notes

### /pitch - Self-Pitch Variants (Living Document)
- Generates surface-tailored ways to describe yourself when there's no specific JD: elevator pitches (30s/60s/2min), LinkedIn headline + About summary, conference talk abstract, speaker bios (short/medium/long)
- Default (no args): regenerates ALL variants. Pass a variant name (`30s`, `60s`, `2min`, `linkedin-headline`, `linkedin-about`, `talk-abstract`, `bio-short`, `bio-medium`, `bio-long`) to refresh just one in place — preserves user edits to the others.
- Saves to `content/pitches.md` (single living document with all variants under headers)
- Builds an internal **through-line sentence** first — the one claim every variant compresses or expands from — so the variants stay coherent across surfaces
- LinkedIn headline mode: generates 3 candidates and recommends the strongest; user picks

---

## Testing & Debugging

### Setup Verification

```bash
uv run python scripts/verify_setup.py
```

Checks:
- Python version (3.14+)
- All dependencies installed
- Directory structure exists
- Configuration files present
- `.env` file configured

### Debug Mode

Enable verbose logging in `config/config.yaml`:
```yaml
logging:
  level: DEBUG
```

Or set environment variable:
```bash
export LOG_LEVEL=DEBUG
uv run python -m scraper.main --fetch
```

### Testing Browser Crawler

```bash
# Login (opens headed browser)
uv run python -m scraper.main --browser-login

# Crawl with limit
uv run python -m scraper.main --limit 5

# Check logs for errors
tail -f logs/scraper.log
```

### Testing API Authentication (Legacy)

```bash
# Test OAuth flow
uv run python -m scraper.main --auth

# Check token cache
cat cache/token.json

# Force re-authentication
uv run python -m scraper.main --reauth
```

### Common Issues

**Browser crawler hangs or gets detected:**
- Increase scroll delays in `config.yaml` (`scroll_delay_min`/`scroll_delay_max`)
- Clear browser profile: `rm -rf cache/browser_profile` and re-login
- Check if LinkedIn UI has changed (DOM selectors may need updating)

**Port 8080 in use (API auth):**
- Check: `lsof -i :8080`
- Kill process: `kill -9 <PID>`
- Or change port in auth.py (also update .env redirect URI)

**Authentication fails (API):**
- Verify credentials in `.env`
- Check redirect URI matches app settings exactly
- Ensure app has required permissions approved

**No posts fetched:**
- Check logs: `cat logs/scraper.log`
- For browser crawler: verify login session is still valid
- For API: verify permissions, try `--reauth`

**Media downloads fail:**
- Check internet connection
- LinkedIn media URLs may expire (temporary signed URLs)
- Increase timeout in config.yaml
- Check disk space

**Site build fails:**
- Ensure posts exist in `content/posts/` directory
- Check that `content/cv.md` exists (used for the About page)
- Run it with `uv run python web/build.py` (Python 3.14 from the project env)

**The build prints "No current site variant for ...":**
- A chart's themed copies are missing or stale, so the page shows the published image in its own colors. Run `uv run python web/charts.py`, commit the new files under `media/site/`, and build again
- If the chart is in a post, check that `charts/spec-map.yaml` lists it under `posts:`

**`web/charts.py` fails or renders nothing:**
- It needs Node, `npm install` and `npx playwright install chromium` in `charts/`, and network access for the fonts and Chart.js
- `Chart spec has no template`: add a `template` key to the spec, or an entry under `articles:` in `charts/spec-map.yaml`
- `entry points at a missing file`: a `posts:` entry in `charts/spec-map.yaml` names an image or a spec that is not there

**A chart or card comes out dark navy and teal:**
- `charts/render.mjs` was run without `--theme house`. `legacy-navy` is still the CLI default

**An essay page has no objects, or the wrong colors:**
- The essay has no entry in `config/worlds.yaml` (it gets a default world), or `web/img/worlds/<key>/manifest.json` is missing. See `design/tools/README.md`

---

## Important Notes

### Security Considerations

1. **Never commit `.env` file** - Contains sensitive credentials
2. **Token/browser cache** - Stored in `cache/` (git-ignored)
3. **API credentials** - Keep Client ID and Secret secure
4. **Browser profile** - Contains LinkedIn session cookies (git-ignored)
5. **SSH credentials** - Opalstack deploy vars in `.env` only

### Git Strategy

**Tracked:**
- All Python code (scraper + web + cv generator)
- Documentation (`README.md`, `CLAUDE.md`, and the `docs/` folder: `CONTRIBUTING.md`, `RATE_LIMITS.md`, `stitch-prompt.md`)
- Configuration templates (`config/config.yaml`, `config/site.yaml.example`)
- Example files (`content/now.md.example`)
- Website source (CSS, JS, favicons), and the world images in `web/img/worlds/`
- Claude Code skills (`.claude/commands/`) and settings (`.claude/settings.json`)
- CV PDF generator (`cv/generate.py`, `cv/fonts/`)
- `content/` — personal content the user owns: `cv.md`, `now.md`, `work.md`, `pitches.md`, plus the generated `cv_joaofogoncalves.pdf` (persistent asset)
- `style/` — voice/visual guides feeding the skills: `writing_style.md`, `article_style.md`, `growth.md`, `pitch_style.md`, `profile.md`, `taste.md`
- `charts/` — chart renderer source (`render.mjs`, `theme.js`, `spec-map.yaml`, `templates/`, `examples/`, `package.json`, `package-lock.json`)
- Themed chart variants under `content/**/media/site/` (generated by `web/charts.py`, committed so the build and the CI deploy need no Node)
- `config/worlds.yaml` (the house world and the essay worlds)
- `design/` (mockups, their sources, chart examples, the world tools, and the chart plan)
- `content/articles/` (original long-form articles — authored content, not scraped)
- `content/posts/` (short-form posts — authored via `/post` and historical scrape; the authored-first model treats these as canonical site content the user owns)
- `config/site.yaml` (site identity — name, bio, social links, thesis; all public-facing and needed for the build, so tracked in this repo. `config/site.yaml.example` remains the template for fresh clones)
- `web/img/headshot.jpg` (author photo — published on the About page anyway, so tracked here)

**Ignored (runtime + per-application artifacts):**
- `.env` file (credentials)
- `.venv/`, `cache/`, `logs/`, `web/dist/`, `drafts/`, `node_modules/` (incl. `charts/node_modules/`), `charts/out/`
- `applications/` (per-application artifacts — cover letters, outreach, interview prep, tailored CVs; often contain confidential JD text and recipient details)

### Performance Considerations

1. **Browser crawl** - Takes 10-30+ minutes depending on post count and scroll delays
2. **Rate limiting (API)** - Adds 1.5s per request
3. **Video downloads** - Can be slow for large files
4. **Site build** - Fast (seconds), reads markdown files and the committed chart variants
5. **Chart variants** - About 5 seconds per social render; `web/charts.py` renders only what is stale
6. **Deploy** - Depends on rsync delta size

---

## Maintenance Tasks

### Update Dependencies

```bash
uv lock --upgrade        # bump lockfile to latest compatible versions
uv sync                  # apply the new lockfile to .venv
uv tree --outdated       # show what's still out of date
```

### Update Playwright Browsers

```bash
uv run playwright install
```

### Clear Cache

```bash
# Clear API token
rm -rf cache/token.json

# Clear browser session (will need to re-login)
rm -rf cache/browser_profile

# Re-login
uv run python -m scraper.main --browser-login
```

### Clean Logs

```bash
rm logs/scraper.log
# Logs auto-recreate on next run
```

### Re-archive Posts

```bash
# Safe to re-run, skips existing
uv run python -m scraper.main --fetch
```

### Rebuild & Deploy Website

```bash
bash web/deploy.sh
```

---

## Future Enhancement Ideas

### Potential Improvements (Not Implemented)

1. **Incremental updates** - Track last fetch date, only get new posts
2. **Comment archiving** - Preserve comment threads on posts
3. **Engagement metrics** - Store likes/comments/shares over time
4. **Analytics** - Post frequency, popular topics, etc.
5. **Scheduled archiving** - Cron job for automatic updates
6. **Multi-user support** - Archive multiple LinkedIn accounts

### Implementation Guidelines for Additions

- Maintain backward compatibility with existing archives
- Add new features as optional flags
- Update all documentation when adding features
- Keep configuration in `config.yaml`
- Follow existing code conventions

---

## When Working with Claude Code

### Modifying Code

**Before making changes:**
1. Read the relevant module first
2. Check `logs/scraper.log` for error context
3. Understand the data flow through the system

**After making changes:**
1. Test with `--limit 5` for quick validation
2. Check logs for errors or warnings
3. Verify output in `content/posts/` directory
4. Update documentation if needed

### Common Requests

**"Add support for X feature":**
1. Check if feature aligns with project scope (post archiving + publishing)
2. Identify affected modules (usually 2-3)
3. Update data models if needed
4. Add configuration options
5. Update documentation

**"Fix bug with Y":**
1. Read logs in `logs/scraper.log`
2. Identify which module has the issue
3. Add more logging if needed for debugging
4. Test fix with `--limit 5`
5. Verify fix doesn't break existing functionality

**"Update documentation":**
1. Identify which doc needs update (README, the `docs/` folder, or this file)
2. Keep examples concrete and tested
3. Update all relevant docs consistently

### Project Philosophy

- **Simplicity:** Keep it simple and maintainable
- **Reliability:** Prefer robustness over features
- **User control:** User owns their data completely
- **Privacy:** Everything stored locally (publishing is opt-in)
- **Idempotent:** Safe to re-run operations
- **Fail gracefully:** One error shouldn't stop entire process

---

## Module Responsibilities

### scraper/main.py
- CLI argument parsing
- Application orchestration (browser crawler or API path)
- User-facing output and statistics
- Error handling at top level

### scraper/browser_crawler.py
- Playwright browser automation
- LinkedIn feed scrolling and post extraction
- DOM parsing for post content, media, links
- Session management (login, profile persistence)
- Checkpoint save/resume for interrupted crawls
- Repost detection and filtering

### scraper/auth.py
- OAuth 2.0 authorization flow (legacy)
- Browser-based authentication
- Token caching and retrieval
- Re-authentication handling

### scraper/linkedin_client.py
- Low-level LinkedIn API wrapper (legacy)
- HTTP request handling
- Rate limiting implementation
- Retry logic and error handling

### scraper/post_fetcher.py
- Parse LinkedIn API responses
- Convert raw data to LinkedInPost objects
- Extract media URLs from posts
- Determine post types

### scraper/export_parser.py
- Import posts from LinkedIn data export files
- Parse exported data format into LinkedInPost objects

### scraper/media_downloader.py
- Download images, videos, documents
- File validation (especially images)
- Progress bars for large downloads
- Size limit enforcement

### scraper/markdown_generator.py
- Generate markdown from LinkedInPost
- Format reposts specially
- Embed media references
- Create index files

### scraper/models.py
- Data class definitions
- Input validation
- Type safety

### scraper/utils.py
- Slug generation
- Filename sanitization
- Hashtag extraction
- Configuration loading
- Logging setup
- Checkpoint save/load for crawler resume

### web/build.py
- Static site generator
- Loads site identity from `config/site.yaml` (name, bio, social links, footer, topics, thesis, etc.)
- Reads markdown posts from `content/posts/`, articles from `content/articles/`, About content from `content/cv.md`, Now content from `content/now.md`, Projects content from `content/work.md`
- Generates HTML pages: Home, About, /projects (plus a redirect from /work), Articles archive, Posts list and one page per year, /topics index, /topics/{slug}, /now, individual posts, individual articles (public and draft)
- Also generates: `feed.xml` (RSS 2.0, last 20 articles — articles only, no short-form posts), `sitemap.xml`, `robots.txt`, `posts/posts.json`, `.htaccess` (cache headers and the `/work/` redirect)
- JSON-LD structured data: Person schema on About, Article schema on each post and article, FAQPage for an article's `## FAQ` section
- Topics are assigned at build time by matching post/article tags against `topics[].tags` in site.yaml (`assign_post_topics()`). `canonical_tags()` first maps both sides through `tag_aliases`
- `parse_all_posts()` and `parse_all_articles()`: scan `content/`, parse frontmatter, and return the dicts every generator takes
- **Shared head, bar, menu, and footer links**: `head_html()` (fonts, stylesheets, Open Graph, canonical, RSS link), `site_bar_html()` (skip link, top bar, and full-page menu, called by every page family), `world_menu_html()` (the menu's entries), `footer_links()` (the plain links all three footers show). Entries for Projects, Articles, Topics, and Now appear only when the content exists
- **Brand chips**: `BRAND_COLORS`, `BRAND_INK`, and `house_brands()` (`_home_brands()` calls it). The old colored-text helper `style_brands()` is gone
- **Homepage** (`generate_home()`): `_home_hero_html()` (worlds carousel), `_home_world_html()` (one world), `_home_marquee_html()` (the words as links), `_home_bento_html()` (lead card with role, thesis, and proof line from `hero_proof`; portrait and name; the essay cards after the carousel; notes; projects; subscribe), `_home_thesis_html()` (the thesis as headline and side note), `_home_clause()` and `_home_note_text()` (the text of a note row), `_home_project_entries()`, `_home_footer_html()`, `_home_small_image()` (thumbnail and card copies of a hero)
- **Essay pages** (`generate_article_page()`): `_essay_body()` (markdown to reading-sheet HTML plus contents; calls `charts.chart_figures()`), `_essay_plate_html()`, `_essay_sprites_html()`, `_essay_spec_html()`, `_essay_next_html()`, `_essay_sequence()` (public essays, newest first, for numbering and next links)
- **House shell**, for every other page: `house_page()` (whole document), `house_head()`, `house_footer_html()`, and the pieces `house_page_head()`, `house_section_head()`, `house_label()`, `house_tags()`, `house_brands()`, `house_md()`, `house_subscribe_html()`, `house_world_mark()`, `house_date()`. `HOUSE` holds the palette from `worlds.get_house()`
- **About** (`generate_about()`): hero, then numbered sections from `cv.md` (Thesis, What I'm building, How I got here, Stack, Open to); `_about_stack_html()` renders the Stack section. Shows a placeholder without `cv.md`
- **Projects** (`generate_projects()`, `_render_project_entry()`, and `generate_work_redirect()` for the old URL; `WORK_FILE` keeps its name), **Now** (`generate_now()`), **Topics** (`generate_topics_index()`, `generate_topic_page()`)
- **Articles archive** (`generate_articles_archive()`): a contact sheet of `render_article_card()` tiles, each in its essay's world
- **Posts list** (`generate_posts_archive()`, `generate_posts_year_pages()`): rows from `house_post_rows()`, which `web/js/posts.js` renders in the same markup from `posts.json` (`generate_posts_json()`). Each row has the date, a headline and lede from `_post_view()`, tags, and a 16:9 thumbnail from `_post_thumb()`
- **Post pages** (`generate_post_page()`): headline and body on the left, media on the right from `_post_figure_html()` (a chart with site variants becomes a themed figure through `_post_chart_html()`), a "Full piece" card when the post points to one of the site's articles (`_post_essay()`, `_post_essay_card()`), and detail rows (`_post_meta_html()`)
- **Media**: `copy_media()` and `copy_article_media()` copy images into `dist`, converting JPG and PNG to WebP when that is smaller, and copy `media/site/` as it is
- `compute_featured_posts(posts, days=90, top_n=6)` and `update_site_yaml_featured(slugs)` — called by the scraper to write `featured_posts` to site.yaml. No page reads the list
- Outputs to `web/dist/` (or the folder in the `SITE_DIST` environment variable)

### web/worlds.py
- Loads `config/worlds.yaml`: `get_world(dirname, title)` for an essay (with a default world when there is no entry) and `get_house()` for the house world
- `world_key()` strips the date prefix from an article directory name
- CSS custom properties: `world_vars()` (page palette), `read_vars()` (reading palette), `house_vars()` (house roles)
- Image helpers: `sprite_layout()`, `layer_stack()`, `asset_url()`, reading `web/img/worlds/<key>/manifest.json`
- The shared chrome: `bar_html()` (the top bar), `logo_svg()` (the monogram, read from `web/img/logo.svg` and cut to its drawing), `MENU_BUTTON`, and `menu_html()`
- No dependency on `build.py`

### web/charts.py
- CLI and build hook for the themed site copies of charts (section 17)
- `discover_charts()`: article charts by spec name, post charts from `charts/spec-map.yaml`; `plate_images()`: charts with no spec
- `theme_for()`: an essay's reading palette, or `house` for a post; `variant_hash()` and `variant_files()` name the files; `is_current()` says whether they exist
- `render()`: calls `node charts/render.mjs --batch` for stale variants and deletes old hashes
- `chart_figures()`: the build hook that swaps chart images for `<figure class="chart">` markup; `data_table_html()` builds the data table; `copy_site_variants()` copies `media/site/` into `dist`
- CLI: `uv run python web/charts.py [--check] [--all] [--only <text>]`

### web/css and web/js
- `chrome.css` / `chrome.js`: on every page, loaded before the page's own sheet. The CSS owns the skip link, the top bar (`.tb`: name, centered monogram, round menu button), its band, the page's `scroll-padding-top`, and the full-page menu. The JS sets the bar's `scrolled` class and `data-over` attribute, and opens and closes the menu with focus kept inside
- `home.css` / `home.js`: the homepage
- `essay.css` / `essay.js`: essay pages
- `house.css` / `house.js`: house pages: tokens, type, components, footer, subscribe block, About, the Posts list, and post pages. The JS does scroll reveals, the contents rail, and the copy-link button
- `house-pages.css`: Projects, Now, Topics, and the Articles archive
- `charts.css`: chart figures, data tables, and plates, loaded by essay pages and post pages
- `posts.js`: search, filters (tags combine with OR), and "Older posts" on the Posts list

### web/resolve_links.py
- Resolves `lnkd.in` shortened URLs in archived posts
- Fetches real destination URLs
- Updates post.md files in-place
- Supports `--dry-run` mode

### web/deploy.sh
- Builds site via `build.py` then deploys via rsync over SSH
- Loads credentials from `.env`

### scripts/pipeline.sh
- Full automation: scrape → resolve links → build → deploy
- `--skip-scrape`: rebuild/deploy only (use after editing `now.md` or `site.yaml`)
- `--dry-run`: scrape + resolve but do not deploy

### charts/render.mjs
- Node + Playwright + Chart.js CLI that renders JSON specs into `.webp`/`.png` visuals from the HTML templates in `charts/templates/`
- Run from the repo root: `node charts/render.mjs --data <spec>.json --output <file> --theme house --size social-wide`. Self-contained npm project (`charts/package.json`, `charts/node_modules/`); first-time setup runs `npm install && npx playwright install chromium` from `charts/`
- Themes come from `charts/theme.js` (`legacy-navy`, the CLI default; `house`; or a theme JSON file such as a world's reading palette). Size presets cover the site layouts and the social frames. `--batch` renders many jobs in one browser, which `web/charts.py` uses
- Adds the signature (the logo from `web/img/logo.svg` and the site URL) unless `--bare` or `--no-signature` is set
- See `charts/README.md` for templates, per-template data shapes, flags, themes, and sizes
- Scratch output to `charts/out/` (git-ignored)

### design/tools
- `gen_image.py`: calls the image model with a prompt file and optional input images
- `cut_world.mjs`: cuts an object sheet into sprites, writes the three hero plates, and updates `manifest.json`
- `preview_world.mjs`: draws a hero as a plate on a world's ground color; with `--save-hero`, saves a candidate as a new draft's hero and never overwrites
- `design/tools/README.md` is the procedure

### cv/generate.py
- Self-contained reportlab script that generates `content/cv_joaofogoncalves.pdf` from `content/cv.md`
- Riso Ink, read from `house:` in `config/worlds.yaml`: grey-green page, ink text, mustard rules and marks, and company names as brand chips. Fonts: Archivo, Inter, and JetBrains Mono
- Fonts bundled in `cv/fonts/` — no external downloads needed at runtime
- Run: `uv run python cv/generate.py` → outputs `content/cv_joaofogoncalves.pdf`

---

## Contact & Support

**Documentation:**
- README.md - Comprehensive guide
- docs/CONTRIBUTING.md - Contribution guidelines
- docs/RATE_LIMITS.md - API rate limit details

**Debugging:**
- Check `logs/scraper.log` first
- Run with `--limit 5` for testing
- Use DEBUG log level for verbose output

**LinkedIn API:**
- Docs: https://docs.microsoft.com/en-us/linkedin/
- Developer Portal: https://www.linkedin.com/developers/

---

_Last updated: 2026-12-11_
_Project version: 2.1.0_
