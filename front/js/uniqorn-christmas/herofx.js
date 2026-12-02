// UNIQristmas — the hero (Santa-unicorn in the armchair) as Spine. Replaces the static
// santa.png (#hero stays as the fallback while the skeleton loads / without WebGL).
// He is asleep by default ('asleep' loop). A win wakes him ('wake') and he sits there sleepy
// ('drowsy' loop); while awake he now and then points at BUY BONUS ('point', base game only).
// After AWAKE_MS without a win he dozes off again ('doze') -> 'asleep'.
// slot.js calls UXFX.hero(mood): 'cheer' (a winning cascade step) and 'anticipation' wake him.
// Skeleton: scripts/uniqorn_christmas_hero_poses.py -> img/uniqorn-christmas/spine/hero/.
(function () {
  if (!window.SpineEngine || !window.spine) return;
  const VER = '24';
  const VER_BONUS = '5';
  const AWAKE_MS = 14000;
  const POINT_CHANCE = 0.4;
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
  let awakeUntil = 0;
  let pointedLast = false;
  const isBase = () => {
    const screen = document.getElementById('screen');
    return !screen || screen.dataset.mode === 'base';
  };
  const current = () => {
    const e = inst && inst.animationState.getCurrent(0);
    return e && e.animation ? e.animation.name : '';
  };

  function wakeUp() {
    if (!inst) return;
    awakeUntil = performance.now() + AWAKE_MS;
    const cur = current();
    if (cur === 'asleep' || cur === 'doze') {
      if (window.Sound) Sound.playSfx('heroWake');
      inst.play('wake', false);
      inst.queue('drowsy', true, 0);
    }
  }

  function setMood(mood) {
    if (inst && inst === bonusInst) return bonusMood(mood);
    if (mood === 'cheer') return toast();
    if (mood === 'anticipation') wakeUp();
  }

  // a win: he jolts awake into a toast (glass up, big grin), then sits there sleepy ('drowsy');
  // a win landing while he is still toasting doesn't restart it
  function toast() {
    if (!inst || !inst.skeleton.data.findAnimation('toast')) return wakeUp();
    awakeUntil = performance.now() + AWAKE_MS;
    if (current() === 'toast') return;
    if (window.Sound) Sound.playSfx('heroWake');
    inst.play('toast', false);
    inst.queue('drowsy', true, 0);
  }

  // ---- the bonus level's hero (velvet suit, cigar): scripts/uniqorn_christmas_hero_bonus.py, the
  // same 1312x1172 box, swapped in on the same canvas while the screen is in free spins
  let baseInst = null;
  let bonusInst = null;
  function bonusMood(mood) {
    const cur = current();
    if (mood === 'cheer') {
      if (cur !== 'win') {
        if (window.Sound) Sound.playSfx('heroWoohoo');
        bonusInst.play('win', false);
        bonusInst.queue('idle', true, 0);
      }
    } else if (mood === 'anticipation') {
      if (cur !== 'anticipation') bonusInst.play('anticipation', true);
    } else if (cur === 'anticipation') {
      bonusInst.play('idle', true);
    }
  }
  function syncMode() {
    const want = !isBase() && bonusInst ? bonusInst : baseInst;
    if (!want || want === inst) return;
    if (inst) stage.removeBase(inst);
    inst = want;
    stage.addBase(inst);
    if (inst === bonusInst) inst.play('idle', true);
    else inst.play('asleep', true);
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

  // decisions are taken at the end of each sleepy loop
  function onComplete(entry) {
    const name = entry.animation.name;
    if (name !== 'drowsy') return;
    if (performance.now() > awakeUntil) {
      inst.play('doze', false);
      inst.queue('asleep', true, 0);
      return;
    }
    if (!pointedLast && isBase() && Math.random() < POINT_CHANCE) {
      pointedLast = true;
      if (window.Sound) Sound.playSfx('heroPoint');
      inst.play('point', false);
      inst.queue('drowsy', true, 0);
      return;
    }
    pointedLast = false;
  }

  SpineEngine.SpineResource.load(stage.assetManager, 'img/uniqorn-christmas/spine/hero', { premultipliedAlpha: true, version: VER })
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
      inst.animationState.addListener({ complete: onComplete });
      stage.addBase(inst);
      inst.play('asleep', true);
      // the static picture IS the asleep clip's first frame (rendered from this skeleton), so
      // the swap is invisible — hide it only once the canvas has actually drawn a frame
      requestAnimationFrame(() => requestAnimationFrame(() => { heroImg.style.visibility = 'hidden'; }));
      return SpineEngine.SpineResource.load(stage.assetManager, 'img/uniqorn-christmas/spine/hero_bonus', { premultipliedAlpha: true, version: VER_BONUS });
    })
    .then((res) => {
      if (!res) return;
      bonusInst = res.createInstance();
      fitBox(bonusInst);
      syncMode();
    })
    .catch((e) => console.warn('[uxfx] hero', e));

  // DEV pult: play one clip, then back to the loop it belongs to
  // DEV pult: play one clip of the hero on screen (loops stay on; one-shots go back to the loop
  // they belong to), and a speed knob for looking at them slowly
  const LOOPS = new Set(['asleep', 'drowsy', 'idle', 'anticipation']);
  const NEXT = { wake: 'drowsy', point: 'drowsy', toast: 'drowsy', doze: 'asleep', win: 'idle' };
  let speed = 1;
  function heroPlay(clip) {
    if (!inst || !inst.skeleton.data.findAnimation(clip)) return false;
    awakeUntil = performance.now() + AWAKE_MS;
    if (clip === 'point' && window.Sound) Sound.playSfx('heroPoint');
    if (clip === 'win' && window.Sound) Sound.playSfx('heroWoohoo');
    if ((clip === 'toast' || clip === 'wake') && window.Sound) Sound.playSfx('heroWake');
    const loop = LOOPS.has(clip);
    inst.play(clip, loop);
    if (!loop && NEXT[clip]) inst.queue(NEXT[clip], true, 0);
    inst.animationState.timeScale = speed;
    return true;
  }
  function heroSpeed(x) {
    speed = x;
    for (const i of [baseInst, bonusInst]) if (i) i.animationState.timeScale = x;
  }

  window.UXFX = Object.assign(window.UXFX || {}, { hero: setMood, heroPlay, heroSpeed, heroInst: () => inst });
})();
