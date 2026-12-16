// Olympus Thunder · round 3 — jackpot wheel with 8 sectors (3 Mini, 2 Minor, 2 Major, 1 Grand), client 2026-12.
// The server still answers with { tier, sector (0..11 of its 12-sector table), amount }: the tier decides the prize,
// the front lands on one of THIS wheel's sectors of that tier. Layers (img/olympus-thunder/r3/wheel/, drawn by
// scripts/olympus_r3_wheel.py): disc (spins) / rim (frame, static) / hub / pointer — the Savannah Kings layer set.
(function () {
  if (!window.UI) return;
  const SECTORS = ['grand', 'mini', 'minor', 'mini', 'major', 'mini', 'minor', 'major'];
  const STEP = 360 / SECTORS.length;
  const LABEL = { mini: 'MINI', minor: 'MINOR', major: 'MAJOR', grand: 'GRAND' };
  const $ = (id) => document.getElementById(id);
  let angle = 0;

  UI.buildWheel = function (_serverSectors, prizes) {
    const box = $('wheelLabels'); box.innerHTML = '';
    SECTORS.forEach((tier, i) => {
      const a = STEP * i, rad = a * Math.PI / 180, r = 24;   // wheel v2: sectors span 21%..69% of the radius
      const d = document.createElement('div');
      d.className = 'wheel__label'; d.dataset.index = i; d.dataset.tier = tier;
      d.style.left = `${50 + r * Math.sin(rad)}%`; d.style.top = `${50 - r * Math.cos(rad)}%`;
      const s = document.createElement('span');
      s.innerHTML = `<b>${LABEL[tier]}</b><i>${prizes && prizes[tier] != null ? prizes[tier] + '×' : ''}</i>`;
      s.style.transform = `translate(-50%, -50%) rotate(${a}deg)`;   // text across the sector, its bottom towards the hub
      d.appendChild(s); box.appendChild(d);
    });
  };

  UI.wheel = async function ({ tier, amount }) {
    const scene = $('wheelScene');
    UI.dim(true); scene.hidden = false;
    $('wheelLabels').querySelectorAll('.wheel__label').forEach((l) => l.classList.remove('is-win'));
    if (window.Sound) Sound.playSfx('popupOpen');
    await Board.wait(700);
    const idx = SECTORS.map((t, i) => (t === tier ? i : -1)).filter((i) => i >= 0);
    const sector = idx[Math.floor(Math.random() * idx.length)] ?? 0;
    const centre = STEP * sector, jitter = (Math.random() - 0.5) * STEP * 0.5;
    const target = Math.ceil(angle / 360) * 360 + 360 * 6 + (360 - centre) + jitter;
    const disc = $('wheelDisc');
    disc.style.transition = 'transform 5.2s cubic-bezier(.12,.6,.12,1)';
    disc.style.transform = `rotate(${target}deg)`; angle = target;
    let ticks = 0;
    const tick = setInterval(() => { if (window.Sound && ticks++ < 40) Sound.playSfx('click', { rate: 1.4, gain: 0.5 }); }, 120);
    await new Promise((r) => setTimeout(r, 5300)); clearInterval(tick);
    $('wheelLabels').querySelector(`[data-index="${sector}"]`)?.classList.add('is-win');
    if (window.Sound) Sound.thunder(tier === 'grand' ? 100 : tier === 'major' ? 50 : 10);
    if (window.OTSpine) OTSpine.strike();
    const jp = document.querySelector(`.jp[data-tier="${tier}"]`); jp?.classList.add('is-hit');
    await new Promise((r) => setTimeout(r, 1300));
    scene.hidden = true; UI.dim(false);
    await UI.popup('jackpot', { amount, sub: `${LABEL[tier]} JACKPOT` });
    jp?.classList.remove('is-hit');
  };
})();
