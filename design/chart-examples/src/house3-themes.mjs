// Round 3: the seven fixed themes from design/directions/assets/house/themes.json, mapped onto the
// round 2 treatments by family (riso, ledger, marquee). Hex values come from the JSON file unchanged.
import { readFileSync } from 'node:fs';
import { THEMES as ROUND2 } from './house-themes.mjs';
import { rgba, hex2rgb, rgb2hex, contrast, lum } from './themes.mjs';

const REPO = '/Users/joaogoncalves-tribe/Workspace/memory';
const FILE = `${REPO}/design/directions/assets/house/themes.json`;
const BASE = { riso: 'riso', ledger: 'ledger', marquee: 'marquee' };
const STACK = { 'Archivo': '"Archivo", "Inter", sans-serif', 'Instrument Serif': '"Instrument Serif", Georgia, serif',
  'JetBrains Mono': '"JetBrains Mono", ui-monospace, monospace', 'Inter': '"Inter", -apple-system, sans-serif' };

// riso-ink has no chromatic accent, so text cannot be highlighted by color. Its highlights are solid ink blocks.
const inkCss = (t) => `
  .card.right { background: ${t.ink}; }
  .card.right::before { background: ${t.ink}; }
  .card.right .card-label, .card.right .card-title, .card.right li { color: ${t.on}; }
  .card.right li::before { background: ${t.on}; }
  .panel.hl .panel-label { background: ${t.ink}; color: ${t.on}; padding: 0 10px; box-shadow: 0 3px 0 ${t.ink}, 0 -3px 0 ${t.ink}; border-radius: 1px; }
`;

export const THEMES3 = JSON.parse(readFileSync(FILE, 'utf8')).themes.map((j) => {
  const b = ROUND2.find(t => t.slug === BASE[j.family]);
  const isInk = j.accent.toLowerCase() === j.ink.toLowerCase();
  const pal = { ...b.pal, bg: j.ground, surface: j.card, ink: j.ink, dim: j.dim, accent: j.accent, ink2: j.rest, on: j.on,
    hlFill: j.accent, hlText: j.on };
  // Riso highlights are solid in every chart type, so the radar's highlighted shape is nearly opaque.
  if (j.family === 'riso') Object.assign(pal, { accentFill: rgba(j.accent, 0.85), ink2Fill: rgba(j.rest, 0.3) });
  const titleCss = `.title { font-family: ${STACK[j.title_font]}; font-weight: ${j.title_weight}; font-stretch: ${j.title_stretch}; text-transform: ${j.title_case}; }`;
  return { ...b, id: j.id, slug: j.id, name: j.name, family: j.family, note: j.note, json: j, pal,
    fonts: { ...b.fonts, label: STACK[j.label_font] },
    css: (t) => b.css(t) + titleCss + (isInk ? inkCss(t) : '') };
});

// Color-vision simulation, Machado et al. 2009, severity 1.0, applied in linear RGB.
const M = {
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
  protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
};
const toLin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const toSrgb = (v) => { v = Math.min(1, Math.max(0, v)); return 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055); };
export function simulateRgb(rgb, kind) { const l = rgb.map(toLin); return M[kind].map(r => toSrgb(r[0] * l[0] + r[1] * l[1] + r[2] * l[2])); }
export const simulate = (hex, kind) => rgb2hex(simulateRgb(hex2rgb(hex), kind));
function lab(hex) {
  const [r, g, b] = hex2rgb(hex).map(toLin);
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const x = f((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047), y = f(0.2126 * r + 0.7152 * g + 0.0722 * b), z = f((0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883);
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}
export const deltaE = (a, b) => { const A = lab(a), B = lab(b); return Math.hypot(A[0] - B[0], A[1] - B[1], A[2] - B[2]); };
export const lightness = (hex) => lab(hex)[0];

export function cvd(th) {
  const { accent, ink2: rest } = th.pal, c = (a, b) => +contrast(a, b).toFixed(2), d = (a, b) => +deltaE(a, b).toFixed(1);
  const da = simulate(accent, 'deutan'), dr = simulate(rest, 'deutan'), pa = simulate(accent, 'protan'), pr = simulate(rest, 'protan');
  return { theme: th.slug, accent, rest, 'L* acc': +lightness(accent).toFixed(1), 'L* rest': +lightness(rest).toFixed(1),
    'lum ratio': c(accent, rest), 'dE normal': d(accent, rest), 'deutan acc': da, 'deutan rest': dr, 'dE deutan': d(da, dr),
    'protan acc': pa, 'protan rest': pr, 'dE protan': d(pa, pr), 'protan lum ratio': c(pa, pr) };
}
if ((process.argv[1] || '').endsWith('house3-themes.mjs')) {
  const c = (a, b) => +contrast(a, b).toFixed(2);
  console.table(THEMES3.map(th => { const t = th.pal; return { theme: th.slug, 'ink/bg': c(t.ink, t.bg), 'dim/bg': c(t.dim, t.bg), 'acc/bg': c(t.accent, t.bg), 'acc/card': c(t.accent, t.surface),
    'acc/ink': c(t.accent, t.ink), 'on/acc': c(t.on, t.accent), 'rest/bg': c(t.ink2, t.bg), 'rest/card': c(t.ink2, t.surface), 'acc/rest': c(t.accent, t.ink2) }; }));
  console.table(THEMES3.filter(t => t.family === 'riso').map(cvd));
}
