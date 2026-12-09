/* ============================================================
   Homepage: one rAF loop drives the particle canvas, the pinned
   hero stage, and the essay reel.
   Vanilla JS, no dependencies

   Scroll effects run only when <html> has .js-scroll, which the
   inline gate in <head> sets unless the visitor prefers reduced
   motion. Without it the page is a plain document: the hero is
   static, the reel is a scrollable row, and the particles drift
   without forming up.

   Scroll engine, reel, and fit-to-width patterns adapted from
   scrolltide/ai-studio-skill (MIT).
   ============================================================ */

(function () {
  'use strict';

  var root = document.documentElement;
  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var scrollMode = root.classList.contains('js-scroll');

  /* ----------------------------------------------------------
     Scroll math
     ---------------------------------------------------------- */
  function clamp(v, min, max) { return Math.min(max, Math.max(min, v)); }
  /** Where v sits between a and b, clamped to 0-1. Every beat is written in this unit. */
  function range(v, a, b) { return clamp((v - a) / (b - a), 0, 1); }
  function smoothstep(t) { return t * t * (3 - 2 * t); }
  function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }

  /* ----------------------------------------------------------
     The loop: every scroll-driven part subscribes here
     ---------------------------------------------------------- */
  var subscribers = [];
  var rafId = null;

  function onFrame(fn) { subscribers.push(fn); }

  function tick(time) {
    for (var i = 0; i < subscribers.length; i++) subscribers[i](time);
    rafId = requestAnimationFrame(tick);
  }

  function startLoop() { if (!rafId) rafId = requestAnimationFrame(tick); }
  function stopLoop() { if (rafId) { cancelAnimationFrame(rafId); rafId = null; } }

  /**
   * Progress through a tall section whose child is position: sticky.
   * 0 when the section's top meets the viewport top, 1 when the child is about to unpin.
   */
  function pinProgress(section) {
    var rect = section.getBoundingClientRect();
    var vh = window.innerHeight;
    return { p: clamp(-rect.top / Math.max(1, rect.height - vh), 0, 1), rect: rect, vh: vh };
  }

  /** Run render(p) for a pinned section, only while it's on screen and only when p moved. */
  function drive(section, render) {
    var last = -1;
    onFrame(function () {
      var s = pinProgress(section);
      if (s.rect.bottom < 0 || s.rect.top > s.vh) return;
      if (Math.abs(s.p - last) < 0.00005) return;
      last = s.p;
      render(s.p);
    });
  }

  /* Shared between the hero stage (writes) and the particles (read). */
  var swarm = { order: 0, count: 0 };

  /* ----------------------------------------------------------
     1. Particle swarm
        order 0: nodes drift freely. order 1: every node sits on
        its point of a triangular lattice, linked to its neighbours.
     ---------------------------------------------------------- */
  function initParticles() {
    var canvas = document.getElementById('hero-canvas');
    if (!canvas) return;
    var ctx = canvas.getContext('2d');
    if (!ctx) return;

    var dpr = window.devicePixelRatio || 1;
    var w = 0, h = 0, spacing = 110;
    var particles = [];
    var mouseX = -9999, mouseY = -9999;

    function resize() {
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = w * dpr;
      canvas.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function spawn(x, y, tx, ty) {
      return {
        x: x, y: y, tx: tx, ty: ty,
        vx: (Math.random() - 0.5) * 0.5,
        vy: (Math.random() - 0.5) * 0.5,
        r: Math.random() * 1.5 + 0.8,
        alpha: Math.random() * 0.35 + 0.15,
        phase: Math.random() * Math.PI * 2,
        sx: x, sy: y
      };
    }

    function createParticles() {
      var area = w * h;
      var density = clamp(Math.round(area / 12000), 40, 200);
      // Each lattice point owns a cell of spacing x (spacing * 0.866).
      spacing = Math.sqrt(area / density / 0.866);
      var rowH = spacing * 0.866;
      var cols = Math.ceil(w / spacing) + 1;
      var rows = Math.ceil(h / rowH) + 1;
      var offX = (w - (cols - 1) * spacing - spacing / 2) / 2;
      var offY = (h - (rows - 1) * rowH) / 2;

      var targets = [];
      for (var r = 0; r < rows; r++) {
        for (var c = 0; c < cols; c++) {
          targets.push([offX + c * spacing + (r % 2 ? spacing / 2 : 0), offY + r * rowH]);
        }
      }
      // Shuffle so each node travels a different way to its place.
      for (var i = targets.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = targets[i]; targets[i] = targets[j]; targets[j] = tmp;
      }

      particles = [];
      for (var k = 0; k < targets.length; k++) {
        particles.push(spawn(Math.random() * w, Math.random() * h, targets[k][0], targets[k][1]));
      }
      swarm.count = particles.length;
    }

    function draw(time) {
      ctx.clearRect(0, 0, w, h);
      var e = swarm.order;
      var free = 1 - e;
      var len = particles.length;
      var t = (time || 0) * 0.0006;
      var i, j, p, dx, dy, dist;

      for (i = 0; i < len; i++) {
        p = particles[i];
        p.x += p.vx;
        p.y += p.vy;
        // Bounce rather than wrap: a wrap would jump across the screen mid-formation.
        if (p.x < 0 || p.x > w) { p.vx = -p.vx; p.x = clamp(p.x, 0, w); }
        if (p.y < 0 || p.y > h) { p.vy = -p.vy; p.y = clamp(p.y, 0, h); }

        // In formation each node breathes a few pixels around its lattice point.
        var hx = p.tx + Math.sin(t + p.phase) * 3;
        var hy = p.ty + Math.cos(t * 0.8 + p.phase) * 3;
        var x = p.x + (hx - p.x) * e;
        var y = p.y + (hy - p.y) * e;

        dx = x - mouseX;
        dy = y - mouseY;
        dist = Math.sqrt(dx * dx + dy * dy) || 1;
        var a = p.alpha;
        if (dist < 150) {
          var near = 1 - dist / 150;
          a = Math.min(a + 0.3 * near, 0.8);
          p.x += (dx / dist) * 0.7 * near * free;
          p.y += (dy / dist) * 0.7 * near * free;
          x += (dx / dist) * 10 * near * e;
          y += (dy / dist) * 10 * near * e;
        }
        p.sx = x;
        p.sy = y;

        ctx.beginPath();
        ctx.arc(x, y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(68,216,241,' + a + ')';
        ctx.fill();
      }

      // Links reach further as the swarm orders, so lattice neighbours always connect.
      var reach = 120 + (spacing * 1.15 - 120) * e;
      ctx.lineWidth = 0.6;
      for (i = 0; i < len; i++) {
        for (j = i + 1; j < len; j++) {
          dx = particles[i].sx - particles[j].sx;
          dy = particles[i].sy - particles[j].sy;
          if (dx > reach || dx < -reach || dy > reach || dy < -reach) continue;
          dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < reach) {
            var closeness = 1 - dist / reach;
            var lineAlpha = closeness * 0.12 * free + Math.min(1, closeness * 6) * 0.1 * e;
            ctx.beginPath();
            ctx.moveTo(particles[i].sx, particles[i].sy);
            ctx.lineTo(particles[j].sx, particles[j].sy);
            ctx.strokeStyle = 'rgba(68,216,241,' + lineAlpha + ')';
            ctx.stroke();
          }
        }
      }
    }

    document.addEventListener('mousemove', function (e) {
      mouseX = e.clientX;
      mouseY = e.clientY;
    });

    document.addEventListener('mouseleave', function () {
      mouseX = -9999;
      mouseY = -9999;
    });

    // Click on empty space to add a free node (only while the swarm is still loose).
    document.addEventListener('click', function (e) {
      if (swarm.order > 0.05) return;
      if (e.target.closest('a, button, input')) return;
      var p = spawn(e.clientX, e.clientY, e.clientX, e.clientY);
      particles.push(p);
      swarm.count = particles.length;
    });

    var resizeTimer;
    window.addEventListener('resize', function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () {
        // Phone browser bars resize the viewport on every scroll; a rebuild there
        // would reshuffle the formation, so only rebuild on a real change.
        if (window.innerWidth === w && Math.abs(window.innerHeight - h) < 140) return;
        resize();
        createParticles();
        if (reducedMotion) draw(0);
      }, 200);
    });

    resize();
    createParticles();

    if (reducedMotion) {
      draw(0);
    } else {
      onFrame(draw);
    }
  }

  /* ----------------------------------------------------------
     2. Hero stage: scrolling pulls the swarm into formation
        while the intro lifts away and the thesis resolves.

        0.00-0.06  first screen holds
        0.06-0.26  intro lifts and fades
        0.10-0.74  swarm pulls into formation
        0.22-0.34  thesis block arrives
        0.30-0.74  thesis words light up, in order
        0.74-0.86  follow-up sentence
        0.86-1.00  hold, then the stage unpins
     ---------------------------------------------------------- */
  function initStage() {
    var stage = document.querySelector('.home-stage');
    if (!stage || !scrollMode) return;

    var canvas = document.getElementById('hero-canvas');
    var intro = stage.querySelector('.home-intro');
    var thesis = stage.querySelector('.home-thesis');
    var words = thesis ? thesis.querySelectorAll('.w') : [];
    var follow = thesis ? thesis.querySelector('.home-thesis-follow') : null;
    var hud = stage.querySelector('.home-hud');
    var cue = stage.querySelector('.home-hud-cue');
    var hudNodes = stage.querySelector('.hud-nodes');
    var hudOrder = stage.querySelector('.hud-order');
    var lastDim = -1;
    var lastOrder = -1;
    var lastCount = -1;

    // The swarm's order and the canvas dimming follow the stage even when it's
    // off screen, so a reload halfway down the page still lands in formation.
    onFrame(function () {
      var s = pinProgress(stage);
      swarm.order = smoothstep(range(s.p, 0.10, 0.74));

      // Once the stage has done its work the canvas steps back for the content below.
      var dim = range(-s.rect.top, s.rect.height - s.vh, s.rect.height - s.vh * 0.4);
      var rounded = Math.round(dim * 100);
      if (canvas && rounded !== lastDim) {
        lastDim = rounded;
        canvas.style.opacity = String(1 - 0.6 * dim);
      }

      var pct = Math.round(swarm.order * 100);
      if (hudOrder && pct !== lastOrder) {
        lastOrder = pct;
        hudOrder.textContent = 'Order ' + (pct < 10 ? '00' : pct < 100 ? '0' : '') + pct + '%';
      }
      if (hudNodes && swarm.count !== lastCount) {
        lastCount = swarm.count;
        hudNodes.textContent = 'Nodes ' + swarm.count;
      }
    });

    drive(stage, function (p) {
      var out = smoothstep(range(p, 0.06, 0.26));
      if (intro) {
        intro.style.opacity = String(1 - out);
        intro.style.transform = 'translate3d(0,' + (-out * 10) + 'vh,0)';
        intro.style.visibility = out >= 1 ? 'hidden' : '';
      }
      if (cue) cue.style.opacity = String(1 - range(p, 0, 0.06));
      if (hud) hud.style.opacity = String(1 - range(p, 0.9, 1));

      if (thesis) {
        var arrive = easeOutCubic(range(p, 0.22, 0.34));
        thesis.style.opacity = String(arrive);
        thesis.style.transform = 'translate3d(0,calc(-50% + ' + ((1 - arrive) * 40) + 'px),0)';
        thesis.style.visibility = arrive <= 0 ? 'hidden' : 'visible';

        var lit = range(p, 0.30, 0.74) * words.length;
        for (var i = 0; i < words.length; i++) {
          words[i].style.opacity = String(0.16 + 0.84 * clamp(lit - i, 0, 1));
        }
        if (follow) follow.style.opacity = String(range(p, 0.74, 0.86));
      }
    });
  }

  /* ----------------------------------------------------------
     3. Essay reel: vertical scroll slides the cards sideways.
        The card nearest the focus line is sharp and full size;
        the rest dim and shrink with distance, and each picture
        drifts against its frame as it passes.
     ---------------------------------------------------------- */
  function initReel() {
    var stage = document.querySelector('.home-reel');
    if (!stage || !scrollMode) return;

    var track = stage.querySelector('.reel-track');
    var cards = Array.prototype.slice.call(stage.querySelectorAll('.reel-card'));
    if (!track || !cards.length) return;
    var imgs = cards.map(function (c) { return c.querySelector('.reel-frame img'); });
    var bar = stage.querySelector('.reel-bar > span');
    var now = stage.querySelector('.reel-now');
    var current = -1;
    var pin = stage.querySelector('.home-reel-pin');

    // Keyboard focus on an off-screen card: move the page scroll to that card's
    // place in the reel instead of letting the browser scroll the pinned box sideways.
    track.addEventListener('focusin', function (e) {
      if (!e.target.matches || !e.target.matches(':focus-visible')) return;
      var i = cards.indexOf(e.target.closest('.reel-card'));
      if (i < 0) return;
      if (pin) pin.scrollLeft = 0;
      var rect = stage.getBoundingClientRect();
      var at = 0.04 + 0.92 * (cards.length > 1 ? i / (cards.length - 1) : 0);
      window.scrollTo({ top: window.scrollY + rect.top + at * (rect.height - window.innerHeight), behavior: 'auto' });
    });

    drive(stage, function (p) {
      var vw = window.innerWidth;
      var focus = vw < 769 ? 0.5 : 0.6;
      var k = range(p, 0.04, 0.96);
      // offsetLeft is the untransformed layout position, so it stays stable while the track moves.
      var travel = Math.max(0, track.offsetLeft + track.scrollWidth - vw * 0.96);
      track.style.transform = 'translate3d(' + (-k * travel) + 'px,0,0)';

      // Read every rect, then write every style.
      var rects = cards.map(function (c) { return c.getBoundingClientRect(); });
      var nearest = 0;
      var best = Infinity;
      rects.forEach(function (r, i) {
        var off = (r.left + r.width / 2 - vw * focus) / vw;
        var away = clamp(Math.abs(off) * 1.6, 0, 1);
        cards[i].style.opacity = String(1 - away * 0.6);
        cards[i].style.transform = 'scale(' + (1 - away * 0.06) + ')';
        if (imgs[i]) imgs[i].style.transform = 'translate3d(' + (clamp(off, -1, 1) * -30) + 'px,0,0) scale(1.08)';
        if (Math.abs(off) < best) { best = Math.abs(off); nearest = i; }
      });

      if (bar) bar.style.transform = 'scaleX(' + k + ')';
      if (now && nearest !== current) {
        current = nearest;
        now.textContent = (nearest < 9 ? '0' : '') + (nearest + 1);
      }
    });
  }

  /* ----------------------------------------------------------
     4. Closing wordmark: measured to run edge to edge
     ---------------------------------------------------------- */
  function initWordmark() {
    var el = document.querySelector('.home-wordmark span');
    if (!el) return;
    var parent = el.parentElement;
    var PROBE = 100;

    function fit() {
      el.style.fontSize = PROBE + 'px';
      var cs = getComputedStyle(parent);
      var available = parent.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      var natural = el.offsetWidth;
      if (natural > 0) el.style.fontSize = (PROBE * available / natural) + 'px';
    }

    fit();
    // Re-fit once the web font swaps in; its metrics differ from the fallback's.
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
    if ('ResizeObserver' in window) new ResizeObserver(fit).observe(parent);
    else window.addEventListener('resize', fit);
  }

  /* ----------------------------------------------------------
     Init
     ---------------------------------------------------------- */
  function init() {
    initParticles();
    initStage();
    initReel();
    initWordmark();
    window.__homeReady = true;

    if (subscribers.length) startLoop();
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) stopLoop();
      else if (subscribers.length) startLoop();
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
