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
│   ├── build.py                      # Site generator (posts → HTML)
│   ├── resolve_links.py              # Resolve lnkd.in shortened URLs
│   ├── deploy.sh                     # Deploy to Opalstack via rsync
│   ├── css/
│   │   ├── style.css                 # Brutalist dark theme styles
│   │   ├── critical.css              # Inlined above-the-fold CSS (pages in the old theme)
│   │   ├── chrome.css                # World pages: round menu button + full-page menu
│   │   ├── home.css                  # Homepage (direction F: worlds hero + bento)
│   │   └── essay.css                 # Essay pages (worlds hero, reading sheet, code colors)
│   ├── js/
│   │   ├── posts.js                  # Client-side search/filter (posts page)
│   │   ├── home.js                   # Homepage: world switching, object parallax, bento reveals
│   │   ├── essay.js                  # Essay pages: progress, contents, parallax, copy buttons
│   │   └── chrome.js                 # World pages: opens and closes the full-page menu
│   ├── img/
│   │   ├── headshot.jpg              # Author photo for About page (tracked; public on the site)
│   │   ├── logo.svg                  # JG monogram (path data inlined into build.py's nav)
│   │   └── favicons                  # favicon.ico, favicon-192.png, apple-touch-icon.png
│   └── dist/                         # Generated site output (git-ignored)
│
├── charts/                           # Chart/diagram renderer (Node + Playwright + Chart.js)
│   ├── render.mjs                    # CLI: JSON + template → .webp/.png (run from repo root)
│   ├── theme.js                      # Shared palette/typography (dark navy + teal)
│   ├── templates/                    # Standalone HTML templates (bar, flow, quadrant, quote-card, …)
│   ├── examples/                     # Sample JSON payloads per template
│   ├── package.json + lock           # npm project ("charts") — playwright, sharp, yargs
│   ├── node_modules/                 # (git-ignored)
│   └── out/                          # Rendered output (git-ignored)
│
├── config/
│   ├── config.yaml                   # Scraper configuration (tracked)
│   ├── site.yaml                     # Site personalization (tracked; public identity only)
│   ├── site.yaml.example             # Site config template (tracked)
│   └── worlds.yaml                   # Per-essay worlds: word, tag line, palettes (tracked)
│
├── content/                          # Personal content you author & own (tracked)
│   ├── cv.md                         # Professional CV + About-page narrative sections
│   ├── cv_joaofogoncalves.pdf        # Generated CV PDF (tracked asset; build copies to dist/about/)
│   ├── now.md                        # /now page content
│   ├── now.md.example                # /now template
│   ├── work.md                       # /work page content (case studies)
│   ├── pitches.md                    # /pitch output: living doc with all pitch variants
│   ├── posts/                        # Short-form posts (authored via /post + historical scrape)
│   │   └── YYYY/MM/DD-slug/          # post.md (+ linkedin.md, x-thread.md) + media/
│   └── articles/                     # Long-form articles
│       └── YYYY/MM/DD-slug/          # article.md, image-prompts.md, media/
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
│   └── fonts/                        # Bundled fonts (Inter, JetBrains Mono)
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
│       ├── post.md                   # /post - LinkedIn post writer
│       ├── profile.md                # /profile - voice profile generator
│       ├── publish.md                # /publish - promote draft to published
│       ├── sync.md                   # /sync - scrape + curate recent posts
│       └── taste.md                  # /taste - visual taste profile generator
│
├── design/                           # Redesign record (tracked)
│   ├── directions/                   # Static mockups of every explored direction (F was chosen)
│   ├── tools/                        # gen_image.py + cut_world.mjs: create a world's images
│   └── chart-plan.md                 # Plan for theming charts per world (not built yet)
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
- **Site is canonical for short-form posts.** Authored via `/post`, which saves `post.md` (canonical body) plus `linkedin.md` and `x-thread.md` (paste-ready variants for manual posting). `content/posts/` is tracked in git — these are authored artifacts the user owns, not just a scraped mirror.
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
- `web/build.py` reads markdown posts and generates a complete static site
- Site identity (name, bio, social links) loaded from `config/site.yaml`
- About page rendered from `cv.md` (markdown → HTML), with placeholder if missing
- Two visual systems for now: the homepage and essay pages use the **worlds** design (see sections 8 and 17); About, Work, Posts, post pages, the Articles archive, Topics, and Now still use the older brutalist dark theme (`style.css`)
- **Layout**: `--max-page: 1280px` (page container), `--max-content: 720px` (readable text width for posts/articles, centered)
- Pages: Home, About, /work, Posts (searchable), Articles, /topics index, /topics/{slug}, /now
- Only shows `post_type: original` or `article` (filters out reposts)
- Client-side search and tag filtering via `web/js/posts.js`
- Homepage interactivity via `web/js/home.js` (world switching, floating-object parallax, bento reveals)
- Critical CSS (`web/css/critical.css`) inlined in `<head>` for fast above-the-fold rendering
- Output to `web/dist/` (git-ignored)
- Also generates: `feed.xml` (RSS 2.0), `sitemap.xml`, `robots.txt`
- JSON-LD structured data on every post page (Article schema) and About page (Person schema)
- RSS autodiscovery `<link>` in every page `<head>`

### 8. Homepage Design (direction F: worlds)
- **Hero carousel**: the five newest public essays, each shown as a "world". Switching essay recolors the whole page (CSS custom properties `--ground, --wordc, --text, --dim, --accent, --on`) and shows the world's giant background word, the essay's hero image as a tilted plate (flat, or three pointer-reactive depth layers), and floating object sprites. Picker thumbnails, arrow buttons, and arrow keys switch worlds. No autoplay.
- **Top bar**: the site name and one round menu button that opens a full-page menu (`chrome.css`, `chrome.js`, `world_menu_html()`).
- **Marquee and thesis**: a display-type marquee, then the `thesis` from `site.yaml`.
- **Bento**: name + `hero_proof` + headshot, cards for essays 02 to 05, the six latest notes, up to four work entries from `work.md`, and a subscribe block (when `newsletter_url` is set). Cards, rows, and tiles have hover and keyboard-focus effects; blocks reveal on scroll.
- **Fallbacks**: without JavaScript the first world and all content show, and the footer carries plain nav links. Under `prefers-reduced-motion` there is no parallax, drift, or reveal.
- **"Tribe AI"** renders as a chip in Tribe blue (`BRAND_COLORS`), because blue text is unreadable on light worlds.
- CSS in `web/css/home.css`; the page doesn't load `style.css`. The build writes small thumbnail and card copies of each hero to `dist/img/home/`.

### 9. Thought Leadership Features
- **Featured posts ("Start Here")**: configured slugs or auto-computed from engagement
  - Auto-computation: `reactions + comments×3` score, top 3 from last 90 days
  - Auto-updates `featured_posts` in `site.yaml` after each scrape
- **Topics**: tag-to-theme mapping generates `/topics/` index and `/topics/{slug}/` pages
  - Topic badges shown on individual post pages
  - Topics nav link appears automatically when `topics:` is configured in `site.yaml`
- **Now page**: `/now/` generated from `now.md` (git-ignored personal content)
  - Nav link appears automatically when `now.md` exists
- **Work page**: `/work/` generated from `work.md` (tracked); a case-study index of shipped work (agentic apps, production RAG, OSS tools). Each `## Title` entry renders as a card with parsed `Stack:` pills and `Link:` anchors. Nav link appears automatically when `work.md` exists.
- **Newsletter CTA**: optional subscribe prompt on home + post pages (`newsletter_url` in site.yaml)
- **Engagement capture**: browser crawler extracts reaction/comment counts into post frontmatter

### 9. Deployment (Opalstack)
- `web/deploy.sh` builds the site and deploys via rsync over SSH
- Credentials loaded from `.env` (OPAL_* variables)
- Deletes stale files on remote
- **CI deploy**: `.github/workflows/deploy.yml` builds and deploys on manual trigger only (workflow_dispatch from the Actions tab). Config comes from repository variables (`SITE_URL`, `GA_MEASUREMENT_ID`, `OPAL_SSH_USER`, `OPAL_SSH_HOST`, `OPAL_SSH_PORT`, `OPAL_APP_PATH`) and one secret (`OPAL_SSH_PASSWORD`, used via sshpass). This workflow only builds and deploys — scraping is a separate workflow.
- **CI scrape**: `.github/workflows/scrape.yml` (manual trigger) runs the browser crawler headlessly and opens a PR with the results on branch `automated/linkedin-scrape`. Auth comes from the `LINKEDIN_LI_AT` secret (LinkedIn session cookie, injected into the browser context by `browser_crawler.py`); the profile comes from the `LINKEDIN_PROFILE_URL` variable. The PR always needs review — new posts scraped outside `/post` may include noise or duplicates. Requires "Allow GitHub Actions to create and approve pull requests" in repo Actions settings.

### 10. Full Pipeline Automation
- `scripts/pipeline.sh` runs the complete workflow: scrape → resolve links → build → deploy
- Requires `LINKEDIN_PROFILE_URL` in `.env`
- Flags: `--skip-scrape` (rebuild/deploy only), `--dry-run` (no deploy)
- After scrape, `featured_posts` in `site.yaml` is auto-updated with top performers

### 11. CV PDF Generator
- `cv/generate.py` — self-contained reportlab script that generates `content/cv_joaofogoncalves.pdf` from `content/cv.md`
- Brutalist dark theme matching the website: `#0e131e` background, `#44d8f1` teal accents, `#dee2f2` text
- Fonts bundled in `cv/fonts/` (Inter, JetBrains Mono); Helvetica-Bold as fallback for Space Grotesk (OTF not supported by reportlab)
- A4 layout, 18mm margins, targets 2 pages max
- Recent roles get full bullet detail; older roles ("Earlier Career") are compact single-line descriptions
- The `/pdf` skill supports tailored mode: pass a job description URL/text and the CV is reframed for that role
- `content/cv_joaofogoncalves.pdf` is tracked in git as a persistent asset; `build.py` copies it to `dist/about/` during build
- **Why:** Native PDF generation avoids Playwright/browser dependency and is faster and more portable

### 12. Writing Style Guide
- `style/writing_style.md` — authoritative style guide for LinkedIn post writing
- Defines structure, tone, language rules, length targets, and anti-patterns
- The `/post` skill uses it as primary reference (takes precedence over `style/profile.md` where they conflict)
- `style/profile.md` supplements with vocabulary, topic expertise, and deeper voice patterns

### 13. Articles Section
- `content/articles/` directory stores original long-form content (tracked in git, same as `content/posts/` now)
- Structure: `content/articles/YYYY/MM/DD-slug/article.md` with `media/` subdirectory (directory name is the zero-padded day + slug; `build.py` derives year/month/date from frontmatter and uses the directory name as the URL slug, so the date isn't repeated in the name)
- Article frontmatter: `title`, `subtitle`, `date`, `tags`, `substack_url`, `hero_image`, `reading_time`, `draft` (default true on creation)
- Draft mode: **new articles always start with `draft: true`** (set by `/article`). Drafts publish at an obfuscated `/articles/drafts/<token>/` URL (stable sha256 of the directory name, 16 chars), excluded from home, archive, topics, RSS, and sitemap; pages carry `noindex, nofollow` and the drafts tree is disallowed in `robots.txt`.
- To promote a draft: run `/publish <slug>` — removes `draft: true`, updates `date:` to today, and renames the directory to match the new date so the path stays `content/articles/YYYY/MM/DD-slug/`.
- `style/article_style.md` — supplements `style/writing_style.md` with long-form patterns (section headers, citations, pacing)
- Same core voice as LinkedIn posts, scaled up for longer format
- Build workflow: write article locally → build site → deploy → optionally cross-post to Substack → update `substack_url`
- The `/article` skill handles drafting; the `/publish` skill promotes a draft (flips the draft flag, updates the date, renames the directory). Cross-posting to Substack uses Substack's own **Import** tool pointed at the canonical site URL — no paste artifact is generated, since the import pulls body, formatting, and images directly from the deployed page. `/post` handles the LinkedIn + X promotion posts (decoupled).
- Articles appear on: home page (the worlds hero carousel and the bento essay cards; articles are the primary content on the home page), `/articles/` archive, `/articles/YYYY/MM/slug/` pages, RSS feed, sitemap
- **Distribution stack**: site is canonical (SEO + long-term home) → Substack for email + discovery (articles via Substack's Import-from-URL tool, short-form Notes via `substack-note.md`) → LinkedIn + X for short-form cold reach (via `/post`). Each surface gets a surface-native treatment; no platform sees a generic cross-post.
- **Why separate from posts:** articles are long-form authored content with different frontmatter (title, subtitle, hero_image, reading_time). Short-form posts now also live in the site as canonical, but have their own structure optimized for short-form rhythm.

### 14. Image Specs
Inline images display on the site at **720px content width** (2x retina = 1440px source). Thumbnails are cropped via `object-fit: cover` at various aspect ratios. **Keep subjects centered with breathing room** for safe cropping.

| Context | Display Size | Crop of a 16:10 hero |
|---------|-------------|------|
| Homepage and essay plate | 16:10, rounded, tilted about 2°; about 560px wide on a 1440px homepage, up to 880px on the essay page | image zoomed 1.05 to 1.14 inside the plate and shifted by the pointer: each edge loses up to about 8% (the nearest depth layer up to about 12%) |
| Homepage picker thumbnail | 54px circle | centered square: the middle 62.5% of the width |
| Homepage essay card | 16:11 | the middle 76% of the width, about 83% of the height |
| Article archive card | full-width, 2:1 | the middle 80% of the height |
| Open Graph image, LinkedIn and X | the hero file itself; link previews about 1.91:1 | about the middle 84% of the height |
| Posts page list card | 300 × 175px | cover |
| Article/post image (inline) | 720px × auto | no crop |

**Hero safe area:** the subject sits centered, inside the middle 60% of the width and the middle 80% of the height (x 290 to 1150, y 90 to 810 at 1440×900), and out of that box's corners. The outer 10% on every side holds only setting. `node design/tools/preview_world.mjs` renders a hero as the plate on its ground color with all of these crops.

**Standard source sizes** (used by `/post` and `/article` skills):
- **Hero/illustration**: 1440×900px (16:10) · JPG or PNG, opaque — works everywhere
- **Square diagram**: 1200×1200px (1:1) · PNG — sharp text
- **Screenshots**: native resolution, crop to content · PNG

**Hero images are NOT bound by the site color scheme.** Heroes are mood pieces: cinematic, editorial photographs of a real scene, in whatever palette and light best serve the article's concept. Think NYT Magazine / Wired long-read opener. Each hero is designed together with its world: the ground color and the hero's color direction are chosen as a pair so the plate stands apart from the page (dark hero on a pale ground, bright hero on a dark ground). The `/article` skill holds the hero defaults, each with its reason and its exceptions: three depth planes (background, subject, one near object), subject in the safe area, one directional light, present-day, anonymous people, no text, no blue or teal cast, opaque, and a scene that differs from the newest four heroes. Charts come out in the chart renderer's legacy dark navy + teal theme, and AI-prompted inline diagrams follow `taste.md`, which describes that same style. That palette is no longer the site's look on the homepage or essay pages (see section 17).

### 15. Job-Search Toolkit (soft-hunt-shaped)

The user is in a soft-hunt posture (open to conversations, not actively job-hunting). The toolkit is shaped around four operating principles borrowed from James Gardner's "817 Applications" site:

- **Lead with proof, not promises** — every artifact opens with a specific accomplishment, never an introduction
- **Target conversations, not applications** — outreach is substantive and low-volume, not blast
- **Build in public** — the site itself is the proof; artifacts link back to it
- **Quiet ask, not marketing CTA** — closes invite a conversation, never sell

**The toolkit:**

| Surface | Skill | Output | Notes |
|---|---|---|---|
| Personal narrative (always-on) | n/a (manual) | About page (rendered from `content/cv.md` Hero/Thesis/Building/Open To sections) | Replaces conventional bio + timeline. Numbered sections, metric callouts, soft pitch at bottom. |
| Generic CV (always-on) | `/pdf` (no args) | `content/cv_joaofogoncalves.pdf` | Reads `content/cv.md` as source of truth; tracked in git. |
| Self-pitch variants (always-on) | `/pitch` (optional variant arg) | `content/pitches.md` (tracked) | 9 variants in one file: 30s/60s/2min elevator, LinkedIn headline + About, talk abstract, 3 speaker bios. |
| Tailored CV (per JD) | `/pdf {JD URL}` | `applications/{slug}/cv.pdf` | Reframes existing proofs for the specific role; never fabricates. |
| Cover letter (per JD) | `/cover-letter {JD URL}` | `applications/{slug}/cover-letter.md` | 250–350 words, three paragraphs, proof-led opener. |
| Recruiter / HM / founder outreach | `/outreach {recipient}` | `applications/{slug}/outreach.md` | LinkedIn DM (~80w) + email cold (~150w) + follow-up (~50w). Requires a specific hook about the recipient. |
| Interview prep | `/interview-prep {JD URL} [company URL]` | `applications/{slug}/interview-prep.md` | TL;DR + tailored "tell me about yourself" + behavioral STARs + technical talking points + questions to ask back + company research |

**The canonical content flow:**

`content/cv.md` is the source of truth for everything. Its sections split into two audiences:

- **CV-only sections** (`Summary`, `Experience`, `Education`, `Languages`, `Top Skills`, `Certifications`) — render in `content/cv_joaofogoncalves.pdf` and `applications/{slug}/cv.pdf`.
- **About-only sections** (`Hero`, `Thesis`, `Building`, `Open To`) — render only on the website's About page. The `/pdf` skill and `cv/generate.py` explicitly skip them.
- **Both** — the Experience section is read by both. Rich `[badges] item · item · item` lines under each role render as pills on the About page; they're skipped in the PDF.

**Experience grouping in PDF**: roles with 2+ bullets → detailed `EXPERIENCE` section. Roles with 1 bullet → compact `EARLIER CAREER` section. The user controls grouping by editing bullet counts in `cv.md`.

**Style guides:**

- `style/pitch_style.md` — primary authority for any artifact where João is the subject (About page, cover letters, outreach, interview prep, pitches). Codifies the four principles above plus length targets per surface and an anti-pattern checklist.
- `style/writing_style.md` — for LinkedIn posts (still primary for `/post`)
- `style/article_style.md` — for long-form essays (still primary for `/article`)

**Why `applications/` is git-ignored**: cover letters and outreach often contain confidential JD text and recipient contact details; tailored CVs reference specific company contexts. Default-ignored to keep them local. The user can override per-folder if they want a tracked record.

### 16. Chart Renderer (`charts/`)
- `charts/render.mjs` — a Node + Playwright + Chart.js CLI that renders JSON specs into on-brand `.webp`/`.png` visuals from the standalone HTML templates in `charts/templates/`
- Invoked from the repo root: `node charts/render.mjs --template <name> --data <spec>.json --output <file>`. The `/post` and `/article` skills generate the JSON spec and call it; rendered files are saved into the relevant post/article `media/` dir
- Self-contained npm project: `charts/package.json` + `charts/node_modules/` (deps: `playwright`, `sharp`, `yargs`). First-time setup, run from `charts/`: `npm install && npx playwright install chromium`
- Templates: `bar`, `stacked-bar`, `radar`, `cards`, `stat-compare`, `quadrant`, `line`, `feature-compare`, `grid-diff`, `flow`, `timeline`, `article-card`, `quote-card`, `quote-classic`. Shared dark-navy + teal theme in `charts/theme.js`; per-template data shapes in `charts/README.md`
- Output to `charts/out/` (git-ignored)
- **Why:** charts render as crisp, consistent, on-brand visuals — they outperform generic AI illustrations for any structural or data-driven argument

### 17. Worlds (per-essay look)
- A **world** is an essay's look: a page palette, a reading-surface palette, one giant background word, a tag line, 6 to 9 floating object sprites, and optionally the hero image cut into three depth layers.
- Authored values live in `config/worlds.yaml`, keyed by the article directory name **without its date prefix** (so a `/publish` rename doesn't break it). Images and a generated `manifest.json` live in `web/img/worlds/<key>/`.
- `web/worlds.py` loads them: `get_world(dirname, title)`, `world_vars()`, `read_vars()`, `sprite_layout()`, `layer_stack()`. An essay with no entry gets a default world (palette picked by a stable hash, word taken from the title, no sprites or layers), so a new essay renders correctly before it has a world.
- **Essay pages** (`generate_article_page()`, `web/css/essay.css`, `web/js/essay.js`): a sticky hero in the world's colors; a reading sheet that slides over it, with a contents rail, numbered headings, and the essay's objects in the margin; build-time code highlighting (Pygments via `codehilite`) colored from the reading palette; a "Next essay" block in the next world's colors. Narrow screens get a contents-and-progress chip in the top bar. Works without JavaScript and under reduced motion.
- **Creating a world for a new essay**: `/article` proposes the world, writes the entry to `config/worlds.yaml`, and offers to generate the images (its Step 5c); `/publish` checks that the world is complete before it publishes. The procedure is in `design/tools/README.md`. One object sheet (about $0.05) and an optional three-layer split of the hero (about $0.15) with Nano Banana 3; needs `GEMINI_API_KEY` in `.env`.
- **Hero images are never regenerated or replaced.** They are in use on social networks. Depth layers are derived copies under `web/img/worlds/`.
- **No blue**: world palettes avoid blue, teal, cyan, and navy.
- **Charts** are still rendered in the old navy theme and sit on essay pages as framed plates. `design/chart-plan.md` has the plan to theme them per world.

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

# 3. Build and deploy website
bash web/deploy.sh
```

### Development Workflow

1. **Make code changes** in appropriate module
2. **Test changes** with `--limit 5` for quick validation
3. **Check logs** in `logs/scraper.log` for debugging
4. **Verify output** in `posts/` directory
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
site_description: "Your tagline."
linkedin: "https://linkedin.com/in/your-profile"
github: "https://github.com/your-username"
twitter: "https://x.com/your-handle"
twitter_handle: "@your-handle"

# Home page
hero_title: "Your Name"
hero_subline: "Your tagline here."
footer_text: "Your Name · Your City"

# Thought leadership features (all optional)
thesis: "Your 2-3 sentence POV statement shown as a callout on the home page."
newsletter_url: ""              # Substack/Beehiiv URL — shows subscribe CTA if set
speaking_text: ""               # Short blurb shown on About page

# Featured posts — auto-updated after each scrape from top engagement (last 90 days)
# Override with explicit slugs to pin specific posts
featured_posts:
  - "DD-post-slug"

# Topics — generates /topics/ index and /topics/{slug}/ pages
# Nav link appears automatically when this is configured
# Tags must match post frontmatter tags (lowercase)
topics:
  - name: "Theme Name"
    slug: theme-slug
    description: "One sentence description."
    tags: [tag1, tag2, tag3]
```

**Note:** `about_teaser` in old site.yaml configs is ignored — the homepage now uses `thesis` (rendered in the hero section). The About page link appears in the hero social links row.

### now.md (git-ignored)

Content for the `/now` page. Copy from `now.md.example` and fill in:
- What you're currently building
- What you're thinking about
- What you're reading
- What changed recently

The `/now` nav link appears automatically when `now.md` exists.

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

Engagement fields (`reactions`, `comments`) are captured by the browser crawler from the LinkedIn feed DOM and written to post frontmatter. They drive the auto-featured posts computation.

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
- Workflow: gather input → research sources → pick target audience → propose angles → outline → draft → pair the hero with a ground color → image prompts and chart specs → propose the essay's world → save → generate critique prompt.
- Asks for **target audience** up front (engineering leaders, product/business, generalists, mixed) — threads through angle selection, drafting depth, and visual choices
- Saves to `content/articles/YYYY/MM/DD-slug/article.md`
- Generates image prompts (section diagrams follow `taste.md`). The hero prompt is built from a skeleton (shot, scene, light, three planes, color direction tied to the ground, exclusions) after a variety check against the newest four published heroes (Step 5a). The hero is free of any site palette, and it is permanent once published
- Optionally generates two or three hero candidates for a draft that has no hero (about $0.05 each, to a scratch folder), previews each as a plate on the ground with `design/tools/preview_world.mjs`, and saves only the chosen one to the new article's `media/hero.jpg`. It never overwrites a hero
- Chart specs: `media/<name>.json` renders to `media/<name>.webp` (same base name), and every spec carries the `template` key. Charts render in the legacy navy theme and sit on essay pages as framed plates; per-world chart theming is not built yet (`design/chart-plan.md`)
- **Proposes the essay's world** (Step 5c): word, tag line, page palette, and reading palette, checked against the existing worlds (unique word, no blue/teal/cyan/navy, clearly different from the newest four, WCAG contrast targets computed). On approval it adds the entry to `config/worlds.yaml`, then offers to generate the object sheet (about $0.05; the objects echo things in the hero's scene) and, when the hero file exists, the three-layer hero split (about $0.15 more) with `design/tools/`; this needs `GEMINI_API_KEY` in `.env`. The split runs while the essay is a draft, so a hero that can't be split can still be regenerated. The hero is only read. If the user declines or the key is missing, the essay still renders: with the configured palette and no objects, or with a default world when there is no entry
- Generates a **critique prompt** (`critique-prompt.md`) — user pastes into another AI for a sharp second-opinion review before publishing
- Does NOT handle Substack — cross-posting happens at publish time via Substack's Import-from-URL tool (pointed at the canonical site URL), not a generated paste file
- Decoupled from LinkedIn/X: reminds user to run `/post` for the short-form promo on LinkedIn and X after article is finalized
- Article frontmatter: title, subtitle, date, tags, substack_url, hero_image, reading_time, draft (always true on creation)

### /publish - Promote Draft to Published
- Stops if the article is already published (re-dating would move the essay's and the hero's public URL)
- Checks the essay's world before changing anything: entry in `config/worlds.yaml`, sprites and layers in `web/img/worlds/<key>/`, and a hero image. If something is missing it says what the page shows without it, points to `design/tools/README.md`, and asks whether to publish as it is or stop. It reminds the user that this is the last moment the hero can change (plate preview, layer split). It never creates a world or touches the hero
- Removes `draft: true` from an article's frontmatter and updates `date:` to today
- Renames the directory (`content/articles/YYYY/MM/DD-slug/`) via `git mv` so the new date is reflected in the path. The world key drops the date prefix, so the rename doesn't break the world
- Does not generate a Substack paste file — Substack's **Import** tool pulls the published article straight from its canonical URL (body, formatting, images). The confirm step reminds the user to deploy first, then import and set the Substack canonical URL back to the site.
- Pass a slug fragment as arg, or run with no args to pick from a list of drafts
- Reminds user to rebuild/deploy after (deploy must happen before the Substack import, since the import reads the live page), and to check the imported draft for the world's extra images
- The confirm step states the expected side effects: the essay becomes number 01, older essays shift up by one, and the homepage's five worlds change. The public URL is `/articles/YYYY/MM/DD-slug/` (the full directory name)

### /pdf - CV PDF Generator
- Generates a styled PDF version of the CV in the brutalist dark theme that the About page still uses (the CV keeps its own theme; it doesn't follow the worlds design)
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
- Describes palettes as the images show them; navy and teal is the chart renderer's legacy theme, not the site's palette

### /post - Short-Form Post Authoring
- Authors short-form content with the site as canonical home, and generates LinkedIn + X + Substack Note variants for manual posting
- Writes four artifacts under `content/posts/YYYY/MM/DD-slug/`:
  - `post.md` — canonical site version (with `authored: true` in frontmatter, empty `post_url`/`x_url`/`substack_note_url` fields filled in later after posting)
  - `linkedin.md`: LinkedIn paste-ready variant (concrete first line, intentional line breaks, 0-2 hashtags, no emojis, source URLs in first comments posted right after the post goes live)
  - `x-thread.md` — X paste-ready variant (single long post by default — X allows long-form now; for posts with an external URL, append one short reply tweet with just the link; no hashtags)
  - `substack-note.md`: Substack Note paste-ready variant (its own 250-299 character piece: no emoji, no tags, no Substack link; one Note a day)
- Uses `writing_style.md` (primary) and `profile.md` (supplementary) for voice
- Fetches source material from URLs, proposes 2-3 angles, drafts after user picks one
- Auto-detects template: short-form commentary, article reaction, or long-form thought piece
- X: single long post by default, or a quote-post of the source with a short original line; João posts by hand
- Image-default: posts ship with a visual unless there's an explicit reason to skip (data shows ~5x engagement uplift)
- Length target: 100-150 words is the peak engagement zone; 100-250 acceptable; under 100 underperforms
- Generates 3 image prompts (or chart spec) based on `taste.md` if images add value
- Chart specs: the chart in slot N is `media/image-N.webp` with its spec at `media/image-N.json` (same base name), and every spec carries the `template` key
- Post charts and cards render in the legacy navy theme, which post pages still use (decision 7 in `design/chart-plan.md`). The palette for social exports is an open decision (decision 2), so the skill keeps the current renderer output and carries one marked note to update when it is decided. An article promo card only reads the hero; the hero file is never changed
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
- Optional: also produce a styled PDF via `document-skills:pdf` matching the brutalist theme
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
- Check that `cv.md` exists (used for About page)
- Run with Python 3.9+ from venv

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
- Website source (CSS, JS, favicons)
- Claude Code skills (`.claude/commands/`) and settings (`.claude/settings.json`)
- CV PDF generator (`cv/generate.py`, `cv/fonts/`)
- `content/` — personal content the user owns: `cv.md`, `now.md`, `work.md`, `pitches.md`, plus the generated `cv_joaofogoncalves.pdf` (persistent asset)
- `style/` — voice/visual guides feeding the skills: `writing_style.md`, `article_style.md`, `pitch_style.md`, `profile.md`, `taste.md`
- `charts/` — chart renderer source (`render.mjs`, `theme.js`, `templates/`, `examples/`, `package.json`, `package-lock.json`)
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
4. **Site build** - Fast (seconds), reads markdown files
5. **Deploy** - Depends on rsync delta size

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
- Reads markdown posts from `content/posts/`, articles from `content/articles/`, About content from `content/cv.md`, Now content from `content/now.md`
- Generates HTML pages: Home, About, /work, Articles archive, Posts archive, /topics index, /topics/{slug}, /now, individual posts, individual articles
- `generate_work()` renders the `/work` page from `work.md`; `_render_stack()` renders the About-page Stack block from the `## Stack` cv.md section; the home proof line comes from `hero_proof` in `site.yaml`
- Also generates: `feed.xml` (RSS 2.0, last 20 articles — articles only, no short-form posts), `sitemap.xml`, `robots.txt`
- JSON-LD structured data: Person schema on About, Article schema on each post and article
- Topics are assigned at build time by matching post/article tags against `topics[].tags` in site.yaml
- `compute_featured_posts(posts, days=90, top_n=3)` — engagement-ranked featured posts
- `update_site_yaml_featured(slugs)` — overwrites `featured_posts` in site.yaml in-place
- `parse_all_articles()` — scans `content/articles/` for `article.md` files, extracts frontmatter (title, subtitle, hero_image, substack_url, reading_time)
- Nav links for Work, Articles, Topics, and Now appear automatically when content exists; no dead links
- **Homepage helpers**: `_home_hero_html()` (worlds carousel), `_home_world_html()` (one world), `_home_marquee_html()`, `_home_thesis_section_html()`, `_home_bento_html()` (name, essay cards, notes, work, subscribe), `_home_footer_html()`. **Essay helpers**: `_essay_body()` (markdown to reading-sheet HTML plus contents), `_essay_plate_html()`, `_essay_sprites_html()`, `_essay_next_html()`, `_essay_sequence()` (public essays, newest first, for numbering and next links). `world_menu_html()` builds the full-page menu for both.
- **Posts page**: Single continuous list of spotlight-style row cards (`_render_list_card()` + `.list-card` CSS). Full-width rows with text left, thumbnail right (300×175). JS renders same format dynamically via `posts.js`.
- Articles section: `/articles/` archive with hero image cards, `/articles/YYYY/MM/slug/` individual pages
- Post/article content: 720px (`--max-content`) centered with `margin: 0 auto` within the 1280px page container
- About page gracefully handles missing `cv.md` with placeholder
- Outputs to `web/dist/`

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
- Run from the repo root: `node charts/render.mjs --template <name> --data <spec>.json --output <file>`. Self-contained npm project (`charts/package.json`, `charts/node_modules/`); first-time setup runs `npm install && npx playwright install chromium` from `charts/`
- Shared dark-navy + teal theme in `charts/theme.js`; see `charts/README.md` for templates and per-template data shapes
- Output to `charts/out/` (git-ignored)

### cv/generate.py
- Self-contained reportlab script that generates `content/cv_joaofogoncalves.pdf` from `content/cv.md`
- Brutalist dark theme: `#0e131e` background, `#44d8f1` teal accents, Inter + JetBrains Mono fonts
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

_Last updated: 2026-12-09_
_Project version: 2.1.0_
