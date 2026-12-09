// House world behavior: top bar state, scroll reveals, the contents rail, and the copy-link button.
// The menu is in chrome.js. Pages are complete without this file: house.css hides
// not-yet-revealed blocks only under html.js, which an inline script in <head> sets.
(function () {
  // The top bar gets a backing once the page scrolls under it.
  var bar = document.querySelector('.bar');
  if (bar) {
    var onScroll = function () { bar.classList.toggle('scrolled', scrollY > 24); };
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // Scroll reveals: an element with class "rv" gets "in" when it enters the view.
  // window.houseReveal(root) does the same for markup added later, for example by posts.js.
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window);
  var io = still ? null : new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
    });
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.05 });
  window.houseReveal = function (root) {
    (root || document).querySelectorAll('.rv:not(.in)').forEach(function (el) {
      if (io) io.observe(el); else el.classList.add('in');
    });
  };
  window.houseReveal(document);

  // Contents rail: mark the section in view.
  var links = document.querySelectorAll('.rail a[href^="#"]');
  if (links.length && 'IntersectionObserver' in window) {
    var byId = {};
    links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        links.forEach(function (a) { a.removeAttribute('aria-current'); });
        byId[e.target.id].setAttribute('aria-current', 'true');
      });
    }, { rootMargin: '-30% 0px -60% 0px' });
    Object.keys(byId).forEach(function (id) {
      var s = document.getElementById(id);
      if (s) spy.observe(s);
    });
  }

  // Copy-link buttons: <button data-copy-link>. They start hidden and show only where copying works.
  document.querySelectorAll('[data-copy-link]').forEach(function (b) {
    if (!navigator.clipboard) return;
    var label = b.textContent;
    b.hidden = false;
    b.addEventListener('click', function () {
      navigator.clipboard.writeText(location.href.split(/[?#]/)[0]).then(function () {
        b.textContent = 'Copied';
        setTimeout(function () { b.textContent = label; }, 1600);
      });
    });
  });
})();
