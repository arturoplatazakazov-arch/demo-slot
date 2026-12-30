// Volt Coins — 3x3 classic Hold & Win.
//
// Каркас (дизайн-канвас, колонки под окном рамы, раунд, который сервер решил
// целиком, а клиент проигрывает респин за респином) — от
// ../uniqorn-shaolin-struggles. Отличия по продукту:
//
//   * Hold & Win классический: 3+ монеты где угодно открывают раунд, монеты
//     триггера залипают первыми (result.initial), пустые ячейки крутятся по
//     одной, все 9 — GRAND поверх суммы (result.full_grid_jackpot);
//   * на базе монета без номинала, номинал (xN / MINI / MINOR / MAJOR) она
//     получает только в раунде — .coin-face, «дисплей» поверх центра монеты;
//   * плашки джекпотов печатают сумму в валюте (множитель x текущая ставка);
//   * свет — Spine (window.VoltFx, js/volt-coins/fx.js): катушки, дверь,
//     рама, лого, вин-линии, символы, дуги разрядов. Всё, что тут зовёт Fx,
//     обязано работать и без него (CSS-фолбэк), поэтому вызовы идут через fx().

const ASSET_ROOT = 'img/volt-coins-royale-r2';

// 1:1 контракт с _SYMBOLS в app/seed/volt_coins.py: код == имя файла в symbols/.
const SYMBOL_CODES = ['horseshoe', 'star', 'bar', 'bell', 'ingot', 'diamond', 'seven', 'wild', 'coin'];

const JACKPOT_TIERS = ['mini', 'minor', 'major', 'grand'];
// Зеркало JACKPOT_VALUES сида. Порядок = порядок плашек слева направо:
// от меньшего к большему, GRAND справа (решение по макету, 2026-10-13).
const JACKPOT_LADDER = [
  { tier: 'mini', name: 'MINI', value: 20 },
  { tier: 'minor', name: 'MINOR', value: 50 },
  { tier: 'major', name: 'MAJOR', value: 250 },
  { tier: 'grand', name: 'GRAND', value: 1000 },
];
const JACKPOT_VALUE_BY_TIER = Object.fromEntries(JACKPOT_LADDER.map((j) => [j.tier, j.value]));

const COIN_STATE_ART = ['coin_value', 'coin_mini', 'coin_minor', 'coin_major'];

// = PAYLINES сида (ряд на каждом барабане). Три монеты на любой из них
// открывают Hold & Win (hold_and_win trigger_mode "payline").
const PAYLINES = [[1, 1, 1], [0, 0, 0], [2, 2, 2], [0, 1, 2], [2, 1, 0]];

// В прокрутке не мелькают монеты: мелькнувший триггер читается как обман.
const FILLER_CODES = SYMBOL_CODES.filter((code) => code !== 'coin');

// Монеты с молнией (symbols/coin.png) в игре нет (продукт): монета всегда
// показывается пустой эмалью с номиналом поверх, поэтому код 'coin' ведёт
// на coin_value.
// Версия картинок символов: поднимать при замене арта (новый уайлд — 2, слиток — 3, 4, бриллиант — 5).
const SYM_V = 42;
// Royalé (механика 2026-12-14): в базе монета — фишка с логотипом, БЕЗ номинала и
// без джекпотов (symbols/coin_logo.png, fx/sym_coin_logo). Номиналы сервер присылает
// по-прежнему (coin_multiplier), но открываются они только при входе в Hold & Win
// (paintLockedCoins). ROYALE_BASE_LOGO = false вернёт показ номиналов в базе.
const ROYALE_BASE_LOGO = true;
  // V3: монеты из PSB №2 (2026-11-05)
// V2: слиток подменяется выбранным вариантом (review.js, data-ingot).
function artCode(code) {
  if (code === 'coin') return ROYALE_BASE_LOGO ? 'coin_logo' : 'coin_value';
  if (code === 'ingot' && typeof ingotArt === 'function') return ingotArt();
  // V3: колокол дизайнера (медный, с наклоном — из PSB); Spine-копии у него
  // нет, выигрыш играет CSS-пульс
  if (code === 'bell') return 'bell_v3';
  // V3: дешёвые символы — арт дизайнера из PSB (scripts/volt_coins_v3_assets.py)
  if (V3_ART.has(code)) return `${code}_v3`;
  return code;
}
// V2: бриллиант на 5% меньше остальных (CSS + Spine-копия).
const DIAMOND_SCALE = 0.95;
// V3: символы, у которых арт из макета дизайнера (Spine-копии под них нет —
// выигрыш играет CSS-пульс)
const V3_ART = new Set(['seven', 'bar', 'star', 'horseshoe']);
const V3_SYM_K = 1.1;   // V3: масштаб символов по PSB (CSS: body.v3 .reel__cell > img)
// свои масштабы поверх (CSS: body.v3 .reel__cell[data-symbol=…] > img), 2026-11-03
const V3_SYM_SCALE = {};   // Royal Coins v16: размер задаёт сам арт (иерархия дешёвые < дорогие < уайлд), все 1.1
function symbolSrc(code) {
  return `${ASSET_ROOT}/symbols/${artCode(code)}.png?v=${SYM_V}`;
}

// Fx-хук: без WebGL/ассетов window.VoltFx нет или он не ready — тогда молча
// ничего, CSS уже показывает своё.
function fx(name, ...args) {
  const F = window.VoltFx;
  if (!F || !F.ready || typeof F[name] !== 'function') return undefined;
  try {
    return F[name](...args);
  } catch (err) {
    console.warn(`[volt-fx] ${name} failed`, err);
    return undefined;
  }
}

const GRID_COLS = 3;
const GRID_ROWS = 3;

const SYMBOL_LAYOUT = [
  ['seven', 'diamond', 'bell'],
  ['ingot', 'wild', 'coin'],
  ['bar', 'star', 'horseshoe'],
];

const WIN_PULSE_MS = 620;
const COIN_WIN_MS = 900;   // = coin-win в CSS
const FX_SYMBOL_MS = 1100;   // длина клипа символа в fx/symbols
const POPUP_ENTER_MS = 420;
const POPUP_EXIT_MS = 260;
const DIM_TRANSITION_MS = 320;
const WIN_LOOP_PAUSE_MS = 450;

const REEL_LAND_FILLER_COUNT = 14;
const REEL_LAND_DURATION_MS = 750;
const REEL_LAND_STAGGER_MS = 110;
const REEL_CLEAR_MS = 260;
const ANTICIPATION_PREROLL_MS = 1500;
const ANTICIPATION_PREROLL_FILLER_COUNT = 22;

let cellW = 220;
let cellH = 174;
let rowStep = cellH;
function readCellDims() {
  // V3: размеры ячейки задаёт body.v3 (рама макета) — читать с body, иначе
  // берутся V2-шные с :root (портрет 232) и колонки разъезжаются
  const cs = getComputedStyle(document.body);
  const num = (name, fallback) => {
    const value = parseFloat(cs.getPropertyValue(name));
    return Number.isFinite(value) ? value : fallback;
  };
  cellW = num('--cell-w', 220);
  cellH = num('--cell-h', 174);
  rowStep = cellH;
}

let cellInfos = [];
let reelCols = [];
let reelsBusy = false;

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function randomSymbolCode() {
  return FILLER_CODES[Math.floor(Math.random() * FILLER_CODES.length)];
}

function isMobileLayout() {
  return window.matchMedia('(orientation: portrait)').matches;
}

// --- Джекпоты ----------------------------------------------------------------

function formatAmount(n) {
  // «10 000» — как в ТЗ заказчика, тонкая неразрывная шпация между тысячами.
  return Math.round(Number(n)).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
}

// Плашки джекпотов из ChatGPT (img/volt-coins/jackpots, нарезка с замером
// пустой панели): имя тира впечатано, сумму печатает игра в панель.
// Выключены (продукт вернул CSS-плашки); посмотреть картинки: ?plates=art.
// V2: плашки джекпотов из ChatGPT (рамки как у Buy Bonus / поля выигрыша), панель под сумму замерена.
const JP_PLATES = {"grand":{"w":1304,"h":322,"panel":{"l":0.0567,"t":0.2981,"w":0.8873,"h":0.5931}},"major":{"w":484,"h":197,"panel":{"l":0.1054,"t":0.2843,"w":0.8079,"h":0.599}},"minor":{"w":444,"h":197,"panel":{"l":0.0901,"t":0.269,"w":0.8221,"h":0.5787}},"mini":{"w":419,"h":194,"panel":{"l":0.1002,"t":0.268,"w":0.8067,"h":0.6134}}};
const UI_ART = {"buy":{"w":1353,"h":317,"panel":{"l":0.6171,"t":0.224,"w":0.3112,"h":0.5584},"price":{"l":0.6171,"t":0.224,"w":0.3104,"h":0.5584}},"win":{"w":1790,"h":340,"panel":{"l":0.0492,"t":0.2382,"w":0.9028,"h":0.6441}}};

function buildJackpotRow() {
  const row = document.getElementById('jpRow');
  if (!row) return;
  row.innerHTML = '';
  row.classList.toggle('is-art', !!JP_PLATES);
  // Ревью 2: GRAND слева, MINI справа — везде (порядок чтения «дорогой первым»).
  for (const { tier, name } of [...JACKPOT_LADDER].reverse()) {
    const plate = document.createElement('div');
    plate.className = `jp jp--${tier}`;
    plate.dataset.tier = tier;
    const art = JP_PLATES && JP_PLATES[tier];
    if (art) {
      const p = art.panel;
      plate.classList.add('is-art');
      plate.style.aspectRatio = `${art.w} / ${art.h}`;
      plate.innerHTML = `
        <img class="jp__art" src="${ASSET_ROOT}/jackpots/${tier}.webp" alt="${name}">
        <img class="jp__v3" src="${ASSET_ROOT}/v3/jp_${tier}.png?v=8" alt="">
        <img class="jp__desk" src="${ASSET_ROOT}/v3/jpd_${tier}.png?v=4" alt="">
        <span class="jp__name">${name}</span>
        <span class="jp__panel" style="left:${p.l * 100}%;top:${p.t * 100}%;width:${p.w * 100}%;height:${p.h * 100}%">
          <span class="jp__value" data-jp-value></span>
        </span>
      `;
    } else {
      plate.innerHTML = `
        <span class="jp__plate"></span>
        <span class="jp__name">${name}</span>
        <span class="jp__value" data-jp-value></span>
      `;
    }
    row.appendChild(plate);
  }
}

let jackpotBet = 10;
function setJackpotBet(bet) {
  jackpotBet = bet;
  for (const { tier, value } of JACKPOT_LADDER) {
    const el = document.querySelector(`.jp--${tier} [data-jp-value]`);
    if (el) el.textContent = formatAmount(value * bet);
  }
}

// --- Ячейки ------------------------------------------------------------------

function applyStaticContentOffset(img, code) {
  const override = window.SlotCalibration && window.SlotCalibration.get('volt-coins', code);
  const { dx, dy } = override || { dx: 0, dy: 0 };
  img.style.transform = dx === 0 && dy === 0 ? '' : `translate(${dx}px, ${dy}px)`;
}

function applyCellFlags(cell, code) {
  cell.classList.toggle('is-coin', code === 'coin');
  cell.classList.toggle('is-blank', code === 'blank');
  cell.classList.toggle('is-wild', code === 'wild');
  // Разряды по краю: у уайлда по эллипсу вокруг буквы, у монеты по кругу
  // чуть за ободом (монета на 10% крупнее, см. scale в CSS).
  const arcs = cell.querySelector(':scope > .wild-arcs');
  const want = code === 'wild' ? 'wild' : code === 'coin' ? 'coin' : null;
  if (arcs && arcs.dataset.kind !== want) arcs.remove();
  if (want && !(arcs && arcs.dataset.kind === want)) {
    cell.prepend(edgeArcs(want));
  }
  const glass = cell.querySelector(':scope > .glass-arcs');
  if (code === 'ingot' && !glass) cell.appendChild(glassArcs());
  if (code !== 'ingot' && glass) glass.remove();
}

// Энергоблок (V2): разряды внутри двух стеклянных вставок, как в эмали монеты.
// Осевые линии вставок в единицах viewBox (ячейка 100x80, 0 в центре), сняты
// с альфы symbols/ingot_block_wide.png; края режет маска ingot_block_wide_glass.png.
// Пересчитать при замене арта.
const GLASS_LINES = [
  [[-18.9, -13.1], [-15.3, -8.2], [-11.5, -3.4], [-9.3, 1.9], [-7.5, 7.4], [-6.5, 13.3], [-6.6, 19.6]],
  [[12.5, -22.7], [17.3, -18.2], [21.6, -13.4], [24.3, -8.3], [26.2, -2.5], [27.1, 3.5], [25.2, 10.7]],
];

function glassBolt(line, seed) {
  let x = Math.sin(seed * 39.425) * 43758.5453;
  const rnd = () => { x = Math.sin(x) * 10000; return x - Math.floor(x); };
  const n = line.length - 1;
  const t0 = rnd() * 0.35, t1 = 0.65 + rnd() * 0.35;
  const off = (rnd() - 0.5) * 7;
  const pts = [];
  const steps = 9;
  for (let i = 0; i <= steps; i++) {
    const f = (t0 + (t1 - t0) * (i / steps)) * n;
    const k = Math.min(Math.floor(f), n - 1), u = f - k;
    const [ax, ay] = line[k], [bx, by] = line[k + 1];
    const dx = bx - ax, dy = by - ay, len = Math.hypot(dx, dy) || 1;
    const j = off + (i === 0 || i === steps ? 0 : (rnd() - 0.5) * 5);
    pts.push(`${(ax + dx * u - (dy / len) * j).toFixed(2)},${(ay + dy * u + (dx / len) * j).toFixed(2)}`);
  }
  return `M${pts.join('L')}`;
}

function glassArcs() {
  const wrap = document.createElement('span');
  wrap.className = 'glass-arcs';
  let paths = '';
  GLASS_LINES.forEach((line, w) => {
    for (let b = 0; b < 2; b++) {
      const delay = (w * 0.7 + b * 1.4 + Math.random() * 0.8).toFixed(2);
      const dur = (2 + Math.random() * 1.2).toFixed(2);
      paths += `<g class="coin-arc" style="animation-delay:-${delay}s;animation-duration:${dur}s">`;
      for (let v = 0; v < 3; v++) {
        paths += `<path class="coin-arc__v coin-arc__v${v}" d="${glassBolt(line, w * 11 + b * 5 + v * 2 + Math.random())}"/>`;
      }
      paths += '</g>';
    }
  });
  wrap.innerHTML = `<svg viewBox="-50 -40 100 80" preserveAspectRatio="none" aria-hidden="true">${paths}</svg>`;
  return wrap;
}

// Еле заметные разряды по краям уайлда и монет (продукт): короткие ломаные по
// эллипсу вокруг буквы, за картинкой, вспыхивают редко и по очереди.
// Контур, по которому идут разряды, в единицах viewBox (ячейка = 100x80, 0 в
// центре): радиус на каждые 5° (0° — вправо, по часовой). Уайлд — синяя
// обводка буквы (снято с альфы symbols/wild.png), монета — синий обод
// (r≈31 на тайле × scale 1.1, монета v2 с большим отверстием). Пересчитать при замене арта.
const EDGE_RADII = {
  wild: [34.5, 33.6, 33.9, 34.7, 36.6, 35.6, 34.1, 34.0, 35.2, 35.8, 35.1, 34.2, 34.3, 35.1, 35.1, 26.1, 20.4, 17.2,
    15.8, 17.8, 20.4, 25.3, 35.3, 35.1, 34.4, 34.2, 35.6, 35.8, 35.4, 34.7, 35.3, 36.1, 37.0, 35.3, 34.3, 33.9,
    34.8, 36.4, 37.8, 37.6, 38.3, 38.6, 40.9, 43.3, 45.5, 43.6, 33.2, 18.5, 14.8, 15.6, 16.0, 17.1, 18.5, 20.1,
    20.5, 20.3, 18.5, 17.1, 15.8, 15.3, 14.8, 18.5, 34.0, 43.6, 45.5, 43.3, 40.9, 38.6, 38.3, 37.9, 37.6, 35.9],
  coin: 34,
};

function edgeRadius(kind, a) {
  const r = EDGE_RADII[kind];
  if (typeof r === 'number') return r;
  const f = ((a / (Math.PI * 2)) % 1 + 1) % 1 * r.length;
  const i = Math.floor(f);
  return r[i] + (r[(i + 1) % r.length] - r[i]) * (f - i);
}

function edgeArcs(kind) {
  const wrap = document.createElement('span');
  wrap.className = 'wild-arcs';
  wrap.dataset.kind = kind;
  let paths = '';
  const count = 4;
  for (let b = 0; b < count; b++) {
    const a0 = (b / count) * Math.PI * 2 + Math.random() * 0.9;
    const span = 0.35 + Math.random() * 0.35;
    const delay = (b * 0.9 + Math.random() * 0.7).toFixed(2);
    const dur = (2.6 + Math.random() * 1.4).toFixed(2);
    paths += `<g class="coin-arc" style="animation-delay:-${delay}s;animation-duration:${dur}s">`;
    for (let v = 0; v < 3; v++) {
      paths += `<path class="coin-arc__v coin-arc__v${v}" d="${edgeBolt(kind, a0, a0 + span, b * 5 + v * 2 + Math.random())}"/>`;
    }
    paths += '</g>';
  }
  wrap.innerHTML = `<svg viewBox="-50 -40 100 80" preserveAspectRatio="none" aria-hidden="true">${paths}</svg>`;
  return wrap;
}

function edgeBolt(kind, a0, a1, seed) {
  let x = Math.sin(seed * 12.9898) * 43758.5453;
  const rnd = () => { x = Math.sin(x) * 10000; return x - Math.floor(x); };
  const n = 7;
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const a = a0 + (a1 - a0) * t;
    const r = edgeRadius(kind, a) * (1 + (i === 0 || i === n ? 0 : (rnd() - 0.5) * 0.08 * Math.sin(Math.PI * t)));
    pts.push(`${(r * Math.cos(a)).toFixed(2)},${(r * Math.sin(a)).toFixed(2)}`);
  }
  return `M${pts.join('L')}`;
}

function createCellNode(code) {
  const cell = document.createElement('div');
  cell.className = 'reel__cell';
  cell.dataset.symbol = code;
  applyCellFlags(cell, code);
  const img = document.createElement('img');
  img.alt = code;
  img.decoding = 'async';
  if (code === 'blank') {
    img.style.visibility = 'hidden';
  } else {
    img.src = symbolSrc(code);
    img.addEventListener('error', () => {
      img.classList.add('is-missing');
      console.warn(`[volt] no art for symbol code "${code}"`);
    }, { once: true });
  }
  applyStaticContentOffset(img, code);
  cell.appendChild(img);
  return { cell, img };
}

function buildReelGrid() {
  const gridEl = document.getElementById('reelGrid');
  gridEl.innerHTML = '';
  readCellDims();
  cellInfos = [];
  reelCols = [];
  for (let col = 0; col < GRID_COLS; col++) {
    const colEl = document.createElement('div');
    colEl.className = 'reel__col';
    colEl.style.left = `${col * cellW}px`;
    const stripEl = document.createElement('div');
    stripEl.className = 'reel__strip';
    colEl.appendChild(stripEl);
    gridEl.appendChild(colEl);
    reelCols.push({ colEl, stripEl });
    for (let row = 0; row < GRID_ROWS; row++) {
      const symbol = SYMBOL_LAYOUT[row][col];
      const { cell, img } = createCellNode(symbol);
      stripEl.appendChild(cell);
      const info = { symbol, row, col, cell, img, winLoopTimeout: null, coinFace: null, fxInst: null };
      cell.addEventListener('click', () => previewSymbolWin(info));
      cellInfos[row * GRID_COLS + col] = info;
    }
  }
}

function dropSymbolFx(info) {
  if (info.fxInst) {
    fx('dropSymbol', info.fxInst);
    info.fxInst = null;
  }
  info.cell.classList.remove('is-fx');
}

function clearCellAnimation(info) {
  info.winToken = (info.winToken || 0) + 1;
  if (info.winLoopTimeout) {
    clearTimeout(info.winLoopTimeout);
    info.winLoopTimeout = null;
  }
  dropSymbolFx(info);
  info.cell.classList.remove('is-winning', 'is-win-active');
}

function teardownCellInstances() {
  multiLineToken += 1;
  if (multiLineSequenceTimeout) {
    clearTimeout(multiLineSequenceTimeout);
    multiLineSequenceTimeout = null;
  }
  fx('hideLine');
  fx('setWin', false);
  for (const info of cellInfos) {
    if (!info) continue;
    info.cell.classList.remove('is-dimmed');
    // Номинал НЕ снимаем: на старте спина монета уезжает вниз вместе со своим
    // числом (иначе на долю секунды мелькала голая монета с молнией). Номинал
    // снимает setCellSymbol, когда ячейку действительно подменяют.
    clearCellAnimation(info);
  }
}

function setCellSymbol(info, code) {
  clearCellAnimation(info);
  clearCoinFace(info);
  info.symbol = code;
  info.cell.dataset.symbol = code;
  applyCellFlags(info.cell, code);
  info.img.classList.remove('is-missing');
  if (code === 'blank') {
    info.img.removeAttribute('src');
    info.img.style.visibility = 'hidden';
  } else {
    info.img.src = symbolSrc(code);
    info.img.style.visibility = '';
  }
  applyStaticContentOffset(info.img, code);
  return Promise.resolve();
}

// --- Номинал монеты (только в раунде) -----------------------------------------

function clearCoinFace(info) {
  if (!info || !info.coinFace) return;
  info.coinFace.remove();
  info.coinFace = null;
  info.cell.classList.remove('is-val-lo', 'is-val-mid', 'is-val-hi');
  info.cell.style.removeProperty('--coin-k');
  info.coinK = 1;
  if (info.symbol === 'coin') info.img.src = symbolSrc('coin');
}

// Арт монеты в раунде: золото с пустой эмалью под номинал, у тиров джекпота —
// свой металл (MINI бронза, MINOR серебро, MAJOR золото с камнями). Подпись
// печатает клиент, чтобы суммы не разъезжались с математикой сида.
// Монета переиспользуется (пустая эмаль: coin_value, у тиров — свой металл),
// номинал/тир кладётся поверх — глиф-спрайтами из ChatGPT (cut:
// scripts/volt_coins_popups.py -> img/volt-coins/glyphs), пока их нет — текстом.
function coinFaceFor(kind, value) {
  if (JACKPOT_TIERS.includes(kind)) return { text: kind.toUpperCase(), cls: `is-tier is-${kind}`, art: `coin_${kind}`, word: kind };
  return { text: `x${value}`, cls: '', art: 'coin_value', digits: `x${value}` };
}

// Метрики глифов (scripts/volt_coins_popups.py -> glyphs/glyphs.json):
// w/h картинки и доли её непрозрачного «ядра» (cl/ct/cr/cb) — по ядру
// выравниваются линия шрифта и межбуквенные отступы (свечение перекрывается).
const GLYPHS = {"0":{"w":209,"h":257,"cl":0.0144,"ct":0.0078,"cr":0.9856,"cb":0.9922},"1":{"w":160,"h":253,"cl":0.0188,"ct":0.0119,"cr":0.9938,"cb":0.9921},"2":{"w":193,"h":257,"cl":0.0104,"ct":0.0156,"cr":0.9896,"cb":0.9922},"3":{"w":195,"h":259,"cl":0.0154,"ct":0.0116,"cr":0.9846,"cb":0.9923},"4":{"w":213,"h":253,"cl":0.0141,"ct":0.0079,"cr":0.9859,"cb":0.996},"5":{"w":194,"h":256,"cl":0.0103,"ct":0.0156,"cr":0.9897,"cb":0.9922},"6":{"w":217,"h":266,"cl":0.0138,"ct":0.0113,"cr":0.9908,"cb":0.9962},"7":{"w":195,"h":257,"cl":0.0103,"ct":0.0078,"cr":0.9846,"cb":0.9922},"8":{"w":215,"h":267,"cl":0.0093,"ct":0.0112,"cr":0.9907,"cb":0.9963},"9":{"w":218,"h":269,"cl":0.0183,"ct":0.0112,"cr":0.9908,"cb":0.9963},"x":{"w":173,"h":157,"cl":0.0116,"ct":0.0191,"cr":0.9827,"cb":0.9873},"mini":{"w":328,"h":189,"cl":0.0061,"ct":0.0106,"cr":0.9939,"cb":0.9894},"minor":{"w":403,"h":189,"cl":0.0074,"ct":0.0106,"cr":0.995,"cb":0.9947},"major":{"w":421,"h":196,"cl":0.0048,"ct":0.0153,"cr":0.9952,"cb":0.9898}};
// Номиналы — глифы из ChatGPT в металле монеты (3-я попытка, по референсу
// самой монеты). Откат на номинал текстом без перезаливки: ?faces=text.
if (new URLSearchParams(location.search).get('faces') === 'text') {
  for (const k of Object.keys(GLYPHS)) delete GLYPHS[k];
}

// Строка из глиф-картинок. Размеры — в em от font-size .coin-face__glyphs,
// который равен высоте ядра цифры: так строка масштабируется одним числом.
// Цифры и «x» с одного листа — один масштаб (em = средняя высота ядра цифры),
// поэтому «x» остаётся меньше цифр, как нарисован. Слово — по своему ядру.
const DIGIT_CORE_PX = (() => {
  const d = '0123456789'.split('').map((c) => GLYPHS[c]).filter(Boolean);
  return d.length ? d.reduce((a, g) => a + (g.cb - g.ct) * g.h, 0) / d.length : 0;
})();
const GLYPH_GAP = 0.06; // зазор между символами номинала, em (доля высоты цифры)

function glyphEm(ch) {
  const g = GLYPHS[ch];
  return ch.length === 1 ? g.h / DIGIT_CORE_PX : 1 / (g.cb - g.ct);
}

function glyphRow(chars) {
  const row = document.createElement('span');
  row.className = 'coin-face__glyphs';
  for (const ch of chars) {
    const g = GLYPHS[ch];
    const img = document.createElement('img');
    img.src = `${ASSET_ROOT}/glyphs/${ch}.webp?v=${SYM_V}`;
    img.alt = '';
    const h = glyphEm(ch);                    // высота картинки в em
    const w = (g.w / g.h) * h;
    img.style.height = `${h.toFixed(4)}em`;
    img.style.width = `${w.toFixed(4)}em`;
    img.style.marginBottom = `${(-(1 - g.cb) * h).toFixed(4)}em`;
    // Прозрачные поля картинки срезаются целиком, между ядрами — зазор
    // GLYPH_GAP (раньше поля резались на 85% и «x» наезжал на цифру).
    img.style.marginLeft = `${(-g.cl * w + GLYPH_GAP / 2).toFixed(4)}em`;
    img.style.marginRight = `${(-(1 - g.cr) * w + GLYPH_GAP / 2).toFixed(4)}em`;
    row.appendChild(img);
  }
  return row;
}

// Ширина строки в em (по ядрам) — чтобы длинные номиналы не вылезали за монету.
function glyphRowWidth(chars) {
  let sum = 0;
  for (const ch of chars) {
    const g = GLYPHS[ch];
    const h = glyphEm(ch);
    sum += (g.cr - g.cl) * (g.w / g.h) * h + GLYPH_GAP;
  }
  return sum;
}

// Молнии по ободу джекпот-монет — всегда, чем старше джекпот, тем больше
// дуг (продукт). Чистый SVG+CSS внутри ячейки: едет с барабаном сам. Каждая
// дуга — 3 заранее сгенерённые ломаные, CSS перещёлкивает их (дрожь разряда),
// у каждой своя задержка, весь венец медленно проворачивается.
const JACKPOT_BOLTS = { mini: 2, minor: 3, major: 5 };

function boltPath(a0, a1, r, seed) {
  let x = Math.sin(seed * 12.9898) * 43758.5453;
  const rnd = () => { x = Math.sin(x) * 10000; return x - Math.floor(x); };
  const n = 9;
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const a = a0 + (a1 - a0) * t;
    const j = i === 0 || i === n ? 0 : (rnd() - 0.5) * 7 * Math.sin(Math.PI * t);
    pts.push(`${((r + j) * Math.cos(a)).toFixed(2)},${((r + j) * Math.sin(a)).toFixed(2)}`);
  }
  return `M${pts.join('L')}`;
}

function jackpotBolts(tier) {
  const count = JACKPOT_BOLTS[tier] || 0;
  if (!count) return null;
  const wrap = document.createElement('span');
  wrap.className = `coin-bolts coin-bolts--${tier}`;
  let paths = '';
  for (let b = 0; b < count; b++) {
    const a0 = (b / count) * Math.PI * 2 + Math.random() * 0.6;
    const span = 0.55 + Math.random() * 0.45;
    const delay = (Math.random() * 1.6).toFixed(2);
    const dur = (1.1 + Math.random() * 0.9).toFixed(2);
    paths += `<g class="coin-bolt" style="animation-delay:-${delay}s;animation-duration:${dur}s">`;
    for (let v = 0; v < 3; v++) {
      paths += `<path class="coin-bolt__v coin-bolt__v${v}" d="${boltPath(a0, a0 + span, 44, b * 7 + v * 3 + Math.random())}"/>`;
    }
    paths += '</g>';
  }
  wrap.innerHTML = `<svg viewBox="-50 -50 100 100" aria-hidden="true">${paths}</svg>`;
  return wrap;
}

// Лёгкие разряды внутри тёмной эмали за номиналом (продукт): 2 тонкие
// ломаные через центр, вспыхивают по очереди и почти гаснут — фон, не шум.
function jaggedChord(a0, a1, r, seed) {
  let x = Math.sin(seed * 78.233) * 43758.5453;
  const rnd = () => { x = Math.sin(x) * 10000; return x - Math.floor(x); };
  const ax = r * Math.cos(a0), ay = r * Math.sin(a0);
  const bx = r * Math.cos(a1), by = r * Math.sin(a1);
  const nx = -(by - ay), ny = bx - ax;
  const len = Math.hypot(nx, ny) || 1;
  const n = 7;
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const j = i === 0 || i === n ? 0 : (rnd() - 0.5) * 16 * Math.sin(Math.PI * t);
    pts.push(`${(ax + (bx - ax) * t + (nx / len) * j).toFixed(2)},${(ay + (by - ay) * t + (ny / len) * j).toFixed(2)}`);
  }
  return `M${pts.join('L')}`;
}

function enamelArcs() {
  const wrap = document.createElement('span');
  wrap.className = 'coin-arcs';
  let paths = '';
  for (let b = 0; b < 2; b++) {
    const a0 = Math.random() * Math.PI * 2;
    const a1 = a0 + Math.PI * (0.7 + Math.random() * 0.6);
    const delay = (b * 1.3 + Math.random() * 0.8).toFixed(2);
    const dur = (2.2 + Math.random() * 1.2).toFixed(2);
    paths += `<g class="coin-arc" style="animation-delay:-${delay}s;animation-duration:${dur}s">`;
    for (let v = 0; v < 3; v++) {
      paths += `<path class="coin-arc__v coin-arc__v${v}" d="${jaggedChord(a0, a1, 46, b * 5 + v * 2 + Math.random())}"/>`;
    }
    paths += '</g>';
  }
  wrap.innerHTML = `<svg viewBox="-50 -50 100 100" aria-hidden="true">${paths}</svg>`;
  return wrap;
}

// V3, PSB №2 (scripts/volt_coins_v3_coins2.py): номинал — картинка дизайнера
// на холсте тайла (labels/x5.png), у тиров слово уже в арте монеты; вокруг
// монеты с номиналом — кольцо молний, два кадра перещёлкиваются (CSS).
const COIN_LABELS = new Set(['x1', 'x2', 'x3', 'x5', 'x10', 'x15', 'x25']);

function coinAura() {
  const aura = document.createElement('span');
  aura.className = 'coin-aura';
  aura.innerHTML = [1, 2].map((i) => `<img class="coin-aura__f${i}" src="${ASSET_ROOT}/symbols/coin_aura_${i}.png?v=${SYM_V}" alt="">`).join('');
  return aura;
}

// Вид монеты по иерархии на ячейку/элемент: размер (--coin-k), сила кольца
// (--aura-p) и его выход из-под монеты (--aura-b) — как в лабе.
function applyCoinLook(el, face) {
  const t = typeof coinTier === 'function' ? coinTier(face) : null;
  if (!t) return;
  const power = t[1];
  el.style.setProperty('--coin-k', String(coinSizeK(face)));
  el.style.setProperty('--aura-p', String(Math.min(1, 1.3 * power)));
  el.style.setProperty('--aura-b', String(0.93 + 0.14 * power));
}

function coinSparks(el, face) {
  const t = typeof coinTier === 'function' ? coinTier(face) : null;
  const n = t ? t[2] : 0;
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2;
    const r = 0.36 * Math.sqrt(0.15 + Math.random() * 0.85);   // доля от центра, внутри монеты
    const sp = document.createElement('span');
    sp.className = 'coin-spark';
    sp.style.left = `${50 + Math.cos(a) * r * 100 * (381 / 480)}%`;
    sp.style.top = `${50 + Math.sin(a) * r * 100}%`;
    sp.style.animationDelay = `${-(3 - (3 * i) / n - Math.random() * 0.3).toFixed(2)}s`;
    el.appendChild(sp);
  }
}

function makeCoinFace(face) {
  const el = document.createElement('span');
  el.className = face.cls ? `coin-face ${face.cls}` : 'coin-face';
  if (face.word || (face.digits && COIN_LABELS.has(face.digits))) {
    // V3 иерархия: кольцо молний (маской «под монетой»), номинал/слово, искры
    el.classList.add('is-baked');
    el.appendChild(coinAura());
    if (!face.word) {
      const img = document.createElement('img');
      img.className = 'coin-face__label';
      img.src = `${ASSET_ROOT}/labels/${face.digits}.png?v=${SYM_V}`;
      img.alt = '';
      el.appendChild(img);
    }
    coinSparks(el, face);
    return el;
  }
  const chars = face.word ? [face.word] : (face.digits ? [...face.digits] : null);
  if (chars && chars.every((ch) => GLYPHS[ch])) {
    // Высота ядра: цифры ~36% ячейки, слова ~20%, строка не шире ~2/3-3/4 ячейки.
    const target = (face.word ? 0.3 : 0.36) * cellH;
    const maxW = (face.word ? 0.8 : 0.56) * cellW;
    const size = Math.min(target, maxW / glyphRowWidth(chars));
    const row = glyphRow(chars);
    row.style.fontSize = `${size.toFixed(1)}px`;
    el.classList.add('has-glyphs');
    el.appendChild(enamelArcs());
    el.appendChild(row);
    return el;
  }
  el.innerHTML = `<span class="coin-face__text"></span>`;
  el.firstChild.textContent = face.text;
  return el;
}

function showCoinFace(info, face) {
  clearCoinFace(info);
  if (face.art) info.img.src = symbolSrc(face.art);
  const el = makeCoinFace(face);
  info.cell.appendChild(el);
  info.coinFace = el;
  info.faceKey = face.word || face.digits;
  info.cell.classList.remove('is-val-lo', 'is-val-mid', 'is-val-hi');
  const wcls = coinWeightClass(face);
  if (wcls) info.cell.classList.add(wcls);
  info.coinK = typeof coinSizeK === 'function' ? coinSizeK(face) : 1;
  info.cell.style.setProperty('--coin-k', String(info.coinK));
  applyCoinLook(info.cell, face);
}

// --- Показ выигрыша ----------------------------------------------------------

// Один «удар» выигрыша по ячейке: Spine-копия символа, если есть, иначе CSS-пульс.
function playWinAnimationOnce(info) {
  // Монета с номиналом играет свою Spine-копию с запечённым номиналом
  // (coin_x5, coin_mini … — scripts/volt_coins_fx.py); нет такой — CSS-пульс.
  if (info.symbol !== 'blank') {
    dropSymbolFx(info);
    const clip = info.coinFace ? `coin_${info.faceKey}` : (['ingot', 'bell'].includes(info.symbol) || V3_ART.has(info.symbol) ? artCode(info.symbol) : info.symbol);
    const inst = fx('symbol', info.cell, clip);
    if (inst && info.symbol === 'wild') inst.fit = wildScale();
    if (inst && info.symbol === 'diamond') inst.fit = DIAMOND_SCALE;
    // монета: размер по иерархии уже в скелете (fx/sym_coin_<номинал>)
    if (inst && info.coinFace) inst.fit = 1;
    // V3 деск: символы на 10% крупнее (по макету), Spine-копия — так же
    // (тот же body.v3, что и у CSS-правила, — иначе в портрете копия мельче статики)
    if (inst && document.body.classList.contains('v3') && !info.coinFace && info.symbol !== 'wild') inst.fit = V3_SYM_SCALE[info.symbol] || V3_SYM_K;
    // монета с логотипом (база): размер уже в скелете, как у монет с номиналом
    // скелет coin_logo сделан из x1 (72% ячейки), статика базы — 82% (.is-coin --coin-k в CSS)
    if (inst && info.symbol === 'coin') inst.fit = info.coinFace ? 1 : 0.82 / 0.72;
    if (inst) {
      info.fxInst = inst;
      info.cell.classList.add('is-fx');
      // Клип кончается в позе статичного тайла — снимаем копию сразу, иначе
      // она так и светила бы поверх притушенной ячейки на следующей линии.
      return wait(inst.durMs || FX_SYMBOL_MS).then(() => {
        if (info.fxInst === inst) dropSymbolFx(info);
      });
    }
  }
  info.cell.classList.remove('is-winning');
  void info.cell.offsetWidth;
  info.cell.classList.add('is-winning');
  // у монеты своя, длиннее (рост + покачивание: coin-win в CSS)
  return wait(info.symbol === 'coin' ? COIN_WIN_MS : WIN_PULSE_MS).then(() => info.cell.classList.remove('is-winning'));
}

function previewSymbolWin(info) {
  if (info.winLoopTimeout) {
    clearTimeout(info.winLoopTimeout);
    info.winLoopTimeout = null;
  }
  const token = (info.winToken = (info.winToken || 0) + 1);
  const playOnce = () => {
    playWinAnimationOnce(info).then(() => {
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

let multiLineSequenceTimeout = null;
let multiLineToken = 0;

// Линии крутятся по одной: луч линии (Spine) + удар каждой её ячейки, всё
// остальное притушено. Одна линия — то же самое, просто по кругу.
// --- Табло выигрыша ------------------------------------------------------------
//
// Отдельный слой в #screen ПОВЕРХ сцены и обоих Spine-канвасов (лучи линий и
// вспышки символов иначе перекрывали число): сумма текущей линии — на середине
// линии, пока она подсвечена; общий выигрыш спина — крупно внизу окна
// барабанов и держится до следующего спина. Слой привязан к прямоугольнику
// #reelWindow, пересчитывается на каждый показ и ресайз.

let winHud = null;
function getWinHud() {
  if (winHud) return winHud;
  winHud = document.createElement('div');
  winHud.className = 'win-hud';
  winHud.innerHTML = '<div class="win-hud__line"></div><div class="win-hud__total"><span class="win-hud__label">WIN</span><span class="win-hud__value"></span><span class="win-hud__cur"></span></div>';
  document.getElementById('screen').appendChild(winHud);
  window.addEventListener('resize', placeWinHud);
  return winHud;
}

function placeWinHud() {
  if (!winHud) return;
  const scr = document.getElementById('screen').getBoundingClientRect();
  const r = document.getElementById('reelWindow').getBoundingClientRect();
  Object.assign(winHud.style, {
    left: `${r.left - scr.left}px`, top: `${r.top - scr.top}px`, width: `${r.width}px`, height: `${r.height}px`,
  });
  winHud.style.setProperty('--hud-h', `${r.height}px`);
}

// Валюта сессии (gameState из app.js), как в балансе; FUN — до старта сессии.
function winCurrency() {
  return (typeof gameState !== 'undefined' && gameState.currency) || 'FUN';
}

// Ревью 2: постоянное поле выигрыша (между барабанами и Spin в портрете,
// справа от барабанов на десктопе). Держит последний выигрыш до следующего:
// на новом спине подпись меняется на LAST WIN, сумма остаётся.
let winMeterTimer = null;
function setWinMeter(amount, { last = false } = {}) {
  const box = document.getElementById('winMeter');
  if (!box) return;
  const valEl = box.querySelector('.win-meter__value');
  box.querySelector('.win-meter__label').textContent = last ? 'LAST WIN' : 'WIN';
  box.classList.toggle('is-last', last);
  // лампы плашки горят, пока на ней свежий выигрыш; новый спин их гасит
  box.classList.toggle('is-lit', !last && Number(amount) > 0);
  if (last) return;
  const to = Number(amount) || 0;
  const from = Number(valEl.dataset.v || 0);
  valEl.dataset.v = String(to);
  box.querySelector('.win-meter__cur').textContent = winCurrency();
  clearInterval(winMeterTimer);
  if (!(to > 0)) { valEl.textContent = formatAmount(0); return; }
  box.classList.remove('is-new');
  void box.offsetWidth;
  box.classList.add('is-new');
  const t0 = performance.now();
  const dur = Math.min(1600, 500 + to * 2);
  winMeterTimer = setInterval(() => {
    const k = Math.min(1, (performance.now() - t0) / dur);
    const e = 1 - (1 - k) ** 3;
    valEl.textContent = formatAmount(Math.round((from > to ? 0 : 0) + to * e));
    if (k >= 1) clearInterval(winMeterTimer);
  }, 33);
}

function showTotalWin(amount) {
  if (!(Number(amount) > 0)) return;
  setWinMeter(amount);
  const hud = getWinHud();
  placeWinHud();
  hud.querySelector('.win-hud__value').textContent = formatAmount(amount);
  hud.querySelector('.win-hud__cur').textContent = winCurrency();
  hud.classList.remove('has-total');
  void hud.offsetWidth;
  hud.classList.add('has-total');
}

function showLineWin(infos, amount) {
  const hud = getWinHud();
  placeWinHud();
  const el = hud.querySelector('.win-hud__line');
  if (!(Number(amount) > 0) || !infos.length) {
    hud.classList.remove('has-line');
    return;
  }
  // середина линии = средняя ячейка (на 3x3 линия всегда из трёх)
  const mid = infos[Math.floor(infos.length / 2)].cell.getBoundingClientRect();
  const box = hud.getBoundingClientRect();
  el.style.left = `${mid.left + mid.width / 2 - box.left}px`;
  el.style.top = `${mid.top + mid.height / 2 - box.top}px`;
  el.textContent = `${formatAmount(amount)} ${winCurrency()}`;
  hud.classList.remove('has-line');
  void el.offsetWidth;
  hud.classList.add('has-line');
}

function hideWinHud() {
  if (winHud) winHud.classList.remove('has-total', 'has-line');
}

function playLineSequence(lines) {
  const token = ++multiLineToken;
  let index = 0;
  let cycle = 0;
  const step = () => {
    if (token !== multiLineToken) return;
    const { payline, infos, amount } = lines[index];
    const active = new Set(infos);
    for (const info of cellInfos) {
      if (!info) continue;
      setCellDimmed(info, !active.has(info));
      info.cell.classList.toggle('is-win-active', active.has(info));
    }
    // V3: линию не рисуем — ячейки линии обводит молния по периметру
    fx('showCells', infos.map((i) => i.cell));
    showLineWin(infos, amount);
    // V3: звук символа линии (пакет звукорежиссёра) — только на первом проходе
    if (cycle === 0) {
      const syms = infos.map((i) => i.symbol).filter((x) => x && x !== 'blank');
      const sym = syms.find((x) => x !== 'wild') || syms[0];
      if (sym) Sound.playSfx(`sym_${sym}`);
    }
    Promise.all(infos.map((info) => playWinAnimationOnce(info))).then(() => {
      if (token !== multiLineToken) return;
      multiLineSequenceTimeout = setTimeout(() => {
        multiLineSequenceTimeout = null;
        index = (index + 1) % lines.length;
        if (index === 0) cycle += 1;
        step();
      }, WIN_LOOP_PAUSE_MS);
    });
  };
  step();
}

function playWinCells(lineWins) {
  multiLineToken += 1;
  if (multiLineSequenceTimeout) {
    clearTimeout(multiLineSequenceTimeout);
    multiLineSequenceTimeout = null;
  }
  const lines = (lineWins || [])
    .filter((w) => w && w.positions && w.positions.length)
    .map((w) => ({
      payline: w.payline,
      amount: w.amount,
      infos: w.positions.map(({ row, col }) => cellInfos[row * GRID_COLS + col]).filter(Boolean),
    }));
  if (!lines.length) return;
  fx('setWin', true);
  playLineSequence(lines);
}

const INLINE_WIN_AMOUNT_HOLD_MS = 1800;
let inlineWinAmountTimeout = null;

function showInlineWinAmount(amount) {
  const el = document.getElementById('reelWinAmount');
  if (!el) return;
  if (inlineWinAmountTimeout) clearTimeout(inlineWinAmountTimeout);
  el.dataset.amount = formatAmount(amount);
  el.classList.add('is-visible');
  inlineWinAmountTimeout = setTimeout(() => {
    inlineWinAmountTimeout = null;
    el.classList.remove('is-visible');
  }, INLINE_WIN_AMOUNT_HOLD_MS);
}

async function applyGrid(grid) {
  teardownCellInstances();
  const tasks = [];
  for (let col = 0; col < GRID_COLS; col++) {
    for (let row = 0; row < GRID_ROWS; row++) {
      tasks.push(setCellSymbol(cellInfos[row * GRID_COLS + col], grid[row][col]));
    }
  }
  await Promise.all(tasks);
}

// --- Движение барабанов ------------------------------------------------------

let reelLoopGeneration = 0;
let reelClearDone = Promise.resolve();

function startReelLoop() {
  Sound.playSfx('spinStart');
  reelsBusy = true;
  hideWinHud();
  setWinMeter(0, { last: true });
  teardownCellInstances();
  fx('spinStart');
  v3NeonRun();
  const gen = ++reelLoopGeneration;
  for (const { stripEl } of reelCols) {
    stripEl.style.transition = 'none';
    stripEl.style.transform = 'translateY(0px)';
  }
  reelClearDone = new Promise((resolve) => {
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (gen !== reelLoopGeneration) return resolve();
      for (const { stripEl } of reelCols) {
        stripEl.style.transition = `transform ${REEL_CLEAR_MS}ms cubic-bezier(0.5, 0, 0.9, 0.4)`;
        stripEl.style.transform = `translateY(${rowStep * (GRID_ROWS + 1)}px)`;
      }
      setTimeout(resolve, REEL_CLEAR_MS + 40);
    }));
  });
}

function stopReelLoop() {
  reelsBusy = false;
  fx('anticipation', false);
  for (const { stripEl } of reelCols) {
    stripEl.style.transition = 'none';
    stripEl.style.transform = 'translateY(0px)';
  }
}

// `faces` — по записи на ряд (null, где монеты нет): монета собирается в ленту
// уже со своим номиналом и падает с ним, а не получает его после остановки.
function landReel(colIndex, finalCodes, delayMs, isAnticipating = false, faces = null) {
  const { stripEl } = reelCols[colIndex];
  const stopSound = colIndex === GRID_COLS - 1 ? 'finalReelStop' : 'reelStop';
  const prerollCount = isAnticipating ? ANTICIPATION_PREROLL_FILLER_COUNT : 0;

  return new Promise((resolve) => {
    (async () => {
      await reelClearDone;
      await wait(delayMs);
      stripEl.style.transition = 'none';
      stripEl.innerHTML = '';
      const sequence = [
        ...finalCodes,
        ...Array.from({ length: REEL_LAND_FILLER_COUNT }, randomSymbolCode),
        ...Array.from({ length: prerollCount }, randomSymbolCode),
      ];
      const cellEls = sequence.map((code, index) => {
        const { cell, img } = createCellNode(code);
        const face = faces && index < GRID_ROWS ? faces[index] : null;
        if (face) {
          img.src = symbolSrc(face.art);
          cell.appendChild(makeCoinFace(face));
          applyCoinLook(cell, face);
        }
        stripEl.appendChild(cell);
        return cell;
      });
      const landStartY = -(REEL_LAND_FILLER_COUNT * rowStep);

      const beginLanding = () => {
        stripEl.style.transition = `transform ${REEL_LAND_DURATION_MS}ms cubic-bezier(0.19, 0.79, 0.24, 1)`;
        stripEl.style.transform = 'translateY(0px)';
        setTimeout(() => Sound.playSfx(stopSound), Math.max(0, REEL_LAND_DURATION_MS - 200));
        let settled = false;
        const finish = () => {
          if (settled) return;
          settled = true;
          if (isAnticipating) reelCols[colIndex].colEl.classList.remove('is-anticipating');
          stripEl.removeEventListener('transitionend', onTransitionEnd);
          for (const cell of cellEls.slice(GRID_ROWS)) cell.remove();
          stripEl.style.transition = 'none';
          stripEl.style.transform = 'translateY(0px)';
          resolve(cellEls.slice(0, GRID_ROWS));
        };
        const onTransitionEnd = (event) => {
          if (event.target === stripEl && event.propertyName === 'transform') finish();
        };
        stripEl.addEventListener('transitionend', onTransitionEnd);
        setTimeout(finish, REEL_LAND_DURATION_MS + 200);
      };

      if (isAnticipating) {
        const prerollStartY = -((REEL_LAND_FILLER_COUNT + prerollCount) * rowStep);
        stripEl.style.transform = `translateY(${prerollStartY}px)`;
        void stripEl.offsetHeight;
        stripEl.style.transition = `transform ${ANTICIPATION_PREROLL_MS}ms linear`;
        stripEl.style.transform = `translateY(${landStartY}px)`;
        setTimeout(() => {
          stripEl.style.transition = 'none';
          stripEl.style.transform = `translateY(${landStartY}px)`;
          void stripEl.offsetHeight;
          beginLanding();
        }, ANTICIPATION_PREROLL_MS);
        return;
      }
      stripEl.style.transform = `translateY(${landStartY}px)`;
      void stripEl.offsetHeight;
      beginLanding();
    })();
  });
}

function settleColumnCells(cellEls, col, finalCodes) {
  for (let row = 0; row < GRID_ROWS; row++) {
    const code = finalCodes[row];
    const cell = cellEls[row];
    const info = {
      symbol: code, row, col, cell,
      img: cell.querySelector('img'),
      winLoopTimeout: null,
      coinFace: cell.querySelector('.coin-face'),
      fxInst: null,
    };
    cell.addEventListener('click', () => previewSymbolWin(info));
    cellInfos[row * GRID_COLS + col] = info;
    // Приземлилась монета (база, 2026-11-06): у монеты начинается выигрыш,
    // молния бежит от неё в катушку, после попадания катушка искрит.
    if (code === 'coin') {
      const face = lastBaseFaces && lastBaseFaces[row] && lastBaseFaces[row][col];
      if (face && info.coinFace) info.faceKey = face.word || face.digits;
      Sound.playSfx('coinLand');
      playWinAnimationOnce(info);
      fx('coinToCoil', cell);
    }
  }
  return Promise.resolve();
}

// Раунд открывают 3 монеты В ЛИНИЮ, значит последний барабан решает, если
// хоть одна линия уже несёт монеты на первых двух. По серверной сетке — честно.
function anticipationColumns(codes) {
  const open = PAYLINES.some((line) => codes[line[0]][0] === 'coin' && codes[line[1]][1] === 'coin');
  return open ? [GRID_COLS - 1] : [];
}

// Номиналы монет базовой сетки (3x3, null без монеты) из coin_multiplier.
// Хранятся отдельно: пересборка сетки при повороте и возврат из раунда
// должны вернуть монетам их числа.
let lastBaseFaces = null;

function baseFacesFor(grid, coinMultiplier) {
  const faces = grid.map((row) => row.map(() => null));
  if (ROYALE_BASE_LOGO) return faces;
  for (const pos of (coinMultiplier && coinMultiplier.positions) || []) {
    if (grid[pos.row]?.[pos.col] === 'coin') faces[pos.row][pos.col] = coinFaceFor(pos.kind, pos.value);
  }
  return faces;
}

function paintBaseFaces() {
  if (!lastBaseFaces) return;
  for (let row = 0; row < GRID_ROWS; row++) {
    for (let col = 0; col < GRID_COLS; col++) {
      const face = lastBaseFaces[row][col];
      const info = cellInfos[row * GRID_COLS + col];
      if (face && info && info.symbol === 'coin') showCoinFace(info, face);
    }
  }
}

// Линии, на которых стоят три монеты (их подсветка перед входом в раунд).
function coinLines(grid) {
  const out = [];
  PAYLINES.forEach((line, i) => {
    if (line.every((row, col) => grid[row][col] === 'coin')) out.push(i + 1);
  });
  return out;
}

async function landReels(grid, coinMultiplier = null, { anticipate = true } = {}) {
  reelsBusy = true;
  try {
    await landReelsInner(grid, coinMultiplier, anticipate);
  } finally {
    reelsBusy = false;
    await flushDeviceRebuild();
  }
}

async function landReelsInner(grid, coinMultiplier, anticipate = true) {
  teardownCellInstances();
  const faces = baseFacesFor(grid, coinMultiplier);
  lastBaseFaces = faces;
  const columnCodes = (col) => [grid[0][col], grid[1][col], grid[2][col]];
  const columnFaces = (col) => [faces[0][col], faces[1][col], faces[2][col]];
  const antic = anticipate ? anticipationColumns(grid) : [];
  const firstAnticipationCol = antic.length ? Math.min(...antic) : GRID_COLS;
  const jpFaces = new Set();
  for (const row of faces) for (const f of row) if (f && f.word) jpFaces.add(f.word);
  const lightLanded = () => jpFaces.forEach((t) => lightJackpot(t));

  const leadTasks = [];
  for (let col = 0; col < firstAnticipationCol; col++) {
    const finalCodes = columnCodes(col);
    leadTasks.push(
      landReel(col, finalCodes, col * REEL_LAND_STAGGER_MS, false, columnFaces(col))
        .then((cellEls) => settleColumnCells(cellEls, col, finalCodes)),
    );
  }
  await Promise.all(leadTasks);
  if (firstAnticipationCol === GRID_COLS) {
    lightLanded();
    fx('spinStop');
    return;
  }

  Sound.playSfx('anticipation');
  // GDD: «антиципация на 3-м барабане — постепенный заряд катушек».
  fx('anticipation', true);
  for (let col = firstAnticipationCol; col < GRID_COLS; col++) {
    const { stripEl } = reelCols[col];
    stripEl.style.transition = 'none';
    stripEl.style.transform = 'translateY(0px)';
  }
  for (let col = firstAnticipationCol; col < GRID_COLS; col++) {
    const finalCodes = columnCodes(col);
    reelCols[col].colEl.classList.add('is-anticipating');
    const cellEls = await landReel(col, finalCodes, 0, true, columnFaces(col));
    await settleColumnCells(cellEls, col, finalCodes);
  }
  fx('anticipation', false);
  // Ревью 2, near-miss: бонус был близко, но линии из монет нет — заряд
  // катушек гаснет с искрой, колонка «выдыхает».
  if (!coinLines(grid).length) {
    fx('nearMiss');
    for (let col = firstAnticipationCol; col < GRID_COLS; col++) {
      const el = reelCols[col].colEl;
      el.classList.remove('is-near-miss');
      void el.offsetWidth;
      el.classList.add('is-near-miss');
      setTimeout(() => el.classList.remove('is-near-miss'), 900);
    }
  }
  lightLanded();
  fx('spinStop');
}

// Ревью 2, живые джекпоты: джекпот-монета на поле — её плашка загорается,
// рама автомата вспыхивает цветом тира.
function lightJackpot(tier) {
  const plate = document.querySelector(`.jp--${tier}`);
  if (plate) {
    plate.classList.remove('is-hit');
    void plate.offsetWidth;
    plate.classList.add('is-hit');
  }
  const cab = document.getElementById('cabinet');
  if (cab) {
    cab.dataset.jpFlash = tier;
    cab.classList.remove('is-jp-flash');
    void cab.offsetWidth;
    cab.classList.add('is-jp-flash');
  }
}

// Ревью 2: нарастание в Hold & Win — чем больше монет, тем сильнее заряд
// рамки и поля; последняя пустая ячейка — отдельный момент (катушки заряжены).
function setRoundCharge(lockedCount) {
  const cab = document.getElementById('cabinet');
  if (!cab) return;
  const level = lockedCount >= 8 ? 4 : lockedCount >= 7 ? 3 : lockedCount >= 5 ? 2 : lockedCount >= 3 ? 1 : 0;
  cab.dataset.charge = String(level);
  fx('anticipation', lockedCount === 8);
}

// --- Затемнение и режимы -----------------------------------------------------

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

function currentMode() {
  return document.getElementById('screen').dataset.mode || 'base';
}

function applyModeScreen(next) {
  document.getElementById('screen').dataset.mode = next;
  fx('setMode', next);
}

const BONUS_INTRO_HOLD_MS = 2200;

// Вход в раунд без перелёта (заказчик: «анимацию полёта в сейф не надо»):
// катушки бьют разрядом в раму, дверь сейфа за барабанами проворачивается и
// «заряжается», затем короткая карточка HOLD & WIN на затемнении.
async function enterBonusMode() {
  if (currentMode() === 'bonus') return;
  Sound.playMusic('bonus');
  Sound.playSfx('baseToBonus');
  const charge = fx('holdWinStart');
  await wait(charge ? 1300 : 200);
  pushScreenDim(true);
  await wait(DIM_TRANSITION_MS);
  // Бонус-экран (Spine) на тёмном; если не смог запуститься — старая карточка.
  applyModeScreen('bonus');
  v3NeonLoop(true);
  const shown = await showBonusScreen(RESPIN_COUNT);
  Sound.playSfx('holdWinStart');
  // попап HOLD & WIN снят (2026-11-05): вход — только бонус-экран
  if (!shown) await wait(600);
  await wait(DIM_TRANSITION_MS);
  popScreenDim(true);
}

function leaveBonusMode() {
  if (currentMode() === 'base') return Promise.resolve();
  Sound.playMusic('base');
  Sound.playSfx('bonusToBase');
  const cab = document.getElementById('cabinet');
  if (cab) cab.dataset.charge = '0';
  fx('anticipation', false);
  return withScreenDim(async () => {
    applyModeScreen('base');
    v3NeonLoop(false);
    await wait(DIM_TRANSITION_MS);
  }, { opaque: true });
}

// --- Попапы ------------------------------------------------------------------

const POPUP_CONFIG = {
  bigWin: { title: 'BIG WIN' },
  megaWin: { title: 'MEGA WIN' },
  epicWin: { title: 'EPIC WIN' },
  holdWinIntro: { title: 'HOLD & WIN', sub: '3 RESPINS', hideAmount: true, coin: 'coin' },
  grandWin: { title: 'GRAND JACKPOT' },
  holdWinTotal: { title: 'TOTAL WIN', sub: 'HOLD & WIN' },
  maxWin: { title: 'MAX WIN' },
};
// MAX WIN (2026-11-13): выигрыш от 1600 ставок — за спин или за раунд Hold & Win
const MAX_WIN_X = 1600;

// Баннеры попапов нарисованы в ChatGPT (scripts/volt_coins_popups.py режет
// листы): заголовок впечатан, а сумма печатается в пустую синюю панель
// баннера — её доли (panel) замерены нарезкой, из них CSS ставит число.
const POPUP_ART = {"big_win":{"w":651,"h":311,"panel":{"l":0.1014,"t":0.4823,"w":0.7988,"h":0.3698}},
  "mega_win":{"w":884,"h":344,"panel":{"l":0.0939,"t":0.4622,"w":0.8145,"h":0.375}},
  "epic_win":{"w":965,"h":465,"panel":{"l":0.1078,"t":0.4753,"w":0.7845,"h":0.3226}},
  "hold_and_win":{"w":647,"h":307,"panel":{"l":0.1005,"t":0.4788,"w":0.7991,"h":0.3713}},
  "total_win":{"w":903,"h":351,"panel":{"l":0.093,"t":0.453,"w":0.8162,"h":0.3704}},
  "buy_bonus":{"w":681,"h":471,"panel":{"l":0.1028,"t":0.3079,"w":0.793,"h":0.5817}},
  "jp_mini":{"w":419,"h":194,"panel":{"l":0.1002,"t":0.268,"w":0.8067,"h":0.6134}},
  "jp_minor":{"w":444,"h":197,"panel":{"l":0.0901,"t":0.269,"w":0.8221,"h":0.5787}},
  "jp_major":{"w":484,"h":197,"panel":{"l":0.1054,"t":0.2843,"w":0.8079,"h":0.599}},
  "jp_grand":{"w":1304,"h":552,"panel":{"l":0.0567,"t":0.1739,"w":0.8873,"h":0.7627}}};
const POPUP_ART_KEY = {
  bigWin: 'big_win', megaWin: 'mega_win', epicWin: 'epic_win',
  holdWinIntro: 'hold_and_win', holdWinTotal: 'total_win', grandWin: 'jp_grand', maxWin: 'max_win',
};

// V3, PSB №2: попап из слоёв дизайнера, Spine (js/volt-coins-royale-r2/popup-fx.js).
// Узел = «ядро» (заголовок + панель), лучи и монеты Spine рисует вокруг.
function v3PopWidth(m) {
  const [w, h] = m.core;
  const ar = w / h;
  return isMobileLayout()
    ? `min(${Math.round(w * 0.9)}px, ${ar > 1.5 ? 78 : 72}vw, ${(44 * ar).toFixed(1)}vh)`
    : `min(${Math.round(w * 0.95)}px, ${((w / 1932) * 100).toFixed(1)}vw, ${(50 * ar).toFixed(1)}vh)`;
}

function v3PopupNode(key, text, extraClass = '') {
  const root = document.createElement('div');
  root.className = `game-popup is-art is-v3pop ${extraClass}`.trim();
  const m = VoltPop.dress(root, key);
  root.style.width = v3PopWidth(m);
  root.insertAdjacentHTML('beforeend', `<div class="game-popup__panel" style="${VoltPop.box(m.panel)}"><span class="game-popup__value"></span></div>`);
  root.querySelector('.game-popup__value').textContent = text;
  root._popKey = key;
  return root;
}

// Попап выехал: Spine-копия под узлом (если есть); handle.hide() — на выходе.
function popFxShow(node) {
  if (node && node._rpKey && window.RoyalPop) return RoyalPop.show(node);
  return node && node._popKey && window.VoltPop ? VoltPop.show(node._popKey, node) : null;
}

function artPopupNode(artKey, text, extraClass = '') {
  if (window.VoltPop && VoltPop.has(artKey)) return v3PopupNode(artKey, text, extraClass);
  const a = POPUP_ART[artKey];
  const root = document.createElement('div');
  root.className = `game-popup is-art ${extraClass}`.trim();
  root.style.setProperty('--art-ar', `${a.w} / ${a.h}`);
  root.style.setProperty('--art-w', `${a.w}`);
  // Продукт: в 1.5 раза меньше прежнего (было min(900px, 94/86vw, 66% высоты)).
  root.style.width = `min(600px, ${isMobileLayout() ? 63 : 57}vw, ${((44 * a.w) / a.h).toFixed(1)}vh)`;
  const p = a.panel;
  root.innerHTML = `
    <img class="game-popup__art" src="${ASSET_ROOT}/popups/${artKey}.webp?v=3" alt="">
    <div class="game-popup__panel" style="left:${p.l * 100}%;top:${p.t * 100}%;width:${p.w * 100}%;height:${p.h * 100}%">
      <span class="game-popup__value"></span>
    </div>`;
  root.querySelector('.game-popup__value').textContent = text;
  return root;
}

function buildPopupNode(key, amount) {
  const cfg = POPUP_CONFIG[key] || { title: key };
  const artKey = POPUP_ART_KEY[key];
  // Royal Coins: курсивный заголовок + плашка суммы (js/volt-coins-royale-r2/royal-popup.js)
  if (window.RoyalPop && artKey) {
    return RoyalPop.node(artKey, cfg.hideAmount ? (cfg.sub || '') : formatAmount(amount), { caption: Boolean(cfg.hideAmount) });
  }
  if (artKey && (POPUP_ART[artKey] || (window.VoltPop && VoltPop.has(artKey)))) {
    return artPopupNode(artKey, cfg.hideAmount ? (cfg.sub || '') : formatAmount(amount),
      cfg.hideAmount ? 'is-caption' : '');
  }
  const root = document.createElement('div');
  root.className = 'game-popup';
  if (cfg.coin) {
    const coin = document.createElement('img');
    coin.className = 'game-popup__coin';
    coin.src = symbolSrc(cfg.coin);
    coin.alt = '';
    root.appendChild(coin);
  }
  if (cfg.sub) {
    const sub = document.createElement('div');
    sub.className = 'game-popup__sub';
    sub.textContent = cfg.sub;
    root.appendChild(sub);
  }
  const title = document.createElement('div');
  title.className = 'game-popup__title';
  title.textContent = cfg.title;
  root.appendChild(title);
  if (!cfg.hideAmount) {
    const amountEl = document.createElement('div');
    amountEl.className = 'game-popup__amount';
    amountEl.textContent = formatAmount(amount);
    root.appendChild(amountEl);
  }
  return root;
}

const BIG_WIN_KEYS = new Set(['bigWin', 'megaWin', 'epicWin', 'grandWin', 'holdWinTotal', 'maxWin']);

function playPopupSequence(key, amount = 0, holdMs = 2500, { ownDim = true, opaque = false } = {}) {
  if (!POPUP_CONFIG[key]) return Promise.resolve();
  return new Promise((resolve) => {
    let node = null;
    let dimmed = false;
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      clearTimeout(safetyTimer);
      if (node) node.remove();
      if (dimmed) popScreenDim(opaque);
      if (BIG_WIN_KEYS.has(key)) fx('bigWin', false);
      resolve();
    };
    const safetyTimer = setTimeout(finish, holdMs + 8000);
    (async () => {
      Sound.playSfx('popupOpen');
      if (ownDim) {
        pushScreenDim(opaque);
        dimmed = true;
        await wait(DIM_TRANSITION_MS);
      }
      node = buildPopupNode(key, amount);
      document.getElementById('screen').appendChild(node);
      void node.offsetWidth;
      node.classList.add('is-in');
      const popFx = popFxShow(node);
      // GDD: Big Win — дуги катушек на пике счётчика.
      if (BIG_WIN_KEYS.has(key)) fx('bigWin', true);
      await wait(POPUP_ENTER_MS + holdMs + (popFx ? 400 : 0));
      Sound.playSfx('popupClose');
      if (popFx) popFx.hide();
      node.classList.remove('is-in');
      node.classList.add('is-out');
      await wait(POPUP_EXIT_MS);
      finish();
    })().catch((err) => {
      console.error(`[volt] popup "${key}" failed:`, err);
      finish();
    });
  });
}

function playPopup(key, amount = 0, holdMs = 2500) {
  return playPopupSequence(key, amount, holdMs, { ownDim: true });
}

// --- Награда джекпота --------------------------------------------------------

const JACKPOT_AWARD_HOLD_MS = 2200;
const TIER_COLORS = {
  mini: ['#df8d52', '#ffd0a6'],
  minor: ['#cfd8e4', '#ffffff'],
  major: ['#ffc93c', '#fff0a8'],
  grand: ['#bfefff', '#ffffff'],
};

// Попапы MINI / MINOR / MAJOR сняты (2026-11-05, продукт): джекпот-монета —
// только звук и вспышка своей плашки, попап остаётся у GRAND (9/9).
const JACKPOT_PLATE_FLASH_MS = 1100;

function playJackpotAward(tier) {
  const value = JACKPOT_VALUE_BY_TIER[tier];
  if (!value) return Promise.resolve();
  if (tier !== 'grand') {
    const plate = document.querySelector(`.jp--${tier}`);
    Sound.playSfx(`jackpot_${tier}`);
    if (plate) plate.classList.add('is-won');
    return wait(JACKPOT_PLATE_FLASH_MS).then(() => { if (plate) plate.classList.remove('is-won'); });
  }
  return new Promise((resolve) => {
    let node = null;
    let done = false;
    const plate = document.querySelector(`.jp--${tier}`);
    const finish = () => {
      if (done) return;
      done = true;
      clearTimeout(safety);
      if (node) node.remove();
      if (plate) plate.classList.remove('is-won');
      popScreenDim(false);
      resolve();
    };
    const safety = setTimeout(finish, JACKPOT_AWARD_HOLD_MS + 8000);
    (async () => {
      Sound.playSfx('jackpotReveal');
      setTimeout(() => Sound.playSfx(`jackpot_${tier}`), 350);
      if (plate) plate.classList.add('is-won');
      if (tier === 'grand') fx('grandDischarge');
      pushScreenDim(false);
      await wait(DIM_TRANSITION_MS);
      if (window.RoyalPop) {
        node = RoyalPop.node(`jp_${tier}`, formatAmount(value * jackpotBet));
      } else if (window.VoltPop && VoltPop.has(`jp_${tier}`)) {
        // V3, PSB №2: GRAND JACKPOT! в арте, в панели — только сумма.
        node = v3PopupNode(`jp_${tier}`, formatAmount(value * jackpotBet));
      } else if (POPUP_ART[`jp_${tier}`]) {
        // V2: плашка тира из ряда джекпотов (имя тира на ярлыке), JACKPOT + сумма — в панели.
        node = artPopupNode(`jp_${tier}`, formatAmount(value * jackpotBet), 'is-jackpot');
      } else {
        node = document.createElement('div');
        node.className = 'game-popup is-jackpot';
        const [c, lt] = TIER_COLORS[tier];
        node.style.setProperty('--tier-color', c);
        node.style.setProperty('--tier-lt', lt);
        node.innerHTML = `
          <img class="game-popup__coin" src="${symbolSrc(tier === 'grand' ? 'coin' : `coin_${tier}`)}" alt="">
          <div class="game-popup__sub">${tier === 'grand' ? '9 / 9 — JACKPOT' : 'JACKPOT'}</div>
          <div class="game-popup__title">${tier.toUpperCase()}</div>
          <div class="game-popup__amount">${formatAmount(value * jackpotBet)}</div>
        `;
      }
      document.getElementById('screen').appendChild(node);
      void node.offsetWidth;
      node.classList.add('is-in');
      const popFx = popFxShow(node);
      await wait(POPUP_ENTER_MS + JACKPOT_AWARD_HOLD_MS + (popFx ? 600 : 0));
      if (popFx) popFx.hide();
      node.classList.remove('is-in');
      node.classList.add('is-out');
      await wait(POPUP_EXIT_MS);
      finish();
    })().catch((err) => {
      console.error('[volt] jackpot award failed:', err);
      finish();
    });
  });
}

// --- Диалог покупки ----------------------------------------------------------

let buyDialogOpen = false;

function showBuyBonusDialog({ betSteps, betIndex, costMultiplier, currency, balance }) {
  if (buyDialogOpen) return Promise.resolve({ confirmed: false, betIndex });
  buyDialogOpen = true;
  return new Promise((resolve) => {
    let index = betIndex;
    pushScreenDim(false);
    Sound.playSfx('popupOpen');
    const node = document.createElement('div');
    const v3 = window.VoltPop && VoltPop.has('buy_bonus');
    node.className = v3 ? 'buy-dialog is-art is-v3pop' : POPUP_ART.buy_bonus ? 'buy-dialog is-art' : 'buy-dialog';
    const bp = POPUP_ART.buy_bonus && POPUP_ART.buy_bonus.panel;
    if (window.RoyalPop) {
      // Royal Coins: курсивный заголовок, цена на плашке, ставка и ✕/✓ под ней
      node.className = 'buy-dialog rp rp--buy';
      node.innerHTML = `
        <div class="rp__halo"></div>
        <div class="rp__sub">HOLD &amp; WIN</div>
        <div class="rp__title" style="--rp-title:17cqw"><span data-text="Buy Bonus">Buy Bonus</span></div>
        <div class="rp__plate"><span class="buy-dialog__price" data-price></span></div>
        <div class="buy-dialog__bet">
          <button class="buy-dialog__step" data-step="-1" type="button" aria-label="Уменьшить ставку">−</button>
          <span class="buy-dialog__bet-value" data-bet></span>
          <button class="buy-dialog__step" data-step="1" type="button" aria-label="Увеличить ставку">+</button>
        </div>
        <div class="buy-dialog__note" data-note></div>
        <div class="buy-dialog__actions">
          <button class="buy-dialog__answer buy-dialog__answer--no" data-answer="0" type="button" aria-label="Отмена">✕</button>
          <button class="buy-dialog__answer buy-dialog__answer--yes" data-answer="1" type="button" aria-label="Купить раунд">✓</button>
        </div>`;
    } else if (v3) {
      // V3, PSB №2: BUY BONUS · Hold'n'Win, в тёмной панели — цена и ставка,
      // ✕/✓ нарисованы в арте, поверх — прозрачные кнопки.
      const m = VoltPop.dress(node, 'buy_bonus');
      node.style.width = v3PopWidth(m);
      node._popKey = 'buy_bonus';
      node.insertAdjacentHTML('beforeend', `
        <div class="buy-dialog__panel" style="${VoltPop.box(m.panel)}">
          <div class="buy-dialog__price" data-price></div>
          <div class="buy-dialog__bet">
            <button class="buy-dialog__step" data-step="-1" type="button" aria-label="Уменьшить ставку">−</button>
            <span class="buy-dialog__bet-value" data-bet></span>
            <button class="buy-dialog__step" data-step="1" type="button" aria-label="Увеличить ставку">+</button>
          </div>
        </div>
        <span class="buy-dialog__note" data-note hidden></span>
        <button class="buy-dialog__hit" data-answer="0" type="button" aria-label="Отмена" style="${VoltPop.box(m.decline)}"></button>
        <button class="buy-dialog__hit" data-answer="1" type="button" aria-label="Купить раунд" style="${VoltPop.box(m.accept)}"></button>`);
    } else node.innerHTML = bp ? `
      <div class="buy-dialog__banner" style="--art-ar:${POPUP_ART.buy_bonus.w} / ${POPUP_ART.buy_bonus.h}">
        <img class="game-popup__art" src="${ASSET_ROOT}/popups/buy_bonus.webp?v=2" alt="">
        <div class="buy-dialog__panel" style="left:${bp.l * 100}%;top:${bp.t * 100}%;width:${bp.w * 100}%;height:${bp.h * 100}%">
          <div class="buy-dialog__note" data-note></div>
          <div class="buy-dialog__price" data-price></div>
          <div class="buy-dialog__bet">
            <button class="buy-dialog__step" data-step="-1" type="button" aria-label="Уменьшить ставку">−</button>
            <span class="buy-dialog__bet-value" data-bet></span>
            <button class="buy-dialog__step" data-step="1" type="button" aria-label="Увеличить ставку">+</button>
          </div>
        </div>
      </div>
      <div class="buy-dialog__actions">
        <button class="buy-dialog__answer buy-dialog__answer--no" data-answer="0" type="button" aria-label="Отмена">✕</button>
        <button class="buy-dialog__answer buy-dialog__answer--yes" data-answer="1" type="button" aria-label="Купить раунд">✓</button>
      </div>
    ` : `
      <div class="buy-dialog__title">BUY HOLD &amp; WIN</div>
      <div class="buy-dialog__note" data-note></div>
      <div class="buy-dialog__price" data-price></div>
      <div class="buy-dialog__bet">
        <button class="buy-dialog__step" data-step="-1" type="button" aria-label="Уменьшить ставку">−</button>
        <span class="buy-dialog__bet-value" data-bet></span>
        <button class="buy-dialog__step" data-step="1" type="button" aria-label="Увеличить ставку">+</button>
      </div>
      <div class="buy-dialog__actions">
        <button class="buy-dialog__answer buy-dialog__answer--no" data-answer="0" type="button" aria-label="Отмена">✕</button>
        <button class="buy-dialog__answer buy-dialog__answer--yes" data-answer="1" type="button" aria-label="Купить раунд">✓</button>
      </div>
    `;
    document.getElementById('screen').appendChild(node);
    void node.offsetWidth;
    node.classList.add('is-in');
    const popFx = popFxShow(node);
    const render = () => {
      const bet = betSteps[index];
      const cost = bet * costMultiplier;
      node.querySelector('[data-price]').textContent = `${formatAmount(cost)} ${currency}`;
      node.querySelector('[data-bet]').textContent = `BET ${formatAmount(bet)}`;
      const affordable = balance == null || cost <= balance;
      const yes = node.querySelector('[data-answer="1"]');
      yes.disabled = !affordable;
      yes.style.opacity = affordable ? '' : '0.35';
      node.querySelector('[data-note]').textContent = affordable
        ? 'Раунд запускается сразу, ставка списывается один раз'
        : 'Не хватает баланса — уменьшите ставку';
    };
    render();
    let answered = false;
    const answer = (confirmed) => {
      if (answered) return;
      answered = true;
      Sound.playSfx('click');
      if (popFx) popFx.hide();
      node.classList.remove('is-in');
      setTimeout(() => {
        node.remove();
        popScreenDim(false);
        buyDialogOpen = false;
        resolve({ confirmed, betIndex: index });
      }, POPUP_EXIT_MS);
    };
    node.querySelectorAll('[data-step]').forEach((btn) => {
      btn.addEventListener('click', () => {
        Sound.playSfx('click');
        index = Math.min(betSteps.length - 1, Math.max(0, index + Number(btn.dataset.step)));
        render();
      });
    });
    node.querySelectorAll('[data-answer]').forEach((btn) => {
      btn.addEventListener('click', () => answer(btn.dataset.answer === '1'));
    });
  });
}

// --- Hold & Win --------------------------------------------------------------
//
// Истинный hold: залипшая монета не двигается, крутятся только пустые ячейки,
// каждая своей мини-лентой.

const RESPIN_COUNT = 3;                 // = hold_and_win.respin_count сида
const HOLD_AND_WIN_RESPIN_PAUSE_MS = 700;
const HOLD_AND_WIN_COIN_PAUSE_MS = 1900;   // + молния в табличку и её заполнение
const HW_CELL_SPIN_MS = 620;
const HW_CELL_SPIN_FILLER = 8;
const HW_COIN_FILLER_CHANCE = 0.07;     // = respin_land_weights coin 7 / 100

const coinKey = (row, col) => `${row}-${col}`;
let holdAndWinLocked = null;

function buildHoldAndWinGrid(locked) {
  const grid = [[], [], []];
  for (let col = 0; col < GRID_COLS; col++) {
    for (let row = 0; row < GRID_ROWS; row++) {
      grid[row][col] = locked.has(coinKey(row, col)) ? 'coin' : 'blank';
    }
  }
  return grid;
}

function paintLockedCoins(locked) {
  for (const info of cellInfos) if (info) clearCoinFace(info);
  for (const [key, coin] of locked) {
    const [row, col] = key.split('-').map(Number);
    const info = cellInfos[row * GRID_COLS + col];
    if (info) showCoinFace(info, coinFaceFor(coin.kind, coin.value));
  }
}

// tick — респин без монеты: гаснущая цифра «выбивается» (вспышка, искры,
// табличка вздрагивает); reset — заполнение 1→2→3 после молнии от монеты.
function restartClass(el, cls) {
  el.classList.remove(cls);
  void el.offsetWidth;
  el.classList.add(cls);
}
function setRespinCounter(value, reset = false, tick = false) {
  const el = document.getElementById('respinValue');
  if (!el) return;
  el.textContent = value;
  // V3 деск: табличка 1-2-3 у рамы — горят цифры до оставшегося числа респинов
  const plate = document.getElementById('v3Resp');
  // классы прошлого события снимаем, иначе заполнение перебивает «ход»
  if (plate && (tick || reset)) {
    plate.classList.remove('is-fill', 'is-reset', 'is-tick');
    plate.querySelectorAll('.v3resp__n').forEach((n) => n.classList.remove('is-tick'));
  }
  document.querySelectorAll('#v3Resp .v3resp__n').forEach((n) => {
    const wasOn = n.classList.contains('is-on');
    n.classList.toggle('is-on', Number(n.dataset.n) <= value);
    if (tick && wasOn && !n.classList.contains('is-on')) {
      restartClass(n, 'is-tick');
      fx('counterTick', n);
    }
  });
  if (plate && tick) restartClass(plate, 'is-tick');
  if (reset && plate) {
    restartClass(plate, 'is-reset');
    restartClass(plate, 'is-fill');
  }
  // Ревью 2: визуальный счётчик — три «заряда»; гаснут по одному.
  const pips = document.getElementById('respinPips');
  if (pips) {
    if (pips.children.length !== RESPIN_COUNT) {
      pips.innerHTML = Array.from({ length: RESPIN_COUNT }, () => '<span class="respin-pip"></span>').join('');
      if (typeof applyUiArt === 'function') applyUiArt();   // лампы — в гнёзда плашки
    }
    [...pips.children].forEach((pip, i) => pip.classList.toggle('is-on', i < value));
    if (reset) {
      pips.classList.remove('is-reset');
      void pips.offsetWidth;
      pips.classList.add('is-reset');
    }
  }
  if (reset) {
    el.classList.remove('is-reset');
    void el.offsetWidth;
    el.classList.add('is-reset');
  }
}

function spinCellTo(info, code, delayMs, face = null) {
  return new Promise((resolve) => {
    setTimeout(() => {
      const spinner = document.createElement('div');
      spinner.className = 'cell-spinner';
      const strip = document.createElement('div');
      strip.className = 'cell-spinner__strip';
      const filler = () => (Math.random() < HW_COIN_FILLER_CHANCE ? 'coin' : 'blank');
      for (const [i, itemCode] of [code, ...Array.from({ length: HW_CELL_SPIN_FILLER }, filler)].entries()) {
        const item = document.createElement('div');
        if (i === 0 && face) {
          item.appendChild(makeCoinFace(face));
          item.style.position = 'relative';
          applyCoinLook(item, face);
        }
        item.className = 'cell-spinner__item';
        if (itemCode !== 'blank') {
          const img = document.createElement('img');
          img.decoding = 'async';
          img.src = symbolSrc(i === 0 && face ? face.art : itemCode === 'coin' ? 'coin_value' : itemCode);
          item.insertBefore(img, item.firstChild);
        }
        strip.appendChild(item);
      }
      spinner.appendChild(strip);
      info.cell.appendChild(spinner);
      info.img.style.visibility = 'hidden';
      strip.style.transform = `translateY(${-HW_CELL_SPIN_FILLER * rowStep}px)`;
      void strip.offsetHeight;
      strip.style.transition = `transform ${HW_CELL_SPIN_MS}ms cubic-bezier(0.19, 0.79, 0.24, 1)`;
      strip.style.transform = 'translateY(0px)';
      let settled = false;
      const finish = () => {
        if (settled) return;
        settled = true;
        spinner.remove();
        setCellSymbol(info, code).then(() => {
          if (face) showCoinFace(info, face);
          resolve();
        });
      };
      strip.addEventListener('transitionend', (event) => {
        if (event.propertyName === 'transform') finish();
      });
      setTimeout(finish, HW_CELL_SPIN_MS + 250);
    }, delayMs);
  });
}

async function respinEmptyCells(locked, landing) {
  const tasks = [];
  for (let col = 0; col < GRID_COLS; col++) {
    for (let row = 0; row < GRID_ROWS; row++) {
      const key = coinKey(row, col);
      if (locked.has(key)) continue;
      const info = cellInfos[row * GRID_COLS + col];
      if (!info) continue;
      const coin = landing.get(key);
      tasks.push(spinCellTo(info, coin ? 'coin' : 'blank', col * REEL_LAND_STAGGER_MS,
        coin ? coinFaceFor(coin.kind, coin.value) : null));
    }
  }
  await Promise.all(tasks);
}

// Монеты триггера уже лежат на поле — они залипают и показывают номиналы,
// всё остальное гаснет в пустые ячейки. Раунд ждёт нажатия Spin.
async function enterHoldAndWinWaitingState(result) {
  const locked = new Map();
  for (const c of result.initial || []) locked.set(coinKey(c.row, c.col), { value: c.value, kind: c.kind });
  // Сначала — что сработало: линия из трёх монет загорается молнией, её
  // монеты пульсируют, остальное притухает. Потом вход в раунд.
  const grid = buildHoldAndWinGrid(locked);
  const lines = coinLines(grid);
  const lineCells = new Set();
  for (const n of lines) PAYLINES[n - 1].forEach((row, col) => lineCells.add(row * GRID_COLS + col));
  for (const [i, info] of cellInfos.entries()) {
    if (!info) continue;
    if (lineCells.has(i)) previewSymbolWin(info);
    else setCellDimmed(info, !locked.has(coinKey(info.row, info.col)));
  }
  if (lines.length) {
    fx('setWin', true);
    fx('showCells', [...lineCells].map((i) => cellInfos[i].cell));
    for (const i of lineCells) fx('coinLanded', cellInfos[i].cell);
  }
  Sound.playSfx('holdWinTrigger');
  await wait(1500);
  teardownCellInstances();
  await enterBonusMode();
  await applyGrid(buildHoldAndWinGrid(locked));
  holdAndWinLocked = locked;
  paintLockedCoins(locked);
  setRespinCounter(RESPIN_COUNT);
  setRoundCharge(locked.size);
  syncChargeCells(locked, RESPIN_COUNT);
  return locked;
}

// Пустые ячейки раунда «заряжаются» (fx.js cellIdleSync, ?cells=…): уровень
// растёт, когда респинов меньше; последняя пустая ячейка — максимум.
function chargeLevel(locked, respinsLeft) {
  const empty = GRID_COLS * GRID_ROWS - locked.size;
  return empty === 1 ? 3 : Math.max(0, Math.min(2, RESPIN_COUNT - respinsLeft));
}
function emptyCellEls(locked) {
  return cellInfos.filter((info) => info && !locked.has(coinKey(info.row, info.col))).map((info) => info.cell);
}
function syncChargeCells(locked, respinsLeft) {
  fx('cellIdleSync', emptyCellEls(locked), chargeLevel(locked, respinsLeft));
}

async function runHoldAndWinSequence(result, locked, baseGrid = null) {
  const wonTiers = [];
  const noteTier = (kind) => {
    if (JACKPOT_TIERS.includes(kind) && !wonTiers.includes(kind)) wonTiers.push(kind);
  };
  for (const [, coin] of locked) noteTier(coin.kind);

  let respinsLeft = RESPIN_COUNT;
  for (const respin of result.respins) {
    const landing = new Map(respin.landed.map((c) => [coinKey(c.row, c.col), { value: c.value, kind: c.kind }]));
    // звук нажатия на спин — как у базового спина, иначе респин звучит глухо
    Sound.playSfx('spinStart');
    v3NeonSpeed(2);
    fx('cellCharge');
    await respinEmptyCells(locked, landing);
    v3NeonSpeed(1);
    if (respin.landed.length) v3NeonBoost(2.5, 1500);
    for (const [key, coin] of landing) locked.set(key, coin);
    holdAndWinLocked = locked;
    paintLockedCoins(locked);
    setRoundCharge(locked.size);

    respinsLeft = respin.landed.length ? RESPIN_COUNT : respinsLeft - 1;
    fx('cellResolve', respin.landed.map((c) => cellInfos[c.row * GRID_COLS + c.col]?.cell).filter(Boolean),
      chargeLevel(locked, respinsLeft));
    // 2026-11-09: без монеты — цифра гаснет с ударом; с монетой табличка
    // заполняется, когда в неё попадёт молния от монеты (ниже), не сразу.
    let refilled = false;
    const refill = () => {
      if (refilled) return;
      refilled = true;
      setRespinCounter(RESPIN_COUNT, true);
      Sound.playSfx('resetCounter');
    };
    const strikeLanded = respin.landed.some((c) => JACKPOT_TIERS.includes(c.kind) && fx('hasStrike', c.kind));
    if (respin.landed.length) setTimeout(refill, strikeLanded ? 2800 : 1500);   // страховка, если FX нет
    else {
      setRespinCounter(Math.max(0, respinsLeft), false, true);
      Sound.playSfx('respinCount');
    }
    const counterEl = document.getElementById('v3Resp');

    const strikes = [];
    for (const [ci, c] of respin.landed.entries()) {
      noteTier(c.kind);
      const info = cellInfos[c.row * GRID_COLS + c.col];
      if (!info) continue;
      // 2026-11-23: джекпот-монета подлетает, в неё бьют молнии катушек, по ободу
      // бежит молния, через ~секунду монета садится на место (fx/jp_strike_<tier>);
      // раунд ждёт конца клипа. Нет скелета — прежняя цепочка ниже.
      if (JACKPOT_TIERS.includes(c.kind) && fx('hasStrike', c.kind)) {
        dropSymbolFx(info);
        info.cell.classList.add('is-fx');
        const plate = document.querySelector(`.jp--${c.kind}`);
        const ms = fx('jackpotStrike', info.cell, c.kind, () => {
          Sound.playSfx('jackpotCoin');
          fx('arcToPlate', info.cell, plate);
          lightJackpot(c.kind);
          if (c.kind !== 'grand') v3NeonTone(c.kind, 2500);
        });
        strikes.push(wait(ms).then(() => {
          info.cell.classList.remove('is-fx');
          Sound.playSfx('coinLock');
          if (!fx('coinToCounter', info.cell, counterEl, refill)) refill();
        }));
        continue;
      }
      // Hold & Win (2026-11-06): катушка искрит, молния бежит в монету,
      // при попадании монета играет выигрыш.
      // затем молния монета → табличка респинов, та заполняется
      fx('coilToCoin', info.cell, () => {
        playWinAnimationOnce(info);
        setTimeout(() => {
          if (!fx('coinToCounter', info.cell, counterEl, refill)) refill();
        }, 200 + ci * 120);
      });
      // Джекпот-монета: разряд идёт от неё к своей плашке (GDD).
      if (JACKPOT_TIERS.includes(c.kind)) {
        const plate = document.querySelector(`.jp--${c.kind}`);
        fx('arcToPlate', info.cell, plate);
        lightJackpot(c.kind);
        if (c.kind !== 'grand') v3NeonTone(c.kind, 2500);
      }
    }
    // все 9 ячеек в монетах — зелёный неон до выхода на базовый экран
    if (locked.size >= GRID_COLS * GRID_ROWS) v3NeonTone('green');
    if (respin.landed.length) {
      Sound.playSfx(respin.landed.some((c) => JACKPOT_TIERS.includes(c.kind)) ? 'jackpotCoin' : 'newCoin');
      setTimeout(() => Sound.playSfx('coinLock'), 260);
    }
    // новая монета: молния катушка → монета (0,65 с) и её выигрыш успевают до следующего респина
    if (strikes.length) {
      // джекпот-монета: удар + молния по ободу, затем табличка респинов
      await Promise.all(strikes);
      await wait(700);
    } else await wait(respin.landed.length ? HOLD_AND_WIN_COIN_PAUSE_MS : HOLD_AND_WIN_RESPIN_PAUSE_MS);
  }

  fx('cellIdleClear');
  await wait(300);
  // выплаты раунда — выигрыш: неон ×2.5 до выхода в базу
  v3NeonSpeed(2.5);
  for (const tier of wonTiers) await playJackpotAward(tier);
  // 9/9: полный разряд обеих катушек; попап GRAND — итогом раунда (ниже)
  const grand = Boolean(result.full_grid_jackpot);
  if (grand) {
    Sound.playSfx('gridComplete');
    fx('grandDischarge');
    // разряды в ячейки + два круга золотой молнии по раме (fx.js frameLap) до попапа GRAND
    await wait(2100);
  }

  // монеты слетаются в одну с суммарным множителем (2026-11-10)
  const dropCollect = await collectCoins(locked);
  if (dropCollect) dropCollect();

  // Итог раунда (2026-11-13, PSD дизайнера): после сбора монет — TOTAL WIN с
  // общим выигрышем (с дождём монет как у EPIC); поле 9/9 — GRAND. Сумма от
  // 1600 ставок — следом MAX WIN (дождь как у GRAND).
  if (!dropCollect) Sound.playSfx('coinCollect');
  const resultKey = holdWinResultPopup(result.total_win, grand);
  if (resultKey) {
    if (grand) {
      Sound.playSfx('jackpotReveal');
      setTimeout(() => Sound.playSfx('jackpot_grand'), 350);
    } else Sound.playSfx('roundTotalWin');
    await playPopup(resultKey, result.total_win, 3000);
  }
  if (isMaxWin(result.total_win, jackpotBet)) await playMaxWin(result.total_win);
  holdAndWinLocked = null;
  if (baseGrid) {
    await applyGrid(baseGrid);
    paintBaseFaces();
  }
  await leaveBonusMode();
  showTotalWin(result.total_win);
}

// Сбор монет (2026-11-10, локально): перед итоговым попапом Hold & Win —
// ходы кончились или поле 9/9 — все монеты слетаются в центр поля и
// сливаются в одну крупную, на ней набегает их суммарный множитель
// (номиналы + MINI/MINOR/MAJOR по лестнице; GRAND за 9/9 — в попапе).
const COLLECT_FLY_MS = 560;
const COLLECT_STAGGER_MS = 75;
const COLLECT_COUNT_MS = 700;
const COLLECT_HOLD_MS = 1100;

function coinsMultiplier(locked) {
  let x = 0;
  for (const coin of locked.values()) {
    x += JACKPOT_TIERS.includes(coin.kind) ? (JACKPOT_VALUE_BY_TIER[coin.kind] || 0) : (Number(coin.value) || 0);
  }
  return x;
}

async function collectCoins(locked) {
  const screenEl = document.getElementById('screen');
  const grid = document.getElementById('reelGrid');
  if (!screenEl || !grid || !locked || !locked.size) return null;
  const infos = [...locked.keys()].map((k) => {
    const [r, c] = k.split('-').map(Number);
    return cellInfos[r * GRID_COLS + c];
  }).filter(Boolean);
  if (!infos.length) return null;
  const sr = screenEl.getBoundingClientRect();
  const gr = grid.getBoundingClientRect();
  const cx = gr.left + gr.width / 2 - sr.left;
  const cy = gr.top + gr.height / 2 - sr.top;
  const layer = document.createElement('div');
  layer.className = 'coin-collect';
  screenEl.appendChild(layer);
  // от дальних к центру: центральная монета летит последней
  const dist = (info) => {
    const r = info.cell.getBoundingClientRect();
    return Math.hypot(r.left + r.width / 2 - sr.left - cx, r.top + r.height / 2 - sr.top - cy);
  };
  infos.sort((a, b) => dist(b) - dist(a));
  let cellW = 0;
  let cellH = 0;
  infos.forEach((info, i) => {
    const r = info.cell.getBoundingClientRect();
    cellW = r.width;
    cellH = r.height;
    const g = info.cell.cloneNode(true);
    g.classList.remove('is-winning', 'is-win-active', 'is-dimmed', 'is-fx');
    g.classList.add('coin-collect__ghost');
    Object.assign(g.style, { left: `${r.left - sr.left}px`, top: `${r.top - sr.top}px`, width: `${r.width}px`, height: `${r.height}px` });
    layer.appendChild(g);
    info.cell.classList.add('is-collected');
    const dx = cx - (r.left - sr.left + r.width / 2);
    const dy = cy - (r.top - sr.top + r.height / 2);
    g.animate([
      { transform: 'translate(0, 0) scale(1)', opacity: 1 },
      { transform: `translate(${-dx * 0.08}px, ${-dy * 0.08}px) scale(1.12)`, opacity: 1, offset: 0.22 },
      { transform: `translate(${dx}px, ${dy}px) scale(0.5)`, opacity: 1, offset: 0.9 },
      { transform: `translate(${dx}px, ${dy}px) scale(0.35)`, opacity: 0 },
    ], { duration: COLLECT_FLY_MS, delay: i * COLLECT_STAGGER_MS, easing: 'cubic-bezier(0.55, 0, 0.8, 0.3)', fill: 'forwards' });
    setTimeout(() => Sound.playSfx('coinLock'), i * COLLECT_STAGGER_MS + COLLECT_FLY_MS * 0.9);
  });
  await wait(COLLECT_FLY_MS * 0.9 + (infos.length - 1) * COLLECT_STAGGER_MS);

  // одна большая монета на месте слияния
  const mult = coinsMultiplier(locked);
  const big = document.createElement('div');
  big.className = 'coin-collect__big';
  const bw = cellW * 1.75;
  const bh = bw * 381 / 480;
  Object.assign(big.style, { left: `${cx - bw / 2}px`, top: `${cy - bh / 2}px`, width: `${bw}px`, height: `${bh}px` });
  big.innerHTML = `<img class="coin-collect__aura" src="${ASSET_ROOT}/symbols/coin_aura_1.png?v=${SYM_V}" alt="">`
    + `<img class="coin-collect__aura coin-collect__aura--2" src="${ASSET_ROOT}/symbols/coin_aura_2.png?v=${SYM_V}" alt="">`
    + `<img class="coin-collect__coin" src="${ASSET_ROOT}/symbols/coin_value.png?v=${SYM_V}" alt="">`
    + '<span class="coin-collect__burst"></span><span class="coin-collect__label"></span>';
  layer.appendChild(big);
  const label = big.querySelector('.coin-collect__label');
  const setLabel = (v) => {
    const chars = [...`x${v}`];
    label.textContent = '';
    if (chars.every((ch) => GLYPHS[ch])) {
      const row = glyphRow(chars);
      row.style.fontSize = `${Math.min(bh * 0.28, (bw * 0.42) / glyphRowWidth(chars)).toFixed(1)}px`;
      label.appendChild(row);
    } else label.textContent = `x${v}`;
  };
  setLabel(0);
  Sound.playSfx('coinCollect');
  fx('collectBurst', { x: cx + sr.left, y: cy + sr.top }, bw * 0.45);
  big.classList.add('is-in');
  // набегание множителя
  const t0 = performance.now();
  await new Promise((resolve) => {
    const step = () => {
      const k = Math.min(1, (performance.now() - t0) / COLLECT_COUNT_MS);
      setLabel(Math.round(mult * (1 - (1 - k) ** 3)));
      if (k < 1) requestAnimationFrame(step); else resolve();
    };
    // и в скрытой вкладке (rAF стоит) — по таймеру
    setTimeout(() => { setLabel(mult); resolve(); }, COLLECT_COUNT_MS + 400);
    requestAnimationFrame(step);
  });
  setLabel(mult);
  big.classList.add('is-done');
  Sound.playSfx('newCoin');
  await wait(COLLECT_HOLD_MS);
  return () => {
    big.classList.add('is-out');
    setTimeout(() => {
      layer.remove();
      for (const info of infos) info.cell.classList.remove('is-collected');
    }, 320);
  };
}

function holdWinResultPopup(total, grand) {
  if (grand) return 'grandWin';
  // без гранда при MAX WIN итог показывает сам MAX WIN
  if (isMaxWin(total, jackpotBet)) return null;
  return 'holdWinTotal';
}

function isMaxWin(total, bet) {
  return Number(bet) > 0 && Number(total) >= MAX_WIN_X * Number(bet);
}

function playMaxWin(amount) {
  Sound.playSfx('jackpotReveal');
  setTimeout(() => Sound.playSfx('jackpot_grand'), 350);
  return playPopup('maxWin', amount, 3500);
}

// --- Тест-панель (2026-11-05): столбик кнопок вместо «Варианты», видна и в боте ---
// Buy Bonus, все попапы, «Комбинация» (центральная линия, по нажатию — следующий
// по дороговизне символ) и «Все монеты» (9 монет x1 … MAJOR). Спины тут
// локальные: без сервера и без ставки, баланс не меняется.
const TEST_COMBO = ['horseshoe', 'star', 'bar', 'seven', 'bell', 'ingot', 'diamond', 'wild'];
// выплата за 3 в линию, в ставках (= сид, client paytable 2026-10-22)
const TEST_COMBO_PAY = { horseshoe: 2, star: 2.5, bar: 3.5, seven: 5, bell: 8, ingot: 12, diamond: 20, wild: 25 };
const TEST_COMBO_NAME = { horseshoe: 'Подкова', star: 'Звезда', bar: 'BAR', seven: '7', bell: 'Колокол', ingot: 'Батарейка', diamond: 'Бриллиант', wild: 'Wild' };
let testComboIndex = 0;

function testBet() {
  return typeof currentBet === 'function' ? currentBet() : 10;
}

async function testSpin(grid, faces = [], lineWins = null) {
  if (gameState.isSpinning || reelsBusy) return;
  gameState.isSpinning = true;
  try {
    teardownCellInstances();
    if (typeof hideWinHud === 'function') hideWinHud();
    for (const info of cellInfos) if (info) clearCoinFace(info);
    startReelLoop();
    await wait(350);
    await landReels(grid, { positions: faces }, { anticipate: false });
    if (lineWins) {
      Sound.playSfx('winPresent');
      playWinCells(lineWins);
    }
  } finally {
    gameState.isSpinning = false;
  }
}

function setupTestPanel() {
  const panel = document.createElement('div');
  panel.className = 'test-panel';
  const B = (id, label) => `<button type="button" data-test="${id}">${label}</button>`;
  // «Тест» сворачивает столбик; под ним — ссылка на страницу всех анимаций игры
  panel.innerHTML = '<details class="test-panel__toggle"><summary>Тест</summary></details>' +
    `<a class="test-panel__anim" href="volt-coins-royale-r2-anim-lab.html?v=${Date.now()}">Анимации</a>` +
    '<div class="test-panel__col">' + [
    B('buy', 'Buy Bonus'),
    B('pop:bigWin', 'Big Win'), B('pop:megaWin', 'Mega Win'), B('pop:epicWin', 'Epic Win'),
    B('jp:grand', 'Grand Jackpot'),
    B('pop:holdWinTotal', 'Total Win'), B('pop:maxWin', 'Max Win'),
    B('combo', `Комбинация · ${TEST_COMBO_NAME[TEST_COMBO[0]]}`),
    B('coins', 'Все монеты'),
    B('hwjp', 'H&W · джекпот-монеты'),
  ].join('') + '</div>';
  document.body.appendChild(panel);
  // на телефоне столбик закрыл бы барабаны: свёрнут, открывается тапом по «Тест»
  const toggle = panel.querySelector('.test-panel__toggle');
  const col = panel.querySelector('.test-panel__col');
  toggle.addEventListener('toggle', () => { col.hidden = !toggle.open; });
  toggle.open = !isMobileLayout();
  col.hidden = !toggle.open;
  const comboBtn = panel.querySelector('[data-test="combo"]');
  panel.addEventListener('click', async (e) => {
    const b = e.target.closest('button[data-test]');
    if (!b) return;
    const [kind, arg] = b.dataset.test.split(':');
    const bet = testBet();
    if (kind === 'buy') document.getElementById('buyBonusBtn')?.click();
    else if (kind === 'pop') {
      if (gameState.isSpinning) return;
      const mult = { bigWin: 15, megaWin: 30, epicWin: 60, holdWinTotal: 42, maxWin: MAX_WIN_X }[arg] || 0;
      if (arg === 'maxWin') playMaxWin(bet * mult);
      else {
        if (arg === 'holdWinTotal') Sound.playSfx('roundTotalWin');
        playPopup(arg, bet * mult, 2500);
      }
    } else if (kind === 'jp') {
      if (gameState.isSpinning) return;
      playJackpotAward(arg);
    } else if (kind === 'combo') {
      // центральная линия из одного символа, остальное — случайный наполнитель
      const code = TEST_COMBO[testComboIndex];
      const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
      const fill = FILLER_CODES.filter((c) => c !== code && c !== 'wild');
      const grid = [0, 1, 2].map((r) => [0, 1, 2].map(() => (r === 1 ? code : pick(fill))));
      // столбец не должен случайно собрать ту же тройку на других линиях
      await testSpin(grid, [], [{ payline: 1, amount: bet * TEST_COMBO_PAY[code], positions: [0, 1, 2].map((col) => ({ row: 1, col })) }]);
      testComboIndex = (testComboIndex + 1) % TEST_COMBO.length;
      comboBtn.textContent = `Комбинация · ${TEST_COMBO_NAME[TEST_COMBO[testComboIndex]]}`;
    } else if (kind === 'hwjp') {
      // Локальный раунд Hold & Win без сервера: линия из трёх монет по центру,
      // на респинах падают MINI, MINOR и MAJOR — каждая играет удар молнии
      // (fx/jp_strike_<tier>). Раунд стартует по кнопке Spin, как настоящий.
      if (gameState.isSpinning || gameState.pendingHoldAndWin) return;
      const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
      const fill = FILLER_CODES.filter((c) => c !== 'wild');
      const initial = [2, 5, 3].map((value, col) => ({ row: 1, col, kind: 'value', value }));
      const grid = [0, 1, 2].map((r) => [0, 1, 2].map(() => (r === 1 ? 'coin' : pick(fill))));
      await testSpin(grid, initial);
      const jp = (row, col, k) => ({ row, col, kind: k, value: JACKPOT_VALUE_BY_TIER[k] });
      const respins = [[jp(0, 1, 'mini')], [], [jp(2, 0, 'minor')], [jp(0, 2, 'major')], [], [], []]
        .map((landed) => ({ landed }));
      const x = 10 + ['mini', 'minor', 'major'].reduce((a, k) => a + JACKPOT_VALUE_BY_TIER[k], 0);
      const hw = { triggered: true, initial, respins, full_grid_jackpot: false, total_win: bet * x };
      gameState.pendingHoldAndWin = hw;
      gameState.pendingHoldAndWinLocked = await enterHoldAndWinWaitingState(hw);
    } else if (kind === 'coins') {
      const faces = [['value', 1], ['value', 3], ['value', 5], ['value', 10], ['value', 15], ['value', 25], ['mini', 0], ['minor', 0], ['major', 0]]
        .map(([k, v], i) => ({ row: Math.floor(i / 3), col: i % 3, kind: k, value: v }));
      await testSpin([0, 1, 2].map(() => ['coin', 'coin', 'coin']), faces);
    }
  });
}

// --- Dev ---------------------------------------------------------------------

function setupDevPanel() {
  document.querySelectorAll('[data-popup]').forEach((btn) => {
    btn.addEventListener('click', () => playPopup(btn.dataset.popup, 12345));
  });
  const jp = document.getElementById('devJackpot');
  if (jp) {
    jp.addEventListener('click', async () => {
      for (const tier of JACKPOT_TIERS) {
        const plate = document.querySelector(`.jp--${tier}`);
        const info = cellInfos[4];
        if (info) fx('arcToPlate', info.cell, plate);
        await wait(500);
        await playJackpotAward(tier);
      }
    });
  }
  // Спин с антиципацией: локально, без сервера и без ставки — на случайной
  // линии две монеты на 1-м и 2-м барабанах, 3-й крутится с антиципацией
  // (звук + заряд катушек) и всегда мимо (near-miss): третья монета тут
  // выглядела бы как триггер, а Hold & Win без сервера не запустится.
  const antic = document.getElementById('devAntic');
  if (antic) {
    antic.addEventListener('click', async () => {
      if (gameState.isSpinning || reelsBusy) return;
      gameState.isSpinning = true;
      try {
        const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
        const line = pick(PAYLINES);
        const grid = [0, 1, 2].map(() => [0, 1, 2].map(() => pick(FILLER_CODES.filter((c) => c !== 'wild'))));
        const faces = [];
        for (const col of [0, 1]) {
          grid[line[col]][col] = 'coin';
          faces.push({ row: line[col], col, kind: 'value', value: pick([1, 2, 3, 5]) });
        }
        startReelLoop();
        await wait(350);
        await landReels(grid, { positions: faces });
      } finally {
        gameState.isSpinning = false;
      }
    });
  }
  const lines = document.getElementById('devLines');
  if (lines) {
    lines.addEventListener('click', () => {
      teardownCellInstances();
      const rows = [[1, 1, 1], [0, 0, 0], [2, 2, 2], [0, 1, 2], [2, 1, 0]];
      playWinCells(rows.map((r, i) => ({
        payline: i + 1,
        positions: r.map((row, col) => ({ row, col })),
      })));
    });
  }
  document.getElementById('devFeatureScreen')?.addEventListener('click', () => showFeatureScreen());
  document.getElementById('devBonusScreen')?.addEventListener('click', () => showBonusScreen(RESPIN_COUNT));
  const light = document.getElementById('devLight');
  if (light) {
    light.addEventListener('click', () => {
      const off = !document.body.classList.contains('lights-off');
      document.body.classList.toggle('lights-off', off);
      light.setAttribute('aria-pressed', String(off));
      fx('setLights', !off);
    });
  }
}

// V3: неон в желобе рамы — на спине два бегунка на противоположных сторонах
// проявляются, проходят круг по часовой и гаснут (CSS .v3-neon.is-run).
function v3NeonRun() {
  const el = document.getElementById('v3Neon');
  if (!el || V3_NEON.raf) return;   // в бонусе неон и так крутится по кругу
  el.classList.remove('is-run');
  void el.getBoundingClientRect();
  el.classList.add('is-run');
}

// V3 бонус: неон крутится постоянно (круг за NEON_LAP_MS), на респине ×2,
// на выигрыше ×2.5 — скорость меняется плавно, фаза не прыгает. Цвет:
// джекпот-монета — её металл на время, 9/9 — зелёный до базового экрана.
const NEON_LAP_MS = 2000;
const NEON_PERIM = 2559;      // периметр rect в px (= CSS)
const V3_NEON = { raf: 0, phase: 0, speed: 1, base: 1, boost: 0, boostUntil: 0, last: 0, toneTimer: 0, locked: false };

function v3NeonLoop(on) {
  const el = document.getElementById('v3Neon');
  if (!el) return;
  const rects = [...el.querySelectorAll('rect')];
  if (!on) {
    cancelAnimationFrame(V3_NEON.raf);
    V3_NEON.raf = 0;
    el.classList.remove('is-loop');
    rects.forEach((r) => { r.style.strokeDashoffset = ''; });
    V3_NEON.locked = false;
    v3NeonTone(null);
    return;
  }
  if (V3_NEON.raf) return;
  el.classList.remove('is-run');
  el.classList.add('is-loop');
  Object.assign(V3_NEON, { phase: 0, speed: 1, base: 1, boost: 0, boostUntil: 0, last: performance.now() });
  const tick = (now) => {
    const dt = Math.min(0.1, (now - V3_NEON.last) / 1000);
    V3_NEON.last = now;
    const target = now < V3_NEON.boostUntil ? Math.max(V3_NEON.base, V3_NEON.boost) : V3_NEON.base;
    V3_NEON.speed += (target - V3_NEON.speed) * Math.min(1, dt * 5);
    V3_NEON.phase = (V3_NEON.phase + (dt * 1000 * V3_NEON.speed) / NEON_LAP_MS) % 1;
    const off = -V3_NEON.phase * NEON_PERIM;
    for (const r of rects) r.style.strokeDashoffset = String(r.classList.contains('v3-neon__tail') ? off + 360 : off);
    V3_NEON.raf = requestAnimationFrame(tick);
  };
  V3_NEON.raf = requestAnimationFrame(tick);
}

// mult — постоянная скорость (1 / 2 на респине); boost(mult, ms) — всплеск
function v3NeonSpeed(mult) { V3_NEON.base = mult; }
function v3NeonBoost(mult, ms) {
  V3_NEON.boost = mult;
  V3_NEON.boostUntil = performance.now() + ms;
}

function v3NeonTone(tone, ms = 0) {
  const el = document.getElementById('v3Neon');
  if (!el) return;
  clearTimeout(V3_NEON.toneTimer);
  if (V3_NEON.locked && tone !== null) return;
  if (tone === 'green') V3_NEON.locked = true;
  if (tone) el.dataset.tone = tone; else delete el.dataset.tone;
  if (tone && ms) V3_NEON.toneTimer = setTimeout(() => { if (!V3_NEON.locked) delete el.dataset.tone; }, ms);
}

// --- Вьюпорт и фон -----------------------------------------------------------

// V3: десктоп — макет дизайнера (PSB 30.10) 1932x940; портрет — как в V2.
// Мобила: 727x1318 = 800x1450 / 1.1 — всё на 10% крупнее, рама (698) = 96% ширины.
const DESIGN = { desktop: { w: 1932, h: 940 }, mobile: { w: 727, h: 1318 } };
// Натуральные размеры фонов — по ним считается cover-прямоугольник для
// привязки Spine-фона (катушки нарисованы в картинке).
const BG_SIZE = { desktop: { w: 1798, h: 875 }, mobile: { w: 931, h: 1690 } };

function updateStageScale() {
  const screenEl = document.getElementById('screen');
  const vw = screenEl.clientWidth || document.documentElement.clientWidth;
  const vh = screenEl.clientHeight || document.documentElement.clientHeight;
  const d = isMobileLayout() ? DESIGN.mobile : DESIGN.desktop;
  const scale = Math.min(vw / d.w, vh / d.h);
  document.documentElement.style.setProperty('--stage-scale', String(scale));
  document.documentElement.style.setProperty('--design-w', `${d.w}px`);
  document.documentElement.style.setProperty('--design-h', `${d.h}px`);
  // V3: общий стиль макета — body.v3; раскладка — v3d (деск, PSB) / v3m (мобила)
  document.body.classList.add('v3');
  document.body.classList.toggle('v3d', !isMobileLayout());
  document.body.classList.toggle('v3m', isMobileLayout());
  readCellDims();
  layoutBg();
}

// V3: фон макета 1948x1096, его центр = центр сцены (в PSB он лежит с
// (-8,-78)); cover, но не мельче сцены, иначе на деске съедет под автоматом.
// На мобиле тот же фон — cover по высоте, видна середина с дверью сейфа.
const V3_BG = { w: 1948, h: 1096 };
// Мобила: свой портретный фон (дверь сейфа сверху, пол снизу), просто cover.
const V3_BG_MOB = { w: 805, h: 1431 };
function layoutV3Bg() {
  const screenEl = document.getElementById('screen');
  const bg = document.getElementById('bgLayer');
  if (!bg) return;
  const vw = screenEl.clientWidth;
  const vh = screenEl.clientHeight;
  const mob = isMobileLayout();
  const B = mob ? V3_BG_MOB : V3_BG;
  const s = parseFloat(document.documentElement.style.getPropertyValue('--stage-scale')) || 1;
  const k = mob ? Math.max(vw / B.w, vh / B.h) : Math.max(s, vw / B.w, vh / B.h);
  Object.assign(bg.style, {
    inset: 'auto', objectFit: 'fill', width: `${B.w * k}px`, height: `${B.h * k}px`,
    left: `${(vw - B.w * k) / 2}px`, top: `${(vh - B.h * k) / 2}px`,
  });
}

function layoutBg() {
  layoutV3Bg();
  const screenEl = document.getElementById('screen');
  const anchor = document.getElementById('bgAnchor');
  if (!anchor) return;
  const vw = screenEl.clientWidth;
  const vh = screenEl.clientHeight;
  const b = isMobileLayout() ? BG_SIZE.mobile : BG_SIZE.desktop;
  const k = Math.max(vw / b.w, vh / b.h);
  const w = b.w * k;
  const h = b.h * k;
  Object.assign(anchor.style, {
    left: `${(vw - w) / 2}px`, top: `${(vh - h) / 2}px`, width: `${w}px`, height: `${h}px`,
  });
}

function setBackground() {
  const bgSrc = `${ASSET_ROOT}/v3/${isMobileLayout() ? 'bg_mob' : 'bg_desk'}.jpg?v=r3b`;
  const bg = document.getElementById('bgLayer');
  if (!bg.src.endsWith(bgSrc)) bg.src = bgSrc;
  // V3: катушки из макета (левая и правая — разные картинки, без зеркала)
  const coils = { coilLeft: isMobileLayout() ? 'v3/coil_m.png?v=13' : 'v3/coil_l.png?v=13', coilRight: 'v3/coil_r.png' };
  for (const [id, src] of Object.entries(coils)) {
    const el = document.getElementById(id);
    if (el && !el.src.endsWith(src)) el.src = `${ASSET_ROOT}/${src}`;
  }
}

let lastMobile = null;
let pendingDeviceRebuild = false;

async function handleResize() {
  updateStageScale();
  const nowMobile = isMobileLayout();
  if (nowMobile === lastMobile) return;
  lastMobile = nowMobile;
  setBackground();
  pendingDeviceRebuild = true;
  await flushDeviceRebuild();
}

async function flushDeviceRebuild() {
  if (!pendingDeviceRebuild || reelsBusy) return;
  pendingDeviceRebuild = false;
  const snapshot = cellInfos.map((info) => (info ? info.symbol : null));
  teardownCellInstances();
  buildReelGrid();
  await Promise.all(cellInfos.map((info, i) => setCellSymbol(info, snapshot[i] || info.symbol)));
  if (holdAndWinLocked) paintLockedCoins(holdAndWinLocked);
  else paintBaseFaces();
}

// --- Прелоадер ---------------------------------------------------------------

const PRELOAD_TIMEOUT_MS = 12000;

function preloadImage(src) {
  const img = new Image();
  img.src = src;
  return img.decode ? img.decode() : new Promise((res) => { img.onload = res; img.onerror = res; });
}

function preloadAssets() {
  const P = window.Preloader;
  const track = (promise) => {
    if (P) P.add(1);
    return Promise.resolve(promise).catch(() => {}).finally(() => { if (P) P.step(); });
  };
  const tasks = [];
  for (const code of [...SYMBOL_CODES, ...COIN_STATE_ART]) tasks.push(track(preloadImage(symbolSrc(code))));
  tasks.push(track(preloadImage(`${ASSET_ROOT}/img/logo.png`)));
  tasks.push(track(preloadImage(`${ASSET_ROOT}/img/frame_off.png`)));
  for (const n of ['bg_desk.jpg', 'frame.png', 'reel_bg.png', 'coil_l.png', 'coil_r.png', isMobileLayout() ? 'respins_h.png' : 'respins.png']) tasks.push(track(preloadImage(`${ASSET_ROOT}/v3/${n}`)));
  if (window.VoltFx) tasks.push(track(window.VoltFx.load()));
  for (const p of Sound.preloadPromises || []) tasks.push(track(p));
  return Promise.race([Promise.all(tasks), wait(PRELOAD_TIMEOUT_MS)]);
}

async function init() {
  await SlotCalibration.load();
  Sound.playMusic('base');
  lastMobile = isMobileLayout();
  updateStageScale();
  window.addEventListener('resize', handleResize);
  window.addEventListener('orientationchange', handleResize);
  buildJackpotRow();
  setJackpotBet(jackpotBet);
  buildReelGrid();
  // стартовая раскладка: у монеты тоже номинал, как у любой монеты в игре
  lastBaseFaces = baseFacesFor(SYMBOL_LAYOUT, { positions: SYMBOL_LAYOUT.flatMap((row, r) =>
    row.map((code, c) => (code === 'coin' ? { row: r, col: c, value: 5, kind: '5' } : null)).filter(Boolean)) });
  paintBaseFaces();
  setBackground();
  setupDevPanel();
  setupVariantsPanel();
  setupTestPanel();
  setupLightsToggle();
  await preloadAssets();
  if (window.Preloader) window.Preloader.done();
  window.__slot = { cellInfos };
  // ?shot=1 — служебный режим для скриншотов вариантов (Figma): без превью
  // фич и без панелей разработчика.
  const shot = new URLSearchParams(location.search).get('shot');
  if (shot === 'coins') {
    // все номиналы по возрастанию (видно, как растут монеты): x1 … MAJOR
    const faces = ['x1', 'x2', 'x3', 'x5', 'x10', 'x15', 'mini', 'minor', 'major'];
    faces.forEach((f, i) => {
      const info = cellInfos[i];
      if (!info) return;
      setCellSymbol(info, 'coin');
      showCoinFace(info, f.startsWith('x') ? { digits: f } : { word: f, art: `coin_${f}`, cls: 'is-tier' });
    });
  }
  if (shot) {
    const sp = new URLSearchParams(location.search);
    if (sp.get('layer')) document.body.dataset.shotLayer = sp.get('layer');
    // ?state=… — состояние экрана для Figma-макета по ТЗ (scripts/volt_coins_v3_figma_tz.py)
    const state = sp.get('state');
    if (state) setTimeout(() => applyShotState(state), 400);
    if (sp.get('dump')) setTimeout(dumpShotLayout, state ? 2600 : 2500);
    document.body.classList.add('is-shot');
    document.body.dataset.ready = '1';
  } else {
    showFeatureScreen();
  }
}

// --- Превью фич / бонус-экран --------------------------------------------------
//
// Spine-скелеты из scripts/volt_coins_screens.py: `intro` (3 с) -> `idle`
// (петля) до тапа, затем 500 мс затухания. Нарисованы на дизайн-канвасе игры
// (1 ед. = 1 px канваса, центр в нуле) и привязаны к #stage его дизайн-боксом,
// так что ложатся ровно на раскладку. Свой SpineStage на #screenCanvas поверх
// всего — FX-канвасы игры остаются под ним. Атласы кита — premultiplied.

const SCREEN_ROOT = `${ASSET_ROOT}/screens`;
const SCREEN_BOX = {
  desk: { x: -960, y: -520, width: 1920, height: 1040 },
  mob: { x: -400, y: -725, width: 800, height: 1450 },
};
const SCREEN_FADE_MS = 500;
const SCREEN_COUNT_UNITS = 74;      // размер цифры счётчика в единицах скелета
const BONUS_SCREEN_AUTOCLOSE_MS = 10000;
let screenStage = null;
let screenOpen = false;
const screenResourceCache = {};

function screenVariant() {
  return isMobileLayout() ? 'mob' : 'desk';
}

function getScreenStage() {
  if (screenStage) return screenStage;
  if (!window.spine || !window.SpineEngine) return null;
  try {
    screenStage = new SpineEngine.SpineStage(document.getElementById('screenCanvas'));
  } catch (err) {
    console.warn('[volt] screens: no WebGL', err);
    return null;
  }
  return screenStage;
}

const SCREEN_V = 25;
function getScreenResource(kind, variant = screenVariant()) {
  const key = `${kind}_${variant}`;
  if (!screenResourceCache[key]) {
    screenResourceCache[key] = SpineEngine.SpineResource.load(screenStage.assetManager, `${SCREEN_ROOT}/${key}`, {
      premultipliedAlpha: true,
      version: SCREEN_V,  // поднимать при пересборке screens
    });
    screenResourceCache[key].catch(() => { delete screenResourceCache[key]; });
  }
  return screenResourceCache[key];
}

function showSpineScreen(kind, { dark = false, onFrame = null, autoCloseMs = 0 } = {}) {
  const root = document.getElementById('featureScreen');
  const stage = getScreenStage();
  if (!stage || !root || screenOpen) return Promise.resolve(false);
  screenOpen = true;
  return getScreenResource(kind).then((resource) => new Promise((resolve) => {
    let variant = screenVariant();
    let inst = null;
    let alpha = 1;
    let done = false;
    let closing = false;
    let autoTimer = null;

    const mount = (res, fromEntry) => {
      const next = res.createInstance();
      next.anchorEl = document.getElementById('stage');
      next.fit = 1;
      next.boundsOverride = SCREEN_BOX[variant];
      if (fromEntry && fromEntry.animation) {
        const entry = next.animationState.setAnimation(0, fromEntry.animation.name, fromEntry.loop);
        entry.trackTime = fromEntry.trackTime;
        if (!fromEntry.loop) next.queue('idle', true);
      } else {
        next.play('intro', false);
        next.queue('idle', true);
      }
      next.skeleton.color.a = alpha;
      if (inst) stage.removeOverlay(inst);
      inst = next;
      stage.addOverlay(inst);
    };
    root.classList.toggle('is-dark', dark);
    const setBg = () => {
      const src = `${ASSET_ROOT}/${isMobileLayout() ? 'v3/bg_mob' : 'v3/bg_desk'}.jpg?v=r3b`;
      root.style.setProperty('--fs-bg', `url("${new URL(src, location.href).href}")`);
    };
    const onResize = () => {
      setBg();
      const v = screenVariant();
      if (v === variant || closing) return;
      variant = v;
      const entry = inst.animationState.getCurrent(0);
      getScreenResource(kind, v).then((res) => { if (!done) mount(res, entry); }).catch(() => {});
    };

    setBg();
    mount(resource, null);
    window.addEventListener('resize', onResize);
    document.body.classList.add('is-feature-screen');
    root.hidden = false;
    void root.offsetWidth;
    root.classList.add('is-open');

    const frame = () => {
      if (done) return;
      if (onFrame) onFrame(inst, alpha);
      requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);

    const finish = () => {
      if (done) return;
      done = true;
      clearTimeout(autoTimer);
      stage.removeOverlay(inst);
      window.removeEventListener('resize', onResize);
      root.hidden = true;
      root.classList.remove('is-open');
      root.style.transition = '';
      document.body.classList.remove('is-feature-screen');
      screenOpen = false;
      resolve(true);
    };
    const close = () => {
      if (closing) return;
      closing = true;
      clearTimeout(autoTimer);
      root.removeEventListener('click', close);
      Sound.playSfx('click');
      root.style.transition = `opacity ${SCREEN_FADE_MS}ms ease-out`;
      root.classList.remove('is-open');
      const start = performance.now();
      const tick = (now) => {
        if (done) return;
        const t = Math.min(1, (now - start) / SCREEN_FADE_MS);
        alpha = 1 - t;
        inst.skeleton.color.a = alpha;
        if (t < 1) requestAnimationFrame(tick);
        else finish();
      };
      requestAnimationFrame(tick);
      setTimeout(finish, SCREEN_FADE_MS + 200); // скрытая вкладка: rAF стоит
    };
    root.addEventListener('click', close);
    if (autoCloseMs) autoTimer = setTimeout(close, autoCloseMs);
  })).catch((err) => {
    console.warn(`[volt] ${kind} screen failed:`, err);
    screenOpen = false;
    document.body.classList.remove('is-feature-screen');
    root.hidden = true;
    return false;
  });
}

function showFeatureScreen() {
  return showSpineScreen('feature');
}

// Счётчик респинов — живой DOM над костью `count` (в пустой панели баннера
// HOLD & WIN), появляется, когда баннер уже раскрылся.
function showBonusScreen(respins) {
  const el = document.getElementById('fscreenCount');
  const canvasEl = document.getElementById('screenCanvas');
  if (!el) return Promise.resolve(false);
  el.textContent = String(respins);
  el.style.opacity = '0';
  el.hidden = false;
  return showSpineScreen('bonus', {
    dark: true,
    autoCloseMs: BONUS_SCREEN_AUTOCLOSE_MS,
    onFrame: (inst, alpha) => {
      const bone = inst.skeleton.findBone('count');
      if (!bone) return;
      const dpr = window.devicePixelRatio || 1;
      const r = canvasEl.getBoundingClientRect();
      el.style.left = `${r.left + (bone.worldX + canvasEl.width / 2) / dpr}px`;
      el.style.top = `${r.top + (canvasEl.height / 2 - bone.worldY) / dpr}px`;
      el.style.fontSize = `${(SCREEN_COUNT_UNITS * Math.hypot(bone.b, bone.d)) / dpr}px`;
      const entry = inst.animationState.getCurrent(0);
      const inIntro = entry && entry.animation && entry.animation.name === 'intro';
      const t = inIntro ? entry.trackTime : Infinity;
      el.style.opacity = String(Math.min(1, Math.max(0, (t - 1.2) / 0.3)) * alpha);
    },
  }).finally(() => { el.hidden = true; });
}

init();


// Состояния экрана для съёмки Figma-макета по ТЗ (только ?shot=1, в игре не используются).
const SHOT_BASE_GRID = [['bell', 'diamond', 'seven'], ['seven', 'seven', 'seven'], ['bar', 'wild', 'horseshoe']];
function applyShotState(state) {
  const cellAt = (r, c) => cellInfos[r * GRID_COLS + c];
  const putGrid = (grid) => grid.forEach((row, r) => row.forEach((code, c) => {
    const info = cellAt(r, c);
    if (info && code) { clearCoinFace(info); setCellSymbol(info, code); }
  }));
  const putCoin = (r, c, face) => {
    const info = cellAt(r, c);
    if (!info) return;
    setCellSymbol(info, 'coin');
    showCoinFace(info, face.startsWith('x') ? { digits: face } : { word: face, art: `coin_${face}`, cls: 'is-tier' });
  };
  const bonus = (coins) => {
    applyModeScreen('bonus');
    cellInfos.forEach((info) => { clearCoinFace(info); setCellSymbol(info, 'blank'); });
    for (const [r, c, f] of coins) putCoin(r, c, f);
    setRespinCounter(2);
  };
  if (state === 'base' || state === 'menu' || state === 'win') putGrid(SHOT_BASE_GRID);
  if (state === 'win') {
    cellInfos.forEach((info, i) => { if (Math.floor(i / GRID_COLS) !== 1) info.cell.classList.add('is-dimmed'); });
    showLineWin([cellAt(1, 0), cellAt(1, 1), cellAt(1, 2)], 50);
  }
  if (state === 'menu') document.getElementById('v3MenuBtn')?.click();
  if (state === 'trigger') {
    putGrid(SHOT_BASE_GRID);
    putCoin(1, 0, 'x5'); putCoin(1, 1, 'mini'); putCoin(1, 2, 'x10');
  }
  if (state === 'bonus') bonus([[0, 0, 'x5'], [1, 1, 'mini'], [1, 2, 'x10'], [2, 0, 'x2'], [2, 2, 'major']]);
  if (state === 'collect') {
    bonus([]);
    const locked = new Map([['0-0', { kind: 'value', value: 5 }], ['1-1', { kind: 'mini', value: 0 }], ['1-2', { kind: 'value', value: 10 }],
      ['2-0', { kind: 'value', value: 2 }], ['2-2', { kind: 'major', value: 0 }]]);
    for (const [k, coin] of locked) {
      const [r, c] = k.split('-').map(Number);
      putCoin(r, c, coin.kind === 'value' ? `x${coin.value}` : coin.kind);
    }
    collectCoins(locked);
  }
  // для листа ассетов: все символы / все номиналы монет
  if (state === 'allsym') putGrid([['horseshoe', 'star', 'bar'], ['bell', 'ingot', 'diamond'], ['seven', 'wild', 'seven']]);
  if (state === 'allcoins') ['x1', 'x2', 'x3', 'x5', 'x10', 'x15', 'x25', 'mini', 'minor'].forEach((f, i) => putCoin(Math.floor(i / 3), i % 3, f));
  if (state === 'allcoins2') { putGrid(SHOT_BASE_GRID); putCoin(0, 0, 'major'); }
  if (state === 'feature') showFeatureScreen();
  if (state === 'bonusscreen') { applyModeScreen('bonus'); showBonusScreen(RESPIN_COUNT); }
}

// ?shot=1&dump=1 — раскладка экрана для сборки Figma-макета из элементов
// (scripts/volt_coins_figma_svg.py): картинки, тексты и неон-обводки с их
// координатами в CSS px окна. Кладётся в <script id="shotDump"> (--dump-dom).
function rgbaA(c) { const m = /rgba?\(([^)]+)\)/.exec(c || ''); if (!m) return 0; const p = m[1].split(','); return p.length > 3 ? +p[3] : 1; }

function dumpShotLayout() {
  const vis = (el) => {
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.display === 'none') return 0;
    }
    let o = 1;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= +getComputedStyle(e).opacity;
    return o;
  };
  const R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; };
  const items = [];
  document.querySelectorAll('#screen img').forEach((img) => {
    const force = img.classList.contains('logo__img');
    const o = vis(img);
    if (!o || (!force && getComputedStyle(img).visibility === 'hidden')) return;
    if (img.closest('.coin-face')) return;          // монеты — целиком из faced-тайла
    const cs = getComputedStyle(img);
    const cell = img.closest('.reel__cell');
    const m = cs.transform && cs.transform.startsWith('matrix(') ? cs.transform.slice(7, -1).split(',').map(Number) : null;
    items.push({ t: 'img', src: img.getAttribute('src'), r: R(img), o, fit: cs.objectFit, filter: cs.filter,
      mirror: !!(m && m[0] < 0), cls: img.className, sym: cell ? cell.dataset.symbol : null,
      face: cell && cell.querySelector('.coin-face') ? [...cell.querySelectorAll('.coin-face img')].map((g) => g.getAttribute('src')).join('|') : null });
  });
  document.querySelectorAll('.jp__value, .jp__name, .neon-label b, .v3resp__n, .win-hud.has-line .win-hud__line').forEach((el) => {
    const o = vis(el);
    const pseudo = el.dataset.amount;                 // сумма выигрыша — в ::before
    if (!o || getComputedStyle(el).visibility === 'hidden' || !(pseudo || el.textContent.trim())) return;
    const cs = getComputedStyle(el, pseudo ? '::before' : null);
    const lines = pseudo ? [pseudo] : el.innerHTML.split(/<br\s*\/?>/i).map((x) => x.replace(/<[^>]+>/g, '').trim());
    const k = el.offsetWidth ? el.getBoundingClientRect().width / el.offsetWidth : 1;   // масштаб .stage
    const rg = document.createRange();
    rg.selectNodeContents(el);
    const boxes = [...rg.getClientRects()].filter((b) => b.width > 1).map((b) => [b.left, b.top, b.width, b.height]);
    items.push({ t: 'text', text: lines, boxes, r: R(el), o, k, font: cs.fontFamily, size: parseFloat(cs.fontSize), weight: cs.fontWeight,
      color: cs.color, ls: cs.letterSpacing, lh: cs.lineHeight, shadow: cs.textShadow, align: cs.textAlign });
  });
  document.querySelectorAll('svg.frame-neon').forEach((svg) => {
    if (!vis(svg)) return;
    const vb = svg.viewBox.baseVal;
    const groups = [...svg.querySelectorAll('g')].filter((g) => getComputedStyle(g).display !== 'none').map((g) => {
      const rect = g.querySelector('rect');
      const cs = getComputedStyle(rect);
      return { cls: g.getAttribute('class'), x: +rect.getAttribute('x'), y: +rect.getAttribute('y'), w: +rect.getAttribute('width'),
        h: +rect.getAttribute('height'), rx: +rect.getAttribute('rx'), stroke: cs.stroke, sw: parseFloat(cs.strokeWidth),
        op: +cs.opacity, dash: cs.strokeDasharray, off: parseFloat(cs.strokeDashoffset) || 0, filter: cs.filter };
    });
    items.push({ t: 'neon', r: R(svg), vb: [vb.x, vb.y, vb.width, vb.height], groups });
  });
  document.querySelectorAll('.win-hud.has-line .win-hud__line').forEach((el) => {
    if (!vis(el)) return;
    const cs = getComputedStyle(el);
    items.push({ t: 'barbox', hud: true, r: R(el), bg: cs.backgroundColor, bgimg: cs.backgroundImage, bw: parseFloat(cs.borderTopWidth) || 0,
      bc: cs.borderTopColor, radius: cs.borderTopLeftRadius, shadow: cs.boxShadow, o: vis(el) });
  });
  // окно барабанов (подложка — CSS) и нижняя панель: кнопки, иконки, тексты
  items.push({ t: 'reelwin', r: R(document.getElementById('reelWindow')) });
  const bar = document.getElementById('v3Bar');
  if (bar) bar.querySelectorAll('*').forEach((el) => {
    if (!vis(el) || getComputedStyle(el).visibility === 'hidden') return;
    const r = R(el);
    if (r[2] < 1 || r[3] < 1) return;
    const cs = getComputedStyle(el);
    if (el.tagName.toLowerCase() === 'svg') {
      const c = el.cloneNode(true);
      c.setAttribute('width', r[2]); c.setAttribute('height', r[3]);
      c.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      items.push({ t: 'barsvg', r, svg: c.outerHTML.replace(/currentColor/g, cs.color) });
      return;
    }
    if (el.closest('svg')) return;
    const bw = parseFloat(cs.borderTopWidth) || 0;
    const bgA = rgbaA(cs.backgroundColor);
    if ((bw && rgbaA(cs.borderTopColor)) || bgA || cs.backgroundImage !== 'none') {
      items.push({ t: 'barbox', r, bg: cs.backgroundColor, bgimg: cs.backgroundImage, bw, bc: cs.borderTopColor,
        radius: cs.borderTopLeftRadius, shadow: cs.boxShadow, o: vis(el) });
    }
    const own = [...el.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim()).map((n) => n.textContent.trim()).join(' ');
    if (own) {
      const rg = document.createRange(); rg.selectNodeContents(el);
      const boxes = [...rg.getClientRects()].filter((b) => b.width > 1).map((b) => [b.left, b.top, b.width, b.height]);
      items.push({ t: 'text', bar: true, text: [own], boxes: boxes.slice(0, 1), r, o: vis(el), k: 1, font: cs.fontFamily,
        size: parseFloat(cs.fontSize), weight: cs.fontWeight, color: cs.color, ls: cs.letterSpacing, lh: cs.lineHeight,
        shadow: cs.textShadow, align: cs.textAlign });
    }
  });
  const out = document.createElement('script');
  out.type = 'application/json';
  out.id = 'shotDump';
  out.textContent = JSON.stringify({ w: innerWidth, h: innerHeight, items });
  document.body.appendChild(out);
}
