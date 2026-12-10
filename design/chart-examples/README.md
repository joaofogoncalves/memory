# Chart palette examples: house theme or essay worlds

These images support decision 2 in `design/chart-plan.md`: which palette do charts use when they're exported for LinkedIn, X, Substack, and RSS? Option A is one house theme. Option B is each essay's world. Nothing here changes the renderer or any published chart.

## Start here

| File | What it shows |
|---|---|
| `feed-a.png` | The four charts in option A, on a white page. |
| `feed-b.png` | The same four charts in option B, on a white page. |
| `compare.png` | Four charts by three versions: original, A, and B. |

## The four charts

| Chart | Template | Essay | World | Layout size |
|---|---|---|---|---|
| `contribution` | `bar` (Chart.js) | Lead Time Is the Wrong Half | Saturated lime | 1600 × 900 at 2× |
| `floor-and-ceiling` | `feature-compare` | The Real AI Skill Isn't Prompting | Saturated pink | 1280 × 720 at 2.5× |
| `contract-two-surfaces` | `flow` | Two Features, One Contract | Light cream | 1280 × 720 at 2.5× |
| `four-shapes` | `radar` (Chart.js) | The Nurse Is Harder to Replace Than the Neurosurgeon | Dark green | 1600 × 900 at 2× |

Every render is 3200 × 1800 px, WebP at quality 88. Each chart has three files:

- `<chart>-original.webp`: the navy and teal theme. This is a re-render from the unchanged template at the social size, not the published file. The published files have other shapes (for example 2400 × 804), so they don't line up in a grid.
- `<chart>-a.webp`: option A, the house theme.
- `<chart>-b.webp`: option B, the essay's page palette.

One extra file, `floor-and-ceiling-b-read.webp`, shows option B with the essay's reading palette instead.

## Palettes

**Option A, house theme (proposed)**

| Role | Hex | Use |
|---|---|---|
| Paper | `#f4efe6` | Background |
| Card | `#fbf8f2` | Cards and flow boxes |
| Ink | `#1b1814` | Titles, labels, values |
| Dim | `#6a6258` | Subtitle, caption, axis labels |
| Accent | `#b8390e` | The one highlighted series or item, and the monogram |
| Ink tint | `#76726c` | Every series that isn't highlighted (58% ink mixed into paper) |

The accent is a burnt vermilion. Its contrast is 5.05:1 on paper, 5.46:1 on a card, 4.70:1 on the highlighted flow box, and 5.79:1 on white. Dim text is 5.24:1 on paper. The ink tint is 4.17:1 on paper. None of these four charts has true categories, so no categorical set was needed.

**Option B, page palette of each world** (`ground`, `text`, `dim`, `accent` from `config/worlds.yaml`, with `wordc` as the card color)

| Chart | World | Ground | Card (`wordc`) | Ink | Dim | Accent |
|---|---|---|---|---|---|---|
| `contribution` | `lead-time-is-the-wrong-half` | `#bcd24a` | `#c8dc5f` | `#161c05` | `#4a5a12` | `#1d4a1c` |
| `floor-and-ceiling` | `the-real-ai-skill-isnt-prompting` | `#f097ae` | `#f4a6ba` | `#260a14` | `#742a40` | `#5c1230` |
| `contract-two-surfaces` | `two-features-one-contract` | `#e9e0cd` | `#dcd1ba` | `#1b1612` | `#6b6053` | `#8f1d1d` |
| `four-shapes` | `the-nurse-is-harder-to-replace-than-the-neurosurgeon` | `#16231b` | `#1e3226` | `#f2ebda` | `#9db0a1` | `#f0b354` |

`floor-and-ceiling-b-read.webp` uses that world's `read` values: background `#fbf1f2`, ink `#260a14`, dim `#845563`, accent `#a12a56`.

**Why B uses the page palette.** All four charts were rendered both ways before choosing. With the reading palettes, three of the four charts land on near-identical pale papers and differ only in accent. That's option A with an accent that drifts. The page palette is the version that looks like the essay.

In both options, the roles are the same: the highlight takes the accent, other series take the ink tint, borders are 20% ink mixed into the background, and arrows are 50%.

## Contrast findings

- No accent fails against its own background. All 18 worlds pass 4.5:1 for accent on ground. The lowest are `i-offboarded-myself-with-ai` (4.55:1) and `ai-as-the-great-filter` (4.61:1).
- The failure is accent against ink. In a saturated world, the accent is a dark color close to the text color, so a highlight doesn't stand out. Pink is 1.39:1 (see "Engineering depth" in `floor-and-ceiling-b.webp`). Lime is 1.70:1 (the two bars in `contribution-b.webp` differ in darkness, not in color).
- Seven of the 18 worlds have accent and text within 1.4:1 of each other. In `rent-the-loop-build-the-moat` they're the same color.
- The reading palette fixes this for pink (compare `floor-and-ceiling-b-read.webp`), at the cost of the bold background.

## What was hacked to get these renders

Nothing under `charts/` or `content/` changed. A scratch renderer outside the repo read each template and did the following:

- **Color remap at render time.** It replaced every hard-coded hex and `rgba()` value in the template text with a role color, then checked that no unmapped color was left. Examples: `#0e131e` to background, `#dee2f2` to ink, `#bbc9cc` to dim, `#44d8f1` to accent, `#bdc2ff` to ink tint, `#1b1f2b` to card.
- **One override per template where meaning differs.** In `bar`, coral is the highlight and cyan is the rest, so coral maps to accent and cyan maps to the ink tint.
- **Social frame.** Injected CSS makes each chart fill a 16:9 frame. `feature-compare` and `flow` are laid out at 1280 × 720 so their text is larger. The radar panels have a fixed height so the label, chart, and note stay together.
- **Signature.** `charts/render.mjs` looks for `web/img/logo.webp`, which no longer exists, so today it stamps the URL without the monogram. These renders inline `web/img/logo.svg`: accent-colored in A and B, off-white in the originals.
- **One legibility fix.** In A and B, the left card's bullets in `feature-compare` use the arrow color. The original border color is too faint on a light card.
- **Unchanged:** fonts (Space Grotesk, Inter, JetBrains Mono), Chart.js 4.4.4, and all text. Both load from their CDNs.

None of these four specs carries its own hex colors, so remapping colors inside specs wasn't tested.

## The trade-off

1. **A looks like one publication.** The highlight is always clearly visible, and on a white Substack page the chart reads as a calm paper plate. It's the less striking option in a feed.
2. **B is more striking and matches the essay.** Four posts look like four different publishers, though. Only the signature connects them.
3. **B weakens the highlight** in every world where the accent is nearly the text color. That's 7 of the 18 worlds.
4. **B needs a visual check for every world.** A needs one palette checked once. B also re-opens the question each time a world's palette changes.
5. **B with reading palettes isn't a real third option.** It converges on A.

If the choice were mine, I'd pick A, because a chart shared outside the site has to be recognizable without the essay around it, and B's best feature (the bold background) is also what makes its highlights weakest.

## Round 2: house theme candidates

The owner chose option A. `house/` holds five candidate house themes on the same four charts. Start with `house/themes.png` and `house/thumbs.png`, then read `house/README.md`.

## Source scripts

`src/` holds the scratch scripts that made these renders (`render-themed.mjs`, `themes.mjs`, `sheets.mjs`, `all.sh`). They are examples, not the real chart theming. They contain absolute paths from the session that wrote them, so adjust the paths before you run them.

Round 2 added `house-themes.mjs`, `render-house.mjs`, and `house-sheets.mjs`. `render-house.mjs` writes its full-size renders to the system temp folder unless you set `HOUSE_OUT`.
