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

**Always generate a hero.** The hero is a photograph-style AI image (it's the mood piece). The site shows it as a tilted plate on the essay's ground color, and a chart makes a poor plate: it stays flat, its small text is unreadable at thumbnail size, and its published file carries the house chart theme onto a ground that has its own colors. If the thesis is a single chart-like shape, make that chart the first figure in the body and still give the essay a photographic hero. A chart as the hero is an exception the user has to ask for (see "Exceptions and what they cost" in Step 5b).

### Available chart templates

Before proposing a section visual, scan `charts/templates/` and consider if any fit:

- `bar` — descending / ascending categorical comparison, funnel
- `stacked-bar`: horizontal stacked bars, one row per category, with totals
- `stat-compare` — two big numbers with an arrow (access vs maturity, before vs after)
- `quadrant` — 2×2 framing with labeled regions
- `line` — multi-series trend over time
- `radar`: small-multiple radar charts on shared axes
- `cards`: a row of labelled concept cards, for the named parts of a framework
- `feature-compare`: two cards with a label and a bullet list each, for two paths or before and after
- `grid-diff`: before/after grid of labeled cards with the new items highlighted
- `flow` — horizontal or vertical pipeline with optional parallel tracks, gate labels, highlighted stage (set `orientation: "vertical"` for narrow columns / vertical reading)
- `timeline` — stacked tracks with point or span events along a time-of-day or date axis

`charts/README.md` has the data shape of each one.

If a planned section visual maps to one of these, generate a **chart spec** (see Step 5b).

**If the visual doesn't fit any existing template:** describe the diagram you want, and surface it to the user with AskUserQuestion:
- Options: "Add a new `<name>` template to `charts/`" · "Fall back to AI image prompt" · "Drop the visual"
- Include a one-paragraph sketch of the template (geometry, data shape, sample JSON). Do not silently fall back to an AI image without asking — the whole point of `charts/` is to grow as patterns repeat.

**Skip the visual when:**
- The article is mostly personal narrative
- The diagram would feel forced

**Match visuals to audience (Step 2.5):** engineering audiences often value technical diagrams (flow, architecture, timeline); business audiences prefer outcome-framed comparisons (stat-compare, bar, quadrant); generalists lean on narrative hero images over technical diagrams.

## Step 5a: Pair the hero with a ground color

The hero is never seen alone. The homepage and the essay page show it as a rounded, tilted plate on the world's `ground` color, next to the four essays before it. So decide the scene, the ground, and the hero's color direction together, before you write the hero prompt. This step has no question of its own: its result goes at the top of what you show in Step 5b.

1. **Look at the newest four published heroes.** List the articles under `content/articles/` that have no `draft: true`, sort by frontmatter `date`, and take the newest four. For each one, Read the hero file named in `hero_image` (and `image-prompts.md` if the directory has one), and read its entry in `config/worlds.yaml`. Note the setting, the camera distance (wide, medium, or close), the light and dominant colors, and the ground color. Only read these files.
2. **Pick a scene that none of the four uses.** The new hero has a different setting from all four, and differs from each of them in at least one more way: camera distance, or light and dominant colors. Test it at thumbnail size: the homepage picker shows the five heroes as 54 px circles side by side, and each one must be recognizable there. If the user asks for a series, it may keep one constant (an object, a material, a kind of light). Even then, change the room or the camera distance each time, and say what the repeat costs: the homepage shows the newest five together, and three views of the same rig read there as one image repeated.
3. **Pick the ground.** One hex color that follows the palette rules in Step 5c: no blue, teal, cyan, or navy, and clearly different from the grounds of the newest four entries in `config/worlds.yaml`. Pick the word here too, since the object list and the preview use it.
4. **Set the hero's color direction against that ground.** The plate's edges touch the ground, so the hero must differ from it at the edges, not only in the middle:
   - Dark ground: a bright, high-key hero whose edges stay light.
   - Pale ground: a dark, low-key hero whose edges stay dark.
   - Saturated mid-tone ground: either key works. Keep the ground's own hue out of the hero's dominant colors.
   If the essay calls for a dark, moody image, that is a reason to choose a pale or saturated ground, not a reason to put dark on dark.
5. **Write the object pool.** List eight to ten concrete, present-day things that belong to the essay's subject. Mark the two or three that appear in the hero's scene. The hero prompt names those, and the world's floating objects come from the same pool (Step 5c), so the objects look as if they drifted out of the picture.

Carry forward: the scene in one sentence, the camera distance, the word, the ground color, the hero's color direction, and the object pool.

## Step 5b: Generate chart specs and image prompts

For each visual decided in Step 5, produce **either** a chart spec (if it maps to a template) **or** an image prompt (if it's mood/metaphor).

### Chart specs

For each chart, save a JSON spec to `content/articles/YYYY/MM/DD-slug/media/<name>.json`. Settle the slug and the directory name first (Step 6, items 1 and 2), because the world key and the chart commands use them. The JSON must set `template` to the template name and match the shape documented in `charts/README.md`.

**Spec hygiene (required):**

- The spec and its output share one base name (`media/<name>.json` renders to `media/<name>.webp`), and the spec always includes the `template` key. `web/charts.py` pairs them by name, and a chart can only be re-rendered later if its spec is findable and names its template.
- No hex colors in the spec. The same spec is rendered in two themes (below), so where it takes a color, name a role (`accent`, `rest`, `rest2`, `ink`, `dim`) or leave the color out. One highlighted item per chart. Don't override colors to imitate the essay's world.
- `title`, `subtitle`, and `caption` or `source` are reader-facing. The published file has them baked in, and the essay page sets them as text around the chart. Write the title as the chart's claim, and say where the numbers come from.
- Add an `alt` key (one sentence: what the chart shows and what it means). The page uses the alt text of the markdown image first and falls back to this.

**One spec, two renders:**

| File | Theme | Made by | Seen by |
|---|---|---|---|
| `media/<name>.webp`, the published file | House (Riso Ink), at a social size, with title, source line, and signature baked in | You, now, with `charts/render.mjs` | RSS readers, a post that promotes the essay, and the essay page as a fallback when the variants are missing |
| `media/site/<name>.<hash>.webp` and its `.m` and `.n` siblings, the site variants | The essay's world (the `read` palette in `config/worlds.yaml`), with no title in the image | `web/charts.py`, in Step 6, once the world entry and `article.md` exist | Readers of the essay page |

The published file is permanent once the essay is published, like the hero. The site variants are not: `web/charts.py` renders them again whenever the spec or the world's reading palette changes.

After saving each spec, render the published file from the repo root:

```bash
node charts/render.mjs \
  --data content/articles/YYYY/MM/DD-slug/media/<name>.json \
  --output content/articles/YYYY/MM/DD-slug/media/<name>.webp \
  --theme house --size social-wide
```

`--theme house` is required: the renderer's default is still `legacy-navy`, the old dark navy and teal. `social-wide` is a 1600×900 frame and fits most charts. Use `--size social-square` (1200×1200) for a chart that is square by nature, and `--size social-portrait` (1080×1350) for a chart with many rows or when the renderer prints `this chart is dense for a 1600x900 frame`. Don't pass `--width`, `--height`, or `--scale` with a size preset: an explicit value replaces the preset's frame. Read each rendered file before you show it.

Reference the rendered `.webp` in the article body as a standard markdown image, with real alt text in the brackets: `![What the chart shows](media/<name>.webp)`. Don't repeat the chart's title as a caption or a heading in the body, because the figure prints the spec's title and subtitle above the chart. An italic line right under the image, in the same paragraph, is added to the figure's note. For a chart that needs width (a long `flow`, a `timeline`, a `grid-diff`, a many-row `stacked-bar`), put the image in a `::: wide` block so it breaks out of the reading column:

```markdown
::: wide
![What the chart shows](media/<name>.webp)
:::
```

**If a section visual has no matching template**, do NOT silently fall back. Surface it to the user with AskUserQuestion:
- "Add a new `<name>` template to `charts/`" — describe the proposed geometry, data shape, and sample JSON in the question body
- "Fall back to an AI image prompt" — generate a prompt instead
- "Drop this visual" — skip the section image entirely

### AI image prompts

Generate prompts with the rules in this step. `taste.md` supplies the anti-patterns (what not to make). It does not set a palette: the hero takes its color direction from Step 5a, and a section diagram takes the essay's reading palette.

### Website image specs

Inline images display on the site at **720px content width** (2x retina = 1440px), or 880px in a `::: wide` block. An inline image is never cropped: the page shows it whole, in a rounded frame on the reading surface. The hero is shown in several crops; "Hero safe area" below has the numbers. Rendered charts take their size from `--size`, not from this table.

| Image type | Dimensions | Ratio | Format | Usage |
|-----------|-----------|-------|--------|-------|
| Hero image | **1440×900px** | 16:10 | JPG or PNG, opaque | Essay page plate, homepage world plate, picker thumbnail and card, small plates on the Articles archive, topic pages, the "Next essay" block, and the "Full piece" card of a post, Open Graph image, LinkedIn and X posts |
| Section diagram | **1440×900px** | 16:10 | PNG, opaque | Inline content image, sharp text |
| Square diagram | **1200×1200px** | 1:1 | PNG, opaque | When content demands square (flowcharts, comparisons) |

### Hero image prompt

What the hero is:

- It captures the article's core tension or theme in one real scene.
- Dimensions: **1440×900px (16:10)**.
- **Heroes are NOT bound by any site or chart palette.** Charts take their colors from a renderer theme, and AI-prompted section diagrams take the essay's reading palette (see "Section image prompts"). The hero is the mood piece for the article. Its one color constraint is the pairing from Step 5a: it must stand apart from its own ground color.
- **The hero is permanent once the essay is published.** It is in use on social networks after that, so it is never regenerated, re-encoded, or replaced. Settle it, look at it as a plate, and split it into layers while the essay is still a draft.
- **Default to cinematic photography, not painting.** The heroes that land on this site look like photographs or photo-real renders: architectural interiors, documentary-style scenes, real objects with real light. Think *The New Yorker* photo essays, Wired feature photography, Apple product-site art direction, Edward Burtynsky, Gregory Crewdson — a real place or object, shot with intent. Not an illustration of one.
- **Avoid language that invites painterly output:** "editorial painting," "painterly brushwork," "visible texture," "illustration," "digital painting," "artist's rendering." These consistently produce soft, watercolor-flavored images that read as generic AI art. Instead, write the prompt as a photograph: lens, lighting, camera distance, time of day.
- **Prompt scaffolding that works** (mix and match): photorealistic wide shot · architectural/interior photography · shallow depth of field · natural window light · golden hour · overhead perspective · long exposure · 35mm / 50mm / wide-angle · cinematic color grade · documentary style · muted saturation · matte finish (not glossy).
- **When the concept resists photography** (a metaphor with no physical referent), prefer a real object or scene that stands in for the idea over an illustration of the idea. A quiet workshop photographed at dawn beats a painting of industriousness.
- Inline section images (diagrams, comparisons, schematics) are not mood pieces. They follow the rules in "Section image prompts" below, not the hero rules.

#### Hero defaults

These are defaults, and each has a reason. They leave the scene, the light, the lens, and the palette free. If every hero starts to look alike, change the scene, not the defaults.

1. **Three planes.** A background space, one main subject in the middle distance, and one object much nearer the camera at an edge. The site cuts the hero into those three layers and moves them with the pointer. A hero without separable planes stays flat. Vary the near object and the edge it enters from, so it doesn't become a habit.
2. **Subject in the safe area** (next section). The same file is shown in several crops.
3. **One light source with a direction.** A scene lit evenly from everywhere looks like stock photography. Say where the light comes from and what it falls on.
4. **Present-day.** The essays are about work now, and the world's floating objects are present-day things. The scene decides this more than the word does: a tailor's workshop or a brass control room comes out as heritage whatever the prompt says. An old place photographed as it is today (a library, a stone doorway) is present-day. A period scene is not.
5. **People stay anonymous.** No people, hands only, a figure seen from behind, or a small figure at a distance. No face toward the camera. Generated faces are the first thing that looks wrong, the layer split tends to repaint them, and a floating object can land on one.
6. **No text.** No letters, numbers, labels, logos, or wordmarks, and no readable screens. Image models misspell text, the split has to keep it unchanged, and the page already sets the title and a giant word next to the plate.
7. **Warm or neutral grade. No blue, teal, or cyan cast.** Image models drift to a teal-and-orange grade and a blue "technology" cast, which was also the old site's palette. No world uses blue. A blue thing in the scene (sky through a window, a blue door) is fine. A blue image is not.
8. **Opaque and full-bleed.** Never a transparent background, a border, or a frame. The file is also the Open Graph image.

#### Hero safe area

How each context crops a 16:10 hero:

| Context | What it shows |
|---|---|
| Plate, homepage and essay page | The image is zoomed 1.05 to 1.14 inside the plate and shifts with the pointer. Each edge loses up to about 8%. The nearest layer loses up to about 12%. |
| Picker thumbnail, homepage | The centered square (the middle 62.5% of the width), shown as a circle 54 px across |
| Essay card, homepage | The middle 76% of the width and about 83% of the height |
| Small plate: Articles archive and topic page tiles, the "Next essay" block, the "Full piece" card on a post page | The whole hero at 16:10, small, on the essay's ground color. On phones, a topic page cuts it to 4:3 (the middle 83% of the width). |
| Link preview on social networks | The full width and about the middle 84% of the height (1.91:1) |

The rule for the prompt writer:

- **Subject:** centered, inside the middle 60% of the width and the middle 80% of the height. At 1440×900 that is x 290 to 1150 and y 90 to 810. Keep it out of that box's corners, because the picker is a circle.
- **Outer 10% on every side:** setting only. Assume it is cropped.
- **Near object:** outside the subject's box, entering from a side edge or a lower corner, and large: about a fifth of the frame's width and a third of its height. A small object at the bottom edge is cut off by the plate. The thumbnails and cards may drop the near object. That is fine.

#### Hero prompt skeleton

Fill the slots. Keep the fixed sentences, because each one applies a default above. Write the scene from the pairing in Step 5a.

```text
A photograph: {shot and lens: wide, medium, or close; focal length; camera height}. Present-day.

Scene: {one real place and one moment in it, in two or three sentences. Name the main subject and the two or three things from the object pool that appear here.}

Light: {one source, where it comes from, and what it falls on}. Real shadows.

Composition, three planes. Far: {the background space}. Middle: {the main subject}, centered in the frame, sharp, a clear shape against the background, with free space on every side. Near the camera, much closer to the lens than the subject and outside the depth of field: {one object} enters from {the left edge | the right edge | a lower corner}, large in the frame (about a fifth of its width and a third of its height), not overlapping {the subject}. Nothing important sits in the outer tenth of the frame on any side.

Color: {high-key and bright | low-key and dark} overall, {dominant colors}, so that it stands apart from a {ground color, in words} page. The edges of the frame stay {light | dark}. {Warm | Neutral} white balance. No blue, teal or cyan cast.

People: {none | hands only | one figure, seen from behind | one small figure at a distance, face turned away}.

No text, letters, numbers, labels, logos or wordmarks anywhere. Screens are off or show only blurred light. No charts or diagrams. Opaque, full-bleed image with no border. {Style line, for example: Editorial documentary photograph, muted saturation, slight film grain, matte finish.} Not an illustration, not a 3D render, no stock-photo staging, nothing vintage or steampunk.

Format: 1440x900px (16:10) · JPG
```

Wording that test runs showed matters:

- Write "centered in the frame". A percentage ("inside the central 60% of the width") was ignored: the subject came out at 70% of the width and the round picker thumbnail cut it.
- "Near the camera" alone puts the object beside the subject. "Much closer to the lens than the subject and outside the depth of field" gives a real third plane.
- Without the Light line, a bright scene comes out evenly lit and reads as stock photography.
- "Present-day" does not rescue a heritage scene. Choose a scene from present-day work.

#### Exceptions and what they cost

Take an exception when the essay needs it, say so when you show the prompt, and name the cost. Drop the matching sentence from the skeleton.

| Exception | When it is legitimate | Cost |
|---|---|---|
| Flat composition: one object on a backdrop, an aerial view, a pattern | The concept has no depth | No depth layers. Mark the hero flat in Step 5c. The plate still works. |
| A wordmark or a product with its name on it | A product-release essay | Flat plate, and it reads as a banner next to the giant word. The text must come from a real asset, never from the image model. Prefer a photograph of the product in use and keep the wordmark for an inline image. |
| A chart as the hero | The user asks for it | Flat plate, unreadable at thumbnail size, chart theme on a world ground. It needs an opaque background. |
| A visible face | The essay is about one human moment and the expression is the point | The split is likely to repaint the face, so expect a flat hero. Never a real, named person. |
| A period scene | The argument is historical | The floating objects are present-day and won't echo it. |
| A cool grade | The scene is cold by nature (night, sea, ice) and the ground is warm | None technically. Check it against the newest four heroes first, so that cool images don't pile up. |

There is no exception for a transparent background or for replacing a published hero.

### Section image prompts (1-2, if needed)
- Diagrams, infographics, or conceptual illustrations
- Dimensions: **1440×900px (16:10)** for illustrations, **1200×1200px (1:1)** for square diagrams
- Reference the specific section content they accompany
- **A diagram with labels or numbers is a chart first.** Prompt one only when no template fits and the user chose "Fall back to an AI image prompt". An AI-drawn diagram has one file for every surface: it can't be re-themed, it has no phone layout and no data table, and image models misspell labels.
- **Palette for an AI-prompted diagram: the essay's reading palette.** The essay page shows the image whole, as a framed plate on the reading surface, so brief it in the `read` colors of the world from Step 5c: `read.bg` as the opaque background, `read.text` for every line, shape, and label, and `read.accent` for the one thing the diagram highlights. Give the hex values in the prompt. No other colors, no gradients, and no blue, teal, cyan, or navy. The reading palette is only approved in Step 5c, so in this step write the prompt with the three roles named, and fill in the hex values before you save `image-prompts.md` in Step 6. The same file reaches RSS readers and the Substack import, where it reads as a self-contained card.
- **A section illustration** (a scene, not a diagram) follows the hero defaults that still apply: present-day, one light source, no text, no blue cast, opaque.
- `style/taste.md` describes what past images looked like. Where it names navy and teal for diagrams, this section wins.

### Prompt format
Write the hero prompt with the skeleton above. Write each section image prompt as 2-4 sentences covering:
- Subject and composition (**keep subject centered** — thumbnails crop edges)
- Visual style and mood
- Color palette
- What text (if any) should appear
- What to avoid (reference taste.md anti-patterns)

End each prompt with: `Format: [width]x[height]px ([aspect ratio]) · [file type]`

### Show prompts and iterate
Start with the pairing from Step 5a, as regular text: the scene in one sentence, how it differs from each of the newest four heroes, the word, the ground color, the hero's color direction, and any exception taken with its cost. Then present the chart specs (with each rendered published file) and image prompts together with AskUserQuestion:
- "All good" — proceed to the world (Step 5c)
- "Revise" — user provides feedback on the scene, the ground, a prompt, or a chart
- "Skip images" — continue without images or charts

If the user changes the ground, redo the hero's color direction and the Color paragraph of the prompt. If the user changes the scene, redo the variety check.

## Step 5c: Propose the essay's world

Every essay has a **world**: the look the homepage and the essay page give it. A world is a page palette, a reading-surface palette, one giant background word, a tag line, 6 to 9 floating objects, and optionally the hero cut into three depth layers. The rest of the site (the Articles archive, topic pages, the Posts list, post pages, About, Work, Now) has one fixed look, the house world, and shows an essay there as a small tile or a two-color mark in its world's `ground` and `accent`. The reading palette is also the theme of the essay's charts on the site. Values live in `config/worlds.yaml`; images live in `web/img/worlds/<key>/`. `design/tools/README.md` is the full procedure. Read it before this step.

The key is the slug you generate in Step 6 (the directory name without its `DD-` prefix), so `/publish` can rename the directory without breaking the world. Drafts render with their world too, so the draft review link shows it.

### Propose the values

Read `config/worlds.yaml` (the comment at the top explains each field) and propose one entry. The word and the `ground` color are already agreed (Step 5a). Build the rest of the palette around that ground. If a rule below forces a different ground, go back to Step 5a and redo the hero's color direction with it.

- **`word`**: one word, 4 to 9 letters, that names the essay's subject. No other world may use it. Check the existing entries.
- **`tag`**: a short line shown in the accent color above the title. Keep it about as long as the existing ones.
- **Page palette** (`ground`, `wordc`, `text`, `dim`, `accent`, `on`): `wordc` is a near-tone of `ground`. `accent` is also the menu page color, and `on` is the text color on it.
- **Reading palette** (`read`: `bg`, `text`, `dim`, `line`, `accent`): a dark world reads dark. A saturated or light world reads on warm paper. The essay's charts are drawn in these colors, with `read.accent` as the one highlight. When `read.accent` is close to `read.text`, the renderer highlights with solid ink blocks instead, which is fine.

Rules:

- No blue, teal, cyan, or navy anywhere in the palette.
- The file lists essays newest first, and the homepage shows the five newest together. The new ground and accent must look clearly different from the four newest existing entries. A near-copy of a neighbor's palette is a fail.
- The hero must stand out from the ground, at its edges as well as in the middle. The pairing in Step 5a sets this up. The check is the plate preview: "Look at the hero as a plate" below. If only the prompt exists, say that the check is still open and has to run once the hero is saved, before `/publish`.
- Contrast (WCAG): `text` on `ground` at least 7:1, `dim` on `ground` at least 4.5:1, `accent` on `ground` at least 3:1, `on` on `accent` at least 4.5:1, `read.text` on `read.bg` at least 10:1, and `read.dim` and `read.accent` on `read.bg` at least 4.5:1. Compute every ratio with a short script. Don't estimate by eye.

Show the proposal as regular text: the word, the tag line, each color with its role, and the computed ratios. Then use AskUserQuestion:
- "Looks good": write it to `config/worlds.yaml`
- "Needs changes": user provides feedback
- "Skip the world": write nothing, and skip the image offer below

Iterate until approved. On approval, add the entry as the first one under `worlds:`, in the same format as the existing entries (quoted hex values, `read` on one line). Change nothing else in the file.

### Offer the images

Hero candidates, the object sheet, and the hero split are generated with Nano Banana 3 through `design/tools/gen_image.py`. `design/tools/preview_world.mjs` shows a hero as a plate, and `design/tools/cut_world.mjs` cuts the sheet and the layers. Generation costs money and needs `GEMINI_API_KEY` in `.env`. Check that the key is set without printing it: `grep -q '^GEMINI_API_KEY=.' .env`. If the key is missing, don't offer generation. Say so, and continue with "If a part is skipped" below.

Keep prompts, raw generations, candidates, and previews in a scratch folder outside the repo. Under `content/`, this skill only creates files inside the new article's own directory. Run `git status --short content/` before and after the tools: the only new lines may be inside that directory.

#### Hero candidates (optional)

Offer this only when the essay has no hero file yet. Use AskUserQuestion, and state the cost in the question:
- "Generate three hero candidates" (about $0.15)
- "Generate two" (about $0.10)
- "I'll generate the hero myself from the prompt": skip to the object sheet

If the user accepts:

1. Write each candidate's prompt to a text file in the scratch folder. Candidate 1 is the hero prompt as approved, without its `Format:` line. Each other candidate changes one slot only: the shot line, the Light line, or the near object. Leave the Color paragraph alone, because it is tied to the ground.
2. Generate each one. The model has no 16:10 setting. Use 3:2, which loses only 3% at the top and bottom when it is cropped to 16:10:

   ```bash
   python3 -I design/tools/gen_image.py . /path/to/scratch/hero-1.png /path/to/scratch/hero-1.txt \
     --aspect 3:2 --size 2K
   ```

   The script prints the real image type. The file may hold JPEG data whatever its name says. That is fine for the next steps.
3. Preview each candidate as a plate (next section), look at every preview, and give the user the preview paths with one line per candidate on how it does against the checks.
4. Use AskUserQuestion: one option per candidate, "Regenerate with changes" (one more round at most; state the cost again), and "None of these: I'll make the hero myself".
5. Save the chosen candidate into the new article's `media/` folder as a 1440×900 JPEG:

   ```bash
   node design/tools/preview_world.mjs /path/to/scratch/hero-2.png \
     --save-hero content/articles/YYYY/MM/DD-slug/media/hero.jpg
   ```

   The path is the article directory that Step 6 uses. The command creates `media/` if it is missing, and it refuses to write over an existing file. Never work around that: a hero that exists is not replaced by this skill. Set `hero_image: media/hero.jpg` when you save the article in Step 6.

#### Look at the hero as a plate

Judge a hero on its ground, at the plate's size and tilt, never as a standalone image. Run this for every candidate, and for a hero the user made elsewhere as soon as the file exists:

```bash
node design/tools/preview_world.mjs <hero or candidate file> --world <key> --out /path/to/scratch/plate-1.png
```

Before the entry is in `config/worlds.yaml`, pass the colors instead: `--ground '#hex' --wordc '#hex' --word <Word>`. Add `--sprites` once the object sheet is cut. The PNG shows the homepage at 1440×900 with the ground, the giant word, and the plate, and below it the other crops of the same file: the round picker thumbnail, the homepage card, the archive card, and a 1.91:1 link preview. The tool only reads the hero.

Read the PNG and check:

- **On the ground:** the plate's edges differ clearly from the ground. No dark on dark, no pale on pale, no hero in the ground's own hue.
- **Picker thumbnail at real size:** you can tell what it is, and it doesn't look like any of the newest four.
- **Card and link preview:** the subject is whole in each. The strip also has an "Archive card" box with a 2:1 crop. The site no longer uses that crop (the archive shows the whole hero as a small plate), so a subject cut there is not a failure.
- **Planes:** you can name the background, the subject, and the near object, and they don't tangle. If you can't, the hero is flat: choose between that and another candidate.
- **Defaults:** no text, no face toward the camera, no blue cast, present-day. An approved exception is fine.
- **It still looks like a photograph somebody chose:** one light, one moment. If it reads as stock, change the scene in the prompt. Don't loosen the checks.

If the hero fails on the ground and the essay is a draft, change the hero or change the ground (and recompute the contrast ratios). After `/publish`, only the ground can change.

#### Object sheet and hero split

Use AskUserQuestion, and state the cost in the question:
- "Object sheet and hero split" (about $0.20, or up to $0.40 with one retry each). Offer this only when the hero image file exists.
- "Object sheet only" (about $0.05, or $0.10 with a retry)
- "Not now"

If the user accepts, follow `design/tools/README.md` from "Generate the object sheet" through "Verify":

- Take the seven objects from the object pool in Step 5a: the two or three that appear in the hero's scene, and the rest from the essay's subject. Concrete, present-day things, in materials and colors that suit both the hero and the palette. Light objects suit a dark ground. No blue, teal, or cyan objects. Don't repeat the hero's main subject as an object.
- Look at the sprites on the ground color before you accept them: run the plate preview again with `--sprites`. Regenerate once at most.
- **Split the hero now, while the essay is a draft.** A draft hero whose split fails can still be regenerated. A published hero whose split fails stays flat for good. Split it when it has the three planes. Name them in the split prompt with the same words the hero prompt used. If the split fails twice, tell the user and offer the choice: keep the hero and mark it flat with `--flat`, or go back to the hero candidates. A flat hero is a fine result when the image is right.
- **The hero is read-only.** `gen_image.py` takes it as `--inp` and writes copies to the scratch folder; the plates go to `web/img/worlds/<key>/`. Never modify, move, re-encode, or replace the hero file.

If the hero file doesn't exist yet, say that two things are still open and both belong before `/publish`: the plate preview above, and the split (steps 4 to 6 of `design/tools/README.md`).

### If a part is skipped

The essay always renders. Tell the user which case applies:

- **Entry written, no images** (declined, or the key is missing): the page uses the configured palette, word, and tag line, with no floating objects and a flat hero.
- **No entry** ("Skip the world"): the page gets a default world, with a palette picked by a stable hash, a word taken from the title, no tag line, and no objects. The hero was paired with the ground from Step 5a, which the default world doesn't use. Adding the entry later restores the pairing.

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

5. Chart specs (`media/<name>.json`) and the published `.webp` files are already saved from Step 5b. Include inline references (`![alt text](media/<name>.webp)`, in a `::: wide` block where the chart needs width) in the article body at the relevant sections.
6. **Render the charts' site variants.** Do this after `article.md` is saved and the world entry is in `config/worlds.yaml`, because the variants take the world's reading palette, and a chart in a `::: wide` block is drawn wider:

   ```bash
   uv run python web/charts.py --only <slug>
   uv run python web/charts.py --check
   ```

   The first command writes `media/site/<name>.<hash>.webp` (the page width), `.n.webp` (phones; a `timeline` has none and scrolls sideways), and for a chart in a `::: wide` block `.m.webp` (the column width). The second must print `All chart variants are current.` The files are committed with the article. If the world was skipped in Step 5c, the variants take the default world's palette and go stale when the entry is added.

   Run `uv run python web/charts.py` again whenever one of these changes: a spec, the world's `read` palette, or whether a chart sits in a `::: wide` block. The hash in the file name changes, and the old files are deleted. A stale or missing variant does not break the page: the build shows the published file and prints a warning.
7. If AI image prompts were generated, save them as `content/articles/YYYY/MM/DD-slug/image-prompts.md`:

```markdown
# Image Prompts

## Hero Image
[prompt]

## Section: [section name]
[prompt]
```

**Notes:**
- `substack_url` is left empty — fill in after publishing to Substack
- `hero_image` is `media/hero.jpg` if a candidate was saved in Step 5c. Otherwise it is left empty: fill it in after generating and saving the image. If the world was proposed before the hero existed, look at the saved hero as a plate on the world's ground ("Look at the hero as a plate" in Step 5c) and decide on the depth-layer split (`design/tools/README.md`, steps 4 to 6). Do both while the essay is still a draft.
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
- Charts: the published files and their specs in `media/`, the site variants in `media/site/`, and the result of `uv run python web/charts.py --check`
- Remind: "To rebuild the site with this article: `uv run python web/build.py`"
- Remind: "When ready to promote on LinkedIn and X, run `/post [article-url]`"
- Remind: "When ready to publish, run `/publish [slug]` — it flips the draft flag and renames the directory to today's date"
- Remind: "After publishing to Substack, update `substack_url` in the article frontmatter"
- Hero: the file saved to `media/hero.jpg` and how it did in the plate preview, or that it is still a prompt
- Remind, when the hero is still a prompt: "After generating the hero, save it to the `media/` folder and update `hero_image` in frontmatter. Then look at it as a plate on its ground (`node design/tools/preview_world.mjs`) and split it into layers before you publish: a published hero is never regenerated, re-encoded, or replaced."

Before you finish, go through this list and say which items are open. `/publish` checks the world and the charts again, but the hero items can only be fixed while the essay is a draft.

- [ ] **World entry:** the essay has an entry in `config/worlds.yaml`, and the contrast ratios were computed.
- [ ] **Objects:** six to nine sprites in `web/img/worlds/[key]/`, checked on the ground color.
- [ ] **Hero as a plate:** the hero file exists, `hero_image` is set, and the plate preview passed every check.
- [ ] **Split:** the hero is split into three layers, or marked flat on purpose.
- [ ] **Charts current:** every chart has a spec with a `template` key and no hex colors, a published file in the house theme, and current site variants (`uv run python web/charts.py --check`).
- [ ] **Draft preview:** `uv run python web/build.py` ran without a chart warning, and the draft page at the `/articles/drafts/<token>/` path it prints was looked at: the plate, the objects, each chart figure at desktop and phone width, and each data table.
