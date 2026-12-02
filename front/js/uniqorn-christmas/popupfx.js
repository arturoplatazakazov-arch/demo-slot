// UNIQristmas — the popups' Spine (scripts/uniqorn_christmas_popups.py): one skeleton per
// plate with `start` -> `idle` (loop) -> `end`, drawn on its own canvas over the screen and
// anchored to the popup's DOM box (.game-popup; the skeleton is authored in the plate's pixel
// space, so bounds = the plate). The DOM keeps the amount text and the buy dialog's buttons;
// its own <img> stays in the flow only to give the box its height.
//
//   UXFX.popupReady(plate)        true once that plate's skeleton is loaded
//   UXFX.popupLoad(plate)         a promise of it (slot.js waits a little, else the flat PNG)
//   UXFX.popupShow(node, plate)   start + idle; returns { end(): Promise } (end clip, then gone)
(function () {
  if (!window.SpineEngine || !window.spine) return;
  const ROOT = 'img/uniqorn-christmas/spine/popups';
  const VER = '6';
  const PLATES = ['buy', 'big', 'fs_win', 'mega', 'fs_total', 'epic'];
  const END_MS = 1000;
  const screen = document.getElementById('screen');
  if (!screen) return;
  const canvas = document.createElement('canvas');
  canvas.className = 'layer popup-fx';
  canvas.setAttribute('aria-hidden', 'true');
  screen.appendChild(canvas);
  let stage;
  try { stage = new SpineEngine.SpineStage(canvas); } catch (e) { canvas.remove(); console.warn('[uxfx] popups: no WebGL', e); return; }

  const res = {};
  const loading = {};
  function popupLoad(plate) {
    if (!loading[plate]) {
      loading[plate] = SpineEngine.SpineResource.load(stage.assetManager, `${ROOT}/${plate}`, { premultipliedAlpha: true, version: VER })
        .then((r) => { res[plate] = r; return r; })
        .catch((e) => { console.warn('[uxfx] popup', plate, e); return null; });
    }
    return loading[plate];
  }
  // warm them up one by one once the game has settled (the first big win shouldn't wait)
  setTimeout(() => PLATES.reduce((p, k) => p.then(() => popupLoad(k)), Promise.resolve()), 2500);

  function popupShow(node, plate) {
    const r = res[plate];
    if (!r) return null;
    const d = r.skeletonData;
    const inst = r.createInstance();
    inst.anchorEl = node;
    inst.fit = 1;
    inst.boundsOverride = { x: -d.width / 2, y: -d.height / 2, width: d.width, height: d.height };
    inst.play('start', false);
    inst.queue('idle', true);
    stage.addOverlay(inst);
    let gone = false;
    return {
      end() {
        if (gone) return Promise.resolve();
        const e = inst.animationState.setAnimation(0, 'end', false);
        e.mixDuration = 0.12;
        return new Promise((ok) => setTimeout(() => { this.drop(); ok(); }, END_MS + 30));
      },
      drop() {
        if (gone) return;
        gone = true;
        stage.removeOverlay(inst);
      },
    };
  }

  window.UXFX = Object.assign(window.UXFX || {}, {
    popupReady: (plate) => !!res[plate],
    popupLoad,
    popupShow,
  });
})();
