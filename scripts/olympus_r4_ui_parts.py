"""Olympus Thunder r4: the client's new UI kit (ui_v3 parts) -> front/img/olympus-thunder/r4/ui/.

The buttons are copied as they are. Two things the kit does not have are built from it:
  blank.png      - the button body with no icon (menu.png with its white bars painted over)
  sound_on.png   - the speaker from sound.png without the slash, plus two sound waves
Text parts (balance / bet / win / game name / demo) are NOT used: the page sets that text live.

usage: python3 scripts/olympus_r4_ui_parts.py KIT_DIR OUT_DIR
  KIT_DIR holds ui-zapchasti/ui_v3 and ui-mob-zapchasti/ui_v3
"""
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

kit, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
desk = os.path.join(kit, 'ui-zapchasti', 'ui_v3')
mob = os.path.join(kit, 'ui-mob-zapchasti', 'ui_v3')

for name in ['autoplay', 'bet-decrease', 'bet-increase', 'buy-bonus', 'menu', 'sound', 'spin', 'turbo']:
    shutil.copy(os.path.join(desk, name + '.png'), os.path.join(out, name + '.png'))
shutil.copy(os.path.join(mob, 'lower_gradient.png'), os.path.join(out, 'lower_gradient.png'))

# ---- blank body: every bright pixel inside the disc takes the body colour
m = np.array(Image.open(os.path.join(desk, 'menu.png')).convert('RGBA')).astype(np.float32)
h, w = m.shape[:2]
yy, xx = np.mgrid[0:h, 0:w]
inside = (xx - 60) ** 2 + (yy - 58) ** 2 < 36 ** 2
body = np.array([45, 45, 52, 212], np.float32)
bright = m[..., :3].mean(2) > 60
blank = m.copy()
blank[inside & bright] = body
# icon edge pixels (anti-aliasing) also fall back to the body colour
edge = inside & (m[..., 3] > 150) & (np.abs(m[..., :3].mean(2) - 47) > 4)
blank[edge] = body
Image.fromarray(blank.astype(np.uint8)).save(os.path.join(out, 'blank.png'))

# ---- sound on: speaker (geometry measured from sound.png) + two arcs, 4x supersampled
S = 4
ic = Image.new('L', (w * S, h * S), 0)
d = ImageDraw.Draw(ic)
dx = -7  # the speaker moves left so speaker + waves sit centred
def P(x, y):
    return ((x + dx) * S, y * S)
d.rounded_rectangle([P(44, 47), P(57, 65)], radius=2 * S, fill=255)
d.polygon([P(55, 47), P(70.5, 34), P(72.5, 34.5), P(72.5, 76.5), P(70.5, 77), P(55, 65)], fill=255)
cx, cy = (72 + dx) * S, 56 * S
for r, wd in ((9, 4.6), (17, 4.6)):
    rr = r * S
    d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=-48, end=48, fill=255, width=int(wd * S))
# round caps on the arcs
import math
for r, wd in ((9, 4.6), (17, 4.6)):
    for a in (-48, 48):
        ex = cx + (r - wd / 2) * S * math.cos(math.radians(a))
        ey = cy + (r - wd / 2) * S * math.sin(math.radians(a))
        rc = wd / 2 * S
        d.ellipse([ex - rc, ey - rc, ex + rc, ey + rc], fill=255)
mask = np.array(ic.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
on = blank.copy()
white = np.array([255, 255, 255, 255], np.float32)
on = on * (1 - mask[..., None]) + white * mask[..., None]
Image.fromarray(on.astype(np.uint8)).save(os.path.join(out, 'sound_on.png'))
print('ok', sorted(os.listdir(out)))
