// Dirty Money / MAFIA (Empire of Crime) — sound through the shared SoundKit
// (js/sound-kit.js), so the ♪ button of the DEV panel can audition variants,
// set per-event volumes and mute single events right on the running slot.
//
// Pack: the sound designer's "UL_14_Dirty_Money" (Extended + v2), re-encoded to
// MP3 128 kbps CBR into sound/dirty-money-mafia/ (flat, designer's file names).
// The first src of an event is the default; the rest are alternatives from the
// same pack (v2's combined cues — BONUS_Enter/Exit, WHEEL_Start/Prize — are
// offered as variants of the granular Extended ones the game hooks into).
// Suno fanfares (sound/dirty-money-mafia/suno/) go first in their event while
// the set is being made — local until the whole set is ready. The Suno
// music loops are cut on whole bars with an equal-power seam and carry a
// LAME gapless tag (encoder delay/padding), so <audio loop> wraps without a gap.
// Not hooked anywhere: WHEEL_Tick (WHEEL_Spin already carries the ticks) and
// WIN_Cashloop (the game has no count-up).
const DM = 'sound/dirty-money-mafia/';
const dm = (name) => `${DM}${name}.mp3`;
// Music and ambience are separate layers the designer wants played together.
const AMB = '@0.5';

window.Sound = SoundKit.create({
  game: 'dirty-money-mafia',
  sfxVolume: 0.7,
  musicVolume: 0.35,
  events: {
    // --- Барабаны ---
    spinStart: { group: 'Барабаны', label: 'Нажатие SPIN', src: [dm('UI_Spin')] },
    reelLoop: { group: 'Барабаны', label: 'Вращение барабанов (петля)', src: [dm('REELS_Spinloop')], loop: true },
    reelStop: { group: 'Барабаны', label: 'Стоп барабана', src: [dm('REELS_Reelstop')] },
    finalReelStop: { group: 'Барабаны', label: 'Стоп последнего барабана', src: [dm('REELS_Finalstop'), dm('REELS_Turbostop')] },
    anticipation: { group: 'Барабаны', label: 'Антисипация (2 скаттера)', src: [dm('REELS_Anticipation')] },

    // --- Символы: акцент символа, который выиграл больше всех ---
    sym_common_blue: { group: 'Символы', label: '♠ Пика', src: [dm('SYMBOL_Spade')] },
    sym_common_red: { group: 'Символы', label: '♥ Черва', src: [dm('SYMBOL_Heart')] },
    sym_common_green: { group: 'Символы', label: '♣ Трефа', src: [dm('SYMBOL_Club')] },
    sym_common_yellow: { group: 'Символы', label: '♦ Бубна', src: [dm('SYMBOL_Diamond')] },
    sym_rare_blue: { group: 'Символы', label: 'Полицейский', src: [dm('SYMBOL_Police')] },
    sym_rare_yellow: { group: 'Символы', label: 'Вышибала', src: [dm('SYMBOL_Bouncer')] },
    sym_rare_green: { group: 'Символы', label: 'Шулер', src: [dm('SYMBOL_Cardsharp')] },
    sym_rare_red: { group: 'Символы', label: 'Босс', src: [dm('SYMBOL_Boss')] },

    // --- Wild ---
    wildLand: { group: 'Wild', label: 'WILD появился', src: [dm('WILD_Land')] },
    wildGrow: { group: 'Wild', label: 'WILD раскрывается на барабан', src: [dm('WILD_Expand')] },
    wildWalk: { group: 'Wild', label: 'WILD шагнул на соседний барабан', src: [dm('WILD_Walk')] },
    wildWin: { group: 'Wild', label: 'Раскрытый WILD в выигрыше', src: [dm('WILD_Win')] },

    // --- Scatter ---
    scatter1: { group: 'Scatter', label: '1-й скаттер', src: [dm('SCATTER_1')] },
    scatter2: { group: 'Scatter', label: '2-й скаттер', src: [dm('SCATTER_2')] },
    scatter3: { group: 'Scatter', label: '3-й скаттер', src: [dm('SCATTER_3')] },
    scatterWin: { group: 'Scatter', label: 'Скаттеры сработали (сейф открылся)', src: [dm('SCATTER_Win'), dm('FREESPINS_Trigger')] },

    // --- Выигрыши ---
    smallWin: { group: 'Выигрыши', label: 'Сумма выигрыша (без попапа)', src: [dm('UI_Winpresent'), dm('WIN_Line')] },
    lineWin: { group: 'Выигрыши', label: 'Показ линии (несколько линий)', src: [dm('WIN_Line')] },
    bigWin: { group: 'Выигрыши', label: 'BIG WIN', src: [dm('suno/WIN_Bigwin_suno_a'), dm('suno/WIN_Bigwin_suno_b'), dm('WIN_Bigwin')] },
    megaWin: { group: 'Выигрыши', label: 'MEGA WIN', src: [dm('suno/WIN_Megawin_suno_a'), dm('suno/WIN_Megawin_suno_b'), dm('WIN_Megawin')] },
    epicWin: { group: 'Выигрыши', label: 'EPIC WIN', src: [dm('suno/WIN_Epicwin_suno_h'), dm('suno/WIN_Epicwin_suno_a'), dm('suno/WIN_Epicwin_suno_b'), dm('WIN_Epicwin')] },

    // --- Фриспины ---
    bonusEnter: { group: 'Фриспины', label: 'Переход в бонус (затемнение)', src: [dm('TRANSITION_BaseToFreespins'), dm('BONUS_Enter')] },
    fsIntro: { group: 'Фриспины', label: 'Экран FREE SPINS (число спинов)', src: [dm('FREESPINS_Intro'), dm('BONUS_Enter')] },
    fsCounter: { group: 'Фриспины', label: 'Счётчик фриспинов', src: [dm('FREESPINS_Counter')] },
    fsRetrigger: { group: 'Фриспины', label: 'Ретриггер (+фриспины)', src: [dm('FREESPINS_Retrigger')] },
    bonusExit: { group: 'Фриспины', label: 'Выход из бонуса (затемнение)', src: [dm('TRANSITION_FreespinsToBase'), dm('FREESPINS_End'), dm('BONUS_Exit')] },
    fsTotalWin: { group: 'Фриспины', label: 'Попап TOTAL WIN', src: [dm('FREESPINS_Totalwin'), dm('MUSIC_Totalwin'), dm('BONUS_Exit')] },

    // --- Покупка бонуса ---
    buyOpen: { group: 'Покупка бонуса', label: 'Кнопка Buy Free Spins', src: [dm('UI_Buyfreespins')] },
    buyConfirm: { group: 'Покупка бонуса', label: 'Покупка подтверждена ✓', src: [dm('BONUS_BuyConfirm'), dm('UI_Confirm')] },
    buyCancel: { group: 'Покупка бонуса', label: 'Отмена ✗', src: [dm('UI_Cancel')] },
    buyStart: { group: 'Покупка бонуса', label: 'Старт купленных фриспинов', src: [dm('BONUS_BuyStart')] },

    // --- Колесо фортуны ---
    wofLand: { group: 'Колесо', label: 'Символ WHEEL приземлился', src: [dm('WHEEL_Trigger')] },
    wofTransition: { group: 'Колесо', label: 'Переход к колесу', src: [dm('TRANSITION_ToWheel')] },
    wofOpen: { group: 'Колесо', label: 'Попап колеса', src: [dm('WHEEL_Intro'), dm('WHEEL_Start')] },
    wheelSpin: { group: 'Колесо', label: 'Колесо крутится', src: [dm('WHEEL_Spin')] },
    wheelStop: { group: 'Колесо', label: 'Колесо остановилось', src: [dm('WHEEL_Stop')] },
    wofPrizeMult: { group: 'Колесо', label: 'Приз: множитель', src: [dm('WHEEL_Prize_Multiplier'), dm('WHEEL_Prize')] },
    wofPrizeFs: { group: 'Колесо', label: 'Приз: FREE SPINS', src: [dm('WHEEL_Prize_Freespins'), dm('WHEEL_Prize')] },

    // --- Интерфейс ---
    click: { group: 'Интерфейс', label: 'Клик по кнопке', src: [dm('UI_Click')] },
    betPlus: { group: 'Интерфейс', label: 'Ставка +', src: [dm('UI_Betplus')] },
    betMinus: { group: 'Интерфейс', label: 'Ставка −', src: [dm('UI_Betminus')] },
    autospin: { group: 'Интерфейс', label: 'Автоспин вкл/выкл', src: [dm('UI_Autospin')] },
    turbo: { group: 'Интерфейс', label: 'Турбо', src: [dm('UI_Turbo')] },
    menu: { group: 'Интерфейс', label: 'Меню', src: [dm('UI_Menu')] },
    toggle: { group: 'Интерфейс', label: 'Переключатель (звук)', src: [dm('UI_Toggle')] },
    error: { group: 'Интерфейс', label: 'Недоступное действие', src: [dm('UI_Error')] },
    popupOpen: { group: 'Интерфейс', label: 'Попап открылся', src: [dm('UI_Popupopen')] },
    popupClose: { group: 'Интерфейс', label: 'Попап закрылся', src: [dm('UI_Popupclose')] },

    // --- Музыка (трек + эмбиент слоем) ---
    base: { kind: 'music', group: 'Музыка', label: 'База',
      src: [`${dm('suno/MUSIC_Base_suno')} + ${dm('AMBIENT_Base')}${AMB}`, dm('suno/MUSIC_Base_suno'),
        `${dm('MUSIC_Base')} + ${dm('AMBIENT_Base')}${AMB}`, dm('MUSIC_Base'), dm('AMBIENT_Base')] },
    bonus: { kind: 'music', group: 'Музыка', label: 'Фриспины',
      src: [`${dm('suno/MUSIC_Bonus_suno')} + ${dm('AMBIENT_Bonus')}${AMB}`, dm('suno/MUSIC_Bonus_suno'),
        `${dm('MUSIC_Bonus')} + ${dm('AMBIENT_Bonus')}${AMB}`, dm('MUSIC_Bonus'), dm('AMBIENT_Bonus')] },
    wheel: { kind: 'music', group: 'Музыка', label: 'Колесо фортуны', src: [dm('MUSIC_Wheel')] },
  },
});

// The old sound.js exposed the mute state through the bar's ♪-less button and
// kept the icon in sync; SoundKit owns muting now, so only the icon is left.
function updateSoundIcon() {
  document.querySelectorAll('[data-action="sound"]').forEach((btn) => {
    btn.classList.toggle('is-muted', window.Sound.isMuted());
  });
}
const origToggleMuted = window.Sound.toggleMuted;
window.Sound.toggleMuted = function () {
  origToggleMuted.call(window.Sound);
  updateSoundIcon();
};
document.addEventListener('DOMContentLoaded', updateSoundIcon);
