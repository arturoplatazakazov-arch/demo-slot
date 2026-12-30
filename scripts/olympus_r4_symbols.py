"""Round 4 symbols: separate the colour pairs the client flagged by re-tinting the letter bodies (gold rims untouched).
Sources: front/img/olympus-thunder/r3/symbols_gem/ -> front/img/olympus-thunder/r4/symbols/
  emerald (Beta, green like the wreath)  -> turquoise
  ruby    (Sigma, pink like the lyre)    -> coral orange
Usage: python olympus_r4_symbols.py [beta_hue sigma_hue]   (hues in degrees)"""
import sys, pathlib, numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[1] / 'front/img/olympus-thunder'
SRC, OUT = ROOT / 'r3/symbols_gem', ROOT / 'r4/symbols'
OUT.mkdir(parents=True, exist_ok=True)

def rgb2hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1); d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rr = m & (mx == r); gg = m & (mx == g) & ~rr; bb = m & ~rr & ~gg
    h[rr] = ((g - b)[rr] / d[rr]) % 6; h[gg] = (b - r)[gg] / d[gg] + 2; h[bb] = (r - g)[bb] / d[bb] + 4
    return h * 60, np.where(mx > 0, d / np.maximum(mx, 1e-6), 0), mx

def hsv2rgb(h, s, v):
    c = v * s; hp = (h / 60) % 6; x = c * (1 - np.abs(hp % 2 - 1)); z = np.zeros_like(h)
    seg = [(c, x, z), (x, c, z), (z, c, x), (z, x, c), (x, z, c), (c, z, x)]
    out = np.zeros(h.shape + (3,))
    for i, (a, b, cc) in enumerate(seg):
        k = (hp >= i) & (hp < i + 1); out[k] = np.stack([a, b, cc], -1)[k]
    return out + (v - c)[..., None]

def retint(name, lo, hi, target, sat=1.0, val=1.0):
    im = Image.open(SRC / f'{name}.webp').convert('RGBA'); a = np.asarray(im).astype(float) / 255
    h, s, v = rgb2hsv(a[..., :3])
    centre = (lo + hi) / 2; half = (hi - lo) / 2
    dist = np.abs(((h - centre) + 180) % 360 - 180)
    w = np.clip((half + 12 - dist) / 12, 0, 1) * np.clip((s - .12) / .1, 0, 1)   # soft band, skip greys
    nh = (h + (target - centre)) % 360
    rgb = hsv2rgb(nh, np.clip(s * sat, 0, 1), np.clip(v * val, 0, 1))
    a[..., :3] = a[..., :3] * (1 - w[..., None]) + rgb * w[..., None]
    Image.fromarray((a * 255 + .5).astype(np.uint8)).save(OUT / f'{name}.webp', quality=95, method=6)

bh = float(sys.argv[1]) if len(sys.argv) > 1 else 178
sh = float(sys.argv[2]) if len(sys.argv) > 2 else 18
retint('emerald', 95, 165, bh, sat=1.0, val=1.02)
retint('ruby', 300, 360, sh, sat=1.0, val=1.05)
print('ok', bh, sh)
