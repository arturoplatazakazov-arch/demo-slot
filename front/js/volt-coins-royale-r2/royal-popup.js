// Royal Coins (2026-12-17): попапы без арта Volt — курсивный заголовок
// (Playball, золото), под ним плашка с суммой (v3/jpd_pop.png, генератор
// scripts/volt_coins_royale_jp_desk.py, тир pop). Иерархия выигрыша — только
// количеством фишек в денежном дожде: Big < Total < Mega < Epic < Grand < Max.
//
// Дождь — свой 2D-канвас (без Spine): часть фишек вылетает фонтаном из-за
// плашки, остальные сыплются сверху. Задний слой (#rpRainBack) под попапом,
// мельче и темнее; передний (#rpRainTop) — над ним.
(function () {
  const ROOT = 'img/volt-coins-royale-r2';
  const RAIN_COUNT = {
    big_win: 16, total_win: 34, mega_win: 46, epic_win: 80, jp_grand: 130, max_win: 190, hold_and_win: 0, buy_bonus: 0,
  };
  const TITLES = {
    big_win: ['Big Win'], mega_win: ['Mega Win'], epic_win: ['Epic Win'],
    total_win: ['Total Win', 'HOLD & WIN'], jp_grand: ['Grand', 'JACKPOT'], max_win: ['Max Win'],
    hold_and_win: ['Hold & Win'],
  };

  // фишка заранее в 6 яркостях на слой: filter на каждую фишку в кадре — дорого
  const LV = 6;
  const tints = [[], []];
  const chip = new Image();
  chip.onload = () => {
    for (let d = 0; d < 2; d++) {
      for (let i = 0; i < LV; i++) {
        const sx = i / (LV - 1);
        const c = document.createElement('canvas');
        c.width = chip.width; c.height = chip.height;
        const x = c.getContext('2d');
        x.filter = d ? `brightness(${(0.6 + 0.5 * sx).toFixed(2)})` : `brightness(${(0.45 + 0.3 * sx).toFixed(2)}) blur(1.5px)`;
        x.drawImage(chip, 0, 0);
        tints[d].push(c);
      }
    }
  };
  chip.src = `${ROOT}/popups/rain_chip.png?v=1`;
  new Image().src = `${ROOT}/v3/jpd_pop.png?v=1`;

  function titleSize(t) {
    // одна строка на всю ширину: длинные заголовки мельче
    return Math.min(19, 150 / Math.max(6, t.length)).toFixed(2);
  }

  function node(key, text, { cls = '', caption = false } = {}) {
    const [title, sub] = TITLES[key] || [key];
    const root = document.createElement('div');
    root.className = `game-popup rp ${cls}`.trim();
    root.dataset.rp = key;
    root.style.setProperty('--rp-title', `${titleSize(title)}cqw`);
    root.innerHTML = `
      <div class="rp__halo"></div>
      ${sub ? '<div class="rp__sub"></div>' : ''}
      <div class="rp__title"><span></span></div>
      <div class="rp__plate${caption ? ' is-caption' : ''}"><span class="game-popup__value"></span></div>`;
    if (sub) root.querySelector('.rp__sub').textContent = sub;
    const t = root.querySelector('.rp__title span');
    t.textContent = title;
    t.dataset.text = title;
    root.querySelector('.game-popup__value').textContent = text;
    root._rpKey = key;
    return root;
  }

  // --- дождь -------------------------------------------------------------------

  function layer(id, z) {
    let c = document.getElementById(id);
    if (!c) {
      c = document.createElement('canvas');
      c.id = id;
      c.className = 'layer rp-rain';
      document.getElementById('screen').appendChild(c);
    }
    c.style.zIndex = String(z);
    const r = c.getBoundingClientRect();
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    c.width = Math.round(r.width * dpr);
    c.height = Math.round(r.height * dpr);
    return c;
  }

  let rains = [];

  function rain(popupNode, count) {
    if (!count) return null;
    const z = parseInt(getComputedStyle(popupNode).zIndex, 10) || 30;
    const back = layer('rpRainBack', z - 1);
    const front = layer('rpRainTop', z + 1);
    const W = front.width;
    const H = front.height;
    const sr = front.getBoundingClientRect();
    const pr = popupNode.getBoundingClientRect();
    const k = W / sr.width;
    const ox = (pr.left + pr.width / 2 - sr.left) * k;
    const oy = (pr.top + pr.height * 0.62 - sr.top) * k;
    const base = Math.min(W, H) * 0.085;
    const g = H * 1.9;                                // px/s²
    const coins = [];
    // count = фишек за первые 2 с (фонтан + дождь); дальше дождь идёт с той же
    // плотностью, пока попап на экране — тир читается по густоте
    const burst = Math.round(count * 0.4);
    const rate = (count - burst) / 2;                 // фишек/с сверху
    function spawn(isBurst, t0) {
      const depth = Math.random() < 0.38 ? 0 : 1;     // 0 = за попапом
      const s = base * (depth ? 0.75 + Math.random() * 0.45 : 0.45 + Math.random() * 0.3);
      const c = {
        depth, s, t0,
        spin: (2 + Math.random() * 4) * (Math.random() < 0.5 ? -1 : 1),
        ph: Math.random() * Math.PI * 2,
        rot: (Math.random() - 0.5) * 0.8,
        vr: (Math.random() - 0.5) * 2,
      };
      if (isBurst) {
        const a = -Math.PI / 2 + (Math.random() - 0.5) * 2.2;
        const v = H * (0.9 + Math.random() * 0.75);
        Object.assign(c, { x: ox + (Math.random() - 0.5) * pr.width * k * 0.5, y: oy, vx: Math.cos(a) * v * 0.75, vy: Math.sin(a) * v });
      } else {
        Object.assign(c, { x: Math.random() * W, y: -s, vx: (Math.random() - 0.5) * W * 0.08, vy: H * (0.15 + Math.random() * 0.35) });
      }
      coins.push(c);
    }
    for (let i = 0; i < burst; i++) spawn(true, Math.random() * 0.35);
    let owed = 0;
    const ctxs = [back.getContext('2d'), front.getContext('2d')];
    const state = { alpha: 1, fading: 0, dead: false };
    let tPrev = performance.now();
    const t0 = tPrev;
    function frame(now) {
      if (state.dead) return;
      const dt = Math.min(0.05, (now - tPrev) / 1000);
      tPrev = now;
      const t = (now - t0) / 1000;
      if (!state.fading && !popupNode.isConnected) state.fading = 0.3;   // попап убрали без hide()
      if (state.fading) state.alpha = Math.max(0, state.alpha - dt / state.fading);
      else if (t > 0.25) {
        owed += rate * dt;
        for (; owed >= 1; owed -= 1) spawn(false, t);
      }
      for (const cx of ctxs) cx.clearRect(0, 0, W, H);
      let alive = 0;
      for (const c of coins) {
        if (t < c.t0) { alive++; continue; }
        c.vy += g * dt * (c.depth ? 1 : 0.8);
        c.vx *= 1 - 0.4 * dt;
        c.x += c.vx * dt;
        c.y += c.vy * dt;
        c.ph += c.spin * dt;
        c.rot += c.vr * dt;
        if (c.y - c.s > H) { c.gone = true; continue; }
        alive++;
        const cx = ctxs[c.depth];
        const flip = Math.cos(c.ph);
        const sx = Math.max(0.08, Math.abs(flip));
        cx.save();
        cx.globalAlpha = state.alpha * (c.depth ? 1 : 0.8);
        cx.translate(c.x, c.y);
        cx.rotate(c.rot);
        cx.scale(sx, 1);
        // на ребре фишка темнее — читается поворот
        const img = tints[c.depth][Math.round(sx * (LV - 1))] || chip;
        cx.drawImage(img, -c.s / 2, -c.s / 2, c.s, c.s);
        cx.restore();
      }
      if (coins.length > 60) for (let i = coins.length - 1; i >= 0; i--) if (coins[i].gone) coins.splice(i, 1);
      if ((!alive && state.fading) || state.alpha <= 0) { stop(); return; }
      requestAnimationFrame(frame);
    }
    function stop() {
      state.dead = true;
      for (const cx of ctxs) cx.clearRect(0, 0, W, H);
      rains = rains.filter((r) => r !== handle);
    }
    const handle = {
      hide(ms = 400) { state.fading = ms / 1000; },
      stop,
    };
    rains.forEach((r) => r.stop());
    rains.push(handle);
    requestAnimationFrame(frame);
    return handle;
  }

  // Попап на экране: дождь по ключу; handle.hide() — на выходе.
  function show(popupNode) {
    const n = RAIN_COUNT[popupNode._rpKey] || 0;
    return rain(popupNode, n);
  }

  window.RoyalPop = { node, show, rain, RAIN_COUNT };
})();
