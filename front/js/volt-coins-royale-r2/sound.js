// Volt Coins V3 — звук через общий SoundKit (js/sound-kit.js): кнопка ♪
// DEV-пульта (js/dev-tools.js) переключает варианты, громкость каждого события
// и глушит отдельные звуки прямо на живом слоте; выбор хранится в
// localStorage (soundlab.volt-coins-royale-r2). Игра зовёт Sound.playSfx / stopSfx /
// playMusic как раньше. Пакет — sound/volt-coins/ (ILL_1_VoltCoin от
// звукорежиссёра, 2026-10-20); первым в src стоит звук, который играет сейчас,
// дальше — прежние примерки (coin_try / zap_try / antic_try) и запасные файлы пакета.
(function () {
  const VC = 'sound/volt-coins/';
  const q = new URLSearchParams(location.search);
  // старые ссылки примерки (?coin= / ?zap= / ?antic=) по-прежнему выбирают вариант
  const pickTry = (param, names, folder) => {
    const n = names[Number(q.get(param)) - 1];
    return n ? `${VC}${folder}/${n}.wav` : null;
  };
  const COIN_TRY = ['coin_1_metal_tap', 'coin_2_chip_clack', 'coin_3_heavy_drop', 'coin_4_electric_drop', 'coin_5_short_ting', 'coin_6_soft_thud'];
  const ZAP_TRY = ['zap_1_snap_zap', 'zap_2_tesla_arc', 'zap_3_charge_release', 'zap_4_spark_shower', 'zap_5_zap_sweep', 'zap_6_thunder_strike'];
  const ANTIC_TRY = ['antic_1_tempo', 'antic_2_speedup', 'antic_3_cut_middle', 'antic_4_no_intro', 'antic_5_tempo_trim'];
  const f = (name) => VC + name;
  // Royal Coins: свой пакет без электричества (scripts/volt_coins_royale_sfx.py)
  const RC = 'sound/volt-coins-royale/';
  const r = (name) => RC + name;
  const tries = (folder, names) => names.map((n) => `${VC}${folder}/${n}.wav`);

  // Музыка и фон зала идут парой: «трек + фон@k» (слои SoundKit). Фон был
  // 0.22/3 при музыке 0.35 → слой ×0.21 от громкости музыки.
  const AMB = '@0.21';

  window.Sound = SoundKit.create({
    game: 'volt-coins-royale-r2',
    sfxVolume: 0.7,
    musicVolume: 0.35,
    events: {
      // --- Барабаны ---
      spinStart: { group: 'Барабаны', label: 'Старт спина / респина', src: [r('UI_Spin.wav'), f('UI_Spin.mp3'), f('HOLDWIN_Respin.mp3'), f('REELS_Spinloop.mp3')] },
      reelStop: { group: 'Барабаны', label: 'Стоп барабана', src: [r('REELS_Reelstop.wav'), f('REELS_Reelstop.mp3')] },
      finalReelStop: { group: 'Барабаны', label: 'Стоп последнего барабана', src: [r('REELS_Finalstop.wav'), f('REELS_Finalstop.mp3')] },
      anticipation: { group: 'Барабаны', label: 'Антисипация (2 монеты на линии)',
        src: [r('REELS_Anticipation.wav'), f('REELS_Anticipation_short.wav'), ...tries('antic_try', ANTIC_TRY), f('REELS_Anticipation_Nearhit.mp3')],
        variant: pickTry('antic', ANTIC_TRY, 'antic_try') },
      coinLand: { group: 'Барабаны', label: 'Монета упала на барабан',
        src: [r('SYMBOL_Coin_Landing.wav'), f('SYMBOL_Coin_Landing_v3.wav'), ...tries('coin_try', COIN_TRY), f('SYMBOL_Coin_Landing_soft.wav'), f('SYMBOL_Coin_Landing.mp3')],
        variant: pickTry('coin', COIN_TRY, 'coin_try') },
      coilBuzz: { group: 'Барабаны', label: 'Блик призмы в простое',
        src: [r('SFX_PrismGlint.wav'), f('SFX_CoilArc.wav'), ...tries('zap_try', ZAP_TRY), f('SFX_CoilBuzz.wav')],
        variant: pickTry('zap', ZAP_TRY, 'zap_try') },

      // --- Выигрыши ---
      winPresent: { group: 'Выигрыши', label: 'Показ выигрышной линии', src: [r('UI_Winpresent.wav'), f('UI_Winpresent.mp3')] },
      smallWin: { group: 'Выигрыши', label: 'Мелкий выигрыш (без попапа)', src: [r('WIN_Smallwin.wav'), f('WIN_Smallwin.mp3')] },
      bigWin: { group: 'Выигрыши', label: 'BIG WIN', src: [r('WIN_Bigwin.wav'), f('WIN_Bigwin.mp3')] },
      megaWin: { group: 'Выигрыши', label: 'MEGA WIN', src: [r('WIN_Megawin.wav'), f('WIN_Megawin.mp3')] },
      epicWin: { group: 'Выигрыши', label: 'EPIC WIN', src: [r('WIN_Epicwin.wav'), f('WIN_Epicwin.mp3')] },

      // --- Символы в выигрышной линии ---
      sym_horseshoe: { group: 'Символы', label: 'Подкова', src: [r('SYMBOL_Horseshoe.wav'), f('SYMBOL_Horseshoe.mp3')] },
      sym_star: { group: 'Символы', label: 'Звезда', src: [r('SYMBOL_Star.wav'), f('SYMBOL_Star.mp3')] },
      sym_bar: { group: 'Символы', label: 'BAR', src: [r('SYMBOL_BAR.wav'), f('SYMBOL_BAR.mp3')] },
      sym_seven: { group: 'Символы', label: '7', src: [r('SYMBOL_Seven.wav'), f('SYMBOL_Seven.mp3')] },
      sym_bell: { group: 'Символы', label: 'Колокол', src: [r('SYMBOL_Bell.wav'), f('SYMBOL_Bell.mp3')] },
      sym_ingot: { group: 'Символы', label: 'Слиток', src: [r('SYMBOL_Goldbar.wav'), f('SYMBOL_Goldbar.mp3')] },
      sym_diamond: { group: 'Символы', label: 'Бриллиант', src: [r('SYMBOL_Diamond.wav'), f('SYMBOL_Diamond.mp3')] },
      sym_wild: { group: 'Символы', label: 'Wild', src: [r('SYMBOL_Wild.wav'), f('SYMBOL_Wild.mp3')] },

      // --- Hold & Win ---
      holdWinTrigger: { group: 'Hold & Win', label: 'Триггер: 3 монеты в линию', src: [r('HOLDWIN_Trigger.wav'), f('HOLDWIN_Trigger.mp3')] },
      baseToBonus: { group: 'Hold & Win', label: 'Переход база → раунд', src: [r('TRANSITION_BaseToBonus.wav'), f('TRANSITION_BaseToBonus.mp3')] },
      holdWinStart: { group: 'Hold & Win', label: 'Старт раунда', src: [r('HOLDWIN_Start.wav'), f('HOLDWIN_Start.mp3'), f('BONUS_HoldwinStart.mp3')] },
      respinCount: { group: 'Hold & Win', label: 'Счётчик респинов −1', src: [r('HOLDWIN_Respincount.wav'), f('HOLDWIN_Respincount.mp3')] },
      resetCounter: { group: 'Hold & Win', label: 'Счётчик сброшен на 3', src: [r('HOLDWIN_Resetcounter.wav'), f('HOLDWIN_Resetcounter.mp3')] },
      newCoin: { group: 'Hold & Win', label: 'Новая монета в раунде', src: [r('HOLDWIN_NewCoin.wav'), f('HOLDWIN_NewCoin.mp3')] },
      coinLock: { group: 'Hold & Win', label: 'Монета закрепилась', src: [r('HOLDWIN_CoinLock.wav'), f('HOLDWIN_CoinLock.mp3')] },
      jackpotCoin: { group: 'Hold & Win', label: 'Выпала джекпот-монета', src: [r('HOLDWIN_JackpotCoin.wav'), f('HOLDWIN_JackpotCoin.mp3')] },
      gridComplete: { group: 'Hold & Win', label: 'Всё поле заполнено', src: [r('HOLDWIN_GridComplete.wav'), f('HOLDWIN_GridComplete.mp3')] },
      coinCollect: { group: 'Hold & Win', label: 'Сбор монет', src: [r('HOLDWIN_CoinCollect.wav'), f('HOLDWIN_CoinCollect.mp3'), f('WIN_Coinloop.mp3')] },
      roundTotalWin: { group: 'Hold & Win', label: 'Итог раунда (TOTAL WIN)', src: [r('HOLDWIN_End.wav'), f('HOLDWIN_End.mp3')] },
      bonusToBase: { group: 'Hold & Win', label: 'Переход раунд → база', src: [r('TRANSITION_BonusToBase.wav'), f('TRANSITION_BonusToBase.mp3')] },

      // --- Джекпоты ---
      jackpotReveal: { group: 'Джекпоты', label: 'Раскрытие джекпота', src: [r('TRANSITION_JackpotReveal.wav'), f('TRANSITION_JackpotReveal.mp3')] },
      jackpot_mini: { group: 'Джекпоты', label: 'MINI', src: [r('JACKPOT_Mini.wav'), f('JACKPOT_Mini.mp3')] },
      jackpot_minor: { group: 'Джекпоты', label: 'MINOR', src: [r('JACKPOT_Minor.wav'), f('JACKPOT_Minor.mp3')] },
      jackpot_major: { group: 'Джекпоты', label: 'MAJOR', src: [r('JACKPOT_Major.wav'), f('JACKPOT_Major.mp3')] },
      jackpot_grand: { group: 'Джекпоты', label: 'GRAND', src: [r('JACKPOT_Grand.wav'), f('JACKPOT_Grand.mp3')] },

      // --- Покупка бонуса ---
      buyBonus: { group: 'Покупка бонуса', label: 'Кнопка BUY BONUS', src: [r('UI_Buybonus.wav'), f('UI_Buybonus.mp3')] },
      buyConfirm: { group: 'Покупка бонуса', label: 'Покупка подтверждена', src: [r('BONUS_BuyConfirm.wav'), f('BONUS_BuyConfirm.mp3')] },

      // --- Интерфейс ---
      click: { group: 'Интерфейс', label: 'Клик', src: [r('UI_Click.wav'), f('UI_Click.mp3')] },
      bet: { group: 'Интерфейс', label: 'Ставка ±', src: [r('UI_Bet.wav'), f('UI_Bet.mp3')] },
      autoplay: { group: 'Интерфейс', label: 'Автоигра', src: [r('UI_Autoplay.wav'), f('UI_Autoplay.mp3')] },
      toggle: { group: 'Интерфейс', label: 'Турбо / звук', src: [r('UI_Toggle.wav'), f('UI_Toggle.mp3')] },
      popupOpen: { group: 'Интерфейс', label: 'Попап открылся', src: [r('UI_Popupopen.wav'), f('UI_Popupopen.mp3')] },
      popupClose: { group: 'Интерфейс', label: 'Попап закрылся', src: [r('UI_Popupclose.wav'), f('UI_Popupclose.mp3')] },

      // --- Музыка (с фоном зала под ней) ---
      base: { kind: 'music', group: 'Музыка', label: 'База (музыка + фон)',
        src: [`${f('MUSIC_Basemusic.mp3')} + ${r('AMBIENT_Baseambience.wav')}${AMB}`, r('AMBIENT_Baseambience.wav'), `${f('MUSIC_Basemusic.mp3')} + ${f('AMBIENT_Baseambience.mp3')}${AMB}`, f('MUSIC_Basemusic.mp3'), f('AMBIENT_Baseambience.mp3')] },
      bonus: { kind: 'music', group: 'Музыка', label: 'Hold & Win (музыка + фон)',
        src: [`${f('MUSIC_Bonusmusic.mp3')} + ${r('AMBIENT_Bonusambience.wav')}${AMB}`, r('AMBIENT_Bonusambience.wav'), `${f('MUSIC_Bonusmusic.mp3')} + ${f('AMBIENT_Bonusambience.mp3')}${AMB}`, f('MUSIC_Bonusmusic.mp3'), f('MUSIC_Jackpot.mp3')] },
    },
  });
})();
