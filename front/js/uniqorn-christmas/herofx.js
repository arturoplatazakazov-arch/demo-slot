// UNIQristmas — the hero (Santa-unicorn in the armchair) as Spine. Replaces the static
// santa.png (#hero stays as the fallback while the skeleton loads / without WebGL).
// Start pose: free arm resting (one breathing mesh); now and then he dozes off ('sleep') or
// points at BUY BONUS ('point', drawn poses swapped in). Moods from slot.js are ignored.
// Skeleton: scripts/uniqorn_christmas_hero_poses.py -> img/uniqorn-christmas/spine/hero/.
(function () {
  if (!window.SpineEngine || !window.spine) return;
  const VER = '16';  // skeleton version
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
  // the hero only has an idle loop (the designer's pose breathing); moods from slot.js are ignored
  function playIdle() {
    inst.play('idle', true);
  }
  function setMood() {}

  // between idle loops, now and then: he dozes off (sleep) or points at BUY BONUS (base game
  // only) — never two extras in a row
  const isBase = () => {
    const screen = document.getElementById('screen');
    return !screen || screen.dataset.mode === 'base';
  };
  let loops = 0;
  let lastExtra = 0;
  function onLoop(entry) {
    if (entry.animation.name !== 'idle') return;
    loops += 1;
    if (loops - lastExtra < 2) return;
    const r = Math.random();
    let extra = null;
    if (r < 0.22) extra = 'sleep';
    else if (r < 0.5 && isBase()) extra = 'point';
    if (!extra) return;
    lastExtra = loops;
    inst.play(extra, false);
    inst.queue('idle', true, 0);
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
      inst.animationState.addListener({ complete: onLoop });
      stage.addBase(inst);
      playIdle();
      heroImg.style.visibility = 'hidden';
    })
    .catch((e) => console.warn('[uxfx] hero', e));

  window.UXFX = Object.assign(window.UXFX || {}, { hero: setMood });
})();
