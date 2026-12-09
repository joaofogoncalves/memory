# House theme candidates

The owner chose option A, one house theme for every chart exported to LinkedIn, X, Substack, and RSS. These are five candidates for that theme. Theme 1 is the round 1 baseline. Nothing here changes the renderer or any published chart.

## Start here

| File | What it shows |
|---|---|
| `themes.png` | One row per theme: name, swatches with hex values, the bar chart, and the two-card comparison. |
| `thumbs.png` | All five themes on all four charts at 400 px wide, on a white page and on a near-black page. |
| `theme-N-<name>.png` | One sheet per theme with all four charts. |

The four charts are the same as in round 1: `contribution` (`bar`), `floor-and-ceiling` (`feature-compare`), `contract-two-surfaces` (`flow`), and `four-shapes` (`radar`).

## The themes

"Rest" is the color for every series or item that isn't the highlight.

| | 1 Vermilion | 2 Ledger | 3 Ember | 4 Riso | 5 Marquee |
|---|---|---|---|---|---|
| Ground | `#f4efe6` | `#fbfaf6` | `#1a1613` | `#e7e9dd` | `#f8de6f` |
| Card | `#fbf8f2` | `#fbfaf6` | `#221d19` | `#f3f4ec` | `#fffbe8` |
| Ink | `#1b1814` | `#0f0f0d` | `#f7f1e7` | `#141812` | `#0b0b0a` |
| Dim text | `#514b42` | `#4a4a45` | `#b9afa2` | `#454a3e` | `#463f14` |
| Accent | `#b8390e` | `#0c7a3d` | `#e0662b` | `#c2245b` | `#c11a1a` |
| Text on accent | `#fffaf3` | `#ffffff` | `#1a1613` | `#fff7f9` | `#ffffff` |
| Rest | `#76726c` | `#8a8a85` | `#6f685f` | `#98802c` | `#0b0b0a` |
| Rules | 20% ink | 1 px ink hairlines | `#3d352e` | None; cards are filled | 2 to 2.5 px ink |
| Corners | 8 to 10 px | Square | 5 to 6 px | 3 to 4 px | Square |
| Highlight | Outline and tint | Solid accent | Solid accent | Solid accent | Solid accent |
| Title | Space Grotesk 700 | Instrument Serif 400 | Archivo 800 | Archivo 700, 112% width | Archivo 900, 125% width, uppercase |
| Labels | Space Grotesk 600 | JetBrains Mono 500 | Archivo 700 | Inter 700 | JetBrains Mono 600 |
| Body | Inter | Inter | Inter | Inter | Inter |
| Chart axis labels | Inter | JetBrains Mono (Inter on the radar) | Inter | Inter | JetBrains Mono (Inter on the radar) |
| Signature | Inter 500 | JetBrains Mono 500 | Archivo 600 | Inter 600 | Archivo 800, 125% width, uppercase |

Themes 2, 3, 4, and 5 use the site's type (Archivo, Instrument Serif, JetBrains Mono, Inter). Theme 1 keeps the current chart type. In every theme the monogram takes the accent and the URL takes the ink.

Theme 1 has one change from round 1: dim text went from `#6a6258` (5.24:1) to `#514b42` so that it meets the 7:1 bar.

## Contrast ratios

| Check | Target | 1 Vermilion | 2 Ledger | 3 Ember | 4 Riso | 5 Marquee |
|---|---|---|---|---|---|---|
| Ink on ground | 7:1 | 15.44 | 18.37 | 16.00 | 14.62 | 14.69 |
| Dim text on ground | 7:1 | 7.53 | 8.53 | 8.32 | 7.43 | 7.91 |
| Accent on ground | 4.5:1 | 5.05 | 5.20 | 5.23 | 4.62 | 4.57 |
| Accent on card | 4.5:1 | 5.46 | 5.20 | 4.85 | 5.13 | 5.89 |
| Accent against ink | 3:1 | 3.06 | 3.53 | 3.06 | 3.16 | 3.22 |
| Text on the highlight | 4.5:1 | 4.70 | 5.43 | 5.23 | 5.39 | 6.12 |
| Rest on ground (marks) | 3:1 | 4.17 | 3.32 | 3.27 | 3.13 | 14.69 |
| Ground against white | n/a | 1.15 | 1.04 | 17.98 | 1.23 | 1.34 |
| Ground against `#0f0f0f` | n/a | 16.74 | 18.35 | 1.07 | 15.61 | 14.30 |

Every theme passes every target. Each accent also differs from its ink in hue. No theme uses blue, teal, cyan, or navy.

**The two accent rules leave little room.** An accent that is 4.5:1 from the ground and 3:1 from the ink has to sit in a narrow band of lightness. Two consequences:

- A light ground must be pale. A true signal yellow, or a saturated ground like the site's lime and pink worlds, leaves no accent that passes both rules. Marquee's yellow is as strong as the rules allow.
- On a dark ground, the accent must be a mid-tone. The bright pastel accents that the site's dark worlds use (for example `#f0b354`) are too close to cream ink.

## Character and weakness

| Theme | Character | Weakness |
|---|---|---|
| 1 Vermilion | Calm warm paper with soft cards. It suits any feed and offends no one. | The flow highlight is an outline, so it's the weakest at thumbnail size. The type isn't the site's, so it reads as a generic chart. |
| 2 Ledger | A printed table: black hairlines, a serif title, mono labels, one green. The most editorial. | It has no edge on a white page (1.04:1), so the chart only reads as a unit through its own rules. The thin serif title is the faintest title at thumbnail size. |
| 3 Ember | Warm charcoal with one orange. It looks native in a dark feed. | On a white Substack page it's a heavy dark block. The non-highlight series (3.27:1) go quiet at thumbnail size. |
| 4 Riso | Two inks on grey-green stock. It's recognizable by color alone, and the second ink gives charts with real categories somewhere to go. | The mustard competes for attention when the non-highlight series is the bigger one. Accent on ground has little margin (4.62:1). |
| 5 Marquee | A poster: yellow stock, wide black capitals, solid red blocks. Nothing else in a feed looks like it. | It's loud, and yellow, red, and black carry warning-sign associations. Wide uppercase titles take about 1.6 times the width of the current titles at the same size, so long titles wrap. Black "rest" bars outweigh the red highlight. |

## What survives a feed

From `thumbs.png`:

- **Highlight at 400 px.** The solid highlights (themes 2 to 5) stay obvious on the bar and the flow. Vermilion's outline nearly disappears on the flow.
- **On white.** Vermilion, Riso, and Marquee read as plates. Ledger merges with the page. Ember is the heaviest block.
- **On near-black.** Ember merges with the page (1.07:1). The four light themes are bright blocks. Marquee is the brightest.
- **Titles at 400 px.** The heavy titles in Marquee and Ember hold up best. Ledger's serif is the thinnest.

## What was hacked for this round

The scripts are in `../src/` (`house-themes.mjs`, `render-house.mjs`, `house-sheets.mjs`). On top of the round 1 color remap, the renderer does this:

- **Typography through injected CSS.** Every template has `.title`, `.subtitle`, and `.caption`, and reads `--font-display` and `--font-sans`. A theme overrides those. No template text changed for titles, card labels, or card shapes.
- **Fonts kept in JavaScript are patched.** `flow`, `bar`, and `radar` hold font names in `const` strings, so the renderer rewrites those lines.
- **Flow labels are matched by their `font-size` attribute.** The SVG text has no classes, so `text[font-size="13"]` is the track label and `text[font-size="14"]` is the box label. This is fragile.
- **The chart script waits for fonts.** Chart.js draws once, before the web fonts arrive. Without the wait, axis labels draw in the system fallback. The published charts have this problem today: their axis labels are Helvetica, not Inter.
- **Radar axis labels use Inter in every theme.** JetBrains Mono is wider and clips at the panel edge.
- **Two extra color roles.** A solid highlight needs "text on highlight." A two-ink theme needs "rest" as its own color instead of an ink tint.
- **Sheets are 256-color PNGs** to keep the folder small. Full-size renders aren't stored.

## Which one

If the choice were mine, I'd pick Riso, because it's the only candidate that's recognizable by color alone at thumbnail size without being loud, and its second ink is the only answer here for charts with real categories.
