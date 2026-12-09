/* ============================================================
   Posts list (house world): search, tag and year filters, "Older posts".

   The page ships the newest posts as static rows (build.house_post_rows()).
   This script loads posts.json and renders the same row markup for every post,
   so the filters work across all of them. Keep row() in step with the Python.
   The filters live in the URL: ?year=2025&tag=ai,agents&q=text
   ============================================================ */

(function () {
  'use strict';

  var list = document.getElementById('plist');
  if (!list || !list.dataset.src) return;

  var PAGE = parseInt(list.dataset.page, 10) || 20;
  var ROOT = list.dataset.root || '';
  var MONTHS = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
    'September', 'October', 'November', 'December'];
  var input = document.getElementById('q');
  var form = input ? input.form : null;
  var chips = [].slice.call(document.querySelectorAll('.chip[data-tag]'));
  var years = [].slice.call(document.querySelectorAll('.years a[data-year]'));
  var status = document.getElementById('status');
  var none = document.getElementById('none');
  var shownLabel = document.getElementById('shown');
  var more = document.getElementById('more');

  var all = [];
  var matches = [];
  var shown = list.querySelectorAll('.post').length;
  var year = '';
  var tags = [];
  var query = '';

  function esc(text) {
    return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
  }

  function filtering() { return Boolean(year || tags.length || query); }

  function readUrl() {
    var params = new URLSearchParams(location.search);
    year = params.get('year') || '';
    tags = (params.get('tag') || '').split(',').map(function (t) { return t.trim().toLowerCase(); })
      .filter(Boolean);
    query = params.get('q') || '';
    if (input) input.value = query;
  }

  function writeUrl() {
    var params = new URLSearchParams();
    if (year) params.set('year', year);
    if (tags.length) params.set('tag', tags.join(','));
    if (query) params.set('q', query);
    var qs = params.toString();
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : ''));
  }

  function syncControls() {
    chips.forEach(function (c) {
      c.setAttribute('aria-pressed', String(tags.indexOf(c.dataset.tag) !== -1));
    });
    years.forEach(function (a) {
      if (a.dataset.year === year) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
  }

  function filter() {
    var q = query.toLowerCase();
    matches = all.filter(function (p) {
      if (year && p.year !== year) return false;
      var postTags = (p.tags || []).map(function (t) { return String(t).toLowerCase(); });
      for (var i = 0; i < tags.length; i++) {
        if (postTags.indexOf(tags[i]) === -1) return false;
      }
      if (q) {
        var text = [p.headline, p.title, p.lede, p.preview, postTags.join(' '),
          p.essay ? p.essay.title : ''].join(' ').toLowerCase();
        if (text.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  // One row. The markup matches build.house_post_rows().
  function row(p, lead, animate) {
    var base = ROOT + p.url.replace(/^\//, '');
    var d = p.date.split('-');
    // The lead row shows its image near its own shape. Other rows crop to one shape.
    var shape = lead && p.thumb_ar
      ? ' style="--ar:' + Math.min(Math.max(p.thumb_ar, 1.2), 2.8) + '"' : '';
    var thumb = p.thumb
      ? '<div class="th"' + shape + '><img src="' + base + 'media/' + esc(p.thumb) + '" alt="" loading="lazy" decoding="async"></div>'
      : '';
    var tagItems = (p.tags || []).slice(0, 5).map(function (t) {
      return '<li class="tag">' + esc(t) + '</li>';
    }).join('');
    var tagList = tagItems ? '<ul class="tags" aria-label="Tags">' + tagItems + '</ul>' : '';
    var lede = p.lede !== undefined ? p.lede : p.preview;
    var from = p.essay
      ? '<p class="from"><i class="wmark" style="--wg:' + esc(p.essay.wg) + ';--wa:' + esc(p.essay.wa) +
        '" aria-hidden="true"></i><span>From the essay <em>' + esc(p.essay.title) + '</em></span></p>'
      : '';
    var headline = p.headline || p.title;
    var cls = 'post' + (lead ? ' lead' : '') + (thumb ? '' : ' bare') +
      (headline.length > 150 ? ' long' : '') + (animate ? ' rv' : ' rv in');
    return '<li class="' + cls + '"><a class="card" href="' + base + '">' +
      '<div class="dt"><b class="ht">' + d[2] + '</b><span class="lbl">' +
      MONTHS[parseInt(d[1], 10)].slice(0, 3) + ' ' + d[0] + '</span></div>' +
      '<div class="bd">' + (lead ? '<p class="lbl new"><b>Latest</b></p>' : '') +
      '<h3 class="ti hn"><span>' + esc(headline) + '</span></h3>' +
      (lede ? '<p class="pv">' + esc(lede) + '</p>' : '') + from +
      '<div class="mt">' + tagList + '<span class="lbl">' + esc(p.reading_time || '') +
      (p.video ? ' · Video' : '') + '</span></div></div>' +
      thumb + '<span class="go" aria-hidden="true">→</span></a></li>';
  }

  // Rows from..to of the current matches, with a heading before each new month.
  function rows(from, to, animate) {
    var counts = {};
    matches.forEach(function (p) {
      var key = p.date.slice(0, 7);
      counts[key] = (counts[key] || 0) + 1;
    });
    var html = '';
    var last = from > 0 ? matches[from - 1].date.slice(0, 7) : '';
    for (var i = from; i < to; i++) {
      var p = matches[i];
      var key = p.date.slice(0, 7);
      if (key !== last) {
        last = key;
        html += '<li class="mon"><h2 class="lbl"><b>' + MONTHS[parseInt(key.slice(5), 10)] + ' ' +
          key.slice(0, 4) + '</b></h2><span class="lbl">' + counts[key] +
          (counts[key] === 1 ? ' post' : ' posts') + '</span></li>';
      }
      html += row(p, i === 0 && !filtering(), animate);
    }
    return html;
  }

  function updateLabels() {
    var total = matches.length;
    if (shownLabel) {
      shownLabel.innerHTML = 'Showing <b class="plain">' + Math.min(shown, total) + '</b> of ' + total;
      shownLabel.hidden = total === 0;
    }
    if (more) more.hidden = shown >= total;
    if (none) none.hidden = total > 0;
    if (!status) return;
    if (!filtering()) { status.hidden = true; status.textContent = ''; return; }
    var parts = [];
    if (year) parts.push('from ' + esc(year));
    if (tags.length) parts.push('tagged ' + tags.map(esc).join(' + '));
    if (query) parts.push('with “' + esc(query) + '”');
    status.innerHTML = '<span><b class="plain">' + total + '</b> ' + (total === 1 ? 'post' : 'posts') +
      ' ' + parts.join(', ') + '</span><button type="button" class="chip" id="clear">Clear filters</button>';
    status.hidden = false;
  }

  function render() {
    shown = Math.min(PAGE, matches.length);
    list.innerHTML = rows(0, shown, false);
    updateLabels();
  }

  function apply() {
    filter();
    writeUrl();
    syncControls();
    render();
  }

  function bind() {
    if (form) form.addEventListener('submit', function (e) { e.preventDefault(); });
    if (input) {
      var timer;
      input.addEventListener('input', function () {
        clearTimeout(timer);
        timer = setTimeout(function () { query = input.value.trim(); apply(); }, 250);
      });
    }
    chips.forEach(function (c) {
      c.addEventListener('click', function () {
        var at = tags.indexOf(c.dataset.tag);
        if (at === -1) tags.push(c.dataset.tag); else tags.splice(at, 1);
        apply();
      });
    });
    // Year links go to static year pages. Here they filter in place instead.
    years.forEach(function (a) {
      a.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        year = a.dataset.year;
        apply();
      });
    });
    if (status) {
      status.addEventListener('click', function (e) {
        if (!e.target.closest('#clear')) return;
        year = ''; tags = []; query = '';
        if (input) { input.value = ''; input.focus(); }
        apply();
      });
    }
    if (more) {
      more.addEventListener('click', function () {
        var to = Math.min(shown + PAGE, matches.length);
        list.insertAdjacentHTML('beforeend', rows(shown, to, true));
        var first = list.querySelectorAll('.post')[shown];
        shown = to;
        updateLabels();
        if (window.houseReveal) window.houseReveal(list);
        // Keep keyboard users in place: move focus to the first new post.
        if (first) first.querySelector('a').focus({ preventScroll: true });
      });
    }
  }

  fetch(list.dataset.src)
    .then(function (resp) {
      if (!resp.ok) throw new Error('posts.json: ' + resp.status);
      return resp.json();
    })
    .then(function (data) {
      all = data;
      readUrl();
      bind();
      filter();
      syncControls();
      // Without filters the static rows already show the first page, so they stay.
      if (filtering()) render(); else updateLabels();
    })
    .catch(function (err) {
      // The static rows and the year pages still work.
      console.warn('Posts filters are off:', err);
    });
})();


/* ============================================================
   Legacy pages (the ones that still load style.css): scroll reveal,
   scroll-to-top, nav shadow, mobile menu, code copy buttons.
   Does nothing on house-world pages.
   ============================================================ */

(function () {
  'use strict';

  // House-world pages have their own behavior in house.js.
  if (document.documentElement.classList.contains('house')) return;

  // --- Intersection Observer for scroll reveal ---
  const revealObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        revealObserver.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });

  // Observe all existing .reveal elements and cards/sections
  function initReveal() {
    // Add .reveal class to cards, featured cards, timeline nodes, etc.
    const selectors = [
      '.card',
      '.list-card',
      '.about-teaser',
      '.section',
      '.timeline-node',
      '.skill-row',
      '.speaking-cta',
      '.about-intro-row',
    ];
    document.querySelectorAll(selectors.join(',')).forEach(el => {
      if (!el.classList.contains('reveal')) {
        el.classList.add('reveal');
      }
    });

    document.querySelectorAll('.reveal').forEach(el => {
      revealObserver.observe(el);
    });
  }

  // Expose for dynamically added elements (posts.js archive rows)
  window.observeNewElements = function (container) {
    container.querySelectorAll('.reveal:not(.visible)').forEach(el => {
      revealObserver.observe(el);
    });
  };

  // --- Nav shadow on scroll ---
  const nav = document.querySelector('.nav');
  let lastScrollY = 0;

  function updateNav() {
    const y = window.scrollY;
    if (nav) {
      nav.classList.toggle('scrolled', y > 20);
    }
    lastScrollY = y;
  }

  // --- Reading progress bar ---
  const progressBar = document.getElementById('reading-progress');

  function updateProgress() {
    if (!progressBar) return;
    const scrollable = document.documentElement.scrollHeight - window.innerHeight;
    const pct = scrollable > 0 ? (window.scrollY / scrollable) * 100 : 0;
    progressBar.style.width = pct + '%';
  }

  // --- Scroll to top button ---
  const scrollTopBtn = document.getElementById('scroll-top');

  function updateScrollTop() {
    if (scrollTopBtn) {
      scrollTopBtn.classList.toggle('visible', window.scrollY > 400);
    }
  }

  if (scrollTopBtn) {
    scrollTopBtn.addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  // --- Scroll handler (throttled via rAF) ---
  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) {
      requestAnimationFrame(() => {
        updateNav();
        updateScrollTop();
        updateProgress();
        ticking = false;
      });
      ticking = true;
    }
  }, { passive: true });

  // --- Mobile nav: burger toggle (pushes content down, no overlay) ---
  function initNav() {
    const toggle = document.querySelector('.nav-toggle');
    const menu = document.querySelector('.nav-links');
    if (!toggle || !menu) return;

    const root = document.documentElement;

    const open = () => {
      menu.classList.add('open');
      document.body.classList.add('menu-open');
      // Measure the menu's natural height (with its open padding applied)
      // and drive both the dropdown reveal and the content push-down.
      root.style.setProperty('--menu-h', menu.scrollHeight + 'px');
      toggle.setAttribute('aria-expanded', 'true');
    };

    const close = () => {
      menu.classList.remove('open');
      document.body.classList.remove('menu-open');
      root.style.setProperty('--menu-h', '0px');
      toggle.setAttribute('aria-expanded', 'false');
    };

    toggle.addEventListener('click', (e) => {
      e.stopPropagation();
      menu.classList.contains('open') ? close() : open();
    });

    // Close when a link is tapped
    menu.querySelectorAll('a').forEach(a => a.addEventListener('click', close));

    // Close on outside click
    document.addEventListener('click', (e) => {
      if (menu.classList.contains('open') &&
          !menu.contains(e.target) && !toggle.contains(e.target)) {
        close();
      }
    });

    // Close on Escape
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') close();
    });

    // Close (and reset) when leaving the mobile breakpoint
    window.addEventListener('resize', () => {
      if (window.innerWidth > 768 && menu.classList.contains('open')) close();
    }, { passive: true });
  }

  // --- Code block copy buttons ---
  function initCodeCopy() {
    document.querySelectorAll('.post-content pre, .article-content pre').forEach(pre => {
      if (pre.parentElement.classList.contains('code-block-wrapper')) return;
      const wrapper = document.createElement('div');
      wrapper.className = 'code-block-wrapper';
      pre.parentNode.insertBefore(wrapper, pre);
      wrapper.appendChild(pre);

      const btn = document.createElement('button');
      btn.className = 'code-copy-btn';
      btn.textContent = 'Copy';
      btn.addEventListener('click', () => {
        const code = pre.querySelector('code') || pre;
        navigator.clipboard.writeText(code.textContent).then(() => {
          btn.textContent = 'Copied!';
          setTimeout(() => { btn.textContent = 'Copy'; }, 2000);
        });
      });
      wrapper.appendChild(btn);
    });
  }

  // --- Init ---
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      initReveal();
      initCodeCopy();
      initNav();
      updateNav();
      updateScrollTop();
      updateProgress();
    });
  } else {
    initReveal();
    initCodeCopy();
    initNav();
    updateNav();
    updateScrollTop();
    updateProgress();
  }
})();
