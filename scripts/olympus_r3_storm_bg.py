"""Round 3 base background, recoloured in code (no regeneration). Client: one light source — the storm above;
the orange sunset from below conflicts with it; the white temples at the edges pull the eye; more storm in the sky.
  1) warm sunset hues (orange/peach/pink) -> storm blue-grey, a little darker
  2) bright marble toward the left/right edges toned down (desktop) / toward the top corners (mobile)
  3) the sky darkened from the top, plus a soft vignette
    olympus_r3_storm_bg.py SRC DST desk|mob"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage
src, dst, kind = sys.argv[1:4]
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255
H, W = im.shape[:2]
r, g, b = im[..., 0], im[..., 1], im[..., 2]
mx, mn = im.max(2), im.min(2); d = mx - mn + 1e-6
sat = d / np.maximum(mx, 1e-3)
hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
lum = im @ np.array([.299, .587, .114], np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); yn, xn = yy / H, xx / W

# 1) sunset warmth: hue 0..55 or >330, saturated -> storm blue-grey
warm = ((hue < 58) | (hue > 290)) & (sat > .10)
w = ndimage.gaussian_filter(warm.astype(np.float32) * np.clip((sat - .10) / .22, 0, 1), 2)
w *= np.clip((yn - (.18 if kind == 'desk' else .03)) / .2, 0, 1)                 # the sky top stays as it is (lightning, storm)
storm = np.stack([lum * .80, lum * .90, lum * 1.04], -1) * .92
storm = storm * np.array([.92, .98, 1.06], np.float32)
out = im * (1 - w[..., None]) + storm * w[..., None]

# 2) quieter marble at the edges
if kind == "desk":
    edge = np.clip((np.abs(xn - .5) - .22) / .2, 0, 1)
else:
    edge = np.clip((np.abs(xn - .5) - .08) / .3, 0, 1) * np.clip((.42 - yn) / .25, 0, 1) + np.clip((yn - .55) / .3, 0, 1) * .6
bright = np.clip((lum - .55) / .35, 0, 1)
k = 1 - .42 * edge * bright - .12 * edge
out *= k[..., None]

# 3) more storm from the top + vignette
top = 1 - .22 * np.clip((.45 - yn) / .45, 0, 1)
vig = 1 - .28 * np.clip(((xn - .5) ** 2 * 1.6 + (yn - .5) ** 2 * 1.2) * 2.2, 0, 1)
out *= (top * vig)[..., None]
# a cooler, slightly more contrasted grade overall
out = np.clip((out - .5) * 1.06 + .5, 0, 1) * np.array([.96, .99, 1.03], np.float32)
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst, quality=90)
print(dst, round(float(w.mean()), 3))
