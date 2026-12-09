# charts/

Generate article visuals as `.webp` / `.png` files from JSON data.

Templates are standalone HTML that read their payload from `window.__DATA__`. A Playwright renderer injects the data and a theme, waits for the fonts, runs the template, then screenshots `#chart-container`.

Colors and fonts come from a theme (see [Themes](#themes)). The default theme, `legacy-navy`, is the original dark navy + teal look.

## Setup

Run from this `charts/` directory — the npm project (`package.json`, `node_modules/`) lives here:

```bash
npm install
npx playwright install chromium
```

## Render a chart

Run these from the repo root (paths below are repo-root-relative):

```bash
node charts/render.mjs \
  --template bar \
  --data charts/examples/adoption-gap.json \
  --output charts/out/adoption-gap.webp \
  --width 1600 --height 900 --scale 2
```

Or via the npm script (run from `charts/`, so paths are relative to it):

```bash
npm run chart -- --template bar \
  --data examples/adoption-gap.json \
  --output out/adoption-gap.webp
```

## Templates

### `bar` — adoption funnel / descending comparison

```bash
node charts/render.mjs \
  --template bar \
  --data charts/examples/adoption-gap.json \
  --output charts/out/adoption-gap.webp
```

Data shape: `{ title, subtitle, unit, yMax, highlightIndex, bars: [{label, value}] }`

### `stat-compare` — two big numbers with arrow

```bash
node charts/render.mjs \
  --template stat-compare \
  --data charts/examples/access-vs-maturity.json \
  --output charts/out/access-vs-maturity.webp
```

Data shape: `{ title, subtitle, arrowLabel, left: {label, value, description}, right: {...} }`

### `quadrant` — 2×2 framing diagram (inline SVG)

```bash
node charts/render.mjs \
  --template quadrant \
  --data charts/examples/quadrant-ai-maturity.json \
  --output charts/out/quadrant-ai-maturity.webp
```

Data shape: `{ title, subtitle, xAxis: {low, high, title}, yAxis: {...}, quadrants: {tl, tr, bl, br} }`

### `feature-compare` — two cards with label + bullet list, optional arrow

```bash
node charts/render.mjs --template feature-compare \
  --data <spec>.json --output <name>.webp --width 1600 --height 720
```

Data shape: `{ title, subtitle, arrowLabel, left: {label, title, items: [...]}, right: {...} }`

### `grid-diff` — before/after grid of labeled cards, new items highlighted

```bash
node charts/render.mjs --template grid-diff \
  --data <spec>.json --output <name>.webp --width 1800 --height 900
```

Data shape: `{ title, subtitle, columns, left: {header, count, items: [...]}, right: {...} }`. Items are strings or `{label, note?, isNew?}`.

### `flow` — horizontal pipeline with optional parallel tracks and gate labels

```bash
node charts/render.mjs \
  --template flow \
  --data charts/examples/pipeline-flow.json \
  --output charts/out/pipeline-flow.webp \
  --width 2160 --height 900
```

Data shape: `{ title, subtitle, tracks: [{label, stages: [...]}], gates: [{afterIndex, label}], highlightStageIndex }`

### `timeline` — stacked tracks with point or span events along a time or date axis

```bash
node charts/render.mjs \
  --template timeline \
  --data charts/examples/day-in-life.json \
  --output charts/out/day-in-life.webp \
  --width 2400 --height 900
```

Data shape:
```jsonc
{
  "title": "...",
  "timeAxis": {
    "type": "time",              // or "date"
    "start": "08:00",            // HH:MM for time, YYYY-MM-DD for date
    "end": "18:00",
    "ticks": [{ "at": "10:00", "label": "10:00" }, ...]
  },
  "tracks": [{
    "label": "Sensors",
    "color": "accent",           // a theme role: accent, rest, rest2, ink, or dim
    "events": [
      { "at": "08:14", "label": "creates #2847", "timeLabel": "08:14" },
      { "from": "09:02", "to": "09:43", "label": "/pick → /build" },
      { "at": "10:11", "label": "approve", "shape": "check" }
    ]
  }]
}
```

For few-track timelines, drop `--height` to ~500 to avoid large vertical whitespace.

### `cards` — a row of labelled concept cards

```bash
node charts/render.mjs --template cards \
  --data <spec>.json --output <name>.webp --width 1800 --height 500
```

Data shape: `{ title, subtitle?, caption?, columns?, highlightIndex?, cards: [{label?, title, body?, items?: [...]}] }`. Use it to name the parts of a framework: a short label, a big name, one line of body and an optional line of examples per card.

### `stacked-bar` — horizontal stacked bars, one row per category

```bash
node charts/render.mjs --template stacked-bar \
  --data <spec>.json --output <name>.webp --width 1600 --height 1280
```

Data shape: `{ title, subtitle, caption, xMax, highlightIndex, series: [{label, color?}], rows: [{label, values: [...]}] }`. Each row's `values` follow the order of `series`. Segment values print inside the bar and the row total prints at its end. Size the height to the row count (about 42px a row plus 350px of header and footer).

### `radar` — small-multiple radar (spider) charts on shared axes

```bash
node charts/render.mjs --template radar \
  --data <spec>.json --output <name>.webp --width 1800 --height 700
```

Data shape: `{ title, subtitle, caption, max, columns?, axes: [...], charts: [{label, values: [...], note?, highlight?}] }`. One panel per entry in `charts`, all drawn to the same `max`. `highlight: true` paints that panel in the theme's accent; the rest use the `rest` color. Each panel shows its total beside the label and the value under each axis name.

### `line` — multi-series trend

```bash
node charts/render.mjs \
  --template line \
  --data charts/examples/adoption-over-time.json \
  --output charts/out/adoption-over-time.webp
```

Data shape: `{ title, subtitle, unit, labels: [...], series: [{label, values, color}] }`

### `article-card` — promo card for article launches (hero + title + subtitle)

Substack-style social card. Hero image as background with a darkening scrim, eyebrow tag + title + subtitle bottom-left, logo + URL signature bottom-right (auto-stamped by the renderer). Render at **1440×900** (16:10) to match the site's universal hero ratio so the card crops cleanly across LinkedIn, X, and the homepage spotlight.

```bash
node charts/render.mjs \
  --template article-card \
  --data charts/examples/article-card-experience-tax.json \
  --asset hero=articles/2026/04/2026-04-28-experience-isnt-the-tax-identity-is/media/hero.jpg \
  --output charts/out/article-card-experience-tax.webp \
  --width 1440 --height 900
```

Data shape: `{ eyebrow?, title, subtitle? }`. The hero image is passed via `--asset hero=<path>` (the renderer inlines it as a data URL, so the path resolves at render time, not in the data file). Title font size auto-adapts to length (3 stops). Use this for short-form promo posts that drive readers to a published article — replaces Substack's auto-generated card so the canonical visual lives in the repo.

### `quote-card` — internet/personal pull-quote card (X-style header)

Use for quotes that live on the social web — your own one-liner, or someone else's tweet/post you don't have a clean screenshot of. X-style header (round avatar, name, `@handle`) sits above the quote so attribution is unambiguous. Quote text renders verbatim — no auto curly-quote wrap, since the header already does the framing. **1440×900** to fit the site ratio.

```bash
node charts/render.mjs \
  --template quote-card \
  --data charts/examples/quote-card-identity-weight.json \
  --asset avatar=web/img/headshot.jpg \
  --output charts/out/quote-card-identity-weight.webp \
  --width 1440 --height 900
```

Data shape: `{ quote, name, handle? }`. The avatar is passed via `--asset avatar=<path>` (use `web/img/headshot.jpg` for your own quotes; pass a different file for someone else's quote). The `@` in `handle` is auto-prepended if missing. Quote font auto-adapts to length across 5 stops (≤80, ≤140, ≤220, ≤320, longer). Legacy fields `attribution`/`author` are accepted as aliases for `name`.

### `quote-classic` — famous / editorial pull-quote card

Use for famous quotes and historical lines (Steve Jobs, Einstein, classic literature). Big curly-quote glyph as a backdrop, large display quote, attribution with a thin rule and an optional muted source line. No avatar. **1440×900**.

```bash
node charts/render.mjs \
  --template quote-classic \
  --data charts/examples/quote-classic-jobs.json \
  --output charts/out/quote-classic-jobs.webp \
  --width 1440 --height 900
```

Data shape: `{ quote, name?, source? }`. Quote auto-wraps in curly quotation marks unless your text already starts with one. Source is the small fade after the name — use it for venue/date (e.g. `Stanford commencement, 2005`).

## CLI flags

| flag | default | notes |
|---|---|---|
| `--template` | the spec's `template` key | Template name (`bar`, `stat-compare`, `quadrant`, `line`, `article-card`, `quote-card`, ...) or path to `.html` |
| `--data`     | (required) | Path to JSON file |
| `--output`   | (required) | `.webp` or `.png` (lossless) |
| `--width`    | 1600 | Viewport width |
| `--height`   | 900 | Viewport height |
| `--scale`    | 2 | `deviceScaleFactor` (retina) |
| `--size`     | none | Size preset. See [Sizes](#sizes). An explicit `--width`, `--height`, `--scale`, `--bare`, or `--no-signature` wins over the preset. |
| `--theme`    | `legacy-navy` | Theme name (`legacy-navy`, `house`) or path to a theme JSON file. See [Themes](#themes). |
| `--bare`     | false | Leave out the title, subtitle, caption, and signature. The page that shows the chart sets them in HTML. |
| `--transparent` | false | Drops the chart surface. Text keeps the theme's ink color, so use it only over a background close to the theme's. |
| `--no-signature` | signature on | Skip the auto-stamped logo + URL in the bottom-right. |
| `--quality`  | 95 | WebP quality |
| `--lossless` | false | Lossless WebP. Small for flat charts, and the background color stays exact. |
| `--asset`    | none | Inline a file as a data URL under `window.__DATA__.assets[KEY]`. Format: `KEY=PATH` (repeatable). Used by `article-card` for the hero image. |
| `--batch`    | none | Path to a JSON array of jobs, rendered in one browser. Each job takes the same keys as the flags, and `theme` can be an inline object. `web/charts.py` uses this. |

The renderer waits for the web fonts before any template script runs, so Chart.js axis and value labels draw in the theme's font. The signature inlines `web/img/logo.svg`, so the monogram takes the theme's mark color.

Rendering needs network access: fonts load from Google Fonts and Chart.js from jsDelivr.

## Themes

`theme.js` is the single source of colors, fonts, and shapes. Templates hold no color values. The renderer injects the theme as CSS variables (`--t-bg`, `--t-accent`, ...) and as `window.__chart.T` for template scripts.

| Theme | Use |
|---|---|
| `legacy-navy` | The original dark navy + teal look. The default, so existing calls render as before. |
| `house` | Riso Ink: grey-green stock, solid ink highlight, mustard as the only color, Archivo titles. Charts in short-form posts on the site, and social exports. |
| a theme JSON file | Any other palette. Essay charts on the site use one per essay world. |

A theme file is one of:

```jsonc
// A world's reading palette from config/worlds.yaml
{ "name": "world:my-essay", "read": { "bg": "#f5efe2", "text": "#1b1612", "dim": "#73685a", "accent": "#8f1d1d" } }

// Raw roles. card, dim, rule, onAccent, rest, fonts, and radius are optional.
{ "name": "custom", "bg": "#e7e9dd", "card": "#f3f4ec", "ink": "#141812", "dim": "#454a3e",
  "accent": "#117443", "onAccent": "#ffffff", "rest": "#98802c",
  "fonts": { "title": "Archivo", "titleWeight": 700, "titleStretch": "112%", "titleCase": "none", "label": "Inter" },
  "radius": 4 }

// A named theme with some tokens replaced
{ "base": "house", "tokens": { "rest": "#7d8272" } }
```

**Roles.** `bg` (ground), `card` (raised surface), `ink` (text), `dim` (secondary text), `rule` (hairlines), `accent` (the highlight), `onAccent` (text on a solid highlight), `rest` (every mark that isn't the highlight). `resolveTheme()` derives the remaining tokens: ink tints, grid lines, highlight fills, series palettes.

**Highlight policy.** A chart highlights one series or item in `accent`. Everything else uses `rest` or ink tints. Direct labels, value labels, or a legend always back up the color.

**Validation.** `validateTheme()` checks the accent and the renderer prints what it finds:

- Accent against `bg` under 3:1: marks would be too faint, so highlights become solid ink blocks.
- Accent against `bg` under 4.5:1: accent-colored text becomes ink. Marks keep the accent.
- Accent against `ink` under 1.4:1: a highlight would look like plain ink, so highlights become solid ink blocks and `rest` becomes a quiet tone of the accent.

The `house` theme sets its accent to its ink on purpose, so it always uses solid ink highlights.

**Old spec colors.** Specs written before themes can carry hex values (`#44d8f1`, `#ff8a9e`, `#bdc2ff`, `#9aa3b8`). The renderer maps them to roles at render time and never edits the spec. Coral is the highlight when a spec uses it; otherwise cyan is. Under `legacy-navy` the values pass through unchanged. In new specs, name a role where a spec takes a color (`accent`, `rest`, `rest2`, `ink`, `dim`), or leave the color out and let the theme pick.

Import the theme code from Node:

```js
import { resolveTheme, themeFromWorld, validateTheme, toCSSVars } from './charts/theme.js';
```

## Sizes

| `--size` | Layout width | Scale | For |
|---|---|---|---|
| `site` | 720 px, height follows content | 2 | Site variant in the reading column. Bare. |
| `site-wide` | 880 px, height follows content | 2 | Site variant in a `::: wide` block. Bare. |
| `site-narrow` | 360 px, height follows content | 3 | Site variant for phones. Bare. |
| `social-wide` | 1600 × 900 | 2 | X and inline images. Title and signature baked in. |
| `social-square` | 1200 × 1200 | 2 | LinkedIn. Title and signature baked in. |
| `social-portrait` | 1080 × 1350 | 2 | LinkedIn. Title and signature baked in. |

Without `--size`, a template uses its classic layout in the frame you give it with `--width` and `--height`.

The site sizes use a separate layout in each template. The chart is drawn at the width the page shows it, so labels stay at 12 px or more as displayed:

| Template | `site` | `site-narrow` |
|---|---|---|
| `feature-compare`, `stat-compare` | Two cards side by side | Cards stacked |
| `grid-diff` | Two columns a side | Sides stacked |
| `cards` | As many columns as fit | One column |
| `flow` | Rows that wrap when boxes get too narrow | One column per track, stages run down |
| `quadrant` | HTML grid | HTML grid, smaller type |
| `bar` | Labels wrap under the bars | Bars turn sideways when labels don't fit |
| `line`, `stacked-bar` | Fixed plot height | Shorter plot, fewer ticks |
| `radar` | Compact panels, axis names in one line above | Two panels a row |
| `timeline` | Labels placed so they never overlap | None. The page scrolls the `site` variant sideways. |

The social sizes prove the export path, but not every template fills every frame yet. `quadrant` overflows `social-wide`, and `radar` and `stat-compare` are cramped in `social-square`. Check the render before you post it.

```bash
# Social export in the house theme
node charts/render.mjs --data <spec>.json --output charts/out/<name>-social.webp \
  --theme house --size social-wide
```

## Site variants

Published chart files never change. The website shows themed copies instead:

- `media/<name>.webp` is the published original. RSS, Open Graph, and `posts.json` keep pointing at it.
- `media/site/<name>.<hash8>.webp` is the wide site variant, and `media/site/<name>.<hash8>.n.webp` the narrow one.
- An essay's charts take the essay's world. Post charts take `house`.
- The hash covers the spec, the template file, the theme, and the renderer version in `package.json`. Bump that version when you change `render.mjs` in a way that changes output.

`web/charts.py` renders them, and you run it by hand. The site build only reads the files, so it never needs Node:

```bash
uv run python web/charts.py            # render what is stale, delete old hashes
uv run python web/charts.py --check    # list stale charts, exit 1 if any
uv run python web/charts.py --all      # render everything again
uv run python web/charts.py --only <text>   # only charts whose path contains <text>
```

Commit the files under `media/site/`. When a variant is missing or stale, the build shows the published image and prints a warning.

An article spec sits next to its image with the same base name and needs a `template` key. `spec-map.yaml` holds what file names don't give: the template for a spec that has none, which spec made which post image, and the list of older charts with no spec.
