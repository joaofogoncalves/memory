---
argument-hint: [article slug, path, or leave empty to pick]
description: Promote a draft article to published — remove draft flag, update date, rename directory to match
allowed-tools: AskUserQuestion, Glob, Read, Edit, Bash
---

Promote a draft article to published state by removing `draft: true` from frontmatter, updating `date:` to today, and renaming the directory to match the new date.

## Step 1: Locate the draft

If `$ARGUMENTS` is non-empty:
- Treat it as a slug fragment or path. Use Glob with `content/articles/**/*$ARGUMENTS*/article.md` to find matches.
- If multiple matches, use AskUserQuestion to disambiguate.
- If the match has no `draft: true`, it is already published. Say so and stop. Re-dating it would move its directory, which changes the public URL of the essay and of its hero image.

If `$ARGUMENTS` is empty:
- Glob `content/articles/**/article.md`, read each frontmatter, collect those with `draft: true`.
- If zero drafts, tell the user and stop.
- If one draft, use it.
- If multiple, use AskUserQuestion listing each by title + date.

## Step 2: Check the essay's world

Every essay page and the homepage render the essay as a "world" (see `config/worlds.yaml` and `design/tools/README.md`). Check it before you change anything, because this essay becomes the first world on the homepage.

The world key is the directory name without its date prefix (`07-my-slug` gives `my-slug`). The rename in Step 4 doesn't break the world, because the key drops the prefix.

```bash
(cd web && uv run python -c "
import worlds
w = worlds.get_world('<directory name>')
print(w['word'], w['configured'], len(w['sprites']), len(w['layers']))")
```

Read the result:

- `configured` is `True`, with six to nine sprites and zero or three layers: the world is complete. Zero layers is a flat hero, which is a fine result.
- `configured` is `True` with zero sprites: the palette, word, and tag line are set, but the page has no floating objects.
- `configured` is `False`: there is no entry in `config/worlds.yaml`. The essay gets a default world: a palette picked by a stable hash, a word taken from the title, no tag line, and no objects.

Also check that `hero_image` is set in the frontmatter and that the file exists in `media/`. Without a hero, the homepage shows a blank plate and the essay page has no plate.

This is the last moment the hero can change. When the world has zero layers, or the hero has not been looked at as a plate on its ground, say so before the question below: `node design/tools/preview_world.mjs <hero file> --world <key> --out <scratch png>` shows the plate, and the split is steps 4 to 6 of `design/tools/README.md`. After publishing, the split can still run, but a hero that fails it or blends into its ground can no longer be regenerated.

If anything is missing, tell the user what the page will show without it and point to `design/tools/README.md` ("Create a world for a new essay"; about $0.05 for the object sheet and $0.15 more for the hero split, and it needs `GEMINI_API_KEY` in `.env`). Then use AskUserQuestion:
- "Publish as it is": the essay renders correctly with what it has, and the world can be completed later
- "Stop here": the user creates the world first and runs `/publish` again

Don't create or change a world in this skill. Never modify, re-encode, or replace the hero image.

## Step 3: Update frontmatter

Read today's date with `date +%Y-%m-%d`.

Edit the article.md:
- Remove the `draft: true` line entirely.
- Replace the `date:` value with today's date.

Leave `title`, `subtitle`, `tags`, `substack_url`, `hero_image`, `reading_time` untouched.

## Step 4: Rename directory and file paths to match new date (if date changed)

Articles live at `content/articles/YYYY/MM/DD-slug/article.md` — `YYYY/MM` come from the frontmatter `date:`, and the directory name is the zero-padded **day** plus the slug (e.g. `content/articles/2026/06/11-rent-the-loop-build-the-moat/`). `build.py` derives year/month/date from frontmatter and uses the directory name verbatim as the URL slug, so the path only needs to carry the day. If the new date differs from the old one, the directory name needs to match:

1. Compute new path: `content/articles/<new-YYYY>/<new-MM>/<new-DD>-<slug>/` — zero-pad `<new-DD>` (e.g. `08`, `11`) so directories sort chronologically.
2. If different from current path, `mkdir -p` the new parent and `git mv` the directory so history is preserved.
3. If the parent month/year directory is now empty, remove it.

The slug portion (everything after the `DD-` prefix) stays the same, so the world key and `web/img/worlds/<key>/` stay valid.

No Substack paste file is generated. Substack's Import tool pulls a published post straight from its canonical URL — body, formatting, and images — so a hand-formatted paste artifact is redundant once the site is deployed. The cross-post happens after the rebuild, driven by the live URL (see the confirm step).

**Do NOT modify `article.md`** for any downstream surface — the site article is canonical; Substack is downstream.

## Step 5: Confirm

Compute the live URL: read `SITE_URL` from `.env` (fall back to `yoursite.com`), and join it with the new public path `/articles/YYYY/MM/DD-slug/`. The last segment is the full directory name, day prefix included.

Tell the user:
- Article title + new path
- Old draft URL is now dead; new public URL will be `{SITE_URL}/articles/YYYY/MM/DD-slug/` after rebuild
- World status from Step 2: complete, or what is missing and what the page shows without it
- What changes on the site, all expected: this essay becomes number 01 and every older essay's number goes up by one; it takes the first place in the homepage's five worlds, and the essay that was fifth leaves the homepage; its "Next essay" block points to the previous newest essay
- Remind: "Rebuild and deploy first: `bash scripts/pipeline.sh --skip-scrape` (or `uv run python web/build.py` to build only). Substack's import reads the live page, so it has to be deployed before you import."
- Remind: "To cross-post to Substack: use its **Import** tool (New post → Import) and point it at the live URL `{SITE_URL}/articles/YYYY/MM/DD-slug/`. It pulls in the body, formatting, and images. Check the imported draft before you send it: the essay page now also carries the world's floating objects and, for a split hero, its depth layers, and none of those belong in the post. Then set the post's canonical URL (Settings → SEO) to that same URL so SEO stays pointed at your site."
- Remind: "The hero image is now published. From here on it is never regenerated, re-encoded, or replaced, because social networks use it."
- Remind: "After publishing to Substack, grab the URL and add `substack_url:` to the article frontmatter."
