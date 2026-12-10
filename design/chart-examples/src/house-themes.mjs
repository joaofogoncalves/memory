// Round 2: five candidate house themes. Scratch only; not part of the repo renderer.
import { contrast, mix, rgba } from './themes.mjs';

const FONTS_URL = 'https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap';
const GROTESK = '"Space Grotesk", "Inter", sans-serif';
const INTER = '"Inter", -apple-system, sans-serif';
const MONO = '"JetBrains Mono", ui-monospace, monospace';
const ARCHIVO = '"Archivo", "Inter", sans-serif';
const SERIF = '"Instrument Serif", Georgia, serif';

// Fill in the derived roles a theme does not set.
function pal(p) {
  const d = {
    surface: mix(p.bg, p.ink, 0.05), on: p.bg,
    border: mix(p.bg, p.ink, 0.2), borderStrong: mix(p.bg, p.ink, 0.5),
    ink2: mix(p.bg, p.ink, 0.58), ink3: mix(p.bg, p.ink, 0.32),
    grid: rgba(p.ink, 0.14), gridStrong: rgba(p.ink, 0.24),
    accentFill: rgba(p.accent, 0.28), ink2Fill: rgba(p.ink, 0.14),
  };
  const t = { ...d, ...p };
  t.hlFill = p.hlFill || mix(t.surface, t.accent, 0.1);
  t.hlText = p.hlText || t.accent;
  return t;
}

export const THEMES = [
  {
    id: 1, slug: 'vermilion', name: 'Vermilion',
    blurb: 'Warm paper, soft cards, one burnt-red accent. The round 1 baseline.',
    type: 'Space Grotesk 700 titles, Inter body (the current chart type)',
    pal: pal({ bg: '#f4efe6', surface: '#fbf8f2', ink: '#1b1814', dim: '#514b42', accent: '#b8390e', on: '#fffaf3' }),
    fonts: { label: GROTESK, body: INTER, mono: MONO, chart: INTER },
    sig: `font-family:${INTER};font-weight:500;`,
    css: () => '',
  },
  {
    id: 2, slug: 'ledger', name: 'Ledger',
    blurb: 'Near-white, black hairlines, square corners, one green. Reads like a printed table.',
    type: 'Instrument Serif titles, JetBrains Mono labels, Inter body (site type)',
    pal: pal({ bg: '#fbfaf6', surface: '#fbfaf6', ink: '#0f0f0d', dim: '#4a4a45', accent: '#0c7a3d', on: '#ffffff',
      hlFill: '#0c7a3d', hlText: '#ffffff', border: '#0f0f0d', borderStrong: '#0f0f0d', ink2: '#8a8a85', grid: rgba('#0f0f0d', 0.13), gridStrong: rgba('#0f0f0d', 0.2),
      accentFill: rgba('#0c7a3d', 0.22), ink2Fill: rgba('#0f0f0d', 0.08) }),
    fonts: { label: MONO, body: INTER, mono: MONO, chart: MONO, radar: INTER },
    barRadius: 0,
    sig: `font-family:${MONO};font-weight:500;font-size:0.82em;letter-spacing:0;`,
    css: (t) => `
      .title { font-family: ${SERIF}; font-weight: 400; font-size: 52px; letter-spacing: -0.01em; line-height: 1.05; }
      .subtitle { font-size: 18px; }
      .caption, .panel-note { font-family: ${MONO}; font-size: 12px; }
      .card { border-radius: 0; border: 1px solid ${t.ink}; padding-left: 36px; }
      .card::before { width: 6px; }
      .card.left::before { background: ${t.ink}; }
      .card-label { font-family: ${MONO}; font-weight: 500; font-size: 12px; letter-spacing: 0.08em; }
      .card-title { font-family: ${SERIF}; font-weight: 400; font-size: 36px; letter-spacing: 0; }
      .panel-label { font-family: ${SERIF}; font-weight: 400; font-size: 30px; }
      .panel-total { font-family: ${MONO}; font-size: 14px; }
      svg rect { rx: 0; stroke-width: 1; }
      svg text[font-size="14"] { font-family: ${INTER}; font-weight: 600; }
      svg line[marker-end] { stroke-width: 1.25; }
      svg text[font-size="13"] { font-family: ${MONO}; font-weight: 500; font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; }
    `,
  },
  {
    id: 3, slug: 'ember', name: 'Ember',
    blurb: 'Warm charcoal ground, cream ink, one ember orange. Built for dark feeds.',
    type: 'Archivo 800 titles and labels, Inter body (site type)',
    pal: pal({ bg: '#1a1613', surface: '#221d19', ink: '#f7f1e7', dim: '#b9afa2', accent: '#e0662b', on: '#1a1613',
      hlFill: '#e0662b', hlText: '#1a1613',
      border: '#3d352e', borderStrong: '#8a8177', ink2: '#6f685f', grid: rgba('#f5eee3', 0.13), gridStrong: rgba('#f5eee3', 0.2),
      accentFill: rgba('#e0662b', 0.34), ink2Fill: rgba('#f5eee3', 0.12) }),
    fonts: { label: ARCHIVO, body: INTER, mono: MONO, chart: INTER },
    sig: `font-family:${ARCHIVO};font-weight:600;`,
    css: () => `
      .title { font-family: ${ARCHIVO}; font-weight: 800; font-size: 36px; letter-spacing: -0.015em; }
      .card { border-radius: 6px; }
      .card-label { font-weight: 700; letter-spacing: 0.12em; }
      .card-title, .panel-label { font-weight: 700; }
      svg rect { rx: 5; }
      svg text[font-size="14"] { font-weight: 600; }
    `,
  },
  {
    id: 4, slug: 'riso', name: 'Riso',
    blurb: 'Two inks on grey-green stock: raspberry for the highlight, mustard for the rest.',
    type: 'Archivo 700 at 112% width for titles, Inter body and labels',
    pal: pal({ bg: '#e7e9dd', surface: '#f3f4ec', ink: '#141812', dim: '#454a3e', accent: '#c2245b', on: '#fff7f9',
      hlFill: '#c2245b', hlText: '#fff7f9', ink2: '#98802c', ink2Fill: rgba('#98802c', 0.3), border: '#c5c8b8', borderStrong: '#7d8272',
      grid: rgba('#141812', 0.13), gridStrong: rgba('#141812', 0.2), accentFill: rgba('#c2245b', 0.3) }),
    fonts: { label: INTER, body: INTER, mono: MONO, chart: INTER },
    barRadius: 2,
    sig: `font-family:${INTER};font-weight:600;`,
    css: (t) => `
      .title { font-family: ${ARCHIVO}; font-stretch: 112%; font-weight: 700; font-size: 36px; letter-spacing: -0.01em; }
      .card { border: 0; border-radius: 4px; padding-top: 38px; }
      .card::before { left: 0; right: 0; top: 0; bottom: auto; width: auto; height: 8px; }
      .card.left::before { background: ${t.ink2}; }
      .card.left .card-label { color: ${t.ink}; }
      .card-label { font-weight: 700; font-size: 12px; letter-spacing: 0.12em; }
      .card-title, .panel-label { font-family: ${ARCHIVO}; font-stretch: 112%; font-weight: 700; }
      body[data-t="feature-compare"] .card.left li::before { background: ${t.ink2}; }
      svg rect { rx: 3; stroke-width: 0; }
      svg rect[stroke="${t.accent}"] { stroke-width: 2.5; }
      svg text[font-size="14"] { font-weight: 600; }
      svg text[font-size="13"] { font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.1em; }
    `,
  },
  {
    id: 5, slug: 'marquee', name: 'Marquee',
    blurb: 'Poster: yellow stock, black rules, wide heavy capitals, solid red blocks for the highlight.',
    type: 'Archivo 900 at 125% width, uppercase, for titles; JetBrains Mono labels (site type)',
    pal: pal({ bg: '#f8de6f', surface: '#fffbe8', ink: '#0b0b0a', dim: '#463f14', accent: '#c11a1a', on: '#ffffff',
      border: '#0b0b0a', borderStrong: '#0b0b0a', ink2: '#0b0b0a', ink2Fill: rgba('#0b0b0a', 0.16),
      grid: rgba('#0b0b0a', 0.2), gridStrong: rgba('#0b0b0a', 0.3), accentFill: rgba('#c11a1a', 0.55),
      hlFill: '#c11a1a', hlText: '#ffffff' }),
    fonts: { label: MONO, body: INTER, mono: MONO, chart: MONO, radar: INTER },
    barRadius: 0,
    sig: `font-family:${ARCHIVO};font-stretch:125%;font-weight:800;text-transform:uppercase;font-size:0.72em;letter-spacing:0.02em;`,
    css: (t) => `
      .title { font-family: ${ARCHIVO}; font-stretch: 125%; font-weight: 900; font-size: 40px; text-transform: uppercase; letter-spacing: -0.02em; line-height: 1; }
      .subtitle { font-weight: 500; }
      .caption, .panel-note { font-family: ${MONO}; font-size: 12px; font-weight: 500; }
      .card { border-radius: 0; border: 2.5px solid ${t.ink}; }
      .card::before { display: none; }
      .card-label { font-family: ${MONO}; font-weight: 600; font-size: 12px; letter-spacing: 0.08em; color: ${t.ink}; }
      .card-title { font-family: ${ARCHIVO}; font-stretch: 112%; font-weight: 800; text-transform: uppercase; font-size: 26px; letter-spacing: -0.01em; }
      .card.right { background: ${t.accent}; }
      .card.right .card-label, .card.right .card-title, .card.right li { color: ${t.on}; }
      .card.right li::before { background: ${t.on}; }
      body[data-t="feature-compare"] .card.left li::before { background: ${t.ink}; }
      .arrow svg path { stroke: ${t.ink}; stroke-width: 2.5; }
      .panel-label { font-family: ${ARCHIVO}; font-stretch: 112%; font-weight: 800; text-transform: uppercase; font-size: 20px; }
      .panel.hl .panel-label { background: ${t.accent}; color: ${t.on}; padding: 0 10px; box-shadow: 0 3px 0 ${t.accent}, 0 -3px 0 ${t.accent}; }
      .panel-total { font-family: ${MONO}; font-size: 14px; font-weight: 600; color: ${t.ink}; }
      svg rect { rx: 0; stroke-width: 2; stroke: ${t.ink}; }
      svg text[font-size="14"] { font-family: ${INTER}; font-weight: 700; }
      svg text[font-size="13"] { font-family: ${MONO}; font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; fill: ${t.ink}; }
      svg text[font-size="11"] { font-weight: 600; }
      svg line[marker-end] { stroke-width: 2; }
    `,
  },
];
export { FONTS_URL };

export function ratios(th) {
  const t = th.pal, c = (a, b) => +contrast(a, b).toFixed(2);
  return {
    theme: th.name, 'ink/bg': c(t.ink, t.bg), 'dim/bg': c(t.dim, t.bg), 'dim/card': c(t.dim, t.surface),
    'acc/bg': c(t.accent, t.bg), 'acc/card': c(t.accent, t.surface), 'acc/ink': c(t.accent, t.ink),
    'hlText/hlFill': c(t.hlText, t.hlFill), 'on/acc': c(t.on, t.accent),
    'rest/bg': c(t.ink2, t.bg), 'acc/rest': c(t.accent, t.ink2), 'arrow/bg': c(t.borderStrong, t.bg),
    'bg/white': c(t.bg, '#ffffff'), 'bg/black': c(t.bg, '#0f0f0f'),
  };
}
if ((process.argv[1] || '').endsWith('house-themes.mjs')) console.table(THEMES.map(ratios));
