// UNIQristmas — the frame and the logo as Spine (scripts/uniqorn_christmas_fx.py ->
// img/uniqorn-christmas/spine/fx/{logo,frame_desk,frame_mob}).
//   logo   the skeleton draws the logo itself (the <img> is hidden once it runs) + its FX
//   frame  an overlay of light on top of the frame picture (the <img> stays); the desktop and
//          mobile frames are different pictures, so each has its own skeleton
// `idle` loops; `win` plays on every winning cascade step (slot.js -> UXFX.hero('cheer')),
// then idle again. Each skeleton has its own canvas laid over its picture's box (plus room for
// the halo / rays) inside the CSS-scaled #stage, sized from the picture's layout box.
(function () {
  if (!window.SpineEngine || !window.spine) return;
  const VER = '3';
  const ROOT = 'img/uniqorn-christmas/spine/fx';
  const isMobile = () => window.matchMedia('(orientation: portrait)').matches;

  // pads in skeleton units (= the picture's own px) around the picture
  const SPECS = {
    logo: { el: 'logo', w: 1037, h: 346, padX: 130, padY: 340, ownsPicture: true },
    frame_desk: { el: 'frameLayer', w: 1262, h: 1101, padX: 70, padY: 70, mobile: false },
    frame_mob: { el: 'frameLayer', w: 1169, h: 1023, padX: 70, padY: 70, mobile: true },
  };
  const layers = {};

  function placeCanvas(L) {
    const img = document.getElementById(L.spec.el);
    if (!img) return;
    const cs = getComputedStyle(img);
    const left = parseFloat(cs.left), top = parseFloat(cs.top);
    const w = parseFloat(cs.width), h = parseFloat(cs.height);
    const k = w / L.spec.w;
    Object.assign(L.canvas.style, {
      left: `${left - L.spec.padX * k}px`,
      top: `${top - L.spec.padY * k}px`,
      width: `${w + 2 * L.spec.padX * k}px`,
      height: `${h + 2 * L.spec.padY * k}px`,
      zIndex: cs.zIndex,
    });
  }

  function visibleNow(name) {
    const s = SPECS[name];
    return s.mobile === undefined || s.mobile === isMobile();
  }

  function refresh() {
    for (const [name, L] of Object.entries(layers)) {
      const on = visibleNow(name);
      L.canvas.style.display = on ? '' : 'none';
      if (on) placeCanvas(L);
    }
  }

  function mount(name) {
    const spec = SPECS[name];
    const img = document.getElementById(spec.el);
    if (!img) return;
    const canvas = document.createElement('canvas');
    canvas.className = `obj fx-spine fx-${name}`;
    canvas.setAttribute('aria-hidden', 'true');
    canvas.style.pointerEvents = 'none';
    img.after(canvas);
    let stage;
    try { stage = new SpineEngine.SpineStage(canvas); } catch (e) { canvas.remove(); return; }
    const L = { spec, canvas, stage, inst: null };
    layers[name] = L;
    refresh();
    SpineEngine.SpineResource.load(stage.assetManager, `${ROOT}/${name}`, { premultipliedAlpha: true, version: VER })
      .then((res) => {
        const inst = res.createInstance();
        inst.anchorEl = canvas;
        inst.fit = 1;
        const bw = spec.w + 2 * spec.padX, bh = spec.h + 2 * spec.padY;
        inst.boundsOverride = { x: -bw / 2, y: -bh / 2, width: bw, height: bh };
        // fill the GL buffer directly (the canvas sits inside the CSS-scaled #stage)
        inst._placeInAnchor = function (el) {
          const sc = Math.min(el.width / bw, el.height / bh);
          this.skeleton.scaleX = this.skeleton.scaleY = sc;
          this.skeleton.x = 0;
          this.skeleton.y = 0;
        };
        inst.animationState.data.defaultMix = 0.15;
        inst.play('idle', true);
        stage.addBase(inst);
        L.inst = inst;
        if (spec.ownsPicture) img.style.visibility = 'hidden';
      })
      .catch((e) => console.warn('[uxfx]', name, e));
  }

  function win() {
    for (const [name, L] of Object.entries(layers)) {
      if (!L.inst || !visibleNow(name)) continue;
      const cur = L.inst.animationState.getCurrent(0);
      if (cur && cur.animation && cur.animation.name === 'win' && !cur.isComplete()) continue;
      L.inst.play('win', false);
      L.inst.queue('idle', true, 0);
    }
  }

  for (const name of Object.keys(SPECS)) mount(name);
  window.addEventListener('resize', refresh);
  window.matchMedia('(orientation: portrait)').addEventListener('change', refresh);

  // ride the hero hook: every winning cascade step calls UXFX.hero('cheer')
  window.UXFX = window.UXFX || {};
  const prevHero = window.UXFX.hero;
  window.UXFX.hero = function (mood) {
    if (prevHero) prevHero(mood);
    if (mood === 'cheer') win();
  };
  window.UXFX.frameWin = win;
})();
