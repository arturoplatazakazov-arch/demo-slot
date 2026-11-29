// UNIQristmas — the hero (Santa-unicorn in the armchair) as Spine. Replaces the static
// santa.png (#hero stays as the fallback while the skeleton loads / without WebGL).
// He is asleep by default ('asleep' loop). A win wakes him ('wake') and he sits there sleepy
// ('drowsy' loop); while awake he now and then points at BUY BONUS ('point', base game only).
// After AWAKE_MS without a win he dozes off again ('doze') -> 'asleep'.
// slot.js calls UXFX.hero(mood): 'cheer' (a winning cascade step) and 'anticipation' wake him.
// Skeleton: scripts/uniqorn_christmas_hero_poses.py -> img/uniqorn-christmas/spine/hero/.
(function () {
  if (!window.SpineEngine || !window.spine) return;
  const VER = '19';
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
    if (mood === 'cheer' || mood === 'anticipation') wakeUp();
  }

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
      inst = res.createInstance();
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
    })
    .catch((e) => console.warn('[uxfx] hero', e));

  // DEV pult: play one clip, then back to the loop it belongs to
  function heroPlay(clip) {
    if (!inst) return;
    awakeUntil = performance.now() + AWAKE_MS;
    if (clip === 'point' && window.Sound) Sound.playSfx('heroPoint');
    inst.play(clip, false);
    inst.queue(clip === 'doze' ? 'asleep' : 'drowsy', true, 0);
  }

  window.UXFX = Object.assign(window.UXFX || {}, { hero: setMood, heroPlay });
})();
