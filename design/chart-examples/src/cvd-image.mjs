// Scratch check: deuteranopia simulation of rendered charts (bar and radar) for the five Riso variants.
import { createRequire } from 'node:module';
import { simulateRgb } from './house3-themes.mjs';
const REPO = '/Users/joaogoncalves-tribe/Workspace/memory';
const sharp = createRequire(`${REPO}/charts/`)('sharp');
const ids = ['riso-raspberry', 'riso-vermilion', 'riso-forest', 'riso-plum', 'riso-ink'], kind = process.argv[2] || 'deutan';
const W = 640, H = 360, G = 8, comps = [];
for (const [r, id] of ids.entries()) for (const [c, n] of ['contribution', 'four-shapes', 'floor-and-ceiling'].entries()) {
  const { data, info } = await sharp(`${REPO}/design/directions/assets/house/chart-${id}-${n}.webp`).resize(W, H).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  for (let i = 0; i < data.length; i += 3) { const o = simulateRgb([data[i], data[i + 1], data[i + 2]], kind); data[i] = o[0]; data[i + 1] = o[1]; data[i + 2] = o[2]; }
  comps.push({ input: await sharp(data, { raw: info }).png().toBuffer(), left: G + c * (W + G), top: G + r * (H + G) });
}
await sharp({ create: { width: G + 3 * (W + G), height: G + ids.length * (H + G), channels: 3, background: '#888888' } }).composite(comps).png().toFile(process.argv[3]);
