"""Round 3: the FS hall braziers burn with a blue electric flame (client: "no fire, only lightning"). No regeneration:
inside hand-placed boxes over each bowl, the bright orange/yellow flame pixels are recoloured by luminance onto an
electric ramp (deep blue -> cyan -> white); weight = how flame-like the pixel is, feathered.
    olympus_r3_blue_flames.py SRC DST desk|mob"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage
src, dst, kind = sys.argv[1], sys.argv[2], sys.argv[3]
# boxes as fractions of the image (x0, y0, x1, y1), read off the 2.2 hall
BOX = {"desk": [(55, 290, 142, 400), (362, 336, 408, 386), (430, 346, 470, 389), (680, 346, 721, 389), (767, 326, 818, 380), (856, 314, 916, 408)],
       "mob": [(2, 380, 44, 430), (258, 380, 302, 430), (164, 190, 186, 218), (216, 186, 239, 216), (268, 178, 292, 214)]}
REF = {"desk": (960, 540), "mob": (304, 540)}
im = np.array(Image.open(src).convert("RGB")).astype(np.float32) / 255
H, W = im.shape[:2]; rw, rh = REF[kind]
mx, mn = im.max(2), im.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
r, g, b = im[..., 0], im[..., 1], im[..., 2]
lum = im @ np.array([.299, .587, .114])
warm = (r >= g) & (g >= b * 0.9)
flame = warm & (lum > .55) & ((sat > .35) | (lum > .9))
region = np.zeros((H, W), bool)
for x0, y0, x1, y1 in BOX[kind]:
    region[int(y0 / rh * H):int(y1 / rh * H), int(x0 / rw * W):int(x1 / rw * W)] = True
wgt = ndimage.gaussian_filter((flame & region).astype(np.float32), 1.5)
wgt *= ndimage.gaussian_filter(region.astype(np.float32), 6)
L = np.clip((lum - .45) / .55, 0, 1)
stops = np.array([[0, .05, .18, .55], [.45, .10, .55, 1.0], [.75, .45, .88, 1.0], [1, .92, .99, 1.0]], np.float32)
blue = np.stack([np.interp(L, stops[:, 0], stops[:, k]) for k in (1, 2, 3)], -1)
out = im * (1 - wgt[..., None]) + blue * wgt[..., None]
Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8)).save(dst, quality=88)
print(dst, round(float(wgt.sum())))
