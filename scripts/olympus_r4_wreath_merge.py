"""Round 4 wreath: the empty marble centre gets the ChatGPT repaint (gold Zeus coin) - only inside the marble area of
the original, every leaf / ring / gem pixel stays the r3 original.  python olympus_r4_wreath_merge.py ORIG GPT OUT"""
import sys, numpy as np
from PIL import Image, ImageFilter
orig = Image.open(sys.argv[1]).convert('RGBA'); W = orig.width
gpt = Image.open(sys.argv[2]).convert('RGB')
o = np.asarray(orig).astype(float) / 255
# marble = bright, unsaturated, opaque, near the centre
mx, mn = o[..., :3].max(-1), o[..., :3].min(-1); sat = (mx - mn) / np.maximum(mx, 1e-6)
yy, xx = np.mgrid[:W, :W]; r = np.hypot(xx - W / 2, yy - W / 2) / W
h = np.zeros_like(mx); d = mx - mn; k = d > 1e-6; R, G, B = o[..., 0], o[..., 1], o[..., 2]
h[k & (mx == R)] = (((G - B) / np.maximum(d, 1e-6)) % 6)[k & (mx == R)]; h[k & (mx == G)] = ((B - R) / np.maximum(d, 1e-6) + 2)[k & (mx == G)]
h *= 60
keep = ((h > 70) & (h < 175) & (sat > .28)) | (sat > .45)        # leaves + gold stems / berries / bow
marble = ~keep & (o[..., 3] > .95) & (r < .385)
m = Image.fromarray((marble * 255).astype(np.uint8))
m = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))       # close specks (marble veins)
m = m.filter(ImageFilter.GaussianBlur(.7))
# register the repaint on the non-marble structure (ring + leaves)
best = None
for s in np.arange(.94, 1.065, .01):
    sz = round(W * s); g = np.asarray(gpt.resize((sz, sz), Image.LANCZOS)).astype(float) / 255
    for dx in range(-8, 9, 2):
        for dy in range(-8, 9, 2):
            x0, y0 = (sz - W) // 2 + dx, (sz - W) // 2 + dy
            if x0 < 0 or y0 < 0 or x0 + W > sz or y0 + W > sz: continue
            c = g[y0:y0 + W, x0:x0 + W]; k = (~marble) & (o[..., 3] > .95) & (r < .47)
            e = np.mean(np.abs(c[k] - o[..., :3][k]))
            if best is None or e < best[0]: best = (e, s, dx, dy, c)
e, s, dx, dy, c = best; print(f'fit err {e:.3f} scale {s:.2f} dx {dx} dy {dy}')
a = np.asarray(m).astype(float)[..., None] / 255
out = o.copy(); out[..., :3] = o[..., :3] * (1 - a) + c * a
Image.fromarray((out * 255 + .5).astype(np.uint8)).save(sys.argv[3], quality=95, method=6)
