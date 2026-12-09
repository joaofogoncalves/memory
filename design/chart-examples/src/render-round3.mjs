#!/usr/bin/env node
// Round 3: renders three charts in each of the seven fixed themes for the page mockups.
// Writes 1600 x 900 WebP files to design/directions/assets/house/chart-<theme id>-<chart>.webp.
// Run from the repo root: node render-round3.mjs [themeId] [chartName]
import { createRequire } from 'node:module';
import { mkdir } from 'node:fs/promises';
import { CHARTS, renderChart, launch, loadLogo } from './render-house.mjs';
import { THEMES3 } from './house3-themes.mjs';

const REPO = '/Users/joaogoncalves-tribe/Workspace/memory';
const sharp = createRequire(`${REPO}/charts/`)('sharp');
const OUT = `${REPO}/design/directions/assets/house`;
const ORDER = ['four-shapes', 'contribution', 'floor-and-ceiling']; // the post-page mockup needs four-shapes first

const [onlyTheme, onlyChart] = process.argv.slice(2);
await mkdir(OUT, { recursive: true });
const browser = await launch(), logo = await loadLogo();
for (const name of ORDER) {
  if (onlyChart && onlyChart !== name) continue;
  const c = CHARTS.find(x => x.name === name);
  for (const th of THEMES3) {
    if (onlyTheme && onlyTheme !== 'all' && onlyTheme !== th.id) continue;
    const png = await renderChart(browser, th, c, logo);
    // Rendered at 3200 x 1800 and scaled down, so small text stays clean at 1600 x 900.
    await sharp(png).resize(1600, 900, { kernel: 'lanczos3' }).webp({ quality: 86 }).toFile(`${OUT}/chart-${th.id}-${name}.webp`);
    console.log(`chart-${th.id}-${name}.webp`);
  }
}
await browser.close();
