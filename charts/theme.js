// Chart themes: the single source of color, font, and shape roles for every template.
//
// A theme starts as a small set of roles (bg, card, ink, dim, rule, accent, onAccent, rest,
// fonts, radius). resolveTheme() expands it into the full token set that templates read:
// as CSS variables (--t-<kebab-name>) and as window.__chart.T in template scripts.
//
// Three sources of themes:
//   legacy-navy   The original dark navy + teal look. Every token is written out, so the
//                 output matches the charts published before theming existed. Default.
//   house         Riso Ink: grey-green stock, solid ink highlight, mustard as the only color.
//   themeFromWorld(read)   Built from an essay world's reading palette (config/worlds.yaml).
//
// Highlight policy for derived themes: one highlighted series or item in `accent`,
// everything else in `rest` or ink tints. validateTheme() checks the accent against the
// background and against the ink, and resolveTheme() falls back to a solid ink highlight
// when the accent cannot carry a highlight on its own.

// ---- Color math ----

export function hex2rgb(hex) {
  const h = String(hex).replace('#', '');
  const full = h.length === 3 ? h.split('').map((c) => c + c).join('') : h;
  return [0, 2, 4].map((i) => parseInt(full.slice(i, i + 2), 16));
}
export function rgb2hex(rgb) {
  return '#' + rgb.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
}
// Mix a toward b. t = 0 returns a, t = 1 returns b.
export function mix(a, b, t) {
  const A = hex2rgb(a), B = hex2rgb(b);
  return rgb2hex(A.map((v, i) => v + (B[i] - v) * t));
}
export function rgba(hex, alpha) {
  return `rgba(${hex2rgb(hex).join(', ')}, ${alpha})`;
}
export function luminance(hex) {
  const [r, g, b] = hex2rgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
export function contrast(a, b) {
  const x = luminance(a), y = luminance(b);
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
// The tint of `ink` on `bg` whose contrast against `bg` is `target` (or the ink itself if it never gets there).
export function tintAt(bg, ink, target) {
  if (contrast(bg, ink) <= target) return ink;
  let lo = 0, hi = 1;
  for (let i = 0; i < 24; i++) {
    const mid = (lo + hi) / 2;
    if (contrast(bg, mix(bg, ink, mid)) < target) lo = mid; else hi = mid;
  }
  return mix(bg, ink, hi);
}
// Of the candidates, the color that reads best on `fill`.
export function textOn(fill, candidates) {
  return candidates.reduce((best, c) => (contrast(fill, c) > contrast(fill, best) ? c : best), candidates[0]);
}

// ---- Fonts ----

// The legacy stacks are the ones the templates used before theming. Glyphs that the web
// fonts lack (arrows, for one) come from the first system font in the stack, so the
// stacks stay as they were to keep legacy-navy output unchanged.
const INTER = '"Inter", -apple-system, BlinkMacSystemFont, sans-serif';
const INTER_SVG = '"Inter", sans-serif';
const GROTESK = '"Space Grotesk", "Inter", sans-serif';
const MONO = '"JetBrains Mono", ui-monospace, monospace';
const FONT_STACKS = {
  'Inter': INTER,
  'Space Grotesk': GROTESK,
  'JetBrains Mono': MONO,
  'Archivo': '"Archivo", "Inter", -apple-system, sans-serif',
  'Instrument Serif': '"Instrument Serif", Georgia, serif',
};
const stack = (name) => FONT_STACKS[name] || (/["',]/.test(name) ? name : `"${name}", ${INTER}`);

const LEGACY_FONTS_URL = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&family=Space+Grotesk:wght@500;600;700&display=swap';
const MODERN_FONTS_URL = 'https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap';

// ---- legacy-navy: every token written out ----

const LEGACY = {
  name: 'legacy-navy',
  treatment: 'legacy',
  highlight: 'tint',
  // Surfaces and text
  bg: '#0e131e', card: '#1b1f2b', cardLow: '#171b27',
  ink: '#dee2f2', dim: '#bbc9cc', faint: '#869396',
  rule: '#3c494c', ruleStrong: '#869396', arrow: '#bbc9cc',
  grid: 'rgba(134, 147, 150, 0.18)', gridStrong: 'rgba(134, 147, 150, 0.28)', gridFaint: 'rgba(134,147,150,0.12)',
  // Highlight
  accent: '#44d8f1', accentText: '#44d8f1', onAccent: '#0e131e',
  hlFill: '#17242a', hlStroke: '#44d8f1', hlText: '#44d8f1',
  hlCard: '#171b27', hlTitle: '#44d8f1', hlLabel: '#44d8f1', hlBody: '#dee2f2', hlDim: '#bbc9cc', hlBullet: '#44d8f1', hlBar: '#44d8f1',
  hlChipBg: 'transparent', hlChipText: '#44d8f1',
  newFill: 'rgba(68, 216, 241, 0.08)',
  accentFill: 'rgba(68, 216, 241, 0.28)',
  // Everything that is not the highlight
  rest: '#bdc2ff', rest2: '#9aa3b8', restFill: 'rgba(189, 194, 255, 0.20)',
  lowBar: '#869396', lowBullet: '#3c494c', lowLabel: '#bbc9cc',
  // Second signal color (the old coral)
  warn: '#ff8a9e', warnFill: 'rgba(255, 138, 158, 0.12)', warnStroke: 'rgba(255, 138, 158, 0.35)',
  hlWarn: '#ff8a9e', hlWarnFill: 'rgba(255, 138, 158, 0.12)', hlWarnStroke: 'rgba(255, 138, 158, 0.35)',
  // Series
  barSeq: ['#44d8f1', '#7ee6f5', '#bdc2ff', '#a8afff', '#8891d9'], barHl: '#ff8a9e',
  linePalette: ['#44d8f1', '#bdc2ff', '#ff8a9e', '#e8c87a', '#a6e88e', '#c4a0f5'],
  stackPalette: ['#44d8f1', '#bdc2ff', '#e8c87a', '#ff8a9e', '#a6e88e', '#c4a0f5'],
  segText: '#0e131e',
  timelineMark: '#44d8f1',
  // stat-compare: left and right cards
  statLBar: '#44d8f1', statLLabel: '#44d8f1', statLNum: '#44d8f1', statLCard: '#1b1f2b', statLBody: '#dee2f2',
  statRBar: '#ff8a9e', statRLabel: '#ff8a9e', statRNum: '#ff8a9e', statRCard: '#1b1f2b', statRBody: '#dee2f2',
  // quadrant tones
  qGoodFill: '#17242a', qGoodLabel: '#44d8f1', qGoodBody: '#dee2f2',
  qBadFill: '#241820', qBadLabel: '#ff8a9e', qBadBody: '#dee2f2',
  qNeutralFill: '#171b27', qNeutralLabel: '#bbc9cc', qNeutralBody: '#dee2f2',
  // Photo cards (article-card, quote-card, quote-classic)
  photoInk: '#f4f7fc', photoDim: '#c9d2e0', quoteInk: '#f4f7fc', scrim: '14,19,30',
  glowA: '68,216,241', glowB: '189,194,255',
  // Signature
  sigInk: '#f4f7fc', sigMark: '#f4f7fc', sigWeight: '500',
  // Type
  fontTitle: GROTESK, titleWeight: '700', titleStretch: 'normal', titleCase: 'none',
  fontHead: GROTESK, headStretch: 'normal',
  fontDisplay: GROTESK, fontBody: INTER, fontSvg: INTER_SVG, fontMono: MONO,
  fontsUrl: LEGACY_FONTS_URL,
  // Shape
  radiusCard: '10px', radiusBox: '8', radiusBar: '4',
  specColors: null, // spec hex values are already legacy values
};

// ---- Derived themes ----

// Raw roles for the house theme, Riso Ink. Hex values match design/directions/assets/house/themes.json.
const HOUSE_RAW = {
  name: 'house',
  bg: '#e7e9dd', card: '#f3f4ec', ink: '#141812', dim: '#454a3e', rule: '#c5c8b8',
  accent: '#141812', onAccent: '#f3f4ec', rest: '#98802c',
  fonts: { title: 'Archivo', titleWeight: 700, titleStretch: '112%', titleCase: 'none', label: 'Inter' },
  radius: 4,
};

/**
 * Build raw theme roles from an essay world's reading palette.
 * `read` is {bg, text, dim, line, accent} from config/worlds.yaml.
 */
export function themeFromWorld(read, name = 'world') {
  return {
    name,
    bg: read.bg, ink: read.text, dim: read.dim, accent: read.accent,
    fonts: { title: 'Archivo', titleWeight: 700, titleStretch: '112%', titleCase: 'none', label: 'Inter' },
    radius: 4,
  };
}

/**
 * Check a raw theme's accent. Returns {mode, accentText, notes, ratios}.
 *   mode 'tint'   The accent can carry a highlight: accent marks, accent-colored text when it passes 4.5:1.
 *   mode 'solid'  It cannot: highlights are solid ink blocks and `rest` is a quiet second tone.
 * Rules: accent against bg at least 3:1 for marks and 4.5:1 for accent-colored text;
 * accent against ink at least 1.4:1, or a highlight looks like plain ink.
 */
export function validateTheme(raw) {
  const r = (a, b) => Math.round(contrast(a, b) * 100) / 100;
  const ratios = { accentBg: r(raw.accent, raw.bg), accentInk: r(raw.accent, raw.ink), inkBg: r(raw.ink, raw.bg) };
  const notes = [];
  let mode = 'tint', accentText = true;
  if (raw.accent.toLowerCase() === raw.ink.toLowerCase()) {
    mode = 'solid'; // The theme asks for an ink highlight (Riso Ink). Nothing to report.
  } else if (ratios.accentInk < 1.4) {
    mode = 'solid';
    notes.push(`accent is ${ratios.accentInk}:1 from ink (needs 1.4:1): solid ink highlight`);
  } else if (ratios.accentBg < 3) {
    mode = 'solid';
    notes.push(`accent is ${ratios.accentBg}:1 on bg (marks need 3:1): solid ink highlight`);
  } else if (ratios.accentBg < 4.5) {
    accentText = false;
    notes.push(`accent is ${ratios.accentBg}:1 on bg (text needs 4.5:1): accent marks, ink text`);
  }
  if (ratios.inkBg < 7) notes.push(`ink is ${ratios.inkBg}:1 on bg (wants 7:1)`);
  return { mode, accentText, notes, ratios };
}

function deriveTheme(raw) {
  const v = validateTheme(raw);
  const solid = v.mode === 'solid';
  const { bg, ink } = raw;
  const card = raw.card || mix(bg, ink, 0.06);
  const dim = raw.dim || mix(bg, ink, 0.62);
  const rule = raw.rule || mix(bg, ink, 0.18);
  const ruleStrong = mix(bg, ink, 0.5);

  // Highlight mark color. In solid mode the highlight is ink, whatever the raw accent was.
  const accent = solid ? ink : raw.accent;
  const onAccent = (solid && raw.accent !== ink) ? textOn(accent, [bg, card]) : (raw.onAccent || textOn(accent, [bg, card, '#ffffff', ink]));
  const accentText = solid || !v.accentText ? ink : raw.accent;

  // Non-highlight tones. `rest` must reach 3:1 on bg as a mark.
  let rest = raw.rest;
  if (!rest) {
    // Solid mode keeps the world's color as the quiet second tone when it is visible enough.
    rest = solid && contrast(raw.accent, bg) >= 3 ? tintAt(bg, raw.accent, 4) : tintAt(bg, ink, 4.6);
  }
  const rest2 = tintAt(bg, ink, 3.05);
  const restOnBg = Math.round(contrast(rest, bg) * 100) / 100;
  if (restOnBg < 3) v.notes.push(`rest is ${restOnBg}:1 on bg (marks need 3:1)`);

  const hlCard = solid ? accent : mix(card, accent, 0.1);
  const hlBody = solid ? onAccent : ink;
  const hlDim = solid ? mix(accent, onAccent, 0.78) : dim;
  const restCard = mix(card, rest, 0.16);
  const pick = (fill) => textOn(fill, [ink, bg, onAccent]);

  const f = raw.fonts || {};
  const title = stack(f.title || 'Archivo');
  const label = stack(f.label || 'Inter');
  const radius = raw.radius ?? 4;

  return {
    name: raw.name || 'custom',
    treatment: 'modern',
    highlight: v.mode,
    validation: v,
    bg, card, cardLow: card,
    ink, dim, faint: mix(bg, ink, 0.5),
    rule, ruleStrong, arrow: ruleStrong,
    grid: rgba(ink, 0.13), gridStrong: rgba(ink, 0.2), gridFaint: rgba(ink, 0.08),
    accent, accentText, onAccent,
    hlFill: solid ? accent : mix(card, accent, 0.12), hlStroke: accent, hlText: solid ? onAccent : accentText,
    hlCard, hlTitle: solid ? onAccent : accentText, hlLabel: solid ? onAccent : accentText,
    hlBody, hlDim, hlBullet: solid ? onAccent : accent, hlBar: accent,
    hlChipBg: solid ? accent : 'transparent', hlChipText: solid ? onAccent : accentText,
    newFill: solid ? accent : mix(card, accent, 0.12),
    accentFill: rgba(accent, solid ? 0.85 : 0.32),
    rest, rest2, restFill: rgba(rest, 0.26),
    lowBar: rest, lowBullet: rest, lowLabel: dim,
    warn: ink, warnFill: rgba(ink, 0.07), warnStroke: rgba(ink, 0.45),
    hlWarn: hlBody, hlWarnFill: rgba(hlBody, 0.1), hlWarnStroke: rgba(hlBody, 0.5),
    barSeq: [rest], barHl: accent,
    linePalette: [accent, rest, rest2, ink === accent ? mix(bg, rest, 0.5) : ink],
    // Neighbors in a stack differ in lightness: accent, rest, full ink, lightest tint.
    stackPalette: ink === accent ? [accent, rest, tintAt(bg, ink, 5.5), mix(bg, rest, 0.45)] : [accent, rest, ink, rest2],
    segText: null, // picked per segment with textOn()
    timelineMark: accent,
    statLBar: rest, statLLabel: dim, statLNum: ink, statLCard: card, statLBody: ink,
    statRBar: accent, statRLabel: solid ? onAccent : accentText, statRNum: solid ? onAccent : accentText, statRCard: hlCard, statRBody: hlBody,
    qGoodFill: solid ? accent : mix(card, accent, 0.2), qGoodLabel: solid ? onAccent : accentText, qGoodBody: hlBody,
    qBadFill: restCard, qBadLabel: pick(restCard), qBadBody: pick(restCard),
    qNeutralFill: card, qNeutralLabel: dim, qNeutralBody: ink,
    photoInk: '#f4f7fc', photoDim: '#c9d2e0', quoteInk: ink, scrim: hex2rgb(contrast(bg, '#ffffff') > 4 ? bg : ink).join(','),
    glowA: hex2rgb(raw.accent).join(','), glowB: hex2rgb(rest).join(','),
    sigInk: ink, sigMark: accent, sigWeight: '600',
    fontTitle: title, titleWeight: String(f.titleWeight ?? 700), titleStretch: f.titleStretch || '112%', titleCase: f.titleCase || 'none',
    fontHead: title, headStretch: f.titleStretch || '112%',
    fontDisplay: label, fontBody: label, fontSvg: label, fontMono: MONO,
    // Italic serif for the second voice on cards: subtitles and quoted lines.
    fontSerif: stack(f.serif || 'Instrument Serif'),
    fontsUrl: raw.fontsUrl || MODERN_FONTS_URL,
    radiusCard: `${radius}px`, radiusBox: String(Math.max(0, radius - 1)), radiusBar: String(Math.min(radius, 2)),
    // Old specs carry legacy hex values. Each maps to a role; see mapSpecColors().
    specColors: { primary: accent, signal: accent, secondary: rest, muted: rest2, demoted: rest },
  };
}

export const THEMES = {
  'legacy-navy': LEGACY,
  house: deriveTheme(HOUSE_RAW),
};
export const DEFAULT_THEME = 'legacy-navy';

/**
 * Turn a theme name, a raw role object, or {read: {...}} (a world's reading palette) into a full token set.
 * A raw object may also override any derived token by naming it under `tokens`.
 */
export function resolveTheme(input) {
  if (!input) return THEMES[DEFAULT_THEME];
  if (typeof input === 'string') {
    if (!THEMES[input]) throw new Error(`Unknown theme "${input}". Known themes: ${Object.keys(THEMES).join(', ')}`);
    return THEMES[input];
  }
  if (input.base && THEMES[input.base]) return { ...THEMES[input.base], ...(input.tokens || {}), name: input.name || input.base };
  const raw = input.read ? { ...themeFromWorld(input.read, input.name || 'world'), ...(input.roles || {}) } : input;
  for (const k of ['bg', 'ink', 'accent']) if (!raw[k]) throw new Error(`Theme is missing "${k}"`);
  return { ...deriveTheme(raw), ...(input.tokens || {}) };
}

// ---- Old spec colors ----

// Hex values that old specs hard-code, by the role each one played in the navy theme.
const SPEC_ROLES = { '#44d8f1': 'primary', '#ff8a9e': 'signal', '#bdc2ff': 'secondary', '#9aa3b8': 'muted' };
// Role names a new spec can use wherever it takes a color.
const NAMED_ROLES = ['accent', 'rest', 'rest2', 'ink', 'dim'];
const COLOR_KEYS = new Set(['color', 'labelFill']);

/**
 * Resolve the colors inside a spec against a theme. The spec file is never edited.
 *   Role names (accent, rest, rest2, ink, dim) become that theme color, in every theme.
 *   Legacy hex values map to roles in derived themes. One accent per chart: when a spec
 *   uses the old coral (`signal`), that series is the highlight and the old cyan drops
 *   to `rest`. Without coral, cyan is the highlight. Under legacy-navy they pass through.
 * Returns {data, unknown}: the resolved copy and any color it did not recognize.
 */
export function mapSpecColors(data, theme) {
  const found = new Set(), unknown = new Set();
  const walk = (node, fn) => {
    if (Array.isArray(node)) return node.map((n) => walk(n, fn));
    if (node && typeof node === 'object') {
      return Object.fromEntries(Object.entries(node).map(([k, v]) =>
        [k, COLOR_KEYS.has(k) && typeof v === 'string' ? fn(v) : walk(v, fn)]));
    }
    return node;
  };
  walk(data, (v) => { const role = SPEC_ROLES[v.toLowerCase()]; if (role) found.add(role); return v; });
  const roles = theme.specColors ? { ...theme.specColors } : null;
  if (roles && found.has('signal') && found.has('primary')) roles.primary = roles.demoted;
  const out = walk(data, (v) => {
    if (NAMED_ROLES.includes(v)) return theme[v];
    const role = SPEC_ROLES[v.toLowerCase()];
    if (role) return roles ? roles[role] : v;
    if (roles && /^#[0-9a-f]{3,8}$/i.test(v)) unknown.add(v);
    return v;
  });
  return { data: out, unknown: [...unknown] };
}

// ---- Output for templates ----

const kebab = (s) => s.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase()).replace(/([a-z])(\d)/g, '$1-$2');

/** The theme as a `:root { --t-...: ...; }` block. Arrays and objects are left out. */
export function toCSSVars(theme) {
  const lines = Object.entries(theme)
    .filter(([, v]) => typeof v === 'string' && v !== '')
    .filter(([k]) => !['name', 'treatment', 'highlight', 'fontsUrl', 'css'].includes(k))
    .map(([k, v]) => `  --t-${kebab(k)}: ${v};`);
  return `:root {\n${lines.join('\n')}\n}`;
}

export default THEMES;
