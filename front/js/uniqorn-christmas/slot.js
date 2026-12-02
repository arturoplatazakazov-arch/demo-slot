// UNIQristmas (uniqorn-christmas) — game wiring for the avalanche/cascade round.
//
// The JS is Mariachi Muertos' (itself Uniqorn Bad Santa's, itself Sugar
// Galaxy's cascade choreography): playAvalanche walks the server's cascade
// steps — highlight a step's wins + consumed multiplier tokens, blow them up,
// drop and refill from grid_after. What is this game's own:
//   layout     the designer's PSBs 1:1 (#stage = PSB frame, scaled as one
//              piece by updateStageScale), assets cut by
//              scripts/uniqorn_christmas_build.py
//   popups     the designer's plates (amount wiped, DOM text in its place)
//   buy dialog the "Buy bonus spins" plate with its own baked ✓/✗
//   last wins  the three plates left of the reels: count · symbol · amount
//   spin win   the running win of the spin over the frame (PSB "1 000 000")

const ASSET_ROOT = 'img/uniqorn-christmas';

// Codes match app/seed/uniqorn_christmas.py and the PNG file names 1:1.
const SYMBOL_CODES = [
  'wild', 'scatter',
  'hp_whiskey', 'hp_cookie', 'hp_candy',
  'lp_red', 'lp_yellow', 'lp_green', 'lp_blue',
  'x2', 'x3', 'x5', 'x7', 'x9', 'bomb',
];

// Symbols that idle (breathe) permanently on the grid — everything else sits
// still until it wins. Purely a CSS class, see .reel__cell.is-special.
const SPECIAL_SYMBOLS = new Set(['wild', 'scatter', 'bomb']);

function symbolSrc(code) {
  return `${ASSET_ROOT}/symbols/${code}.png`;
}

// Each popup is the designer's plate (img/uniqorn-christmas/popups/*.png, the
// sample amount wiped by the build script) + the amount as DOM text in `text`,
// the rect that amount had on the plate (fractions: x0, y0, x1, y1). `w` is
// the plate's width in PSB px (its size next to the 1932 desk frame); `wMob`
// is the portrait width on the 780 frame. `rays` puts the PSB's light rays
// behind it.
const POPUP_CONFIG = {
  // plates from UNIQristmas.psb_5x6_Desk_v1 (2026-12-02, scripts/uniqorn_christmas_popup_plates.py): w = the
  // PSB size; wMob keeps the amount as big on a phone as before; text = the type layer (x1.35 tall)
  bigWin: { plate: 'big', w: 722, wMob: 709, text: [0.177, 0.617, 0.83, 0.856], rays: true },
  megaWin: { plate: 'mega', w: 753, wMob: 649, text: [0.175, 0.563, 0.801, 0.748], rays: true },
  epicWin: { plate: 'epic', w: 624, wMob: 648, text: [0.124, 0.58, 0.88, 0.776], rays: true },
  bonusSpinsWin: { plate: 'fs_win', w: 644, wMob: 670, text: [0.4033, 0.5579, 0.5913, 0.731], count: true, rays: true },
  bonusSpinsTotalWin: { plate: 'fs_total', w: 660, wMob: 648, text: [0.132, 0.602, 0.846, 0.783], rays: true },
  buyFreeSpins: { plate: 'buy', w: 518, wMob: 571, text: [0.3925, 0.4504, 0.6258, 0.589], count: true, rays: true },
};
// The buy plate's price line and its two baked buttons (fractions of the plate).
const BUY_PRICE_RECT = [0.261, 0.69, 0.753, 0.765];
const BUY_NOTE_RECT = [0.15, 1.01, 0.85, 1.07];
const BUY_CANCEL_RECT = [0.2555, 0.8081, 0.4542, 0.9991];
const BUY_CONFIRM_RECT = [0.5468, 0.8062, 0.7473, 0.9991];

function popupPlateSrc(plate) {
  return `${ASSET_ROOT}/popups/${plate}.png?v=2`;   // v2 = the PSB plates of 2026-12-02
}

// Matches the backend's grid shape (SpinResponse.grid), row-major grid[row][col].
const GRID_COLS = 6;
const GRID_ROWS = 5;

// Grid geometry comes from CSS (--cell-w/--cell-h/--cell-gap-x/-y) so the
// desktop (153x124, gap 10) and mobile-portrait (102x102, gap 10x6) layouts
// stay the single source of truth; both match the reel frame's own 9-sliced
// opening. Cached here, refreshed by readCellDims() on init/resize and at the
// start of every grid rebuild.
let cellW = 130, cellH = 130, gapX = 0, gapY = 0;
let colStep = cellW + gapX, rowStep = cellH + gapY;
function readCellDims() {
  const cs = getComputedStyle(document.documentElement);
  const num = (name, fallback) => parseFloat(cs.getPropertyValue(name)) || fallback;
  cellW = num('--cell-w', 130);
  cellH = num('--cell-h', 130);
  gapX = num('--cell-gap-x', 0);
  gapY = num('--cell-gap-y', 0);
  colStep = cellW + gapX;
  rowStep = cellH + gapY;
}

function rowTop(row) {
  return row * rowStep;
}

// Attract-mode layout shown before the first real spin.
const SYMBOL_LAYOUT = [ // the PSB's own grid
  ['x5', 'hp_candy', 'x9', 'lp_blue', 'x2', 'lp_red'],
  ['bomb', 'scatter', 'hp_whiskey', 'lp_red', 'hp_candy', 'bomb'],
  ['x7', 'lp_green', 'lp_blue', 'bomb', 'lp_green', 'wild'],
  ['hp_whiskey', 'lp_red', 'hp_cookie', 'lp_yellow', 'scatter', 'lp_yellow'],
  ['lp_blue', 'wild', 'lp_green', 'x3', 'lp_green', 'hp_cookie'],
]

const DIM_TRANSITION_MS = 320;
// One win pulse, in sync with the CSS keyframes (symbol-win). Spine drove this
// from the clip's own duration; with CSS both ends are ours, so the two numbers
// just have to agree.
const WIN_PULSE_MS = 700;
const LAND_BOUNCE_MS = 260;
const BOOM_MS = 520;
const BOMB_BOOM_MS = 680;
// Popup in/out — must match the .game-popup transitions.
const POPUP_ENTER_MS = 420;
const POPUP_EXIT_MS = 260;

// Cascade pacing, inherited from Sugar Galaxy (every value there was a product
// decision made live on that game; this theme keeps the same feel).
const WIN_LANDING_DELAY_MS = 0;
const CASCADE_FADE_MS = 200;
const CASCADE_DROP_MS = 100; // must match .reel__cell's `top` transition
const CASCADE_STEP_GAP_MS = 220;
const WIN_LOOP_PAUSE_MS = 500;
// A bomb sits still this long after landing before its own wind-up plays.
const BOMB_PRE_EXPLODE_MS = 500;
const BOMB_ARM_MS = 620;
// Explosion SFX fires this long after the wind-up starts — mid-animation, not
// at the blast itself.
const BOMB_SFX_AFTER_START_MS = 400;
// Spin start: the resting elements fall away bottom row first, each cell
// starting rowOrderIndex*ROW_STAGGER_MS + col*REEL_STAGGER_MS after the wave
// begins (a pure diagonal offset, never gated on the previous row landing),
// then the fresh grid falls in from above the same way.
const ROW_STAGGER_MS = 50;
const REEL_STAGGER_MS = 50;
const SPIN_START_WAVE_MS = (GRID_ROWS - 1) * ROW_STAGGER_MS + (GRID_COLS - 1) * REEL_STAGGER_MS + CASCADE_DROP_MS;
const SPIN_START_GAP_MS = 300;
const SPIN_LANDING_DROP_COUNT = GRID_COLS;
const SPIN_LANDING_DROP_INTERVAL_MS = 100;
const SPIN_START_CUE_DELAY_MS = 100;
// Consumed multiplier token flying to the persistent multiplier badge — must
// match .token-flight's animation duration.
const TOKEN_FLIGHT_MS = 1000;

let cellInfos = []; // flat, row * GRID_COLS + col
let reelCols = [];

// Effects layer hooks (window.UXFX) — none yet, the animation pass adds them.
function fx(name, ...args) {
  const h = window.UXFX && window.UXFX[name];
  if (h) {
    try { h(...args); } catch (err) { console.warn('fx', name, err); }
  }
}

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// The picked Spine win clip for this cell's symbol (js/uniqorn-christmas/symfx.js), or null
// (WebGL missing / art not loaded yet) — then the CSS pulse + DOM boom path runs instead.
// Returns { ms, boomMs, drop }: clip length, the burst moment inside it (null = no burst).
function symbolClip(info) {
  const h = window.UXFX && window.UXFX.symbol;
  if (!h || !info) return null;
  try { return h(info.cell, info.symbol) || null; } catch (err) { console.warn('fx symbol', err); return null; }
}

// The Spine idle loop of a WILD / SCATTER (js/uniqorn-christmas/symfx.js); a no-op for the rest.
function startSymbolIdle(info) {
  const h = window.UXFX && window.UXFX.symbolIdle;
  if (!h || !info) return;
  try { h(info.cell, info.symbol); } catch (err) { console.warn('fx idle', err); }
}

// Plays the clip with the DOM tile hidden; resolves at the end. A clip that bursts keeps the
// tile hidden (the cell is about to be cleared); one that doesn't shows the tile again.
async function playSymbolClip(info, clip, onBurst) {
  info.img.style.visibility = 'hidden';
  if (clip.boomMs != null) {
    await wait(clip.boomMs);
    if (onBurst) onBurst();
    await wait(Math.max(0, clip.ms - clip.boomMs));
  } else {
    await wait(clip.ms);
  }
  clip.drop();
  if (clip.boomMs == null) {
    info.img.style.visibility = '';
    startSymbolIdle(info); // a scatter that celebrated goes back to its idle
  }
}

// Bounds a stage of the cascade so one wedged animation can't hang the round.
const STAGE_TIMEOUT_MS = 4000;
function withTimeout(promise, ms = STAGE_TIMEOUT_MS) {
  return Promise.race([promise, wait(ms)]);
}

function startSpinPressCue() {
  setTimeout(() => Sound.playSfx('spinStart'), SPIN_START_CUE_DELAY_MS);
}
function playElementDropPatter() {
  for (let i = 0; i < SPIN_LANDING_DROP_COUNT; i++) {
    setTimeout(() => Sound.playSfx('cascadeDrop'), i * SPIN_LANDING_DROP_INTERVAL_MS);
  }
}

// --- Cells ------------------------------------------------------------------

// No measured per-symbol offsets: every generated symbol was normalised into
// the same square box with a common optical centre when it was cut, so they
// already line up. A live override from Anim Lab's "Калибровать" still wins.
function applyStaticContentOffset(img, code) {
  const override = window.SlotCalibration && window.SlotCalibration.get('uniqorn-christmas', code);
  const { dx, dy } = override || { dx: 0, dy: 0 };
  img.style.transform = dx === 0 && dy === 0 ? '' : `translate(${dx}px, ${dy}px)`;
}

function createCellNode(col, row, code) {
  const cell = document.createElement('div');
  cell.className = 'reel__cell';
  cell.style.top = `${rowTop(row)}px`;
  cell.dataset.symbol = code;
  cell.classList.toggle('is-special', SPECIAL_SYMBOLS.has(code));

  const img = document.createElement('img');
  img.alt = code;
  img.src = symbolSrc(code);
  img.addEventListener('error', () => img.classList.add('is-missing'), { once: true });
  applyStaticContentOffset(img, code);
  cell.appendChild(img);

  const info = { row, col, symbol: code, cell, img, winLoopTimeout: null };
  cell.addEventListener('click', () => previewSymbolWin(info));
  // WILD / SCATTER idle (Spine) once the cell is in the grid
  requestAnimationFrame(() => startSymbolIdle(info));
  return info;
}

function buildReelGrid() {
  const gridEl = document.getElementById('reelGrid');
  gridEl.innerHTML = '';
  const inner = document.createElement('div');
  inner.className = 'reel__grid-inner';
  gridEl.appendChild(inner);

  readCellDims();
  cellInfos = [];
  reelCols = [];
  const gridHeight = GRID_ROWS * rowStep - gapY;
  for (let col = 0; col < GRID_COLS; col++) {
    const colEl = document.createElement('div');
    colEl.className = 'reel__col';
    colEl.style.left = `${col * colStep}px`;
    colEl.style.height = `${gridHeight}px`;
    inner.appendChild(colEl);
    reelCols.push(colEl);
  }
}

function teardownCellInstances() {
  for (const info of cellInfos) {
    if (!info) continue;
    if (info.winLoopTimeout) {
      clearTimeout(info.winLoopTimeout);
      info.winLoopTimeout = null;
    }
    info.winToken = (info.winToken || 0) + 1;
    info.cell.classList.remove('is-winning');
    if (info.img && info.img.getAttribute('src')) info.img.style.visibility = '';
  }
}

function renderInitialGrid(grid) {
  teardownCellInstances();
  buildReelGrid();
  for (let col = 0; col < GRID_COLS; col++) {
    for (let row = 0; row < GRID_ROWS; row++) {
      const info = createCellNode(col, row, grid[row][col]);
      reelCols[col].appendChild(info.cell);
      cellInfos[row * GRID_COLS + col] = info;
    }
  }
  revealScatterLandings();
}

// Animated counterpart of renderInitialGrid, used at the start of every spin:
// the current elements fall away one after another, and after a short pause the
// new spin's initial grid falls in from above the same way. Falls back to a
// plain renderInitialGrid when there's nothing on screen yet (first load).
async function spinStartTransition(newGrid) {
  const outgoing = cellInfos.filter(Boolean);
  if (outgoing.length === 0) {
    renderInitialGrid(newGrid);
    playElementDropPatter();
    return;
  }

  for (let row = GRID_ROWS - 1; row >= 0; row--) {
    const rowOrderIndex = GRID_ROWS - 1 - row;
    for (let col = 0; col < GRID_COLS; col++) {
      const info = cellInfos[row * GRID_COLS + col];
      if (!info) continue;
      const delay = rowOrderIndex * ROW_STAGGER_MS + col * REEL_STAGGER_MS;
      setTimeout(() => {
        info.cell.classList.add('is-removing');
        info.cell.style.top = `${rowTop(row + 2)}px`;
      }, delay);
    }
  }
  await wait(SPIN_START_WAVE_MS);
  teardownCellInstances();

  await wait(SPIN_START_GAP_MS);

  buildReelGrid();
  for (let col = 0; col < GRID_COLS; col++) {
    for (let row = 0; row < GRID_ROWS; row++) {
      const info = createCellNode(col, row, newGrid[row][col]);
      info.cell.style.transition = 'none';
      info.cell.style.top = `${rowTop(row - GRID_ROWS)}px`; // stacked above the reel
      reelCols[col].appendChild(info.cell);
      cellInfos[row * GRID_COLS + col] = info;
    }
  }
  void document.getElementById('reelGrid').offsetHeight; // reflow so `top` transitions

  playElementDropPatter();

  // Bottom row first, filling upward, same per-cell diagonal delay as the
  // outgoing wave. Each cell's landing bounce and each scatter's landing
  // flourish are scheduled for the exact moment that cell's own `top`
  // transition finishes — not once for the whole wave.
  const scatterLandings = [];
  let scattersLanded = 0;
  for (let row = GRID_ROWS - 1; row >= 0; row--) {
    const rowOrderIndex = GRID_ROWS - 1 - row;
    for (let col = 0; col < GRID_COLS; col++) {
      const info = cellInfos[row * GRID_COLS + col];
      const delay = rowOrderIndex * ROW_STAGGER_MS + col * REEL_STAGGER_MS;
      setTimeout(() => {
        info.cell.style.transition = '';
        info.cell.style.top = `${rowTop(row)}px`;
        setTimeout(() => playLandBounce(info), CASCADE_DROP_MS);
      }, delay);
      if (info.symbol === 'scatter') {
        scatterLandings.push(
          new Promise((resolve) => {
            setTimeout(() => {
              // two scatters down: the hero leans in for the third
              scattersLanded += 1;
              if (scattersLanded === 2) setHeroMood('anticipation');
              playScatterLanding(info).then(resolve);
            }, delay + CASCADE_DROP_MS);
          }),
        );
      }
    }
  }
  // The landing flourish is always primary: if this same grid also has a win,
  // playAvalanche's next step is celebrateStep, which must never start while a
  // scatter is still playing its landing.
  await Promise.all([wait(SPIN_START_WAVE_MS), ...scatterLandings]);
}

function revealScatterLandings() {
  for (const info of cellInfos) {
    if (info && info.symbol === 'scatter') playScatterLanding(info);
  }
}

// The SCATTER's Spine 'landing' right after it stops (then its idle loop) — Spine only, no CSS;
// without Spine the tile just sits there for the same beat.
function playScatterLanding(info) {
  const h = window.UXFX && window.UXFX.symbolLanding;
  let ms = null;
  try { ms = h ? h(info.cell, info.symbol) : null; } catch (err) { console.warn('fx landing', err); }
  return wait(ms == null ? WIN_PULSE_MS : ms);
}

// Free spins trigger/retrigger celebration: pulses every scatter on the board —
// awaited, unlike revealScatterLandings, so app.js can hold off switching into
// bonus mode until it's done. Scans the *current* cells, which by then already
// reflect the post-cascade grid the backend's own trigger check read, so a
// scatter that only appeared via a refill is covered too.
async function playScatterTriggerCelebration() {
  const scatterInfos = cellInfos.filter((info) => info && info.symbol === 'scatter');
  if (scatterInfos.length === 0) return;
  Sound.playSfx('scatterWin');
  await Promise.all(scatterInfos.map((info) => {
    const clip = symbolClip(info);
    return clip ? withTimeout(playSymbolClip(info, clip), clip.ms + 1000) : withTimeout(playWinPulse(info));
  }));
}

// The little squash-and-settle a symbol does as it lands on its cell.
// Off: symbols only animate in Spine now (the landing squash was CSS).
function playLandBounce() {}

// The beat a cell's win takes when it has no Spine clip (WebGL missing / art not loaded):
// the CSS pulse that stood in for the clip is gone — symbols only animate in Spine — so this
// is just the timing.
function playWinPulse(info) {
  fx('win', info);
  return wait(WIN_PULSE_MS);
}

// Dev-only: click a resting cell to loop-preview its win pulse. Not used by the
// real cascade flow, which calls playWinPulse directly.
function previewSymbolWin(info) {
  if (info.winLoopTimeout) {
    clearTimeout(info.winLoopTimeout);
    info.winLoopTimeout = null;
  }
  const token = (info.winToken = (info.winToken || 0) + 1);
  const playOnce = () => {
    const clip = symbolClip(info);
    (clip ? playSymbolClip(info, clip).then(() => { info.img.style.visibility = ''; startSymbolIdle(info); }) : playWinPulse(info)).then(() => {
      if (token !== info.winToken) return;
      info.winLoopTimeout = setTimeout(() => {
        info.winLoopTimeout = null;
        playOnce();
      }, WIN_LOOP_PAUSE_MS);
    });
  };
  playOnce();
}

function setCellDimmed(info, dimmed) {
  info.cell.classList.toggle('is-dimmed', dimmed);
}

// --- Hero -------------------------------------------------------------------
//
// The Santa unicorn in his armchair. Static art with CSS moods (see .hero in
// the stylesheet) — 'idle' is the resting loop, 'cheer' plays while a win is
// being celebrated. Every cheer is self-cancelling: a later win restarts the
// timer rather than stacking, so he always lands back on idle.
let heroMoodTimeout = null;

let heroMoodNow = 'idle';
function setHeroMood(mood, holdMs = 0) {
  const hero = document.getElementById('hero');
  if (!hero) return;
  heroMoodNow = mood;
  if (heroMoodTimeout) {
    clearTimeout(heroMoodTimeout);
    heroMoodTimeout = null;
  }
  hero.classList.toggle('is-cheer', mood === 'cheer');
  fx('hero', mood);
  if (mood !== 'idle' && holdMs > 0) {
    heroMoodTimeout = setTimeout(() => {
      heroMoodTimeout = null;
      hero.classList.remove('is-cheer');
      heroMoodNow = 'idle';
      fx('hero', 'idle');
    }, holdMs);
  }
}

// --- Explosions -------------------------------------------------------------
//
// Every burst is the symbol's own Spine clip (symfx.js). Resolves when it has played out, so the
// caller can sequence the drop after it.

function spawnBoom(info, { bomb = false } = {}) {
  // Spine only: a cell caught in a blast (or a win without its own clip) bursts with its own
  // clip, started right before the burst; no clip -> the tile just goes.
  fx('boom', info, bomb);
  const h = window.UXFX && window.UXFX.symbol;
  let clip = null;
  try { clip = h ? h(info.cell, info.symbol, { fromBurst: true }) : null; } catch (err) { clip = null; }
  info.img.style.visibility = 'hidden';
  if (!clip) return wait(bomb ? BOMB_BOOM_MS : BOOM_MS);
  return wait(clip.ms).then(() => clip.drop());
}

// --- Cascade-banner (per-step "xN" + step win amount) ----------------------

function showCascadeBanner(multiplier, amount) {
  document.getElementById('cascadeBannerMult').textContent = `x${multiplier}`;
  document.getElementById('cascadeBannerWin').textContent = Number(amount).toLocaleString('en-US');
  document.getElementById('cascadeBanner').classList.add('is-visible');
}

function hideCascadeBanner() {
  document.getElementById('cascadeBanner').classList.remove('is-visible');
}

// --- Multi counter ----------------------------------------------------------
//
// Base game: this spin's running cascade multiplier, reset to x1 every spin.
// Free spins: the session-wide token accumulator (FeatureOut.multiplier), set
// once per spin from the server response (applySpinResult in app.js).

function currentMode() {
  return document.getElementById('screen').dataset.mode || 'base';
}

function updateMultiCounter(value) {
  const el = document.getElementById('multiCounterValue');
  if (!el) return;
  el.textContent = `x${value}`;
  const badge = document.getElementById('multiCounter');
  if (badge) {
    badge.classList.remove('is-hit');
    void badge.offsetWidth;
    badge.classList.add('is-hit');
  }
}

// --- Last wins + spin win --------------------------------------------------
//
// Last wins: the three plates left of the reels, newest on top — one row per
// winning combination as it is paid (count · symbol · amount incl. the step's
// multiplier). Kept across spins; empty plates until the first win.
// Spin win: the running win of the current spin over the frame (the PSB's
// "1 000 000"), zeroed when a spin starts.
const LAST_WINS_MAX = 3;
const LAST_WIN_ROW_STEP = 49; // PSB: rows at 460 / 509 / 558
const lastWins = [];

function renderLastWins(fresh = false) {
  const box = document.getElementById('lastWins');
  if (!box) return;
  box.innerHTML = '';
  for (let i = 0; i < LAST_WINS_MAX; i++) {
    const entry = lastWins[i];
    const row = document.createElement('div');
    row.className = `last-win${fresh && i === 0 && entry ? ' is-new' : ''}`;
    row.style.top = `${i * LAST_WIN_ROW_STEP}px`;
    const plate = document.createElement('img');
    plate.className = 'last-win__plate';
    plate.src = `${ASSET_ROOT}/img/lastwin_row.png`;
    plate.alt = '';
    row.appendChild(plate);
    if (entry) {
      const count = document.createElement('span');
      count.className = 'last-win__count';
      count.textContent = entry.count;
      const icon = document.createElement('img');
      icon.className = 'last-win__icon';
      icon.src = symbolSrc(entry.symbol);
      icon.alt = entry.symbol;
      const amount = document.createElement('span');
      amount.className = 'last-win__amount';
      amount.textContent = `${entry.currency} ${Number(entry.amount).toLocaleString('en-US')}`.trim();
      row.append(count, icon, amount);
    }
    box.appendChild(row);
  }
  // Amounts run to seven digits here ("FUN 1,000,000") — shrink a line until
  // it fits its plate (offsetWidth: layout px, unaffected by the stage scale).
  for (const el of box.querySelectorAll('.last-win__amount')) {
    let size = 20;
    while (el.scrollWidth > el.clientWidth && size > 9) {
      size -= 1;
      el.style.fontSize = `${size}px`;
    }
  }
}

function pushLastWins(step) {
  // app.js's top-level `gameState` (a shared global binding, not a window prop)
  const currency = typeof gameState !== 'undefined' ? gameState.currency : '';
  for (const win of step.wins) {
    lastWins.unshift({
      count: win.count,
      symbol: win.symbol,
      amount: win.amount * (step.step_multiplier || 1),
      currency,
    });
  }
  lastWins.length = Math.min(lastWins.length, LAST_WINS_MAX);
  if (step.wins.length) renderLastWins(true);
}

let spinWinTotal = 0;
function setSpinWin(value) {
  spinWinTotal = value;
  const el = document.getElementById('spinWin');
  if (!el) return;
  // only a real win shows: a 0 (new spin, no win yet) hides the amount
  el.hidden = !(Number(value) > 0);
  if (!el.hidden) el.textContent = Number(value).toLocaleString('en-US').replace(/,/g, ' ');
}

// --- One cascade step -------------------------------------------------------
//
// step (CascadeStepOut): { wins, step_multiplier, step_win, grid_after,
// tokens_consumed, bombs_detonated }. grid_after is already the post-collapse
// grid computed server-side; this only animates the transition to it.

function collectStepRemovals(step) {
  const removedByCol = new Map(); // col -> Set(row)
  const mark = (row, col) => {
    if (!removedByCol.has(col)) removedByCol.set(col, new Set());
    removedByCol.get(col).add(row);
  };
  for (const win of step.wins) {
    for (const pos of win.positions) mark(pos.row, pos.col);
  }
  for (const tok of step.tokens_consumed) mark(tok.row, tok.col);
  for (const bomb of step.bombs_detonated) {
    for (const pos of bomb.cleared) mark(pos.row, pos.col);
  }
  return removedByCol;
}

async function celebrateStep(step, removedByCol) {
  const winInfos = [];
  for (const win of step.wins) {
    for (const pos of win.positions) {
      const info = cellInfos[pos.row * GRID_COLS + pos.col];
      if (info) winInfos.push(info);
    }
  }
  const bombInfos = [];
  for (const bomb of step.bombs_detonated) {
    const info = cellInfos[bomb.row * GRID_COLS + bomb.col];
    if (info) bombInfos.push(info);
  }

  for (const info of cellInfos) {
    if (!info) continue;
    const removed = removedByCol.get(info.col);
    setCellDimmed(info, !(removed && removed.has(info.row)));
  }

  // A removed (non-token) cell pulses, then the instant that ends both its art
  // and the cell go invisible and the explosion plays on the empty cell.
  let winBoomPlayed = false;
  const winThenExplode = async (info) => {
    const clip = symbolClip(info);
    if (clip) {
      // the Spine clip carries its own burst; the WIN_Boom lands on it
      await withTimeout(playSymbolClip(info, clip, () => {
        if (!winBoomPlayed) {
          winBoomPlayed = true;
          Sound.playSfx('winBoom');
        }
      }), clip.ms + 1000);
      return;
    }
    await withTimeout(playWinPulse(info));
    info.img.style.visibility = 'hidden';
    // One WIN_Boom per step, no matter how many cells clear at once.
    if (!winBoomPlayed) {
      winBoomPlayed = true;
      Sound.playSfx('winBoom');
    }
    await withTimeout(spawnBoom(info));
  };

  // Multiplier tokens get their own choreography: they pulse, then fly to the
  // multiplier badge — no explosion. The cell itself still fades out afterwards
  // via fadeOutRemoved; this only drives the flying ghost clone.
  const tokenThenFly = async (info, onArrive) => {
    const clip = symbolClip(info);
    if (clip) await withTimeout(playSymbolClip(info, clip), clip.ms + 1000);
    else await withTimeout(playWinPulse(info));
    await flyTokenToBadge(info);
    onArrive();
  };

  const winPromise = (async () => {
    if (winInfos.length === 0 && step.tokens_consumed.length === 0) return;
    await wait(WIN_LANDING_DELAY_MS);
    Sound.playSfx('smallWin');
    showCascadeBanner(step.step_multiplier, step.step_win);
    pushLastWins(step);
    setSpinWin(spinWinTotal + (step.step_win || 0));
    // He cheers for as long as this step's celebration runs, then drops back to
    // idle on his own (the hold is generous — a long chain of clips and
    // explosions still ends inside it, and the next step just restarts it).
    setHeroMood('cheer', 4000);

    // The badge reveals this step's multiplier progressively, as each token
    // actually *arrives*: it starts from the step's trail baseline
    // (step_multiplier minus this step's own token values) and adds each value
    // in on landing, so once every token has arrived it reads exactly
    // step.step_multiplier.
    const tokenSum = step.tokens_consumed.reduce((sum, tok) => sum + tok.value, 0);
    let runningMultiplier = step.step_multiplier - tokenSum;
    if (currentMode() === 'base') updateMultiCounter(runningMultiplier);

    const chains = winInfos.map(winThenExplode);
    for (const tok of step.tokens_consumed) {
      const info = cellInfos[tok.row * GRID_COLS + tok.col];
      if (!info) continue;
      chains.push(
        tokenThenFly(info, () => {
          runningMultiplier += tok.value;
          if (currentMode() === 'base') updateMultiCounter(runningMultiplier);
        }),
      );
    }

    await Promise.all(chains);
  })();

  // Bomb: sits still for BOMB_PRE_EXPLODE_MS after landing, then plays its own
  // wind-up alone on its cell; only once every bomb has finished arming does the
  // blast happen — every cell in the blast radius (bomb.cleared already includes
  // the bomb's own position) loses its art and gets the bomb explosion at the
  // same moment. Independent of whether anything else won this step; runs
  // concurrently with winPromise and celebrateStep waits for both.
  const bombPromise = (async () => {
    if (bombInfos.length === 0) return;
    await wait(BOMB_PRE_EXPLODE_MS);

    // Spine rocket: its own clip shakes, burns the fuse and bursts; the blast hits the
    // other cleared cells at the burst moment.
    const bombClips = bombInfos.map((info) => [info, symbolClip(info)]);
    if (bombClips.every(([, c]) => c && c.boomMs != null)) {
      const burstMs = Math.max(...bombClips.map(([, c]) => c.boomMs));
      setTimeout(() => Sound.playSfx('bombExplode'), Math.max(0, burstMs - 150));
      const clipsDone = bombClips.map(([info, c]) => withTimeout(playSymbolClip(info, c), c.ms + 1000));
      await wait(burstMs);
      const blast = new Set();
      for (const bomb of step.bombs_detonated) {
        for (const pos of bomb.cleared) {
          const info = cellInfos[pos.row * GRID_COLS + pos.col];
          if (info && !bombInfos.includes(info)) blast.add(info);
        }
      }
      for (const info of blast) info.img.style.visibility = 'hidden';
      await Promise.all([...clipsDone, ...[...blast].map((info) => withTimeout(spawnBoom(info, { bomb: true })))]);
      return;
    }
    for (const [, c] of bombClips) if (c) c.drop();

    setTimeout(() => Sound.playSfx('bombExplode'), BOMB_SFX_AFTER_START_MS);

    await wait(BOMB_ARM_MS);

    const blastInfos = new Set();
    for (const bomb of step.bombs_detonated) {
      for (const pos of bomb.cleared) {
        const info = cellInfos[pos.row * GRID_COLS + pos.col];
        if (info) blastInfos.add(info);
      }
    }
    for (const info of blastInfos) info.img.style.visibility = 'hidden';
    await Promise.all([...blastInfos].map((info) => withTimeout(spawnBoom(info, { bomb: true }))));
  })();

  await Promise.all([winPromise, bombPromise]);
}

// Plain DOM ghost — the multiplier badge sits well outside the grid, so this is
// a viewport-space fly. Clones the token's art and animates it from the cell's
// screen rect to the badge's via .token-flight's own keyframes; the ghost only
// has to compute the travel distance and hand it over as CSS custom properties.
function flyTokenToBadge(info) {
  const badge = document.querySelector('.multi-counter');
  if (!badge) return Promise.resolve();
  Sound.playSfx('multiplierToken');

  const startRect = info.cell.getBoundingClientRect();
  const endRect = badge.getBoundingClientRect();
  const dx = endRect.left + endRect.width / 2 - (startRect.left + startRect.width / 2);
  const dy = endRect.top + endRect.height / 2 - (startRect.top + startRect.height / 2);

  const ghost = document.createElement('img');
  ghost.src = info.img.src;
  ghost.className = 'token-flight';
  ghost.style.left = `${startRect.left}px`;
  ghost.style.top = `${startRect.top}px`;
  ghost.style.width = `${startRect.width}px`;
  ghost.style.height = `${startRect.height}px`;
  // Ease-in feel: the 50% keyframe sits at 30% of the distance, so the second
  // half visibly covers more ground in the same time as the first.
  ghost.style.setProperty('--tf-mid-x', `${dx * 0.3}px`);
  ghost.style.setProperty('--tf-mid-y', `${dy * 0.3}px`);
  ghost.style.setProperty('--tf-end-x', `${dx}px`);
  ghost.style.setProperty('--tf-end-y', `${dy}px`);
  document.body.appendChild(ghost);

  return new Promise((resolve) => {
    const done = () => {
      ghost.remove();
      resolve();
    };
    ghost.addEventListener('animationend', done, { once: true });
    // Safety net: animationend can miss (element removed mid-flight, reduced
    // motion disabling animations) — a token's flight can never hang the round.
    setTimeout(done, TOKEN_FLIGHT_MS + 200);
  });
}

async function fadeOutRemoved(removedByCol) {
  for (const info of cellInfos) {
    if (!info) continue;
    const removed = removedByCol.get(info.col);
    if (removed && removed.has(info.row)) info.cell.classList.add('is-removing');
  }
  hideCascadeBanner();
  await wait(CASCADE_FADE_MS);
}

// Drops each affected column's survivors down into the gaps and refills the
// vacated top slots with grid_after's new draws — exactly collapse_and_refill's
// semantics, so a survivor's fall distance is the number of removed cells
// originally below it in that column, individually, not a uniform column shift.
async function dropAndRefillStep(removedByCol, gridAfter) {
  const tasks = [];
  for (const [col, removedRows] of removedByCol.entries()) {
    tasks.push(dropAndRefillColumn(col, removedRows, gridAfter.map((row) => row[col])));
  }
  await Promise.all(tasks);
}

async function dropAndRefillColumn(col, removedRows, targetColumn) {
  const numRemoved = removedRows.size;
  if (numRemoved === 0) return;

  const removedInfos = [...removedRows].map((r) => cellInfos[r * GRID_COLS + col]).filter(Boolean);
  const survivorRows = [];
  for (let r = 0; r < GRID_ROWS; r++) {
    if (!removedRows.has(r)) survivorRows.push(r);
  }

  const newColInfos = new Array(GRID_ROWS);
  survivorRows.forEach((origRow, rank) => {
    const finalRow = numRemoved + rank;
    const info = cellInfos[origRow * GRID_COLS + col];
    info.row = finalRow;
    info.cell.style.top = `${rowTop(finalRow)}px`;
    newColInfos[finalRow] = info;
  });

  const colEl = reelCols[col];
  for (let finalRow = 0; finalRow < numRemoved; finalRow++) {
    const info = createCellNode(col, finalRow, targetColumn[finalRow]);
    info.cell.style.transition = 'none';
    info.cell.style.top = `${rowTop(finalRow - numRemoved)}px`;
    colEl.appendChild(info.cell);
    void info.cell.offsetHeight; // reflow so the next `top` change transitions
    info.cell.style.transition = '';
    info.cell.style.top = `${rowTop(finalRow)}px`;
    newColInfos[finalRow] = info;
  }

  Sound.playSfx('cascadeDrop');
  await wait(CASCADE_DROP_MS);

  for (const info of removedInfos) info.cell.remove();
  for (let row = 0; row < GRID_ROWS; row++) {
    cellInfos[row * GRID_COLS + col] = newColInfos[row];
    const landed = newColInfos[row];
    if (landed && landed.row === row) playLandBounce(landed);
  }
}

async function playCascadeStep(step) {
  const removedByCol = collectStepRemovals(step);
  await celebrateStep(step, removedByCol);
  await fadeOutRemoved(removedByCol);
  await dropAndRefillStep(removedByCol, step.grid_after);
  for (const info of cellInfos) {
    if (info) setCellDimmed(info, false);
  }
  await wait(CASCADE_STEP_GAP_MS);
}

// Full round: paint the initial grid, then walk every cascade step in order
// (empty for a no-win spin). Returns the round's total win.
async function playAvalanche(data) {
  // The base game's running multiplier starts fresh every spin; free spins'
  // session accumulator is untouched here (set once from the server response
  // after this whole round finishes — applySpinResult).
  if (currentMode() === 'base') updateMultiCounter(1);
  setHeroMood('idle'); // last spin's cheer never carries into this one
  setSpinWin(0);
  await spinStartTransition(data.grid);

  const steps = (data.avalanche && data.avalanche.steps) || [];
  for (const step of steps) {
    await playCascadeStep(step);
  }
  if (heroMoodNow === 'anticipation') setHeroMood('idle');
  return (data.avalanche && data.avalanche.total_win) || 0;
}

const INLINE_WIN_AMOUNT_HOLD_MS = 1800;
let inlineWinAmountTimeout = null;

function showInlineWinAmount(amount) {
  const el = document.getElementById('reelWinAmount');
  if (!el) return;
  if (inlineWinAmountTimeout) {
    clearTimeout(inlineWinAmountTimeout);
    inlineWinAmountTimeout = null;
  }
  el.dataset.amount = Number(amount).toLocaleString('en-US');
  el.classList.add('is-visible');
  inlineWinAmountTimeout = setTimeout(() => {
    inlineWinAmountTimeout = null;
    el.classList.remove('is-visible');
  }, INLINE_WIN_AMOUNT_HOLD_MS);
}

// --- Screen dim / free spins mode ------------------------------------------

let dimActiveCount = 0;
let opaqueDimActiveCount = 0;

function pushScreenDim(opaque = false) {
  dimActiveCount += 1;
  document.getElementById('screenDim').classList.add('is-active');
  if (opaque) {
    opaqueDimActiveCount += 1;
    document.getElementById('screenDim').classList.add('is-opaque');
  }
}

function popScreenDim(opaque = false) {
  dimActiveCount = Math.max(0, dimActiveCount - 1);
  if (dimActiveCount === 0) document.getElementById('screenDim').classList.remove('is-active');
  if (opaque) {
    opaqueDimActiveCount = Math.max(0, opaqueDimActiveCount - 1);
    if (opaqueDimActiveCount === 0) document.getElementById('screenDim').classList.remove('is-opaque');
  }
}

async function withScreenDim(mutateFn, { opaque = false } = {}) {
  pushScreenDim(opaque);
  await wait(DIM_TRANSITION_MS);
  try {
    await mutateFn();
  } finally {
    popScreenDim(opaque);
  }
}

// How long the "you won the bonus" popup holds on the blackout before the bonus
// screen is revealed behind it (product: ~3s of popup, then reveal).
const BONUS_INTRO_HOLD_MS = 3000;

// The base -> free-spins moment: black the screen out, play bonusSpinsWin over
// the black, swap the bonus screen in behind the still-opaque black, then lift
// the blackout to reveal it. Shared by the real scatter trigger (app.js) and the
// dev mode toggle, since both enter the bonus through setFreeSpinsMode.
// Then the screen is gift-wrapped (js/uniqorn-christmas/giftwrap.js): the bonus screen goes
// in and the blackout lifts while the paper covers everything, and the paper tears open on it.
async function enterBonusTransition(amount = 0) {
  pushScreenDim(true);
  await wait(DIM_TRANSITION_MS);
  Sound.playSfx('fsWin');
  await playPopupSequence('bonusSpinsWin', amount, BONUS_INTRO_HOLD_MS, { ownDim: false });
  if (window.UXFX && UXFX.giftWrap) {
    // the bonus screen goes up under the paper and starts its intro as the paper tears; play
    // begins once it is tapped away (js/uniqorn-christmas/screensfx.js)
    let bonusScreen = null;
    try {
      await UXFX.giftWrap(() => {
        applyModeScreen('freespins');
        popScreenDim(true);
        if (UXFX.showScreen) bonusScreen = UXFX.showScreen('bonus', { spins: amount, delayMs: 380 });
      });
      if (bonusScreen) await bonusScreen;
    } finally {
      if (document.getElementById('screen').dataset.mode !== 'freespins') {
        applyModeScreen('freespins');
        popScreenDim(true);
      }
    }
    return;
  }
  applyModeScreen('freespins');
  await wait(DIM_TRANSITION_MS);
  popScreenDim(true);
}

function applyModeScreen(next) {
  document.getElementById('screen').dataset.mode = next;
  updateBgForLayout(); // the bonus level has its own room
}

function setFreeSpinsMode(active, amount = 0) {
  const screen = document.getElementById('screen');
  const next = active ? 'freespins' : 'base';
  if (screen.dataset.mode === next) return Promise.resolve();

  Sound.playMusic(next === 'freespins' ? 'bonus' : 'base');

  if (next === 'freespins') return enterBonusTransition(amount);

  // back to the base game: the bonus screen is wrapped up and opens on the base one
  if (window.UXFX && UXFX.giftWrap) {
    return UXFX.giftWrap(() => applyModeScreen(next)).catch(() => applyModeScreen(next));
  }

  return withScreenDim(
    async () => {
      applyModeScreen(next);
      await wait(DIM_TRANSITION_MS);
    },
    { opaque: true },
  );
}

// --- Popups -----------------------------------------------------------------
//
// Built fresh per showing rather than kept around: a popup is on screen for a
// couple of seconds a few times a session, so there is nothing to cache, and a
// node that isn't in the DOM can't leave a stale amount behind.
function placeRect(el, rect) {
  el.style.left = `${rect[0] * 100}%`;
  el.style.top = `${rect[1] * 100}%`;
  el.style.width = `${(rect[2] - rect[0]) * 100}%`;
  el.style.height = `${(rect[3] - rect[1]) * 100}%`;
}

function popupShell(cfg) {
  const root = document.createElement('div');
  root.className = `game-popup is-plate-${cfg.plate}`;
  root.style.setProperty('--popup-w', cfg.w);
  root.style.setProperty('--popup-w-mob', cfg.wMob);
  if (isMobileLayout()) root.classList.add('is-mobile');
  // the plate's Spine (js/uniqorn-christmas/popupfx.js) brings its own rays and light
  const spine = !!(window.UXFX && UXFX.popupReady && UXFX.popupReady(cfg.plate));
  if (spine) root.classList.add('is-spine');
  if (cfg.rays && !spine) {
    for (const kind of ['glow', 'star']) {
      const rays = document.createElement('img');
      rays.className = `game-popup__rays is-${kind}`;
      rays.src = `${ASSET_ROOT}/popups/rays_${kind}.png`;
      rays.alt = '';
      root.appendChild(rays);
    }
  }
  const art = document.createElement('img');
  art.className = 'game-popup__art';
  art.src = popupPlateSrc(cfg.plate);
  art.alt = '';
  root.appendChild(art);
  return root;
}

function popupText(root, rect, text, { count = false } = {}) {
  const el = document.createElement('div');
  el.className = `game-popup__text${count ? ' is-count' : ''}`;
  placeRect(el, rect);
  el.textContent = text;
  root.appendChild(el);
  return el;
}

// The PSB writes amounts as "1 000 000 USD": space-grouped, currency after.
function formatPopupMoney(amount) {
  const currency = typeof gameState !== 'undefined' ? gameState.currency : '';
  return `${Number(amount).toLocaleString('en-US').replace(/,/g, ' ')} ${currency}`.trim();
}

function buildPopupNode(key, amount) {
  const cfg = POPUP_CONFIG[key];
  const root = popupShell(cfg);
  popupText(root, cfg.text, cfg.count ? String(amount) : formatPopupMoney(amount), { count: cfg.count });
  return root;
}

// Every text box starts at its rect's full height and shrinks until the
// line fits the rect's width (amounts run from "7" to "1,234,567").
// offsetWidth/clientWidth, not rects: this runs while the popup is still
// scaled to 0.7 by its enter transition.
function fitPopupText(node) {
  for (const el of node.querySelectorAll('.game-popup__text')) {
    // Spin counts are single digits on a tall panel: let them overshoot the
    // rect the baked digit had, as the PSB's own digit does.
    let size = el.clientHeight * (el.classList.contains('is-count') ? 1.5 : 1);
    el.style.fontSize = `${size}px`;
    const probe = document.createElement('span');
    probe.textContent = el.textContent;
    el.textContent = '';
    el.appendChild(probe);
    for (let i = 0; i < 30 && probe.offsetWidth > el.clientWidth * 0.96 && size > 6; i += 1) {
      size *= 0.93;
      el.style.fontSize = `${size}px`;
    }
    el.textContent = probe.textContent;
  }
}

// The plate's Spine skeleton, if it can be had within `ms` (else the flat PNG + CSS).
function popupSpineReady(plate, ms = 700) {
  if (!window.UXFX || !UXFX.popupLoad) return Promise.resolve();
  return Promise.race([UXFX.popupLoad(plate), wait(ms)]);
}

// Starts the plate's Spine on a popup node that went .is-in; null when it is the flat PNG.
function showPopupSpine(node, plate) {
  if (!node.classList.contains('is-spine') || !UXFX.popupShow) return null;
  return UXFX.popupShow(node, plate);
}

function whenArtReady(node, fn) {
  const art = node.querySelector('.game-popup__art');
  if (!art || art.complete) fn();
  else art.addEventListener('load', fn, { once: true });
}

// Core popup lifecycle (in -> hold -> out). The returned promise resolves only
// once the popup has FULLY played out, so a caller can sequence work after it.
// `ownDim` lets a caller that already owns the screen dim (the bonus intro
// above) borrow the popup without it pushing/popping its own dim.
function playPopupSequence(key, amount = 0, holdMs = 2500, { ownDim = true, opaque = false } = {}) {
  if (!POPUP_CONFIG[key]) return Promise.resolve();

  return new Promise((resolve) => {
    // Every exit goes through ONE finish(), guaranteed to run — on the normal
    // path, on any error, and on a safety timeout. The dim goes up before the
    // popup is built, so anything that throws in between must not be able to
    // leave the screen dimmed forever with no popup on it.
    let node = null;
    let spine = null;
    let dimmed = false;
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      clearTimeout(safetyTimer);
      if (spine) spine.drop();
      if (node) node.remove();
      if (Sound.stopSfx) for (const k of POPUP_FANFARES) Sound.stopSfx(k, 600);
      if (Sound.duckMusic) Sound.duckMusic(1, 800);
      if (dimmed) popScreenDim(opaque);
      resolve();
    };
    const safetyTimer = setTimeout(finish, holdMs + 8000);

    (async () => {
      Sound.playSfx('popupOpen');
      if (Sound.duckMusic) Sound.duckMusic(0.3, 300); // the music steps back under the fanfare
      const ready = popupSpineReady(POPUP_CONFIG[key].plate);
      if (ownDim) {
        pushScreenDim(opaque);
        dimmed = true;
        await wait(DIM_TRANSITION_MS);
      }
      await ready;

      node = buildPopupNode(key, amount);
      document.getElementById('screen').appendChild(node);
      whenArtReady(node, () => fitPopupText(node));
      void node.offsetWidth; // commit the pre-enter state before transitioning
      node.classList.add('is-in');
      spine = showPopupSpine(node, POPUP_CONFIG[key].plate);
      fx('popup', key);

      await wait(POPUP_ENTER_MS + holdMs);
      Sound.playSfx('popupClose');
      node.classList.remove('is-in');
      node.classList.add('is-out');
      if (spine) await spine.end();
      else await wait(POPUP_EXIT_MS);
      finish();
    })().catch((err) => {
      console.error(`popup "${key}" failed — closing it so the screen isn't left dimmed:`, err);
      finish();
    });
  });
}

// The fanfares (sound/uniqorn-christmas/WIN_*) run 8-15 s: the pricier popups hold a little
// longer, and whatever is left of the fanfare fades out as the popup closes.
const POPUP_HOLD_MS = { bigWin: 3500, megaWin: 4000, epicWin: 4500, bonusSpinsTotalWin: 4000 };
function playPopup(key, amount = 0, holdMs = POPUP_HOLD_MS[key] || 2500) {
  return playPopupSequence(key, amount, holdMs, { ownDim: true });
}
const POPUP_FANFARES = ['bigWin', 'megaWin', 'epicWin', 'fsWin', 'bonusTotalWin'];

// --- Buy Bonus confirm dialog ------------------------------------------------

// The Buy Bonus sign opens this dialog first: the designer's "Buy bonus spins"
// plate with the spins count in its panel, the price under it, and invisible
// buttons over the plate's own baked ✗ / ✓. Resolves true on ✓; false on ✗,
// a tap on the backdrop or Escape. When the balance can't cover even the
// lowest bet's price the ✓ is greyed out and only ✗ closes.
// `quote` is BuyBonus.quote()'s result (js/buy-bonus.js).
let buyDialogOpen = false;

function openBuyBonusDialog({ spins, quote, prevBet, currency = '' }) {
  if (buyDialogOpen) return Promise.resolve(false);
  buyDialogOpen = true;
  const fmt = (n) => Number(n).toLocaleString('en-US').replace(/,/g, ' ');
  const cfg = POPUP_CONFIG.buyFreeSpins;

  return new Promise((resolve) => {
    const overlay = document.createElement('div');
    overlay.className = 'buy-dialog';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', 'Buy bonus spins');

    const node = popupShell(cfg);
    let spine = null;
    node.classList.add('buy-popup');
    popupText(node, cfg.text, String(spins), { count: true });
    popupText(node, BUY_PRICE_RECT, quote.affordable ? formatPopupMoney(quote.cost) : 'NOT ENOUGH BALANCE');
    // The buy is priced at the highest bet the balance covers — say so when
    // that moves the player's bet (or what the cheapest buy would cost).
    let note = '';
    if (!quote.affordable) note = `PRICE ${formatPopupMoney(quote.cost)}`;
    else if (quote.lowered) note = `BET ${fmt(prevBet)} → ${fmt(quote.bet)}`;
    if (note) popupText(node, BUY_NOTE_RECT, note).classList.add('is-note');

    const button = (rect, label, result, disabled = false) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `buy-popup__btn${disabled ? ' is-disabled' : ''}`;
      btn.dataset.action = result ? 'buy-confirm' : 'buy-cancel';
      btn.setAttribute('aria-label', label);
      btn.disabled = disabled;
      placeRect(btn, rect);
      btn.addEventListener('click', (event) => {
        event.stopPropagation();
        close(result);
      });
      node.appendChild(btn);
      return btn;
    };
    button(BUY_CANCEL_RECT, 'Cancel', false);
    const confirmBtn = button(BUY_CONFIRM_RECT, 'Buy', true, !quote.affordable);
    overlay.appendChild(node);

    let closed = false;
    const onKey = (event) => {
      if (event.key === 'Escape') close(false);
    };
    function close(result) {
      if (closed) return;
      closed = true;
      document.removeEventListener('keydown', onKey);
      Sound.playSfx(result ? 'click' : 'popupClose');
      node.classList.remove('is-in');
      node.classList.add('is-out');
      popScreenDim();
      buyDialogOpen = false;
      if (spine) spine.end().then(() => overlay.remove());
      else setTimeout(() => overlay.remove(), POPUP_EXIT_MS);
      resolve(result);
    }
    overlay.addEventListener('click', (event) => {
      if (event.target === overlay) close(false);
    });
    document.addEventListener('keydown', onKey);

    try {
      Sound.playSfx('popupOpen');
      pushScreenDim();
      document.getElementById('screen').appendChild(overlay);
      whenArtReady(node, () => fitPopupText(node));
      void node.offsetWidth; // commit the pre-enter state before transitioning
      node.classList.add('is-in');
      spine = showPopupSpine(node, cfg.plate);
      if (!confirmBtn.disabled) confirmBtn.focus({ preventScroll: true });
    } catch (err) {
      console.error('buy dialog failed to open:', err);
      overlay.remove();
      close(false);
    }
  });
}

// --- Dev panel --------------------------------------------------------------

function setupDevPanel() {
  const toggleBtn = document.getElementById('devToggle');
  if (!toggleBtn) return; // the old button row is gone: the DEV pult (js/uniqorn-christmas/dev.js) replaced it
  toggleBtn.addEventListener('click', () => {
    const next = document.getElementById('screen').dataset.mode === 'base' ? 'freespins' : 'base';
    setFreeSpinsMode(next === 'freespins', 7); // demo spins count for the intro popup
    toggleBtn.textContent = `mode: ${next}`;
  });

  document.querySelectorAll('[data-popup]').forEach((btn) => {
    btn.addEventListener('click', () => playPopup(btn.dataset.popup, 12345));
  });

  const boomBtn = document.getElementById('devBoom');
  if (boomBtn) {
    boomBtn.addEventListener('click', async () => {
      const picks = cellInfos.filter(Boolean).slice(6, 12);
      await Promise.all(picks.map(async (info) => {
        await playWinPulse(info);
        info.img.style.visibility = 'hidden';
        await spawnBoom(info, { bomb: info.symbol === 'bomb' });
        info.img.style.visibility = '';
      }));
    });
  }
}

// --- Layout -----------------------------------------------------------------
//
// #stage is the PSB frame (desktop 1932x940, portrait 780x1416), scaled as one
// piece: desktop fits the 1612px safe area the PSB marks (the 160px side bands
// may crop on narrow screens), portrait fits 780x1216 (the 100px top/bottom
// bands may crop on short phones). Centred; the blurred .bg-fill covers what
// is left around it.
const DESIGN = {
  desktop: { w: 1932, h: 940, safeW: 1612, safeH: 940 },
  mobile: { w: 780, h: 1416, safeW: 780, safeH: 1216 },
};

function isMobileLayout() {
  return window.matchMedia('(orientation: portrait)').matches;
}

function updateStageScale() {
  const screenEl = document.getElementById('screen');
  const vw = screenEl.clientWidth || document.documentElement.clientWidth;
  const vh = screenEl.clientHeight || document.documentElement.clientHeight;
  const d = isMobileLayout() ? DESIGN.mobile : DESIGN.desktop;
  const scale = Math.min(vw / d.safeW, vh / d.safeH);
  const root = document.documentElement.style;
  root.setProperty('--stage-scale', String(scale));
  root.setProperty('--stage-x', `${(vw - d.w * scale) / 2}px`);
  root.setProperty('--stage-y', `${(vh - d.h * scale) / 2}px`);
  readCellDims();
}

// One room for both modes (the PSB's bonus group is empty) — the free spins
// tint it in CSS. Separate files per device, like the frame.
function bgSrcFor() {
  // the bonus level has its own room (the designer's aurora room, img/uniqorn-christmas/bonus/)
  const screen = document.getElementById('screen');
  if (screen && screen.dataset.mode === 'freespins') {
    return `${ASSET_ROOT}/bonus/${isMobileLayout() ? 'bg_mob.jpg' : 'bg_desk.jpg'}`;
  }
  // mobile: bg_mob_ext.jpg = the PSB room + ~200px of outpainted ceiling / floor each side, so tall
  // phones see the room, not the blurred fill (scripts/uniqorn_christmas_bg_mob_ext.py)
  return `${ASSET_ROOT}/img/${isMobileLayout() ? 'bg_mob_ext.jpg?v=2' : 'bg_desk.jpg'}`;
}

function frameSrcFor() {
  return `${ASSET_ROOT}/img/${isMobileLayout() ? 'frame_mob.png' : 'frame_desk.png'}`;
}

function updateBgForLayout() {
  const src = bgSrcFor();
  for (const id of ['bgLayer', 'bgFill']) {
    const el = document.getElementById(id);
    if (el && !el.src.endsWith(src)) el.src = src;
  }
  const frameEl = document.getElementById('frameLayer');
  if (frameEl && !frameEl.src.endsWith(frameSrcFor())) frameEl.src = frameSrcFor();
}

let lastMobile = null;

function handleResize() {
  updateStageScale();
  const nowMobile = isMobileLayout();
  if (nowMobile !== lastMobile) {
    lastMobile = nowMobile;
    // Device flipped: both the background art and the cell geometry differ per
    // device, so reload the bg and rebuild the grid at the new cell size.
    updateBgForLayout();
    renderInitialGrid(currentGrid());
  }
}

// The grid as it currently stands on screen — used when the layout flips and
// the cells have to be rebuilt at the other device's cell size.
function currentGrid() {
  const grid = [];
  for (let row = 0; row < GRID_ROWS; row++) {
    const cols = [];
    for (let col = 0; col < GRID_COLS; col++) {
      const info = cellInfos[row * GRID_COLS + col];
      cols.push(info ? info.symbol : SYMBOL_LAYOUT[row][col]);
    }
    grid.push(cols);
  }
  return grid;
}

// --- Boot preloader --------------------------------------------------------
// Decode every symbol PNG, both backgrounds and the popup plaques, and warm the
// SFX buffers, all behind the progress overlay driven by js/preloader.js. Every
// task resolves (errors swallowed) and the whole thing is capped by a timeout,
// so nothing can strand the overlay.
const PRELOAD_TIMEOUT_MS = 12000;

function preloadImage(src) {
  const img = new Image();
  img.src = src;
  return img.decode ? img.decode() : new Promise((res) => {
    img.onload = res;
    img.onerror = res;
  });
}

function preloadAssets() {
  const P = window.Preloader;
  const track = (promise) => {
    if (P) P.add(1);
    return Promise.resolve(promise)
      .catch(() => {})
      .finally(() => { if (P) P.step(); });
  };

  const tasks = [];
  for (const code of SYMBOL_CODES) tasks.push(track(preloadImage(symbolSrc(code))));
  for (const cfg of Object.values(POPUP_CONFIG)) tasks.push(track(preloadImage(popupPlateSrc(cfg.plate))));
  for (const name of ['santa_asleep.png', 'table.png', 'logo.png', 'plate_counter.png', 'buy_bonus.png',
    'lastwin_row.png', isMobileLayout() ? 'frame_mob.png' : 'frame_desk.png']) {
    tasks.push(track(preloadImage(`${ASSET_ROOT}/img/${name}`)));
  }
  tasks.push(track(preloadImage(`${ASSET_ROOT}/popups/rays_glow.png`)));
  tasks.push(track(preloadImage(`${ASSET_ROOT}/popups/rays_star.png`)));
  tasks.push(track(preloadImage(bgSrcFor())));
  tasks.push(track(document.fonts ? document.fonts.load('40px "BOLTZZ Sans"') : null));
  tasks.push(track(document.fonts ? document.fonts.load('40px "Grinched"') : null));
  for (const p of Sound.preloadPromises || []) tasks.push(track(p));

  return Promise.race([Promise.all(tasks), wait(PRELOAD_TIMEOUT_MS)]);
}

async function init() {
  await SlotCalibration.load(); // must resolve before createCellNode's applyStaticContentOffset
  Sound.playMusic('base');
  lastMobile = isMobileLayout();
  updateStageScale();
  updateBgForLayout();
  window.addEventListener('resize', handleResize);
  // Some embeddings (the in-app browser pane) report a transient portrait /
  // zero-size viewport on the very first layout pass, then settle without
  // firing a clean resize — re-sync shortly after boot.
  setTimeout(() => {
    lastMobile = isMobileLayout();
    updateStageScale();
    updateBgForLayout();
  }, 250);

  setupDevPanel();

  await preloadAssets();
  renderInitialGrid(SYMBOL_LAYOUT);
  renderLastWins();

  if (window.Preloader) window.Preloader.done();
  // the feature (preview) screen over the game, until a tap (js/uniqorn-christmas/screensfx.js)
  if (window.UXFX && UXFX.showScreen && !new URLSearchParams(location.search).has('nofs')) UXFX.showScreen('feature');

  // A getter, not a snapshot: buildReelGrid REASSIGNS cellInfos on every spin,
  // so handing out the array captured at boot would leave dev tooling (Anim Lab,
  // console pokes) holding cells that were detached from the document spins ago
  // — they still look like real nodes, they just have no layout and nothing
  // rendered on them ever shows up.
  window.__slot = { get cellInfos() { return cellInfos; } };
}

init();
