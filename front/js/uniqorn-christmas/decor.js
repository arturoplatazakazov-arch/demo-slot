// UNIQristmas — the room's living lights and the popups' corner decor.
//
// 1. Popup decor: while a popup plate is on screen (.game-popup.is-in anywhere in #screen —
//    the win plates, the free-spins plates, the Buy dialog), fir branches with string lights
//    creep in from the top corners and snowdrifts rise from the bottom corners; they slide
//    back out with the plate. Art: scripts/uniqorn_christmas_decor.py -> img/.../decor/.
// 2. The garland on the tree in the background: a soft glow over each bulb, twinkling.
// 3. The floor lamp: a warm glow round the shade and a light pool, flickering now and then.
// Pure DOM/CSS (css/uniqorn-christmas.css, "Room lights" / "Popup decor"); slot.js is untouched.
(function () {
  const screen = document.getElementById('screen');
  const stage = document.getElementById('stage');
  if (!screen || !stage) return;
  const ROOT = 'img/uniqorn-christmas/decor';

  // ---- popup corner decor ---------------------------------------------------------------
  // bulb centres of branch.png (1463x868), from decor/branch_bulbs.json
  const BW = 1463, BH = 868;
  const BULBS = [
    [1273.4, 167.6, 36.5, '#d921f3'], [458.4, 223.6, 35.3, '#f42a1d'], [912.5, 237.7, 36.1, '#0d98f8'],
    [1102.4, 252.2, 38.8, '#f8850f'], [645.9, 286.1, 36.0, '#f8d621'],
  ];
  // sparkles on the snowdrift (fractions of snow.png)
  const SNOW_SPARKS = [[0.09, 0.2], [0.18, 0.33], [0.3, 0.5], [0.44, 0.58], [0.6, 0.7], [0.78, 0.8], [0.22, 0.62]];

  const decor = document.createElement('div');
  decor.className = 'layer xmas-decor';
  decor.setAttribute('aria-hidden', 'true');

  function branch(side) {
    const outer = document.createElement('div');
    outer.className = `xmas-decor__piece is-branch is-${side}`;
    const sway = document.createElement('div');
    sway.className = 'xmas-decor__sway';
    const inner = document.createElement('div');
    inner.className = 'xmas-decor__inner';
    sway.appendChild(inner);
    const img = document.createElement('img');
    img.src = `${ROOT}/branch.png`;
    img.alt = '';
    inner.appendChild(img);
    BULBS.forEach(([x, y, r, c], i) => {
      const g = document.createElement('span');
      g.className = 'xmas-bulb';
      g.style.left = `${(x / BW) * 100}%`;
      g.style.top = `${(y / BH) * 100}%`;
      g.style.width = `${((r * 4.2) / BW) * 100}%`;
      g.style.setProperty('--c', c);
      g.style.animationDelay = `${-(i * 0.37 + (side === 'r' ? 0.9 : 0)).toFixed(2)}s`;
      g.style.animationDuration = `${(1.6 + (i % 3) * 0.35).toFixed(2)}s`;
      inner.appendChild(g);
    });
    outer.appendChild(sway);
    return outer;
  }

  function snow(side) {
    const outer = document.createElement('div');
    outer.className = `xmas-decor__piece is-snow is-${side}`;
    const inner = document.createElement('div');
    inner.className = 'xmas-decor__inner';
    const img = document.createElement('img');
    img.src = `${ROOT}/snow.png`;
    img.alt = '';
    inner.appendChild(img);
    SNOW_SPARKS.forEach(([x, y], i) => {
      const s = document.createElement('span');
      s.className = 'xmas-spark';
      s.style.left = `${x * 100}%`;
      s.style.top = `${y * 100}%`;
      s.style.animationDelay = `${-(i * 0.53 + (side === 'r' ? 0.7 : 0)).toFixed(2)}s`;
      inner.appendChild(s);
    });
    outer.appendChild(inner);
    return outer;
  }

  decor.append(snow('l'), snow('r'), branch('l'), branch('r'));
  screen.appendChild(decor);

  let shown = false;
  function sync() {
    const on = !!screen.querySelector('.game-popup.is-in');
    if (on === shown) return;
    shown = on;
    if (on) {
      // the snowdrifts stand on the bottom bar's readout strip (balance / bet), not behind it
      const ro = document.querySelector('.v3-readout');
      const sb = screen.getBoundingClientRect();
      const lift = ro ? Math.max(0, sb.bottom - ro.getBoundingClientRect().top + 4) : 0;
      decor.style.setProperty('--decor-bottom', `${lift}px`);
    }
    decor.classList.toggle('is-in', on);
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
  const isMobile = () => window.matchMedia('(orientation: portrait)').matches;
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
