"""UNIQristmas: the bonus level's room, from the designer's bonus pack (SRC_DIR = "бонусный экран
отличающиеся картинки"): the aurora room for desk and mob, the tree, the floor lamp, two gift piles,
the side table with the turkey, the BONUS SPINS LEFT plate. Positions were measured on the pack's
mockups (пример бонус деск.png, the mob mockup) by template matching — see css/uniqorn-christmas.css
"Bonus level". The hero (+ armchair) is the Spine skeleton of scripts/uniqorn_christmas_hero_bonus.py.

    python scripts/uniqorn_christmas_bonus_scene.py SRC_DIR

Output: front/img/uniqorn-christmas/bonus/ (raw copies in src/bonus/).
"""
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "front/img/uniqorn-christmas/bonus"
RAW = ROOT / "front/img/uniqorn-christmas/src/bonus"
PNG = {"christmas-tree.png": "tree.png", "torsher.png": "lamp.png", "gift1.png": "gift1.png", "gift2.png": "gift2.png",
       "table.png": "table.png", "fs-counter.png": "fs_counter.png"}


def main(src):
    src = Path(src)
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    for f in src.iterdir():
        if f.suffix.lower() in (".png", ".psd"):
            shutil.copy(f, RAW / f.name)
    Image.open(src / "bg-bonus-desk.png").convert("RGB").save(OUT / "bg_desk.jpg", quality=93)
    Image.open(src / "bonus-bg-mob.png").convert("RGB").save(OUT / "bg_mob.jpg", quality=93)
    for a, b in PNG.items():
        Image.open(src / a).convert("RGBA").save(OUT / b, optimize=True)
    for f in sorted(OUT.iterdir()):
        print(f.name, Image.open(f).size)


if __name__ == "__main__":
    main(sys.argv[1])
