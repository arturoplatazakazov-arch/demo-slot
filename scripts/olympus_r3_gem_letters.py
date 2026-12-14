"""Round 3 lows, client pass 2026-12-14: gem-coloured Greek capitals like 2.2 but with far less detail — a smooth
face and ONE chiselled bevel lit from the top-left (a few big planes instead of many small facets), gold rim.
Γ is replaced by Σ (all lows share one cap height). Drawn from a font, no generation.   olympus_r3_gem_letters.py OUT_DIR"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
FONT = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
S = 320
# code -> (glyph, light, mid, dark)
LOWS = {"citrine": ("Α", (255, 226, 120), (240, 168, 24), (150, 84, 0)),
        "emerald": ("Β", (150, 240, 150), (34, 160, 60), (8, 76, 30)),
        "ruby": ("Σ", (255, 150, 190), (214, 36, 100), (110, 6, 46)),
        "amethyst": ("Δ", (255, 255, 255), (206, 214, 228), (120, 132, 156)),
        "sapphire": ("Ω", (150, 210, 255), (30, 110, 220), (8, 40, 120))}
LIGHT = np.array([-.55, -.83])          # from the top-left


def glyph_mask(ch):
    f = ImageFont.truetype(FONT, 420)
    m = Image.new("L", (S * 2, S * 2)); ImageDraw.Draw(m).text((S, S), ch, font=f, fill=255, anchor="mm")
    m = m.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.5))   # chunkier, like the 2.2 letters
    m = m.crop(m.getbbox())
    k = min(S * .9 / m.size[0], S * .66 / m.size[1])
    m = m.resize((round(m.size[0] * k), round(m.size[1] * k)), Image.LANCZOS)
    c = Image.new("L", (S, S)); c.paste(m, ((S - m.size[0]) // 2, (S - m.size[1]) // 2))
    return c


def ramp(t, cols):
    t = np.clip(t, 0, 1)[..., None]
    a, b, c = (np.array(x, np.float32) for x in cols)
    return np.where(t < .5, c + (b - c) * (t / .5), b + (a - b) * ((t - .5) / .5))


for code, (ch, lt, md, dk) in LOWS.items():
    mi = glyph_mask(ch); m = np.asarray(mi, np.float32) / 255
    inside = m > .5
    dist = ndimage.distance_transform_edt(inside)
    BEV = 15.0
    # bevel normals from the smoothed distance field, quantised into 3 tones -> a few big planes, not many facets
    sm = ndimage.gaussian_filter(np.minimum(dist, BEV), 1.2)
    gy, gx = np.gradient(sm); n = np.hypot(gx, gy) + 1e-6
    lam = (gx / n * -LIGHT[0] + gy / n * -LIGHT[1])          # +1 = faces the light
    tone = np.round((lam * .5 + .5) * 4) / 4
    bevel = ramp(.15 + tone * .85, (lt, md, dk))
    yy = np.linspace(0, 1, S)[:, None] * np.ones((1, S))
    face = ramp(.82 - yy * .5, (lt, md, dk))                   # smooth face, lighter on top
    col = np.where((dist < BEV)[..., None], bevel, face)
    # one soft highlight on the upper face
    hl = ndimage.gaussian_filter(((yy < .42) & (dist > BEV + 2)).astype(np.float32), 8) * .35
    col = col + (255 - col) * hl[..., None]
    rgba = np.dstack([np.clip(col, 0, 255), m * 255]).astype(np.uint8)
    face_im = Image.fromarray(rgba)

    grow = lambda r: mi.filter(ImageFilter.MaxFilter(r))
    gold_m, dark_m = grow(11), grow(17)
    img = Image.new("RGBA", (S, S))
    sh = Image.new("RGBA", (S, S)); sh.putalpha(dark_m.filter(ImageFilter.GaussianBlur(6)).point(lambda v: v * .55)); img.alpha_composite(sh, (0, 6))
    d = Image.new("RGBA", (S, S), (52, 30, 4, 255)); d.putalpha(dark_m); img.alpha_composite(d)
    gy2 = np.linspace(0, 1, S)[:, None] * np.ones((1, S))
    gold = ramp(1 - gy2, ((255, 240, 170), (232, 176, 60), (140, 88, 14))).astype(np.uint8)
    g = Image.fromarray(gold).convert("RGBA"); g.putalpha(gold_m); img.alpha_composite(g)
    img.alpha_composite(face_im)
    img.save(OUT / f"{code}.webp", "WEBP", quality=92, method=6)
    print(code, ch)
