"""Round 3 low symbols = Greek capitals drawn from a font (no generated lettering): muted fills so the lows never
compete with the saturated highs, gold outline, one top highlight, soft shadow. 320x320 like the other symbols.
    olympus_r3_letters.py OUT_DIR"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
FONT = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
S = 320
# code -> (glyph, top colour, bottom colour)   muted: they must not read like the highs' red / violet / blue / green
LOWS = {"citrine": ("Α", (226, 196, 120), (170, 128, 52)),     # sand-ochre
        "emerald": ("Β", (170, 196, 168), (98, 132, 104)),      # sage
        "ruby": ("Γ", (222, 170, 178), (160, 98, 112)),         # dusty rose
        "amethyst": ("Δ", (236, 238, 242), (170, 178, 190)),    # pearl
        "sapphire": ("Ω", (170, 192, 214), (98, 124, 156))}     # slate blue


def glyph_mask(ch, size):
    f = ImageFont.truetype(FONT, size)
    m = Image.new("L", (S * 2, S * 2)); d = ImageDraw.Draw(m)
    d.text((S, S), ch, font=f, fill=255, anchor="mm")
    bb = m.getbbox(); m = m.crop(bb)
    k = min(S * 0.74 / m.size[0], S * 0.74 / m.size[1])
    m = m.resize((round(m.size[0] * k), round(m.size[1] * k)), Image.LANCZOS)
    c = Image.new("L", (S, S)); c.paste(m, ((S - m.size[0]) // 2, (S - m.size[1]) // 2))
    return c


def vgrad(top, bot):
    g = Image.new("RGB", (1, S))
    for y in range(S):
        t = y / (S - 1); g.putpixel((0, y), tuple(round(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return g.resize((S, S))


for code, (ch, top, bot) in LOWS.items():
    m = glyph_mask(ch, 420)
    grow = lambda mm, r: mm.filter(ImageFilter.MaxFilter(r))
    gold_m, dark_m = grow(m, 13), grow(m, 19)
    img = Image.new("RGBA", (S, S))
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0)); sh.putalpha(dark_m.filter(ImageFilter.GaussianBlur(6)).point(lambda v: v * .55))
    img.alpha_composite(sh, (0, 6))
    dark = Image.new("RGBA", (S, S), (52, 30, 4, 255)); dark.putalpha(dark_m); img.alpha_composite(dark)
    gold = vgrad((255, 232, 150), (176, 120, 30)).convert("RGBA"); gold.putalpha(gold_m); img.alpha_composite(gold)
    face = vgrad(top, bot).convert("RGBA"); face.putalpha(m); img.alpha_composite(face)
    # one light source from the top: a soft highlight on the upper part of the face
    hl = Image.new("L", (S, S)); ImageDraw.Draw(hl).ellipse((-S * .2, -S * .55, S * 1.2, S * .48), fill=110)
    hl = ImageChops.multiply(hl.filter(ImageFilter.GaussianBlur(18)), m)
    white = Image.new("RGBA", (S, S), (255, 255, 255, 255)); white.putalpha(hl); img.alpha_composite(white)
    img.save(OUT / f"{code}.webp", "WEBP", quality=92, method=6)
    print(code, ch)
