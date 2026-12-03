// UNIQristmas — the feature (preview) screen on load and the bonus screen on entering free spins.
// Spine skeletons from scripts/uniqorn_christmas_screens.py (img/uniqorn-christmas/screens/
// {feature,bonus}_{desk,mob}): `intro` (3 s) then `idle` (loop) until a tap, then a 500 ms fade.
// Each is authored on the stage's design canvas (desk 1932x940 / mob 780x1416, origin = centre),
// so it is anchored to #stage with that box and lands exactly on the game layout. The layer
// behind it is the game's own background (blurred, darkened); the live free-spins count is a DOM
// number glued to the skeleton's `count` bone.
//
//   UXFX.showScreen('feature' | 'bonus', { spins, delayMs }) -> Promise<boolean>
//       resolves after the tap + fade (false = could not run: no WebGL / skeleton failed).
//       delayMs holds the skeleton back (the layer is already up) — the bonus screen opens under
//       the gift wrap and should start its intro as the paper tears.
(function () {
  if (!window.SpineEngine || !window.spine) return;
  // straight-alpha atlases (palette-compressed, premultiplied by the browser on upload, 2026-12-03);
  // the old PMA screens/ folder stays for clients with a cached old page
  const ROOT = 'img/uniqorn-christmas/screens_s';
  const VER = '5';
  const BOX = {
    desk: { x: -966, y: -470, width: 1932, height: 940 },
    mob: { x: -390, y: -708, width: 780, height: 1416 },
  };
  const FADE_MS = 500;
  // bonus: the counter plate pops in at 1.0-1.6 s of the intro, then the count runs up
  const COUNT_AT = 1.5;
  const COUNT_UP_S = 0.6;
  const COUNT_UNITS = 120; // the number's size in skeleton units (plate is 300 wide)

  const layer = document.createElement('div');
  layer.className = 'xmas-fscreen';
  layer.hidden = true;
  const canvas = document.createElement('canvas');
  canvas.className = 'xmas-fscreen__canvas';
  const count = document.createElement('span');
  count.className = 'xmas-fscreen__count';
  count.hidden = true;
  layer.append(canvas, count);
  document.body.appendChild(layer);
  let stage;
  try { stage = new SpineEngine.SpineStage(canvas); } catch (e) { layer.remove(); console.warn('[uxfx] screens: no WebGL', e); return; }

  const variant = () => (window.matchMedia('(orientation: portrait)').matches ? 'mob' : 'desk');
  const cache = {};
  function load(kind, v) {
    const key = `${kind}_${v}`;
    if (!cache[key]) {
      cache[key] = SpineEngine.SpineResource.load(stage.assetManager, `${ROOT}/${key}`, { premultipliedAlpha: true, premultiplyOnUpload: true, version: VER })
        .catch((e) => { delete cache[key]; throw e; });
    }
    return cache[key];
  }
  // fetch the feature screen of this orientation straight away, the bonus one a bit later
  load('feature', variant()).catch(() => {});
  setTimeout(() => load('bonus', variant()).catch(() => {}), 4000);

  function bgSrc(v) {
    return `img/uniqorn-christmas/img/${v === 'mob' ? 'bg_mob_ext.jpg?v=2' : 'bg_desk.jpg'}`;
  }

  function showScreen(kind, { spins = 0, delayMs = 0 } = {}) {
    let v = variant();
    return load(kind, v).then((resource) => new Promise((resolve) => {
      let inst = null;
      let alpha = 1;
      let done = false;
      let closing = false;
      let started = !delayMs;
      const total = Math.max(0, Number(spins) || 0);

      const mount = (res, fromEntry) => {
        const next = res.createInstance();
        next.anchorEl = document.getElementById('stage');
        next.fit = 1;
        next.boundsOverride = BOX[v];
        if (fromEntry && fromEntry.animation) {
          const e = next.animationState.setAnimation(0, fromEntry.animation.name, fromEntry.loop);
          e.trackTime = fromEntry.trackTime;
          if (!fromEntry.loop) next.queue('idle', true);
        } else {
          next.play('intro', false);
          next.queue('idle', true);
        }
        next.skeleton.color.a = alpha;
        if (inst) stage.removeOverlay(inst);
        inst = next;
        if (started) stage.addOverlay(inst);
      };
      const setBg = () => layer.style.setProperty('--fs-bg', `url("${new URL(bgSrc(v), location.href).href}")`);
      const onResize = () => {
        const nv = variant();
        if (nv === v || closing) return;
        v = nv;
        setBg();
        const entry = inst.animationState.getCurrent(0);
        load(kind, v).then((res) => { if (!done) mount(res, entry); }).catch(() => {});
      };

      layer.dataset.kind = kind;
      setBg();
      mount(resource, null);
      if (!started) {
        setTimeout(() => {
          if (done) return;
          started = true;
          stage.addOverlay(inst);
        }, delayMs);
      }
      window.addEventListener('resize', onResize);
      document.body.classList.add('is-xmas-fscreen');
      count.hidden = kind !== 'bonus';
      count.textContent = '0';
      count.style.opacity = '0';
      layer.hidden = false;
      void layer.offsetWidth;
      layer.classList.add('is-open');

      const frame = () => {
        if (done) return;
        if (kind === 'bonus' && inst && started) placeCount(inst, total, alpha);
        requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);

      const finish = () => {
        if (done) return;
        done = true;
        if (inst) stage.removeOverlay(inst);
        window.removeEventListener('resize', onResize);
        layer.hidden = true;
        layer.classList.remove('is-open', 'is-closing');
        count.hidden = true;
        document.body.classList.remove('is-xmas-fscreen');
        resolve(true);
      };
      const close = () => {
        if (closing || !started) return;
        closing = true;
        layer.removeEventListener('click', close);
        if (window.Sound) Sound.playSfx('click');
        layer.classList.add('is-closing');
        const t0 = performance.now();
        const tick = (now) => {
          if (done) return;
          const t = Math.min(1, (now - t0) / FADE_MS);
          alpha = 1 - t;
          inst.skeleton.color.a = alpha;
          if (t < 1) requestAnimationFrame(tick);
          else finish();
        };
        requestAnimationFrame(tick);
        setTimeout(finish, FADE_MS + 200); // hidden tab: rAF frozen
      };
      layer.addEventListener('click', close);
    })).catch((err) => {
      console.warn(`[uxfx] ${kind} screen failed:`, err);
      return false;
    });
  }

  // the DOM spin count over the plate: follows bone `count`, counts up once the plate is in
  function placeCount(inst, total, alpha) {
    const bone = inst.skeleton.findBone('count');
    if (!bone) return;
    const dpr = window.devicePixelRatio || 1;
    count.style.left = `${(bone.worldX + canvas.width / 2) / dpr}px`;
    count.style.top = `${(canvas.height / 2 - bone.worldY) / dpr}px`;
    count.style.fontSize = `${(COUNT_UNITS * Math.hypot(bone.b, bone.d)) / dpr}px`;
    const e = inst.animationState.getCurrent(0);
    const inIntro = e && e.animation && e.animation.name === 'intro';
    const t = inIntro ? e.trackTime : Infinity;
    const k = Math.max(0, Math.min(1, (t - COUNT_AT) / COUNT_UP_S));
    count.textContent = String(Math.round(total * k));
    count.style.opacity = t < COUNT_AT ? '0' : String(alpha);
  }

  window.UXFX = Object.assign(window.UXFX || {}, { showScreen });
})();
