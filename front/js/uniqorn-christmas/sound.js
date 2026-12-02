// UNIQristmas — sound event catalogue on the shared engine (js/sound-kit.js), driven by the
// ♪ sound lab of the DEV pult (js/dev-tools.js; localhost or ?dev=1).
//
// Own pack (2026-11-29, sound/uniqorn-christmas/): the music + fanfares are the user's tracks
// (seamless FLAC loops / trimmed + levelled fanfares, scripts/uniqorn_christmas_music/), every
// short sound is synthesized to match them (scripts/uniqorn_christmas_sfx.py, F major). The
// Sugar Galaxy / common files stay as variant B to compare in ♪. A choice made in ♪ is kept
// per game in localStorage ('soundlab.uniqorn-christmas').
//
// API the slot uses (same as before): playSfx(name), playMusic('base'|'bonus'),
// toggleMuted(), setMuted(), muted, preloadPromises.
(function () {
  const COMMON = 'sound/common/';
  const SG = 'sound/sugar-galaxy/';
  const OWN = 'sound/uniqorn-christmas/';
  const V = '?p=1';
  const sfx = (key) => `${OWN}SFX_${key}.mp3${V}`;

  window.Sound = SoundKit.create({
    game: 'uniqorn-christmas',
    sfxVolume: 0.7,
    musicVolume: 0.35,
    events: {
      // base (2026-12-02): the client's smoky blues-rock, 85.8 s loop (scripts/uniqorn_christmas_music/
      // base_blues.py); the first base track stays as variant B
      base: { kind: 'music', group: 'Музыка', label: 'Музыка — база', src: [`${OWN}BG_Base.flac?p=2`, `${OWN}BG_Base_jazz.flac${V}`, `${SG}BG_Base.mp3`] },
      bonus: { kind: 'music', group: 'Музыка', label: 'Музыка — фриспины', src: [`${OWN}BG_Bonus.flac${V}`, `${SG}BG_Bonus.wav`] },

      spinStart: { group: 'Спин', label: 'Старт спина (0.1 с после нажатия)', src: [sfx('spinStart'), `${SG}SPIN_Start.mp3`, `${COMMON}reel-start.mp3`] },
      cascadeDrop: { group: 'Спин', label: 'Элементы падают на поле', src: [sfx('cascadeDrop'), `${SG}Element_drop.mp3`] },

      smallWin: { group: 'Выигрыши', label: 'Комбинация (каждый шаг каскада)', src: [sfx('smallWin'), `${SG}WIN_Small.mp3`] },
      winBoom: { group: 'Выигрыши', label: 'Взрыв выигравших элементов', src: [sfx('winBoom'), `${SG}WIN_Boom.mp3`] },
      multiplierToken: { group: 'Выигрыши', label: 'Множитель летит в счётчик', src: [sfx('multiplierToken')] },
      bigWin: { group: 'Выигрыши', label: 'BIG WIN', src: [`${OWN}WIN_Big.mp3${V}`, `${SG}WIN_Big.mp3`] },
      megaWin: { group: 'Выигрыши', label: 'MEGA WIN', src: [`${OWN}WIN_Mega.mp3${V}`, `${SG}WIN_Mega.mp3`] },
      epicWin: { group: 'Выигрыши', label: 'EPIC WIN', src: [`${OWN}WIN_Epic.mp3${V}`, `${SG}WIN_Epic.mp3`] },
      fsWin: { group: 'Выигрыши', label: 'BONUS SPINS WIN (попап входа в бонус)', src: [`${OWN}WIN_FsWin.mp3${V}`] },
      bonusTotalWin: { group: 'Выигрыши', label: 'BONUS SPINS TOTAL WIN', src: [`${OWN}WIN_TotalWin.mp3${V}`] },

      scatterWin: { group: 'Символы', label: 'Скаттеры — запуск бонуса', src: [sfx('scatterWin')] },
      bombExplode: { group: 'Символы', label: 'Ракета взрывается', src: [sfx('bombExplode'), `${SG}bomb-explode.mp3`] },

      wrapIn: { group: 'Смена экрана', label: 'Упаковка — бумага закрывает экран', src: [sfx('wrapIn'), `${SG}Element_drop.mp3`] },
      wrapBow: { group: 'Смена экрана', label: 'Упаковка — бант', src: [sfx('wrapBow'), `${COMMON}Popup-open.mp3`] },
      wrapOut: { group: 'Смена экрана', label: 'Упаковка — бант сорван, бумага рвётся', src: [sfx('wrapOut'), `${COMMON}Popup-close.mp3`] },

      heroWake: { group: 'Герой', label: 'Герой просыпается (храп обрывается)', src: [sfx('heroWake')] },
      heroPoint: { group: 'Герой', label: 'Герой тычет на BUY BONUS', src: [sfx('heroPoint')] },
      heroWoohoo: { group: 'Герой', label: 'Бонусный герой: «ХО-ХО-ХО» (вин)' },

      click: { group: 'Интерфейс', label: 'Клик', src: [sfx('click'), `${COMMON}Click_UI.mp3`] },
      popupOpen: { group: 'Интерфейс', label: 'Попап открылся', src: [sfx('popupOpen'), `${COMMON}Popup-open.mp3`] },
      popupClose: { group: 'Интерфейс', label: 'Попап закрылся', src: [sfx('popupClose'), `${COMMON}Popup-close.mp3`] },
    },
  });
})();
