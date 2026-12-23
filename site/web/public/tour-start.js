/* global window, location, document, matchMedia */
/* MOCK48: before the first paint of the prerendered /tour/, where this visit begins (web/src/tour/choose.ts startOf says
   the same; web/test/mock48-choose.test.ts holds the two equal). The step "בחר סגנון עיצוב" is the page's own first
   picture; a visit that begins elsewhere never sees it. A file of its own: the site's policy allows no inline script. */
(function () {
  var TOUR = 'warm-modern';
  var STYLES = ['warm-modern', 'nordic', 'modern-country', 'boho', 'mediterranean', 'japandi'];
  function get(s, k) {
    try {
      return window[s].getItem(k);
    } catch {
      return null;
    }
  }
  function known(x) {
    return !!x && STYLES.indexOf(x) >= 0;
  }
  function at(x) {
    return x === TOUR ? 'door' : 'style';
  }
  var q = new URLSearchParams(location.search);
  var kept = get('localStorage', 'hd-style');
  var start =
    q.get('skip') === '1' || q.get('fixture') || q.get('room')
      ? known(q.get('style'))
        ? at(q.get('style')) === 'style'
          ? 'style'
          : 'room'
        : 'room'
      : known(q.get('style'))
        ? at(q.get('style'))
        : get('sessionStorage', 'hd-tour-back')
          ? 'room'
          : get('sessionStorage', 'hd-tour-door') === '1'
            ? 'door'
            : known(kept)
              ? at(kept)
              : 'choose';
  if (start !== 'choose') document.documentElement.setAttribute('data-start', start);
  // the logo's intro (design/intro.ts) will play over the step: on a phone its words wait for the mark to leave, from the
  // first paint and not from the moment the page's script is in (main.tsx decides, and takes the attribute away if not)
  else if (!get('sessionStorage', 'hd-intro') && !matchMedia('(prefers-reduced-motion: reduce)').matches)
    document.documentElement.setAttribute('data-intro', '');
})();
