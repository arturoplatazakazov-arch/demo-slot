// UNIQristmas — sound event catalogue on the shared engine (js/sound-kit.js), driven by the
// ♪ sound lab of the DEV pult (js/dev-tools.js; localhost or ?dev=1).
//
// No themed pack for this game yet: events point at Sugar Galaxy's cascade set (same
// mechanic) and sound/common/ where one fits; the rest are listed in ♪ as «нет звука» so the
// sound designer sees every moment that wants a sound, and can drop a file onto it (⤒) or
// pick any file of the library (+). A choice made in ♪ is kept per game in localStorage
// ('soundlab.uniqorn-christmas').
//
// API the slot uses (same as before): playSfx(name), playMusic('base'|'bonus'),
// toggleMuted(), setMuted(), muted, preloadPromises.
(function () {
  const COMMON = 'sound/common/';
  const SG = 'sound/sugar-galaxy/';

  window.Sound = SoundKit.create({
    game: 'uniqorn-christmas',
    sfxVolume: 0.7,
    musicVolume: 0.35,
    events: {
      base: { kind: 'music', group: 'Музыка', label: 'Музыка — база', src: [`${SG}BG_Base.mp3`] },
      bonus: { kind: 'music', group: 'Музыка', label: 'Музыка — фриспины', src: [`${SG}BG_Bonus.wav`] },

      spinStart: { group: 'Спин', label: 'Старт спина (0.1 с после нажатия)', src: [`${SG}SPIN_Start.mp3`, `${COMMON}reel-start.mp3`] },
      cascadeDrop: { group: 'Спин', label: 'Элементы падают на поле', src: [`${SG}Element_drop.mp3`] },

      smallWin: { group: 'Выигрыши', label: 'Комбинация (каждый шаг каскада)', src: [`${SG}WIN_Small.mp3`] },
      winBoom: { group: 'Выигрыши', label: 'Взрыв выигравших элементов', src: [`${SG}WIN_Boom.mp3`] },
      multiplierToken: { group: 'Выигрыши', label: 'Множитель летит в счётчик' },
      bigWin: { group: 'Выигрыши', label: 'BIG WIN', src: [`${SG}WIN_Big.mp3`] },
      megaWin: { group: 'Выигрыши', label: 'MEGA WIN', src: [`${SG}WIN_Mega.mp3`] },
      epicWin: { group: 'Выигрыши', label: 'EPIC WIN', src: [`${SG}WIN_Epic.mp3`] },
      fsWin: { group: 'Выигрыши', label: 'BONUS SPINS WIN (попап входа в бонус)' },
      bonusTotalWin: { group: 'Выигрыши', label: 'BONUS SPINS TOTAL WIN' },

      scatterWin: { group: 'Символы', label: 'Скаттеры — запуск бонуса' },
      bombExplode: { group: 'Символы', label: 'Ракета взрывается', src: [`${SG}bomb-explode.mp3`] },

      wrapIn: { group: 'Смена экрана', label: 'Упаковка — бумага закрывает экран', src: [`${SG}Element_drop.mp3`] },
      wrapBow: { group: 'Смена экрана', label: 'Упаковка — бант', src: [`${COMMON}Popup-open.mp3`] },
      wrapOut: { group: 'Смена экрана', label: 'Упаковка — бант сорван, бумага рвётся', src: [`${COMMON}Popup-close.mp3`] },

      heroWake: { group: 'Герой', label: 'Герой просыпается (храп обрывается)' },
      heroPoint: { group: 'Герой', label: 'Герой тычет на BUY BONUS' },

      click: { group: 'Интерфейс', label: 'Клик', src: [`${COMMON}Click_UI.mp3`] },
      popupOpen: { group: 'Интерфейс', label: 'Попап открылся', src: [`${COMMON}Popup-open.mp3`] },
      popupClose: { group: 'Интерфейс', label: 'Попап закрылся', src: [`${COMMON}Popup-close.mp3`] },
    },
  });
})();
