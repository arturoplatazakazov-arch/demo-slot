"""Olympus Thunder r4 feature screens: the medallion ring = the approved wheel v2 rim + its bolt pointer
(img/olympus-thunder/r3/wheel2, one 1300x1300 canvas centred on the axis), no new generation.

The rim's inner edge still carries a thin fringe of the sector colours (red / purple / green) from the cut,
so everything inside r = 0.70 of the half-size is dropped; the page fills the hole with its own disc.

usage: python3 scripts/olympus_r4_feature_assets.py WHEEL2_DIR OUT_DIR
"""
import os
import sys

import numpy as np
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
rim = Image.open(os.path.join(src, 'wheel_rim.webp')).convert('RGBA')
ptr = Image.open(os.path.join(src, 'wheel_pointer.webp')).convert('RGBA')
N = rim.width
c = (N - 1) / 2
yy, xx = np.mgrid[0:N, 0:N]
r = np.hypot(xx - c, yy - c) / (N / 2)
a = np.array(rim)
# soft cut over ~1.5 px so the inner edge is not jagged
k = np.clip((r - 0.700) / 0.0025, 0, 1)
a[..., 3] = (a[..., 3] * k).astype(np.uint8)
ring = Image.fromarray(a)
ring.alpha_composite(ptr)
ring = ring.resize((1000, 1000), Image.LANCZOS)
ring.save(os.path.join(out, 'medal_ring.webp'), quality=92, method=6)
print('ok', ring.size)
