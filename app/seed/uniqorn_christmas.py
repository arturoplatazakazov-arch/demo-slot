"""Seed data for the "uniqorn-christmas" demo game (front/uniqorn-christmas.html
— "UNIQristmas", a Christmas avalanche slot laid out from the designer's PSBs).

The mechanic is uniqorn-bad-santa's (itself a 1:1 clone of sugar-galaxy's
avalanche/cascade engine, app/engine/avalanche.py): 6 reels x 5 rows, count-pay
by tier ("8+ of one symbol anywhere"), no paylines. The PSB's own symbol set:

- 4 low pays: cracked baubles in red / yellow / green / blue.
- 3 high pays on framed tiles: whiskey (green), unicorn cookie (blue), candy
  canes (yellow) — the art has three, not four.
- WILD (the gift sack) substitutes into whichever REGULAR symbol has the most
  positions; SCATTER (the Santa unicorn) is trigger-only, 3 = 7 free spins.
- x2/x3/x5/x7/x9 are multiplier tokens (the PSB has all five): every token on
  the board sums into a winning cascade step's multiplier.
- "bomb" is the firework rocket: clears its own row + column, pays nothing.
- Codes match front/js/uniqorn-christmas/slot.js's SYMBOL_CODES and the PNGs
  under front/img/uniqorn-christmas/symbols/ 1:1.
- Placeholder math (reel weights, paytable tiers) carried over from
  uniqorn-bad-santa, not RTP-tuned.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import FeatureConfig, Game, GameConfig, Symbol
from app.models.enums import FeatureType, GameConfigStatus, SymbolType
from app.seed._runner import CatalogMeta, get_or_seed

GAME_CODE = "uniqorn-christmas"
GAME_NAME = "UNIQristmas"
CATALOG_BADGE = "Avalanche"
CATALOG_DESCRIPTION = "Новогодний каскадный слот: Санта-единорог в кресле, ракеты-бомбы и множители до x9"
CATALOG_COVER_PATH = "img/uniqorn-christmas/img/cover.jpg"
CATALOG_PLAY_URL = "uniqorn-christmas.html"

NUM_REELS = 6
NUM_ROWS = 5

# Tiered count-pay paytables: key = the lowest count that tier pays at (the top
# key is open-ended, "this count or more"). See app/engine/avalanche.py:_best_tier.
_LOW_TIER_PAYS = {"8": 0.5, "10": 1, "12": 2, "15": 5}
_HIGH_TIER_PAYS = {"8": 1, "10": 2.5, "12": 5, "15": 15}
# scatter/wild/token/bomb pay nothing through a tier of their own — trigger-only,
# substitute-only or modifier-only.
_NO_PAYS: dict[str, float] = {}

# code -> (symbol_type, tier, reel_weight (same on all 6 reels), paytable, multiplier_value, is_bomb)
_SYMBOLS: list[tuple[str, str, str, int, dict, int | None, bool]] = [
    ("scatter", SymbolType.SCATTER.value, "low", 2, _NO_PAYS, None, False),
    ("wild", SymbolType.WILD.value, "high", 2, _NO_PAYS, None, False),
    # High pays — the three framed tiles of the PSB.
    ("hp_whiskey", SymbolType.REGULAR.value, "high", 5, _HIGH_TIER_PAYS, None, False),
    ("hp_cookie", SymbolType.REGULAR.value, "high", 6, _HIGH_TIER_PAYS, None, False),
    ("hp_candy", SymbolType.REGULAR.value, "high", 7, _HIGH_TIER_PAYS, None, False),
    # Low pays — the cracked baubles.
    ("lp_blue", SymbolType.REGULAR.value, "low", 14, _LOW_TIER_PAYS, None, False),
    ("lp_red", SymbolType.REGULAR.value, "low", 13, _LOW_TIER_PAYS, None, False),
    ("lp_green", SymbolType.REGULAR.value, "low", 12, _LOW_TIER_PAYS, None, False),
    ("lp_yellow", SymbolType.REGULAR.value, "low", 11, _LOW_TIER_PAYS, None, False),
    # Multiplier tokens — rarer the bigger the value.
    ("x2", SymbolType.BONUS.value, "low", 3, _NO_PAYS, 2, False),
    ("x3", SymbolType.BONUS.value, "low", 2, _NO_PAYS, 3, False),
    ("x5", SymbolType.BONUS.value, "low", 1, _NO_PAYS, 5, False),
    ("x7", SymbolType.BONUS.value, "low", 1, _NO_PAYS, 7, False),
    ("x9", SymbolType.BONUS.value, "low", 1, _NO_PAYS, 9, False),
    # The rocket — clears its row + column, pays nothing itself.
    ("bomb", SymbolType.BONUS.value, "low", 1, _NO_PAYS, None, True),
]

# Human-readable names for the paytable popup (session-start's `symbols`).
_SYMBOL_NAMES = {
    "scatter": "Scatter",
    "wild": "Gift Sack Wild",
    "hp_whiskey": "Whiskey",
    "hp_cookie": "Unicorn Cookie",
    "hp_candy": "Candy Canes",
    "lp_blue": "Blue Bauble",
    "lp_red": "Red Bauble",
    "lp_green": "Green Bauble",
    "lp_yellow": "Yellow Bauble",
    "x2": "x2",
    "x3": "x3",
    "x5": "x5",
    "x7": "x7",
    "x9": "x9",
    "bomb": "Rocket",
}

BET_STEPS = [10000, 25000, 50000, 100000, 250000, 500000]


def build_game_config() -> tuple[Game, GameConfig]:
    """Construct (unpersisted) ORM objects for the demo game's v1 config."""
    game = Game(
        code=GAME_CODE, name=GAME_NAME,
        catalog_badge=CATALOG_BADGE, catalog_description=CATALOG_DESCRIPTION,
        catalog_cover_path=CATALOG_COVER_PATH, catalog_play_url=CATALOG_PLAY_URL,
    )
    config = GameConfig(
        game=game,
        version=1,
        status=GameConfigStatus.ACTIVE.value,
        num_reels=NUM_REELS,
        num_rows=NUM_ROWS,
        target_rtp=0.96,
        min_bet=BET_STEPS[0],
        max_bet=BET_STEPS[-1],
        bet_step=BET_STEPS[0],
        bet_steps=BET_STEPS,
        notes="Seed config — placeholder math from uniqorn-bad-santa, not RTP-validated.",
    )

    for order, (code, symbol_type, tier, weight, pays, multiplier_value, is_bomb) in enumerate(_SYMBOLS):
        Symbol(
            game_config=config,
            code=code,
            name=_SYMBOL_NAMES.get(code, code.replace("_", " ").title()),
            symbol_type=symbol_type,
            tier=tier,
            reel_weights=[weight] * NUM_REELS,
            paytable=pays,
            multiplier_value=multiplier_value,
            is_bomb=is_bomb,
            display_order=order,
        )

    FeatureConfig(
        game_config=config,
        feature_type=FeatureType.AVALANCHE.value,
        enabled=True,
        params={
            # Win-multiplier trail applied per cascade step (index clamped to the
            # last entry once it runs out). Multiplier tokens add on top of this.
            "multiplier_steps": [1, 2, 3, 5],
            "max_cascades": 20,
        },
        display_order=0,
    )
    FeatureConfig(
        game_config=config,
        feature_type=FeatureType.FREE_SPINS.value,
        enabled=True,
        params={
            "trigger_symbol_code": "scatter",
            "trigger_count": 3,
            "spins_awarded": 7,
            "retrigger_enabled": True,
            "win_multiplier": 1,
        },
        display_order=1,
    )
    FeatureConfig(
        game_config=config,
        feature_type=FeatureType.BONUS_BUY.value,
        enabled=True,
        params={
            "products": [
                {"buy_id": "free_spins_buy", "cost_multiplier": 100, "target_feature_id": "free_spins"},
            ],
        },
        display_order=2,
    )

    return game, config


_CATALOG = CatalogMeta(
    badge=CATALOG_BADGE,
    description=CATALOG_DESCRIPTION,
    cover_path=CATALOG_COVER_PATH,
    play_url=CATALOG_PLAY_URL,
    force=True,
    display_name=GAME_NAME,
)


async def get_or_seed_active_config(db: AsyncSession) -> GameConfig:
    """Идемпотентный сид этой игры — вся логика в app/seed/_runner.py."""
    return await get_or_seed(
        db, game_code=GAME_CODE, build_game_config=build_game_config, catalog=_CATALOG
    )
