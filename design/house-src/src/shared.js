// Shared page script: theme switcher, full-page menu, top bar state, scroll reveals.
(function () {
  var d = document.documentElement;
  var H = window.HOUSE;

  // ---- Theme switcher ----
  // The choice lives in ?t=<theme id>. Links to the other mockups carry it along.
  function syncTheme(id) {
    document.querySelectorAll('img[data-chart]').forEach(function (img) {
      var src = 'assets/house/chart-' + id + '-' + img.getAttribute('data-chart') + '.webp';
      if (img.getAttribute('src') !== src) img.setAttribute('src', src);
      if (img.parentElement.tagName === 'A') img.parentElement.setAttribute('href', src);
    });
    document.querySelectorAll('a[data-house]').forEach(function (a) {
      var u = new URL(a.getAttribute('href'), location.href);
      u.searchParams.set('t', id);
      a.setAttribute('href', u.pathname.split('/').pop() + u.search + u.hash);
    });
    document.querySelectorAll('.sw button[data-t]').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-t') === id));
    });
    var cur = document.querySelector('.sw .cur');
    var t = H.find(id);
    if (cur && t) {
      cur.querySelector('span:last-child').textContent = 'Theme: ' + t.name;
      var dot = cur.querySelector('.dot');
      dot.style.setProperty('--a', t.accent); dot.style.setProperty('--b', t.rest); dot.style.setProperty('--c', t.ground);
    }
  }
  function choose(id) {
    var t = H.find(id);
    if (!t) return;
    d.classList.add('theming');
    H.setVars(t);
    H.current = id;
    syncTheme(id);
    var u = new URL(location.href);
    u.searchParams.set('t', id);
    history.replaceState(null, '', u);
    clearTimeout(choose.timer);
    choose.timer = setTimeout(function () { d.classList.remove('theming'); }, 600);
  }
  function buildSwitcher() {
    var sw = document.createElement('div');
    sw.className = 'sw';
    sw.setAttribute('role', 'group');
    sw.setAttribute('aria-label', 'Theme');
    var list = document.createElement('div');
    list.className = 'sw-list';
    var lastFamily = null;
    H.themes.forEach(function (t) {
      if (t.family !== lastFamily) {
        if (lastFamily) { var sep = document.createElement('span'); sep.className = 'sep'; list.appendChild(sep); }
        if (t.family === 'riso') { var g = document.createElement('span'); g.className = 'grp'; g.textContent = 'Riso'; list.appendChild(g); }
        lastFamily = t.family;
      }
      var b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('data-t', t.id);
      b.setAttribute('aria-label', 'Theme: ' + t.name);
      b.innerHTML = '<span class="dot" style="--a:' + t.accent + ';--b:' + t.rest + ';--c:' + t.ground + '"></span><span>' + t.name.replace('Riso · ', '') + '</span>';
      b.addEventListener('click', function () { choose(t.id); sw.classList.remove('open'); cur.setAttribute('aria-expanded', 'false'); });
      list.appendChild(b);
    });
    var cur = document.createElement('button');
    cur.type = 'button';
    cur.className = 'cur';
    cur.setAttribute('aria-expanded', 'false');
    cur.innerHTML = '<span class="dot"></span><span></span>';
    cur.addEventListener('click', function () {
      var on = sw.classList.toggle('open');
      cur.setAttribute('aria-expanded', String(on));
    });
    sw.appendChild(list);
    sw.appendChild(cur);
    document.body.appendChild(sw);
  }
  buildSwitcher();
  syncTheme(H.current);

  // ---- Full-page menu (same behavior as web/js/chrome.js) ----
  var menu = document.getElementById('menu');
  var open = document.getElementById('menu-open');
  var close = document.getElementById('menu-close');
  if (menu && open && close) {
    var lastFocus = null;
    menu.hidden = false;
    var setMenu = function (on) {
      menu.classList.toggle('open', on);
      document.body.classList.toggle('menu-open', on);
      open.setAttribute('aria-expanded', String(on));
      if (on) { lastFocus = document.activeElement; close.focus(); }
      else if (lastFocus) { lastFocus.focus(); }
    };
    open.addEventListener('click', function () { setMenu(true); });
    close.addEventListener('click', function () { setMenu(false); });
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false); });
    addEventListener('keydown', function (e) {
      if (!menu.classList.contains('open')) return;
      if (e.key === 'Escape') { setMenu(false); return; }
      if (e.key !== 'Tab') return;
      var items = menu.querySelectorAll('a,button');
      var first = items[0], last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    });
    if (new URLSearchParams(location.search).get('menu')) setMenu(true);
  }

  // ---- Top bar gets a backing once the page scrolls under it ----
  var bar = document.querySelector('.bar');
  if (bar) {
    var onScroll = function () { bar.classList.toggle('scrolled', scrollY > 24); };
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // ---- Scroll reveals ----
  var rv = document.querySelectorAll('.rv');
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.05 });
    rv.forEach(function (el) { io.observe(el); });
  } else {
    rv.forEach(function (el) { el.classList.add('in'); });
  }
})();
