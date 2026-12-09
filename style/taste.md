# Visual Taste Profile

> **Corrected by hand on 2026-12-09.** The site moved to per-essay worlds and the house world (Riso Ink), and the chart renderer got themes. The lines marked *(corrected 2026-12-09)* below replaced statements that called dark navy and teal the brand palette or asked for dark mode in your own images. Everything else is as generated on 2026-05-12. The next `/taste` run regenerates this file.

You share images on LinkedIn that follow these patterns. Use this guide when selecting or creating images for posts.

## Image Types

Default to one of these five categories. Roughly weighted by frequency in current voice:

1. **Dark-mode X/Twitter screenshot of a single post** — about half of all images. Used as the reaction-anchor whenever the post is a take on someone else's claim. Crop tight, no surrounding UI chrome, no browser frame.
2. **Custom diagram or chart from the renderer** — second most common. *(corrected 2026-12-09)* Rendered with `charts/render.mjs` in the house theme, Riso Ink: grey-green stock, near-black ink, a solid ink highlight, and mustard as the only second color. The signature sits bottom right: the JG monogram from `web/img/logo.svg` followed by `joaofogoncalves.com`, as the renderer adds it (the real logo, never "JG" typed as text). Older diagrams in the archive use the renderer's previous dark navy and teal theme; don't copy that look. Used for original ideas: comparison tables, two-column "before/after" frames, arrow diagrams, ladders, side-by-side concept maps.
3. **External chart or data graphic in its native palette** — kept untouched. Lenny's job-market chart, Anthropic's radar charts, Google Cloud Next slide, BullshitBench leaderboards, adoption-ladder diagrams. Don't restyle them.
4. **Candid event photography** — documentary, no branded overlay. Wide stage shots, audience POV, close-ups of collaborators looking at laptops. Soft daylight or natural venue light.
5. **Article promo card** — only for article-promotion posts. *(corrected 2026-12-09)* The `article-card` template in the house theme: the essay's hero in a plate beside the title and subtitle, which sit on the stock color with the signature. No text lies on the photo. The hero itself is a photograph-style mood piece; its rules are in `.claude/commands/article.md`.

Rare and acceptable: light-mode screenshots from sources that are natively light-mode (Substack, Reddit, Anthropic announcement cards). Don't force dark mode on light-mode source material.

## Visual Composition

- *(corrected 2026-12-09)* Screenshots of X posts and product UI stay in **dark mode** when the source is dark. Your own diagrams and charts are not dark: they take the house theme (Riso Ink) in feeds and the essay's world on the site.
- Crop **tight**. Single subject per image — one tweet, one chart, one stage photo. No collages, no side-by-side panels of unrelated content.
- Keep **subjects centered with breathing room**. Site templates crop thumbnails at multiple aspect ratios; assume the corners may be cut.
- **Text density** runs medium-to-high on diagrams and screenshots, low on event photography and article heroes. Match density to type, never split the difference.
- *(corrected 2026-12-09)* Custom diagrams take their type from the renderer theme. Don't set fonts by hand.
- *(corrected 2026-12-09)* Use **one highlight** per diagram for emphasis (a single highlighted node, one ascending line, one selected card). The theme decides its color. Never highlight everything.

## Subject Matter

- Screenshots almost always show **a single take from a named, identifiable account** — researchers, founders, journalists, CEOs, dev-tool builders. Treat the screenshot as a quote you're reacting to, not as decoration.
- Custom diagrams visualize the **specific thesis** of the post — over-engineering vs over-agenting, AI-first vs AI-assisted, pipeline vs nervous system, bottleneck-moved, AI-authorship-curve. The diagram is the post's punchline rendered as shape.
- Event photos document **where you actually were**: Agents Day, AIhub Innovation Day, juries, conferences. Never use stock event photography. If you weren't there, there's no event photo.
- Article heroes carry the **mood of the essay**, not the brand of the site. Canyons for "Great Filter," turnstiles for the job-market piece, painterly editorial scenes for systems essays.

## Platform and Source Patterns

- **X (Twitter) is the dominant screenshot source.** When quoting a take, default to the X version of the post over LinkedIn's UI even if you also saw it on LinkedIn.
- **Anthropic, Cloudflare, Lenny Rachitsky, Substack, Google** are recurring sources. Their native chrome is fine to include if it identifies the source clearly.
- Recurring quoted accounts: @yacineMTB (kache), Yegor Bugayenko, Matt Gray, Kyle Gawley, Lenny Rachitsky, Filip Kowalski, John Graham-Cumming, Peter Gostev. The information diet is X-heavy, Substack-second.
- **No LinkedIn screenshot of your own posts.** The site is the canonical home; don't recursively quote your LinkedIn UI.

## Branding and Consistency

- *(corrected 2026-12-09)* Custom diagrams and charts are **fully branded** by the renderer: the house theme (Riso Ink) with the JG monogram and `joaofogoncalves.com` signature. No blue, teal, cyan, or navy in anything you make.
- Screenshots and event photos are **unbranded**. No watermark, no overlay, no JG wordmark applied retroactively. The source's native presentation is the point.
- *(corrected 2026-12-09)* Article heroes are **deliberately off-brand**: they carry the essay's mood, not a site palette. The hero file carries no wordmark, title, or other text. The promo card adds the signature beside it.
- Consistency level: **curated and intentional**. Each image type has its own discipline. Don't mix — never restyle a screenshot, never paint an article hero in site palette, never brand an event photo.

## What NOT To Share

- **No generic stock photography.** No suit-with-glowing-brain, no diverse-team-pointing-at-laptop, no abstract neural-network background.
- *(corrected 2026-12-09)* **No AI-generated illustrations except for editorial article heroes.** If you do use one, it must look like a photograph of a present-day scene, not a painting. Not Midjourney-cyberpunk, not glossy-3D-render, not the default LinkedIn-AI-art aesthetic.
- **No motivational quote cards.** No quote-on-gradient. No Canva templates. No "leadership lesson" tiles.
- **No screenshots of your own LinkedIn UI** — even when referencing reactions or comments. The voice never reflects back on itself through LinkedIn's frame.
- **No emoji-heavy or sticker-heavy graphics.** No reaction-meme overlays. No "🚀💡🔥" composites.
- **No collages or grids of unrelated content.** One subject per image.
- **No light-mode versions of inherently dark sources.** Don't toggle a dark-mode tweet into a light-mode card.
- **No screenshots with surrounding browser chrome, tab bars, or notification overlays.** Crop to the content.
- **No on-brand restyling of external charts.** If it's someone else's chart, share it as-is.
- **No "polished" infographic with five points and icons.** Custom diagrams should be sparse — one or two concepts, one accent color, the shape doing the work.

---
Generated from 171 image descriptions (most in current window of 60 days)
Last updated: 2026-05-12
