// UNIQristmas — the hero (Santa-unicorn in the armchair) as Spine. Replaces the static
// santa.png (#hero stays as the fallback while the skeleton loads / without WebGL).
// The client's set (2026-12-03):
//   base hero  — 'idle' (asleep, loop), 'idle2' (nodding off: wakes with a snort, heavy lids,
//                drifts off again), 'point' (wakes, points at BUY BONUS, dozes off) — one of the
//                two now and then between idle loops — and 'win' (the toast);
//   bonus hero — 'idle' (loop), 'win'.
// slot.js calls UXFX.hero(mood): 'cheer' (a winning cascade step) plays the win.
// Skeletons: scripts/uniqorn_christmas_hero_poses.py -> spine/hero_s/,
//            scripts/uniqorn_christmas_hero_bonus.py -> spine/hero_bonus_s/ — straight-alpha atlases
//            (palette-compressed, premultiplied by the browser on upload); the old PMA folders
//            spine/hero, spine/hero_bonus stay as they were for clients with a cached old page.
(function () {
  if (!window.SpineEngine || !window.spine) return;
  const VER = '45';
  const VER_BONUS = '10';
  const IDLE2_EVERY = [2, 4];   // idle loops between two idle2 / point (random in this range)
  const POINT_CHANCE = 0.5;
  const stageEl = document.getElementById('stage');
  const heroImg = document.getElementById('hero');
  if (!stageEl || !heroImg) return;

  const canvas = document.createElement('canvas');
  canvas.className = 'obj hero-spine';
  canvas.setAttribute('aria-hidden', 'true');
  heroImg.after(canvas);
  let stage;
  try { stage = new SpineEngine.SpineStage(canvas); } catch (e) { canvas.remove(); return; }

  let inst = null;
  let baseInst = null;
  let bonusInst = null;
  const isBase = () => {
    const screen = document.getElementById('screen');
    return !screen || screen.dataset.mode === 'base';
  };
  const current = () => {
    const e = inst && inst.animationState.getCurrent(0);
    return e && e.animation ? e.animation.name : '';
  };

  // a win on either hero; a win landing while one is still playing doesn't restart it
  function setMood(mood) {
    if (!inst || mood !== 'cheer' || current() === 'win') return;
    if (window.Sound) Sound.playSfx(inst === bonusInst ? 'heroWoohoo' : 'heroWake');
    inst.play('win', false);
    inst.queue('idle', true, 0);
  }

  // the base hero: after a few idle loops he nods off once ('idle2'), then sleeps on
  const rnd = () => IDLE2_EVERY[0] + Math.floor(Math.random() * (IDLE2_EVERY[1] - IDLE2_EVERY[0] + 1));
  let loopsLeft = rnd();
  function onComplete(entry) {
    if (inst !== baseInst || entry.animation.name !== 'idle') return;
    if (--loopsLeft > 0) return;
    loopsLeft = rnd();
    const clip = isBase() && inst.skeleton.data.findAnimation('point') && Math.random() < POINT_CHANCE ? 'point' : 'idle2';
    if (clip === 'point' && window.Sound) Sound.playSfx('heroPoint');
    inst.play(clip, false);
    inst.queue('idle', true, 0);
  }
  // while he points, the hero canvas sits above the BUY BONUS sign (z 6), so the finger touches it
  // instead of slipping under it; back below once the clip is over
  // (the table in front of him — z 2, above the hero's z 1 — goes up with him, to 8, or his boot
  // and the armchair would come out over it; nothing else overlaps the table)
  const tableEl = document.getElementById('table');
  // decided whenever a clip starts (the clip after 'point' starts on the pose it ends on, the
  // finger is long down by then): lifted only while 'point' is the clip playing
  function liftFor(entry) {
    const on = !!entry.animation && entry.animation.name === 'point';
    canvas.style.zIndex = on ? '7' : '';
    if (tableEl) tableEl.style.zIndex = on ? '8' : '';
  }

  function syncMode() {
    const want = !isBase() && bonusInst ? bonusInst : baseInst;
    if (!want || want === inst) return;
    if (inst) stage.removeBase(inst);
    canvas.style.zIndex = '';
    if (tableEl) tableEl.style.zIndex = '';
    inst = want;
    stage.addBase(inst);
    inst.play('idle', true);
  }
  function fitBox(i) {
    i.anchorEl = canvas;
    i.fit = 1;
    i.boundsOverride = { x: -656, y: -586, width: 1312, height: 1172 };
    // the canvas IS the hero box, but it sits inside the CSS-scaled #stage: the engine's fit uses
    // the on-screen rect while the GL buffer is sized from the unscaled layout box — fill the
    // buffer directly
    i._placeInAnchor = function (el) {
      const b = this.boundsOverride;
      const sc = Math.min(el.width / b.width, el.height / b.height);
      this.skeleton.scaleX = this.skeleton.scaleY = sc;
      this.skeleton.x = -(b.x + b.width / 2) * sc;
      this.skeleton.y = -(b.y + b.height / 2) * sc;
    };
    i.animationState.data.defaultMix = 0.25;
  }
  const screenEl = document.getElementById('screen');
  if (screenEl) new MutationObserver(syncMode).observe(screenEl, { attributes: true, attributeFilter: ['data-mode'] });

  SpineEngine.SpineResource.load(stage.assetManager, 'img/uniqorn-christmas/spine/hero_s', { premultipliedAlpha: true, premultiplyOnUpload: true, version: VER })
    .then((res) => {
      inst = baseInst = res.createInstance();
      inst.anchorEl = canvas;
      inst.fit = 1;
      inst.boundsOverride = { x: -656, y: -586, width: 1312, height: 1172 };
      // the canvas IS the hero box, but it sits inside the CSS-scaled #stage: the engine's
      // fit uses the on-screen rect while the GL buffer is sized from the unscaled layout box,
      // so the hero came out stage-scale too small (tiny on mobile). Fill the buffer directly.
      inst._placeInAnchor = function (el) {
        const b = this.boundsOverride;
        const sc = Math.min(el.width / b.width, el.height / b.height);
        this.skeleton.scaleX = this.skeleton.scaleY = sc;
        this.skeleton.x = -(b.x + b.width / 2) * sc;
        this.skeleton.y = -(b.y + b.height / 2) * sc;
      };
      inst.animationState.data.defaultMix = 0.25;
      inst.animationState.addListener({
        complete: onComplete,
        start: liftFor,
      });
      stage.addBase(inst);
      inst.play('idle', true);
      // the static picture IS the idle clip's first frame (rendered from this skeleton), so
      // the swap is invisible — hide it only once the canvas has actually drawn a frame
      requestAnimationFrame(() => requestAnimationFrame(() => { heroImg.style.visibility = 'hidden'; }));
      return SpineEngine.SpineResource.load(stage.assetManager, 'img/uniqorn-christmas/spine/hero_bonus_s', { premultipliedAlpha: true, premultiplyOnUpload: true, version: VER_BONUS });
    })
    .then((res) => {
      if (!res) return;
      bonusInst = res.createInstance();
      fitBox(bonusInst);
      syncMode();
    })
    .catch((e) => console.warn('[uxfx] hero', e));

  // DEV pult: play one clip of the hero on screen (one-shots go back to 'idle'), and a speed
  // knob for looking at them slowly
  let speed = 1;
  function heroPlay(clip) {
    if (!inst || !inst.skeleton.data.findAnimation(clip)) return false;
    if (clip === 'win' && window.Sound) Sound.playSfx(inst === bonusInst ? 'heroWoohoo' : 'heroWake');
    if (clip === 'point' && window.Sound) Sound.playSfx('heroPoint');
    const loop = clip === 'idle';
    inst.play(clip, loop);
    if (!loop) inst.queue('idle', true, 0);
    inst.animationState.timeScale = speed;
    return true;
  }
  function heroSpeed(x) {
    speed = x;
    for (const i of [baseInst, bonusInst]) if (i) i.animationState.timeScale = x;
  }

  window.UXFX = Object.assign(window.UXFX || {}, { hero: setMood, heroPlay, heroSpeed, heroInst: () => inst });
})();
