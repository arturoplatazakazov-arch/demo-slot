// UNIQristmas — the room's living lights, the popups' corner decor and the coin rain.
//
// 1. Popup decor: while a popup plate is on screen (.game-popup.is-in anywhere in #screen),
//    corner pieces creep in: a top piece from the top corners, a bottom piece from the bottom
//    ones. Each plate has its own set, richer the pricier the popup:
//        buy        small fir branch + snowdrift
//        big        fir branch with string lights + snowdrift
//        mega       fir branch with string lights + gifts in the snow, bigger
//        epic       golden fir branch (gold tinsel, star) + gifts and gold in the snow, biggest
//        fs_win / fs_total   candy canes and holly + snowdrift with candy (the free-spins theme)
//    Desktop: both sides, mirrored. Mobile (portrait): one diagonal only — the top piece in the
//    top-left corner, the bottom piece in the bottom-right one.
//    Art: scripts/uniqorn_christmas_decor.py -> img/uniqorn-christmas/decor/ (+ decor.json:
//    each piece's size and its bulbs, which get a twinkling glow).
// 2. Coin rain over the screen (under the plate) for BIG / MEGA / EPIC, heavier each step.
// 3. The garland on the background tree twinkles; the floor lamp glows and stutters.
// Pure DOM / canvas 2D (css/uniqorn-christmas.css "Room lights" / "Popup decor"); slot.js is
// untouched.
(function () {
  const screen = document.getElementById('screen');
  const stage = document.getElementById('stage');
  if (!screen || !stage) return;
  const ROOT = 'img/uniqorn-christmas/decor';
  const isMobile = () => window.matchMedia('(orientation: portrait)').matches;

  // per plate: top / bottom piece, size factor, coin rain (coins per second, 0 = none)
  const SETS = {
    buy: { top: 'branch', bottom: 'snow', k: 0.8, rain: 0 },
    big: { top: 'branch', bottom: 'snow', k: 1.0, rain: 9 },
    mega: { top: 'branch', bottom: 'gifts', k: 1.1, rain: 20 },
    epic: { top: 'goldbranch', bottom: 'treasure', k: 1.22, rain: 38 },
    fs_win: { top: 'candy', bottom: 'candysnow', k: 1.0, rain: 0 },
    fs_total: { top: 'candy', bottom: 'candysnow', k: 1.1, rain: 0 },
  };
  // sparkles on the bottom pieces (fractions of the picture)
  const SPARKS = [[0.09, 0.2], [0.18, 0.33], [0.3, 0.5], [0.44, 0.58], [0.6, 0.7], [0.78, 0.8], [0.22, 0.62]];
  let manifest = { pieces: {} };
  fetch(`${ROOT}/decor.json?v=2`).then((r) => r.json()).then((m) => { manifest = m; }).catch(() => {});
  const piece = (name, fallback) => (manifest.pieces[name] ? name : fallback);

  const decor = document.createElement('div');
  decor.className = 'layer xmas-decor';
  decor.setAttribute('aria-hidden', 'true');
  screen.appendChild(decor);

  function build(name, where, side, set) {
    const info = manifest.pieces[name] || { w: 1, h: 1, bulbs: [] };
    const outer = document.createElement('div');
    outer.className = `xmas-decor__piece is-${where} is-${side}`;
    outer.style.setProperty('--k', set.k);
    const sway = document.createElement('div');
    sway.className = 'xmas-decor__sway';
    const inner = document.createElement('div');
    inner.className = 'xmas-decor__inner';
    sway.appendChild(inner);
    const img = document.createElement('img');
    img.src = `${ROOT}/${name}.png?v=2`;
    img.alt = '';
    inner.appendChild(img);
    (info.bulbs || []).forEach((b, i) => {
      const g = document.createElement('span');
      g.className = 'xmas-bulb';
      g.style.left = `${(b.x / info.w) * 100}%`;
      g.style.top = `${(b.y / info.h) * 100}%`;
      g.style.width = `${((b.r * 4.2) / info.w) * 100}%`;
      g.style.setProperty('--c', b.c);
      g.style.animationDelay = `${-(i * 0.37 + (side === 'r' ? 0.9 : 0)).toFixed(2)}s`;
      g.style.animationDuration = `${(1.6 + (i % 3) * 0.35).toFixed(2)}s`;
      inner.appendChild(g);
    });
    if (where === 'bottom') {
      SPARKS.forEach(([x, y], i) => {
        const s = document.createElement('span');
        s.className = 'xmas-spark';
        s.style.left = `${x * 100}%`;
        s.style.top = `${y * 100}%`;
        s.style.animationDelay = `${-(i * 0.53 + (side === 'r' ? 0.7 : 0)).toFixed(2)}s`;
        inner.appendChild(s);
      });
    }
    outer.appendChild(sway);
    return outer;
  }

  function dress(plate) {
    const set = SETS[plate] || SETS.big;
    const top = piece(set.top, 'branch');
    const bottom = piece(set.bottom, 'snow');
    decor.textContent = '';
    decor.dataset.plate = plate;
    const pieces = isMobile()
      ? [build(bottom, 'bottom', 'r', set), build(top, 'top', 'l', set)]
      : [build(bottom, 'bottom', 'l', set), build(bottom, 'bottom', 'r', set),
        build(top, 'top', 'l', set), build(top, 'top', 'r', set)];
    decor.append(...pieces);
    // the drifts stand on the bottom bar's readout strip (balance / bet), not behind it
    const ro = document.querySelector('.v3-readout');
    const sb = screen.getBoundingClientRect();
    const lift = ro ? Math.max(0, sb.bottom - ro.getBoundingClientRect().top + 4) : 0;
    decor.style.setProperty('--decor-bottom', `${lift}px`);
    void decor.offsetWidth; // commit the off-screen state, so the pieces slide in
    return set;
  }

  // ---- coin rain (canvas 2D, under the plates) ------------------------------------------
  const rain = document.createElement('canvas');
  rain.className = 'layer xmas-rain';
  rain.setAttribute('aria-hidden', 'true');
  screen.appendChild(rain);
  const ctx = rain.getContext('2d');
  const coinImgs = [1, 2, 3, 4, 5, 6, 7].map((i) => {
    const im = new Image();
    im.src = `img/uniqorn-christmas/popups/coin_${i}.png`;
    return im;
  });
  let coins = [];
  let rate = 0;
  let acc = 0;
  let last = 0;
  let raf = 0;
  function spawn(w, h, burst) {
    const s = Math.min(w, h) * (0.06 + Math.random() * 0.05);
    coins.push({
      im: coinImgs[(Math.random() * coinImgs.length) | 0],
      x: Math.random() * w,
      y: burst ? -s - Math.random() * h * 0.5 : -s,
      vx: (Math.random() - 0.5) * w * 0.08,
      vy: h * (0.25 + Math.random() * 0.3),
      s,
      a: Math.random() * Math.PI * 2,
      va: (Math.random() - 0.5) * 5,
      f: Math.random() * Math.PI * 2,
      vf: 4 + Math.random() * 6,
    });
  }
  function tick(t) {
    const dt = Math.min(0.05, (t - (last || t)) / 1000);
    last = t;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = rain.clientWidth, h = rain.clientHeight;
    if (rain.width !== Math.round(w * dpr) || rain.height !== Math.round(h * dpr)) {
      rain.width = Math.round(w * dpr);
      rain.height = Math.round(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    acc += rate * dt;
    while (acc >= 1) { spawn(w, h, false); acc -= 1; }
    const g = h * 1.1;
    coins = coins.filter((c) => c.y < h + c.s * 2);
    for (const c of coins) {
      c.vy += g * dt;
      c.x += c.vx * dt;
      c.y += c.vy * dt;
      c.a += c.va * dt;
      c.f += c.vf * dt;
      if (!c.im.complete || !c.im.naturalWidth) continue;
      const ar = c.im.naturalHeight / c.im.naturalWidth;
      ctx.save();
      ctx.translate(c.x, c.y);
      ctx.rotate(c.a);
      ctx.scale(Math.max(0.15, Math.abs(Math.cos(c.f))), 1); // the flip
      ctx.drawImage(c.im, -c.s / 2, (-c.s * ar) / 2, c.s, c.s * ar);
      ctx.restore();
    }
    if (rate > 0 || coins.length) raf = requestAnimationFrame(tick);
    else { raf = 0; ctx.clearRect(0, 0, w, h); }
  }
  function startRain(perSec) {
    rate = perSec;
    acc = 0;
    if (!perSec) return;
    const w = rain.clientWidth, h = rain.clientHeight;
    for (let i = 0; i < perSec * 0.8; i += 1) spawn(w, h, true); // an opening burst
    if (!raf) { last = 0; raf = requestAnimationFrame(tick); }
  }

  // ---- show / hide with the plate ---------------------------------------------------------
  let shown = '';
  function sync() {
    const node = screen.querySelector('.game-popup.is-in');
    const plate = node ? ((node.className.match(/is-plate-(\w+)/) || [])[1] || 'big') : '';
    if (plate === shown) return;
    shown = plate;
    if (plate) {
      const set = dress(plate);
      decor.classList.add('is-in');
      startRain(set.rain);
    } else {
      decor.classList.remove('is-in');
      rate = 0;
    }
  }
  new MutationObserver(sync).observe(screen, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });

  // ---- room lights: garland bulbs + floor lamp (stage px of each background) ----------------
  const ROOM = {
    desk: {
      bulbs: [[674, 235, '#4fd2ff'], [732, 250, '#ff4a2a'], [611, 294, '#e24af0'], [628, 399, '#ff8a1c'],
        [697, 425, '#ffc21c'], [740, 386, '#ff3a3a'], [759, 444, '#ff3a3a'], [816, 472, '#ffd21c'], [909, 446, '#4cff5a']],
      bulbR: 20,
      shade: [167, 172, 190, 150], // centre x, y, width, height of the lampshade glow
      pool: [150, 680, 360, 90],
    },
    mob: {
      bulbs: [[395, 772, '#4fd2ff'], [435, 782, '#ff4a2a'], [350, 812, '#e24af0'], [362, 887, '#ff8a1c'],
        [412, 905, '#ffc21c'], [441, 877, '#ff3a3a'], [455, 920, '#ff3a3a'], [495, 940, '#ffd21c'], [560, 920, '#4cff5a']],
      bulbR: 18,
      shade: [52, 842, 120, 95],
      pool: [50, 1135, 230, 60],
    },
  };
  const room = {};
  for (const key of Object.keys(ROOM)) {
    const R = ROOM[key];
    const el = document.createElement('div');
    el.className = `obj room-lights is-${key}`;
    el.setAttribute('aria-hidden', 'true');
    R.bulbs.forEach(([x, y, c], i) => {
      const b = document.createElement('span');
      b.className = 'room-bulb';
      Object.assign(b.style, { left: `${x}px`, top: `${y}px`, width: `${R.bulbR * 2}px`, height: `${R.bulbR * 2}px` });
      b.style.setProperty('--c', c);
      b.style.animationDelay = `${-(i * 0.41).toFixed(2)}s`;
      b.style.animationDuration = `${(1.8 + (i % 4) * 0.3).toFixed(2)}s`;
      el.appendChild(b);
    });
    const [sx, sy, sw, sh] = R.shade;
    const shade = document.createElement('span');
    shade.className = 'room-lamp';
    Object.assign(shade.style, { left: `${sx}px`, top: `${sy}px`, width: `${sw * 2.2}px`, height: `${sh * 2.2}px` });
    const [px, py, pw, ph] = R.pool;
    const pool = document.createElement('span');
    pool.className = 'room-lamp-pool';
    Object.assign(pool.style, { left: `${px}px`, top: `${py}px`, width: `${pw}px`, height: `${ph}px` });
    el.append(pool, shade);
    const bg = document.getElementById('bgLayer');
    (bg || stage.firstChild).after(el);
    room[key] = el;
  }
  function syncRoom() {
    const m = isMobile();
    room.desk.style.display = m ? 'none' : '';
    room.mob.style.display = m ? '' : 'none';
  }
  syncRoom();
  window.matchMedia('(orientation: portrait)').addEventListener('change', syncRoom);
})();
