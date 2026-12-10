# Chart theming plan for the essay redesign

Status: built on 2026-12-09, the day the plan was written. The text from "Summary" down is the plan as written, kept as the record. It says "nothing built" and "still open" in places, and it describes the renderer and the site before the work. For how things work now, read `charts/README.md`.

## What was built

**Shipped**

- **Themes.** `charts/theme.js` is the single source of colors, fonts, and shapes, and the 14 templates hold no color values. Three kinds of theme: `legacy-navy` (the old look, still the CLI default), `house`, and a world theme built from an essay's reading palette. The validator checks the accent against the ground and against the ink, and falls back to solid ink highlights (sections 8 and 9).
- **The house theme is Riso Ink** (decision 2): grey-green stock, near-black ink, a solid ink highlight, and mustard as the only second color. It is the same palette as the house world in `config/worlds.yaml`, which every page that is not the homepage or an essay uses.
- **Renderer flags.** `--theme`, `--bare`, `--size` (`site`, `site-wide`, `site-narrow`, `social-wide`, `social-square`, `social-portrait`), `--batch`, `--lossless`, and a working `--no-signature`. The renderer waits for the fonts before a chart draws, and the signature inlines `web/img/logo.svg`.
- **Site variants.** `web/charts.py` finds each chart with a spec, renders bare copies into `media/site/` under a hashed name, and deletes old hashes. `--check` lists stale charts. The variants are committed (decision 3), per world for essays (decision 4). On 2026-12-09 it covered 41 charts: 30 in articles and 11 in posts.
- **Figures.** `charts.chart_figures()` swaps each chart image for a `<figure class="chart">` with a `<picture>`, the title and subtitle as HTML (decision 1), a note, and a data table for `bar`, `line`, `stacked-bar`, `radar`, and `stat-compare`. Styles are in `web/css/charts.css`.
- **Narrow layouts** for every template except `timeline`, which scrolls sideways (decision 6).
- **Social frames.** The social sizes are exact frames with the title, source line, and signature baked in, and `article-card`, `quote-card`, and `quote-classic` have their own layouts in the house theme.
- **Plates.** The 11 charts and diagrams with no spec are listed under `plates:` in `charts/spec-map.yaml`. The build marks each with a `data-plate` attribute, and the page frames it (decision 5).
- **Skills and docs.** `/article`, `/post`, and `/publish` use the house theme for published files, run `web/charts.py`, and check for stale variants. `charts/README.md` and `CLAUDE.md` describe the result.

**Built differently from the plan**

- **Post charts use the house theme on the site**, not `legacy-navy`. Decision 7 said to wait for the post pages to be redesigned, and they were redesigned the same day.
- **A mid-width variant** (`.m.webp`) was added for charts in a `::: wide` block. The page serves it up to 1240 px, where the essay has one column.
- **`charts/spec-map.yaml` replaced the one-time fix of old specs.** Old post specs keep their names. The map pairs each one with the image it made and supplies a missing `template`. An article chart is still found by a spec with the same base name. A post chart is found only through the map.
- **Old hex colors in specs are mapped to roles at render time.** No spec was edited.
- **Plates are an attribute on the image** (`data-plate`), not a `<figure class="plate">`. Light charts get a backing color, not `mix-blend-mode: multiply`.
- **A failed contrast check does not stop the render.** The validator switches the highlight and prints what it did.

**Not built**

- Local copies of Chart.js and the fonts (`charts/vendor/`). Rendering still needs network access.
- The `render: {width, height, scale}` block and the `summary` field in specs. The size comes from `--size`. `alt` is read when the page has no alt text of its own.
- A text list for `flow`, `feature-compare`, and `timeline` charts. Only the five number templates get a data table.
- A fixed categorical set checked for color blindness, and a sequential ramp. Charts use one highlight and tints of the `rest` color.
- An HTML table for the text table inside `autonomy-dial`.
- Specs for the 8 older light charts (decision 5: not now).
- A check of the Substack import, and a build flag to serve the social export during an import (section 7). `/publish` tells the owner what to check in the imported draft.

**Where the code is**

| Part | Files |
|---|---|
| Renderer, themes, templates | `charts/render.mjs`, `charts/theme.js`, `charts/templates/`, `charts/README.md` |
| Pairs and plates | `charts/spec-map.yaml` |
| Variants, figures, data tables | `web/charts.py` |
| Figure and plate styles | `web/css/charts.css` |
| Build hooks | `web/build.py`: `_essay_body()`, `_post_media()`, `_post_chart_html()`, `_post_figure_html()`, `copy_media()`, `copy_article_media()` |
| Examples made for the decisions | `design/chart-examples/` |
| Workflow | `.claude/commands/article.md`, `post.md`, `publish.md` |


## Summary

Keep every published chart file where it is, unchanged. Add a themed copy for the website only. The renderer gains theme tokens. A small Python step renders one variant per chart from the essay's reading palette (`read` in `config/worlds.yaml`). It commits the variants under `media/site/`, and `web/build.py` serves them inside a `<figure>`. Charts with no spec get a deliberate "plate" frame. Size: about 2 to 3 hours for the stopgap, about 4 to 5 days until every essay with a world has themed charts, and 7 to 10 days for the full plan, including phone layouts and data tables.

## 1. Findings

**How the charts were counted.** Every file under `content/**/media/` was listed. Each inline image in `article.md` was matched to a `.json` spec with the same name. The background pixel of every image was read, and 9 images were opened to check the type. The article counts are firm. The post counts are a close estimate: post specs and images were paired by folder and background color, and not every post image was opened.

**Articles: 18 essays with 44 inline images.**

| Kind | Count | Spec exists | Notes |
|---|---|---|---|
| Renderer charts (`#0e131f` navy) | 30 | 30 | One spec (`road-then-now.json`) has no `template` key. By its shape it is `feature-compare`. |
| Older handmade light charts (March to April 12) | 8 | 0 | `is-saas-dead` (3, transparent background with dark text, so they disappear on a dark surface), `pain-gets-you-in-the-door` (3, white), `every-company-is-three-things` (2, white). |
| AI-generated dark diagrams | 3 | 0 | `hero-pipeline-vs-nervous-system`, `autonomy-dial` (contains a text table), `team-shape`. |
| Screenshots and photos | 3 | n/a | `workflow-19-agents.png`, `swarm-obfuscated.png`, `aiberto.png`. Leave them as they are. |

`is-saas-dead` also uses a chart, `build-vs-buy-cost.webp`, as its hero image. The hero rule applies, so that file never changes.

**Renderer charts per essay** (30 charts in 14 essays):

| Essay | Charts | Reading surface when counted |
|---|---|---|
| `from-pipeline-to-nervous-system` | 5 (plus 2 AI diagrams) | No world yet |
| `ai-will-create-more-jobs-just-not-for-everyone` | 5 | No world yet |
| `lead-time-is-the-wrong-half` | 3 | No world yet |
| `the-real-ai-skill-isnt-prompting` | 3 | No world yet |
| `the-harness-is-the-moat` | 3 | No world yet |
| `the-nurse-is-harder-to-replace-than-the-neurosurgeon` | 3 | Dark |
| `your-ai-first-engineering-org-probably-isnt` | 1 (plus 1 AI illustration) | No world yet |
| `experience-isnt-the-tax-identity-is`, `ai-as-the-great-filter`, `building-the-road-to-production-again` | 1 each | No world yet |
| `rent-the-loop-build-the-moat`, `two-features-one-contract`, `i-offboarded-myself-with-ai` | 1 each | Paper |
| `the-moat-that-walks-out-the-door` | 1 | Dark |

**Templates used in articles:** `flow` 7, `feature-compare` 6, `stat-compare` 5, `timeline` 3, `line` 3, and 1 each of `grid-diff`, `quadrant`, `bar`, `cards`, `radar`, and `stacked-bar`. Of these, 24 are HTML or SVG laid out in the page. Six use Chart.js on a canvas (`bar`, `line`, `stacked-bar`, `radar`).

**Posts.** There are 19 specs and about 19 renderer images: 10 data charts or diagrams, 7 article promo cards, and 2 quote cards. One more file is a copy of the nurse essay's `four-shapes.webp`. Post specs often have a different name from the image they produced (for example, `training-vs-requires.json` produced `image-1.webp`), and 9 of the 19 have no `template` key.

**The renderer today**

- `charts/theme.js` defines a palette, but no template uses it. Each of the 14 templates hard-codes its own colors: about 130 lines across CSS variables, JavaScript palettes, and SVG attributes. Eight specs also hard-code hex colors (`#44d8f1` 10 times, plus `#ff8a9e`, `#bdc2ff`, and `#9aa3b8`).
- Specs don't record `--width`, `--height`, or `--scale`. For the 30 article charts you can work them out: pixel size divided by 2 (`scorecard.webp` is 3200 × 2560, so it was rendered at 1600 × 1280).
- Chart.js 4.4.4 and the fonts load from CDNs when a chart renders. A re-render needs network access, and the result can drift if the fonts change.
- **Bug:** `--no-signature` doesn't work. `yargs` strict mode reads it as `signature` and rejects it ("Unknown argument: signature"). This showed up in a test render.

**The bigger problem for readers is legibility, not color.** Charts render at 1600 to 2400 CSS px wide but display at 720 px, or about 864 px in a `::: wide` breakout. A 15 px label shows at about 5 to 8 px on a desktop and 2 to 4 px on a 390 px phone. Three specs were re-rendered at 880 px wide as a test. `stat-compare` reflows well. `radar` cuts off its axis labels. `flow` shrinks its stage labels to tiny text. The signature overlaps the caption in all three.

**The site build**

- `copy_article_media` converts JPG and PNG to WebP through `_optimize_image`. `_rewrite_img_to_webp` points `<img>` tags at the `.webp` names. `expand_wide_fences` wraps `::: wide` and `::: full` blocks in `.breakout` divs. `dist/` is wiped on every build. Build and CI deploy are Python only, with no Node.
- `has_media` collects every image file at the top level of `media/`. Post pages render all of those images, and `media[0]` is the post thumbnail. If you add variants next to the originals, they leak into post pages and thumbnails. Files in a subfolder are skipped.
- RSS (`generate_rss`) builds its HTML separately and makes image paths absolute. It can keep pointing at the original files without affecting the page.

**Where charts appear outside the site**

- LinkedIn and X posts have uploaded copies, so the site URL doesn't matter there.
- Substack's import copied the images to Substack's own CDN.
- RSS readers load from the site URL, so the original `media/<name>.webp` must stay.
- Open Graph uses the hero image, not charts.

## 2. What to do with existing charts

| Option | Effort | Risk | What a reader sees |
|---|---|---|---|
| (a) Frame the images as inset plates | 2 to 3 hours | None | A navy card on paper, framed on purpose. It still clashes with the world, and the labels stay too small. |
| (b) Re-render the 30 charts from their specs in the essay's world, keep the originals for social and RSS | 4 to 6 days, including theming the templates | Re-render fidelity, contrast against some accents | Charts in the essay's own colors and fonts, readable at 720 px. Phone layouts follow in a later phase. |
| (c) Rebuild specs for the 8 older light charts | 1 to 1.5 days | Small mismatches with the original data | Same as (b) for 3 of the oldest essays. |
| (d) Inline SVG or HTML generated at build time, colored by CSS variables | 2 to 3 weeks | High. You rewrite 14 templates, and Chart.js only draws on a canvas. | The best result: sharp, real text, small files. The cost is too high for a site you run alone. |

**Each chart belongs to one essay**, so "one variant per world" costs the same number of renders as "one neutral light and one neutral dark variant." Use the essay's own reading palette.

**Recommendation: do (a) now and (b) next, (c) only if an older essay gets featured, and not (d) for now.**

- **(a) applies to every chart that has no spec.** The 3 AI-generated diagrams stay as plates. Plates can't change the colors inside an image, so these stay dark on paper essays. The text table in `autonomy-dial` can become a real HTML table under the image, which takes about 30 minutes. The 8 light charts get a paper plate. On paper essays they can use `mix-blend-mode: multiply`, so their white background takes on the paper color. The transparent `is-saas-dead` images get an explicit plate background, so they stay visible on dark essays.
- **Order for (b):**
  1. **Paper essays that already have a world**: `i-offboarded-myself-with-ai`, `two-features-one-contract`, and `rent-the-loop-build-the-moat`. Here the navy blocks clash the most.
  2. **The newest essay**: `the-nurse-is-harder-to-replace-than-the-neurosurgeon`, with 3 charts. It's also the first essay the homepage shows.
  3. **Essays with the most charts**: `from-pipeline-to-nervous-system` (5), `ai-will-create-more-jobs-just-not-for-everyone` (5), `the-harness-is-the-moat` (3), `lead-time-is-the-wrong-half` (3), and `the-real-ai-skill-isnt-prompting` (3).
  4. **The remaining five single-chart essays.**

  If Google Analytics shows other essays with more traffic, move them up the list.

## 3. What charts must support

1. **Theme tokens.** Every color comes from a role, never a hex value in a template: `bg`, `ink`, `dim`, `rule`, and `accent`. These map to `--rbg`, `--rtext`, `--rdim`, `--rline`, and `--racc`. Two derived roles, `ink-2` and `ink-3`, mix `ink` into `bg` for secondary series. The same template works on dark and paper surfaces.
2. **Palette policy that works with 18 accents and for color-blind readers.**
   - Default: one highlighted series in `accent`, the rest in shades of `ink`. Use at most one accent per chart.
   - Categories (at most four, for example the four pillars in `scorecard`): slot 1 is the world accent. Slots 2 to 4 come from a fixed set that is checked for color blindness, with one version for dark surfaces and one for paper. The resolver skips any hue within about 30° of the accent.
   - Sequential data: a ramp from `bg` to `accent` in 5 steps.
   - Color never carries meaning on its own. Use direct labels or value labels as well.
   - The render step fails loudly if marks are below 3:1 contrast against `bg` or text is below 4.5:1.
3. **Old specs keep working.** The resolver maps the old hex values in specs to roles (`#44d8f1` becomes `accent`, `#bdc2ff` becomes `ink-2`, and so on). New specs use role names.
4. **A separate, fixed export for social posts, RSS, and Substack.**
   - The original `media/<name>.webp` stays as published, forever.
   - New social exports use one house theme (see decision 2), with the title, source, and signature baked in.
   - Sizes: 1200 × 1200 or 1080 × 1350 for LinkedIn, and 1600 × 900 for X and for inline images.
   - RSS keeps pointing at the original or social file.
   - Open Graph stays on the hero image.
5. **Specs saved next to their output.**
   - `media/<name>.json` is required and has the same name as `<name>.webp`.
   - `template` is required.
   - A new `render: {width, height, scale}` block records the size.
   - New `alt` and `summary` fields hold the text descriptions.
6. **Alt text and a text fallback.**
   - `alt` says what the chart shows and what it means.
   - A `<details>` block under the figure holds a data table generated from the spec. Bar, line, stacked-bar, radar, and stat-compare charts get a table. Flow, feature-compare, and timeline charts get a list.
7. **Readable at 720 px and 390 px.**
   - The site variant is laid out at the width it displays at: about 880 px at 2× for wide figures.
   - A narrow variant (about 420 px at 2×) is served with `<picture><source media="(max-width: 640px)">`.
   - Templates need narrow layouts:
     - `flow` and `feature-compare` already have a vertical orientation.
     - `stat-compare` stacks.
     - `radar` becomes a 2 × 2 grid.
     - `timeline` scrolls sideways inside its figure.
   - The minimum label size is 12 CSS px as displayed.
8. **Motion.** Raster images don't need any. If the essay reveals blocks as you scroll, a figure fades in with the text. Nothing animates when `prefers-reduced-motion` is set.
9. **Print.** Figures keep their plate background with `print-color-adjust: exact`. This is low priority.
10. **No JavaScript.** Charts are plain `<img>` elements, so they don't need it.
11. **Build time and page weight.**
    - `web/build.py` stays free of Node.
    - Rendering runs only for stale charts: about 2 to 4 seconds each, or 2 to 3 minutes for all 30 charts at both sizes.
    - Aim for at most 120 KB per figure per size.
    - Images are lazy-loaded with `width` and `height` set, so the layout doesn't shift.
12. **Short-form posts.** Post pages keep the old dark theme for now. The current colors become a named `legacy-navy` theme, so post renders don't change until the post pages are redesigned.

## 4. Recommended architecture

**Files and names**

- `media/<name>.json` holds the spec. `media/<name>.webp` is the published original and never changes.
- `media/site/<name>.<hash8>.webp` is the wide site variant. `media/site/<name>.<hash8>.n.webp` is the narrow one.
- `hash8` covers the spec, the template file, the theme values, and the renderer version. A changed palette or spec gives a new name, so browsers never show a stale cached file.
- The subfolder keeps variants out of `has_media`, post pages, and thumbnails.

**How a chart picks its theme.** `web/charts.py` calls `worlds.get_world(dirname)['read']` for the article's directory. Every essay has a reading palette, configured or default, so this always returns one. Posts use `legacy-navy`. Social exports use the house theme.

**Changes per file**

| File | Change |
|---|---|
| `charts/theme.js` | Becomes the single source of token roles. It contains `legacy-navy`, `house`, the categorical sets, and `toCSSVars(tokens)`. |
| `charts/templates/*.html` | Replace hard-coded colors with `var(--…)`. Chart.js templates read colors through `getComputedStyle`. Add a `bare` mode that hides the title, subtitle, and caption. Add narrow layouts. Switch to Inter and JetBrains Mono, which the essays also load. |
| `charts/render.mjs` | Add `--theme <file.json>` and `--bare`. Add size presets (`--size site`, `site-narrow`, `social-square`, `social-wide`). Fix `--no-signature`. Inject the tokens before any template script runs. Load Chart.js and the fonts from a local `charts/vendor/` folder. |
| `web/charts.py` (new, Python) | Finds specs, resolves the theme, checks contrast, computes the hash, and calls `node charts/render.mjs` for each stale variant. It deletes old hashes and builds the data table HTML. Run it as `uv run python web/charts.py [--check]`. |
| `web/build.py` | When an inline `<img src="media/X.webp">` has a `media/X.json`, it emits `<figure class="chart">`. Inside go a `<picture>` (narrow source, wide `<img>`), a figcaption built from the spec's title, subtitle, and caption, and the `<details>` data table. If no variant matches the current hash, it uses the original file and prints a warning. It copies `media/site/`. Images without a spec get `<figure class="plate">`. RSS stays unchanged. |
| `.claude/commands/article.md`, `post.md` | Name the spec after the output. Require `template`, `render`, `alt`, and `summary`. Use roles, not hex values. Run `web/charts.py` after rendering. Render the social export separately with the house theme. Remove "dark navy + teal" from the chart guidance. |
| `charts/README.md`, `CLAUDE.md` sections 14 and 16 | Document the tokens, the variants, and the naming. |

**Considered and rejected**

- **Rendering in CI during the build.** The deploy would need Node, Chromium, and network access, and a failed render would ship navy charts without anyone noticing. Committed variants keep deploys predictable.
- **CSS filters** (`invert`, `hue-rotate`) on the old images. You lose control of the colors, and they become unpredictable.
- **Inline SVG.** See option (d) in section 2.
- **Replacing the original files with themed versions.** That would break RSS and the "published stays published" rule.
- **One file per world for every chart.** Each chart appears in only one essay, so the other renders would never be used.

## 5. Phases

| Phase | Size | What you see after it |
|---|---|---|
| 0. Plates: figure markup, plate CSS, paper or multiply backgrounds for light charts, an HTML table for `autonomy-dial` | 2 to 3 hours | Every chart sits in a framed plate with a caption. Nothing looks broken, but the colors are still navy. |
| 1. Renderer theming: tokens, template refactor, `--theme`, `--bare`, size presets, signature fix, local Chart.js and fonts. Check that `legacy-navy` matches the current output on 3 charts. | 1.5 to 2.5 days | No change on the site. You can render any spec in any world by hand. |
| 2. Build hook: `web/charts.py`, `<figure>` and `<picture>` output, hashed names, warnings for stale variants | 1 day | The essays that have worlds show charts in their own palette, with the title in the essay's type. |
| 3. Re-render and review all 14 essays in the triage order | 0.5 to 1 day | All 30 charts match their essays. |
| 4. Narrow layouts and data tables | 2 to 3 days | Charts are readable on a 390 px phone, and every chart has a text fallback. |
| 5. Authoring workflow: both skills, `README.md`, `CLAUDE.md` | Half a day | New posts and articles produce themed variants and a social export on their own. |
| 6. Optional: specs for the 8 older light charts | 1 to 1.5 days | Three of the oldest essays match their worlds. |

## 6. Decisions

Decided on 2026-12-09:

| # | Decision | Outcome |
|---|---|---|
| 1 | Title inside the image, or in HTML? | HTML for site variants; baked in for social exports |
| 2 | Palette for social, RSS, and Substack exports | (a) One house theme. It must match the look chosen for the pages that aren't worlds (About, Work, Posts, post pages, Articles archive, Topics, Now), so the theme is picked together with that redesign. Candidates so far are in `design/chart-examples/house/` |
| 3 | Commit variants, or render in CI? | Commit them |
| 4 | Per-world or neutral variants? | Per-world |
| 5 | Rebuild specs for the 8 older light charts? | Not now; plate them |
| 6 | Narrow variants, or pinch to zoom? | Narrow variants, except `timeline`, which scrolls sideways |
| 7 | Short-form posts | `legacy-navy` until the post pages are redesigned |

The original options and recommendations:


1. **Title inside the image, or in HTML?** Recommended: HTML for site variants. The essay's own type sets the title, the text is real and accessible, and the image gets smaller. Social exports keep the title baked in.
2. **Palette for social, RSS, and Substack exports.** The options:
   - (a) One house theme: warm paper, near-black ink, and one fixed signature accent that you choose.
   - (b) Each essay's world.
   - (c) Navy until the post pages are redesigned.

   Recommended: (a). It looks the same in every feed, works on Substack's white page, and needs one render per chart.
3. **Commit variants, or render in CI?** Recommended: commit them. The cost is roughly 3 to 5 MB of git history for each full re-render.
4. **Per-world or neutral variants?** Recommended: per-world. It needs the same number of renders.
5. **Rebuild specs for the 8 older light charts?** Recommended: not now. Plate them, and rebuild only if one of those essays is featured.
6. **Narrow variants, or pinch to zoom?** Recommended: narrow variants for every template except `timeline`, which scrolls sideways.
7. **Short-form posts.** Recommended: `legacy-navy` until the post pages are redesigned.

## 7. Risks and open questions

- **Substack import: not checked.** It might take the wide `<img>` from a `<picture>`. If so, a dark-world variant lands on Substack's white page. Test one draft import before you publish the next essay. If the test confirms it, add a build flag that serves the social export on the page during the import.
- **Worlds are still changing.** Every palette change re-renders the essay's charts and adds new binary files to git. Run `web/charts.py` when you merge or publish, not after every tweak.
- **Contrast.** Some accents (light accents on paper, dark red on dark) can fail 3:1. The validator falls back to `ink` for the highlight and tells you.
- **Re-render fidelity.** Local fonts and Chart.js can shift the layout slightly compared with the CDN versions. Phase 1 includes a side-by-side comparison against the originals.
- **Template refactor.** The 6 Chart.js charts and the `flow` and `timeline` SVG code carry most of the work and the risk. Their colors sit inside JavaScript, not CSS.
- **Hand-written specs.** In some posts the spec name doesn't match the image, and 10 specs have no `template` key. Phase 5 makes both required, but the existing post specs need a one-time fix before they can be re-rendered.
- **Priority data.** There are no per-essay traffic numbers in the repo. The triage order is based on surface type, chart count, and recency.

## 8. Findings from the palette examples (2026-12-09)

The examples for decision 2 are in `design/chart-examples/`. Making them showed four things that change this plan:

- **A shortcut for phase 1.** Remapping the hard-coded hex and `rgba()` values at render time themed four templates, including two Chart.js ones, with no leftover navy. That is a fast way to check `legacy-navy` parity, and possibly to ship themed variants before the full `var(--…)` refactor. See `design/chart-examples/src/render-themed.mjs`.
- **The validator needs an accent-versus-ink check.** In 7 of the 18 worlds the accent is within 1.4:1 of the text color (in `rent-the-loop-build-the-moat` they are identical), so "one accent plus ink tints" doesn't highlight anything there. Checking the accent against the background only, as section 3 says, doesn't catch it. Those worlds need a fallback highlight.
- **Social sizes need layout work, not only colors.** `feature-compare` and `flow` don't fill a 16:9 frame, the radar panels need a fixed height, and `bar` overflows its frame slightly.
- **The signature is broken today.** `web/img/logo.webp` no longer exists, so `charts/render.mjs` stamps the URL with no monogram. Inlining `web/img/logo.svg` fixes it and lets the mark take the accent color.

Also: `wordc` works well as the card color on a world's page palette, but the reading palette has no equivalent, so site variants need a derived surface color.

## 9. Findings from the house theme candidates (2026-12-09)

Five candidates are in `design/chart-examples/house/`. Making them showed:

- **The two accent rules leave a narrow band.** An accent must be 4.5:1 from the ground and 3:1 from the ink. So a light ground must be pale, and on a dark ground the accent must be a mid-tone. The validator needs both checks.
- **A theme is more than five color roles.** A solid highlight needs a "text on highlight" color, and a two-ink theme needs "rest" as its own color. With fonts and corner radius, a theme is about 12 colors plus five font slots.
- **Title typography is easy to theme.** Every template has `.title`, `.subtitle`, and `.caption`, and reads `--font-display` and `--font-sans`.
- **Label typography is not.** `flow`, `bar`, and `radar` keep font names in JavaScript constants. The flow template wraps box labels by character count, so a wider font overflows the boxes.
- **Existing bug: Chart.js axis labels are not in Inter.** Chart.js draws before the web fonts load, so the published charts' axis and value labels are Helvetica. The renderer must wait for fonts before the chart script runs.
