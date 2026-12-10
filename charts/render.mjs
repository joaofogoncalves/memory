#!/usr/bin/env node
// CLI to render a chart template to .webp/.png using Playwright.
//
// Usage:
//   node charts/render.mjs --template bar \
//     --data charts/examples/adoption-gap.json \
//     --output charts/out/adoption-gap.webp \
//     --width 1600 --height 900 --scale 2
//
// Themed and sized renders:
//   --theme house --size social-wide          social export: title, source line, and signature baked in
//   --theme world.json --size site            bare site variant, laid out at 720 px
//   --batch jobs.json                         many renders in one browser (used by web/charts.py)

import { readFile, mkdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, resolve, extname, isAbsolute } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright';
import sharp from 'sharp';
import yargs from 'yargs';
import { hideBin } from 'yargs/helpers';
import {
  resolveTheme, toCSSVars, mapSpecColors, DEFAULT_THEME,
  hex2rgb, rgb2hex, mix, rgba, luminance, contrast, textOn,
} from './theme.js';

const __dirname = dirname(fileURLToPath(import.meta.url));

// Size presets. `layout` picks the template's layout: 'classic' is the original fixed
// frame, 'site' and 'narrow' are laid out at their display width and grow to fit.
// Explicit --width, --height, --scale, --bare and --no-signature win over a preset.
// Social presets are exact frames. Chart templates are composed into them by renderFramed();
// the card templates draw the whole frame themselves in their classic layout.
export const SIZES = {
  'site':            { width: 720,  scale: 2, layout: 'site',   bare: true, signature: false },
  'site-wide':       { width: 880,  scale: 2, layout: 'site',   bare: true, signature: false },
  'site-narrow':     { width: 360,  scale: 3, layout: 'narrow', bare: true, signature: false },
  'social-wide':     { width: 1600, height: 900,  scale: 2, layout: 'classic', social: true },
  'social-square':   { width: 1200, height: 1200, scale: 2, layout: 'classic', social: true },
  'social-portrait': { width: 1080, height: 1350, scale: 2, layout: 'classic', social: true },
};

const argv = yargs(hideBin(process.argv))
  .option('template', { type: 'string', describe: 'Template name (bar, stat-compare, quadrant, line, ...) or path to .html. Defaults to the spec\'s "template" key.' })
  .option('data',     { type: 'string', describe: 'Path to JSON data file' })
  .option('output',   { type: 'string', describe: 'Output file (.webp or .png)' })
  .option('width',    { type: 'number', describe: 'Viewport width (default 1600)' })
  .option('height',   { type: 'number', describe: 'Viewport height (default 900)' })
  .option('scale',    { type: 'number', describe: 'deviceScaleFactor (default 2, retina)' })
  .option('size',     { type: 'string', choices: Object.keys(SIZES), describe: 'Size preset' })
  .option('theme',    { type: 'string', default: DEFAULT_THEME, describe: 'Theme name (legacy-navy, house) or path to a theme JSON file' })
  .option('bare',     { type: 'boolean', describe: 'Leave out the title, subtitle, caption, and signature (the page sets them in HTML)' })
  .option('transparent', { type: 'boolean', default: false, describe: 'Transparent background (drops the chart surface)' })
  .option('signature', { type: 'boolean', describe: 'Logo + URL signature in the bottom-right. Use --no-signature to skip it.' })
  .option('quality',  { type: 'number', default: 95, describe: 'WebP quality' })
  .option('lossless', { type: 'boolean', default: false, describe: 'Lossless WebP' })
  .option('asset',    { type: 'array', default: [], describe: 'Inline a file as a data URL under window.__DATA__.assets[KEY]. Format: KEY=PATH (repeatable). Paths resolve from CWD.' })
  .option('batch',    { type: 'string', describe: 'Path to a JSON array of jobs. Each job takes the same keys as the flags; "theme" may be an inline object.' })
  .check((a) => {
    if (a.batch) return true;
    if (!a.data) throw new Error('Missing required argument: data');
    if (!a.output) throw new Error('Missing required argument: output');
    return true;
  })
  .strict()
  .parseSync();

const MIME_BY_EXT = {
  '.webp': 'image/webp',
  '.png':  'image/png',
  '.jpg':  'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif':  'image/gif',
  '.svg':  'image/svg+xml',
};

async function loadAssetsAsDataUrls(assetSpecs) {
  const out = {};
  for (const spec of assetSpecs) {
    const eq = String(spec).indexOf('=');
    if (eq < 1) throw new Error(`Bad --asset (expected KEY=PATH): ${spec}`);
    const key = spec.slice(0, eq);
    const path = resolvePath(spec.slice(eq + 1));
    if (!existsSync(path)) throw new Error(`Asset not found: ${path}`);
    const ext = extname(path).toLowerCase();
    const mime = MIME_BY_EXT[ext];
    if (!mime) throw new Error(`Unsupported asset extension: ${ext}`);
    const buf = await readFile(path);
    out[key] = `data:${mime};base64,${buf.toString('base64')}`;
  }
  return out;
}

function resolvePath(p) {
  return isAbsolute(p) ? p : resolve(process.cwd(), p);
}

function resolveTemplate(name) {
  if (name.endsWith('.html')) return resolvePath(name);
  return resolve(__dirname, 'templates', `${name}.html`);
}

function outputKind(outPath) {
  const ext = extname(outPath).toLowerCase();
  if (ext === '.webp') return 'webp';
  if (ext === '.png')  return 'png';
  throw new Error(`Unsupported output extension: ${ext} (use .webp or .png)`);
}

async function loadTheme(theme) {
  if (theme && typeof theme === 'object') return resolveTheme(theme);
  if (typeof theme === 'string' && /\.json$/i.test(theme)) {
    const path = resolvePath(theme);
    if (!existsSync(path)) throw new Error(`Theme file not found: ${path}`);
    return resolveTheme(JSON.parse(await readFile(path, 'utf8')));
  }
  return resolveTheme(theme || DEFAULT_THEME);
}

// Card templates draw a whole social frame themselves. Every other template is a chart.
const CARD_TEMPLATES = new Set(['article-card', 'quote-card', 'quote-classic']);

// ---- Social frames for charts ----
// A chart goes into a social frame as its site layout (or its narrow layout, in a frame
// that is not wide), drawn at the layout width that fills the frame best and scaled up.
// The frame adds the title, subtitle, source line, and signature in the theme's type.
const FRAME_WIDTHS = { site: [480, 540, 600, 680, 760, 840, 920, 1000, 1120, 1280, 1440, 1600, 1800, 2000], narrow: [340, 380, 420, 460] };
// How far a template can shrink below or stretch above its natural height: [min, max] factors.
// Templates read the target through R.fit and the --fit-h variable.
const FRAME_FIT = {
  'bar': [0.6, 2.2], 'line': [0.6, 2.2], 'stacked-bar': [1, 1.5], 'radar': [1, 1.25],
  'quadrant': [1, 1.9], 'stat-compare': [1, 1.5], 'feature-compare': [1, 1.3], 'cards': [1, 1.5],
};
// Largest scale-up of a layout. Past this, chart text outgrows the frame's title.
const frameCap = (W) => (W >= 1500 ? 2 : 1.75);
// A chart that still covers less than this share of its slot may scale up by FRAME_BOOST more.
const FRAME_THIN = 0.5, FRAME_BOOST = 1.3;

// Bare renders: the page sets the title, subtitle, and caption in HTML.
const BARE_CSS = `
  .bare .title, .bare .subtitle, .bare .caption, .bare .header { display: none !important; }
`;
const TRANSPARENT_CSS = `
  html, body { background: transparent !important; }
  #chart-container { background: transparent !important; }
`;
// Social frames: the chart takes the height the frame has for it. Each template says which part stretches.
const FIT_CSS = `
  .fit #chart-container { height: var(--fit-h) !important; min-height: 0 !important; box-sizing: border-box; }
`;

function buildHead(theme, data, render) {
  const classes = [
    `t-${render.template}`, `layout-${render.layout}`, theme.treatment, `hl-${theme.highlight}`,
    render.bare ? 'bare' : '', render.social ? 'social' : '', render.fit ? 'fit' : '',
  ].filter(Boolean);
  const fitVars = render.fit ? `:root { --fit-h: ${render.fit.height}px; --fit-extra: ${render.fit.extra}px; }` : '';
  const util = [hex2rgb, rgb2hex, mix, rgba, luminance, contrast, textOn].map((f) => f.toString()).join('\n');
  const json = (v) => JSON.stringify(v).replace(/</g, '\\u003c');
  const start = `
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="${theme.fontsUrl}" rel="stylesheet">
<style id="theme-vars">${toCSSVars(theme)}${fitVars}</style>
<script>
window.__DATA__ = ${json(data)};
(function () {
  ${util}
  document.documentElement.classList.add(${classes.map((c) => JSON.stringify(c)).join(', ')});
  // Chart.js draws once and canvas text does not wait for web fonts, so every template
  // script runs after the faces it can use have loaded. A face is fetched when its
  // unicode-range covers a character in the data (Latin always, arrows and such when used).
  // The patterns below use character classes, not backslashes: this script sits in a template literal.
  var text = JSON.stringify(window.__DATA__) + ' abc \u2713';
  var points = Array.from(new Set(Array.from(text).map(function (c) { return c.codePointAt(0); })));
  function covers(range) {
    return range.split(',').some(function (part) {
      var m = /U[+]([0-9A-F?]+)(?:-([0-9A-F]+))?/i.exec(part);
      if (!m) return false;
      var lo = parseInt(m[1].replace(/[?]/g, '0'), 16);
      var hi = m[2] ? parseInt(m[2], 16) : parseInt(m[1].replace(/[?]/g, 'F'), 16);
      return points.some(function (p) { return p >= lo && p <= hi; });
    });
  }
  // The face list is only complete once the fonts stylesheet has loaded.
  var link = document.querySelector('link[rel="stylesheet"]');
  var sheet = new Promise(function (done) {
    if (!link || link.sheet) return done();
    link.addEventListener('load', done);
    link.addEventListener('error', done);
  });
  var ready = sheet.then(function () {
    var faces = Array.from(document.fonts).filter(function (f) { return covers(f.unicodeRange); });
    return Promise.all(faces.map(function (f) { return f.load().catch(function () { return null; }); }));
  }).then(function () { return document.fonts.ready; });
  window.__chart = {
    T: ${json(theme)},
    R: ${json(render)},
    ready: ready,
    util: { hex2rgb: hex2rgb, rgb2hex: rgb2hex, mix: mix, rgba: rgba, contrast: contrast, textOn: textOn },
  };
})();
</script>`;
  const end = `<style id="theme-overrides">${render.bare ? BARE_CSS : ''}${render.fit ? FIT_CSS : ''}${theme.css || ''}</style>`;
  return { start, end };
}

// The template's HTML with the theme, the data, and the render settings put in.
// They go in before any template script, so templates read them synchronously.
function buildPage(htmlRaw, theme, data, render) {
  const head = buildHead(theme, data, render);
  let html = htmlRaw.includes('<head>') ? htmlRaw.replace('<head>', `<head>${head.start}`) : head.start + htmlRaw;
  html = html.includes('</head>') ? html.replace('</head>', `${head.end}</head>`) : html + head.end;
  return html;
}

async function settle(page) {
  await page.evaluate(() => (window.__chart ? window.__chart.ready : document.fonts.ready));
  // Let the template script, which waits on the same promise, finish its render pass,
  // and let any face it asked for late arrive.
  await page.waitForTimeout(100);
  await page.evaluate(() => document.fonts.ready);
}

async function loadLogo() {
  const logoPath = resolve(__dirname, '..', 'web', 'img', 'logo.svg');
  return existsSync(logoPath) ? readFile(logoPath, 'utf8') : '';
}
const siteHost = () => (process.env.SITE_URL || 'joaofogoncalves.com').replace(/^https?:\/\//, '').replace(/\/$/, '');
const esc = (v) => String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

// The page around a chart in a social frame. The chart image goes into .f-slot.
function frameHtml(theme, spec, { W, H, signature, logoSvg }) {
  const k = W / 1600;
  const wide = W / H > 1.2;
  const pad = wide ? [60, 72, 40] : [60, 60, 40];
  const note = [spec.caption, spec.source].filter(Boolean).join(' ');
  const sig = signature ? `<div class="f-sig"><span class="f-mark">${logoSvg}</span><span>${esc(siteHost())}</span></div>` : '';
  const foot = note || sig ? `<div class="f-foot"><p class="f-cap">${esc(note)}</p>${sig}</div>` : '';
  const head = spec.title || spec.subtitle
    ? `<div class="f-head">${spec.title ? `<h1 class="f-title">${esc(spec.title)}</h1>` : ''}${spec.subtitle ? `<p class="f-sub">${esc(spec.subtitle)}</p>` : ''}</div>`
    : '';
  return `<!DOCTYPE html>
<html lang="en" class="${theme.treatment}">
<head>
<meta charset="UTF-8" />
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="${theme.fontsUrl}" rel="stylesheet">
<style>${toCSSVars(theme)}</style>
<style>
html, body { margin: 0; padding: 0; background: var(--t-bg); color: var(--t-ink); font-family: var(--t-font-body); -webkit-font-smoothing: antialiased; }
#chart-container {
  position: relative; box-sizing: border-box; width: ${W}px; height: ${H}px; overflow: hidden;
  padding: ${pad[0]}px ${pad[1]}px ${pad[2]}px; display: flex; flex-direction: column; background: var(--t-bg);
}
.f-title {
  margin: 0; font-family: var(--t-font-title); font-weight: var(--t-title-weight); font-stretch: var(--t-title-stretch);
  text-transform: var(--t-title-case); font-size: ${wide ? 54 : 46}px; line-height: 1.06; letter-spacing: -0.02em;
  text-wrap: balance; max-width: ${wide ? 1280 : 1000}px;
}
.f-sub { margin: ${wide ? 16 : 14}px 0 0; font-size: ${wide ? 23 : 21}px; line-height: 1.38; color: var(--t-dim); max-width: ${wide ? 1180 : 980}px; text-wrap: pretty; }
.f-slot { flex: 1; min-height: 0; margin: ${wide ? 34 : 32}px 0 ${wide ? 26 : 26}px; display: flex; align-items: center; justify-content: center; }
.f-slot img { display: block; flex: none; }
.f-foot { display: flex; align-items: flex-end; justify-content: space-between; gap: 56px; padding-top: ${wide ? 18 : 16}px; border-top: 1.5px solid var(--t-rule); min-height: ${Math.round(44 * k)}px; }
.f-cap {
  margin: 0; font-size: ${wide ? 16 : 15}px; line-height: 1.42; color: var(--t-dim); max-width: ${wide ? 940 : 620}px;
  display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 3; overflow: hidden;
}
.f-sig { flex: none; margin-left: auto; display: flex; align-items: center; gap: ${18 * k}px; font-family: "Inter", sans-serif; font-size: ${30 * k}px; font-weight: ${theme.sigWeight}; color: ${theme.sigInk}; opacity: 0.92; letter-spacing: 0.02em; }
.f-mark { display: block; flex: none; width: ${44 * k}px; height: ${44 * k}px; color: ${theme.sigMark}; }
.f-mark svg { display: block; width: 100%; height: 100%; }
</style>
</head>
<body>
<div id="chart-container">${head}<div class="f-slot" id="slot"></div>${foot}</div>
</body>
</html>`;
}

// Render a chart template into a social frame. See FRAME_WIDTHS for the approach.
async function renderFramed(browser, { job, theme, data, spec, htmlRaw, templatePath, templateName, W, H, scale, signature, outPath }) {
  const baseURL = pathToFileURL(templatePath).href;
  const frameCtx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: scale });
  const measureCtx = await browser.newContext({ viewport: { width: 800, height: 1200 }, deviceScaleFactor: 1 });
  let chartCtx = null;
  try {
    const frame = await frameCtx.newPage();
    await frame.setContent(frameHtml(theme, spec, { W, H, signature, logoSvg: await loadLogo() }), { waitUntil: 'networkidle' });
    await frame.evaluate(() => document.fonts.ready);
    if (job.transparent) await frame.addStyleTag({ content: TRANSPARENT_CSS });
    const slot = await frame.evaluate(() => { const r = document.getElementById('slot').getBoundingClientRect(); return { w: r.width, h: r.height }; });

    // Measure the chart's natural height at each candidate width and keep the best fit.
    const page = await measureCtx.newPage();
    page.on('pageerror', (e) => console.warn(`  page error in ${templateName}: ${e.message}`));
    const [minF, maxF] = FRAME_FIT[templateName] || [1, 1];
    const baseCap = frameCap(W);
    const layouts = slot.w / slot.h < 1.6 ? ['site', 'narrow'] : ['site'];
    const aspect = Math.round((slot.w / slot.h) * 100) / 100;
    // Score one measured layout. Larger type first, then how much of the slot the chart covers.
    // A chart that spans the slot's width lines up with the title, so it is preferred.
    const rate = (c, cap) => {
      const z = Math.min(slot.w / c.w, slot.h / (c.h * minF), cap);
      const fitH = Math.max(c.h * minF, Math.min(slot.h / z, c.h * maxF));
      const fill = (c.w * z * fitH * z) / (slot.w * slot.h);
      let score = z * (0.6 + 0.4 * fill);
      if (c.w * z < slot.w * 0.94) score *= 0.82;
      if (c.over > c.w + 1) score *= 0.2; // content wider than its layout
      return { ...c, z, fitH, fill, score };
    };
    const pick = (list, cap) => list.map((c) => rate(c, cap)).reduce((a, b) => (b.score > a.score ? b : a));
    const measured = [];
    let first = true;
    const measure = async (layout, w) => {
      await page.setViewportSize({ width: w, height: 1200 });
      const render = { template: templateName, layout, bare: true, social: true, width: w, height: 1200, size: job.size, aspect };
      await page.setContent(buildPage(htmlRaw, theme, data, render), { waitUntil: first ? 'networkidle' : 'load', baseURL });
      first = false;
      await settle(page);
      const m = await page.evaluate(() => {
        const c = document.getElementById('chart-container');
        return { h: c.getBoundingClientRect().height, over: Math.max(c.scrollWidth, document.documentElement.scrollWidth) };
      });
      const c = { layout, w, h: m.h, over: m.over };
      measured.push(c);
      if (process.env.CHART_DEBUG) { const r = rate(c, baseCap); console.warn(`    ${layout} ${w}: h ${Math.round(c.h)} z ${r.z.toFixed(2)} fit ${Math.round(r.fitH)} fill ${r.fill.toFixed(2)} score ${r.score.toFixed(3)}`); }
      return c;
    };
    for (const layout of layouts) {
      // The width at which the largest scale-up exactly spans the slot is always a candidate.
      const widths = layout === 'site'
        ? [...new Set([...FRAME_WIDTHS.site, Math.ceil(slot.w / baseCap), Math.ceil(slot.w / (baseCap * FRAME_BOOST))])].sort((a, b) => a - b)
        : FRAME_WIDTHS.narrow;
      let top = 0;
      for (const w of widths) {
        if (top && slot.w / w <= top) break; // a wider layout cannot score higher
        top = Math.max(top, rate(await measure(layout, w), baseCap).score);
      }
    }
    let cap = baseCap;
    let best = pick(measured, cap);
    if (best.fill < FRAME_THIN) { cap *= FRAME_BOOST; best = pick(measured, cap); }
    // A layout held back by its height leaves a margin at the sides. The width that spans
    // the slot at the same scale usually fits too, so try it.
    if (best.layout === 'site' && best.w * best.z < slot.w * 0.99) {
      const w = Math.ceil(slot.w / best.z);
      if (!measured.some((c) => c.layout === 'site' && c.w === w)) await measure('site', w);
      best = pick(measured, cap);
    }
    await page.close();
    if (best.z < 0.9) console.warn(`  ${outPath}: this chart is dense for a ${W}x${H} frame (drawn at ${Math.round(best.z * 100)}%). A taller size preset would read better.`);

    // Draw the chart once more at the chosen width, at the pixel density the frame shows it at.
    const fit = Math.abs(best.fitH - best.h) > 1 ? { height: Math.round(best.fitH), extra: Math.round(best.fitH - best.h) } : null;
    chartCtx = await browser.newContext({ viewport: { width: best.w, height: Math.ceil(Math.max(best.fitH, best.h)) + 40 }, deviceScaleFactor: scale * best.z });
    const chart = await chartCtx.newPage();
    const failed = [];
    chart.on('requestfailed', (r) => failed.push(r.url()));
    const render = { template: templateName, layout: best.layout, bare: true, social: true, width: best.w, height: 1200, size: job.size, aspect, fit };
    await chart.setContent(buildPage(htmlRaw, theme, data, render), { waitUntil: 'networkidle', baseURL });
    await settle(chart);
    await chart.waitForTimeout(200);
    if (failed.length) console.warn(`  network loads failed (fonts or Chart.js may be missing): ${failed.join(', ')}`);
    if (job.transparent) await chart.addStyleTag({ content: TRANSPARENT_CSS });
    const container = await chart.$('#chart-container');
    const box = await container.boundingBox();
    const png = await container.screenshot({ type: 'png', omitBackground: !!job.transparent });
    const z = Math.min(best.z, slot.h / box.height);

    await frame.evaluate(({ src, w, h }) => new Promise((done) => {
      const img = new Image();
      img.onload = () => done();
      img.style.width = `${w}px`;
      img.style.height = `${h}px`;
      img.src = src;
      document.getElementById('slot').appendChild(img);
    }), { src: `data:image/png;base64,${png.toString('base64')}`, w: box.width * z, h: box.height * z });
    await frame.waitForTimeout(50);
    return await frame.screenshot({ type: 'png', clip: { x: 0, y: 0, width: W, height: H }, omitBackground: !!job.transparent });
  } finally {
    await frameCtx.close();
    await measureCtx.close();
    if (chartCtx) await chartCtx.close();
  }
}

async function stampSignature(page, theme, k) {
  const siteUrl = siteHost();
  const logoSvg = await loadLogo();
  await page.evaluate(({ logoSvg, siteUrl, ink, mark, weight, k }) => {
    const container = document.getElementById('chart-container');
    if (!container) return;
    // A template can give the signature a place in its own layout: a visible [data-sig-slot].
    // Without one it sits over the bottom-right corner.
    const slot = [...container.querySelectorAll('[data-sig-slot]')].find((e) => e.offsetParent !== null);
    if (!slot && getComputedStyle(container).position === 'static') container.style.position = 'relative';
    const sig = document.createElement('div');
    sig.setAttribute('data-signature', '');
    sig.style.cssText = [
      ...(slot ? [] : ['position:absolute', `right:${48 * k}px`, `bottom:${40 * k}px`]),
      'display:flex', 'align-items:center', `gap:${18 * k}px`,
      'font-family:"Inter",sans-serif', `font-size:${30 * k}px`, `font-weight:${weight}`,
      `color:${ink}`, 'opacity:0.92', 'pointer-events:none',
      'z-index:10',
    ].join(';');
    if (logoSvg) {
      // Inline SVG, so the monogram takes the theme's mark color through currentColor.
      const m = document.createElement('span');
      m.innerHTML = logoSvg;
      m.style.cssText = `display:block;flex:none;height:${44 * k}px;width:${44 * k}px;color:${mark};`;
      const svg = m.firstElementChild;
      if (svg) { svg.setAttribute('width', '100%'); svg.setAttribute('height', '100%'); }
      sig.appendChild(m);
    }
    const url = document.createElement('span');
    url.textContent = siteUrl;
    url.style.cssText = 'letter-spacing:0.02em;';
    sig.appendChild(url);
    (slot || container).appendChild(sig);
  }, { logoSvg, siteUrl, ink: theme.sigInk, mark: theme.sigMark, weight: theme.sigWeight, k });
  await page.waitForTimeout(100);
}

// Render one job. `job` takes the same keys as the CLI flags.
async function renderJob(browser, job) {
  if (!job.data) throw new Error('Job is missing "data"');
  if (!job.output) throw new Error('Job is missing "output"');
  const dataPath = resolvePath(job.data);
  const outPath = resolvePath(job.output);
  if (!existsSync(dataPath)) throw new Error(`Data file not found: ${dataPath}`);
  const raw = JSON.parse(await readFile(dataPath, 'utf8'));

  const templateName = job.template || raw.template;
  if (!templateName) throw new Error(`No template: pass --template or add a "template" key to ${dataPath}`);
  const templatePath = resolveTemplate(templateName);
  if (!existsSync(templatePath)) throw new Error(`Template not found: ${templatePath}`);
  const htmlRaw = await readFile(templatePath, 'utf8');

  const preset = job.size ? SIZES[job.size] : {};
  if (job.size && !preset) throw new Error(`Unknown size "${job.size}". Known sizes: ${Object.keys(SIZES).join(', ')}`);
  const layout = preset.layout || 'classic';
  const fluid = layout !== 'classic';
  const width = job.width ?? preset.width ?? 1600;
  const height = job.height ?? preset.height ?? (fluid ? 1200 : 900);
  const scale = job.scale ?? preset.scale ?? 2;
  const bare = job.bare ?? preset.bare ?? false;
  const signature = (job.signature ?? preset.signature ?? true) && !bare;

  const theme = await loadTheme(job.theme);
  for (const note of (theme.validation && theme.validation.notes) || []) console.warn(`  theme ${theme.name}: ${note}`);
  const mapped = mapSpecColors(raw, theme);
  if (mapped.unknown.length) console.warn(`  ${dataPath}: colors with no theme role, left as written: ${mapped.unknown.join(' ')}`);
  const data = mapped.data;
  if (job.asset && job.asset.length) {
    data.assets = { ...(data.assets || {}), ...(await loadAssetsAsDataUrls(job.asset)) };
  }

  const sigScale = preset.social ? width / 1600 : 1;
  const render = {
    template: templateName.endsWith('.html') ? 'custom' : templateName,
    layout, bare, social: !!preset.social, width, height, size: job.size || null,
    // For templates that place the signature themselves: whether one comes, and its scale.
    signature, sigScale,
  };
  await mkdir(dirname(outPath), { recursive: true });
  const kind = outputKind(outPath);
  const save = async (pngBuffer) => {
    if (kind === 'png') {
      await sharp(pngBuffer).png({ compressionLevel: 9 }).toFile(outPath);
    } else if (job.lossless) {
      await sharp(pngBuffer).webp({ lossless: true, effort: 6 }).toFile(outPath);
    } else {
      await sharp(pngBuffer).webp({ quality: job.quality ?? 95 }).toFile(outPath);
    }
    console.log(`✓ Rendered ${outPath}`);
  };

  if (preset.social && !bare && !CARD_TEMPLATES.has(render.template) && render.template !== 'custom') {
    await save(await renderFramed(browser, {
      job, theme, data, spec: raw, htmlRaw, templatePath, templateName: render.template, W: width, H: height, scale, signature, outPath,
    }));
    return;
  }

  const html = buildPage(htmlRaw, theme, data, render);

  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: scale });
  const page = await context.newPage();
  const failed = [];
  page.on('requestfailed', (r) => failed.push(r.url()));
  page.on('pageerror', (e) => console.warn(`  page error in ${templateName}: ${e.message}`));

  try {
    // Base URL so CDN scripts resolve normally.
    await page.setContent(html, { waitUntil: 'networkidle', baseURL: pathToFileURL(templatePath).href });
    await settle(page);
    await page.waitForTimeout(200);
    if (failed.length) console.warn(`  network loads failed (fonts or Chart.js may be missing): ${failed.join(', ')}`);

    if (job.transparent) await page.addStyleTag({ content: TRANSPARENT_CSS });

    if (signature) await stampSignature(page, theme, sigScale);

    const container = await page.$('#chart-container');
    if (!container) throw new Error('#chart-container not found in template');

    let pngBuffer;
    if (preset.social) {
      // Social frames are exact: clip to the frame and say so when the content does not fit.
      const box = await container.boundingBox();
      if (Math.round(box.height) > height) console.warn(`  ${outPath}: content is ${Math.round(box.height)}px tall, frame is ${height}px`);
      pngBuffer = await page.screenshot({ type: 'png', clip: { x: 0, y: 0, width, height }, omitBackground: !!job.transparent });
    } else {
      pngBuffer = await container.screenshot({ type: 'png', omitBackground: !!job.transparent });
    }
    await save(pngBuffer);
  } finally {
    await context.close();
  }
}

async function main() {
  const jobs = argv.batch
    ? JSON.parse(await readFile(resolvePath(argv.batch), 'utf8'))
    : [{
      template: argv.template, data: argv.data, output: argv.output,
      width: argv.width, height: argv.height, scale: argv.scale, size: argv.size,
      theme: argv.theme, bare: argv.bare, transparent: argv.transparent, signature: argv.signature,
      quality: argv.quality, lossless: argv.lossless, asset: argv.asset,
    }];

  // CHROMIUM_PATH overrides the bundled browser (sandboxes/CI with a system chromium)
  const browser = await chromium.launch(
    process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {},
  );
  let failures = 0;
  try {
    for (const job of jobs) {
      try {
        await renderJob(browser, job);
      } catch (err) {
        failures += 1;
        console.error(`✗ ${job.output || job.data || 'job'}: ${err.message}`);
      }
    }
  } finally {
    await browser.close();
  }
  if (failures) process.exit(1);
}

main().catch(err => {
  console.error('✗', err.message);
  process.exit(1);
});
