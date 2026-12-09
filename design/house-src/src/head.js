// Runs in <head>: marks JavaScript as available and applies the theme from ?t= before the first paint.
(function () {
  var d = document.documentElement;
  d.classList.add('js');
  var THEMES = /*THEMES_JSON*/[];
  var q = new URLSearchParams(location.search);
  if (q.get('bare')) d.classList.add('bare'); // ?bare=1 hides the switcher for screenshots.
  function find(id) {
    for (var i = 0; i < THEMES.length; i++) if (THEMES[i].id === id) return THEMES[i];
    return null;
  }
  function setVars(t) {
    var s = d.style;
    ['ground', 'card', 'ink', 'dim', 'accent', 'rest', 'on'].forEach(function (k) { s.setProperty('--' + k, t[k]); });
    s.setProperty('--title-font', "'" + t.title_font + "'");
    s.setProperty('--title-weight', t.title_weight);
    s.setProperty('--title-stretch', t.title_stretch);
    s.setProperty('--title-case', t.title_case);
    s.setProperty('--label-font', "'" + t.label_font + "'");
    d.setAttribute('data-theme', t.id);
    d.setAttribute('data-family', t.family);
    // No chromatic accent: the pages switch to underlines, ink blocks, and second-color marks.
    d.toggleAttribute('data-mono', t.accent.toLowerCase() === t.ink.toLowerCase());
    var m = document.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute('content', t.ground);
  }
  var t = find(q.get('t')) || find(d.getAttribute('data-theme')) || THEMES[0];
  setVars(t);
  window.HOUSE = { themes: THEMES, find: find, setVars: setVars, current: t.id };
})();
