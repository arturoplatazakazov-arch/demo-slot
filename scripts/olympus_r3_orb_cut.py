"""Round 3 orb (generated in ChatGPT, 2026-12-14): cut the 3-tier sheet into 320x320 symbols orb_t1..t3.webp.
Objects are split by empty alpha columns, cropped to their bbox and centred; the tiers keep a size step
(t1 smaller than t3) so the value reads from the size too.   olympus_r3_orb_cut.py SHEET.png OUT_DIR"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sheet, out = Image.open(sys.argv[1]).convert("RGBA"), Path(sys.argv[2])
a = np.asarray(sheet)[..., 3]
cols = (a > 20).any(0)
runs, x = [], 0
while x < len(cols):
    if cols[x]:
        x0 = x
        while x < len(cols) and cols[x]: x += 1
        runs.append((x0, x))
    x += 1
runs = [r for r in runs if r[1] - r[0] > 60]          # drop stray arc specks
# merge runs separated by tiny gaps (arcs detached from an orb)
merged = []
for r in runs:
    if merged and r[0] - merged[-1][1] < 40: merged[-1] = (merged[-1][0], r[1])
    else: merged.append(r)
assert len(merged) == 3, merged
S = 320
for t, ((x0, x1), fit) in enumerate(zip(merged, (.84, .93, 1.0)), 1):
    im = sheet.crop((x0, 0, x1, sheet.height)); im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox())
    k = S * .98 * fit / max(im.size)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    c = Image.new("RGBA", (S, S)); c.alpha_composite(im, ((S - im.width) // 2, (S - im.height) // 2))
    c.save(out / f"orb_t{t}.webp", "WEBP", quality=94, method=6)
    print(t, (x0, x1), im.size)
