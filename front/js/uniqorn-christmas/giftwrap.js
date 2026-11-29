// UNIQristmas — the base <-> bonus screen change as a gift being wrapped and unwrapped.
//
//   UXFX.giftWrap(swap) -> Promise   wraps the screen, runs `swap()` (may be async) while it is
//                                    fully covered, then tears the paper open on the new screen
//
// Wrap (~1.2 s): two sheets of wrapping paper slide in from the sides and meet in the middle
// (their inner edges torn, interlocking), a gold ribbon drops down the seam, another runs
// across, the bow pops on the crossing with a burst of sparkles.
// Unwrap (~1 s): the bow is yanked off upwards, the ribbons snap away, the two sheets tear
// apart to the sides.
// Art: scripts/uniqorn_christmas_giftwrap.py -> img/uniqorn-christmas/gift/. Pure DOM + Web
// Animations (css/uniqorn-christmas.css "Gift wrap").
(function () {
  const screen = document.getElementById('screen');
  if (!screen) return;
  const ROOT = 'img/uniqorn-christmas/gift';
  for (const f of ['paper.jpg', 'ribbon.png', 'ribbon_v.png', 'bow.png']) {
    const im = new Image();
    im.src = `${ROOT}/${f}?v=1`;
  }
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const sfx = (name) => { try { if (window.Sound) Sound.playSfx(name); } catch (e) { /* no sound */ } };

  // a torn vertical edge: x (in % of the sheet) for y going 0..100
  function tornEdge(seed, base, amp) {
    let s = seed;
    const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
    const pts = [];
    for (let y = 0; y <= 100; y += 2.5) pts.push([base + (rnd() - 0.5) * amp * 2, y]);
    return pts;
  }

  function sheet(side, edge) {
    const el = document.createElement('div');
    el.className = `gift-wrap__sheet is-${side}`;
    // the sheet is 56% wide; its inner edge is torn around the screen's centre line
    const poly = side === 'l'
      ? [[0, 0], ...edge.map(([x, y]) => [x, y]), [0, 100]]
      : [[100, 0], ...edge.map(([x, y]) => [x, y]), [100, 100]];
    el.style.clipPath = `polygon(${poly.map(([x, y]) => `${x.toFixed(2)}% ${y}%`).join(',')})`;
    const paper = document.createElement('div');
    paper.className = 'gift-wrap__paper';
    el.appendChild(paper);
    return el;
  }

  function sparkles(root, n) {
    for (let i = 0; i < n; i += 1) {
      const s = document.createElement('span');
      s.className = 'gift-wrap__spark';
      const a = (i / n) * Math.PI * 2 + Math.random() * 0.5;
      const d = 18 + Math.random() * 22; // vmin
      root.appendChild(s);
      s.animate([
        { transform: 'translate(-50%, -50%) scale(0.2)', opacity: 0 },
        { transform: 'translate(-50%, -50%) scale(1)', opacity: 1, offset: 0.2 },
        { transform: `translate(calc(-50% + ${Math.cos(a) * d}vmin), calc(-50% + ${Math.sin(a) * d}vmin)) scale(0.3)`, opacity: 0 },
      ], { duration: 650 + Math.random() * 300, easing: 'cubic-bezier(.2,.7,.3,1)', fill: 'forwards' });
    }
  }

  async function giftWrap(swap) {
    const root = document.createElement('div');
    root.className = 'gift-wrap';
    root.setAttribute('aria-hidden', 'true');
    // the two torn edges interlock: the left sheet's edge lies over the right one's
    const seed = (Math.random() * 1e6) | 1;
    const l = sheet('l', tornEdge(seed, 96, 3.2).map(([x, y]) => [x, y]));
    const r = sheet('r', tornEdge(seed + 7, 4, 3.2).map(([x, y]) => [x, y]));
    const rv = document.createElement('div');
    rv.className = 'gift-wrap__ribbon is-v';
    const rh = document.createElement('div');
    rh.className = 'gift-wrap__ribbon is-h';
    const bowWrap = document.createElement('div');
    bowWrap.className = 'gift-wrap__bow';
    const bow = document.createElement('img');
    bow.src = `${ROOT}/bow.png?v=1`;
    bow.alt = '';
    bowWrap.appendChild(bow);
    root.append(r, l, rh, rv, bowWrap);
    screen.appendChild(root);

    const fill = 'forwards';
    try {
      // ---- wrap ----
      sfx('cascadeDrop');
      const inL = l.animate([{ transform: 'translateX(-102%)' }, { transform: 'translateX(1.5%)', offset: 0.8 }, { transform: 'translateX(0)' }],
        { duration: 560, easing: 'cubic-bezier(.3,.8,.35,1)', fill });
      r.animate([{ transform: 'translateX(102%)' }, { transform: 'translateX(-1.5%)', offset: 0.8 }, { transform: 'translateX(0)' }],
        { duration: 560, easing: 'cubic-bezier(.3,.8,.35,1)', fill });
      await inL.finished;
      root.animate([{ transform: 'scale(1.012)' }, { transform: 'scale(1)' }], { duration: 220, easing: 'ease-out' });
      rv.animate([{ transform: 'translate(-50%, -100%)' }, { transform: 'translate(-50%, 0)' }],
        { duration: 300, easing: 'cubic-bezier(.25,.9,.3,1)', fill });
      await wait(120);
      const inH = rh.animate([{ transform: 'translateY(-50%) scaleX(0)' }, { transform: 'translateY(-50%) scaleX(1)' }],
        { duration: 300, easing: 'cubic-bezier(.25,.9,.3,1)', fill });
      await inH.finished;
      sfx('popupOpen');
      bowWrap.animate([
        { transform: 'translate(-50%, -50%) scale(0) rotate(-25deg)', opacity: 0 },
        { transform: 'translate(-50%, -50%) scale(1.18) rotate(6deg)', opacity: 1, offset: 0.55 },
        { transform: 'translate(-50%, -50%) scale(0.95) rotate(-2deg)', offset: 0.8 },
        { transform: 'translate(-50%, -50%) scale(1) rotate(0deg)', opacity: 1 },
      ], { duration: 460, easing: 'ease-out', fill });
      sparkles(root, 16);
      await wait(420);

      // ---- covered: change the screen ----
      await swap();
      await wait(320);

      // ---- unwrap ----
      sfx('popupClose');
      bowWrap.animate([
        { transform: 'translate(-50%, -50%) scale(1) rotate(0deg)' },
        { transform: 'translate(-50%, -50%) scale(1.22) rotate(-6deg)', offset: 0.25 },
        { transform: 'translate(-50%, -160%) scale(0.9) rotate(18deg)', opacity: 1, offset: 0.6 },
        { transform: 'translate(-50%, -260%) scale(0.7) rotate(30deg)', opacity: 0 },
      ], { duration: 520, easing: 'cubic-bezier(.5,0,.75,.4)', fill });
      sparkles(root, 12);
      await wait(150);
      rv.animate([{ transform: 'translate(-50%, 0)' }, { transform: 'translate(-50%, -105%)' }],
        { duration: 340, easing: 'cubic-bezier(.6,0,.8,.4)', fill });
      rh.animate([{ transform: 'translateY(-50%) translateX(0)' }, { transform: 'translateY(-50%) translateX(105%)' }],
        { duration: 340, easing: 'cubic-bezier(.6,0,.8,.4)', fill });
      await wait(160);
      sfx('cascadeDrop');
      const outL = l.animate([
        { transform: 'translateX(0) rotate(0deg)' },
        { transform: 'translateX(-4%) rotate(-1.5deg)', offset: 0.2 },
        { transform: 'translateX(-130%) rotate(-7deg)' },
      ], { duration: 620, easing: 'cubic-bezier(.55,0,.7,.5)', fill });
      r.animate([
        { transform: 'translateX(0) rotate(0deg)' },
        { transform: 'translateX(4%) rotate(1.5deg)', offset: 0.2 },
        { transform: 'translateX(130%) rotate(7deg)' },
      ], { duration: 620, easing: 'cubic-bezier(.55,0,.7,.5)', fill });
      await outL.finished;
    } finally {
      root.remove();
    }
  }

  window.UXFX = Object.assign(window.UXFX || {}, { giftWrap });
})();
