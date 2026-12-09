---
argument-hint: [topic, thesis, or source URLs]
description: Write a long-form article for the website, with image prompts and a world
allowed-tools: AskUserQuestion, WebFetch, WebSearch, Write, Read, Glob, Edit, Bash
---

Write a long-form article based on the user's input, following the established article style.

## Arguments

`$ARGUMENTS` contains free text: URLs, notes, topics, theses, or any combination. Parse it to separate:
- **URLs**: anything starting with `http://` or `https://`
- **Text notes**: everything else (topic, thesis, angle, raw material)

If `$ARGUMENTS` is empty, use AskUserQuestion to ask what the article is about.

## Step 1: Gather source material

1. Read `style/article_style.md` from `style/`. This is the long-form style supplement.
2. Read `style/writing_style.md` from `style/`. This is the primary style authority for voice, tone, and language rules.
3. Read `style/profile.md` from `style/`. This provides vocabulary, topic expertise, and voice patterns.
4. Read `style/taste.md` from `style/`. This is the visual taste profile for image prompts.
5. If URLs were found in the arguments:
   - Fetch each URL using WebFetch
   - Extract: headline, author, main argument, notable quotes, data points
6. Summarize all source material in a brief internal note (do not show to user yet).

## Step 2: Research

If the topic would benefit from supporting data or citations:
1. Use WebSearch to find 3-5 relevant sources: industry reports, academic studies, data points, expert opinions
2. Fetch the most promising results with WebFetch
3. Extract key findings, statistics, and quotable insights
4. Note the sources for inline citation in the article

Articles should be grounded in evidence where possible. The voice is practitioner-first, but data strengthens the argument.

## Step 2.5: Identify the target audience

The audience shapes angle, depth, vocabulary, and visual choices. If the user's notes already specify an audience (e.g., "for engineering leaders", "for PMs"), use it and skip the question.

Otherwise, use AskUserQuestion with these options:
- **Engineering leaders / technical decision-makers** — CTOs, VPs Eng, staff+ engineers. Assume technical depth, skip the 101, lead with architectural tradeoffs and failure modes.
- **Product & business leaders** — PMs, founders, execs. Frame in outcomes, use metaphors over jargon, fewer code details.
- **Generalists / curious professionals** — mixed backgrounds. Explain more, use analogies, avoid unexplained acronyms.
- **Mixed / broad audience** — default LinkedIn reach. Write for the smart non-specialist; technical asides in context, never as the centerpiece.

Remember this choice — it informs angles (Step 3), depth (Step 4), and visuals (Step 5).

## Step 2.6: SERP reality check

Before proposing angles, do a quick SERP read for the topic. The goal is **not** to pick the angle by what ranks — it's to make sure the angle isn't accidentally indistinguishable from what's already on page 1.

1. Pick 1–3 likely search queries a reader interested in this topic might type. Frame them as the reader would, not as the author. Calibrate vocabulary to the audience from Step 2.5.
2. Use WebSearch on each query. Skim the top ~10 results.
3. Capture, in an internal note (not shown to the user yet):
   - **Dominant format**: listicle, how-to, explainer, comparison, opinion essay, case study, news. Which formats own the SERP?
   - **Recurring framings**: what angle does almost every result take? Where do they all agree?
   - **Format gap**: what shape of piece is *missing*? (e.g. all listicles, no opinion piece; all how-tos, no skeptical take.)
   - **Proof gap**: what concrete evidence, examples, or numbers do top results lack?
   - **People Also Ask / related questions** if visible — surface them as candidate FAQ entries later (Step 6 will emit FAQPage JSON-LD if you include a `## FAQ` section).

Carry this into Step 3. The angle should either fill a real gap (format or proof) or earn its place by being a sharper, more specific take than the SERP consensus. If every top result already says what you were going to say, the angle is wrong — pick a different one.

This is a sanity check, not an SEO playbook. Don't warp the voice to match SERP norms; warp the *positioning* so the piece is genuinely additive.

## Step 3: Propose angles and structure

Based on the source material, text notes, research, and the target audience from Step 2.5, propose **2-3 angles** for the article. Each angle should:
- Be 2-3 sentences describing the thesis and approach
- Map to recurring topics from profile.md
- Represent genuinely different perspectives
- Land with the chosen audience — pick a thesis they'll care about, framed in their vocabulary

Use AskUserQuestion to present the angles.

After the user picks an angle, propose a **section-by-section outline**:
- Title + subtitle
- 4-7 section headers with 1-sentence description each
- Expected length range (e.g., "~2,000 words, 8 min read")

Present the outline with AskUserQuestion. Options:
- "Looks good" — proceed to draft
- "Needs changes" — user provides feedback on structure
- "Try different angles" — go back to angle selection

Iterate until the outline is approved.

## Step 3.5: Plan internal links

After the outline is approved and **before drafting**, identify 2–4 candidate internal links the article should weave in naturally. Internal linking is one of the cheapest discoverability levers and is much harder to retrofit cleanly.

1. **Scan existing articles**: list all non-draft article slugs and titles from `content/articles/YYYY/MM/*/article.md`. Glob is fine. For each, read the title and subtitle from frontmatter — that's enough to judge thematic fit.
2. **Scan recent posts**: glob `content/posts/YYYY/MM/*/post.md` from the last ~12 months. Many short-form posts contain the seed of an idea this article expands on; linking back gives them a second life.
3. **Check for matching topic pages**: read `config/site.yaml` `topics:` list. If the article fits one (or two), the topic page is a natural cross-link.
4. **Pick 2–4 candidates** with a one-sentence reason each. Favor links that:
   - Expand on a claim made in passing in this article (so the link adds something the reader will actually click)
   - Connect to a piece on the *same* theme that approaches it differently (cluster signal)
   - Point to a topic page when this article belongs to a recurring theme

**Decide where each link belongs in the outline.** Specify section + anchor phrase. The link should fit a sentence the article would naturally write — never bolt one on for SEO.

**Skip if the article is genuinely standalone.** A link that has to be forced is worse than no link at all. Two strong internal links beat four weak ones.

Carry the chosen links + their anchor placements into the draft prompt — the writer should reach for them as it goes, not retrofit them at the end. External citations (the 3–5 source links from Step 2) are separate; this step is only about *internal* linking.

## Step 4: Draft the article

### Style hierarchy

1. `writing_style.md` — primary authority for voice, tone, language rules
2. `article_style.md` — long-form-specific patterns (section headers, citations, pacing, opening/closing patterns)
3. `profile.md` — vocabulary, rhetorical devices, topic-specific angles

Where any conflict exists, writing_style.md wins. article_style.md supplements, never overrides.

### Writing rules

Follow `article_style.md` for:
- Opening pattern: scene, thesis, or provocative question (never a generic framing)
- Section headers: short, thematic, questions or declarations (never "Introduction" / "Conclusion")
- Closing pattern: return to the opening, reframe with everything the reader now knows
- Citations: inline, conversational, 3-5 sources
- Pacing: let sections breathe, alternate analytical paragraphs with punchy emphasis beats

Follow `writing_style.md` for:
- Zero emojis
- No em dashes, no hyperbole, no corporate speak
- Plain words over fancy ones
- Trust the reader

Follow `profile.md` for:
- Vocabulary: use the "Use naturally" words, avoid the "Avoid" words
- Rhetorical devices: "both things are probably true", implicit comparison, explanatory cascade
- Topic-specific angles and framing

### Calibrate depth to audience

Use the audience from Step 2.5:
- **Engineering leaders**: assume technical literacy; skip 101-level explanations; go deeper on tradeoffs, specific implementations, failure modes. Code and architecture allowed.
- **Product & business leaders**: frame in outcomes, not implementation. Analogies for technical concepts. Jargon only when defining it. Heavier on "why it matters."
- **Generalists**: define technical terms on first use. Prefer concrete stories over abstractions. Analogies carry the explanation.
- **Mixed**: lead with the broadly accessible frame. One or two technical asides for specialists are fine — don't lose the generalist reader.

### AI-tell audit pass (quick first pass)

Before showing the draft, audit the full article against the AI-tell catalogue in `.claude/commands/humanize.md` (the `/humanize` skill) and fix what you find in place. Long-form gives tells more room to accumulate, so this matters more here than in a short post. It's a cleanup read, not a content edit — don't restructure the argument or touch the evidence. It does **not** replace the full `/humanize` pass that runs after the draft is approved (see "Run the full /humanize pass" below); it just keeps the draft you show the user already mostly clean.

Watch especially for the tells the style guides don't already name: trailing `-ing` "analysis" clauses ("…, underscoring the broader shift"), copula avoidance ("serves as", "plays a pivotal role in"), synonym cycling across a long section, and false ranges. Em dashes, hyperbole, signposting ("now let's turn to"), and generic conclusions ("key takeaways") are already banned — confirm none crept in.

Most important for long-form: the **cadence tells**, which are judged by *density across the whole piece*, not per sentence. Count them — antithesis/staccato cadence ("The model was fine." / "Also useless on a Monday."), aphorism-formula section closers ("One compounds the moat. The other borrows against it."), anaphora ("It coordinates… It handles… It recovers…"), and rule-of-three/five stacking. Each is a signature in ones and twos and a tic in dozens. A long article with N sections is exactly where these pile up unnoticed; if every section closes on a balanced aphorism, thin them to the strongest one or two.

**Preserve the deliberate signature moves** (see the Preserve list in `humanize.md`): the "same X, completely different Y" contrast, earned closing tricolons, single-line emphasis beats, and the reframe ending. The closing pattern depends on these — don't flatten them.

This audit is internal and runs every draft. It's distinct from the external critique prompt in Step 7, which is a second-opinion pass on substance and argument.

### Show draft and iterate

Output the full draft as regular text between horizontal rules (`---`). Then use AskUserQuestion with options:
- "Looks good" — proceed to image prompts
- "Needs changes" — user provides feedback
- "Rewrite section [N]" — user specifies which section needs work
- "Scrap and start over" — back to Step 3

Continue iterating until approved.

### Run the full /humanize pass (mandatory, after approval)

Once the draft is approved ("Looks good"), run the full `/humanize` skill on the **article body** before moving on to images and saving. Don't rely on the inline first-pass audit above — the full skill adds a second audit pass that re-reads the rewrite as a fresh submission (catching tells introduced while fixing others) plus a written change report. Long-form is exactly where residual cadence tells survive a single pass.

- Invoke the `humanize` skill (via the Skill tool) with the approved article body as input (body only — never frontmatter).
- If it returns changes, adopt the cleaned text as the new body before saving in Step 6.
- If it comes back clean, the approved draft stands unchanged.
- Surface the humanize report to the user before continuing.

This is distinct from the external critique prompt in Step 7: `/humanize` is a voice/tell cleanup, the critique prompt is a second-opinion pass on substance. This gate is a standing user preference — the inline pass is a first read, the full `/humanize` two-pass + report is mandatory.

## Step 5: Decide whether the article needs images or charts

Every article visual is either a **chart** (rendered from data via `charts/`) or an **AI-generated image** (prompt for a separate diffusion pass). Choose per visual.

**Charts beat images when the visual communicates concrete structure or data:**
- A number-heavy comparison (funnel %, before/after, two headline stats)
- A 2×2 framing, quadrant, or ranking
- A trend over time (single or multi-series)
- A pipeline, workflow, or architecture (horizontal flow, vertical flow, stacked tracks)
- A timeline of events (by time of day or by date)

**AI images beat charts when the visual is:**
- A hero / mood setter
- An abstract metaphor with no structured data
- A scene or illustration

**Always generate a hero.** Hero is nearly always an AI image (it's the mood piece), but if the article's thesis is a single chart-like shape (e.g. one stat contrast that carries the whole piece), the chart can be the hero.

### Available chart templates

Before proposing a section visual, scan `charts/templates/` and consider if any fit:

- `bar` — descending / ascending categorical comparison, funnel
- `stat-compare` — two big numbers with an arrow (access vs maturity, before vs after)
- `quadrant` — 2×2 framing with labeled regions
- `line` — multi-series trend over time
- `flow` — horizontal or vertical pipeline with optional parallel tracks, gate labels, highlighted stage (set `orientation: "vertical"` for narrow columns / vertical reading)
- `timeline` — stacked tracks with point or span events along a time-of-day or date axis

If a planned section visual maps to one of these, generate a **chart spec** (see Step 5b).

**If the visual doesn't fit any existing template:** describe the diagram you want, and surface it to the user with AskUserQuestion:
- Options: "Add a new `<name>` template to `charts/`" · "Fall back to AI image prompt" · "Drop the visual"
- Include a one-paragraph sketch of the template (geometry, data shape, sample JSON). Do not silently fall back to an AI image without asking — the whole point of `charts/` is to grow as patterns repeat.

**Skip the visual when:**
- The article is mostly personal narrative
- The diagram would feel forced

**Match visuals to audience (Step 2.5):** engineering audiences often value technical diagrams (flow, architecture, timeline); business audiences prefer outcome-framed comparisons (stat-compare, bar, quadrant); generalists lean on narrative hero images over technical diagrams.

## Step 5b: Generate chart specs and image prompts

For each visual decided in Step 5, produce **either** a chart spec (if it maps to a template) **or** an image prompt (if it's mood/metaphor).

### Chart specs

For each chart, save a JSON spec to `content/articles/YYYY/MM/DD-slug/media/<name>.json`. The JSON must set `template` to the template name and match the shape documented in `charts/README.md`.

**Spec hygiene (required):** the spec and its output share one base name (`media/<name>.json` renders to `media/<name>.webp`), and the spec always includes the `template` key. A chart can only be re-rendered later if its spec is findable and names its template.

**Chart theme:** the renderer has one theme today, the legacy dark navy and teal. Essay pages show each chart as a framed plate on the world's reading surface. Theming charts per world is planned but not built yet (see `design/chart-plan.md`), so don't override colors in the spec to imitate the essay's world.

Default dimensions when rendering (`charts/README.md` has a sample command for each template):
- `flow` horizontal — `--width 1800 --height 620`
- `flow` vertical — `--width 1200 --height 900`
- `timeline` — `--width 1800 --height 620` (shorter if few tracks)
- `bar` / `line` — `--width 1600 --height 900`
- `stat-compare` — `--width 1600 --height 900`
- `quadrant` — `--width 1600 --height 900`

After saving each spec, render it:

```bash
node charts/render.mjs \
  --template <name> \
  --data content/articles/YYYY/MM/DD-slug/media/<name>.json \
  --output content/articles/YYYY/MM/DD-slug/media/<name>.webp \
  --width <w> --height <h>
```

Reference the rendered `.webp` in the article body as a standard markdown image.

**If a section visual has no matching template**, do NOT silently fall back. Surface it to the user with AskUserQuestion:
- "Add a new `<name>` template to `charts/`" — describe the proposed geometry, data shape, and sample JSON in the question body
- "Fall back to an AI image prompt" — generate a prompt instead
- "Drop this visual" — skip the section image entirely

### AI image prompts

Generate prompts following the visual taste profile from `taste.md`.

### Website image specs

All article images display on the site at **720px content width** (2x retina = 1440px). Thumbnails are cropped via `object-fit: cover` at various ratios (the 16:10 plate on the homepage and the essay hero, square picker thumbnails on the homepage, full-width × 220px archive cards). To work everywhere, **keep subjects centered with breathing room for cropping**.

| Image type | Dimensions | Ratio | Format | Usage |
|-----------|-----------|-------|--------|-------|
| Hero image | **1440×900px** | 16:10 | PNG or JPG | Essay page plate, homepage world plate and picker thumbnail, archive card thumbnail |
| Section diagram | **1440×900px** | 16:10 | PNG | Inline content image, sharp text |
| Square diagram | **1200×1200px** | 1:1 | PNG | When content demands square (flowcharts, comparisons) |

### Hero image prompt
- Should capture the article's core tension or theme
- Dimensions: **1440×900px (16:10)** — 2x retina for 720px display, crops cleanly for all thumbnail contexts
- **Heroes are NOT bound by any site or chart palette.** Charts come out in the renderer's legacy dark navy and teal theme, and AI-prompted section diagrams follow taste.md. The hero is the mood piece for the article. Choose palette and lighting that serve the concept.
- **The hero is permanent once the essay is published.** It is in use on social networks after that, so it is never regenerated, re-encoded, or replaced. Settle it while the essay is still a draft.
- **Default to cinematic photography, not painting.** The heroes that land on this site look like photographs or photo-real renders: architectural interiors, documentary-style scenes, real objects with real light. Think *The New Yorker* photo essays, Wired feature photography, Apple product-site art direction, Edward Burtynsky, Gregory Crewdson — a real place or object, shot with intent. Not an illustration of one.
- **Avoid language that invites painterly output:** "editorial painting," "painterly brushwork," "visible texture," "illustration," "digital painting," "artist's rendering." These consistently produce soft, watercolor-flavored images that read as generic AI art. Instead, write the prompt as a photograph: lens, lighting, camera distance, time of day.
- **Prompt scaffolding that works** (mix and match): photorealistic wide shot · architectural/interior photography · shallow depth of field · natural window light · golden hour · overhead perspective · long exposure · 35mm / 50mm / wide-angle · cinematic color grade · documentary style · muted saturation · matte finish (not glossy).
- **When the concept resists photography** (a metaphor with no physical referent), prefer a real object or scene that stands in for the idea over an illustration of the idea. A quiet workshop photographed at dawn beats a painting of industriousness.
- Inline section images (diagrams, comparisons, schematics) DO follow taste.md, which describes the legacy dark navy and teal diagram style. That palette is no longer the site's look: an essay page takes its colors from the essay's world (Step 5c) and shows the diagram as a framed plate. Only the hero is free.

### Section image prompts (1-2, if needed)
- Diagrams, infographics, or conceptual illustrations
- Dimensions: **1440×900px (16:10)** for illustrations, **1200×1200px (1:1)** for square diagrams
- Reference the specific section content they accompany

### Prompt format
Write each prompt as 2-4 sentences covering:
- Subject and composition (**keep subject centered** — thumbnails crop edges)
- Visual style and mood
- Color palette
- What text (if any) should appear
- What to avoid (reference taste.md anti-patterns)

End each prompt with: `Format: [width]x[height]px ([aspect ratio]) · [file type]`

### Show prompts and iterate
Present both chart specs and image prompts together with AskUserQuestion:
- "All good" — proceed to the world (Step 5c)
- "Revise" — user provides feedback on either
- "Skip images" — continue without images or charts

## Step 5c: Propose the essay's world

Every essay has a **world**: the look the homepage and the essay page give it. A world is a page palette, a reading-surface palette, one giant background word, a tag line, 6 to 9 floating objects, and optionally the hero cut into three depth layers. Values live in `config/worlds.yaml`; images live in `web/img/worlds/<key>/`. `design/tools/README.md` is the full procedure. Read it before this step.

The key is the slug you generate in Step 6 (the directory name without its `DD-` prefix), so `/publish` can rename the directory without breaking the world. Drafts render with their world too, so the draft review link shows it.

### Propose the values

Read `config/worlds.yaml` (the comment at the top explains each field) and propose one entry:

- **`word`**: one word, 4 to 9 letters, that names the essay's subject. No other world may use it. Check the existing entries.
- **`tag`**: a short line shown in the accent color above the title. Keep it about as long as the existing ones.
- **Page palette** (`ground`, `wordc`, `text`, `dim`, `accent`, `on`): `wordc` is a near-tone of `ground`. `accent` is also the menu page color, and `on` is the text color on it.
- **Reading palette** (`read`: `bg`, `text`, `dim`, `line`, `accent`): a dark world reads dark. A saturated or light world reads on warm paper.

Rules:

- No blue, teal, cyan, or navy anywhere in the palette.
- The file lists essays newest first, and the homepage shows the five newest together. The new ground and accent must look clearly different from the four newest existing entries. A near-copy of a neighbor's palette is a fail.
- The hero must stand out from the ground. If the hero file exists, look at it on the ground color. If only the prompt exists, judge from the prompt's palette and say that the check needs repeating once the hero is saved.
- Contrast (WCAG): `text` on `ground` at least 7:1, `dim` on `ground` at least 4.5:1, `accent` on `ground` at least 3:1, `on` on `accent` at least 4.5:1, `read.text` on `read.bg` at least 10:1, and `read.dim` and `read.accent` on `read.bg` at least 4.5:1. Compute every ratio with a short script. Don't estimate by eye.

Show the proposal as regular text: the word, the tag line, each color with its role, and the computed ratios. Then use AskUserQuestion:
- "Looks good": write it to `config/worlds.yaml`
- "Needs changes": user provides feedback
- "Skip the world": write nothing, and skip the image offer below

Iterate until approved. On approval, add the entry as the first one under `worlds:`, in the same format as the existing entries (quoted hex values, `read` on one line). Change nothing else in the file.

### Offer the images

The object sheet and the hero split are generated with Nano Banana 3 through `design/tools/gen_image.py`, then cut with `design/tools/cut_world.mjs`. Both steps cost money and need `GEMINI_API_KEY` in `.env`. Check that the key is set without printing it: `grep -q '^GEMINI_API_KEY=.' .env`. If the key is missing, don't offer generation. Say so, and continue with "If a part is skipped" below.

If the key is set, use AskUserQuestion, and state the cost in the question:
- "Object sheet and hero split" (about $0.20, or up to $0.40 with one retry each). Offer this only when the hero image file already exists.
- "Object sheet only" (about $0.05, or $0.10 with a retry)
- "Not now"

If the user accepts, follow `design/tools/README.md` from "Generate the object sheet" through "Verify":

- Keep prompts, raw generations, and check images in a scratch folder outside the repo.
- Pick seven concrete, present-day objects from the essay's subject, in colors that suit the palette. No blue, teal, or cyan objects.
- Look at the sprites on the ground color before you accept them. Regenerate once at most.
- Split the hero only when it has a clear subject and something nearer the camera. Otherwise mark it flat with `--flat`. A flat hero is a fine result.
- **The hero is read-only.** `gen_image.py` takes it as `--inp` and writes copies to the scratch folder; the plates go to `web/img/worlds/<key>/`. Never modify, move, re-encode, or replace the hero file. Under `content/`, this skill only creates files inside the new article's own directory. Run `git status --short content/` before and after the tools: the output must not change.

If the hero file doesn't exist yet, say that the split can run later, once the hero is saved to `media/`, with steps 4 to 6 of `design/tools/README.md`.

### If a part is skipped

The essay always renders. Tell the user which case applies:

- **Entry written, no images** (declined, or the key is missing): the page uses the configured palette, word, and tag line, with no floating objects and a flat hero.
- **No entry** ("Skip the world"): the page gets a default world, with a palette picked by a stable hash, a word taken from the title, no tag line, and no objects.

Either gap can be closed later with `design/tools/README.md`. `/publish` checks for it.

## Step 6: Save the article

1. Generate a slug from the title: key words, lowercased, hyphenated, max 60 chars
2. Create the directory: `content/articles/YYYY/MM/DD-slug/` — `DD` is the zero-padded day (e.g. `08`, `11`); the slug carries no date prefix, since `YYYY/MM` come from the path and the frontmatter `date:`
3. **Write a meta description** (140–160 characters) for the `description:` frontmatter field. This is what shows up in Google SERP snippets and link previews — it must earn the click on its own. Rules:
   - Distinct from the subtitle (different phrasing, different beat — they sit next to each other in the preview)
   - Lead with the punch, not throat-clearing ("Most teams… X. Here's why."), not "This article explores…"
   - Concrete enough that someone scanning a SERP knows what they're getting
   - No keyword stuffing, no clickbait, voice consistent with the article
   - Include 1–2 of the article's key terms naturally (queries it would plausibly rank for)
4. Save `article.md` with this format:

```markdown
---
title: "[Article title]"
subtitle: "[Subtitle]"
description: "[140–160 char meta description — earns the click in the SERP]"
date: [today's date, YYYY-MM-DD]
tags: [tag1, tag2, tag3]
substack_url:
hero_image:
reading_time: [computed from word count]
draft: true
---

[Full article content as approved]
```

**Optional — FAQ section for snippet eligibility.** If the article naturally answers 3+ recurring questions about its topic (often surfaced by the People Also Ask box in Step 2.6), add a `## FAQ` section near the bottom with `### Question?` H3s and a short paragraph answer under each. The build pipeline auto-emits FAQPage JSON-LD when it detects this pattern, which can earn rich-result placement. Don't fabricate questions to game it — the FAQ has to read as a genuine extension of the piece, not a tacked-on SEO tail.

4. Chart specs (`media/<name>.json`) and rendered `.webp` files are already saved from Step 5b. Include inline references (`![caption](media/<name>.webp)`) in the article body at the relevant sections.
5. If AI image prompts were generated, save them as `content/articles/YYYY/MM/DD-slug/image-prompts.md`:

```markdown
# Image Prompts

## Hero Image
[prompt]

## Section: [section name]
[prompt]
```

**Notes:**
- `substack_url` is left empty — fill in after publishing to Substack
- `hero_image` is left empty — fill in after generating and saving the image. If the world was proposed before the hero existed, check the saved hero against the world's ground color and decide on the depth-layer split then (`design/tools/README.md`, steps 4 to 6).
- `reading_time` is computed: word count / 230, rounded to nearest minute
- `draft: true` is set by default — new articles always start as drafts. They build at `/articles/drafts/<stable-token>/` only, not listed on home, archive, topics, RSS, or sitemap. Page is served with `noindex, nofollow` and the drafts tree is disallowed in `robots.txt`. Use this URL to share review links. To publish, run `/publish <slug-or-path>` (or remove the `draft` line manually and update the date).

## Step 7: Generate critique prompt for external review

Save a copy-pasteable critique prompt the user can take to another AI (ChatGPT, Claude.ai, Gemini) for a second-opinion review. This is the main defense against the polish-after-publish loop — catching weak spots while the draft is still a draft.

Write to `content/articles/YYYY/MM/DD-slug/critique-prompt.md`. **Do not embed the article text** — pass the draft URL instead, so the reviewing AI fetches the live draft page directly. This keeps the prompt short and ensures the reviewer sees the rendered article (images, formatting) rather than raw markdown.

Compute the draft URL:
- Token: `sha256("<DD-slug>")[:16]` — hash the **exact directory name** you created (the day-prefixed form, e.g. `11-rent-the-loop-build-the-moat`). This is what `web/build.py` uses for draft routing (`slug = article_dir.name`); hashing anything else yields a dead URL the reviewer can't open.
- URL: `{SITE_URL}/articles/drafts/{token}/`
- Read `SITE_URL` from `.env`; fall back to `yoursite.com` if missing.
- Compute: `uv run python -c "import hashlib; print(hashlib.sha256('<DD-slug>'.encode()).hexdigest()[:16])"` — pass the exact directory name (e.g. `11-rent-the-loop-build-the-moat`), then confirm it matches the `/articles/drafts/<token>/` path `build.py` prints for this draft.

Template (substitute `{AUDIENCE}` with the audience from Step 2.5, `{THESIS}` with the article's one-line thesis / promise to the reader from Step 3, and `{DRAFT_URL}` with the computed URL):

```markdown
# Critique prompt

Paste the prompt below into another AI (ChatGPT, Claude.ai, Gemini — whichever gives you a fresh perspective) for a sharp second-opinion review. The reviewer will fetch the draft directly. Bring the feedback back to Claude Code and ask for targeted revisions.

**Before pasting:** make sure the draft is deployed (`bash scripts/pipeline.sh --skip-scrape`) so the URL resolves.

---

You are an experienced editor and subject-matter skeptic. The draft article is published at the URL below — fetch it and read the full piece before responding. Your job is to give sharp, specific, unsentimental feedback that makes the piece stronger.

**Target audience:** {AUDIENCE}

**What the piece is trying to argue (its promise to the reader):** {THESIS}

**Draft article URL:** {DRAFT_URL}

---

**First, verify — don't take the article's word for anything.** This is where the most damaging problems hide, so do it before the stylistic pass:

- **Check the sources.** Fetch what the article cites. Confirm every direct quote is represented faithfully and not truncated or cherry-picked into meaning something the source doesn't. Flag any quote where the source actually argues the *opposite* of how it's used.
- **Check the facts.** Spot-check the 3–4 most load-bearing claims against current reality — model versions, benchmark numbers, dates, and statistics go stale or get mischaracterized fast. Flag anything outdated, wrong, or stretched beyond what the data supports (e.g. a statistic about one thing used to prove another).
- **Flag your own uncertainty.** Mark which of your points you actually verified versus believe from memory, so the author doesn't chase a correction that turns out to be your error.

**Then review — give specific, quote-level feedback on each:**

1. **Argument strength.** Is the thesis actually supported by the evidence and examples? Where are the gaps or unproven leaps?
2. **Internal consistency.** Does any claim contradict another claim, the title, the subtitle, or the article's own evidence? Does the body actually deliver what the title and the stated thesis promise? Quote both sides of any contradiction — these are the easiest issues to miss and often the most fatal.
3. **Evidence.** Which claims need a citation or concrete example? Which feel assertive without grounding? (Carry in anything from your source-check above.)
4. **Voice consistency.** Where does the writing drift into corporate, generic, or AI-ish language? Quote specific phrases.
5. **Weakest section.** If you had to cut or rewrite one section end-to-end, which one? Why?
6. **Missing counterargument.** What's the strongest objection a skeptical reader would raise that the article fails to address? Check whether the article's own sources contain that objection.
7. **Overstatements and filler.** Quote specific sentences that are overclaims, hedges, throat-clearing, or fluff.
8. **Opening and closing.** Does the opening earn the reader's attention? Does the closing land, or fade out?
9. **Audience fit.** Does the writing match the stated audience? Where is it too technical, not technical enough, or missing their vocabulary?

**Output format:**

Start with your **top 3 recommended changes** in priority order — the ones that would most improve the piece. Weight load-bearing problems (a false or contradicted claim, a thesis the evidence doesn't support, a misused source) above stylistic nitpicks.

Then go through each item above with specific quotes and line-level suggestions.

End with one constructive note: **the strongest version of this thesis that the article's own evidence actually supports** — even if it's narrower or different from what's currently written. Give the author a direction to rewrite toward, not just a teardown.

Be direct. Don't cushion. The goal is a sharper article, not a comfortable author.
```

## Step 8: Wrap up

Tell the user:
- The article has been saved to `content/articles/[path]/article.md`
- Critique prompt saved to `content/articles/[path]/critique-prompt.md` — paste it into another AI before publishing to catch weak spots
- Image prompts saved to `content/articles/[path]/image-prompts.md` (if generated)
- World: the entry added to `config/worlds.yaml` and the images written to `web/img/worlds/[key]/`, or which part was skipped and what the page shows without it (see Step 5c)
- Remind: "To rebuild the site with this article: `uv run python web/build.py`"
- Remind: "When ready to promote on LinkedIn and X, run `/post [article-url]`"
- Remind: "When ready to publish, run `/publish [slug]` — it flips the draft flag and renames the directory to today's date"
- Remind: "After publishing to Substack, update `substack_url` in the article frontmatter"
- Remind: "After generating images, save hero to `media/` folder and update `hero_image` in frontmatter. Settle the hero before you publish: a published hero is never regenerated, re-encoded, or replaced."
