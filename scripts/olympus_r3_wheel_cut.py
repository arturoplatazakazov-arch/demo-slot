"""Round 3, wheel v2 (client 2026-12-16 "more fitting and beautiful"): generated in ChatGPT (w1 = with the pointer,
w2 = same wheel without it), cut into the wheel layers on ONE square canvas centred on the axis:
disc (sectors, spins) / rim (frame, static) / hub (static) / pointer (static, from w1 - w2).
    olympus_r3_wheel_cut.py W1.webp W2.webp OUT_DIR [W3.webp]
W3 (optional, client 2026-12-16): the same wheel without the lightning arcs and with a gem instead of the bolt on
the hub - it gives disc / rim / hub; its axis is fitted again (hub circle), the pointer keeps W1's axis."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage
w1 = np.array(Image.open(sys.argv[1]).convert('RGBA')).astype(np.float32)
w2 = np.array(Image.open(sys.argv[2]).convert('RGBA')).astype(np.float32)
OUT = sys.argv[3]
w3 = np.array(Image.open(sys.argv[4]).convert('RGBA')).astype(np.float32) if len(sys.argv) > 4 else w2
CX, CY = 623.0, 646.5            # W1/W2 axis = fitted hub / rim-inner circle
import colorsys, math
def fit_axis(img, cx, cy):
    def gold(p):
        h, s_, v = colorsys.rgb_to_hsv(*(p[:3] / 255)); return .06 < h < .17 and s_ > .3
    pts = []
    for ang in [k * 45 + d for k in range(8) for d in (-14, 14)]:
        A = math.radians(ang)
        rr = [r for r in range(300, 90, -1) if gold(img[int(cy - r * math.cos(A)), int(cx + r * math.sin(A))])]
        pts.append((cx + rr[0] * math.sin(A), cy - rr[0] * math.cos(A)))
    P = np.array(pts); s_ = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)[0]
    return float(s_[0]), float(s_[1])
CX3, CY3 = fit_axis(w3, CX, CY) if len(sys.argv) > 4 else (CX, CY)
print('w3 axis', round(CX3, 1), round(CY3, 1))
R_RIM, R_DISC, R_HUB = 436, 448, 138
H, W = w2.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - CX, yy - CY)
def soft(r0, inside=True, f=2.0):
    t = np.clip((r0 - rr) / f + .5, 0, 1) if inside else np.clip((rr - r0) / f + .5, 0, 1)
    return t
def layer(src, m):
    o = src.copy(); o[..., 3] = src[..., 3] * m; return o
# pointer = what w1 has and w2 does not, at the top
d = np.abs(w1[..., :3] - w2[..., :3]).max(-1) > 34
box = (np.abs(xx - CX) < 175) & (yy < CY - 300)
# never the sector under the tip: drop saturated red/violet/green/blue (the pointer is gold, its outline dark)
r_, g_, b_ = w1[..., 0], w1[..., 1], w1[..., 2]
mx_ = np.maximum(np.maximum(r_, g_), b_); mn_ = np.minimum(np.minimum(r_, g_), b_); sat_ = (mx_ - mn_) / np.maximum(mx_, 1)
goldish = (r_ >= g_) & (g_ >= b_ * .9) & (g_ > r_ * .45)
sector = (sat_ > .45) & ~goldish & (mx_ > 60)
pm = ndimage.binary_closing(d & box & ~sector, iterations=3); pm = ndimage.binary_fill_holes(pm) & ~sector
lab, n = ndimage.label(pm); sizes = ndimage.sum(pm, lab, range(1, n + 1))
pm = lab == (int(np.argmax(sizes)) + 1)
pm = ndimage.binary_dilation(pm, iterations=2)
pmf = ndimage.gaussian_filter(pm.astype(np.float32), 1.0)
# the wings' far ends are w1's own rim band: fade them out into the (identical-looking) rim under them
pmf *= np.clip((168 - np.abs(xx - CX)) / 34, 0, 1)
rr_w1 = rr
rr = np.hypot(xx - CX3, yy - CY3)
layers = {
    'disc': (layer(w3, soft(R_DISC)), CX3, CY3),
    'rim': (layer(w3, soft(R_RIM, inside=False)), CX3, CY3),
    'hub': (layer(w3, soft(R_HUB)), CX3, CY3),
    'pointer': (layer(w1, pmf), CX, CY),
}
# one square canvas centred on the axis, big enough for the rim's outer arcs
al = w3[..., 3] > 8; half = int(np.ceil(max(rr[al].max(), rr_w1[pm].max()))) + 4
for k, (v, cx, cy) in layers.items():
    img = Image.fromarray(np.clip(v, 0, 255).astype(np.uint8))
    can = Image.new('RGBA', (2 * half, 2 * half), (0, 0, 0, 0))
    can.paste(img, (int(round(half - cx)), int(round(half - cy))))
    can.save(f'{OUT}/wheel_{k}.webp', quality=92, method=6)
print('canvas', 2 * half, 'disc r', R_DISC / half, 'hub r', R_HUB / half, 'rim in', R_RIM / half)
