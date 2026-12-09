// Round 3 sheet: design/chart-examples/house/riso-variants.png. One row per Riso variant, three charts,
// swatches, and the accent and rest colors as simulated for red-green color blindness.
import { createRequire } from 'node:module';
import { THEMES3, cvd, simulate } from './house3-themes.mjs';
const REPO = '/Users/joaogoncalves-tribe/Workspace/memory';
const sharp = createRequire(`${REPO}/charts/`)('sharp');
const SRC = `${REPO}/design/directions/assets/house`;
const OUT = `${REPO}/design/chart-examples/house/riso-variants.png`;

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const FONT = 'font-family="Helvetica Neue, Helvetica, Arial, sans-serif"';
const txt = (x, y, s, size, o = {}) => `<text x="${x}" y="${y}" ${FONT} font-size="${size}" font-weight="${o.w || 400}" fill="${o.fill || '#1a1a1a'}">${esc(s)}</text>`;
const wrap = (s, n) => s.split(' ').reduce((ls, w) => ((ls.at(-1) + ' ' + w).trim().length > n ? ls.push(w) : (ls[ls.length - 1] = (ls.at(-1) + ' ' + w).trim()), ls), ['']);
const sw = (x, y, size, fill) => `<rect x="${x}" y="${y}" width="${size}" height="${size}" fill="${fill}" stroke="#bdbdbd"/>`;

const riso = THEMES3.filter(t => t.family === 'riso');
const M = 56, LAB = 620, W = 720, H = 405, G = 20, ROW = H + 60, HEAD = 150;
const CHARTS = ['four-shapes', 'contribution', 'floor-and-ceiling'];
const ROLES = [['bg', 'Ground'], ['surface', 'Card'], ['ink', 'Ink'], ['dim', 'Dim'], ['accent', 'Accent'], ['ink2', 'Rest'], ['on', 'On']];
const comps = [], parts = [
  txt(M, M + 40, 'Riso: five accent variations', 46, { w: 700 }),
  txt(M, M + 84, 'Same stock, ink, and treatment in every row. Only the accent and the "rest" color change. The small pairs show accent and rest as simulated for red-green color blindness.', 22, { fill: '#555555' }),
];
for (const [i, th] of riso.entries()) {
  const y = M + HEAD + i * ROW, t = th.pal, v = cvd(th);
  parts.push(txt(M, y + 36, th.name, 36, { w: 700 }));
  wrap(th.note, 52).forEach((l, k) => parts.push(txt(M, y + 72 + k * 26, l, 20, { fill: '#333333' })));
  ROLES.forEach(([key, label], k) => {
    const sx = M + k * 80, sy = y + 146;
    parts.push(sw(sx, sy, 68, t[key]), txt(sx, sy + 90, label, 15, { w: 700 }), txt(sx, sy + 110, t[key], 14, { fill: '#555555' }));
  });
  [['deutan', 'Deuteranopia'], ['protan', 'Protanopia']].forEach(([kind, label], k) => {
    const sx = M + k * 290, sy = y + 300;
    parts.push(sw(sx, sy, 44, simulate(t.accent, kind)), sw(sx + 48, sy, 44, simulate(t.ink2, kind)),
      txt(sx + 104, sy + 18, label, 15, { w: 700 }), txt(sx + 104, sy + 40, `color difference ${v[kind === 'deutan' ? 'dE deutan' : 'dE protan']}`, 14, { fill: '#555555' }));
  });
  parts.push(txt(M, y + 380, `Normal vision: color difference ${v['dE normal']}, lightness L* ${v['L* acc']} against ${v['L* rest']}`, 14, { fill: '#555555' }));
  for (const [k, c] of CHARTS.entries()) {
    const x = M + LAB + k * (W + G);
    comps.push({ input: await sharp(`${SRC}/chart-${th.id}-${c}.webp`).resize(W, H).toBuffer(), left: x, top: y });
    parts.push(`<rect x="${x - 0.5}" y="${y - 0.5}" width="${W + 1}" height="${H + 1}" fill="none" stroke="#d9d9d9"/>`);
  }
}
const width = 2 * M + LAB + 3 * W + 2 * G, height = 2 * M + HEAD + riso.length * ROW - 60;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}">${parts.join('')}</svg>`;
await sharp({ create: { width, height, channels: 3, background: '#ffffff' } })
  .composite([...comps, { input: Buffer.from(svg), left: 0, top: 0 }])
  .png({ compressionLevel: 9, palette: true, colors: 256, quality: 100, dither: 0 }).toFile(OUT);
console.log(OUT);
