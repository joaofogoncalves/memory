# World tools

These tools create the images for an essay's world: the floating objects and the optional depth layers of the hero image. The palette, word, and tag line live in `config/worlds.yaml`. The images and their `manifest.json` live in `web/img/worlds/<key>/`.

The key is the article directory name without its date prefix. For example, `content/articles/2026/06/14-the-moat-that-walks-out-the-door/` has the key `the-moat-that-walks-out-the-door`.

## The one rule

Never modify, move, re-encode, or replace a file under `content/`. The published hero images are in use on social networks. The tools read the hero and write derived copies to `web/img/worlds/<key>/`. After you finish, run `git status --short content/`. It must print nothing.

## Requirements

- `GEMINI_API_KEY` in the repo `.env`. `gen_image.py` reads it and never prints it.
- `sharp`, installed with the chart renderer. If it's missing, run `npm install` in `charts/`.
- A scratch folder outside the repo for prompts, raw generations, and check images.

## Cost

A 2K image costs about $0.05. A world needs one image for the object sheet and three for the depth layers, so about $0.20 with layers or $0.05 without. Budget one retry for each.

## Create a world for a new essay

Run every command from the repo root.

### 1. Add the entry to `config/worlds.yaml`

Copy an existing entry and change the values. The comment at the top of the file explains each field.

- Pick a `word` of 4 to 9 letters that no other world uses.
- Pick a ground color that differs from the essays next to it by date. Don't use blue, teal, cyan, or navy.
- Look at the hero on the ground color. The hero must stand out from the ground.
- Check contrast (WCAG): `text` on `ground` at least 7:1, `dim` on `ground` at least 4.5:1, `accent` on `ground` at least 3:1, `on` on `accent` at least 4.5:1, `read.text` on `read.bg` at least 10:1, and `read.dim` and `read.accent` on `read.bg` at least 4.5:1.

### 2. Generate the object sheet

Write the prompt to a text file. Keep the pattern and change only the list of objects:

```text
Seven small objects floating in mid-air: {items}.

Composition: the pieces are spread sparsely across the whole frame, mostly near the edges and corners, leaving the centre empty. Sizes vary; a few are tilted or tumbling. Modern product photography: present-day design, matte materials, soft even studio light from the upper left. Fully transparent background (PNG with alpha), no shadows, no surface. No text, no letters, no numbers, no logos, no watermark.
```

Choose seven concrete, present-day objects that belong to the essay's subject, in colors that suit the palette. Light objects suit a dark ground. For example: "a blank white access keycard, a small black USB security key, a white wireless earbuds case, a short stack of blank orange sticky notes, a coiled white laptop charging cable, an office key fob, a matte black coffee tumbler lid".

Avoid these:

- Anything vintage, steampunk, or industrial-heritage. The set must not look like a history blog.
- Blue, teal, or cyan objects.
- People, faces, brand marks, and screens with readable content.
- Objects that carry numbers or letters, such as a calculator. Ask for a blank face instead.

Generate the sheet:

```bash
python3 -I design/tools/gen_image.py . /path/to/scratch/items.png /path/to/scratch/items.txt \
  --aspect 16:9 --size 2K --bg transparent
```

### 3. Cut the sheet into sprites

```bash
node design/tools/cut_world.mjs <key> --items /path/to/scratch/items.png
```

The cutter finds each object on the alpha channel and writes `item-N.webp` and the `sprites` list in `manifest.json`. It drops fragments and any object that the sheet edge crops. It warns if fewer than six sprites remain. A world needs six to nine.

Look at the sprites on the world's ground color before you accept them. Regenerate the sheet only if it's unusable: an opaque background, text, people, fused objects, an antique feel, or too few whole objects. If objects touch or the edge crops them, add this sentence to the composition paragraph and generate again:

```text
Every object is whole and fully inside the frame with a clear margin from the edges, and no two objects touch or overlap.
```

### 4. Decide whether the hero gets depth layers

Split the hero only if it has a clear main subject and something nearer the camera, or planes that separate cleanly. Leave it flat if it's a chart, a diagram, a wordmark, a single object on a plain backdrop, or a scene where the planes tangle together. A flat hero is a fine result.

To mark a hero as flat and remove any old plates:

```bash
node design/tools/cut_world.mjs <key> --flat
```

### 5. Split the hero into three layers

Write the prompt to a text file. Describe each layer for this hero and name what is in it:

```text
Decompose this image into exactly three full-canvas layers for a subtle parallax effect. Every layer must be the same pixel size as the source and stay registered with it. Return three images in this order:

Layer 0 (background, opaque): only {the setting}. Remove the main subject and the near-camera foreground object, and inpaint what would be behind them so the space looks complete.

Layer 1 (transparent background): only {the main subject}. Everything else fully transparent.

Layer 2 (transparent background): only {the nearest object}. Everything else fully transparent.

Keep the original lighting, colour, focus and grain. Do not add or redraw anything that is not in the source.
```

Pass the published hero as the input. The script only reads it:

```bash
python3 -I design/tools/gen_image.py . /path/to/scratch/split.png /path/to/scratch/split.txt \
  --inp content/articles/<year>/<month>/<dir>/media/<hero file> --think high --size 2K
```

The call returns three images: `split.png`, `split-1.png`, and `split-2.png`.

### 6. Check the split, then write the plates

Composite layers 0, 1, and 2 and compare the result with the original hero side by side. Accept the split only if all of these are true:

- The composite reads as the same picture: the same people and objects in the same places.
- Nothing is invented or repainted, and any text in the image is unchanged.
- There is no ghosting and there are no holes.
- Layers 1 and 2 have real transparency.

If the split fails, retry once with a clearer prompt. If it fails again, leave the hero flat.

The most common failure is a repainted scene. For the retry, replace the first paragraph with the following text, and describe layer 0 as "the source image with {the two objects} removed" plus a list of what must stay exactly as it is:

```text
Cut this image into exactly three full-canvas layers for a subtle parallax effect. This is a cut-out job, not a redraw: every visible pixel in layers 1 and 2 is copied from the source at the same position, and layer 0 is identical to the source everywhere except where the two cut-out objects were removed. Every layer must be the same pixel size as the source and stay registered with it. Return three images in this order:
```

If layer 0 only loses a small detail that nothing covers, such as a reflection on the floor, you can paste that region from the hero into a copy of layer 0 instead of generating again.

```bash
node design/tools/cut_world.mjs <key> --layers /path/to/scratch/split.png \
  /path/to/scratch/split-1.png /path/to/scratch/split-2.png
```

The cutter writes `plate-0.webp` (opaque), `plate-1.webp`, and `plate-2.webp` (alpha) at 1800 px wide and sets `layers` in `manifest.json`.

### 7. Verify

```bash
cd web && uv run python -c "
import worlds
w = worlds.get_world('<key>')
print(w['word'], w['configured'], len(w['sprites']), len(w['layers']))"
git status --short content/
```

The first command must print the word, `True`, six to nine sprites, and zero or three layers. The second must print nothing.

## What the tools do

| File | Purpose |
|---|---|
| `gen_image.py` | Calls the image model with a prompt file and optional input images (JPEG, PNG, or WebP). Saves every returned image. |
| `cut_world.mjs` | Cuts an object sheet into sprites, writes the three plates, and creates or updates `manifest.json`. You can pass `--items` and `--layers` together or one at a time. |

`manifest.json` has two lists. `sprites` holds one entry per object: `f` is the file name, and `cx`, `cy`, and `w` are the object's center and width as fractions of the sheet. `layers` holds the three plate file names, or nothing for a flat hero.
