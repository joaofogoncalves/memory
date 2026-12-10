// Shared chrome, on every page: the top bar's colors and the full-page menu.
// Without JavaScript the menu stays hidden, so pages must also expose plain links (for example in the footer).

// Top bar: the band behind it appears once the page scrolls, and its colors follow the
// section under it. A section opts in with data-bar="name". The last such section whose
// top edge has passed the middle of the bar gives the bar its data-over value, and the
// page's CSS maps that value to colors.
(function () {
  var bar = document.querySelector('.tb');
  if (!bar) return;
  var zones = [].slice.call(document.querySelectorAll('[data-bar]'));
  var queued = false;

  function update() {
    queued = false;
    var line = bar.offsetHeight / 2;
    var over = '';
    for (var i = 0; i < zones.length; i++) {
      if (zones[i].getBoundingClientRect().top <= line) over = zones[i].getAttribute('data-bar');
    }
    bar.classList.toggle('scrolled', window.scrollY > 8);
    if (bar.getAttribute('data-over') !== over) bar.setAttribute('data-over', over);
  }
  function queue() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(update);
  }
  addEventListener('scroll', queue, { passive: true });
  addEventListener('resize', queue);
  update();
})();

// Full-page menu: open, close, and keep keyboard focus inside while it is open.
(function () {
  var menu = document.getElementById('menu');
  var open = document.getElementById('menu-open');
  var close = document.getElementById('menu-close');
  if (!menu || !open || !close) return;
  var lastFocus = null;

  menu.hidden = false; // The hidden attribute keeps the menu out of the page until this script runs.

  function setMenu(on) {
    menu.classList.toggle('open', on);
    document.body.classList.toggle('menu-open', on);
    open.setAttribute('aria-expanded', String(on));
    if (on) {
      lastFocus = document.activeElement;
      close.focus();
    } else if (lastFocus) {
      lastFocus.focus();
    }
  }

  open.addEventListener('click', function () { setMenu(true); });
  close.addEventListener('click', function () { setMenu(false); });
  menu.addEventListener('click', function (e) {
    if (e.target.closest('a')) setMenu(false);
  });
  addEventListener('keydown', function (e) {
    if (!menu.classList.contains('open')) return;
    if (e.key === 'Escape') { setMenu(false); return; }
    if (e.key !== 'Tab') return;
    // Keep keyboard focus inside the open menu.
    var items = menu.querySelectorAll('a,button');
    var first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  if (new URLSearchParams(location.search).get('menu')) setMenu(true);
})();
