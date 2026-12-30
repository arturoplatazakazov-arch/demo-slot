"""Olympus Thunder r4: the FS hall without the statue (client round 3, item 2: no second Zeus in free spins).

ChatGPT repainted the hall with the statue removed; only the statue's side is taken from that version, the rest of
the picture stays the approved r3 hall pixel for pixel (a feathered vertical band joins the two).

usage: python3 scripts/olympus_r4_fs_hall_merge.py ORIG GPT OUT X0 X1 [Y0 Y1]
  columns < X0 come from GPT, > X1 from ORIG, linear blend between;
  optional Y0..Y1 limits the GPT part to rows < Y0 (full) blending out by Y1 (portrait: the statue is up top)
"""
import sys

import numpy as np
from PIL import Image

orig_p, gpt_p, out_p = sys.argv[1:4]
x0, x1 = int(sys.argv[4]), int(sys.argv[5])
o = Image.open(orig_p).convert('RGB')
g = Image.open(gpt_p).convert('RGB').resize(o.size, Image.LANCZOS)
W, H = o.size
xs = np.arange(W, dtype=np.float32)
wx = np.clip((x1 - xs) / max(1, x1 - x0), 0, 1)[None, :]
w = np.repeat(wx, H, 0)
if len(sys.argv) > 7:
    y0, y1 = int(sys.argv[6]), int(sys.argv[7])
    ys = np.arange(H, dtype=np.float32)
    wy = np.clip((y1 - ys) / max(1, y1 - y0), 0, 1)[:, None]
    w = w * wy
w = w ** 1.0
a = np.array(o, np.float32) * (1 - w[..., None]) + np.array(g, np.float32) * w[..., None]
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out_p, quality=90, optimize=True, progressive=True)
print('ok', out_p, o.size)
