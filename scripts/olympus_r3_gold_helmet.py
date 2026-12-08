"""Round 3: the helmet becomes the richest high (client: golden like 2.1). No regeneration: the steel of the 2.2 helmet
is recoloured to gold in code (low-saturation pixels inside the helmet's area keep their luminance, mapped onto a
gold ramp); the red crest, ruby backing, gold bezel and the diamonds stay as they are.
    olympus_r3_gold_helmet.py SRC.webp DST.webp"""
import sys
import numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
a = np.array(Image.open(src).convert("RGBA")).astype(np.float32)
rgb = a[..., :3] / 255; mx, mn = rgb.max(2), rgb.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
lum = rgb @ np.array([.299, .587, .114])
h, w = lum.shape
yy, xx = np.mgrid[0:h, 0:w]
area = (xx > w * .22) & (xx < w * .80) & (yy > h * .20) & (yy < h * .86)        # the helmet itself, not the bezel ring
red = (rgb[..., 0] > rgb[..., 1] * 1.45) & (rgb[..., 0] > rgb[..., 2] * 1.3)
steel = area & (sat < .42) & ~red & (a[..., 3] > 40) & ~((lum > .9) & (sat < .06) & ((xx < w * .3) | (xx > w * .7)))
# gold ramp by luminance: deep bronze -> gold -> pale highlight
stops = np.array([[0, 40, 22, 4], [.25, 120, 72, 14], [.5, 208, 150, 40], [.72, 246, 204, 92], [1, 255, 246, 200]], np.float32)
L = np.clip(lum * 1.08, 0, 1)
gold = np.stack([np.interp(L, stops[:, 0], stops[:, k]) for k in (1, 2, 3)], -1)
soft = steel.astype(np.float32)
from scipy import ndimage
soft = ndimage.gaussian_filter(soft, 1.2)[..., None]
a[..., :3] = a[..., :3] * (1 - soft) + gold * soft
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(dst, "WEBP", quality=92, method=6)
print("recoloured", int(steel.sum()), "px")
