// Dirty Money / MAFIA — bottom UI bar + spin orchestration, adapted from
// ../wild-western-story/app.js (same mechanic set: line pay + scatter free
// spins + expanding wild + bonus buy). The session bootstraps on load and every
// Spin/Buy click is a real request against app/seed/dirty_money_mafia.py's
// config.

const GAME_ID = 'dirty-money-mafia';

const gameState = {
  sessionId: null,
  betSteps: [10000, 25000, 50000, 100000, 250000, 500000], // fallback if the backend is unreachable
  betIndex: 3,
  balance: 1_000_000,
  currency: 'FUN',
  isSpinning: false,
  freeSpinsRemaining: 0,
  lastGrid: null,
  symbols: [],
  freeSpinsTrigger: null,
};

// Popup type -> its cue. bonusSpinsWin only reaches here as a re-trigger inside
// the bonus (the entry's one is shown by the intro transition).
const WIN_TIER_SOUNDS = {
  bigWin: 'bigWin', epicWin: 'epicWin', megaWin: 'megaWin',
  bonusSpinsWin: 'fsRetrigger', bonusSpinsTotalWin: 'fsTotalWin',
};

function formatNumber(n) {
  return Number(n).toLocaleString('en-US');
}

function renderBet() {
  document.getElementById('betValue').textContent = formatNumber(gameState.betSteps[gameState.betIndex]);
}

function renderBalance() {
  document.getElementById('balanceValue').textContent = formatNumber(gameState.balance);
  document.querySelector('.ui-balance__currency').textContent = gameState.currency;
  document.querySelector('.ui-bet-field__currency').textContent = gameState.currency;
}

function setupBetStepper() {
  // Locked (spin/bonus) or already at the end of the range -> the error cue.
  const step = (delta) => {
    const next = Math.max(0, Math.min(gameState.betSteps.length - 1, gameState.betIndex + delta));
    if (gameState.isSpinning || gameState.freeSpinsRemaining > 0 || next === gameState.betIndex) {
      Sound.playSfx('error');
      return;
    }
    Sound.playSfx(delta > 0 ? 'betPlus' : 'betMinus');
    gameState.betIndex = next;
    renderBet();
  };
  document.querySelector('[data-action="bet-minus"]').addEventListener('click', () => step(-1));
  document.querySelector('[data-action="bet-plus"]').addEventListener('click', () => step(1));
}

// The number on Free_Spins_counter.png — the plate itself is static art.
function updateFreeSpinsCounter(remaining) {
  const el = document.getElementById('freeSpinsValue');
  if (el) el.textContent = remaining;
}

// Shared tail end of both a normal spin and a bonus-buy response: update
// balance/mode/counter, play whatever won, show a popup if the server sent one.
async function applySpinResult(data) {
  gameState.balance = data.balance;
  gameState.lastGrid = data.grid;
  renderBalance();

  const remaining = data.feature && data.feature.type === 'free_spins' ? data.feature.spins_remaining : 0;
  const prevRemaining = gameState.freeSpinsRemaining;
  gameState.freeSpinsRemaining = remaining;
  // Whether this spin enters the bonus from the base game — captured before
  // setFreeSpinsMode flips the mode. Win cells (the scatters landing) play
  // first, then the intro (blackout + bonusSpinsWin popup + reveal) runs.
  const enteringBonus = document.getElementById('screen').dataset.mode !== 'freespins' && remaining > 0;

  playWinCells(data.winning_cells, data.line_wins, data.count_wins);

  // 3+ scatters opening the bonus: the safe cracks before the blackout. (A
  // wheel prize or a purchase brings their own cues.)
  const scatters = (data.grid || []).flat().filter((c) => c === 'scatter').length;
  const bought = data.popup && data.popup.type === 'buyFreeSpins';
  if (enteringBonus && !bought && !data.wheel_of_fortune && scatters >= 3) Sound.playSfx('scatterWin');
  // Inside the bonus the counter plate ticks down with every spin.
  else if (!enteringBonus && remaining > 0 && remaining < prevRemaining) Sound.playSfx('fsCounter');

  // Wheel of Fortune runs BEFORE the bonus-mode switch: when its prize is the
  // free-spins round, the server has already added those spins to `feature`,
  // so the wheel has to play out first and the usual blackout + intro popup
  // then carries the player into the bonus.
  if (data.wheel_of_fortune) {
    await celebrateWheelTrigger();
    await playWheelOfFortune(data.wheel_of_fortune);
  }

  await setFreeSpinsMode(remaining > 0, remaining);
  if (remaining > 0) updateFreeSpinsCounter(remaining);

  if (data.popup) {
    // The entry's bonusSpinsWin is shown by the intro transition itself; a
    // re-trigger inside the bonus still shows its popup normally here.
    // buyFreeSpins: the confirm dialog the purchase went through already showed it.
    const shownByIntro =
      (enteringBonus && data.popup.type === 'bonusSpinsWin') || data.popup.type === 'buyFreeSpins';
    if (!shownByIntro) {
      const tierSound = WIN_TIER_SOUNDS[data.popup.type];
      if (tierSound) Sound.playSfx(tierSound);
      playPopup(data.popup.type, data.popup.amount);
    }
  } else if (data.total_win > 0) {
    // Wins below the big/mega/epic threshold never get a Spine popup — show the
    // amount inline over the grid instead.
    Sound.playSfx('smallWin');
    showInlineWinAmount(data.total_win);
  }
}

// `dev: true` — a made-up response from the DEV panel (js/dirty-money-mafia/
// dev.js) played through this very pipeline, so it needs no backend session.
// That is what makes the panel usable on the deployed page, where the API
// answers 401 until an access code is entered.
async function runSpin(request, { dev = false, bought = false } = {}) {
  if (gameState.isSpinning || (!dev && !gameState.sessionId)) return;
  gameState.isSpinning = true;

  const spinBtn = document.querySelector('[data-action="spin"]');
  spinBtn.classList.add('is-spinning');
  if (bought) Sound.playSfx('buyStart');
  startReelLoop({ silent: bought });

  try {
    const data = await request();
    const anticipationColumns = gameState.freeSpinsTrigger
      ? ReelMath.collectAnticipationColumns(
          data.grid, GRID_COLS, GRID_ROWS,
          gameState.freeSpinsTrigger.trigger_symbol_code, gameState.freeSpinsTrigger.trigger_count,
        )
      : [];
    await landReels(data.grid, anticipationColumns, data.wild_events || [], data.line_wins || [], data.count_wins || []);
    await applySpinResult(data);
  } catch (err) {
    console.error('spin failed:', err);
    stopReelLoop();
    if (gameState.lastGrid) await applyGrid(gameState.lastGrid);
  } finally {
    spinBtn.classList.remove('is-spinning');
    gameState.isSpinning = false;
  }
}

function setupSpinButton() {
  document.querySelector('[data-action="spin"]').addEventListener('click', () => {
    if (buyDialogOpen) return; // the buy dialog is modal
    const betAmount = gameState.betSteps[gameState.betIndex];
    runSpin(() => Api.spin(gameState.sessionId, betAmount));
  });
}

// bonus_buy product in app/seed/dirty_money_mafia.py: cost = bet x cost_multiplier.
// The server charges its own configured cost; this only drives the dialog's
// price and the affordability check (BuyBonus.quote, js/buy-bonus.js).
const BUY_BONUS_COST_MULTIPLIER = 100;
// Spins the purchase awards — the free_spins fallback award the backend gives a
// forced (bought) entry (default spins_awarded = 10).
const BUY_BONUS_SPINS = 10;

function setupBuyBonusButton() {
  const buyBtn = document.querySelector('.sign-buy-bonus');
  if (!buyBtn) return;
  buyBtn.addEventListener('click', async () => {
    // Base game only, and never over a spin, the bonus, a popup/transition or
    // a preview screen.
    if (gameState.isSpinning || gameState.freeSpinsRemaining > 0 || !gameState.sessionId) return;
    if (document.getElementById('screen').dataset.mode !== 'base' || buyDialogBusy()) return;

    const currentBet = gameState.betSteps[gameState.betIndex];
    const q = BuyBonus.quote({
      betSteps: gameState.betSteps,
      betIndex: gameState.betIndex,
      balance: gameState.balance,
      multiplier: BUY_BONUS_COST_MULTIPLIER,
    });
    const confirmed = await showBuyBonusDialog({
      cost: q.cost,
      spins: BUY_BONUS_SPINS,
      affordable: q.affordable,
      betNote: q.lowered ? `BET ${formatNumber(currentBet)} → ${formatNumber(q.bet)}` : '',
    });
    if (!confirmed || !q.affordable) return;
    if (gameState.isSpinning || gameState.freeSpinsRemaining > 0) return;
    // The purchase is made at the quoted bet (lowered to the highest step the
    // balance covers when needed) — the bar switches to it too.
    gameState.betIndex = q.betIndex;
    renderBet();
    const betAmount = q.bet;
    // buy_id matches the bonus_buy product in app/seed/dirty_money_mafia.py.
    runSpin(() => Api.buyFeature(gameState.sessionId, 'free_spins_buy', betAmount), { bought: true });
  });
}

async function bootstrapSession() {
  try {
    const data = await Api.startSession(GAME_ID);
    gameState.sessionId = data.session_id;
    gameState.balance = data.balance;
    gameState.currency = data.currency;
    gameState.symbols = data.symbols || [];
    gameState.freeSpinsTrigger = data.free_spins_trigger || null;
    if (data.bet && data.bet.steps && data.bet.steps.length) {
      gameState.betSteps = data.bet.steps;
      const defaultIndex = gameState.betSteps.indexOf(data.bet.default);
      gameState.betIndex = defaultIndex >= 0 ? defaultIndex : Math.floor(gameState.betSteps.length / 2);
    }
    renderBet();
    renderBalance();
    renderInfoPopupContent();
  } catch (err) {
    // Backend unreachable — leave the static placeholder values on screen
    // rather than hard-failing (asset/animation preview still works).
    console.error('failed to start session, spin/buy will stay disabled:', err);
  }
}

// Bar buttons with a cue of their own; the rest get the plain click. SPIN
// (spinStart), bet ± (setupBetStepper) and info (its popup) sound elsewhere.
const BUTTON_SOUNDS = {
  '#v3MenuBtn': 'menu',
  '#v3AutoBtn': 'autospin',
  '.v3-chip': 'autospin',
  '#v3TurboBtn': 'turbo',
  '[data-action="sound"]': 'toggle',
};
const BUTTONS_SOUNDED_ELSEWHERE = '[data-action="spin"], [data-action="bet-minus"], [data-action="bet-plus"], [data-action="info"]';

function setupClickSounds() {
  const own = new Map();
  for (const [sel, key] of Object.entries(BUTTON_SOUNDS)) {
    document.querySelectorAll(sel).forEach((btn) => own.set(btn, key));
  }
  document.querySelectorAll('.ui-icon-btn, .ui-spin-btn, .v3-chip').forEach((btn) => {
    if (btn.matches(BUTTONS_SOUNDED_ELSEWHERE)) return;
    btn.addEventListener('click', () => Sound.playSfx(own.get(btn) || 'click'));
  });
  // Buy Free Spins sign: its cue is played by the dialog (buyOpen / error).
}

function setupSoundToggle() {
  document.querySelector('[data-action="sound"]').addEventListener('click', () => {
    Sound.toggleMuted();
  });
}

// Paytable info popup — server-authoritative (gameState.symbols, from
// session-start); thumbnails reuse each symbol's own resting tile.
function renderInfoPopupContent() {
  const list = document.getElementById('infoPopupList');
  if (!list) return;
  list.innerHTML = '';
  for (const symbol of gameState.symbols) {
    const folder = SYMBOL_FOLDERS[symbol.code];
    const row = document.createElement('div');
    row.className = 'info-popup__row';
    const payParts = ['3', '4', '5']
      .filter((count) => symbol.paytable[count] !== undefined)
      .map((count) => `<span>×${count}: <b>${formatNumber(symbol.paytable[count])}</b></span>`)
      .join('');
    row.innerHTML = `
      ${folder ? `<img src="img/dirty-money-mafia/${folder}/${staticFileFor(symbol.code)}" alt="${symbol.name}">` : ''}
      <span class="info-popup__row-name">${symbol.name}</span>
      <span class="info-popup__row-pays">${payParts}</span>
    `;
    list.appendChild(row);
  }
}

function setupInfoPopup() {
  const popup = document.getElementById('infoPopup');
  document.querySelector('[data-action="info"]').addEventListener('click', () => {
    Sound.playSfx('popupOpen');
    popup.hidden = false;
  });
  document.getElementById('infoPopupClose').addEventListener('click', () => {
    Sound.playSfx('popupClose');
    popup.hidden = true;
  });
  popup.addEventListener('click', (event) => {
    if (event.target === popup) {
      Sound.playSfx('popupClose');
      popup.hidden = true;
    }
  });
}

// Dev panel (js/dirty-money-mafia/dev.js): a made-up spin response played
// through the real pipeline — reels, anticipation, wins, wheel, popups,
// sounds — with no backend involved.
window.__devSpin = (data) => runSpin(() => Promise.resolve({ balance: gameState.balance, ...data }), { dev: true });

setupBetStepper();
setupSpinButton();
setupBuyBonusButton();
setupClickSounds();
setupSoundToggle();
setupInfoPopup();
bootstrapSession();
