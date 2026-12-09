// New-set assets for F: flat heroes, optional 3-layer plates, and one sprite per floating item.
import { createRequire } from 'module';
import fs from 'fs'; import path from 'path';
const require = createRequire('/Users/joaogoncalves-tribe/Workspace/memory/charts/');
const sharp = require('sharp');
const [gen, out] = process.argv.slice(2);
const man = { sprites: {}, layered: [] };
for (let i = 1; i <= 5; i++) {
  await sharp(path.join(gen, `hero${i}.png`)).resize({ width: 1800 }).webp({ quality: 84 }).toFile(path.join(out, `hero2-${i}.webp`));
  const ls = [0, 1, 2].map(j => path.join(gen, j === 0 ? `split${i}.png` : `split${i}-${j}.png`));
  if (ls.every(f => fs.existsSync(f))) { for (let j = 0; j < 3; j++) await sharp(ls[j]).resize({ width: 1800 }).webp({ quality: j ? 88 : 82, alphaQuality: 90 }).toFile(path.join(out, `plate2-${i}-${j}.webp`)); man.layered.push(i); }
  const src = path.join(gen, `items${i}.png`); const meta = await sharp(src).metadata();
  const k = 8, w = Math.round(meta.width / k), h = Math.round(meta.height / k);
  const a = await sharp(src).resize(w, h).extractChannel(3).raw().toBuffer();
  const seen = new Uint8Array(w * h); const boxes = [];
  for (let s = 0; s < w * h; s++) { if (seen[s] || a[s] < 24) continue; let x0 = w, y0 = h, x1 = 0, y1 = 0, n = 0; const q = [s]; seen[s] = 1;
    while (q.length) { const c = q.pop(); const x = c % w, y = (c / w) | 0; n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const nx = x + dx, ny = y + dy; if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue; const ni = ny * w + nx; if (!seen[ni] && a[ni] >= 24) { seen[ni] = 1; q.push(ni); } } }
    if (n > 90) boxes.push([x0, y0, x1, y1]); }
  man.sprites[i] = [];
  for (const [j, [x0, y0, x1, y1]] of boxes.entries()) { const pad = 2, L = Math.max(0, (x0 - pad) * k), T = Math.max(0, (y0 - pad) * k);
    const W = Math.min(meta.width - L, (x1 - x0 + 1 + pad * 2) * k), H = Math.min(meta.height - T, (y1 - y0 + 1 + pad * 2) * k); const f = `it2-${i}-${j}.webp`;
    await sharp(src).extract({ left: L, top: T, width: W, height: H }).resize({ width: Math.round(W / 2) }).webp({ quality: 88, alphaQuality: 90 }).toFile(path.join(out, f));
    man.sprites[i].push({ f, cx: +((L + W / 2) / meta.width).toFixed(4), cy: +((T + H / 2) / meta.height).toFixed(4), w: +(W / meta.width).toFixed(4) }); }
}
fs.writeFileSync(path.join(out, 'manifest2.json'), JSON.stringify(man));
console.log('layered:', man.layered.join(',') || 'none', '| sprites:', Object.values(man.sprites).map(v => v.length).join(','));
