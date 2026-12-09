#!/usr/bin/env node
// Round 2 scratch renderer: renders the four example charts in each candidate house theme.
// Reads repo templates read-only. Run from the repo root: node render-house.mjs [themeSlug] [chartName]
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { rgba } from './themes.mjs';
import { THEMES, FONTS_URL } from './house-themes.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = '/Users/joaogoncalves-tribe/Workspace/memory';
// Full-size renders are scratch files. Set HOUSE_OUT to keep them somewhere else.
const OUT = process.env.HOUSE_OUT || join(tmpdir(), 'chart-house-renders');
const require = createRequire(`${REPO}/charts/`);
const { chromium } = require('playwright');
const sharp = require('sharp');

const A = `${REPO}/content/articles/2026`;
export const CHARTS = [
  { name: 'contribution', template: 'bar', spec: `${A}/05/2026-05-14-lead-time-is-the-wrong-half/media/contribution.json`, w: 1600, h: 900 },
  { name: 'floor-and-ceiling', template: 'feature-compare', spec: `${A}/05/2026-05-26-the-real-ai-skill-isnt-prompting/media/floor-and-ceiling.json`, w: 1280, h: 720 },
  { name: 'contract-two-surfaces', template: 'flow', spec: `${A}/06/28-two-features-one-contract/media/contract-two-surfaces.json`, w: 1280, h: 720 },
  { name: 'four-shapes', template: 'radar', spec: `${A}/12/07-the-nurse-is-harder-to-replace-than-the-neurosurgeon/media/four-shapes.json`, w: 1600, h: 900 },
];

// Old hex or rgba literal -> theme role. Same idea as round 1.
function colorMap(template, t) {
  const base = {
    '#0e131e': t.bg, '#dee2f2': t.ink, '#bbc9cc': t.dim,
    '#171b27': t.surface, '#1b1f2b': t.surface, '#252a36': t.surface,
    '#3c494c': t.border, '#869396': t.borderStrong,
    '#44d8f1': t.accent, '#00bcd4': t.accent, '#7ee6f5': t.ink2,
    '#bdc2ff': t.ink2, '#a8afff': t.ink2, '#8891d9': t.ink2,
    '#ff8a9e': t.accent, '#e8c87a': t.ink3, '#17242a': t.hlFill,
    'rgba(134, 147, 150, 0.18)': t.grid, 'rgba(134, 147, 150, 0.28)': t.gridStrong,
    'rgba(68, 216, 241, 0.28)': t.accentFill, 'rgba(189, 194, 255, 0.20)': t.ink2Fill,
    'rgba(255, 138, 158, 0.12)': rgba(t.accent, 0.12), 'rgba(255, 138, 158, 0.35)': rgba(t.accent, 0.35),
  };
  const per = { bar: { '#44d8f1': t.ink2, '#ff8a9e': t.accent } };
  return { ...base, ...(per[template] || {}) };
}
function remap(text, template, t) {
  const map = colorMap(template, t);
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp(Object.keys(map).sort((a, b) => b.length - a.length).map(esc).join('|'), 'gi');
  return text.replace(re, (m) => map[m.toLowerCase()]);
}

const SOCIAL_CSS = `
  #chart-container { min-height: 100vh; box-sizing: border-box; }
  body[data-t="feature-compare"] #chart-container { padding: 52px 64px 110px; }
  body[data-t="feature-compare"] .compare { margin: auto 0; }
  body[data-t="flow"] #chart-container { padding: 48px 56px 44px; }
  body[data-t="flow"] .flow-wrap svg { height: auto; }
  body[data-t="bar"] #chart-container { height: 100vh; }
  body[data-t="radar"] .grid { align-items: center; }
  body[data-t="radar"] .canvas-wrap { flex: none; height: 330px; }
  body[data-t="radar"] .panel-note { margin-top: 10px; }
`;

function buildHtml(tpl, template, data, th) {
  const t = th.pal;
  let html = tpl;
  // Typography: one font link for every theme, and the fonts that templates keep in JavaScript.
  html = html.replace(/<link href="https:\/\/fonts\.googleapis\.com\/css2[^"]*" rel="stylesheet">/, `<link href="${FONTS_URL}" rel="stylesheet">`);
  // Radar axis labels sit at the panel edge; a wide monospace label clips there, so a theme can name a narrower font.
  const jsFont = { displayFont: th.fonts.label, bodyFont: (template === 'radar' && th.fonts.radar) || th.fonts.chart, monoFont: th.fonts.mono };
  html = html.replace(/const (displayFont|bodyFont|monoFont) = [^;]+;/g, (m, n) => `const ${n} = ${JSON.stringify(jsFont[n])};`);
  if (th.barRadius != null) html = html.replace('borderRadius: 4,', `borderRadius: ${th.barRadius},`);
  // The highlighted flow box's text needs its own role so a theme can fill the box with the accent.
  html = html.replaceAll("textFill: isHighlight ? '#44d8f1'", `textFill: isHighlight ? '${t.hlText}'`);
  html = remap(html, template, t);
  // Chart.js draws once, at parse time, before the web fonts arrive. Hold the template script until they load.
  html = html.replace(/<script>\n?((?:(?!<script)[\s\S])*?)<\/script>\s*<\/body>/, (m, body) =>
    `<script>(async () => { await window.__fontsReady;\n${body}\n})();</script></body>`);
  const themed = remap(JSON.stringify(data), template, t);
  const head = `
    <script>window.__DATA__ = ${themed.replace(/</g, '\\u003c')};
      window.__fontsReady = Promise.all([...document.fonts].filter(f => /U\\+0+-0*FF\\b/i.test(f.unicodeRange) || !/,/.test(f.unicodeRange)).map(f => f.load().catch(() => 0)));</script>
    <style>${SOCIAL_CSS}
      :root { --font-display: ${th.fonts.label}; --font-sans: ${th.fonts.body}; --font-mono: ${th.fonts.mono}; }
      body[data-t="feature-compare"] .card.left li::before { background: ${t.borderStrong}; }
      ${th.css(t)}</style>`;
  return html.replace('</head>', `${head}</head>`).replace('<body>', `<body data-t="${template}">`);
}

// Renders one chart in one theme and returns a 3200 x 1800 PNG buffer.
export async function renderChart(browser, th, c, logoSvg) {
  const tpl = await readFile(`${REPO}/charts/templates/${c.template}.html`, 'utf8');
  const html = buildHtml(tpl, c.template, JSON.parse(await readFile(c.spec, 'utf8')), th);
  if (process.env.DUMP) await writeFile(`${OUT}/${th.slug}-${c.name}.html`, html);
  const scale = 3200 / c.w;
  const page = await (await browser.newContext({ viewport: { width: c.w, height: c.h }, deviceScaleFactor: scale })).newPage();
  const failed = [];
  page.on('requestfailed', r => failed.push(r.url()));
  page.on('pageerror', e => console.warn(`  page error in ${th.slug}/${c.name}: ${e.message}`));
  await page.setContent(html, { waitUntil: 'networkidle' });
  await page.evaluate(() => window.__fontsReady.then(() => document.fonts.ready));
  await page.waitForTimeout(350);
  if (failed.length) throw new Error(`network loads failed: ${failed.join(', ')}`);
  await page.evaluate(({ logoSvg, ink, mark, k, sigCss }) => {
    const el = document.getElementById('chart-container');
    if (getComputedStyle(el).position === 'static') el.style.position = 'relative';
    const sig = document.createElement('div');
    sig.style.cssText = `position:absolute;right:${48 * k}px;bottom:${40 * k}px;display:flex;align-items:center;gap:${14 * k}px;font-size:${30 * k}px;color:${ink};z-index:10;`;
    const m = document.createElement('span');
    m.innerHTML = logoSvg;
    m.style.cssText = `display:block;height:${44 * k}px;width:${44 * k}px;color:${mark};flex:none;`;
    m.firstElementChild.setAttribute('width', '100%'); m.firstElementChild.setAttribute('height', '100%');
    const url = document.createElement('span');
    url.textContent = 'joaofogoncalves.com';
    url.style.cssText = `letter-spacing:0.02em;${sigCss}`;
    sig.append(m, url); el.appendChild(sig);
  }, { logoSvg, ink: th.pal.ink, mark: th.pal.accent, k: c.w / 1600, sigCss: th.sig });
  await page.waitForTimeout(150);
  const box = await (await page.$('#chart-container')).boundingBox();
  if (Math.round(box.height) !== c.h) console.warn(`  ${th.slug}/${c.name}: container is ${box.height}px, frame is ${c.h}px`);
  const png = await page.screenshot({ type: 'png', clip: { x: 0, y: 0, width: c.w, height: c.h } });
  await page.context().close();
  return sharp(png).resize(3200, 1800, { fit: 'fill' }).png().toBuffer();
}
export const launch = () => chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
export const loadLogo = () => readFile(`${REPO}/web/img/logo.svg`, 'utf8');

async function main() {
  const [onlyTheme, onlyChart] = process.argv.slice(2);
  const logoSvg = await loadLogo();
  await mkdir(OUT, { recursive: true });
  const browser = await launch();
  for (const th of THEMES) {
    if (onlyTheme && onlyTheme !== 'all' && onlyTheme !== th.slug) continue;
    for (const c of CHARTS) {
      if (onlyChart && onlyChart !== c.name) continue;
      await writeFile(`${OUT}/${th.slug}-${c.name}.png`, await renderChart(browser, th, c, logoSvg));
      console.log(`rendered ${th.slug}-${c.name}`);
    }
  }
  await browser.close();
}
if (process.argv[1] === fileURLToPath(import.meta.url)) await main();
