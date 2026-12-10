# Design explorations

Static mockups from the December 2026 redesign of the homepage, the essay pages, and then every other page. They use the real site content.

The mockups are a record of how the design was chosen. They are not the site: `web/build.py` generates the real pages, with styles in `web/css/` and colors in `config/worlds.yaml`. A change to a mockup changes nothing on the site, and the mockups are not kept in step with it.

## View the mockups

The mockups reference site images with relative paths, so serve them from inside the built site:

```bash
uv run python web/build.py
cp -R design/directions web/dist/_directions
python3 -m http.server -d web/dist 8000
```

Then open `http://127.0.0.1:8000/_directions/f-plates.html`.

A site rebuild deletes `web/dist/_directions`. Copy the folder again after each rebuild.

## What's here

| File | Direction |
|---|---|
| `a-paper`, `b-console`, `c-cinema` | First three directions |
| `b1-index`, `b2-bento`, `b2-amber`, `c1-essay-led`, `c2-author-led` | Variations on B and C |
| `d-specimen` | D: one themed world per essay |
| `e-diorama` | E: layered parallax scene |
| `f-plates` | **F (chosen):** each essay is a world. The page recolors, and the essay's published hero image sits on a tilted plate with floating objects. |
| `essay-1` to `essay-5` | Essay pages for direction F |

The floating objects and the depth layers in `assets/` are generated with Nano Banana 3. The depth layers are cut from the published hero images. The published hero images themselves don't change.

### House mockups

The pages that are not the homepage or an essay use one fixed look, the house world. Its theme is Riso Ink.

| File | What it shows |
|---|---|
| `directions/house-about.html` | The About page |
| `directions/house-posts.html` | The Posts list |
| `directions/house-post.html` | A post page |
| `directions/house-sheet.png`, `house-ink.png`, `house-riso-about.png` | Screenshots from choosing the theme |
| `directions/assets/house/` | The mockups' assets, with `themes.json`, the candidate palettes |
| `house-src/` | The parts that `house-src/build.py` assembles into the three HTML files. Its README explains the paths. |

Open a house mockup the same way, for example `http://127.0.0.1:8000/_directions/house-about.html`.

## Other folders

| Folder | What's in it |
|---|---|
| `chart-examples/` | Chart palette examples and the five house theme candidates, made for the decisions in `chart-plan.md` |
| `chart-plan.md` | The chart theming plan, with a "What was built" section at the top |
| `tools/` | The tools that make an essay's world images. These are in use, not a record: see `tools/README.md` |
