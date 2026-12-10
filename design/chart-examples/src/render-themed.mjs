#!/usr/bin/env node
// Scratch renderer for the palette comparison. Reads repo templates read-only,
// remaps their hard-coded colors to a theme, and screenshots at a social size.
// Run from the repo root so charts/node_modules resolves.
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { dirname, resolve } from 'node:path';
import { RAW, derive, rgba, mix } from './themes.mjs';

const REPO = '/Users/joaogoncalves-tribe/Workspace/memory';
const require = createRequire(`${REPO}/charts/`);
const { chromium } = require('playwright');
const sharp = require('sharp');

// Old hex or rgba literal -> theme role, per template. Keys are matched case-insensitively.
function colorMap(template, t) {
  const base = {
    '#0e131e': t.bg, '#dee2f2': t.ink, '#bbc9cc': t.dim,
    '#171b27': t.surface, '#1b1f2b': t.surface, '#252a36': t.surface,
    '#3c494c': t.border, '#869396': t.borderStrong,
    '#44d8f1': t.accent, '#00bcd4': t.accent, '#7ee6f5': t.ink2,
    '#bdc2ff': t.ink2, '#a8afff': t.ink2, '#8891d9': t.ink2,
    '#ff8a9e': t.accent, '#e8c87a': t.ink3,
    '#17242a': t.hlFill,
    'rgba(134, 147, 150, 0.18)': t.grid,
    'rgba(134, 147, 150, 0.28)': t.gridStrong,
    'rgba(68, 216, 241, 0.28)': t.accentFill,
    'rgba(189, 194, 255, 0.20)': t.ink2Fill,
    'rgba(255, 138, 158, 0.12)': rgba(t.accent, 0.12),
    'rgba(255, 138, 158, 0.35)': rgba(t.accent, 0.35),
  };
  const per = {
    // bar: the highlight bar was coral and the rest ran cyan to lavender. One accent, the rest ink tints.
    bar: { '#44d8f1': t.ink2, '#ff8a9e': t.accent },
  };
  return { ...base, ...(per[template] || {}) };
}

function applyTheme(html, template, t) {
  const map = colorMap(template, t);
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  // Single pass so a replacement value is never re-mapped.
  const re = new RegExp(Object.keys(map).sort((a, b) => b.length - a.length).map(esc).join('|'), 'gi');
  const out = html.replace(re, (m) => map[m.toLowerCase()]);
  // Anything color-like that is not a theme value is a leftover.
  const allowed = new Set(Object.values(map).concat(Object.values(t)).map(v => String(v).toLowerCase()));
  const left = [...new Set((out.match(/#[0-9a-f]{6}\b|rgba?\([^)]*\)/gi) || []).map(s => s.toLowerCase()))].filter(c => !allowed.has(c));
  if (left.length) console.warn(`  leftover colors in ${template}: ${left.join(' ')}`);
  return out;
}

// Theme-independent layout so every version fills the same social frame.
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
// Themed versions only: the left card's bullets used the card border color, which is too faint on paper.
const themedCss = (t) => `body[data-t="feature-compare"] .card.left li::before { background: ${t.borderStrong}; }`;

const args = Object.fromEntries(process.argv.slice(2).map(a => { const i = a.indexOf('='); return [a.slice(2, i), a.slice(i + 1)]; }));
const { template, data: dataPath, output, theme = 'original' } = args;
const width = Number(args.width || 1600), height = Number(args.height || 900), scale = Number(args.scale || 2);
const quality = Number(args.quality || 88);

const t = theme === 'original' ? null : derive(RAW[theme]);
let html = await readFile(`${REPO}/charts/templates/${template}.html`, 'utf8');
const data = JSON.parse(await readFile(dataPath, 'utf8'));
if (t) {
  html = applyTheme(html, template, t);
  // Specs can carry the old hex values too.
  const s = applyTheme(JSON.stringify(data), template, t);
  Object.assign(data, JSON.parse(s));
}
const injection = `<script>window.__DATA__ = ${JSON.stringify(data).replace(/</g, '\\u003c')};</script><style>${SOCIAL_CSS}${t ? themedCss(t) : ''}</style>`;
html = html.replace('</head>', `${injection}</head>`).replace('<body>', `<body data-t="${template}">`);
if (args.dump) await writeFile(args.dump, html);

const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
const page = await (await browser.newContext({ viewport: { width, height }, deviceScaleFactor: scale })).newPage();
const failed = [];
page.on('requestfailed', r => failed.push(r.url()));
await page.setContent(html, { waitUntil: 'networkidle' });
await page.evaluate(() => document.fonts && document.fonts.ready);
await page.waitForTimeout(300);
if (failed.length) throw new Error(`network loads failed: ${failed.join(', ')}`);

// Signature: same position and type as charts/render.mjs. The monogram comes from web/img/logo.svg
// (logo.webp, which render.mjs looks for, no longer exists).
const logoSvg = (await readFile(`${REPO}/web/img/logo.svg`, 'utf8'));
await page.evaluate(({ logoSvg, sigInk, sigMark, k }) => {
  const c = document.getElementById('chart-container');
  if (getComputedStyle(c).position === 'static') c.style.position = 'relative';
  const sig = document.createElement('div');
  sig.style.cssText = `position:absolute;right:${48 * k}px;bottom:${40 * k}px;display:flex;align-items:center;gap:${14 * k}px;font-family:"Inter",sans-serif;font-size:${30 * k}px;font-weight:500;color:${sigInk};opacity:0.92;z-index:10;`;
  const mark = document.createElement('span');
  mark.innerHTML = logoSvg;
  mark.style.cssText = `display:block;height:${44 * k}px;width:${44 * k}px;color:${sigMark};`;
  mark.firstElementChild.setAttribute('width', '100%'); mark.firstElementChild.setAttribute('height', '100%');
  const url = document.createElement('span');
  url.textContent = 'joaofogoncalves.com'; url.style.letterSpacing = '0.02em';
  sig.append(mark, url); c.appendChild(sig);
}, { logoSvg, sigInk: t ? t.ink : '#f4f7fc', sigMark: t ? t.accent : '#f4f7fc', k: width / 1600 });
await page.waitForTimeout(100);

const box = await (await page.$('#chart-container')).boundingBox();
if (Math.round(box.height) !== height) console.warn(`  container is ${box.height}px tall, frame is ${height}px (content overflows the frame)`);
const png = await page.screenshot({ type: 'png', clip: { x: 0, y: 0, width, height } });
await mkdir(dirname(resolve(output)), { recursive: true });
const img = sharp(png).resize(Math.round(width * scale), Math.round(height * scale), { fit: 'fill' });
if (output.endsWith('.png')) await img.png().toFile(output); else await img.webp({ quality }).toFile(output);
await browser.close();
console.log(`rendered ${output} [${theme}]`);
