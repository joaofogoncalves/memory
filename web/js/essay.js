// Essay pages: the reading sheet that slides over the hero, reading progress,
// the contents highlight, the drifting objects, and the small buttons.
// One requestAnimationFrame loop drives everything that follows scroll or pointer.
// The page works without this file: essay.css scopes every pinned or hidden state to html.js.
(function () {
  'use strict';

  var hero = document.querySelector('.hero');
  var sheet = document.querySelector('.sheet');
  if (!hero || !sheet) return;

  var prog = document.querySelector('.prog');
  var bar = document.querySelector('.bar');
  var pct = document.querySelector('.pct');
  var chip = document.getElementById('chip');
  var chipPanel = document.getElementById('chip-panel');
  var chipSec = chip && chip.querySelector('.chip-sec');
  var chipPct = chip && chip.querySelector('.chip-pct');
  // The block that follows the sheet. The bar takes its colors once it reaches the top.
  var endZone = document.querySelector('.next') || document.querySelector('.site-foot');
  var heads = [].slice.call(document.querySelectorAll('.body h2[id]'));
  var tocLists = [].slice.call(document.querySelectorAll('.rail ol, .chip-panel ol')).map(function (ol) {
    return [].slice.call(ol.querySelectorAll('a'));
  });
  var specs = [].slice.call(document.querySelectorAll('.spec img'));
  var orns = heads.map(function (h) { return h.querySelector('.orn'); });

  var reduce = matchMedia('(prefers-reduced-motion: reduce)');
  var mouse = { x: 0, y: 0, tx: 0, ty: 0 };
  var lastY = -1;
  var dirty = true;        // Set when layout may have changed, so the next frame recomputes.
  var current = -2;        // Index of the section being read, -1 before the first heading.
  var lastPct = '';
  var heroShown = true;
  var motionOn = null;

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function clamp(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

  // ---- Layout that only changes on resize ----

  function measure() {
    // A hero taller than the screen pins once its bottom edge reaches the bottom of the screen.
    hero.style.setProperty('--hero-top', Math.min(0, innerHeight - hero.offsetHeight) + 'px');
    placeSpecs();
    dirty = true;
  }

  // Margin objects must not sit on top of a wide image or table that reaches into the margin.
  function placeSpecs() {
    if (!specs.length) return;
    specs.forEach(function (im) { im.style.top = ''; im.style.visibility = ''; });
    if (!specs[0].offsetParent) return; // The margin column is hidden on narrow screens.
    var top0 = sheet.getBoundingClientRect().top;
    var wide = [].slice.call(sheet.querySelectorAll('.body .breakout')).map(function (el) {
      var b = el.getBoundingClientRect();
      return [b.top - top0 - 40, b.bottom - top0 + 40];
    });
    var limit = sheet.offsetHeight - 260;
    specs.forEach(function (im) {
      var top = im.offsetTop, h = im.offsetHeight || 120, moved = false;
      for (var i = 0; i < wide.length; i++) {
        if (top + h > wide[i][0] && top < wide[i][1]) { top = wide[i][1]; moved = true; }
      }
      if (!moved) return;
      if (top > limit) im.style.visibility = 'hidden';
      else im.style.top = top + 'px';
    });
  }

  // ---- The frame loop ----

  function setMotion(on) {
    if (on === motionOn) return;
    motionOn = on;
    if (!on) {
      ['--mx', '--my', '--sy', '--p', '--sh'].forEach(function (name) { hero.style.removeProperty(name); });
      hero.style.visibility = '';
      specs.concat(orns).forEach(function (im) { if (im) im.style.transform = ''; });
    }
    dirty = true;
  }

  function frame() {
    requestAnimationFrame(frame);
    var motion = !reduce.matches;
    setMotion(motion);

    // The plate and the objects lean toward the pointer.
    if (motion && heroShown) {
      var dx = mouse.tx - mouse.x, dy = mouse.ty - mouse.y;
      if (Math.abs(dx) > 0.0005 || Math.abs(dy) > 0.0005) {
        mouse.x += dx * 0.06;
        mouse.y += dy * 0.06;
        hero.style.setProperty('--mx', mouse.x.toFixed(3));
        hero.style.setProperty('--my', mouse.y.toFixed(3));
      }
    }

    var y = window.scrollY;
    if (y === lastY && !dirty) return;
    lastY = y;
    dirty = false;

    var vh = innerHeight;
    var r = sheet.getBoundingClientRect();

    // The sheet slides up over the pinned hero. The hero recedes and darkens as it is covered.
    if (motion) {
      var covered = clamp(1 - r.top / vh);
      heroShown = r.top > 0;
      hero.style.visibility = heroShown ? 'visible' : 'hidden';
      if (heroShown) {
        hero.style.setProperty('--sy', Math.min(y, hero.offsetHeight).toFixed(1));
        hero.style.setProperty('--p', covered.toFixed(3));
        hero.style.setProperty('--sh', (covered * 0.55).toFixed(3));
      }
    }

    // Bar colors follow what is under the bar: hero, reading sheet, or the next-essay block.
    var endTop = endZone ? endZone.getBoundingClientRect().top : Infinity;
    var reading = r.top < 44 && endTop >= 44;
    bar.classList.toggle('scrolled', y > 8);
    bar.classList.toggle('read', reading);
    bar.classList.toggle('nxt', endTop < 44);
    if (!reading && chip && chip.getAttribute('aria-expanded') === 'true') setChip(false);

    // Reading progress: 0 when the sheet reaches mid-screen, 1 when its end reaches the bottom.
    var read = clamp((vh * 0.5 - r.top) / Math.max(1, r.height - vh * 0.5));
    if (prog) prog.style.transform = 'scaleX(' + read.toFixed(4) + ')';
    var text = pad(Math.round(read * 100)) + '%';
    if (text !== lastPct) {
      lastPct = text;
      if (pct) pct.textContent = text;
      if (chipPct) chipPct.textContent = text;
    }

    // The section being read is the last heading above the upper third of the screen.
    var on = -1;
    var tops = heads.map(function (h) { return h.getBoundingClientRect().top; });
    for (var i = 0; i < tops.length; i++) if (tops[i] < vh * 0.35) on = i;
    if (on !== current) {
      current = on;
      tocLists.forEach(function (links) {
        links.forEach(function (a, j) {
          if (j === on) a.setAttribute('aria-current', 'location');
          else a.removeAttribute('aria-current');
        });
      });
      if (chipSec) chipSec.textContent = heads.length ? (on < 0 ? 'Intro' : pad(on + 1) + '/' + pad(heads.length)) : '';
    }

    if (!motion) return;

    // Objects drift and turn a little as they cross the screen.
    var k, t, c;
    if (specs.length && specs[0].offsetParent) {
      for (i = 0; i < specs.length; i++) {
        c = r.top + specs[i].offsetTop + specs[i].offsetHeight / 2;
        if (c < -260 || c > vh + 260) continue;
        k = +specs[i].dataset.k;
        t = c / vh - 0.5;
        specs[i].style.transform = 'translate3d(0,' + (t * -90 * k).toFixed(1) + 'px,0) rotate(' + (t * 14 * k).toFixed(2) + 'deg)';
      }
    }
    for (i = 0; i < orns.length; i++) {
      if (!orns[i] || !orns[i].offsetParent || tops[i] < -160 || tops[i] > vh + 160) continue;
      k = +orns[i].dataset.k;
      t = tops[i] / vh - 0.5;
      orns[i].style.transform = 'translate3d(0,' + (t * -22 * k).toFixed(1) + 'px,0) rotate(' + (t * 12 * k).toFixed(2) + 'deg)';
    }
  }

  addEventListener('pointermove', function (e) {
    if (e.pointerType && e.pointerType !== 'mouse') return;
    mouse.tx = (e.clientX / innerWidth) * 2 - 1;
    mouse.ty = (e.clientY / innerHeight) * 2 - 1;
  }, { passive: true });
  addEventListener('resize', measure);
  addEventListener('load', measure);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(measure);
  if (reduce.addEventListener) reduce.addEventListener('change', function () { dirty = true; });

  measure();
  requestAnimationFrame(frame);

  // ---- Depth layers: show them together once every layer has loaded ----

  var plate = document.querySelector('.plate.layered');
  if (plate && !reduce.matches) {
    var layers = [].slice.call(plate.querySelectorAll('.pl'));
    Promise.all(layers.map(function (im) {
      im.loading = 'eager';
      if (im.complete && im.naturalWidth) return im.decode ? im.decode() : null;
      return new Promise(function (resolve, reject) {
        im.addEventListener('load', resolve);
        im.addEventListener('error', reject);
      });
    })).then(function () { plate.classList.add('layers-in'); }, function () { /* Keep the flat image. */ });
  }

  // ---- Progress chip: opens the contents list on narrow screens ----

  function setChip(open) {
    if (!chip || !chipPanel) return;
    chip.setAttribute('aria-expanded', String(open));
    chipPanel.hidden = !open;
  }
  if (chip && chipPanel) {
    chip.addEventListener('click', function () { setChip(chip.getAttribute('aria-expanded') !== 'true'); });
    chipPanel.addEventListener('click', function (e) { if (e.target.closest('a')) setChip(false); });
    document.addEventListener('click', function (e) {
      if (!chipPanel.hidden && !chip.contains(e.target) && !chipPanel.contains(e.target)) setChip(false);
    });
    addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !chipPanel.hidden) { setChip(false); chip.focus(); }
    });
  }

  // ---- Copy buttons ----

  function copyText(text, label, done, idle) {
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(function () {
      label.textContent = done;
      setTimeout(function () { label.textContent = idle; }, 2000);
    });
  }

  var copyLink = document.querySelector('.copy-link');
  if (copyLink) {
    copyLink.addEventListener('click', function () {
      copyText(location.href.split('#')[0], copyLink.querySelector('span'), 'Copied', 'Copy link');
    });
  }

  [].forEach.call(document.querySelectorAll('.body .highlight'), function (block) {
    var code = block.querySelector('pre');
    if (!code) return;
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'copy-code';
    btn.textContent = 'Copy';
    btn.addEventListener('click', function () { copyText(code.textContent, btn, 'Copied', 'Copy'); });
    block.appendChild(btn);
  });
})();
