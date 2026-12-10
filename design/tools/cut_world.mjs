// Build the images for one world in web/img/worlds/<key>/.
//
// Usage (from anywhere):
//   node design/tools/cut_world.mjs <world-key> [--items sheet.png]
//        [--layers layer0.png layer1.png layer2.png] [--flat] [--out <dir>]
//
// --items   Transparent sheet of floating objects. Each object becomes item-N.webp
//           (half the sheet scale, WebP quality 88). Old item files are removed first.
//           Fragments and objects cropped by the sheet edge are dropped.
// --layers  Three registered depth layers of the hero: background, subject, nearest
//           object. Written as plate-0.webp (opaque, quality 82) and plate-1.webp,
//           plate-2.webp (alpha, quality 88), each 1800 px wide.
// --flat    Remove any plates and mark the hero as flat.
// --out     Output root. Defaults to web/img/worlds in this repo.
//
// manifest.json is created or updated in place:
//   {"sprites": [{"f", "cx", "cy", "w"}], "layers": []}
// cx, cy, and w are fractions of the sheet: the object's center and its width.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const sharp = createRequire(path.join(ROOT, 'charts') + path.sep)('sharp');

const CELL = 8;            // Find objects on the alpha channel at 1/8 scale.
const ALPHA_MIN = 24;      // A cell counts as part of an object above this alpha.
const REACH = 2;           // Cells this close together belong to one object.
const MIN_CELLS = 90;      // Smaller components are fragments and are dropped.
const PAD = 2;             // Padding around each object, in cells.
const MIN_SPRITES = 6;
const MAX_SPRITES = 9;
const PLATE_WIDTH = 1800;

function parseArgs(argv) {
  const opts = { key: null, items: null, layers: null, flat: false, out: path.join(ROOT, 'web', 'img', 'worlds') };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--items') opts.items = argv[++i];
    else if (a === '--layers') { opts.layers = argv.slice(i + 1, i + 4); i += 3; }
    else if (a === '--flat') opts.flat = true;
    else if (a === '--out') opts.out = argv[++i];
    else if (!opts.key && !a.startsWith('--')) opts.key = a;
    else throw new Error(`unexpected argument: ${a}`);
  }
  if (!opts.key || (!opts.items && !opts.layers && !opts.flat)) {
    throw new Error('usage: cut_world.mjs <world-key> [--items sheet.png] [--layers l0.png l1.png l2.png] [--flat] [--out dir]');
  }
  if (opts.layers && (opts.layers.length !== 3 || opts.layers.some(f => !f || f.startsWith('--')))) {
    throw new Error('--layers takes exactly three files: background, subject, nearest object');
  }
  if (opts.layers && opts.flat) throw new Error('use either --layers or --flat');
  if (!/^[a-z0-9][a-z0-9-]*$/.test(opts.key)) throw new Error(`not a world key: ${opts.key}`);
  for (const f of [opts.items, ...(opts.layers || [])]) {
    if (f && !fs.existsSync(f)) throw new Error(`file not found: ${f}`);
  }
  return opts;
}

// Connected components on the downscaled alpha channel. Returns boxes in cells.
function findObjects(alpha, w, h) {
  const seen = new Uint8Array(w * h);
  const boxes = [];
  for (let start = 0; start < w * h; start++) {
    if (seen[start] || alpha[start] < ALPHA_MIN) continue;
    let x0 = w, y0 = h, x1 = 0, y1 = 0, cells = 0;
    const queue = [start];
    seen[start] = 1;
    while (queue.length) {
      const c = queue.pop();
      const x = c % w, y = (c / w) | 0;
      cells++;
      if (x < x0) x0 = x;
      if (x > x1) x1 = x;
      if (y < y0) y0 = y;
      if (y > y1) y1 = y;
      for (let dy = -REACH; dy <= REACH; dy++) {
        for (let dx = -REACH; dx <= REACH; dx++) {
          const nx = x + dx, ny = y + dy;
          if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
          const n = ny * w + nx;
          if (!seen[n] && alpha[n] >= ALPHA_MIN) { seen[n] = 1; queue.push(n); }
        }
      }
    }
    boxes.push({ x0, y0, x1, y1, cells });
  }
  return boxes;
}

async function cutItems(sheet, dir) {
  const meta = await sharp(sheet).metadata();
  if (!meta.hasAlpha) throw new Error(`${sheet} has no alpha channel; regenerate it with --bg transparent`);
  const w = Math.round(meta.width / CELL), h = Math.round(meta.height / CELL);
  const alpha = await sharp(sheet).resize(w, h, { fit: 'fill' }).extractChannel(3).raw().toBuffer();
  const found = findObjects(alpha, w, h);
  const whole = found.filter(b => b.cells > MIN_CELLS);
  const fragments = found.length - whole.length;
  // An object that touches the sheet edge is cropped and shows a straight cut when it floats.
  let boxes = whole.filter(b => b.x0 > 0 && b.y0 > 0 && b.x1 < w - 1 && b.y1 < h - 1);
  const cropped = whole.length - boxes.length;
  let extra = 0;
  if (boxes.length > MAX_SPRITES) {
    // Keep the largest objects, in sheet order.
    const keep = new Set([...boxes].sort((a, b) => b.cells - a.cells).slice(0, MAX_SPRITES));
    extra = boxes.length - MAX_SPRITES;
    boxes = boxes.filter(b => keep.has(b));
  }
  for (const f of fs.readdirSync(dir)) if (/^item-\d+\.webp$/.test(f)) fs.unlinkSync(path.join(dir, f));
  const sprites = [];
  for (const [j, b] of boxes.entries()) {
    const left = Math.max(0, (b.x0 - PAD) * CELL), top = Math.max(0, (b.y0 - PAD) * CELL);
    const width = Math.min(meta.width - left, (b.x1 - b.x0 + 1 + PAD * 2) * CELL);
    const height = Math.min(meta.height - top, (b.y1 - b.y0 + 1 + PAD * 2) * CELL);
    const f = `item-${j}.webp`;
    await sharp(sheet).extract({ left, top, width, height }).resize({ width: Math.round(width / 2) })
      .webp({ quality: 88, alphaQuality: 90 }).toFile(path.join(dir, f));
    sprites.push({
      f,
      cx: +((left + width / 2) / meta.width).toFixed(4),
      cy: +((top + height / 2) / meta.height).toFixed(4),
      w: +(width / meta.width).toFixed(4),
    });
  }
  console.log(`sprites: ${sprites.length} (dropped ${fragments} fragments, ${cropped} cropped by the sheet edge${extra ? `, ${extra} smallest objects` : ''})`);
  if (sprites.length < MIN_SPRITES) {
    console.error(`warning: only ${sprites.length} sprites; a world needs ${MIN_SPRITES} to ${MAX_SPRITES}. Objects may be fused or the sheet may be sparse.`);
    process.exitCode = 2;
  }
  return sprites;
}

async function cutLayers(files, dir) {
  const base = await sharp(files[0]).metadata();
  const height = Math.round(PLATE_WIDTH * base.height / base.width);
  const names = [];
  for (const [j, file] of files.entries()) {
    const meta = await sharp(file).metadata();
    if (j > 0 && !meta.hasAlpha) throw new Error(`${file} has no alpha channel; layers 1 and 2 need transparency`);
    if (Math.abs(meta.width / meta.height - base.width / base.height) > 0.01) {
      throw new Error(`${file} is ${meta.width}x${meta.height}; it does not match layer 0 (${base.width}x${base.height})`);
    }
    const name = `plate-${j}.webp`;
    let img = sharp(file).resize(PLATE_WIDTH, height, { fit: 'fill' });
    img = j === 0 ? img.removeAlpha().webp({ quality: 82 }) : img.webp({ quality: 88, alphaQuality: 90 });
    await img.toFile(path.join(dir, name));
    names.push(name);
  }
  console.log(`layers: ${names.join(', ')} at ${PLATE_WIDTH}x${height}`);
  return names;
}

let opts;
try {
  opts = parseArgs(process.argv.slice(2));
} catch (err) {
  console.error(err.message);
  process.exit(1);
}
const dir = path.join(opts.out, opts.key);
fs.mkdirSync(dir, { recursive: true });
const manifestPath = path.join(dir, 'manifest.json');
const manifest = fs.existsSync(manifestPath) ? JSON.parse(fs.readFileSync(manifestPath, 'utf8')) : {};
manifest.sprites ??= [];
manifest.layers ??= [];
if (opts.items) manifest.sprites = await cutItems(opts.items, dir);
if (opts.layers) manifest.layers = await cutLayers(opts.layers, dir);
if (opts.flat) {
  for (const f of fs.readdirSync(dir)) if (/^plate-\d+\.webp$/.test(f)) fs.unlinkSync(path.join(dir, f));
  manifest.layers = [];
  console.log('layers: none (flat hero)');
}
fs.writeFileSync(manifestPath, JSON.stringify({ sprites: manifest.sprites, layers: manifest.layers }, null, 1) + '\n');
console.log(`wrote ${path.relative(ROOT, manifestPath)}`);
