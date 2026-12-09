// Builds feed-a.png, feed-b.png and compare.png from the renders in design/chart-examples/.
import { createRequire } from 'node:module';
const require = createRequire('/Users/joaogoncalves-tribe/Workspace/memory/charts/');
const sharp = require('sharp');
const D = '/Users/joaogoncalves-tribe/Workspace/memory/design/chart-examples';
const CHARTS = [
  { n: 'contribution', tpl: 'bar', essay: 'Lead Time Is the Wrong Half', world: 'ground #bcd24a · ink #161c05 · accent #1d4a1c' },
  { n: 'floor-and-ceiling', tpl: 'feature-compare', essay: "The Real AI Skill Isn't Prompting", world: 'ground #f097ae · ink #260a14 · accent #5c1230' },
  { n: 'contract-two-surfaces', tpl: 'flow', essay: 'Two Features, One Contract', world: 'ground #e9e0cd · ink #1b1612 · accent #8f1d1d' },
  { n: 'four-shapes', tpl: 'radar', essay: 'The Nurse Is Harder to Replace Than the Neurosurgeon', world: 'ground #16231b · ink #f2ebda · accent #f0b354' },
];
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const FONT = 'font-family="Helvetica Neue, Helvetica, Arial, sans-serif"';
const txt = (x, y, s, size, o = {}) => `<text x="${x}" y="${y}" ${FONT} font-size="${size}" font-weight="${o.w || 400}" fill="${o.fill || '#1a1a1a'}">${esc(s)}</text>`;

async function sheet(file, width, height, cells, svgParts) {
  const comps = [];
  for (const c of cells) comps.push({ input: await sharp(c.src).resize(c.w, c.h).toBuffer(), left: c.x, top: c.y });
  const frames = cells.map(c => `<rect x="${c.x - 0.5}" y="${c.y - 0.5}" width="${c.w + 1}" height="${c.h + 1}" fill="none" stroke="#d9d9d9"/>`).join('');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}">${frames}${svgParts.join('')}</svg>`;
  comps.push({ input: Buffer.from(svg), left: 0, top: 0 });
  await sharp({ create: { width, height, channels: 3, background: '#ffffff' } }).composite(comps).png({ compressionLevel: 9 }).toFile(file);
  console.log(file);
}

// Feed sheets: 2 x 2 on white, the way four posts from four essays would sit near each other.
async function feed(file, variant, title, sub, caption) {
  const M = 56, G = 40, W = 1120, H = 630, HEAD = 130, CAP = 64;
  const cells = [], parts = [txt(M, M + 40, title, 44, { w: 700 }), txt(M, M + 84, sub, 24, { fill: '#555555' })];
  CHARTS.forEach((c, i) => {
    const x = M + (i % 2) * (W + G), y = M + HEAD + Math.floor(i / 2) * (H + CAP + G);
    cells.push({ src: `${D}/${c.n}-${variant}.webp`, x, y, w: W, h: H });
    parts.push(txt(x, y + H + 38, caption(c), 22, { fill: '#555555' }));
  });
  await sheet(file, 2 * M + 2 * W + G, 2 * M + HEAD + 2 * (H + CAP) + G - 20, cells, parts);
}
await feed(`${D}/feed-a.png`, 'a', 'Option A: one house theme',
  'Every essay, one look. Paper #f4efe6 · ink #1b1814 · accent #b8390e. Shown on a white page.',
  (c) => `${c.essay}  (${c.tpl})`);
await feed(`${D}/feed-b.png`, 'b', "Option B: each essay's world",
  "Each chart takes its essay's page palette (ground, text, accent). Shown on a white page.",
  (c) => `${c.essay}  ·  ${c.world}`);

// Compare grid: four charts by three versions.
{
  const M = 48, G = 24, W = 880, H = 495, LAB = 300, HEAD = 150;
  const cols = [['original', 'Original (navy and teal)'], ['a', 'A: house theme'], ['b', "B: the essay's world (page palette)"]];
  const cells = [], parts = [
    txt(M, M + 40, 'Chart palettes for social exports: original, A, and B', 44, { w: 700 }),
    txt(M, M + 82, 'Same spec, same template, same 3200 × 1800 output. Only the colors change.', 24, { fill: '#555555' }),
  ];
  cols.forEach(([, label], ci) => parts.push(txt(M + LAB + ci * (W + G), M + HEAD - 18, label, 26, { w: 700 })));
  for (const [ri, c] of CHARTS.entries()) {
    const y = M + HEAD + ri * (H + G);
    parts.push(txt(M, y + 34, c.n, 24, { w: 700 }), txt(M, y + 68, `template: ${c.tpl}`, 20, { fill: '#555555' }));
    const words = c.essay.split(' '); const lines = ['']; // wrap the essay title into the label column
    for (const w of words) { if ((lines.at(-1) + ' ' + w).length > 26) lines.push(w); else lines[lines.length - 1] = (lines.at(-1) + ' ' + w).trim(); }
    lines.forEach((l, i) => parts.push(txt(M, y + 110 + i * 26, l, 20, { fill: '#555555' })));
    cols.forEach(([v], ci) => cells.push({ src: `${D}/${c.n}-${v}.webp`, x: M + LAB + ci * (W + G), y, w: W, h: H }));
  }
  await sheet(`${D}/compare.png`, 2 * M + LAB + 3 * W + 2 * G, 2 * M + HEAD + 4 * H + 3 * G, cells, parts);
}
