# Design explorations

Static mockups from the December 2026 homepage and essay-page redesign. They use the real site content.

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
