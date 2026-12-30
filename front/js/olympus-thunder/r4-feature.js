// Olympus Thunder r4 — feature screens (client round 3, item 1). Takes over UI.popup for:
//   'fs'    {count: 15}            -> 15 FREE SPINS          (game.js enterFreeSpins)
//   'super' {count: 15}            -> SUPER FREE SPINS       (rule text is a draft, the client may still change it)
//   'fs'    {count: '+5', autoMs}  -> +5 FREE SPINS          (retrigger, closes by itself)
//   'total' {amount, sub: '... ×N'} -> BONUS TOTAL: final multiplier in the medallion, the win counting up on the plate
// Everything else (big / mega / epic, jackpots) stays with t2-popups.js. Loaded after it.
// Look: css/olympus-thunder-r4-feature.css.
(function () {
  if (!window.UI) return;
  const prev = UI.popup;
  const RING = 'img/olympus-thunder/r4/feature/medal_ring.webp?v=1';
  new Image().src = RING;

  const root = document.createElement('div');
  root.className = 'fx4'; root.hidden = true;
  const sparks = Array.from({ length: 14 }, (_, i) => `<i style="--a:${Math.round(i * 360 / 14 + (i % 2) * 9)}deg;--d:${(i * 0.17).toFixed(2)}s"></i>`).join('');
  root.innerHTML =
    '<div class="fx4__stack">' +
      '<div class="fx4__rays"></div><div class="fx4__sparks">' + sparks + '</div>' +
      '<div class="fx4__medal"><div class="fx4__disc"></div><img class="fx4__ring" src="' + RING + '" alt="">' +
        '<div class="fx4__in"><div class="fx4__lbl"></div><div class="fx4__num g"></div></div></div>' +
      '<div class="fx4__plate"><div class="fx4__title"></div><div class="fx4__sum"></div></div>' +
      '<div class="fx4__sub"></div>' +
    '</div>' +
    '<div class="fx4__hint"></div>';
  document.body.appendChild(root);
  const $ = (s) => root.querySelector(s);
  const num = $('.fx4__num'), lbl = $('.fx4__lbl'), title = $('.fx4__title'), sum = $('.fx4__sum'), sub = $('.fx4__sub'), hint = $('.fx4__hint');

  const sfx = (n) => { if (window.Sound) try { Sound.playSfx(n); } catch (e) {} };

  function countUp(to, ms) {
    return new Promise((resolve) => {
      const t0 = performance.now(); let skip = false;
      sum._skip = () => { skip = true; };
      const tick = (t) => {
        const k = skip ? 1 : Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3);
        sum.textContent = UI.fmt(to * e);
        if (k < 1) requestAnimationFrame(tick); else { sum._skip = null; resolve(); }
      };
      requestAnimationFrame(tick);
    });
  }

  // kind: fs | super | more | total
  async function show(kind, o) {
    root.dataset.kind = kind;
    lbl.innerHTML = o.label || '';
    num.textContent = o.num;
    num.classList.toggle('is-long', String(o.num).length > 3);
    title.innerHTML = o.title;
    sum.textContent = '';
    sub.textContent = o.sub || '';
    hint.textContent = o.hint || 'TAP TO CONTINUE';
    root.classList.remove('is-in', 'is-out', 'can-close');
    UI.dim(true);
    root.hidden = false;
    void root.offsetWidth; root.classList.add('is-in');
    sfx(o.sound);
    if (window.OTSpine) OTSpine.celebrate(kind === 'total' ? 'total' : 'fs');
    // the plate lands at .45 s; the total starts counting right after it
    const counting = o.amount != null ? new Promise((r) => setTimeout(r, 650)).then(() => countUp(o.amount, 2600)) : new Promise((r) => setTimeout(r, 900));
    await new Promise((resolve) => {
      let ready = false;
      const close = () => {
        if (!ready) { if (sum._skip) sum._skip(); return; }
        root.removeEventListener('click', close); resolve();
      };
      root.addEventListener('click', close);
      counting.then(() => {
        ready = true; root.classList.add('can-close');
        if (o.autoMs) setTimeout(close, o.autoMs);
        else if (!window.__holdPop) setTimeout(close, 6000);   // as before: the screen never blocks autoplay forever
      });
    });
    root.classList.add('is-out');
    await new Promise((r) => setTimeout(r, 450));
    root.hidden = true; root.classList.remove('is-in', 'is-out', 'can-close');
    if (window.OTSpine) OTSpine.celebrate(null);
    UI.dim(false);
    sfx('popupClose');
  }

  UI.popup = function (kind, opts = {}) {
    if (kind === 'fs' || kind === 'super') {
      const n = opts.count != null ? String(opts.count) : '15';
      if (n.startsWith('+')) {
        return show('more', { num: n, title: 'FREE SPINS', sub: 'EXTRA SPINS', autoMs: opts.autoMs || 1600, sound: 'bigWin' });
      }
      if (kind === 'super') {
        return show('super', { num: n, title: '<small>SUPER</small>FREE SPINS', sub: 'AN ORB ON EVERY SPIN', hint: 'TAP TO START', sound: 'epicWin' });
      }
      return show('fs', { num: n, title: 'FREE SPINS', sub: 'TOTAL MULTIPLIER STARTS AT ×1', hint: 'TAP TO START', sound: 'megaWin' });
    }
    if (kind === 'total') {
      const m = /×\s*(\d+)/.exec(opts.sub || '');
      return show('total', { label: 'TOTAL<br>MULTIPLIER', num: '×' + (m ? m[1] : '1'), title: 'BONUS WIN', amount: opts.amount || 0, sound: 'epicWin' });
    }
    return prev.call(UI, kind, opts);
  };
})();
