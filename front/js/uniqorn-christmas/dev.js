// UNIQristmas — the DEV pult adapter (js/dev-tools.js; shown on localhost and with ?dev=1).
//
// Combinations are FRONT-ONLY fake spin responses in the backend's own shape (an avalanche:
// grid + steps with wins / multiplier tokens / rockets + grid_after), played through
// app.js window.__devSpin(data) — the real runSpin, so every hook, animation and sound
// fires exactly as on a real spin. No backend needed (works on Pages without the access code).
(function () {
  if (!window.DevTools) return;
  const ROWS = 5;
  const COLS = 6;
  const REG = ['lp_red', 'lp_yellow', 'lp_green', 'lp_blue', 'hp_candy', 'hp_whiskey', 'hp_cookie'];
  const NAMES = {
    lp_red: 'Шар красный', lp_yellow: 'Шар жёлтый', lp_green: 'Шар зелёный', lp_blue: 'Шар синий',
    hp_candy: 'Леденец', hp_whiskey: 'Виски', hp_cookie: 'Печенье',
  };
  // app/seed/uniqorn_christmas.py: tiered count pays (× bet)
  const LOW = { 8: 0.5, 10: 1, 12: 2, 15: 5 };
  const HIGH = { 8: 1, 10: 2.5, 12: 5, 15: 15 };
  const pay = (code, n) => {
    const t = code.startsWith('hp_') ? HIGH : LOW;
    const k = Object.keys(t).map(Number).filter((c) => c <= n).pop();
    return k ? t[k] : 0;
  };
  const bet = () => gameState.betSteps[gameState.betIndex];
  const rnd = (n) => Math.floor(Math.random() * n);
  const shuffle = (a) => { for (let i = a.length - 1; i > 0; i -= 1) { const j = rnd(i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const allCells = () => { const out = []; for (let r = 0; r < ROWS; r += 1) for (let c = 0; c < COLS; c += 1) out.push({ row: r, col: c }); return out; };

  // a filler symbol that keeps every count under the 8-of-a-kind threshold
  function filler(grid, exclude) {
    const counts = {};
    for (const row of grid) for (const s of row) if (s) counts[s] = (counts[s] || 0) + 1;
    const ok = REG.filter((s) => !exclude.includes(s) && (counts[s] || 0) < 6);
    return ok.length ? ok[rnd(ok.length)] : REG.find((s) => !exclude.includes(s));
  }
  function emptyGrid() { return Array.from({ length: ROWS }, () => Array(COLS).fill(null)); }
  function fill(grid, exclude) {
    for (let r = 0; r < ROWS; r += 1) for (let c = 0; c < COLS; c += 1) if (!grid[r][c]) grid[r][c] = filler(grid, exclude);
    return grid;
  }
  // the cells of `removed` go, the rest fall, fresh fillers drop in from the top
  function collapse(grid, removed, exclude) {
    const gone = new Set(removed.map((p) => `${p.row},${p.col}`));
    const out = emptyGrid();
    for (let c = 0; c < COLS; c += 1) {
      const keep = [];
      for (let r = 0; r < ROWS; r += 1) if (!gone.has(`${r},${c}`)) keep.push(grid[r][c]);
      const top = ROWS - keep.length;
      keep.forEach((s, i) => { out[top + i][c] = s; });
    }
    return fill(out, exclude);
  }
  function response(grid, steps, { feature = null, popup = null } = {}) {
    const total = steps.reduce((s, st) => s + (st.step_win || 0), 0);
    const inBonus = document.getElementById('screen').dataset.mode === 'freespins';
    // inside the bonus a dev spin spends one free spin (the last one ends the round)
    if (!feature && inBonus) {
      feature = { type: 'free_spins', triggered: false, spins_remaining: Math.max(0, (gameState.freeSpinsRemaining || 1) - 1), multiplier: null };
    }
    return {
      grid, winning_cells: [], line_wins: [], count_wins: [], total_win: total,
      balance: gameState.balance + total, feature, popup, wild_events: [], coin_multiplier: null,
      multiplier_wilds: [], hold_and_win: null, wheel_of_fortune: null, max_win_reached: false,
      avalanche: { steps, total_win: total },
    };
  }
  const tierPopup = (total) => {
    const x = total / bet();
    if (x >= 50) return { type: 'epicWin', amount: total };
    if (x >= 25) return { type: 'megaWin', amount: total };
    if (x >= 10) return { type: 'bigWin', amount: total };
    return null;
  };

  // one winning step: n of `code` (some of them WILDs), an optional multiplier token
  function winStep(grid, code, n, { wilds = 0, token = null } = {}) {
    const cells = shuffle(allCells());
    const positions = cells.slice(0, n);
    positions.forEach((p, i) => { grid[p.row][p.col] = i < wilds ? 'wild' : code; });
    const tokens = [];
    if (token) {
      const t = cells[n];
      grid[t.row][t.col] = `x${token}`;
      tokens.push({ row: t.row, col: t.col, value: token });
    }
    fill(grid, [code]);
    const amount = pay(code, n) * bet();
    const mult = token || 1;
    return {
      wins: [{ symbol: code, count: n, amount, positions }],
      step_multiplier: mult,
      step_win: amount * mult,
      grid_after: collapse(grid, [...positions, ...tokens], [code]),
      tokens_consumed: tokens,
      bombs_detonated: [],
    };
  }

  const spin = (data) => {
    if (gameState.isSpinning) throw new Error('спин ещё идёт');
    return window.__devSpin(data);
  };

  function combo(code, n, opts = {}) {
    const grid = emptyGrid();
    const step = winStep(grid, code, n, opts);
    const popup = opts.popup ? { type: opts.popup, amount: step.step_win } : tierPopup(step.step_win);
    return spin(response(grid, [step], { popup }));
  }

  // k winning steps in a row: each win is laid onto the grid the previous step left behind
  function chain(k) {
    const first = emptyGrid();
    let cur = first;
    const steps = [];
    for (let i = 0; i < k; i += 1) {
      const code = REG[rnd(REG.length)];
      const n = 8 + rnd(4);
      const cells = shuffle(allCells()).slice(0, n);
      cells.forEach((p) => { cur[p.row][p.col] = code; });
      if (i === 0) fill(cur, [code]);
      const amount = pay(code, n) * bet();
      const after = collapse(cur, cells, [code]);
      steps.push({ wins: [{ symbol: code, count: n, amount, positions: cells }], step_multiplier: 1, step_win: amount,
        grid_after: after, tokens_consumed: [], bombs_detonated: [] });
      cur = after; // the next win is laid onto exactly the grid this step shows
    }
    const total = steps.reduce((s, st) => s + st.step_win, 0);
    return spin(response(first, steps, { popup: tierPopup(total) }));
  }

  function rocket() {
    const grid = fill(emptyGrid(), []);
    const r0 = 1 + rnd(3);
    const c0 = 1 + rnd(4);
    grid[r0][c0] = 'bomb';
    const cleared = [];
    for (let c = 0; c < COLS; c += 1) cleared.push({ row: r0, col: c });
    for (let r = 0; r < ROWS; r += 1) if (r !== r0) cleared.push({ row: r, col: c0 });
    return spin(response(grid, [{
      wins: [], step_multiplier: 1, step_win: 0, tokens_consumed: [],
      bombs_detonated: [{ row: r0, col: c0, cleared }],
      grid_after: collapse(grid, cleared, []),
    }]));
  }

  function scatters(n) {
    const grid = fill(emptyGrid(), []);
    shuffle(allCells()).slice(0, n).forEach((p) => { grid[p.row][p.col] = 'scatter'; });
    const inBonus = document.getElementById('screen').dataset.mode === 'freespins';
    const spins = 7 + (inBonus ? gameState.freeSpinsRemaining || 0 : 0);
    return spin(response(grid, [], {
      feature: { type: 'free_spins', triggered: true, spins_remaining: spins, multiplier: null },
      popup: { type: 'bonusSpinsWin', amount: 7 },
    }));
  }

  function emptySpin() {
    return spin(response(fill(emptyGrid(), []), []));
  }

  const amount = () => Number(DevTools.value('amount')) || 123450;
  // a hero clip, on the screen where that hero lives (the base / bonus room switches with no
  // transition — a dev view only); herofx swaps the skeleton on the mode change
  async function heroClip(mode, clip) {
    if (document.getElementById('screen').dataset.mode !== mode) {
      applyModeScreen(mode);
      if (mode === 'freespins') updateFreeSpinsCounter(gameState.freeSpinsRemaining || 7);
      await new Promise((r) => setTimeout(r, 120));
    }
    if (!UXFX.heroPlay(clip)) throw new Error(`нет клипа ${clip} (скелет ещё грузится?)`);
  }
  const img = (code) => `img/uniqorn-christmas/symbols/${code}.png`;
  const symbolRows = REG.map((code) => ({ key: code, label: NAMES[code], img: img(code) }));

  DevTools.mount({
    fields: [{ key: 'amount', label: 'Сумма попапа', value: 123450 }],
    tabs: [
      { title: 'Экраны', sections: [
        { title: 'Режим', items: [
          { label: 'База', run: () => { gameState.freeSpinsRemaining = 0; return setFreeSpinsMode(false); } },
          { label: 'Бонус (попап входа + упаковка)', run: async () => { gameState.freeSpinsRemaining = 7; await setFreeSpinsMode(true, 7); updateFreeSpinsCounter(7); } },
        ] },
        { title: 'Превью-скрины', items: [
          { label: 'Превью (как при загрузке)', run: () => UXFX.showScreen('feature') },
          { label: 'Бонус-скрин (7 спинов)', run: () => UXFX.showScreen('bonus', { spins: 7 }) },
        ] },
        { title: 'Смена экрана', items: [
          { label: 'Упаковка (без смены режима)', run: () => UXFX.giftWrap(() => {}) },
        ] },
      ] },
      { title: 'Комбинации', sections: [
        { title: 'Комбинация N штук', matrix: { rows: symbolRows, cols: [8, 10, 12, 15], colLabel: (n) => `${n}`, run: (row, n) => combo(row.key, n) } },
        { title: 'С WILD (2 мешка внутри)', matrix: { rows: symbolRows, cols: [8, 10, 12], colLabel: (n) => `${n}`, run: (row, n) => combo(row.key, n, { wilds: 2 }) } },
        { title: 'Особые', items: [
          { label: 'Ракета', run: rocket },
          ...[2, 3, 5, 7, 9].map((x) => ({ label: `Множитель x${x}`, run: () => combo(REG[rnd(4)], 9, { token: x }) })),
          { label: 'Каскад из 3 шагов', run: () => chain(3) },
          { label: 'Пустой спин', run: emptySpin },
        ] },
        { title: 'Скаттеры', items: [
          { label: '3 скаттера → бонус', run: () => scatters(3) },
          { label: '4 скаттера → бонус', run: () => scatters(4) },
        ] },
        { title: 'Выигрыш с попапом', items: [
          { label: 'BIG WIN', run: () => combo('hp_cookie', 12, { popup: 'bigWin' }) },
          { label: 'MEGA WIN', run: () => combo('hp_whiskey', 15, { popup: 'megaWin' }) },
          { label: 'EPIC WIN', run: () => combo('hp_candy', 15, { token: 9, popup: 'epicWin' }) },
        ] },
      ] },
      { title: 'Попапы', sections: [
        { title: 'Плашка (сумма из поля)', items: [
          { label: 'BIG WIN', run: () => playPopup('bigWin', amount()) },
          { label: 'MEGA WIN', run: () => playPopup('megaWin', amount()) },
          { label: 'EPIC WIN', run: () => playPopup('epicWin', amount()) },
          { label: 'BONUS SPINS WIN', run: () => playPopup('bonusSpinsWin', 7) },
          { label: 'BONUS SPINS TOTAL WIN', run: () => playPopup('bonusSpinsTotalWin', amount()) },
          { label: 'Покупка бонуса (диалог)', run: () => document.querySelector('.sign-buy-bonus').click() },
        ] },
      ] },
      { title: 'Герой', sections: [
        { title: 'Базовый герой (переключает в базу)', items: [
          ...[['asleep', 'Спит (луп)'], ['wake', 'Просыпается'], ['drowsy', 'Сонный (луп)'], ['toast', 'Вин: тост'],
            ['point', 'Тычет на BUY BONUS'], ['doze', 'Засыпает']].map(([clip, label]) => ({ label, run: () => heroClip('base', clip) })),
        ] },
        { title: 'Бонусный герой (переключает в бонус)', items: [
          ...[['idle', 'Айдл (луп): моргает, ухмыляется'], ['win', 'Вин: ХО-ХО-ХО'], ['anticipation', 'Ожидание (луп)']]
            .map(([clip, label]) => ({ label, run: () => heroClip('freespins', clip) })),
        ] },
        { title: 'Скорость анимаций героя', items: [
          { label: '1×', run: () => UXFX.heroSpeed(1) },
          { label: '0.5×', run: () => UXFX.heroSpeed(0.5) },
          { label: '0.25×', run: () => UXFX.heroSpeed(0.25) },
          { label: 'Пауза', run: () => UXFX.heroSpeed(0) },
        ] },
      ] },
    ],
  });
})();
