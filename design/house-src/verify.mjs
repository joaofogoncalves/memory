import { createRequire } from 'module';
const require = createRequire('/Users/joaogoncalves-tribe/Workspace/memory/charts/');
const { chromium } = require('playwright');
const BASE = 'http://127.0.0.1:8104/_directions/';
const PAGES = ['about', 'posts', 'post'];
const FAM = ['riso-ink', 'ledger', 'marquee'];
const ALL = ['riso-raspberry', 'riso-vermilion', 'riso-forest', 'riso-plum', 'riso-ink', 'ledger', 'marquee'];
const SIZES = [[1440, 900], [820, 1180], [390, 844]];
const b = await chromium.launch();
const fails = [];
const note = (ok, msg) => { if (!ok) fails.push(msg); };

// 1. Per page, family, size: errors, sideways scroll, switcher, navigation, menu, focus.
for (const [w, h] of SIZES) {
  const ctx = await b.newContext({ viewport: { width: w, height: h } });
  for (const pg of PAGES) for (const t of FAM) {
    const id = `${pg} ${t} ${w}`;
    const p = await ctx.newPage();
    const errs = [];
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    p.on('pageerror', e => errs.push(String(e)));
    p.on('requestfailed', r => errs.push('failed ' + r.url()));
    p.on('response', r => { if (r.status() >= 400) errs.push(r.status() + ' ' + r.url()); });
    await p.goto(`${BASE}house-${pg}.html?t=${t}`, { waitUntil: 'networkidle' });
    await p.waitForTimeout(600);
    // scroll through the page so lazy images load, then check for sideways scroll at several positions
    const H = await p.evaluate(() => document.documentElement.scrollHeight);
    let maxOver = 0;
    for (let y = 0; y < H; y += 700) { await p.evaluate(y => scrollTo(0, y), y); await p.waitForTimeout(60); maxOver = Math.max(maxOver, await p.evaluate(() => document.documentElement.scrollWidth - innerWidth)); }
    await p.waitForTimeout(300);
    const broken = await p.evaluate(() => [...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src));
    await p.evaluate(() => scrollTo(0, 0));
    note(maxOver <= 0, `${id}: sideways scroll ${maxOver}px`);
    note(!broken.length, `${id}: broken images ${broken}`);
    note(await p.evaluate(t => document.documentElement.dataset.theme === t, t), `${id}: theme from URL not applied`);
    // menu
    await p.click('#menu-open');
    await p.waitForTimeout(900);
    note(await p.evaluate(() => document.getElementById('menu').classList.contains('open') && document.activeElement.id === 'menu-close'), `${id}: menu did not open`);
    await p.keyboard.press('Escape');
    await p.waitForTimeout(900);
    note(await p.evaluate(() => !document.getElementById('menu').classList.contains('open') && document.activeElement.id === 'menu-open'), `${id}: menu did not close`);
    // keyboard focus: tab through the first 14 stops and check each has a visible outline
    await p.evaluate(() => { document.activeElement.blur(); scrollTo(0, 0); });
    const noRing = [];
    for (let i = 0; i < 14; i++) {
      await p.keyboard.press('Tab');
      const r = await p.evaluate(() => { const e = document.activeElement; const cs = getComputedStyle(e); return { tag: e.tagName + '.' + e.className, ok: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2 || e.closest('.sub') !== null && false }; });
      if (!r.ok) noRing.push(r.tag);
    }
    note(!noRing.length, `${id}: no focus ring on ${noRing.join(', ')}`);
    // switcher: pick another theme, check the page and the URL, then follow a link to another mockup
    const other = t === 'marquee' ? 'riso-plum' : 'marquee';
    if (w <= 900) await p.click('.sw .cur');
    await p.click(`.sw button[data-t="${other}"]`);
    await p.waitForTimeout(700);
    const st = await p.evaluate(() => ({ theme: document.documentElement.dataset.theme, fam: document.documentElement.dataset.family, url: location.search, ground: getComputedStyle(document.body).backgroundColor, charts: [...document.querySelectorAll('img[data-chart]')].map(i => i.getAttribute('src')) }));
    note(st.theme === other && st.url.includes('t=' + other), `${id}: switcher did not set ${other} (${JSON.stringify(st)})`);
    note(st.charts.every(s => s.includes('chart-' + other + '-')), `${id}: chart src not swapped ${st.charts}`);
    const target = pg === 'about' ? 'house-posts.html' : pg === 'posts' ? 'house-post.html' : 'house-about.html';
    const href = await p.evaluate(tg => [...document.querySelectorAll('a[data-house]')].find(a => a.getAttribute('href').startsWith(tg) && !a.closest('.menu')).getAttribute('href'), target);
    await Promise.all([p.waitForNavigation({ waitUntil: 'networkidle' }), p.evaluate(h => { setTimeout(() => document.querySelector('a[data-house][href="' + h + '"]').click(), 0); }, href)]);
    note(await p.evaluate(([o, tg]) => document.documentElement.dataset.theme === o && location.pathname.endsWith(tg), [other, target]), `${id}: theme lost on navigation to ${target} (${p.url()})`);
    note(!errs.length, `${id}: errors ${errs.join(' | ')}`);
    await p.close();
  }
  await ctx.close();
}
console.log('interaction checks done');

// 2. Reduced motion and no JavaScript: every reveal element is visible and the page has its content.
for (const mode of ['reduced', 'nojs']) {
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: mode === 'reduced' ? 'reduce' : 'no-preference', javaScriptEnabled: mode !== 'nojs' });
  for (const pg of PAGES) for (const t of FAM) {
    if (mode === 'nojs' && t !== 'riso-ink') continue;
    const p = await ctx.newPage();
    await p.goto(`${BASE}house-${pg}.html?t=${t}&bare=1`, { waitUntil: 'networkidle' });
    await p.waitForTimeout(500);
    const shotPage = await ctx.newPage(); await shotPage.close();
    // evaluate needs JS; with JS off use a second JS-enabled context reading the same DOM is not possible, so screenshots are the check there.
    if (mode === 'reduced') {
      const r = await p.evaluate(() => {
        const hidden = [...document.querySelectorAll('main *:not(.go)')].filter(e => { const cs = getComputedStyle(e); return (cs.opacity === '0' || (cs.clipPath !== 'none' && /inset\((0px )?(0px )?100%/.test(cs.clipPath))) ; }).map(e => e.tagName + '.' + e.className);
        const anim = [...document.querySelectorAll('*')].filter(e => parseFloat(getComputedStyle(e).transitionDuration) > 0).length;
        return { hidden, anim, words: document.querySelector('main').innerText.split(/\s+/).length };
      });
      note(!r.hidden.length && r.anim === 0, `${pg} ${t} reduced motion: hidden ${r.hidden.slice(0, 5)} transitions ${r.anim}`);
      console.log('reduced', pg, t, JSON.stringify({ hidden: r.hidden.length, transitions: r.anim, words: r.words }));
    }
    await p.screenshot({ path: `out/${mode}-${pg}-${t}.png`, fullPage: true });
    await p.close();
  }
  await ctx.close();
}

// 2b. Default theme, and whether every link and button in Riso Ink has a non-color cue.
{
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  for (const pg of PAGES) {
    const p = await ctx.newPage();
    await p.goto(`${BASE}house-${pg}.html`, { waitUntil: 'networkidle' });
    const r = await p.evaluate(() => {
      const d = document.documentElement;
      const plain = [];
      for (const el of document.querySelectorAll('main a, main button, main summary, footer a, nav.bar a')) {
        const cs = getComputedStyle(el);
        if (cs.display === 'none') continue;
        const kids = [el, ...el.querySelectorAll('*')];
        const cue = kids.some(k => { const c = getComputedStyle(k); return c.textDecorationLine.includes('underline') || c.backgroundImage !== 'none' || parseFloat(c.borderTopWidth) > 0 || parseFloat(c.borderBottomWidth) > 0 || c.boxShadow !== 'none' || !/rgba\(0, 0, 0, 0\)|transparent/.test(c.backgroundColor); });
        if (!cue) plain.push((el.className || el.tagName) + ':' + el.textContent.trim().slice(0, 24));
      }
      return { theme: d.dataset.theme, mono: d.hasAttribute('data-mono'), plain };
    });
    note(r.theme === 'riso-ink' && r.mono, `${pg}: default theme is ${r.theme}`);
    console.log('ink cue audit', pg, JSON.stringify(r.plain));
    await p.close();
  }
  await ctx.close();
}

// 3. Contrast: every element with its own text, in all seven themes, on all three pages.
function auditFn() {
  const parse = s => {
    let m = s.match(/^rgba?\(([^)]+)\)/);
    if (m) { const p = m[1].split(/[ ,/]+/).map(parseFloat); return [p[0] / 255, p[1] / 255, p[2] / 255, p[3] === undefined ? 1 : p[3]]; }
    m = s.match(/^color\(srgb ([^)]+)\)/);
    if (m) { const p = m[1].split(/[ /]+/).map(parseFloat); return [p[0], p[1], p[2], p[3] === undefined ? 1 : p[3]]; }
    return null;
  };
  const over = (f, bg) => [0, 1, 2].map(i => f[i] * f[3] + bg[i] * (1 - f[3]));
  const lum = c => { const f = v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const bgOf = el => {
    const stack = [];
    for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c[3] > 0) { stack.push(c); if (c[3] === 1) break; } }
    let bg = [1, 1, 1];
    for (const c of stack.reverse()) bg = over(c, bg);
    return bg;
  };
  const out = [];
  const seen = new Set();
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('.sw') || el.closest('svg') || el.closest('script,style')) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 0);
    if (!own) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none') continue;
    if (cs.color === 'rgba(0, 0, 0, 0)' || cs.webkitTextFillColor === 'rgba(0, 0, 0, 0)') continue;
    let col = parse(cs.color); if (!col) { out.push({ sel: el.className, err: cs.color }); continue; }
    let op = 1; for (let e = el; e; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity);
    const jsHidden = el.closest('.rv:not(.in)') || el.closest('.roles:not(.in)') || el.closest('.early:not(.in)');
    if (jsHidden) op = 1; // reveal states, not resting states
    if (el.closest('.name')) op = 1;
    const bg = bgOf(el);
    const fg = over([col[0], col[1], col[2], col[3] * op], bg);
    const la = lum(fg), lb = lum(bg); const ratio = (Math.max(la, lb) + .05) / (Math.min(la, lb) + .05);
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight) >= 700;
    const large = size >= 24 || (size >= 18.66 && bold);
    const need = large ? 3 : 4.5;
    const key = (el.className || el.tagName) + '|' + ratio.toFixed(2);
    if (ratio < need && !seen.has(key)) { seen.add(key); out.push({ sel: el.tagName + '.' + el.className, text: el.textContent.trim().slice(0, 30), ratio: +ratio.toFixed(2), need, size }); }
  }
  return out;
}
{
  const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  let min = {};
  for (const pg of PAGES) for (const t of ALL) {
    const p = await ctx.newPage();
    await p.goto(`${BASE}house-${pg}.html?t=${t}&bare=1`, { waitUntil: 'networkidle' });
    await p.waitForTimeout(300);
    const bad = await p.evaluate(auditFn);
    if (bad.length) fails.push(`contrast ${pg} ${t}: ` + JSON.stringify(bad));
    await p.close();
  }
  await ctx.close();
}
console.log(fails.length ? 'FAILS:\n' + fails.join('\n') : 'ALL CHECKS PASSED');
await b.close();
