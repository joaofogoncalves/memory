// Round 2 sheets: themes.png, theme-N-<name>.png, thumbs.png. Reads the full-size renders that render-house.mjs wrote.
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { mkdir } from 'node:fs/promises';
import { THEMES } from './house-themes.mjs';
const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = '/Users/joaogoncalves-tribe/Workspace/memory';
const require = createRequire(`${REPO}/charts/`);
const sharp = require('sharp');
const SRC = process.env.HOUSE_OUT || join(tmpdir(), 'chart-house-renders');
const D = `${REPO}/design/chart-examples/house`;
await mkdir(D, { recursive: true });

const CHARTS = ['contribution', 'floor-and-ceiling', 'contract-two-surfaces', 'four-shapes'];
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const FONT = 'font-family="Helvetica Neue, Helvetica, Arial, sans-serif"';
const txt = (x, y, s, size, o = {}) => `<text x="${x}" y="${y}" ${FONT} font-size="${size}" font-weight="${o.w || 400}" fill="${o.fill || '#1a1a1a'}" ${o.anchor ? `text-anchor="${o.anchor}"` : ''}>${esc(s)}</text>`;
const wrap = (s, n) => s.split(' ').reduce((ls, w) => ((ls.at(-1) + ' ' + w).trim().length > n ? ls.push(w) : (ls[ls.length - 1] = (ls.at(-1) + ' ' + w).trim()), ls), ['']);
const img = (th, chart, w) => sharp(`${SRC}/${th.slug}-${chart}.png`).resize(w, Math.round(w * 9 / 16)).toBuffer();

async function write(file, width, height, bg, comps, svgParts) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}">${svgParts.join('')}</svg>`;
  await sharp({ create: { width, height, channels: 3, background: bg } })
    .composite([...comps, { input: Buffer.from(svg), left: 0, top: 0 }])
    .png({ compressionLevel: 9, palette: true, colors: 256, quality: 100, dither: 0 }).toFile(file);
  console.log(file);
}
const frame = (x, y, w, h, c = '#d9d9d9') => `<rect x="${x - 0.5}" y="${y - 0.5}" width="${w + 1}" height="${h + 1}" fill="none" stroke="${c}"/>`;
const SWATCHES = [['bg', 'Ground'], ['surface', 'Card'], ['ink', 'Ink'], ['dim', 'Dim'], ['accent', 'Accent'], ['ink2', 'Rest']];

// 1. Overview: one row per theme.
{
  const M = 56, LAB = 560, W = 880, H = 495, G = 24, ROW = H + 56, HEAD = 150;
  const comps = [], parts = [
    txt(M, M + 40, 'Five candidate house themes', 46, { w: 700 }),
    txt(M, M + 84, 'Same two charts in every row. Left: the bar chart. Right: the two-card comparison. Hex values under each swatch.', 24, { fill: '#555555' }),
  ];
  for (const [i, th] of THEMES.entries()) {
    const y = M + HEAD + i * ROW, t = th.pal;
    parts.push(txt(M, y + 40, `${th.id}  ${th.name}`, 40, { w: 700 }));
    wrap(th.blurb, 44).forEach((l, k) => parts.push(txt(M, y + 80 + k * 28, l, 21, { fill: '#333333' })));
    wrap(th.type, 50).forEach((l, k) => parts.push(txt(M, y + 180 + k * 24, l, 18, { fill: '#666666' })));
    SWATCHES.forEach(([key, label], k) => {
      const sx = M + k * 84, sy = y + 262;
      parts.push(`<rect x="${sx}" y="${sy}" width="72" height="72" fill="${t[key]}" stroke="#bdbdbd"/>`,
        txt(sx, sy + 96, label, 16, { w: 700 }), txt(sx, sy + 118, t[key], 15, { fill: '#555555' }));
    });
    for (const [k, c] of ['contribution', 'floor-and-ceiling'].entries()) {
      const x = M + LAB + k * (W + G);
      comps.push({ input: await img(th, c, W), left: x, top: y });
      parts.push(frame(x, y, W, H));
    }
  }
  await write(`${D}/themes.png`, 2 * M + LAB + 2 * W + G, 2 * M + HEAD + THEMES.length * ROW - 56, '#ffffff', comps, parts);
}

// 2. One 2 x 2 sheet per theme.
for (const th of THEMES) {
  const M = 48, W = 1040, H = 585, G = 28, HEAD = 128, t = th.pal;
  const comps = [], parts = [
    txt(M, M + 38, `Theme ${th.id}: ${th.name}`, 42, { w: 700 }),
    txt(M, M + 78, `${th.blurb}  Ground ${t.bg} · card ${t.surface} · ink ${t.ink} · accent ${t.accent} · rest ${t.ink2}`, 21, { fill: '#555555' }),
  ];
  for (const [i, c] of CHARTS.entries()) {
    const x = M + (i % 2) * (W + G), y = M + HEAD + Math.floor(i / 2) * (H + G);
    comps.push({ input: await img(th, c, W), left: x, top: y });
    parts.push(frame(x, y, W, H));
  }
  await write(`${D}/theme-${th.id}-${th.slug}.png`, 2 * M + 2 * W + G, 2 * M + HEAD + 2 * H + G, '#ffffff', comps, parts);
}

// 3. Thumbnails on a white page and a near-black page.
{
  const M = 40, LAB = 170, W = 400, H = 225, G = 16, RG = 28, HEAD = 96;
  const halfW = M + LAB + 4 * W + 3 * G + M, height = HEAD + THEMES.length * (H + RG) - RG + M;
  // The dark half goes under the thumbnails, so it is a composite of its own, not part of the text overlay.
  const comps = [{ input: { create: { width: halfW, height, channels: 3, background: '#0f0f0f' } }, left: halfW, top: 0 }], parts = [];
  for (const [side, ox] of [0, halfW].entries()) {
    const fg = side ? '#f2f2f2' : '#1a1a1a', sub = side ? '#a8a8a8' : '#555555';
    parts.push(txt(ox + M, 58, side ? 'On a near-black page (#0f0f0f)' : 'On a white page (#ffffff)', 30, { w: 700, fill: fg }),
      txt(ox + M + 520, 58, '400 px thumbnails, the size a feed shows', 20, { fill: sub }));
    for (const [i, th] of THEMES.entries()) {
      const y = HEAD + i * (H + RG);
      parts.push(txt(ox + M, y + 34, `${th.id}`, 30, { w: 700, fill: fg }), txt(ox + M, y + 66, th.name, 22, { fill: fg }));
      for (const [k, c] of CHARTS.entries()) comps.push({ input: await img(th, c, W), left: ox + M + LAB + k * (W + G), top: y });
    }
  }
  await write(`${D}/thumbs.png`, 2 * halfW, height, '#ffffff', comps, parts);
}
