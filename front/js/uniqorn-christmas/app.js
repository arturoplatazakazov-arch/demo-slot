// UNIQristmas — bottom UI bar + spin orchestration (from Mariachi Muertos), adapted from
// ../sugar-galaxy/app.js (same session/Api conventions and the same feature
// set: avalanche cascades instead of a spinning reel, free_spins + bonus_buy
// only — see app/seed/uniqorn_christmas.py).

const GAME_ID = 'uniqorn-christmas';

const gameState = {
  sessionId: null,
  betSteps: [10000, 25000, 50000, 100000, 250000, 500000], // fallback if the backend is unreachable
  betIndex: 3,
  balance: 1_000_000,
  currency: 'FUN',
  isSpinning: false,
  freeSpinsRemaining: 0,
  lastGrid: null,
  symbols: [], // paytable info for the info popup — from session-start's `symbols`
};

// Buy Bonus: the price is bet × BUY_BONUS_COST_MULTIPLIER and the buy awards
// BUY_BONUS_SPINS free spins — both from the bonus_buy / free_spins features
// in app/seed/uniqorn_christmas.py. Keep them in sync with the seed.
const BUY_BONUS_COST_MULTIPLIER = 100;
const BUY_BONUS_SPINS = 7;

const WIN_TIER_SOUNDS = { bigWin: 'bigWin', epicWin: 'epicWin', megaWin: 'megaWin', bonusSpinsTotalWin: 'bonusTotalWin' };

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
  document.querySelector('[data-action="bet-minus"]').addEventListener('click', () => {
    if (gameState.isSpinning || gameState.freeSpinsRemaining > 0 || buyDialogOpen) return;
    gameState.betIndex = Math.max(0, gameState.betIndex - 1);
    renderBet();
  });
  document.querySelector('[data-action="bet-plus"]').addEventListener('click', () => {
    if (gameState.isSpinning || gameState.freeSpinsRemaining > 0 || buyDialogOpen) return;
    gameState.betIndex = Math.min(gameState.betSteps.length - 1, gameState.betIndex + 1);
    renderBet();
  });
}

function updateFreeSpinsCounter(remaining) {
  const el = document.getElementById('freeSpinsValue');
  if (el) el.textContent = remaining;
}

// Shared tail end of both a normal spin and a bonus-buy response, called *after*
// slot.js:playAvalanche has already animated every cascade step — updates
// balance/free-spins mode, then shows whatever popup/inline amount the server
// sent.
async function applySpinResult(data, totalWinFromCascades) {
  gameState.balance = data.balance;
  gameState.lastGrid = data.grid;
  renderBalance();

  const remaining = data.feature && data.feature.type === 'free_spins' ? data.feature.spins_remaining : 0;
  gameState.freeSpinsRemaining = remaining;

  // Order matters (product decision carried over from Sugar Galaxy): every
  // winning combination's cascade animation plays out first (already finished —
  // playAvalanche ran before this), THEN the scatters' own celebration, and only
  // THEN the transition into bonus mode — never simultaneously. Covers both a
  // trigger from the initial grid and one where the 3rd scatter only showed up
  // via a cascade refill.
  if (data.feature && data.feature.triggered) {
    await playScatterTriggerCelebration();
  }

  // Entering the bonus from the base game: setFreeSpinsMode runs the full intro
  // (blackout + bonusSpinsWin popup + reveal), so the popup block below must not
  // play that same popup a second time. A re-trigger *inside* the bonus still
  // shows its own popup normally (the mode is already 'freespins' by then).
  const enteringBonus = document.getElementById('screen').dataset.mode !== 'freespins' && remaining > 0;
  await setFreeSpinsMode(remaining > 0, remaining);
  if (remaining > 0) {
    updateFreeSpinsCounter(remaining);
    // Session-wide accumulator — NOT the same number as the base game's
    // per-step multiplier this spin's own cascade already showed.
    if (data.feature.multiplier != null) updateMultiCounter(data.feature.multiplier);
  }

  if (data.popup) {
    const shownByIntro = enteringBonus && data.popup.type === 'bonusSpinsWin';
    // buyFreeSpins = receipt for a purchase the player already confirmed in
    // the Buy Bonus dialog — never replay it.
    const alreadyConfirmed = data.popup.type === 'buyFreeSpins';
    if (!shownByIntro && !alreadyConfirmed) {
      const tierSound = WIN_TIER_SOUNDS[data.popup.type];
      if (tierSound) Sound.playSfx(tierSound);
      await playPopup(data.popup.type, data.popup.amount);
    }
  } else if (totalWinFromCascades > 0) {
    // Wins below the big/mega/epic threshold never get a popup — show the amount
    // inline over the grid instead. No sound here: WIN_Small already fired per
    // winning combination during the cascade (see slot.js celebrateStep).
    showInlineWinAmount(totalWinFromCascades);
  }
}

async function runSpin(request, { dev = false } = {}) {
  if (gameState.isSpinning || (!gameState.sessionId && !dev) || buyDialogOpen) return;
  gameState.isSpinning = true;

  const spinBtn = document.querySelector('[data-action="spin"]');
  spinBtn.classList.add('is-spinning');

  // SPIN_Start fires 0.1s after this press, independent of network latency; the
  // Element_drop patter fires later, when the grid actually lands.
  startSpinPressCue();

  try {
    const data = await request();
    const totalWin = await playAvalanche(data);
    await applySpinResult(data, totalWin);
  } catch (err) {
    console.error('spin failed:', err);
    if (gameState.lastGrid) renderInitialGrid(gameState.lastGrid);
  } finally {
    spinBtn.classList.remove('is-spinning');
    gameState.isSpinning = false;
  }
}

// DEV pult (js/uniqorn-christmas/dev.js): a front-only fake response through the real spin
// flow — no session needed, so it works without the backend / access code too.
window.__devSpin = (data) => runSpin(async () => data, { dev: true });

function setupSpinButton() {
  document.querySelector('[data-action="spin"]').addEventListener('click', () => {
    const betAmount = gameState.betSteps[gameState.betIndex];
    runSpin(() => Api.spin(gameState.sessionId, betAmount));
  });
}

// The sign opens the confirm dialog (slot.js:openBuyBonusDialog); only BUY
// spends. js/buy-bonus.js prices it: at the default bet the 100× buy is beyond
// the starting balance, so the dialog quotes the highest bet step the balance
// covers and the bet is switched to that step before buying.
function canOpenBuyBonus() {
  return (
    gameState.sessionId &&
    !gameState.isSpinning &&
    gameState.freeSpinsRemaining === 0 &&
    document.getElementById('screen').dataset.mode !== 'freespins' &&
    !buyDialogOpen &&
    dimActiveCount === 0 &&
    !document.querySelector('.game-popup, .info-popup:not([hidden]), .wof:not([hidden])')
  );
}

function setupBuyBonusButton() {
  const buyBtn = document.querySelector('.sign-buy-bonus');
  if (!buyBtn) return;
  buyBtn.addEventListener('click', async () => {
    if (!canOpenBuyBonus()) return;
    const prevBet = gameState.betSteps[gameState.betIndex];
    const quote = BuyBonus.quote({
      betSteps: gameState.betSteps,
      betIndex: gameState.betIndex,
      balance: gameState.balance,
      multiplier: BUY_BONUS_COST_MULTIPLIER,
    });
    const confirmed = await openBuyBonusDialog({
      spins: BUY_BONUS_SPINS,
      quote,
      prevBet,
      currency: gameState.currency,
    });
    if (!confirmed || !quote.affordable) return;
    if (gameState.isSpinning || gameState.freeSpinsRemaining > 0 || buyDialogOpen) return;
    if (quote.betIndex !== gameState.betIndex) {
      gameState.betIndex = quote.betIndex;
      renderBet();
    }
    const betAmount = gameState.betSteps[gameState.betIndex];
    runSpin(() => Api.buyFeature(gameState.sessionId, 'free_spins_buy', betAmount));
  });
}

async function bootstrapSession() {
  try {
    const data = await Api.startSession(GAME_ID);
    gameState.sessionId = data.session_id;
    gameState.balance = data.balance;
    gameState.currency = data.currency;
    gameState.symbols = data.symbols || [];
    if (data.bet && data.bet.steps && data.bet.steps.length) {
      gameState.betSteps = data.bet.steps;
      const defaultIndex = gameState.betSteps.indexOf(data.bet.default);
      gameState.betIndex = defaultIndex >= 0 ? defaultIndex : Math.floor(gameState.betSteps.length / 2);
    }
    renderBet();
    renderBalance();
    renderInfoPopupContent();
  } catch (err) {
    // No backend reachable — leave the static placeholder values on screen (the
    // asset/animation preview via the dev panel still works).
    console.error('failed to start session, spin/buy will stay disabled:', err);
  }
}

function setupClickSounds() {
  document.querySelectorAll('.ui-icon-btn, .ui-spin-btn').forEach((btn) => {
    btn.addEventListener('click', () => Sound.playSfx('click'));
  });
}

function setupSoundToggle() {
  document.querySelector('[data-action="sound"]').addEventListener('click', () => {
    Sound.toggleMuted();
  });
}

// Paytable info popup — server-authoritative (gameState.symbols, from
// session-start). Avalanche paytables are open-ended tiers ("8+", "10+", ...)
// rather than exact 3/4/5 counts, so every key in `paytable` is shown, sorted
// ascending. Multiplier medallions, the bomb and the scatter carry an empty
// paytable and drop out here — their role is explained in the note above the
// list (see the .info-popup__note markup in the page).
function renderInfoPopupContent() {
  const list = document.getElementById('infoPopupList');
  if (!list) return;
  list.innerHTML = '';
  for (const symbol of gameState.symbols) {
    const counts = Object.keys(symbol.paytable).sort((a, b) => Number(a) - Number(b));
    if (counts.length === 0) continue;
    const payParts = counts
      .map((count) => `<span>${count}+: <b>${formatNumber(symbol.paytable[count])}</b></span>`)
      .join('');
    const row = document.createElement('div');
    row.className = 'info-popup__row';
    row.innerHTML = `
      <img src="${symbolSrc(symbol.code)}" alt="${symbol.name}" onerror="this.remove()">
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

setupBetStepper();
setupSpinButton();
setupBuyBonusButton();
setupClickSounds();
setupSoundToggle();
setupInfoPopup();
bootstrapSession();
