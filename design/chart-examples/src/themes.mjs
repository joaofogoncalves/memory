// Scratch theme definitions for the palette comparison. Not part of the repo renderer.
export const hex2rgb = (h) => { h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
export const rgb2hex = (c) => '#' + c.map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
export const mix = (a, b, t) => { const A = hex2rgb(a), B = hex2rgb(b); return rgb2hex(A.map((v, i) => v + (B[i] - v) * t)); };
export const rgba = (h, a) => `rgba(${hex2rgb(h).join(', ')}, ${a})`;
const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
export const lum = (h) => { const [r, g, b] = hex2rgb(h).map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };

// Raw palettes. `surface` is optional (derived when missing).
export const RAW = {
  house: { bg: '#f4efe6', ink: '#1b1814', dim: '#6a6258', accent: '#b8390e', surface: '#fbf8f2' },
};

// Worlds copied from config/worlds.yaml (read-only source).
export const WORLDS = {
  'lead-time': { ground: '#bcd24a', wordc: '#c8dc5f', text: '#161c05', dim: '#4a5a12', accent: '#1d4a1c',
    read: { bg: '#f7f8e6', text: '#161c05', dim: '#5d6a2a', accent: '#3f6212' } },
  'real-ai-skill': { ground: '#f097ae', wordc: '#f4a6ba', text: '#260a14', dim: '#742a40', accent: '#5c1230',
    read: { bg: '#fbf1f2', text: '#260a14', dim: '#845563', accent: '#a12a56' } },
  'two-features': { ground: '#e9e0cd', wordc: '#dcd1ba', text: '#1b1612', dim: '#6b6053', accent: '#8f1d1d',
    read: { bg: '#f5efe2', text: '#1b1612', dim: '#73685a', accent: '#8f1d1d' } },
  'nurse': { ground: '#16231b', wordc: '#1e3226', text: '#f2ebda', dim: '#9db0a1', accent: '#f0b354',
    read: { bg: '#101a14', text: '#e7e2d4', dim: '#92a395', accent: '#f0b354' } },
};
for (const [k, w] of Object.entries(WORLDS)) {
  RAW[`${k}:page`] = { bg: w.ground, ink: w.text, dim: w.dim, accent: w.accent, surface: w.wordc };
  RAW[`${k}:read`] = { bg: w.read.bg, ink: w.read.text, dim: w.read.dim, accent: w.read.accent };
}

export function derive(raw) {
  const { bg, ink, dim, accent } = raw;
  const surface = raw.surface || mix(bg, ink, 0.05);
  const t = {
    bg, ink, dim, accent, surface,
    border: mix(bg, ink, 0.2),
    borderStrong: mix(bg, ink, 0.5),
    ink2: mix(bg, ink, 0.58),
    ink3: mix(bg, ink, 0.32),
    grid: rgba(ink, 0.14),
    gridStrong: rgba(ink, 0.24),
    accentFill: rgba(accent, 0.28),
    ink2Fill: rgba(ink, 0.14),
    hlFill: mix(surface, accent, 0.1),
    accentText: accent,
  };
  return t;
}

export function report(name) {
  const t = derive(RAW[name]);
  const c = (a, b) => contrast(a, b).toFixed(2);
  return {
    theme: name,
    'ink/bg': c(t.ink, t.bg), 'dim/bg': c(t.dim, t.bg), 'dim/surf': c(t.dim, t.surface),
    'acc/bg': c(t.accent, t.bg), 'acc/surf': c(t.accent, t.surface), 'acc/hl': c(t.accent, t.hlFill),
    'acc/ink': c(t.accent, t.ink), 'ink2/bg': c(t.ink2, t.bg), 'acc/ink2': c(t.accent, t.ink2), 'arrow/bg': c(t.borderStrong, t.bg),
  };
}
if (/(^|\/)themes\.mjs$/.test(process.argv[1] || '')) console.table(Object.keys(RAW).map(report));
