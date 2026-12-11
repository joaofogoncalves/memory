/* ============================================================
   Home page: each essay is a world.

   One requestAnimationFrame loop drives everything that moves:
   the floating objects, the plate and word parallax, the word
   band, the image parallax in the bento, and the subscribe
   headline. IntersectionObserver tells the loop what is on
   screen and triggers the scroll reveals. Worlds switch from the
   picker, the arrow keys, and a horizontal swipe on the hero.
   Vanilla JS, no dependencies.

   Without JavaScript the first world and all content show as
   they are. With prefers-reduced-motion the loop does not run,
   and a world change is an instant swap (home.css removes the
   transitions).

   The frame-subscriber loop and the clamp/range scroll math are
   adapted from scrolltide/ai-studio-skill (MIT).
   ============================================================ */

(function () {
  'use strict';

  var root = document.documentElement;
  var hero = document.getElementById('hero');
  if (!hero) return;

  var reduceQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  var reduced = reduceQuery.matches;

  function each(list, fn) { Array.prototype.forEach.call(list, fn); }
  function clamp(v, min, max) { return Math.min(max, Math.max(min, v)); }
  function easeOut(t) { return 1 - Math.pow(1 - t, 3); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }

  /** Limits v to the range (lo, hi) with a soft stop. lo <= 0 <= hi. Near zero it returns v almost unchanged. */
  function soften(v, lo, hi) {
    if (v > 0) return hi > 0.5 ? hi * Math.tanh(v / hi) : 0;
    return lo < -0.5 ? lo * Math.tanh(v / lo) : 0;
  }

  /* ----------------------------------------------------------
     The loop: every moving part subscribes here
     ---------------------------------------------------------- */
  var subscribers = [];
  var rafId = null;
  var lastTime = 0;

  function onFrame(fn) { subscribers.push(fn); }

  function tick(time) {
    var dt = lastTime ? Math.min(64, time - lastTime) : 16.7;
    lastTime = time;
    for (var i = 0; i < subscribers.length; i++) subscribers[i](time, dt);
    rafId = requestAnimationFrame(tick);
  }

  function startLoop() { if (!rafId && !reduced) rafId = requestAnimationFrame(tick); }
  function stopLoop() { if (rafId) { cancelAnimationFrame(rafId); rafId = null; lastTime = 0; } }

  /* ----------------------------------------------------------
     What is on screen
     ---------------------------------------------------------- */
  var seen = new Map();
  var seenChanged = false; // tells the scroll-linked parts to update once more after something came on screen
  var watcher = 'IntersectionObserver' in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) { seen.set(entry.target, entry.isIntersecting); });
    seenChanged = true;
  }, { rootMargin: '12% 0px' }) : null;

  function track(el) { if (el && watcher) watcher.observe(el); return el; }
  function inView(el) { return seen.get(el) !== false; }

  /* ----------------------------------------------------------
     Pointer, eased toward its target each frame. -1 to 1 on both axes.
     ---------------------------------------------------------- */
  var pointer = { x: 0, y: 0, tx: 0, ty: 0 };

  window.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'touch') return;
    pointer.tx = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.ty = (e.clientY / window.innerHeight) * 2 - 1;
  }, { passive: true });
  root.addEventListener('mouseleave', function () { pointer.tx = 0; pointer.ty = 0; });

  onFrame(function (time, dt) {
    // 0.06 per frame at 60 fps, the same on faster displays.
    var a = 1 - Math.pow(0.94, dt / 16.7);
    pointer.x += (pointer.tx - pointer.x) * a;
    pointer.y += (pointer.ty - pointer.y) * a;
  });

  /* ----------------------------------------------------------
     Worlds: switching, and loading the images of the ones not shown yet
     ---------------------------------------------------------- */
  var worldEls = Array.prototype.slice.call(hero.querySelectorAll('.world'));
  var thumbs = Array.prototype.slice.call(hero.querySelectorAll('.picker .th'));
  var countEl = hero.querySelector('.count .m');
  var live = document.getElementById('hero-live');
  var themeMeta = document.querySelector('meta[name="theme-color"]');
  var total = worldEls.length;
  var cur = 0;
  var layoutDirty = true;

  /** Later worlds ship with data-src so only the first world's images load with the page. */
  function hydrate(world) {
    each(world.querySelectorAll('img[data-src]'), function (img) {
      img.src = img.getAttribute('data-src');
      img.removeAttribute('data-src');
    });
  }

  function show(i, announce) {
    if (!total) return;
    cur = ((i % total) + total) % total;
    var world = worldEls[cur];
    hydrate(world);
    (world.getAttribute('data-vars') || '').split(';').forEach(function (pair) {
      var at = pair.indexOf(':');
      if (at > 0) root.style.setProperty(pair.slice(0, at), pair.slice(at + 1));
    });
    worldEls.forEach(function (el, j) { el.classList.toggle('on', j === cur); });
    thumbs.forEach(function (el, j) {
      el.classList.toggle('on', j === cur);
      el.setAttribute('aria-pressed', String(j === cur));
    });
    hero.style.setProperty('--prog', ((cur + 1) / total).toFixed(3));
    if (countEl) countEl.innerHTML = '<b>' + pad(cur + 1) + '</b> / ' + pad(total);
    if (themeMeta) themeMeta.setAttribute('content', root.style.getPropertyValue('--ground'));
    if (announce && live) live.textContent = world.getAttribute('aria-label') || '';
    layoutDirty = true;
  }

  thumbs.forEach(function (button, j) {
    button.addEventListener('click', function () { show(j, true); });
  });
  var prev = hero.querySelector('.picker .prev');
  var next = hero.querySelector('.picker .next');
  if (prev) prev.addEventListener('click', function () { show(cur - 1, true); });
  if (next) next.addEventListener('click', function () { show(cur + 1, true); });

  // Arrow keys switch worlds while the hero is on screen.
  window.addEventListener('keydown', function (e) {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (document.body.classList.contains('menu-open') || !inView(hero)) return;
    var target = e.target;
    if (target && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))) return;
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault();
    show(cur + (e.key === 'ArrowRight' ? 1 : -1), true);
  });

  /* A horizontal touch or pen stroke across the hero switches worlds: right to left
     for the next one. home.css sets touch-action: pan-y on the hero, so vertical
     strokes still scroll the page; the browser then cancels the pointer and the
     stroke is dropped. A mouse drag does nothing. */
  var SWIPE_MIN = 48;     // px of horizontal travel
  var SWIPE_RATIO = 1.5;  // horizontal travel must be this many times the vertical
  var swipe = null;
  var swipedAt = -1e9;
  if (total > 1) {
    hero.addEventListener('pointerdown', function (e) {
      swipe = (e.pointerType === 'mouse' || !e.isPrimary) ? null : { id: e.pointerId, x: e.clientX, y: e.clientY };
    }, { passive: true });
    hero.addEventListener('pointerup', function (e) {
      if (!swipe || e.pointerId !== swipe.id) return;
      var dx = e.clientX - swipe.x, dy = e.clientY - swipe.y;
      swipe = null;
      if (Math.abs(dx) < SWIPE_MIN || Math.abs(dx) < Math.abs(dy) * SWIPE_RATIO) return;
      swipedAt = performance.now();
      show(cur + (dx < 0 ? 1 : -1), true);
    }, { passive: true });
    hero.addEventListener('pointercancel', function () { swipe = null; }, { passive: true });
    // A stroke that ends on a link or a button switches worlds only; it does not also click.
    hero.addEventListener('click', function (e) {
      if (performance.now() - swipedAt < 400) { e.preventDefault(); e.stopPropagation(); }
    }, true);
  }

  /** Loads the other worlds' images one world at a time, once the page has loaded and the browser is idle. */
  function loadRest() {
    var queue = [];
    for (var j = 1; j < total; j++) queue.push((cur + j) % total);
    (function step() {
      if (!queue.length) return;
      hydrate(worldEls[queue.shift()]);
      setTimeout(step, 350);
    })();
  }

  function whenIdle(fn) {
    if ('requestIdleCallback' in window) window.requestIdleCallback(fn, { timeout: 3000 });
    else setTimeout(fn, 1200);
  }

  // With Save-Data on, a world's images load only when the visitor picks it.
  var saveData = navigator.connection && navigator.connection.saveData;
  if (!saveData) {
    if (document.readyState === 'complete') whenIdle(loadRest);
    else window.addEventListener('load', function () { whenIdle(loadRest); });
  }

  /* ----------------------------------------------------------
     Floating objects

     Each object moves with the pointer (more for nearer objects), drifts slowly
     on its own, and rises a little as the page scrolls. The plate and its depth
     layers keep the smaller amplitude set in home.css.

     layoutSprites() measures how far each object may travel before it would leave
     the hero or reach the title block. soften() keeps the motion inside that range.
     ---------------------------------------------------------- */
  var POINTER_X = 60;   // px per unit of depth at the edge of the window
  var POINTER_Y = 46;
  var SCROLL_RISE = 0.3; // px per px scrolled, per unit of depth
  var EDGE = 6;          // px kept between an object and the hero's edge
  var TEXT_GAP = 14;     // px kept between an object and the title block
  var sprites = [];

  /** The box around the visible text and buttons of a world's copy block, in hero coordinates. */
  function textBox(world, heroRect) {
    var copy = world.querySelector('.copy');
    if (!copy) return null;
    var box = { left: Infinity, top: Infinity, right: -Infinity, bottom: -Infinity };
    function add(r) {
      if (!r.width || !r.height) return;
      box.left = Math.min(box.left, r.left); box.right = Math.max(box.right, r.right);
      box.top = Math.min(box.top, r.top); box.bottom = Math.max(box.bottom, r.bottom);
    }
    var walker = document.createTreeWalker(copy, NodeFilter.SHOW_TEXT);
    var range = document.createRange();
    var node;
    while ((node = walker.nextNode())) {
      if (!/\S/.test(node.nodeValue)) continue;
      range.selectNodeContents(node);
      each(range.getClientRects(), add);
    }
    each(copy.querySelectorAll('.pill'), function (el) { add(el.getBoundingClientRect()); });
    if (box.left === Infinity) return null;
    return {
      left: box.left - heroRect.left - TEXT_GAP, right: box.right - heroRect.left + TEXT_GAP,
      top: box.top - heroRect.top - TEXT_GAP, bottom: box.bottom - heroRect.top + TEXT_GAP
    };
  }

  function layoutSprites() {
    layoutDirty = false;
    var world = worldEls[cur];
    var orbit = world && world.querySelector('.orbit');
    if (!orbit) { sprites = []; return; }
    var heroRect = hero.getBoundingClientRect();
    var width = hero.clientWidth, height = hero.clientHeight;
    var text = textBox(world, heroRect);
    var plateEl = world.querySelector('.plate');
    var plateRect = plateEl && plateEl.getBoundingClientRect();
    var plate = plateRect && plateRect.width ? {
      left: plateRect.left - heroRect.left, right: plateRect.right - heroRect.left,
      top: plateRect.top - heroRect.top, bottom: plateRect.bottom - heroRect.top
    } : null;

    sprites = Array.prototype.map.call(world.querySelectorAll('.sp'), function (el, j) {
      var k = parseFloat(el.getAttribute('data-k')) || 1;
      var r = parseFloat(el.getAttribute('data-r')) || 0;
      var w = el.offsetWidth, h = el.offsetHeight || w;
      // Bounding box of the rotated object. offsetLeft and offsetTop are its center (see .sp in home.css).
      var rad = Math.abs(r) * Math.PI / 180;
      var hw = (w * Math.cos(rad) + h * Math.sin(rad)) / 2;
      var hh = (w * Math.sin(rad) + h * Math.cos(rad)) / 2;
      var cx = orbit.offsetLeft + el.offsetLeft, cy = orbit.offsetTop + el.offsetTop;
      var box = { left: cx - hw, right: cx + hw, top: cy - hh, bottom: cy + hh };

      // Allowed travel inside the hero.
      var minX = EDGE - box.left, maxX = width - EDGE - box.right;
      var minY = EDGE - box.top, maxY = height - EDGE - box.bottom;
      if (text) {
        // The title block sits left of or below the objects. Keep each object clear
        // of it along the axis that needs the smaller correction.
        var needX = text.right - box.left;  // > 0: move right by this much to clear the text
        var needY = box.bottom - text.top;  // > 0: move up by this much to clear the text
        if (needX <= needY) minX = Math.max(minX, needX);
        else maxY = Math.min(maxY, -needY);
      }
      if (plate && el.classList.contains('near')) {
        // A near object sits in front of the plate. Keep its center at or outside the
        // plate edge it rests closest to, so it overlaps the edge but never covers the picture.
        var allow = Math.min(w, h) * 0.1;
        var dl = cx - plate.left, dr = plate.right - cx, dt = cy - plate.top, db = plate.bottom - cy;
        var side = Math.min(dl, dr, dt, db);
        if (side === dr) minX = Math.max(minX, plate.right - allow - cx);
        else if (side === dl) maxX = Math.min(maxX, plate.left + allow - cx);
        else if (side === db) minY = Math.max(minY, plate.bottom - allow - cy);
        else maxY = Math.min(maxY, plate.top + allow - cy);
      }
      // Staying inside the hero wins over clearing the text.
      if (minX > maxX) minX = maxX;
      if (maxY < minY) maxY = minY;
      // A resting position outside the allowed range gets a fixed push back into it.
      var pushX = clamp(0, minX, maxX), pushY = clamp(0, minY, maxY);

      var drift = 5.5 + 4 * k; // px. Nearer objects drift a little more.
      return {
        el: el, k: k, r: r, pushX: pushX, pushY: pushY,
        loX: minX - pushX, hiX: maxX - pushX, loY: minY - pushY, hiY: maxY - pushY,
        driftX: drift * 0.6, driftY: drift, driftR: Math.min(2.6, 1.3 + 0.6 * k),
        // Each object gets its own periods (in seconds) and phase, so they never move in step.
        speedX: 6.283 / (8.5 + (j % 3) * 1.3), speedY: 6.283 / (6 + (j % 4) * 1.1),
        speedR: 6.283 / (9.5 + (j % 5) * 0.9), phase: j * 2.4
      };
    });
  }

  each(hero.querySelectorAll('.sp'), function (img) {
    img.addEventListener('load', function () { layoutDirty = true; });
  });
  window.addEventListener('resize', function () { layoutDirty = true; });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { layoutDirty = true; });

  track(hero);
  var heroState = { mx: 9, my: 9, sy: -1 };

  onFrame(function (time) {
    if (!inView(hero)) return;
    var sy = window.scrollY;

    // The plate, its layers, and the giant word read these in home.css.
    if (Math.abs(pointer.x - heroState.mx) > 0.0005 || Math.abs(pointer.y - heroState.my) > 0.0005) {
      heroState.mx = pointer.x; heroState.my = pointer.y;
      hero.style.setProperty('--mx', pointer.x.toFixed(3));
      hero.style.setProperty('--my', pointer.y.toFixed(3));
    }
    if (sy !== heroState.sy) {
      heroState.sy = sy;
      hero.style.setProperty('--sy', sy.toFixed(1));
    }

    if (layoutDirty) layoutSprites();
    var t = time / 1000;
    for (var i = 0; i < sprites.length; i++) {
      var s = sprites[i];
      var x = -pointer.x * s.k * POINTER_X + Math.cos(t * s.speedX + s.phase * 1.7) * s.driftX;
      var y = -pointer.y * s.k * POINTER_Y - sy * s.k * SCROLL_RISE + Math.sin(t * s.speedY + s.phase) * s.driftY;
      var rot = s.r + Math.sin(t * s.speedR + s.phase * 0.6) * s.driftR;
      x = s.pushX + soften(x, s.loX, s.hiX);
      y = s.pushY + soften(y, s.loY, s.hiY);
      s.el.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px,0) rotate(' + rot.toFixed(2) + 'deg)';
    }
  });

  /* ----------------------------------------------------------
     Scroll-linked parts below the hero. Each one updates only while it is on
     screen and only when the scroll position or the window size changed.
     ---------------------------------------------------------- */
  var band = track(document.querySelector('.marq'));
  var bandText = band && band.firstElementChild;
  var bandSet = bandText && bandText.firstElementChild;
  // shift: px the strip is moved left. period: width of one copy of the words, so shift wraps
  // after it. hover and focus hold the strip still; it then goes on from where it stopped.
  var bandState = { shift: 0, sy: 0, period: 0, hover: false, focus: false };
  var driftImages = Array.prototype.slice.call(document.querySelectorAll('.bento .drift'));
  driftImages.forEach(function (img) { track(img.parentElement); });
  var sub = track(document.querySelector('.sub'));
  var subTitle = sub && sub.querySelector('h2');
  var scrollState = { sy: -1, vh: 0, stretch: 0 };

  function placeBand() {
    if (!bandState.period && bandSet) bandState.period = bandSet.offsetWidth;
    var p = bandState.period;
    if (p > 0) bandState.shift = ((bandState.shift % p) + p) % p;
    bandText.style.transform = 'translate3d(' + (-bandState.shift).toFixed(1) + 'px,0,0)';
  }

  if (band && bandText) {
    var measureBand = function () { bandState.period = 0; };
    window.addEventListener('resize', measureBand);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(measureBand);
    band.addEventListener('pointerenter', function (e) { if (e.pointerType !== 'touch') bandState.hover = true; });
    band.addEventListener('pointerleave', function () { bandState.hover = false; });
    band.addEventListener('focusout', function () { bandState.focus = false; });
    // A word that takes keyboard focus comes fully into view. The words in the first copy
    // sit within one period of the strip's start, so the shift stays in range without wrapping.
    band.addEventListener('focusin', function (e) {
      bandState.focus = true;
      var r = e.target.getBoundingClientRect(), b = band.getBoundingClientRect();
      if (r.left >= b.left && r.right <= b.right) return;
      var pad = Math.min(24, b.width * 0.05);
      // The word's place in the strip, whatever transform the strip has now.
      var at = r.left - bandText.getBoundingClientRect().left;
      bandState.shift = Math.max(0, at - pad);
      placeBand();
    });
  }

  onFrame(function () {
    var sy = window.scrollY, vh = window.innerHeight;
    if (sy === scrollState.sy && vh === scrollState.vh && !seenChanged) return;
    scrollState.sy = sy; scrollState.vh = vh; seenChanged = false;

    // The word band slides sideways as the page scrolls, unless the pointer or focus is on it.
    if (bandText) {
      if (!bandState.hover && !bandState.focus) bandState.shift += (sy - bandState.sy) * 0.35;
      bandState.sy = sy;
      if (inView(band)) placeBand();
    }

    // Light parallax: each image shifts inside its frame by where the frame sits in the window.
    for (var i = 0; i < driftImages.length; i++) {
      var frame = driftImages[i].parentElement;
      if (!inView(frame)) continue;
      var r = frame.getBoundingClientRect();
      var offset = clamp((r.top + r.height / 2) / vh - 0.5, -0.7, 0.7);
      driftImages[i].style.transform = 'translate3d(0,' + (offset * -9).toFixed(2) + '%,0)';
    }

    // The subscribe headline widens from condensed to wide as its block scrolls in.
    if (subTitle && inView(sub)) {
      var sr = sub.getBoundingClientRect();
      var p = easeOut(clamp((vh - sr.top) / (sr.height + 40), 0, 1));
      var stretch = Math.round((62 + 63 * p) * 2) / 2;
      if (stretch !== scrollState.stretch) {
        scrollState.stretch = stretch;
        subTitle.style.fontStretch = stretch + '%';
      }
    }
  });

  /* ----------------------------------------------------------
     Scroll reveals. Blocks that enter together get a staggered delay.
     ---------------------------------------------------------- */
  var revealEls = Array.prototype.slice.call(document.querySelectorAll('.rv'));
  var revealer = null;

  function revealAll() {
    if (revealer) revealer.disconnect();
    revealEls.forEach(function (el) { el.classList.add('in'); });
  }

  if (reduced || !('IntersectionObserver' in window)) {
    revealAll();
  } else {
    revealer = new IntersectionObserver(function (entries) {
      var order = 0;
      entries.forEach(function (entry) {
        var passed = entry.boundingClientRect.bottom < 0; // already above the window, for example after a reload
        if (!entry.isIntersecting && !passed) return;
        if (entry.isIntersecting) entry.target.style.setProperty('--d', (order++ * 0.09).toFixed(2) + 's');
        entry.target.classList.add('in');
        revealer.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
    revealEls.forEach(function (el) { revealer.observe(el); });
  }

  /* ----------------------------------------------------------
     Start
     ---------------------------------------------------------- */
  /** Removes what the loop wrote, so the page rests in its CSS state. */
  function clearMotion() {
    each(hero.querySelectorAll('.sp'), function (el) { el.style.transform = ''; });
    ['--mx', '--my', '--sy'].forEach(function (name) { hero.style.removeProperty(name); });
    if (bandText) bandText.style.transform = '';
    bandState.shift = 0; bandState.sy = window.scrollY;
    driftImages.forEach(function (img) { img.style.transform = ''; });
    if (subTitle) subTitle.style.fontStretch = '';
    heroState.mx = heroState.my = 9; heroState.sy = -1;
    scrollState.sy = -1; scrollState.stretch = 0;
  }

  function onMotionPreference() {
    reduced = reduceQuery.matches;
    if (reduced) { stopLoop(); clearMotion(); revealAll(); }
    else startLoop();
  }
  if (reduceQuery.addEventListener) reduceQuery.addEventListener('change', onMotionPreference);

  // ?w=N opens on a given world, counted from 0. Used for review links.
  var asked = new URLSearchParams(window.location.search).get('w');
  if (asked !== null && asked !== '' && !isNaN(+asked)) show(+asked, false);

  window.__homeReady = true;
  startLoop();
})();
