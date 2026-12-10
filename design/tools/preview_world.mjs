// Preview a hero image as the plate on a world's ground color, before it is the essay's hero.
//
// Usage (from anywhere):
//   node design/tools/preview_world.mjs <image> --out <file.png>
//        (--world <key> | --ground '#hex' [--wordc '#hex'] [--word Word]) [--sprites]
//   node design/tools/preview_world.mjs <image> --save-hero <new-article-dir>/media/hero.jpg
//
// --world    World key in config/worlds.yaml. Supplies the ground, the word color, and the word.
// --ground   Page color, when the world has no entry yet. --wordc and --word are optional with it
//            and also override the entry's values.
// --sprites  Also draw the world's floating objects from web/img/worlds/<key>/ (needs --world).
// --out      PNG to write. Keep it in a scratch folder outside the repo.
// --save-hero Save the chosen candidate as a new essay's hero: a centered 16:10 crop at
//            1440 x 900, JPEG. The target must end in .jpg and must not exist yet, so this
//            can never replace a hero. Use it only for a draft that has no hero.
//
// The PNG has two parts. The top is the homepage at 1440 x 900: ground, giant word, and the
// plate at its real position, size, radius, and tilt, cropped the way a split hero is at rest
// (a flat hero shows slightly more). The bottom strip shows the other crops of the same file:
// the round picker thumbnail (real size and enlarged), the homepage card, the 4:3 tile that phones show,
// and a 1.91:1 link preview. The word uses a system font, so its letter shapes are approximate.
//
// The image is only read. Nothing is written except --out and --save-hero.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const sharp = createRequire(path.join(ROOT, 'charts') + path.sep)('sharp');

// Geometry from web/css/home.css at a 1440 x 900 viewport, drawn at S times that size.
const S = 1.5;
const VW = 1440, VH = 900, STRIP = 300;
const ORBIT = { x: 0.36 * VW, y: 0.09 * VH, w: 0.64 * VW, h: 0.78 * VH };   // .orbit
const PLATE_W = 0.66 * ORBIT.w * 0.92, PLATE_H = PLATE_W / 1.6;             // .plate, scale(.92)
const PLATE_CX = ORBIT.x + 0.55 * ORBIT.w, PLATE_CY = ORBIT.y + 0.49 * ORBIT.h;
const PLATE_RADIUS = 18 * 0.92, PLATE_TILT = -2.2;
const LAYER_ZOOM = 1.14;                                                    // .plate.layered .pl
const DEPTHS = [0.35, 1.0, 0.6, 1.7, 0.45, 1.25, 0.8, 2.1, 0.55];           // web/worlds.py

function parseArgs(argv) {
  const o = { image: null, out: null, world: null, ground: null, wordc: null, word: null, sprites: false, 'save-hero': null };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--sprites') o.sprites = true;
    else if (['--out', '--world', '--ground', '--wordc', '--word', '--save-hero'].includes(a)) o[a.slice(2)] = argv[++i];
    else if (!o.image && !a.startsWith('--')) o.image = a;
    else throw new Error(`unexpected argument: ${a}`);
  }
  o.save = o['save-hero'];
  if (!o.image || (!o.out && !o.save) || (o.out && !o.world && !o.ground)) {
    throw new Error("usage: preview_world.mjs <image> --out <file.png> (--world <key> | --ground '#hex' [--wordc '#hex'] [--word Word]) [--sprites]\n       preview_world.mjs <image> --save-hero <new-article-dir>/media/hero.jpg");
  }
  if (!fs.existsSync(o.image)) throw new Error(`file not found: ${o.image}`);
  if (o.sprites && !o.world) throw new Error('--sprites needs --world');
  if (o.out && path.resolve(o.out).startsWith(path.join(ROOT, 'content') + path.sep)) throw new Error('--out must not be under content/');
  if (o.save && !/\.jpe?g$/i.test(o.save)) throw new Error('--save-hero target must end in .jpg');
  if (o.save && fs.existsSync(o.save)) throw new Error(`refusing to overwrite an existing file: ${o.save}`);
  return o;
}

// Read word, ground, and wordc for one key. The file has a fixed shape: two-space keys, four-space fields.
function readWorld(key) {
  const lines = fs.readFileSync(path.join(ROOT, 'config', 'worlds.yaml'), 'utf8').split('\n');
  const first = lines.findIndex(l => /^worlds:\s*$/.test(l));
  const start = lines.findIndex((l, i) => i > first && l.replace(/\s+$/, '') === `  ${key}:`);
  if (start < 0) throw new Error(`no world "${key}" in config/worlds.yaml; pass --ground instead`);
  const world = {};
  for (const line of lines.slice(start + 1)) {
    if (/^ {2}\S/.test(line)) break;
    const m = line.match(/^ {4}(word|ground|wordc):\s*['"]?([^'"]+?)['"]?\s*$/);
    if (m) world[m[1]] = m[2];
  }
  return world;
}

function hexToRgb(hex) {
  const h = hex.replace('#', '');
  if (!/^[0-9a-f]{6}$/i.test(h)) throw new Error(`not a 6-digit hex color: ${hex}`);
  return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
}

// A word color for a ground that has none yet: the ground, moved a little toward white or black.
function nearTone(ground) {
  const rgb = hexToRgb(ground);
  const light = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / 255 > 0.5;
  return '#' + rgb.map(c => Math.round(c + ((light ? 0 : 255) - c) * 0.08).toString(16).padStart(2, '0')).join('');
}

const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const px = n => Math.round(n * S);

// The part of the image a box of the given aspect ratio shows with object-fit: cover, then zoomed in.
function coverRegion(meta, aspect, zoom = 1, heightShare = 1) {
  let w = meta.width, h = meta.height;
  if (w / h > aspect) w = h * aspect; else h = w / aspect;
  w /= zoom; h = h / zoom * heightShare;
  return { left: Math.round((meta.width - w) / 2), top: Math.round((meta.height - h) / 2), width: Math.round(w), height: Math.round(h) };
}

async function crop(image, meta, region, width, height, radius) {
  const mask = Buffer.from(`<svg width="${width}" height="${height}"><rect width="${width}" height="${height}" rx="${radius}" ry="${radius}"/></svg>`);
  return sharp(image).extract(region).resize(width, height, { fit: 'fill' }).ensureAlpha()
    .composite([{ input: mask, blend: 'dest-in' }]).png().toBuffer();
}

async function spriteLayers(key) {
  const dir = path.join(ROOT, 'web', 'img', 'worlds', key);
  const manifest = path.join(dir, 'manifest.json');
  if (!fs.existsSync(manifest)) throw new Error(`no manifest for "${key}"; cut the object sheet first`);
  const sprites = (JSON.parse(fs.readFileSync(manifest, 'utf8')).sprites || []).slice(0, 7);
  const under = [], over = [];
  for (const [j, s] of sprites.entries()) {
    const k = DEPTHS[j % DEPTHS.length];
    let img = sharp(path.join(dir, s.f)).resize({ width: Math.max(8, px(s.w * 0.6 * ORBIT.w)) })
      .rotate((j * 37) % 50 - 25, { background: { r: 0, g: 0, b: 0, alpha: 0 } });
    if (k > 1.5) img = img.blur(3 * S); else if (k < 0.5) img = img.blur(1.5 * S);
    const input = await img.png().toBuffer();
    const m = await sharp(input).metadata();
    const layer = {
      input,
      left: Math.round(px(ORBIT.x + s.cx * ORBIT.w) - m.width / 2),
      top: Math.round(px(ORBIT.y + s.cy * ORBIT.h) - m.height / 2),
    };
    (k > 1.5 ? over : under).push(layer);
  }
  return { under, over };
}

async function main() {
  const o = parseArgs(process.argv.slice(2));
  if (o.save) {
    // The 'wx' flag fails if the file appeared since the check, so an existing hero is never replaced.
    const jpeg = await sharp(o.image).extract(coverRegion(await sharp(o.image).metadata(), 1.6))
      .resize(1440, 900, { fit: 'fill' }).jpeg({ quality: 92, chromaSubsampling: '4:4:4' }).toBuffer();
    fs.mkdirSync(path.dirname(path.resolve(o.save)), { recursive: true });
    fs.writeFileSync(o.save, jpeg, { flag: 'wx' });
    console.log(`saved ${o.save} (1440 x 900)`);
  }
  if (!o.out) return;
  const entry = o.world ? readWorld(o.world) : {};
  const ground = o.ground || entry.ground;
  const wordc = o.wordc || (o.ground ? null : entry.wordc) || nearTone(ground);
  const word = (o.word || entry.word || 'Essay').toUpperCase();
  const dark = hexToRgb(ground).reduce((a, c, i) => a + c * [0.2126, 0.7152, 0.0722][i], 0) / 255 < 0.5;
  const ink = dark ? '#ffffff' : '#000000';
  const meta = await sharp(o.image).metadata();

  // Ground, giant word, plate shadow, and the labels of the strip.
  const W = px(VW), H = px(VH + STRIP), pw = px(PLATE_W), ph = px(PLATE_H);
  const fontSize = px(0.25 * VW);
  const stripY = px(VH), labelY = px(VH + 40), boxY = px(VH + 62), boxH = px(170);
  const boxes = [
    { label: 'Picker, real size', kind: 'thumb', w: px(54), h: px(54) },
    { label: 'Picker, enlarged', kind: 'thumb', w: boxH, h: boxH },
    { label: 'Homepage card', kind: 'card', w: Math.round(boxH * 16 / 11), h: boxH },
    { label: 'Tile on phones, 4:3', kind: 'tile', w: Math.round(boxH * 4 / 3), h: boxH },
    { label: 'Link preview, 1.91:1', kind: 'social', w: Math.round(boxH * 1.91), h: boxH },
  ];
  let x = px(48);
  for (const b of boxes) { b.x = x; x += Math.max(b.w, px(130)) + px(28); }
  const labels = boxes.map(b =>
    `<text x="${b.x}" y="${labelY}" font-family="Helvetica, Arial, sans-serif" font-size="${px(13)}" fill="${ink}" fill-opacity=".7">${esc(b.label)}</text>`).join('');
  const base = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">
  <defs><filter id="sh" x="-30%" y="-30%" width="160%" height="180%"><feGaussianBlur stdDeviation="${px(26)}"/></filter></defs>
  <rect width="${W}" height="${H}" fill="${ground}"/>
  <text x="${px(-0.015 * VW)}" y="${px(VH * 0.5 + 0.3 * 0.25 * VW)}" font-family="Archivo, 'Arial Black', Impact, 'Helvetica Neue', sans-serif" font-weight="900" font-size="${fontSize}" letter-spacing="${-0.05 * fontSize}" fill="${wordc}">${esc(word)}</text>
  <g transform="rotate(${PLATE_TILT} ${px(PLATE_CX)} ${px(PLATE_CY)})"><rect x="${px(PLATE_CX) - pw / 2}" y="${px(PLATE_CY) - ph / 2 + px(46)}" width="${pw}" height="${ph}" rx="${px(PLATE_RADIUS)}" fill="#000" fill-opacity=".42" filter="url(#sh)"/></g>
  <rect y="${stripY}" width="${W}" height="1" fill="${ink}" fill-opacity=".25"/>
  ${labels}
</svg>`);

  // The plate: crop, round the corners, tilt.
  const plate = await sharp(await crop(o.image, meta, coverRegion(meta, 1.6, LAYER_ZOOM), pw, ph, px(PLATE_RADIUS)))
    .rotate(PLATE_TILT, { background: { r: 0, g: 0, b: 0, alpha: 0 } }).png().toBuffer();
  const pm = await sharp(plate).metadata();
  const plateLayer = { input: plate, left: Math.round(px(PLATE_CX) - pm.width / 2), top: Math.round(px(PLATE_CY) - pm.height / 2) };

  // The other crops of the same file.
  const regions = {
    thumb: coverRegion(meta, 1),                    // _home_small_image: centered square, shown round
    card: coverRegion(meta, 16 / 13.2, 1, 1 / 1.2), // .e .th: 16:11 window on an image 120% tall
    tile: coverRegion(meta, 4 / 3),                 // archive and topic tiles on phones
    social: coverRegion(meta, 1.91),                // link previews on social networks
  };
  const strip = [];
  for (const b of boxes) {
    const radius = b.kind === 'thumb' ? b.w / 2 : px(8);
    strip.push({ input: await crop(o.image, meta, regions[b.kind], b.w, b.h, radius), left: b.x, top: boxY });
  }

  const sprites = o.sprites ? await spriteLayers(o.world) : { under: [], over: [] };
  fs.mkdirSync(path.dirname(path.resolve(o.out)), { recursive: true });
  await sharp(base).composite([...sprites.under, plateLayer, ...sprites.over, ...strip]).png().toFile(o.out);
  console.log(`wrote ${o.out} (${W} x ${H}; ground ${ground}, word ${word})`);
}

main().catch(err => { console.error(err.message); process.exit(1); });
