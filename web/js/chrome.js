// Shared chrome for world pages: opens and closes the full-page menu.
// Without JavaScript the menu stays hidden, so pages must also expose plain links (for example in the footer).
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
