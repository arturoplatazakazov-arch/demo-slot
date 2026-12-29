// Olympus Thunder r4 — the client's UI kit (ui_v3).
//
// Everything is placed in the kit's reference pixels: desktop.png is 1932x940 (1x), mobile_tall.png
// 780x1688 (2x). --u is one reference pixel on this screen. The bars stick to the screen edges,
// the button clusters to the sides / bottom, exactly as in the kit.
// --ui-top / --ui-bottom tell game.js fitStage how much of the screen the UI keeps for itself.
//
// Loaded BEFORE game.js, so its resize handler runs first and fitStage sees fresh values.
(function () {
  const root = document.documentElement;
  const cu = document.getElementById('cu');
  if (!cu) return;

  const portrait = () => window.innerHeight > window.innerWidth;

  function layout() {
    const p = portrait();
    const vw = window.innerWidth, vh = window.innerHeight;
    const u = p ? Math.min(vw / 780, vh / 1688) : Math.min(vw / 1932, vh / 940);
    root.style.setProperty('--u', u + 'px');
    cu.dataset.lay = p ? 'mob' : 'desk';
    // landscape: status 40 + bar 64. portrait: status 40 on top, the button row + bar from y 1400 down
    root.style.setProperty('--ui-top', (40 * u) + 'px');
    root.style.setProperty('--ui-bottom', ((p ? 288 : 64) * u) + 'px');
  }
  layout();
  window.addEventListener('resize', layout);

  // ---- status line: session time
  const t0 = Date.now(), time = document.getElementById('cuTime');
  const pad = (n) => String(n).padStart(2, '0');
  setInterval(() => {
    const s = Math.floor((Date.now() - t0) / 1000);
    time.textContent = s >= 3600 ? `${Math.floor(s / 3600)}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}` : `${pad(Math.floor(s / 60))}:${pad(s % 60)}`;
  }, 1000);

  // ---- sound: the kit has the muted icon; ours shows the speaker with waves when on
  const sndBtn = cu.querySelector('[data-action="sound"]');
  const isMuted = () => { try { return localStorage.getItem('slot.muted') === '1'; } catch (e) { return false; } };
  const paintSound = () => sndBtn.classList.toggle('is-muted', isMuted());
  paintSound();
  sndBtn.addEventListener('click', () => setTimeout(paintSound, 0));
  window.addEventListener('storage', paintSound);

  // ---- win readout (desktop bar): mirrors the win plate on the scene
  const winSrc = document.getElementById('winPlateValue'), win = document.getElementById('cuWin');
  if (winSrc && win) {
    const sync = () => { win.textContent = winSrc.textContent.trim() || '0'; };
    sync();
    new MutationObserver(sync).observe(winSrc, { childList: true, characterData: true, subtree: true });
  }

  // ---- free spins left (desktop: on the Spin button) mirrors the scene counter
  const fsSrc = document.querySelector('.fs-counter__value'), fsLeft = document.getElementById('cuFsLeft');
  if (fsSrc && fsLeft) {
    const syncFs = () => { fsLeft.textContent = fsSrc.textContent.trim() || '0'; };
    syncFs();
    new MutationObserver(syncFs).observe(fsSrc, { childList: true, characterData: true, subtree: true });
  }

  // ---- turbo (game.js reads .is-active on #v3TurboBtn)
  const turbo = document.getElementById('v3TurboBtn');
  turbo.addEventListener('click', () => {
    const on = !turbo.classList.contains('is-active');
    turbo.classList.toggle('is-active', on);
    turbo.setAttribute('aria-pressed', String(on));
  });

  // ---- autoplay: the button opens the count chips, the count sits on SPIN (game.js counts it down)
  const auto = document.getElementById('cuAuto'), chips = document.getElementById('cuChips');
  const spin = cu.querySelector('.v3-spin'), count = document.getElementById('v3SpinCount');
  const setChips = (open) => { chips.hidden = !open; auto.classList.toggle('is-open', open); auto.setAttribute('aria-expanded', String(open)); };
  auto.addEventListener('click', () => {
    // a running autoplay stops on a press
    if (!count.hidden) {
      count.hidden = true; spin.classList.remove('has-count'); auto.classList.remove('is-active');
      chips.querySelectorAll('.v3-chip').forEach((c) => c.classList.remove('is-active'));
      return;
    }
    setChips(chips.hidden);
  });
  chips.querySelectorAll('.v3-chip').forEach((chip) => chip.addEventListener('click', () => {
    chips.querySelectorAll('.v3-chip').forEach((c) => c.classList.toggle('is-active', c === chip));
    count.textContent = chip.dataset.spins;
    count.hidden = false;
    spin.classList.add('has-count');
    auto.classList.add('is-active');
    setChips(false);
  }));
  // game.js hides the count when autoplay runs out
  new MutationObserver(() => { if (count.hidden) auto.classList.remove('is-active'); }).observe(count, { attributes: true, attributeFilter: ['hidden'] });
  document.addEventListener('pointerdown', (e) => { if (!chips.hidden && !chips.contains(e.target) && !auto.contains(e.target)) setChips(false); });

  // ---- spin arrows turn while the round plays (game.js toggles .is-spinning)
  const img = spin.querySelector('.cu-spin__img');
  let stopAt = 0;
  new MutationObserver(() => {
    if (spin.classList.contains('is-spinning')) { spin.classList.add('is-rotating'); clearTimeout(stopAt); }
    else stopAt = setTimeout(() => spin.classList.remove("is-rotating"), 900);
  }).observe(spin, { attributes: true, attributeFilter: ['class'] });
  img.addEventListener('animationiteration', () => { if (!spin.classList.contains('is-spinning')) spin.classList.remove('is-rotating'); });
})();
