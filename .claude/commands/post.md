---
argument-hint: [urls and/or notes about what to write]
description: Author a short-form post — saves canonical version to the site and generates LinkedIn + X + Substack Note variants for manual posting
allowed-tools: AskUserQuestion, WebFetch, Write, Read, Glob, Bash
---

Author a short-form post. The site is canonical — the post is saved to `content/posts/YYYY/MM/DD-slug/post.md`. LinkedIn, X, and Substack Note variants are generated as paste-ready artifacts for manual posting on each platform.

## Arguments

`$ARGUMENTS` contains free text: URLs, notes, angles, or any combination. Parse it to separate:
- **URLs**: anything starting with `http://` or `https://`
- **Text notes**: everything else (the user's thoughts, angles, or raw material)

If `$ARGUMENTS` is empty, use AskUserQuestion to ask what they want to write about.

## Step 1: Gather source material

1. Read `style/writing_style.md` from `style/`. This is the authoritative style guide — it defines structure, tone, language rules, length targets, and anti-patterns. Always follow it as the primary reference when drafting.
2. Read `style/profile.md` from `style/`. This is the auto-generated voice profile — it provides vocabulary, topic expertise, and deeper voice patterns. Where it conflicts with `writing_style.md`, defer to `writing_style.md`.
3. Read `style/taste.md` from `style/`. This is the visual taste profile — follow it when generating image prompts.
4. If URLs were found in the arguments:
   - Fetch each URL using WebFetch
   - Extract the key content: headline, author, main argument, notable quotes, data points
   - Identify the source type: tweet/X post, LinkedIn post, article, blog post, research paper, other
5. Summarize all source material in a brief internal note (do not show to user yet).

## Step 2: Propose angles

**Default scope:** one scene, one argument, or one launch. A multi-item roundup only when João explicitly asks for one.

**Cadence:** this is the daily flagship (see "Cadence and formats" in `writing_style.md`). When the source is a topic wave surfaced by the 8:30 or 22:00 watchlist scan, draft it for same-day posting. When the source is already going viral, offer a grounded counter-take as one of the angles (fair statement of the claim, the one thing that may not hold, a concrete source or number).

Based on the source material and text notes, propose **2-3 angles** for the post. Each angle should:
- Be 1-2 sentences describing the take
- Map to one of the recurring topics from profile.md
- Represent a genuinely different perspective, not just rewordings

If the user already provided a clear angle/thesis in their text notes, still propose it as the first option but offer 1-2 alternatives.

Use AskUserQuestion to present the angles. Format:
- Each option label is a short name for the angle (e.g., "The adoption gap angle")
- Each option description is the 1-2 sentence take

## Step 3: Draft the canonical post (site version)

### Auto-detect post template

Based on input type and chosen angle, select the template. Word counts below reflect engagement data: posts in the 100-150 word range score ~3-4x posts in the 150-200 range, which still beat 200+. Bias short.

- **Source is a tweet, LinkedIn post, or someone's hot take** → Short-form commentary (**100-150 words**, hard upper bound 200)
- **Source is an article (yours or someone else's) you want to riff on** → Article reaction / promotion (**100-180 words**)
- **Source is an article/data + user has a thesis** → Long-form thought piece (**200-300 words**, only if the argument genuinely needs the space — and it usually doesn't)
- **No URL, just text notes with a thesis** → Long-form thought piece (**200-300 words**, same caveat)
- **No URL, brief reaction to an event/trend** → Short-form commentary (**100-150 words**)
- **How it works / how a lab or builder did something** → Step list (**100-200 words**): first sentence with the result and the number, numbered steps that each name a concrete thing, one plain closing sentence
- **Something already viral that deserves a caveat** → Counter-take (**100-150 words**), following the three moves in `writing_style.md`

**Hard floor:** 100 words. Posts under 100 underperform across the archive.
**Hard ceiling default:** 250 words. Going past requires the argument to earn it; cut anything restating what's already said.

### Write the draft

Follow `writing_style.md` as the primary style authority — its rules on voice, tone, structure, signature moves, language, length, and anti-patterns are all mandatory.

Supplement with `profile.md` for:
- Vocabulary: use the "Use naturally" words, avoid the "Avoid" words
- Recurring topics and the specific angles taken on each
- Rhetorical devices and deeper voice patterns not covered by `writing_style.md`

Where `profile.md` and `writing_style.md` conflict, `writing_style.md` wins.

Additional rules:
- Emoji: zero by default
- Hashtags: 0 to 2 at the very end of the body, only when a tag is specific to the topic. No default suffix (the old `#AI #Robotics` default is gone). The site strips them before rendering.
- First sentence carries a concrete number or claim; the post takes a clear position. Numbers only from the sources.
- No engagement asks, no self-promotion
- If using the "ps:" aside device, keep it lowercase and casual

This is the **canonical** draft. LinkedIn and X variants will be adapted from it in Step 4 — keep this version clean, platform-neutral, and suitable for the site. The canonical post may contain a link (e.g., to an article you're reacting to), but avoid LinkedIn-specific or X-specific phrasing.

### AI-tell audit pass (quick first pass)

Before showing the draft, silently audit it against the AI-tell catalogue in `.claude/commands/humanize.md` (the `/humanize` skill) and fix what you find in place. This is a quick first read, not a rewrite — preserve the meaning, structure, and length. It does **not** replace the full `/humanize` pass that runs after the draft is approved (see "Run the full /humanize pass" at the end of this step); it just keeps the draft you show the user already mostly clean.

Pay attention to the tells `writing_style.md` doesn't already name: trailing `-ing` "analysis" clauses ("…, highlighting the importance of"), copula avoidance ("serves as", "stands as a testament to"), synonym cycling, and false ranges ("from X to Y"). Em dashes, hyperbole, "not X but Y", corporate-speak, and filler are already banned — confirm none slipped in. A short post has little room for **cadence tells**, but the antithesis/staccato beat ("The model was fine." / "Also useless on a Monday.") can still stack — at this length the budget is one, so keep at most a single instance.

**Preserve the deliberate signature moves** (see the Preserve list in `humanize.md`): the "same X, completely different Y" contrast and single-line emphasis beats. Punchline closers are no longer a signature; replace them with a plain last sentence. Don't sand these off chasing a zero-tell score.

### Show draft and iterate

IMPORTANT: Always output the full draft as regular text in your response BEFORE asking for feedback. Never put the draft inside the `preview` field of AskUserQuestion — previews don't render reliably. The user must be able to read the draft directly in the conversation.

Format: output the draft text between horizontal rules (`---`) so it's visually distinct, then use AskUserQuestion with options:
- "Looks good" — proceed to platform variants
- "Needs changes" — user provides feedback in the notes field
- "Try a different angle" — go back to Step 2
- "Scrap and start over" — ask for new input

If the user selects "Needs changes," revise the draft, output the full revised text again, and ask once more. Continue iterating until they approve.

### Run the full /humanize pass (mandatory, before variants)

Once the canonical draft is approved ("Looks good"), run the full `/humanize` skill on the **canonical body** before generating any platform variants. Do not rely on the inline first-pass audit above — the full skill adds the two things that pass skips: a second audit pass that re-reads the rewrite as a fresh submission (catching tells introduced while fixing others), and a written change report.

- Invoke the `humanize` skill (via the Skill tool) with the approved canonical body as input.
- If it returns changes, adopt the cleaned text as the new canonical and generate the variants from it.
- If it comes back clean, the approved canonical stands and you proceed unchanged.
- Either way, surface the humanize report (what changed / what was deliberately preserved) to the user before moving to Step 4.

This gate is a standing user preference: the inline pass is a first read during drafting; the full `/humanize` two-pass + report is mandatory before variants.

## Step 4: Generate platform variants

Once the canonical post is approved, produce three platform-adapted artifacts (LinkedIn, X, Substack Note). Each surface has different mechanics and audience — don't just paste the same text to all three.

### LinkedIn variant

LinkedIn rewards: a concrete first line (shown above "see more"), intentional paragraph breaks, conversational rhythm, 0 to 2 hashtags at the end, zero emojis (per style guide).

- Usually very close to the canonical draft — often identical
- Double-check: first 2 lines MUST earn the expand click
- Keep paragraph breaks generous (single-sentence paragraphs work well here)
- Hashtags at the end, 0 to 2 tags, none by default
- Length: 150-300 words comfortable; longer is fine if the argument earns it
- **External links (standing rule):** the source/article URL goes on the last line of the LinkedIn post body, optionally prefixed with a one-line framing ("Source:", "Full piece:", etc.). No generated engagement comment is ever posted.
- **Link placement (decided 2026-11-02):** the LinkedIn A/B test (6 posts from 2026-10-26, first comment vs end of body) is finished. The source link goes at the end of the body; set `link_placement: end-of-body` on every post. See `style/growth.md`.
- **Carousel for several sources:** when the post has two or more sources, the LinkedIn visual is a carousel with one screenshot per source.
- **Native video for robotics and physical AI:** when a source clip exists, attach it natively with credit instead of a screenshot.
- **Multiple sources:** when the post cites more than one source, list them at the end of the body under a `Sources:` line, one URL per line, in the order the post mentions them. No source goes in a comment.

### X variant

X now allows long-form posts (Premium up to 25,000 characters), so threads are no longer the default. **Default to a single long post.** The thread structure was a workaround for the 280-char limit; with longer posts you can keep the canonical rhythm intact.

Single-post construction rules:
- **Hook still leads.** The first 1-2 lines must earn the unfold — X shows "Show more" once the post exceeds the timeline preview window (~500 chars).
- **Paragraph breaks matter.** Use them generously. Readers scan more aggressively than on LinkedIn.
- **Length:** match the canonical post. Don't pad to use the longer limit just because it exists. If the canonical is 120 words, the X version is too.
- **No hashtags**: X culture, feels spammy. Optional `@`-mentions if quoting someone, never as the first word.
- **João posts by hand.** The agent only hands him the text. If the take doesn't fit as a standalone post, make the variant a quote-post of the source tweet with a short original line that makes a claim, not a description.
- **Replies are João's.** Never draft replies to other people's posts. When useful, list reply targets: the post link plus one line on why it is worth a reply.

**External links:** if the canonical post references an external URL (article-promo, source citation), append a single short **reply** with just that link, optionally prefixed by a one-line framing ("Full piece:", "Source:", etc.). The main post does not contain the URL. X still throttles reach on posts with links — keeping the link in a reply preserves the algorithm's reach while still giving readers a clean path. For posts with no external link, the output is a single tweet only.

**Multiple sources:** when the canonical post cites more than one source, post one reply per source, one URL each, chained under the main post in the order the post mentions them (reply 1 to the main post, reply 2 to reply 1, and so on), each with an optional one-line framing. Don't bundle several URLs into one reply.

**Thread exception:** rare. Only when each beat genuinely benefits from its own card — a numbered breakdown, a multi-step narrative where the cards' visual separation carries weight. Default is single post; thread is the deliberate choice.

### Substack Note variant

A Note is its own short piece, not a trimmed LinkedIn post. One Note a day.

- **Length: 250 to 299 characters** (count them).
- **No emoji, no tags, no Substack link** inside the Note.
- A source URL goes at the end of its paragraph only when the Note needs it.
- Same voice rules: concrete first sentence, clear position, no punchline closer.
- **No Subscribe CTA.**
- Notes grow through other people's threads: when relevant, list one or two Notes threads João could join (link plus one line of context). João writes those replies himself.

### Show variants and iterate

Output all three variants (LinkedIn, X, Substack Note) clearly separated in the response, then use AskUserQuestion:
- "All look good" — proceed to images
- "Revise LinkedIn" — feedback on LinkedIn variant
- "Revise X" — feedback on X variant
- "Revise Substack Note" — feedback on Note variant
- "Revise multiple" — feedback on more than one

Iterate until approved.

## Step 5: Choose a visual (default: yes)

Archive analysis shows posts with media average ~6.5x the comment engagement of text-only posts (11.2 vs 1.7 comments). **Default to including a visual** — skipping should be the exception, and you should be able to state the reason out loud.

**Include a visual (the default) when any of these apply — which is most posts:**
- There's source material worth screenshotting: tweet, LinkedIn post, article, research figure. The screenshot is often the sharpest hook.
- The argument has a visual structure (comparison, framework, funnel, timeline, stat contrast) a chart or diagram would clarify.
- The concept is abstract and benefits from an editorial illustration as an anchor.
- In short: if you can imagine a reasonable visual, include one.

**Skip only when:**
- The post is a raw personal admission and a visual would dilute the directness (e.g. "I got this wrong, here's what I learned").
- Forcing an image would genuinely feel like decoration — there's no concept to anchor, and no external artifact to show.
- The prose rhythm is the whole point and an image would break the read.

These are rare cases. If you skip, state the reason explicitly in the conversation: "Skipping visual — this post is [raw personal admission / rhythm-driven / ...], and adding an image would hurt the point." Do not skip silently.

If skipping, jump to Step 7. If including a visual, decide **single image or a sequence** next.

### Single image or a sequence?

LinkedIn supports carousels up to 9 images. X allows up to 4 images per post. Substack Notes accepts multiple inline images. A sequence is worth it when the argument unfolds across beats — a carousel narrative, a before/after, or a framework broken out slide by slide.

**Default: single image.** Choose a sequence only when you can name what each slot carries. If you can't articulate what slide 2 adds beyond slide 1, you don't have a sequence — you have one image with extras.

**Multi-source posts: always offer a source carousel.** When the post draws on two or more sources that are each screenshot-worthy (tweets, posts, article headlines, paper abstracts or figures), one of the visual options must be a carousel with one screenshot per source, in the order the post mentions them. Each slot has a clear role (it shows one source), so this passes the sequence test above. X caps a post at 4 images, so with 5 or more sources pick the 4 the post leans on most for X and keep the full set for the LinkedIn carousel.

If choosing a sequence, use AskUserQuestion to decide the count:
- 2-3 images: tight narrative, works on all three platforms cleanly
- 4 images: fits X per-tweet max; fine on LinkedIn carousel and Substack
- 5-9 images: LinkedIn carousel only — X caps at 4 per post, and Substack Notes start to feel cluttered

For a sequence, briefly sketch what each slot carries (e.g. "slide 1: the claim; slide 2: the contrast; slide 3: the landing data") before moving to Step 6. This sketch feeds the prompts.

### Chart is always one of the visual options

**Always include a chart spec as one of the 3 visual options in Step 6** — never offer 3 AI image prompts. Charts render as crisp, on-brand visuals via the `charts/` module and consistently outperform generic AI illustrations for posts with any structural argument.

**Chart theme:** every chart and card for a post renders in the house theme, `--theme house`. It is Riso Ink, the look of the post pages: grey-green stock, near-black ink, a solid ink highlight, and mustard as the only second color. The renderer's default is still `legacy-navy` (the old dark navy and teal), so always pass `--theme house`. Never restyle a chart by hand, and never put hex colors in a spec.

**Chart size:** a post chart is a social export. Pass a `--size` preset, which is an exact frame with the spec's title, subtitle, source line, and the signature baked in. That file is the published image: it goes to LinkedIn, X, and the Substack Note, and it is the post's Open Graph image. The post page shows a themed copy without the baked-in title (see "Site variant" in Step 6).

| `--size` | Frame | Use it for |
|---|---|---|
| `social-wide` | 1600×900 | The default. One file that reads well on X, in a Substack Note, in a link preview, and on LinkedIn. |
| `social-square` | 1200×1200 | Every slot of a LinkedIn carousel. Also a single chart that is square by nature (a quadrant, a two-by-two grid of cards or radar panels) when LinkedIn is the surface that matters most. |
| `social-portrait` | 1080×1350 | A chart with many rows (a long `bar` or `stacked-bar`, a tall `flow`), or any chart for which the renderer prints `this chart is dense for a 1600x900 frame`. |

A post has one published file per slot, and every surface gets that file. If one network needs another shape, render the extra export to `charts/out/` (git-ignored) and name it on that variant's attach line. Don't add a second copy to `media/`: the post page shows every image in that folder.

Available chart templates (see `charts/README.md` for each data shape): `bar`, `stacked-bar`, `stat-compare`, `quadrant`, `line`, `radar`, `cards`, `feature-compare`, `grid-diff`, `flow` (horizontal or vertical), `timeline`, `article-card`, `quote-card`, `quote-classic`.

The chart should fit the post's actual argument. Some natural pairings:
- Single number / ranking → `bar`
- Two numbers contrasted → `stat-compare`
- Two-by-two framing → `quadrant`
- Two paths / before vs. after → `feature-compare`
- Old vs. new with overlap → `grid-diff`
- Process / pipeline / sequence → `flow`
- Trend over time → `line`
- Parts of a whole across categories → `stacked-bar`
- Several things scored on the same axes → `radar`
- The named parts of a framework → `cards`
- Events on a time axis → `timeline`
- Article-promo post (pointing readers to a published article) → `article-card`. In the house theme the title, the italic subtitle, and the logo and URL sit on the stock color, and the hero sits beside them in a plate (above them in a square or portrait frame), so no text lies on the photo. It replaces Substack's auto-card, so the canonical visual lives in the repo. Pass the hero via `--asset hero=<path-to-article-hero>`. The renderer only reads the hero. Never crop, re-encode, or replace the article's hero file: it is in use on social networks. If the essay has a chart that carries its argument, that chart is the other good promo visual: see "A chart from one of your essays" in Step 6.
- Internet / personal quote (yours or someone else's tweet/post) when no clean source screenshot is available → `quote-card` (the quote in the display face under a large mustard quote mark, with the name and `@handle` under a rule). The avatar shows only when you pass `--asset avatar=<path>`; use `web/img/headshot.jpg` for your own quotes.
- Famous / editorial quote (historical, classic literature, Stanford-commencement-style) → `quote-classic` (the same frame with the quote in the italic serif, and the name and an optional source line under the rule). No avatar.

**If no existing template fits the argument,** add a new template to `charts/` rather than dropping the chart option. Use AskUserQuestion to confirm: "Add a new `<name>` template to `charts/`" vs. "Use a different existing template." Include a one-paragraph sketch of the proposed template (data shape + visual layout) so the user can decide.

For a chart spec, produce the JSON payload inline in the conversation alongside the other two image prompts so the user sees all three options together, and say which `--size` you plan to use. The payload always includes the `template` key. If the user picks the chart, render it via the `charts/` module before saving (see "Chart rendering" in Step 6).

## Step 6: Generate image prompts (or chart spec)

Two modes depending on Step 5. Single-image mode is the default; sequence mode produces one prompt per slot.

### Single-image mode (default)

Produce **3 image prompts** as alternatives for one slot — user picks one. If you decided above to offer a chart, the 3 options become: 1 chart spec + 2 AI image prompts.

#### Three different visual approaches

Each prompt should target a **different image type** from the taste profile:
1. **Screenshot or evidence-based visual** — if the source material came from a URL (especially a tweet, LinkedIn post, or article), the FIRST option should be a **screenshot suggestion** instead of a generation prompt. Describe exactly what to screenshot (the tweet, the article headline, the key quote), specify dark mode if it's a Twitter/X screenshot, note whether to crop to a specific section or capture full-width. If the source isn't screenshot-worthy, replace this with a third generation prompt. If the post has two or more sources, make this option a **source carousel** instead: one screenshot per source, listed slot by slot with what to capture for each. If the user picks it, switch to sequence mode and save the screenshots as `image-1.webp` through `image-N.webp` in the order the post mentions the sources.
2. **Diagram or infographic** — visualize a framework, comparison, or data point from the post. If a renderer template can draw it, it is the chart option, not this one: a rendered chart has correct text, the house colors, and a themed copy on the site, and an AI-drawn diagram has none of those. Prompt a diagram only for a shape no template draws. Brief it in Riso Ink, so it sits on the post page and next to the house charts in a feed: a flat, light grey-green paper ground (`#e7e9dd`), near-black ink (`#141812`) for every line, shape, and label, and mustard (`#98802c`) for one or two marks. No other color, no dark panel, no gradients, and no blue, teal, cyan, or navy. Keep labels few and large, because image models misspell text.
3. **AI-generated conceptual illustration** — for the abstract concept in the post. A photograph-style image of a present-day scene or object, not a stylized graphic. Light or dark is free, because the post page frames every image on a card. Ask for a warm or neutral grade with no blue, teal, or cyan cast, and no navy "technology" background. Nothing antique, vintage, or steampunk. No text in the image, no split-layout banners, no floating 3D icons, no bright pastels.

`style/taste.md` still describes what past post images looked like. Where it names navy and teal for your own diagrams, this section wins.

#### Show prompts and iterate

Present the 3 prompts to the user using AskUserQuestion with options:
- "All good" — proceed to save
- "Revise prompts" — user provides feedback
- "Skip images" — save post without image prompts

If revising, iterate until approved.

### Sequence mode (multi-image posts)

Produce **exactly N prompts — one per slot, in narrative order.** No 3-alternative ceremony per slot; a sequence is already a larger commitment and each slot needs a clear role, not three options. User reviews all N prompts together and targets revisions by slot index.

Each prompt must explicitly name its role in the sequence — e.g. "Slide 1/4 — the opening claim," "Slide 2/4 — the contrast setup," "Slide 4/4 — the landing number." Slots should build on each other visually (consistent palette, consistent type treatment) unless a deliberate visual shift is part of the argument.

#### Sequence mixing

A sequence can mix types (e.g. slot 1 is a screenshot, slots 2-3 are diagrams, slot 4 is an illustration). Don't force the same type across every slot — the right tool per beat wins. The constraint is narrative coherence, not visual uniformity.

#### Show prompts and iterate

Output all N prompts as regular text in the response, clearly labeled by slot, then use AskUserQuestion:
- "All good" — proceed to save
- "Revise slot X" — user names the slot and provides feedback in notes
- "Skip images" — save post without image prompts

If revising, regenerate only the named slot(s), re-output the full sequence, and ask again. Iterate until approved.

### Chart rendering

When rendering a chart (single-image mode or as one slot of a sequence), save the spec in the post's `media/` folder and render the published image from it, in the house theme at a social size. The spec and its output share one base name. The chart that fills slot N is `image-N.webp`, so its spec is `image-N.json`. Settle the post directory first (Step 7, items 1 to 3), because the files and the map entry below use its name:

```bash
node charts/render.mjs \
  --data content/posts/YYYY/MM/DD-slug/media/image-N.json \
  --output content/posts/YYYY/MM/DD-slug/media/image-N.webp \
  --theme house --size social-wide
```

Run it from the repo root. Swap `social-wide` for `social-square` or `social-portrait` by the table in Step 5. Don't pass `--width`, `--height`, or `--scale` with a size preset: an explicit value replaces the preset's frame. A render takes about 5 seconds and needs network access for the fonts.

Rules for the spec:

- It always includes the `template` key. The command above reads the template from it, and a chart can only be re-rendered later if its spec is findable and names its template.
- `title`, `subtitle`, and `caption` or `source` are what a reader sees: the social file has them baked in, and the post page sets them as text around the chart. Write the title as the chart's claim and put where the numbers come from in `source`.
- No hex colors. Where a spec takes a color, name a role (`accent`, `rest`, `rest2`, `ink`, `dim`) or leave it out and let the theme pick. One highlighted item per chart.
- Add an `alt` key: one sentence on what the chart shows and what it means. The post page uses it when the post has no `media_descriptions` entry for the image.

Read the rendered file before you show it to the user. If the renderer prints `this chart is dense for a 1600x900 frame`, render it again at a taller preset.

Cards use the same theme and sizes. They need `--template` only if the spec has no `template` key, but passing it does no harm:

```bash
# Article promo card. The hero is only read.
node charts/render.mjs --template article-card \
  --data content/posts/YYYY/MM/DD-slug/media/image-N.json \
  --asset hero=content/articles/YYYY/MM/DD-article-slug/media/hero.jpg \
  --output content/posts/YYYY/MM/DD-slug/media/image-N.webp \
  --theme house --size social-wide

# Quote card. Leave out --asset for a card with no avatar.
node charts/render.mjs --template quote-card \
  --data content/posts/YYYY/MM/DD-slug/media/image-N.json \
  --asset avatar=web/img/headshot.jpg \
  --output content/posts/YYYY/MM/DD-slug/media/image-N.webp \
  --theme house --size social-wide
```

#### Site variant (charts only)

The published file is never changed after it is posted. The post page and the Posts list show a themed copy instead, rendered into `media/site/` by `web/charts.py`: the same chart in the house theme, laid out at the width the page shows it, with no title or signature in the image. The page sets the title, subtitle, and source line as text, and adds a data table for `bar`, `line`, `stacked-bar`, `radar`, and `stat-compare`.

A post chart gets a site variant only when `charts/spec-map.yaml` lists it. For posts, a spec with the same base name is not enough (it is for articles). After the published file is rendered:

1. Add one line under `posts:` in `charts/spec-map.yaml`, in date order with the other entries, and change nothing else in the file. The key is the post directory below `content/posts/` plus the image file name:

   ```yaml
     YYYY/MM/DD-slug/image-N.webp: {spec: image-N.json}
   ```

2. Render the variants for this post:

   ```bash
   uv run python web/charts.py --only DD-slug
   ```

   It writes `media/site/image-N.<hash>.webp` and `media/site/image-N.<hash>.n.webp` (the phone layout; a `timeline` has none and scrolls sideways).
3. Confirm: `uv run python web/charts.py --check` must print `All chart variants are current.` and list nothing as stale.

Cards (`article-card`, `quote-card`, `quote-classic`) get no site variant and no entry in the map. The post page shows the published card as it is.

If the spec changes after this, render the published file again only if the post has not gone out yet, then run `uv run python web/charts.py` again: a changed spec makes the variants stale, and the build then shows the published image with a warning.

#### A chart from one of your essays

When a post reuses a chart from an essay (the usual visual for an article-promo post), don't render a new one. Copy the essay's published file into the post's `media/` folder byte for byte (`cp`, same file name), and point the map at the essay's spec by its path from the repo root:

```yaml
  YYYY/MM/DD-slug/<name>.webp:
    spec: content/articles/YYYY/MM/DD-article-slug/media/<name>.json
```

Then run `uv run python web/charts.py --only DD-slug` and the `--check` as above. The post page shows the chart in the house theme, and the essay keeps its own world.

### Prompt format

Write each prompt as detailed natural language (for Nano Banana or similar generators). Each prompt should be 2-4 sentences covering:
- Subject and composition
- Visual style and mood
- Color palette
- What text (if any) should appear in the image
- What to avoid (reference taste.md anti-patterns)

End each prompt with a **specs line** in this format:
`Format: [width]x[height]px ([aspect ratio]) · [file type]`

### Image dimensions

Posts appear on LinkedIn, X, Substack Notes, and the personal website. Use these defaults for images the renderer does not make (rendered charts and cards take their size from `--size`):

| Image type | Dimensions | Ratio | Format | Notes |
|-----------|-----------|-------|--------|-------|
| **AI illustrations** | **1440×900px** | 16:10 | PNG or JPG | Landscape works on every network, and the Posts list crops it only slightly. |
| **Diagrams/infographics** | **1200×1200px** | 1:1 | PNG | Sharp text, no compression artifacts. The Posts list cuts the top and bottom of a square, so keep the point of the diagram in its middle band. |
| **Screenshots** | native resolution, crop to content | — | PNG | Lossless |

How the site shows a post image:

- **Post page:** the whole image, uncropped, in a frame beside the text, with a link to the full-size file. With three or more images, the first is whole and the rest are 4:3 tiles cropped with `object-fit: cover` (unless one of them is a chart).
- **Posts list and topic pages:** the first image as a 16:9 thumbnail, cropped with `object-fit: cover`, about 290 px wide on a desktop. The newest post leads the Posts list with its image near its own shape (between 1.2:1 and 2.8:1). A chart with a site variant shows that variant here.
- **Homepage:** the latest posts as text only.
- **Open Graph:** the first image file, whole.

**Important**: Keep the main subject **centered with breathing room**, because the list thumbnail cuts a square or portrait image to 16:9.

For a sequence, pick a dimension per slot and keep it consistent across the sequence unless the argument demands otherwise — a LinkedIn carousel with mixed aspect ratios reads as sloppy. Default to 1200×1200 square for carousels (LinkedIn renders all carousel images at the same crop).

Override the defaults when the content demands it (e.g., a tall flowchart might need 1080×1350 portrait).

## Step 7: Save all artifacts

1. Generate a slug from the canonical post's opening line: first 5-8 words, lowercased, hyphenated, max 50 chars.
2. Compute the post directory path: `content/posts/YYYY/MM/DD-slug/` using today's date — `DD` is the zero-padded day; the slug carries no date prefix (`YYYY/MM` come from the path and the frontmatter `date:`).
3. If the directory already exists (rare, but possible if re-running), append `-2`, `-3`, etc. to the slug.
4. Create the directory and write the following files:

### 7a. `post.md` — canonical site version

```markdown
---
date: YYYY-MM-DD
post_type: original
authored: true
post_url: ""
x_url: ""
substack_note_url: ""
tags: [tag1, tag2, tag3]
source_urls:
  - [url1]
angle: [one-line description of the chosen angle]
template: [short-form | long-form | article-reaction]
lane: ""             # subject lane, see style/growth.md: robotics | science-medicine | builder-tools | europe-industry | human-story | ...
type: ""             # post type: launch-explainer | counter-take | quote-post-with-clip | one-number-chart | first-person | ...
visual: ""           # source-video | quoted-clip | quoted-chart | paper-figure | screenshot | text-only | own-recording
opener: ""           # number | quote | scene | plain-claim | question
link_placement: end-of-body   # LinkedIn A/B test finished, decided 2026-11-02: source link at the end of the body
found_via: ""        # scan | digest | joao
post_hour: ""        # Europe/Lisbon hour of the LinkedIn post, filled in after posting
---

[the canonical post body, exactly as approved]

**Hashtags:** #Tag1 #Tag2
```

**For sequence posts (2+ images):** append a `## Media` section after the hashtags line with one markdown reference per image, in sequence order. This matches the scraper's existing convention. The post page does not read it: it shows every image file in `media/`, in file-name order, so name the files in the order they should appear.

```markdown
**Hashtags:** #Tag1 #Tag2

---

## Media

![image-1.webp](media/image-1.webp)

![image-2.webp](media/image-2.webp)

![image-3.webp](media/image-3.webp)
```

Single-image posts don't need the `## Media` section: the builder picks up the first image in `media/` as the list thumbnail and the Open Graph image, and shows it beside the text on the post page.

Notes:
- `authored: true` distinguishes this from scraped posts. The scraper will respect this flag and only update engagement counts, never overwrite the body.
- `post_url` starts empty — fill in with the LinkedIn permalink after posting manually.
- `x_url` starts empty — fill in with the X permalink after posting.
- `substack_note_url` starts empty — fill in with the Substack Note permalink after posting.
- `found_via` is where the topic came from: `scan` (watchlist scan), `digest` or `joao`. `post_hour` starts empty; fill in the Europe/Lisbon hour of the LinkedIn post after posting. Both feed the weekly review in `style/growth.md`.
- `source_urls` — omit if the post has no external sources.
- `tags` — lowercase tags extracted from the hashtags or the topic (match `site.yaml` topics where relevant).

### 7b. `linkedin.md` — LinkedIn paste-ready variant

```markdown
# LinkedIn post — [slug]

Paste this directly into LinkedIn's composer. Zero emojis, 0 to 2 hashtags at the end.
The source URL goes on the last line of the body (`link_placement: end-of-body`, decided 2026-11-02).

---

[LinkedIn variant body, exactly as approved]

[optional one-line framing, such as "Source:" or "Full piece:"]
[external URL]

[0 to 2 hashtags, or none]

---

**Attach image:** media/image-1.webp

---

**After posting:** copy the LinkedIn permalink and paste it into `post.md` as `post_url:`.
```

**For sequence posts (2+ images):** replace the single-image attach line with a carousel attach block:

```markdown
**Attach as a carousel (in order):**
- media/image-1.webp
- media/image-2.webp
- media/image-3.webp

LinkedIn renders 2+ images as a swipeable carousel. Order matters — image-1 is the feed thumbnail, and readers swipe left in sequence.
```

If the post has no image, omit the attach block entirely. If the post has no external URL, omit the framing and URL lines. For multiple sources, write `Sources:` and then one URL per line, in the order the post mentions them.

### 7c. `x-thread.md` — X paste-ready variant

```markdown
# X post — [slug]

Paste into X manually. No hashtags.

---

**Main post:**
[long-form body — first 1-2 lines must earn the unfold]
*Attach: media/image-1.webp*

**Reply (link, only if the canonical post has an external URL):**
[optional 1-line framing]
[external URL]

---

**After posting:** copy the X permalink (of the main post) and paste it into `post.md` as `x_url:`.
```

If the post has no external link, omit the **Reply** block entirely — output a single **Main post** block only.

For multiple sources, use one reply block per source, labeled **Reply 1 (to main post):**, **Reply 2 (to reply 1):**, and so on, one URL each, in the order the post mentions them.

**Image rules:**
- **Single-image post:** attach `media/image-1.webp` to the main post. Use `*Attach: media/image-1.webp*` as an italic line directly under the body.
- **Multi-image post (2-4 images):** X allows up to 4 images per post — attach all of them to the main post on one `*Attach:*` line, comma-separated. The first image carries the timeline thumbnail; the rest reveal on tap.
- **5-9 images:** X doesn't fit this cleanly — pick the 1-4 strongest, note the rest are LinkedIn-carousel-only.

If a thread is genuinely warranted (rare — see X variant section above), use sequential `**Tweet 1:**`, `**Tweet 2:**` blocks with each tweet's attach line directly underneath.

### 7d. `substack-note.md` — Substack Note paste-ready variant

```markdown
# Substack Note — [slug]

Paste into Substack Notes (substack.com/notes). 250 to 299 characters, no emoji, no tags, no Substack link.

---

[Substack Note body: 250 to 299 characters, source URL at the end of its paragraph only if needed]

Character count: [N]

---

**Attach image:** media/image-1.webp

---

**After posting:** copy the Note URL and paste it into `post.md` as `substack_note_url:`.
```

**For sequence posts (2+ images):** replace the single-image attach line with an inline attach block:

```markdown
**Attach inline (in order):**
- media/image-1.webp (primary — shown above the fold)
- media/image-2.webp
- media/image-3.webp

Substack Notes supports multiple inline images. Paste the text first, then drag each image in at the cursor position where it should appear in the flow. If you want all images at the top (simplest), drag them in as a block before the first paragraph.
```

If the post has no image, omit the attach block entirely.

### 7e. `image-prompts.md` — if images were generated

**Single-image mode (3 alternatives, user picked one):**

```markdown
# Image Prompts

## Option 1: [type — e.g., "Screenshot of source tweet"]
[prompt or screenshot instructions]

## Option 2: [type — e.g., "Diagram"]
[prompt]

## Option 3: [type — e.g., "AI illustration"]
[prompt]
```

**Sequence mode (N slots, one prompt per slot):**

```markdown
# Image Prompts — sequence

## Slide 1/N: [role — e.g., "the opening claim"]
[prompt]

## Slide 2/N: [role — e.g., "the contrast setup"]
[prompt]

## Slide 3/N: [role — e.g., "the landing data"]
[prompt]
```

The final image file written to `media/` for each slot should be named `image-1.webp`, `image-2.webp`, ..., `image-N.webp` in the same order as the slides appear here.

If the user skipped images, omit this file entirely.

### 7f. Chart specs (if a chart was chosen)

Chart JSON spec and rendered `.webp` go in the post's `media/` subdirectory (already created when rendering in Step 6), with one base name (`image-N.json` next to `image-N.webp`) and the `template` key in the spec.

For a chart (not a card), three more things exist after Step 6, and all of them are committed with the post: the line under `posts:` in `charts/spec-map.yaml`, and the two site variants in `media/site/`. Check before you finish:

```bash
uv run python web/charts.py --check
git status --short content/posts/YYYY/MM/DD-slug charts/spec-map.yaml
```

The check must print `All chart variants are current.` If it lists the post as stale, run `uv run python web/charts.py --only DD-slug`.

## Step 8: Confirm completion

Tell the user:
- **Site canonical post saved:** `content/posts/YYYY/MM/DD-slug/post.md`
- **LinkedIn variant:** `content/posts/YYYY/MM/DD-slug/linkedin.md` — paste into LinkedIn's native composer
- **X variant:** `content/posts/YYYY/MM/DD-slug/x-thread.md`: João pastes it into X by hand
- **Substack Note variant:** `content/posts/YYYY/MM/DD-slug/substack-note.md` — paste into substack.com/notes
- If image prompts: `image-prompts.md` in the same directory. Generate each image and save to `media/` as `image-1.webp` (single-image posts) or `image-1.webp` through `image-N.webp` in sequence order (multi-image posts).
- If a chart was rendered: the published file (`media/image-N.webp`, house theme, with the size you used), its spec, the new line in `charts/spec-map.yaml`, and the site variants in `media/site/`. Say that the published file is the one to upload everywhere and that it must not change after posting.
- Remind: "After posting on each surface, fill in `post_url:`, `x_url:`, and `substack_note_url:` in `post.md` frontmatter."
- Remind: "To publish the site post: `bash scripts/pipeline.sh --skip-scrape`"
- Remind: "Later runs of the scraper will pick up engagement counts (reactions, comments) from LinkedIn and merge them into this post automatically — no duplicate will be created because `authored: true` is set."
- Suggested posting order: site (auto-deployed via pipeline) → LinkedIn (broadest cold reach) → X (parallel cold reach) → Substack Note (warm conversion to subscribers).
