"""UNIQristmas — 5 Spine win-animation variants per element, for the client to choose from
(front/uniqorn-christmas-anims.html). Spine 4.1 JSON written from code, one skeleton per
element, clips win_1..win_5.

    <venv with pillow+numpy+opencv>/bin/python -I scripts/uniqorn_christmas_symbol_anims.py [code ...]

Reads the parts cut by scripts/uniqorn_christmas_parts.py (img/uniqorn-christmas/src/parts,
all in the symbol-tile frame: 320x320 px = 160 PSB px around the cell centre) and writes
img/uniqorn-christmas/spine/sym/<code>/{animation.json,animation.atlas,<code>.png}.

Brief (from the product):
  * every element except the scatter and the multipliers ends by EXPLODING (the avalanche
    clears it) — no loop clips;
  * hierarchy: low pays simple, high pays richer, specials (wild, rocket, scatter) richest;
  * low pays (baubles): grow, crack, crumble;
  * high pays: grow 15% with a glow in the tile's colour spreading from inside out, then
      candy — the bow unties, the canes orbit each other (a circle seen from above: the
               near cane bigger and in front, the far one smaller behind);
      whiskey — a glass slides in from off screen, the cap pops, the bottle pours, boom;
      cookie — bitten away bite by bite until gone, boom;
  * wild — the rope unties and presents peek out of the sack;
  * rocket — shakes a little, the spark runs down the fuse, a soft pulse, boom;
  * scatter — free choice, the most expensive; multipliers — no explosion.

Every clip starts on the setup pose (= the still symbol). Units: tile px (2 per PSB px),
y up, origin at the cell centre. Transform-only bones, sampled at 30 fps and thinned.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "front/img/uniqorn-christmas"
PARTS = GAME / "src/parts"
OUT = GAME / "spine/sym"
FPS = 30
OWN_BONE = {"shine", "uni_shine", "splash"}
TAU = math.pi * 2
G = -1500.0  # gravity, tile px / s^2 (y up)
T = 320      # tile size in px; tile centre = (160, 160)

# ---- the export per the brief (2026-12-02) ---------------------------------------------------
# Every builder still draws its 5 variants; only the client's pick (uniqorn-christmas-anims.html,
# 2026-11-28) is kept, as 'win', re-timed (the motion itself unchanged, only time remapped):
#   regular symbols + WILD: 2.2 s in all, the burst at the same moment WIN_BURST in every one
#       (the run-up before the burst and the explosion after it are each stretched linearly);
#   SCATTER: 1.7 s; multipliers: 1.1 s (then the token flies to the counter); the rocket as is.
# code -> (picked variant, burst time inside it in s or None, new length in s or None = as is)
WIN_LEN, WIN_BURST = 2.2, 1.3
PICK = {
    "lp_red": (5, .8, WIN_LEN), "lp_yellow": (4, .84, WIN_LEN), "lp_green": (3, .72, WIN_LEN), "lp_blue": (2, .66, WIN_LEN),
    "hp_candy": (4, 2.15, WIN_LEN), "hp_whiskey": (5, 2.6, WIN_LEN), "hp_cookie": (4, 2.0, WIN_LEN),
    "wild": (4, 2.4, WIN_LEN), "bomb": (5, 1.7, None), "scatter": (5, None, 1.7),
    **{f"x{n}": (5, None, 1.1) for n in (2, 3, 5, 7, 9)},
}
ALL_VARIANTS = False   # True: the old 5-clip skeletons for the picker page


# ------------------------------------------------------------------ images ----
def load(name):
    return np.array(Image.open(PARTS / f"{name}.png").convert("RGBA")).astype(np.float32)


def to_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def over(a, b):
    """b over a (straight alpha float arrays of the same size)."""
    aa, ba = a[..., 3:4] / 255, b[..., 3:4] / 255
    oa = ba + aa * (1 - ba)
    rgb = (b[..., :3] * ba + a[..., :3] * aa * (1 - ba)) / np.maximum(oa, 1e-6)
    return np.concatenate([rgb, oa * 255], axis=2)


def bbox(a, thr=3):
    ys, xs = np.nonzero(a[..., 3] > thr)
    if len(xs) == 0:
        return 0, 0, 1, 1
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def soft(n=128, power=2.2):
    yy, xx = np.mgrid[0:n, 0:n] - n / 2 + .5
    r = np.clip(np.hypot(xx, yy) / (n / 2), 0, 1)
    out = np.full((n, n, 4), 255, np.float32)
    out[..., 3] = (1 - r) ** power * 255
    return out


def spark_tex(n=64):
    yy, xx = np.mgrid[0:n, 0:n] - n / 2 + .5
    r = np.hypot(xx, yy) / (n / 2)
    core = np.exp(-(r / .18) ** 2)
    cross = np.exp(-(np.abs(xx) / 1.6) ** 2) * np.clip(1 - np.abs(yy) / (n / 2), 0, 1) ** 2
    cross += np.exp(-(np.abs(yy) / 1.6) ** 2) * np.clip(1 - np.abs(xx) / (n / 2), 0, 1) ** 2
    out = np.full((n, n, 4), 255, np.float32)
    out[..., 3] = np.clip(core + .7 * cross + .25 * np.exp(-(r / .5) ** 2), 0, 1) * 255
    return out


def star_tex(n=128):
    yy, xx = np.mgrid[0:n, 0:n] - n / 2 + .5
    a = np.arctan2(yy, xx)
    r = np.hypot(xx, yy) / (n / 2)
    lim = .18 + .82 * np.abs(np.cos(2 * a)) ** 18
    out = np.full((n, n, 4), 255, np.float32)
    out[..., 3] = np.clip((lim - r) / .08, 0, 1) * 255
    out[..., 3] = np.maximum(out[..., 3], np.exp(-(r / .22) ** 2) * 255)
    return out


def ring_tex(n=256, w=.08):
    yy, xx = np.mgrid[0:n, 0:n] - n / 2 + .5
    r = np.hypot(xx, yy) / (n / 2)
    out = np.full((n, n, 4), 255, np.float32)
    out[..., 3] = np.exp(-((r - .88) / w) ** 2) * 255
    return out


def rays_tex(n=512, k=12):
    yy, xx = np.mgrid[0:n, 0:n] - n / 2 + .5
    r = np.hypot(xx, yy) / (n / 2)
    a = np.arctan2(yy, xx)
    wedge = (.5 + .5 * np.cos(a * k)) ** 5
    out = np.full((n, n, 4), 255, np.float32)
    out[..., 3] = wedge * np.clip(1 - r, 0, 1) ** 1.3 * np.clip(r * 3, 0, 1) * 255
    return out


def smoke_tex(n=128, seed=1):
    rng = np.random.default_rng(seed)
    base = soft(n, 1.4)[..., 3] / 255
    noise = rng.random((n // 8, n // 8)).astype(np.float32)
    noise = cv2.resize(noise, (n, n), interpolation=cv2.INTER_CUBIC)
    out = np.full((n, n, 4), 255, np.float32)
    out[..., 3] = np.clip(base * (.55 + .6 * noise), 0, 1) * 220
    return out


def shine_tex(w=60, h=420):
    x = np.linspace(-1, 1, w)
    out = np.full((h, w, 4), 255, np.float32)
    out[..., 3] = np.tile(np.exp(-(x / .4) ** 2)[None, :], (h, 1)) * 230
    return out


def confetti_tex(col, w=14, h=26):
    out = np.zeros((h, w, 4), np.float32)
    out[..., :3] = col
    out[..., 3] = 255
    out[:, :2, :3] *= .8
    return out


def glow_of(a, pad=40, blur=16, gain=1.8):
    al = np.pad(a[..., 3], pad)
    g = np.clip(cv2.GaussianBlur(al, (0, 0), blur) * gain, 0, 255)
    out = np.full(g.shape + (4,), 255, np.float32)
    out[..., 3] = g
    return out, pad


def white_of(a):
    out = a.copy()
    out[..., :3] = 255
    return out


def coin_tex():
    im = Image.open(GAME / "popups/coin_2.png").convert("RGBA")
    im.thumbnail((56, 56))
    return np.array(im).astype(np.float32)


# ------------------------------------------------------- generated part art ----
def voronoi(alpha_mask, n, seed, jitter=6.0, center=None):
    """label map (-1 outside) splitting the mask into n jagged pieces."""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(alpha_mask)
    idx = rng.choice(len(xs), size=n, replace=False)
    seeds = np.stack([xs[idx], ys[idx]], 1).astype(np.float32)
    if center is not None:
        seeds[0] = center
    yy, xx = np.mgrid[0:T, 0:T].astype(np.float32)
    nz = cv2.resize(rng.random((T // 16, T // 16)).astype(np.float32), (T, T), interpolation=cv2.INTER_CUBIC)
    d = np.stack([np.hypot(xx - sx, yy - sy) + jitter * np.sin(xx * .21 + i) * nz + jitter * np.cos(yy * .17 + 2 * i) * nz
                  for i, (sx, sy) in enumerate(seeds)])
    lab = d.argmin(0)
    lab[~alpha_mask] = -1
    return lab, seeds


def shards_of(img, n, seed, center=None):
    m = img[..., 3] > 20
    lab, seeds = voronoi(m, n, seed, center=center)
    pieces = []
    for i in range(n):
        piece = img.copy()
        piece[..., 3] *= (lab == i)
        if (piece[..., 3] > 20).sum() < 30:
            continue
        x0, y0, x1, y1 = bbox(piece)
        pieces.append((piece, ((x0 + x1) / 2, (y0 + y1) / 2)))
    return pieces, lab


def crack_stages(img, lab, impact, n_stages=3, seed=0):
    """dark crack lines along the shard borders, revealed outward from the impact point."""
    edge = np.zeros(lab.shape, bool)
    edge[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    edge[1:, :] |= lab[1:, :] != lab[:-1, :]
    inside = cv2.erode((img[..., 3] > 200).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    edge &= inside
    yy, xx = np.mgrid[0:T, 0:T]
    dist = np.hypot(xx - impact[0], yy - impact[1])
    dmax = dist[edge].max() if edge.any() else 1
    base = img[..., :3].mean(axis=2, keepdims=True)
    out = []
    for k in range(1, n_stages + 1):
        e = (edge & (dist <= dmax * k / n_stages)).astype(np.uint8)
        thick = cv2.dilate(e, np.ones((3, 3), np.uint8))
        lite = np.roll(thick, -2, axis=0) & ~thick.astype(bool)
        a = np.zeros((T, T, 4), np.float32)
        dark = np.clip(img[..., :3] * .22, 0, 255)
        a[..., :3] = dark
        a[..., 3] = thick * 235
        hl = np.zeros_like(a)
        hl[..., :3] = 255
        hl[..., 3] = lite * 150 * (img[..., 3] > 200)
        out.append(over(a, hl))
    return out


def split_rocket(img):
    """the rocket with the painted fuse sparkle removed (our own spark replaces it)."""
    a = img.copy()
    yy, xx = np.mgrid[0:T, 0:T]
    near = np.hypot(xx - 247, yy - 196) < 46
    rgb = a[..., :3]
    lum = rgb.mean(axis=2)
    sat = (rgb.max(axis=2) - rgb.min(axis=2)) / np.maximum(rgb.max(axis=2), 1)
    spark = near & ((a[..., 3] < 235) | ((lum > 205) & (sat < .5))) & ((xx > 226) | (yy < 186))
    a[..., 3][spark] = 0
    # remove orphan specks left of the rays
    m = (a[..., 3] > 10).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    main = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    a[..., 3][(lab != main) & near] = 0
    return a


def split_rope(bag):
    """the sack's gold rope as its own layer (left / right halves) + the sack without it."""
    rgb = bag[..., :3]
    yy, xx = np.mgrid[0:T, 0:T]
    gold = (rgb[..., 0] > 150) & (rgb[..., 1] > 105) & (rgb[..., 2] < 120) & (rgb[..., 1] > rgb[..., 2] + 40)
    band = (yy > 68) & (yy < 150) & (bag[..., 3] > 100)
    rope = cv2.morphologyEx((gold & band).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    rope = cv2.dilate(rope, np.ones((3, 3), np.uint8)).astype(bool)
    rope_img = bag.copy()
    rope_img[..., 3] *= rope
    clean = bag.copy()
    rgb8 = np.clip(bag[..., :3], 0, 255).astype(np.uint8)
    fill = cv2.inpaint(np.ascontiguousarray(rgb8[..., ::-1]), rope.astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA)[..., ::-1]
    clean[..., :3] = np.where(rope[..., None], fill.astype(np.float32) * .82, bag[..., :3])  # the open neck reads a bit darker
    left, right = rope_img.copy(), rope_img.copy()
    left[..., 3] *= xx < 171
    right[..., 3] *= xx >= 171
    return clean, left, right


def split_bow(bow):
    xx = np.mgrid[0:T, 0:T][1]
    l, k, r = bow.copy(), bow.copy(), bow.copy()
    l[..., 3] *= np.clip((146 - xx) / 3 + .5, 0, 1)
    r[..., 3] *= np.clip((xx - 171) / 3 + .5, 0, 1)
    k[..., 3] *= np.clip(1 - np.maximum(146 - xx, xx - 171) / 3 - .5 + 1, 0, 1) * ((xx > 141) & (xx < 176))
    return l, k, r


def split_cap(bottle):
    yy = np.mgrid[0:T, 0:T][0]
    cap, body = bottle.copy(), bottle.copy()
    cap[..., 3] *= yy < 80
    body[..., 3] *= yy >= 80
    # the open neck: a dark mouth on top of the cut
    mouth = np.zeros((T, T, 4), np.float32)
    im = Image.new("RGBA", (T * 4, T * 4))
    d = ImageDraw.Draw(im)
    d.ellipse([157 * 4, 76 * 4, 193 * 4, 86 * 4], fill=(60, 22, 10, 255), outline=(230, 190, 170, 255), width=6)
    mouth = np.array(im.resize((T, T), Image.LANCZOS)).astype(np.float32)
    return cap, over(body, mouth)


def draw_glass():
    """a rocks glass drawn in the slot's style: back wall, whiskey body, front highlights."""
    S4 = 4
    W, H = 104, 112
    cx, cy = 160, 160

    def poly(img, pts, fill):
        ImageDraw.Draw(img).polygon([(x * S4, y * S4) for x, y in pts], fill=fill)

    top, bot = cy - H / 2, cy + H / 2
    lt, rt = cx - W / 2, cx + W / 2
    lb, rb = cx - W / 2 + 8, cx + W / 2 - 8
    back = Image.new("RGBA", (T * S4, T * S4))
    poly(back, [(lt, top), (rt, top), (rb, bot), (lb, bot)], (225, 235, 255, 70))
    dd = ImageDraw.Draw(back)
    dd.ellipse([lt * S4, (top - 9) * S4, rt * S4, (top + 9) * S4], outline=(240, 245, 255, 160), width=2 * S4)
    front = Image.new("RGBA", (T * S4, T * S4))
    df = ImageDraw.Draw(front)
    # thick base
    poly(front, [(lb + 1, bot - 20), (rb - 1, bot - 20), (rb, bot), (lb, bot)], (235, 240, 255, 120))
    df.ellipse([lb * S4, (bot - 6) * S4, rb * S4, (bot + 6) * S4], fill=(240, 245, 255, 150))
    # side walls and rim
    df.line([(lt * S4, top * S4), (lb * S4, bot * S4)], fill=(255, 255, 255, 230), width=4 * S4)
    df.line([(rt * S4, top * S4), (rb * S4, bot * S4)], fill=(255, 255, 255, 200), width=3 * S4)
    df.arc([lt * S4, (top - 9) * S4, rt * S4, (top + 9) * S4], 0, 180, fill=(255, 255, 255, 235), width=3 * S4)
    # vertical glints
    df.line([((lt + 16) * S4, (top + 14) * S4), ((lb + 14) * S4, (bot - 26) * S4)], fill=(255, 255, 255, 150), width=5 * S4)
    df.line([((rt - 20) * S4, (top + 20) * S4), ((rb - 18) * S4, (bot - 30) * S4)], fill=(255, 255, 255, 80), width=3 * S4)
    back = np.array(back.resize((T, T), Image.LANCZOS)).astype(np.float32)
    front = np.array(front.resize((T, T), Image.LANCZOS)).astype(np.float32)
    # whiskey body (scaled up from the glass bottom in the animation)
    liq = Image.new("RGBA", (T * S4, T * S4))
    lt2, rt2 = lt + 4, rt - 4
    ltop = top + 18
    poly(liq, [(lt2, ltop), (rt2, ltop), (rb - 3, bot - 20), (lb + 3, bot - 20)], (196, 104, 22, 235))
    dl = ImageDraw.Draw(liq)
    dl.ellipse([lt2 * S4, (ltop - 7) * S4, rt2 * S4, (ltop + 7) * S4], fill=(240, 160, 60, 245))
    liq = np.array(liq.resize((T, T), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.6))).astype(np.float32)
    return back, liq, front, (cx, bot - 20), (cx, top)


def stream_tex(w=14, h=200):
    x = np.linspace(-1, 1, w)
    out = np.zeros((h, w, 4), np.float32)
    out[..., 0], out[..., 1], out[..., 2] = 214, 120, 30
    prof = np.clip(1 - x ** 2, 0, 1) ** .5
    out[..., 3] = np.tile(prof[None, :], (h, 1)) * 235
    out[:, w // 2 - 2:w // 2, :3] = (255, 210, 140)
    return out


def gift_tex(body, ribbon, bow_img, w=86, h=74):
    S4 = 4
    im = Image.new("RGBA", (T * S4, T * S4))
    d = ImageDraw.Draw(im)
    cx, cy = 160, 175
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    dark = tuple(int(c * .7) for c in body)
    lite = tuple(min(255, int(c * 1.25 + 20)) for c in body)
    d.rectangle([x0 * S4, y0 * S4, x1 * S4, y1 * S4], fill=body + (255,))
    d.rectangle([x0 * S4, y0 * S4, x1 * S4, (y0 + 14) * S4], fill=lite + (255,))     # lid
    d.rectangle([(x1 - 12) * S4, y0 * S4, x1 * S4, y1 * S4], fill=dark + (255,))      # side shade
    d.rectangle([(cx - 8) * S4, y0 * S4, (cx + 8) * S4, y1 * S4], fill=ribbon + (255,))
    d.rectangle([x0 * S4, (y0 + 30) * S4, x1 * S4, (y0 + 42) * S4], fill=ribbon + (255,))
    d.line([(x0 * S4, (y0 + 14) * S4), (x1 * S4, (y0 + 14) * S4)], fill=dark + (255,), width=2 * S4)
    d.rectangle([x0 * S4, y0 * S4, x1 * S4, y1 * S4], outline=(60, 20, 10, 255), width=2 * S4)
    g = np.array(im.resize((T, T), Image.LANCZOS)).astype(np.float32)
    bow = np.zeros_like(g)
    bx0, by0, bx1, by1 = bbox(bow_img)
    piece = bow_img[by0:by1, bx0:bx1]
    sc = (w * .8) / piece.shape[1]
    piece = cv2.resize(piece, (round(piece.shape[1] * sc), round(piece.shape[0] * sc)), interpolation=cv2.INTER_AREA)
    ph, pw = piece.shape[:2]
    oy, ox = int(y0 - ph * .55), int(cx - pw / 2)
    bow[oy:oy + ph, ox:ox + pw] = piece
    return over(g, bow)


def hue(img, shift):
    rgb8 = np.clip(img[..., :3], 0, 255).astype(np.uint8)
    hsv = cv2.cvtColor(rgb8, cv2.COLOR_RGB2HSV)
    hsv[..., 0] = (hsv[..., 0].astype(int) + shift) % 180
    out = img.copy()
    out[..., :3] = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    return out


def bite_stages(cookie, n=5, seed=3):
    """the cookie with n cumulative scalloped bites taken out, the last one leaves nothing."""
    rng = np.random.default_rng(seed)
    m = cookie[..., 3] > 30
    ys, xs = np.nonzero(m)
    cx, cy = xs.mean(), ys.mean()
    yy, xx = np.mgrid[0:T, 0:T]
    cut = np.zeros(m.shape, bool)
    out, spots = [], []
    order = [(-.15, -1.0), (.85, -.55), (1.0, .35), (-.95, .2), (0, 0)]
    for k in range(n):
        ox, oy = order[k]
        bx, by = cx + ox * 78, cy + oy * 88
        r = 48 + 14 * k if k < n - 1 else 200
        bite = np.hypot(xx - bx, yy - by) < r
        for i in range(9):  # teeth marks along the bite's edge
            a = TAU * i / 9 + rng.random() * .3
            tx, ty = bx + r * math.cos(a), by + r * math.sin(a)
            bite |= np.hypot(xx - tx, yy - ty) < 9
        cut |= bite
        st = cookie.copy()
        keep = ~cut
        st[..., 3] *= keep
        # a darker crust along the fresh edge
        edge = keep & cv2.dilate(cut.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & m
        st[..., :3][edge] *= .72
        out.append(st)
        spots.append((bx, by))
    return out, spots


def crumb_texs(cookie):
    m = cookie[..., 3] > 240
    ys, xs = np.nonzero(m)
    res = []
    for i, (r, k) in enumerate(((9, 7), (7, 23), (11, 51))):
        x, y = xs[len(xs) * k // 60], ys[len(ys) * k // 60]
        c = cookie[y - r:y + r, x - r:x + r].copy()
        yy, xx = np.mgrid[0:2 * r, 0:2 * r] - r
        c[..., 3] *= np.clip(r - np.hypot(xx * 1.1, yy * (.8 + .2 * i)), 0, 1)
        res.append(c)
    return res


# ------------------------------------------------------------------ easing ----
def clamp(x, a=0.0, b=1.0):
    return min(b, max(a, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def out_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def in_cubic(x):
    x = clamp(x)
    return x ** 3


def out_back(x, s=2.0):
    x = clamp(x) - 1
    return 1 + x * x * ((s + 1) * x + s)


def bump(t, a, b):
    if t <= a or t >= b:
        return 0.0
    return math.sin(math.pi * (t - a) / (b - a))


def keyed(t, pts, fn=ease):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            k = fn((t - t0) / (t1 - t0))
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * k for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * k
    return pts[-1][1]


def noise(t, seed):
    return math.sin(t * 87.3 + seed * 12.9) * .55 + math.sin(t * 53.1 + seed * 3.7) * .45


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def tile_xy(p):
    return p[0] - 160, 160 - p[1]


# --------------------------------------------------------------------- rig ----
class Rig:
    """bones/slots/regions + clips sampled from per-frame functions."""

    def __init__(self, code):
        self.code = code
        self.regions = {}
        self.bones = [{"name": "root"}]
        self.world = {"root": (0.0, 0.0)}
        self.slots = []
        self.atts = {}
        self.setup = {}
        self.setup_att = {}
        self.anims = {}

    def region(self, name, img, crop=True):
        if crop:
            x0, y0, x1, y1 = bbox(img)
            x0, y0 = max(0, x0 - 2), max(0, y0 - 2)
            x1, y1 = min(img.shape[1], x1 + 2), min(img.shape[0], y1 + 2)
            self.regions[name] = img[y0:y1, x0:x1]
            return ((x0 + x1) / 2, (y0 + y1) / 2)
        self.regions[name] = img
        return (img.shape[1] / 2, img.shape[0] / 2)

    def bone(self, name, parent="root", at=(0.0, 0.0)):
        px, py = self.world[parent]
        self.bones.append({"name": name, "parent": parent, "x": round(at[0] - px, 2), "y": round(at[1] - py, 2)})
        self.world[name] = at

    def slot(self, name, bone, atts, setup=None, color=(1, 1, 1, 1), blend=None):
        """atts: {att_name: (region, centre_world_xy, scale)}"""
        s = {"name": name, "bone": bone, "color": hexc(*color)}
        if setup:
            s["attachment"] = setup
        if blend:
            s["blend"] = blend
        self.slots.append(s)
        bw = self.world[bone]
        self.atts[name] = {}
        for an, (reg, cw, sc) in atts.items():
            h, w = self.regions[reg].shape[:2]
            a = {"path": reg, "x": round(cw[0] - bw[0], 2), "y": round(cw[1] - bw[1], 2), "width": w, "height": h}
            if sc != 1:
                a["scaleX"] = a["scaleY"] = round(sc, 4)
            self.atts[name][an] = a
        self.setup[name] = s["color"]
        self.setup_att[name] = setup

    def part(self, name, img, bone, color=(1, 1, 1, 1), blend=None, visible=True):
        """a tile-frame image as a slot on `bone`, landing exactly where it is in the tile."""
        c = self.region(name, img)
        self.slot(name, bone, {name: (name, tile_xy(c), 1)}, name if visible else name, color if visible else (*color[:3], 0), blend)

    def clip_to(self, name, img, bone, end):
        """clip everything from here up to slot `end` to img's convex outline."""
        m = (img[..., 3] > 40).astype(np.uint8)
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hull = cv2.convexHull(np.vstack(cnts))
        eps = 2.0
        while True:
            ap = cv2.approxPolyDP(hull, eps, True)
            if len(ap) <= 20:
                break
            eps += 1.5
        bw = self.world[bone]
        verts = []
        for px, py in ap[:, 0, :][::-1]:
            x, y = tile_xy((float(px), float(py)))
            verts += [round(x - bw[0], 1), round(y - bw[1], 1)]
        self.slots.append({"name": name, "bone": bone, "attachment": name})
        self.atts[name] = {name: {"type": "clipping", "end": end, "vertexCount": len(verts) // 2, "vertices": verts}}
        self.setup[name] = "ffffffff"
        self.setup_att[name] = name

    def fx(self, name, bone, region, scale=1.0, blend="additive", color=(1, 1, 1, 0)):
        if name in OWN_BONE and name not in self.world:   # these are moved by the clips: their own bone
            self.bone(name, bone, self.world[bone])
            bone = name
        self.slot(name, bone, {name: (region, self.world[bone], scale)}, name, color, blend)

    def clip(self, name, D, f):
        if name.startswith("win_") and not ALL_VARIANTS:
            var, burst, new = PICK[self.code]
            if int(name[4:]) != var:
                return
            name = "win"
            if new:
                g, D0 = f, D
                if burst is None:
                    warp = lambda t: t * D0 / new
                else:
                    warp = lambda t: (t * burst / WIN_BURST if t <= WIN_BURST
                                      else burst + (t - WIN_BURST) * (D0 - burst) / (new - WIN_BURST))
                f, D = (lambda t: g(min(D0, warp(t)))), new
        n = int(round(D * FPS))
        frames = [f(k / FPS) for k in range(n + 1)]
        keys = set().union(*frames)
        bt, st = {}, {}
        for key in sorted(keys):
            kd, nm = key.split(":", 1)
            if kd == "s":
                tl = [{"time": round(k / FPS, 4), "color": hexc(*fr[key]) if key in fr else self.setup[nm]} for k, fr in enumerate(frames)]
                st.setdefault(nm, {})["rgba"] = thin(tl)
                continue
            if kd == "a":
                tl, last = [], object()
                for k, fr in enumerate(frames):
                    v = fr.get(key, self.setup_att[nm])
                    if v != last:
                        tl.append({"time": round(k / FPS, 4), "name": v})
                        last = v
                st.setdefault(nm, {})["attachment"] = tl
                continue
            props = set().union(*(fr.get(key, {}).keys() for fr in frames))
            bt[nm] = {}
            for prop in props:
                tl = []
                for k, fr in enumerate(frames):
                    val = fr.get(key, {}).get(prop)
                    tt = round(k / FPS, 4)
                    if prop == "rotate":
                        tl.append({"time": tt, "value": round(val or 0.0, 3)})
                    elif prop == "translate":
                        x_, y_ = val or (0.0, 0.0)
                        tl.append({"time": tt, "x": round(x_, 2), "y": round(y_, 2)})
                    else:
                        x_, y_ = val or (1.0, 1.0)
                        tl.append({"time": tt, "x": round(x_, 4), "y": round(y_, 4)})
                bt[nm][prop] = thin(tl)
        self.anims[name] = {"bones": bt, "slots": st}

    def prune(self):
        """drop the slots no kept clip ever shows (pools only the other variants used) and every
        region no attachment points at — nothing unused goes into the export"""
        def shown(nm):
            att = self.setup_att.get(nm) is not None
            vis = self.setup[nm][6:] != "00"
            for a in self.anims.values():
                tl = a["slots"].get(nm, {})
                att = att or any(k["name"] for k in tl.get("attachment", []))
                vis = vis or any(k["color"][6:] != "00" for k in tl.get("rgba", []))
            return att and vis
        drop = {s["name"] for s in self.slots
                if self.atts[s["name"]] and next(iter(self.atts[s["name"]].values())).get("type") != "clipping" and not shown(s["name"])}
        for s in self.slots:   # a clipping mask whose end slot is gone only masked that slot
            a = next(iter(self.atts[s["name"]].values()), {})
            if a.get("type") == "clipping" and a["end"] in drop:
                drop.add(s["name"])
        self.slots = [s for s in self.slots if s["name"] not in drop]
        for nm in drop:
            self.atts.pop(nm, None)
            for a in self.anims.values():
                a["slots"].pop(nm, None)
        used = {a["path"] for atts in self.atts.values() for a in atts.values() if "path" in a}
        self.regions = {k: v for k, v in self.regions.items() if k in used}

    def write(self, out):
        if not ALL_VARIANTS:
            self.prune()
        x = y = rowh = 0
        places = {}
        for n, im in self.regions.items():
            h, w = im.shape[:2]
            if x + w > 2048:
                x, y, rowh = 0, y + rowh + 2, 0
            places[n] = (x, y, w, h)
            x += w + 2
            rowh = max(rowh, h)
        PW = max(px + w for px, _, w, _ in places.values())
        PH = max(py + h for _, py, _, h in places.values())
        page = np.zeros((PH, PW, 4), np.float32)
        straight = getattr(self, "straight", False)   # straight alpha (premultiplied by the runtime on upload)
        for n, im in self.regions.items():
            px, py, w, h = places[n]
            pm = im.copy()
            if not straight:
                pm[..., :3] *= pm[..., 3:4] / 255
            page[py:py + h, px:px + w] = pm
        out.mkdir(parents=True, exist_ok=True)
        img = Image.fromarray(np.clip(page, 0, 255).astype(np.uint8), "RGBA")
        img.save(out / f"{self.code}.png", optimize=True)
        v = hashlib.md5(img.tobytes()).hexdigest()[:8]
        lines = [f"{self.code}.png?v={v}", f"size:{PW},{PH}", "filter:Linear,Linear", "pma:false" if straight else "pma:true"]
        for n, (px, py, w, h) in places.items():
            lines += [n, f"bounds:{px},{py},{w},{h}"]
        (out / "animation.atlas").write_text("\n".join(lines) + "\n")
        B = 230
        skel = {"skeleton": {"hash": v, "spine": "4.1.24", "x": -B, "y": -B, "width": 2 * B, "height": 2 * B, "images": "./", "audio": ""},
                "bones": self.bones, "slots": self.slots, "skins": [{"name": "default", "attachments": self.atts}],
                "animations": self.anims}
        (out / "animation.json").write_text(json.dumps(skel, separators=(",", ":")))
        durs = {k: round(max([kk["time"] for b in a["bones"].values() for tl in b.values() for kk in tl] + [0]), 2) for k, a in self.anims.items()}
        print(self.code, "page", PW, PH, "json KB", (out / "animation.json").stat().st_size // 1024, durs)


def _vals(k):
    if "color" in k:
        h = k["color"]
        return [int(h[i:i + 2], 16) / 255 for i in range(0, 8, 2)]
    if "value" in k:
        return [k["value"]]
    return [k["x"], k["y"]]


def thin(tl, tol=0.004):
    if len(tl) <= 2:
        return tl
    out = [tl[0]]
    for i in range(1, len(tl) - 1):
        a, b, c = out[-1], tl[i], tl[i + 1]
        k = (b["time"] - a["time"]) / (c["time"] - a["time"])
        va, vb, vc = _vals(a), _vals(b), _vals(c)
        scale = 1.0 if "color" in b else max(1.0, max(abs(v) for v in vb))
        if any(abs(x + (z - x) * k - y) > tol * scale for x, y, z in zip(va, vb, vc)):
            out.append(b)
    out.append(tl[-1])
    return out


def hexc(r, g, b, a):
    return "".join(f"{max(0, min(255, round(v * 255))):02x}" for v in (r, g, b, a))


# ------------------------------------------------------------ shared FX kit ----
N_SPARK, N_STAR, N_SMOKE, N_COIN, N_CONF = 16, 8, 6, 8, 12
CONF_COLS = [(230, 40, 50), (250, 205, 60), (60, 190, 80), (70, 120, 240), (250, 250, 250), (200, 80, 220)]


def fx_kit(rig, tint_glow=True):
    """particle pools shared by every clip of a rig (all hidden at setup)."""
    rig.region("fx_soft", soft(128))
    rig.region("fx_spark", spark_tex(), crop=False)
    rig.region("fx_star", star_tex(), crop=False)
    rig.region("fx_ring", ring_tex(), crop=False)
    rig.region("fx_rays", rays_tex(), crop=False)
    rig.region("fx_smoke", smoke_tex(), crop=False)
    rig.region("fx_shine", shine_tex(), crop=False)
    rig.region("fx_coin", coin_tex(), crop=False)
    for i, c in enumerate(CONF_COLS):
        rig.region(f"fx_conf{i}", confetti_tex(c), crop=False)
    for b in ("rays", "ring1", "ring2", "flash"):
        rig.bone(b)


def fx_back(rig):
    rig.fx("rays", "rays", "fx_rays", 520 / 512)


def fx_front(rig):
    rig.fx("ring1", "ring1", "fx_ring", 300 / 256)
    rig.fx("ring2", "ring2", "fx_ring", 300 / 256)
    for i in range(N_SMOKE):
        rig.bone(f"sm{i}")
        rig.fx(f"sm{i}", f"sm{i}", "fx_smoke", 1.0, blend=None)
    for i in range(N_COIN):
        rig.bone(f"coin{i}")
        rig.fx(f"coin{i}", f"coin{i}", "fx_coin", 1.0, blend=None)
    for i in range(N_CONF):
        rig.bone(f"cf{i}")
        rig.fx(f"cf{i}", f"cf{i}", f"fx_conf{i % len(CONF_COLS)}", 1.0, blend=None)
    for i in range(N_SPARK):
        rig.bone(f"sp{i}")
        rig.fx(f"sp{i}", f"sp{i}", "fx_spark", 1.0)
    for i in range(N_STAR):
        rig.bone(f"st{i}")
        rig.fx(f"st{i}", f"st{i}", "fx_star", .4)
    rig.fx("flash", "flash", "fx_soft", 360 / 128)


def boom(fr, t, t0, style, col, R=120.0, seed=0):
    """the explosion at t0 in one of five styles; writes the shared FX pools only."""
    x = t - t0
    if x < 0:
        return
    c = col
    lite = mix(c, (1, 1, 1), .55)
    fr["s:flash"] = (*mix(c, (1, 1, 1), .7), .95 * bump(x, 0, .3))
    fr["b:flash"] = {"scale": (.4 + .9 * out_cubic(x / .25),) * 2}
    fr["b:ring1"] = {"scale": (.25 + 1.4 * out_cubic(x / .45),) * 2}
    fr["s:ring1"] = (*lite, .95 * (1 - ease(x / .45)))
    if style in ("firework", "gold", "glitter"):
        fr["b:ring2"] = {"scale": (.2 + 1.1 * out_cubic((x - .08) / .5),) * 2}
        fr["s:ring2"] = (*c, .8 * (1 - ease((x - .08) / .5)) if x > .08 else 0)
    n_sp = {"shatter": 8, "firework": 16, "puff": 6, "glitter": 12, "gold": 10}[style]
    for i in range(N_SPARK):
        if i >= n_sp:
            break
        a = TAU * i / n_sp + .37 * math.sin(i * 7 + seed)
        v = R * (3.4 + 1.6 * ((i * 37 + seed) % 5) / 5) * (1.3 if style == "firework" else 1)
        life = clamp(1 - x / (.7 if style != "firework" else .95))
        px, py = v * x * math.cos(a), v * x * math.sin(a) + .5 * G * .5 * x * x
        fr[f"b:sp{i}"] = {"translate": (px, py), "scale": (.9 * life + .1,) * 2, "rotate": 200 * x}
        fr[f"s:sp{i}"] = (*(lite if i % 2 else c), life)
    if style in ("firework", "glitter"):
        for i in range(N_STAR):
            st = .05 + .05 * i
            a = TAU * i / N_STAR + .4
            rr = R * (.7 + .55 * (i % 3) / 2) * out_cubic((x - st) / .4)
            p = bump(x, st, st + .55)
            fr[f"b:st{i}"] = {"translate": (rr * math.cos(a), rr * math.sin(a)), "rotate": 180 * x, "scale": (.5 + .5 * p,) * 2}
            fr[f"s:st{i}"] = (*mix(c, (1, 1, 1), .7), p)
    if style == "puff":
        for i in range(N_SMOKE):
            a = TAU * i / N_SMOKE + .3
            p = out_cubic(x / .8)
            fr[f"b:sm{i}"] = {"translate": (R * .55 * p * math.cos(a), R * .55 * p * math.sin(a) + 20 * p), "scale": ((.6 + 1.2 * p),) * 2, "rotate": 40 * x * (1 if i % 2 else -1)}
            fr[f"s:sm{i}"] = (.95, .92, .98, .75 * (1 - ease(x / .9)))
    if style in ("puff", "gold"):
        for i in range(N_CONF):
            a = math.radians(30 + 120 * i / (N_CONF - 1))
            v = R * (4.4 + .8 * (i % 3))
            xx_ = x - .02 * (i % 4)
            if xx_ <= 0:
                continue
            drag = 1 - math.exp(-3 * xx_)
            px, py = v * drag / 3 * math.cos(a), v * drag / 3 * math.sin(a) - 140 * xx_ * xx_
            fr[f"b:cf{i}"] = {"translate": (px, py), "rotate": 500 * xx_ * (1 if i % 2 else -1), "scale": (1, abs(math.cos(xx_ * 11 + i)) + .15)}
            fr[f"s:cf{i}"] = (1, 1, 1, clamp(1 - (xx_ - .7) / .35))
    if style == "gold":
        for i in range(N_COIN):
            a = math.radians(45 + 90 * i / (N_COIN - 1))
            v = R * 5.2
            xx_ = x - .03 * i
            if xx_ <= 0:
                continue
            px, py = v * xx_ * math.cos(a) * .7, v * xx_ * math.sin(a) + .5 * G * 1.3 * xx_ * xx_
            fr[f"b:coin{i}"] = {"translate": (px, py), "rotate": 400 * xx_ * (1 if i % 2 else -1), "scale": (1, .35 + .65 * abs(math.cos(xx_ * 9 + i)))}
            fr[f"s:coin{i}"] = (1, 1, 1, clamp(1 - (xx_ - .65) / .3))


def shard_fly(fr, t, t0, shards, prefix, R=110.0, spread=1.0, fall=1.0, life=.8, seed=0, spin=1.0, outward=True):
    x = t - t0
    for i, (_, c) in enumerate(shards):
        if x < 0:
            fr[f"s:{prefix}{i}"] = (1, 1, 1, 0)
            continue
        dx, dy = c[0] - 160, 160 - c[1]
        d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        v = R * spread * (2.2 + .9 * ((i * 53 + seed) % 7) / 7)
        if not outward:
            ux, uy = ux * .35, .2
        px = ux * v * x
        py = uy * v * x * (.8 if outward else 1) + .5 * G * fall * x * x
        rot = (260 + 90 * (i % 3)) * x * (1 if i % 2 else -1) * spin
        fr[f"b:{prefix}{i}"] = {"translate": (px, py), "rotate": rot, "scale": ((1 - .35 * ease(x / life)),) * 2}
        fr[f"s:{prefix}{i}"] = (1, 1, 1, clamp(1 - (x - life * .55) / (life * .45)))


def add_shards(rig, img, n, seed, prefix, parent="body", center=None):
    pieces, lab = shards_of(img, n, seed, center=center)
    for i, (p, c) in enumerate(pieces):
        rig.bone(f"{prefix}{i}", parent, tile_xy(c))
        nm = f"{prefix}{i}"
        cc = rig.region(nm, p)
        rig.slot(nm, nm, {nm: (nm, tile_xy(cc), 1)}, nm, (1, 1, 1, 0))
    return pieces, lab


def hide(fr, names):
    for n in names:
        fr[f"s:{n}"] = (1, 1, 1, 0)


# ================================================================ low pays ====
LP = {"lp_red": (235, 40, 45), "lp_yellow": (250, 205, 40), "lp_green": (40, 190, 70), "lp_blue": (60, 100, 255)}


def build_lp(code):
    col = tuple(v / 255 for v in LP[code])
    img = load(code)
    rig = Rig(code)
    fx_kit(rig)
    rig.bone("body")
    rig.region("glow", glow_of(img, 30, 12)[0], crop=False)
    fx_back(rig)
    rig.slot("glow", "body", {"glow": ("glow", (0, 0), 1)}, "glow", (*col, 0), "additive")
    rig.part("ball", img, "body")
    m = img[..., 3] > 200
    ys, xs = np.nonzero(m)
    impact = (xs.mean() + 14, ys.mean() - 12)
    lab_seed = sum(map(ord, code))
    pieces, lab = shards_of(img, 9, lab_seed, center=impact)
    cracks = crack_stages(img, lab, impact, 3)
    cr_atts = {}
    for k, cimg in enumerate(cracks):
        cc = rig.region(f"crack{k}", cimg)
        cr_atts[f"crack{k}"] = (f"crack{k}", tile_xy(cc), 1)
    rig.slot("crack", "body", cr_atts, None)
    # shards carry the full crack network painted on them
    cracked = over(img, cracks[-1])
    for i, (p, c) in enumerate(pieces):
        piece = cracked.copy()
        piece[..., 3] = np.minimum(piece[..., 3], p[..., 3])
        rig.bone(f"sh{i}", "body", tile_xy(c))
        cc = rig.region(f"sh{i}", piece)
        rig.slot(f"sh{i}", f"sh{i}", {f"sh{i}": (f"sh{i}", tile_xy(cc), 1)}, f"sh{i}", (1, 1, 1, 0))
    rig.clip_to("shine_clip", img, "body", "shine")
    rig.fx("shine", "body", "fx_shine", .55)
    fx_front(rig)
    n_sh = len(pieces)
    shard_names = [f"sh{i}" for i in range(n_sh)]

    def crack_at(fr, t, times):
        k = sum(1 for tt in times if t >= tt)
        if k:
            fr["a:crack"] = f"crack{k - 1}"

    def shatter(fr, t, t0, **kw):
        if t >= t0:
            hide(fr, ["ball"])
            fr["a:crack"] = None
            shard_fly(fr, t, t0, pieces, "sh", seed=lab_seed, **kw)
        else:
            hide(fr, shard_names)

    # 1 — grow, crack in three ticks, crumble down
    def v1(t):
        s = keyed(t, [(0, 1), (.25, 1.14), (.35, 1.1), (.62, 1.12)], ease)
        fr = {"b:body": {"scale": (s, s), "translate": (2.5 * noise(t, 1) * bump(t, .35, .8), 0)}}
        crack_at(fr, t, [.38, .52, .66])
        fr["s:glow"] = (*col, .5 * bump(t, .1, 1.0))
        shatter(fr, t, .82, spread=.45, fall=1.0, life=.75)
        if t >= .82:
            fr["s:flash"] = (*mix(col, (1, 1, 1), .6), .45 * bump(t, .82, 1.0))
            fr["b:flash"] = {"scale": (.7,) * 2}
        return fr

    # 2 — wobble, crack fast, burst outward with a spark ring
    def v2(t):
        s = keyed(t, [(0, 1), (.2, 1.16), (.3, 1.08), (.4, 1.14)], ease)
        rot = 9 * math.sin(t * 26) * bump(t, .05, .6)
        fr = {"b:body": {"scale": (s, s), "rotate": rot}}
        crack_at(fr, t, [.34, .44, .54])
        fr["s:glow"] = (*col, .6 * bump(t, .1, .9))
        shatter(fr, t, .66, spread=1.2, fall=.7, life=.7)
        boom(fr, t, .66, "shatter", col, 90, lab_seed)
        return fr

    # 3 — a twist, crack, burst with a ring
    def v3(t):
        s = keyed(t, [(0, 1), (.3, 1.12)], ease)
        rot = keyed(t, [(0, 0), (.3, -18), (.45, 10), (.55, -4), (.65, 0)])
        fr = {"b:body": {"scale": (s, s), "rotate": rot}}
        crack_at(fr, t, [.42, .5, .58])
        shatter(fr, t, .72, spread=1.0, fall=.8, life=.75, spin=1.4)
        boom(fr, t, .72, "shatter", col, 80, lab_seed + 1)
        return fr

    # 4 — squash & stretch bounce, crack, crumble down with dust
    def v4(t):
        sx, sy = keyed(t, [(0, (1, 1)), (.14, (1.16, .86)), (.3, (.92, 1.18)), (.44, (1.12, 1.1)), (.6, (1.12, 1.12))], ease)
        y = keyed(t, [(0, 0), (.14, -6), (.3, 16), (.44, 0)], ease)
        fr = {"b:body": {"scale": (sx, sy), "translate": (0, y)}}
        crack_at(fr, t, [.5, .6, .7])
        shatter(fr, t, .84, spread=.35, fall=1.2, life=.85, outward=False)
        if t >= .84:
            for i in range(3):
                fr[f"b:sm{i}"] = {"translate": (-40 + 40 * i, -50 - 30 * ease((t - .84) / .6)), "scale": (.5 + .6 * ease((t - .84) / .6),) * 2}
                fr[f"s:sm{i}"] = (.95, .9, .95, .55 * (1 - ease((t - .84) / .6)))
        return fr

    # 5 — a glint runs over it, grow, crack, pinch in and burst
    def v5(t):
        s = keyed(t, [(0, 1), (.2, 1.12), (.62, 1.14), (.74, 1.04), (.8, 1.2)], ease)
        fr = {"b:body": {"scale": (s, s)},
              "b:shine": {"translate": (keyed(t, [(.05, -120), (.45, 120)], ease), 0), "rotate": -25},
              "s:shine": (1, 1, 1, .85 * bump(t, .05, .45))}
        crack_at(fr, t, [.46, .56, .66])
        fr["s:glow"] = (*col, .7 * bump(t, .3, .95))
        shatter(fr, t, .8, spread=1.1, fall=.6, life=.7)
        boom(fr, t, .8, "glitter", col, 80, lab_seed + 2)
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", 1.7, f)
    rig.write(OUT / code)


# =============================================================== high pays ====
HP_COL = {"hp_whiskey": (40, 220, 80), "hp_cookie": (60, 90, 255), "hp_candy": (255, 215, 40)}
BOOMS = ["shatter", "firework", "puff", "glitter", "gold"]


def hp_base(code):
    """frame tile + glow + the shared intro bones; returns (rig, col, frame shards)."""
    col = tuple(v / 255 for v in HP_COL[code])
    rig = Rig(code)
    fx_kit(rig)
    rig.bone("body")
    rig.bone("glow", "body")
    fx_back(rig)
    frame = load(f"{code}_frame")
    rig.part("frame", frame, "body")
    rig.region("glow_r", soft(256, 1.6))
    rig.slot("glow", "glow", {"glow": ("glow_r", (0, 0), 280 / 256)}, "glow", (*col, 0), "additive")
    pieces, _ = shards_of(frame, 10, sum(map(ord, code)))
    return rig, col, frame, pieces


def add_frame_shards(rig, pieces):
    for i, (p, c) in enumerate(pieces):
        rig.bone(f"fs{i}", "body", tile_xy(c))
        cc = rig.region(f"fs{i}", p)
        rig.slot(f"fs{i}", f"fs{i}", {f"fs{i}": (f"fs{i}", tile_xy(cc), 1)}, f"fs{i}", (1, 1, 1, 0))


def intro(fr, t, col, t0=0.0, peak=1.15):
    """common high-pay start: grow 15% while the tile's colour glows outward from inside."""
    x = t - t0
    s = keyed(x, [(0, 1), (.28, peak + .03), (.4, peak)], ease)
    fr["b:body"] = {"scale": (s, s)}
    g = out_cubic(x / .5)
    fr["b:glow"] = {"scale": (.15 + 1.1 * g,) * 2}
    fr["s:glow"] = (*col, .85 * clamp(x / .2))
    return s


def explode_hp(fr, t, t0, style, col, pieces, body_slots, seed=0):
    """the frame breaks into shards, the icon parts flash out, plus the style's FX."""
    x = t - t0
    if x < 0:
        hide(fr, [f"fs{i}" for i in range(len(pieces))])
        return
    hide(fr, ["frame"])
    shard_fly(fr, t, t0, pieces, "fs", spread=1.0 if style != "shatter" else 1.4, fall=.8, life=.75, seed=seed)
    k = ease(x / .22)
    for s in body_slots:
        fr[f"s:{s}"] = (1, 1, 1, 1 - k)
    fr["s:glow"] = (*col, .9 * (1 - ease(x / .35)))
    fr["b:glow"] = {"scale": (1.25 + .8 * out_cubic(x / .35),) * 2}
    boom(fr, t, t0, style, col, 120, seed)


# ---- candy ---------------------------------------------------------------
def build_candy():
    code = "hp_candy"
    rig, col, frame, pieces = hp_base(code)
    cane_l, cane_r, bow = load("hp_candy_cane_l"), load("hp_candy_cane_r"), load("hp_candy_bow")
    bl, bk, br = split_bow(bow)
    # the canes orbit around the tile's vertical axis: each cane has a back and a front
    # copy, the one in use depends on its depth
    for nm, img in (("cl", cane_l), ("cr", cane_r)):
        c = bbox(img)
        cen = ((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
        rig.bone(nm, "body", tile_xy(cen))
        rig.region(nm, img)
    rig.slot("cl_back", "cl", {"cl": ("cl", rig.world["cl"], 1)}, "cl", (1, 1, 1, 0))
    rig.slot("cr_back", "cr", {"cr": ("cr", rig.world["cr"], 1)}, "cr", (1, 1, 1, 0))
    # fix the attachment offsets: the region was cropped around its own bbox centre
    for nm in ("cl", "cr"):
        for sl in (f"{nm}_back",):
            rig.atts[sl][nm]["x"] = rig.atts[sl][nm]["y"] = 0
    for nm, img in (("bowl", bl), ("bowk", bk), ("bowr", br)):
        c = bbox(img)
        rig.bone(nm, "body", tile_xy(((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)))
    rig.slot("cl_front", "cl", {"cl": ("cl", rig.world["cl"], 1)}, "cl")
    rig.slot("cr_front", "cr", {"cr": ("cr", rig.world["cr"], 1)}, "cr")
    for sl, nm in (("cl_front", "cl"), ("cr_front", "cr")):
        rig.atts[sl][nm]["x"] = rig.atts[sl][nm]["y"] = 0
    for nm, img in (("bowl", bl), ("bowk", bk), ("bowr", br)):
        cc = rig.region(nm, img)
        rig.slot(nm, nm, {nm: (nm, tile_xy(cc), 1)}, nm)
    add_frame_shards(rig, pieces)
    rig.fx("trail_l", "cl", "fx_soft", .9)
    rig.fx("trail_r", "cr", "fx_soft", .9)
    fx_front(rig)
    cl0, cr0 = rig.world["cl"], rig.world["cr"]
    icon = ["cl_front", "cr_front", "cl_back", "cr_back", "bowl", "bowk", "bowr"]

    def untie(fr, t, t0, style=0):
        x = t - t0
        if x < 0:
            return
        o = out_back(x / .35)
        dl = -1
        fr["b:bowl"] = {"rotate": -40 * o + (-120 * ease((x - .35) / .6) if style else 0), "translate": (-18 * o, -10 * o)}
        fr["b:bowr"] = {"rotate": 40 * o + (120 * ease((x - .35) / .6) if style else 0), "translate": (18 * o, -10 * o)}
        fr["b:bowk"] = {"scale": (1 - .5 * ease(x / .3),) * 2}
        y = x - .35
        if y > 0:
            for nm, sx in (("bowl", -1), ("bowr", 1), ("bowk", 0)):
                b = fr.setdefault(f"b:{nm}", {})
                tx, ty = b.get("translate", (0, 0))
                b["translate"] = (tx + sx * 60 * y, ty + .5 * G * .7 * y * y)
                fr[f"s:{nm}"] = (1, 1, 1, clamp(1 - (y - .25) / .25))

    def lean(img):
        """degrees (spine rotate, CCW +) that stand the cane's straight shaft upright;
        fitted on the lower part only, the hook would skew it"""
        ys, xs = np.nonzero(img[..., 3] > 40)
        m = ys > ys.min() + .45 * (ys.max() - ys.min())
        k = np.polyfit(ys[m], xs[m], 1)[0]   # dx per px downwards
        return math.degrees(math.atan(-k))

    lean_l, lean_r = lean(cane_l), lean(cane_r)
    mid = ((cl0[0] + cr0[0]) / 2, (cl0[1] + cr0[1]) / 2)

    def orbit(fr, t, t0, dur, turns, radius=34, lift=0.0, trail=False, cross=False):
        """the canes first stand up straight side by side (.32 s before t0), then
        circle the tile's vertical axis as seen from above"""
        x = t - t0
        s = ease(clamp((x + .32) / .32))
        if s <= 0:
            return
        p = clamp(x / dur)
        th = TAU * turns * (p * p * (3 - 2 * p))
        on = bump(p, 0, 1)
        for nm, c0, ph, phi in (("cl", cl0, math.pi, lean_l), ("cr", cr0, 0, lean_r)):
            a = ph + th
            depth = math.sin(a) * on
            tx = mid[0] + radius * math.cos(a) - c0[0]
            ty = mid[1] - c0[1]
            sc = 1 + .2 * depth
            shade = .82 + .18 * (depth + 1) / 2
            face = .55 + .45 * abs(math.cos(a)) if cross else 1
            fr[f"b:{nm}"] = {"translate": (s * tx, s * ty + lift * on + 6 * depth),
                             "rotate": s * phi, "scale": (sc * face, sc)}
            front = depth >= 0 or p <= 0 or p >= 1
            fr[f"s:{nm}_front"] = (shade, shade, shade, 1 if front else 0)
            fr[f"s:{nm}_back"] = (shade, shade, shade, 0 if front else 1)
            if trail:
                fr[f"s:trail_{'l' if nm == 'cl' else 'r'}"] = (*col, .5 * bump(p, .1, .9))

    variants = []

    # 1 — the bow loops open and drop, one full orbit, the frame shatters
    def v1(t):
        fr = {}
        intro(fr, t, col)
        untie(fr, t, .35)
        orbit(fr, t, .85, 1.1, 1)
        explode_hp(fr, t, 2.05, "shatter", col, pieces, icon, 1)
        return fr

    # 2 — snappy untie, two fast orbits with trails, firework
    def v2(t):
        fr = {}
        intro(fr, t, col)
        untie(fr, t, .3, 1)
        orbit(fr, t, .75, 1.2, 2, radius=40, trail=True)
        boom_t = 2.0
        explode_hp(fr, t, boom_t, "firework", col, pieces, icon, 2)
        return fr

    # 3 — the canes rise while orbiting (a little carousel), puff of snow and confetti
    def v3(t):
        fr = {}
        intro(fr, t, col)
        untie(fr, t, .35)
        orbit(fr, t, .8, 1.3, 1.5, radius=30, lift=26)
        explode_hp(fr, t, 2.15, "puff", col, pieces, icon, 3)
        return fr

    # 4 — wide orbit with the canes turning to face us, glitter implosion
    def v4(t):
        fr = {}
        intro(fr, t, col)
        untie(fr, t, .35, 1)
        orbit(fr, t, .8, 1.3, 1.5, radius=52, cross=True)
        explode_hp(fr, t, 2.15, "glitter", col, pieces, icon, 4)
        return fr

    # 5 — the richest: rays behind, two orbits, gold coin burst
    def v5(t):
        fr = {}
        intro(fr, t, col)
        untie(fr, t, .35, 1)
        orbit(fr, t, .8, 1.4, 2, radius=44, lift=14, trail=True)
        fr["b:rays"] = {"rotate": -40 * t, "scale": ((.5 + .6 * out_cubic((t - .4) / .6)),) * 2}
        fr["s:rays"] = (*mix(col, (1, 1, 1), .4), .8 * bump(t, .4, 2.4))
        explode_hp(fr, t, 2.3, "gold", col, pieces, icon, 5)
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", {1: 2.9, 2: 2.85, 3: 3.0, 4: 3.0, 5: 3.15}[i], f)
    rig.write(OUT / code)


# ---- whiskey ---------------------------------------------------------------
def build_whiskey():
    code = "hp_whiskey"
    rig, col, frame, pieces = hp_base(code)
    bottle = load("hp_whiskey_icon")
    cap, body = split_cap(bottle)
    g_back, liquid, g_front, liq_base, g_top = draw_glass()
    # glass lands in the lower right of the tile
    GX, GY = 52, -78   # glass centre offset from the tile centre (y up)
    rig.bone("glass", "root", (GX, GY))
    rig.bone("liquid", "glass", (GX, GY + (160 - liq_base[1])))
    bcen = (160, 159)
    rig.bone("bottle", "body", tile_xy(bcen))
    rig.bone("cap", "bottle", tile_xy((175, 63)))
    rig.bone("stream", "root", (0, 0))
    for nm, img, bone, shift in (("g_back", g_back, "glass", (GX, GY)), ):
        cc = rig.region(nm, img)
        rig.slot(nm, bone, {nm: (nm, (cc[0] - 160 + shift[0], 160 - cc[1] + shift[1]), 1)}, nm, (1, 1, 1, 0))
    cc = rig.region("liquid", liquid)
    rig.slot("liquid", "liquid", {"liquid": ("liquid", (cc[0] - 160 + GX, 160 - cc[1] + GY), 1)}, "liquid", (1, 1, 1, 0))
    rig.region("stream", stream_tex())
    rig.slot("stream", "stream", {"stream": ("stream", (0, -100), 1)}, "stream", (1, 1, 1, 0))
    rig.part("bottle", body, "bottle")
    rig.part("cap", cap, "cap")
    cc = rig.region("g_front", g_front)
    rig.slot("g_front", "glass", {"g_front": ("g_front", (cc[0] - 160 + GX, 160 - cc[1] + GY), 1)}, "g_front", (1, 1, 1, 0))
    add_frame_shards(rig, pieces)
    rig.fx("shine", "glass", "fx_shine", .35)
    rig.fx("splash", "glass", "fx_soft", .5)
    fx_front(rig)
    mouth0 = tile_xy((175, 80))
    icon = ["bottle", "cap", "g_back", "liquid", "g_front", "stream"]

    def scene(fr, t, t_in, t_cap, t_pour, pour_len, tilt=-68, from_side=1, cap_style=0, slide=(-34, 8)):
        # the glass flies in from beyond the screen edge
        x = t - t_in
        if x >= 0:
            p = out_back(x / .45, 1.4)
            sx, sy = 420 * from_side, -260
            fr["b:glass"] = {"translate": (sx * (1 - p), sy * (1 - p)), "rotate": 40 * from_side * (1 - p)}
            for s in ("g_back", "g_front"):
                fr[f"s:{s}"] = (1, 1, 1, 1)
        else:
            hide(fr, ["g_back", "g_front", "liquid"])
        # the cap pops off
        y = t - t_cap
        if y >= 0:
            if cap_style == 0:
                fr["b:cap"] = {"translate": (40 * y, 300 * y + .5 * G * y * y), "rotate": -520 * y}
            else:
                spin = 720 * ease(y / .35)
                fr["b:cap"] = {"translate": (6 * math.sin(y * 30) * (1 - ease(y / .3)), 46 * ease(y / .3) + (0 if y < .35 else .5 * G * (y - .35) ** 2)), "rotate": spin}
            fr["s:cap"] = (1, 1, 1, clamp(1 - (y - .35) / .25))
            fr["s:flash"] = (1, 1, 1, .5 * bump(y, 0, .2))
            fr["b:flash"] = {"translate": (15, 85), "scale": (.35,) * 2}
        # the bottle tilts over the glass and pours
        z = t - t_pour
        k = ease(z / .35) * (1 - ease((z - pour_len) / .35))
        rot = tilt * k
        tx, ty = slide[0] * k, slide[1] * k
        fr["b:bottle"] = {"rotate": rot, "translate": (tx, ty)}
        a = math.radians(rot)
        mx, my = mouth0[0] - rig.world["bottle"][0], mouth0[1] - rig.world["bottle"][1]
        wx = rig.world["bottle"][0] + tx + mx * math.cos(a) - my * math.sin(a)
        wy = rig.world["bottle"][1] + ty + mx * math.sin(a) + my * math.cos(a)
        lvl = ease((z - .3) / max(.3, pour_len - .1))
        glass_floor = GY - 36
        top_y = glass_floor + 70 * lvl
        flowing = .3 < z < pour_len + .15
        length = max(0.0, wy - top_y)
        fr["b:stream"] = {"translate": (wx, wy), "scale": (1 if flowing else 0, length / 200 if flowing else 0)}
        fr["s:stream"] = (1, 1, 1, 1 if flowing else 0)
        if z > .3:
            fr["s:liquid"] = (1, 1, 1, 1)
            fr["b:liquid"] = {"scale": (1, max(.02, lvl))}
            fr["s:splash"] = (1, .7, .3, .55 * (1 if flowing else 0) * (.6 + .4 * math.sin(t * 40)))
            fr["b:splash"] = {"translate": (wx - GX, top_y - GY + 4), "scale": (.6, .25)}
        return wx, wy

    def shine_glass(fr, t, t0):
        fr["b:shine"] = {"translate": (keyed(t, [(t0, -70), (t0 + .4, 70)], ease), 0), "rotate": -20}
        fr["s:shine"] = (1, 1, 1, .8 * bump(t, t0, t0 + .4))

    def v1(t):
        fr = {}
        intro(fr, t, col)
        scene(fr, t, .3, .7, .95, .9)
        shine_glass(fr, t, 2.1)
        explode_hp(fr, t, 2.45, "shatter", col, pieces, icon, 1)
        return fr

    def v2(t):
        fr = {}
        intro(fr, t, col)
        scene(fr, t, .25, .6, .85, .8, tilt=-80, cap_style=1)
        shine_glass(fr, t, 1.95)
        explode_hp(fr, t, 2.3, "firework", col, pieces, icon, 2)
        return fr

    def v3(t):   # a slow, generous pour, then a puff
        fr = {}
        intro(fr, t, col)
        scene(fr, t, .3, .75, 1.0, 1.15, tilt=-62)
        shine_glass(fr, t, 2.35)
        explode_hp(fr, t, 2.7, "puff", col, pieces, icon, 3)
        return fr

    def v4(t):   # the glass slides in from the other side... and still lands right
        fr = {}
        intro(fr, t, col)
        scene(fr, t, .3, .7, .95, .9, from_side=-1, cap_style=1)
        shine_glass(fr, t, 2.1)
        explode_hp(fr, t, 2.45, "glitter", col, pieces, icon, 4)
        return fr

    def v5(t):   # the richest: rays + clink flash, gold burst
        fr = {}
        intro(fr, t, col)
        scene(fr, t, .3, .7, .95, 1.0)
        fr["b:rays"] = {"rotate": -30 * t, "scale": ((.5 + .6 * out_cubic((t - .4) / .6)),) * 2}
        fr["s:rays"] = (*mix(col, (1, 1, 1), .4), .75 * bump(t, .4, 2.7))
        shine_glass(fr, t, 2.2)
        explode_hp(fr, t, 2.6, "gold", col, pieces, icon, 5)
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", {1: 3.3, 2: 3.15, 3: 3.55, 4: 3.3, 5: 3.45}[i], f)
    rig.write(OUT / code)


# ---- cookie ---------------------------------------------------------------
def build_cookie():
    code = "hp_cookie"
    rig, col, frame, pieces = hp_base(code)
    cookie = load("hp_cookie_icon")
    stages, spots = bite_stages(cookie)
    crumbs = crumb_texs(cookie)
    c = bbox(cookie)
    rig.bone("cookie", "body", tile_xy(((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)))
    atts = {}
    cc = rig.region("cookie0", cookie)
    atts["cookie0"] = ("cookie0", tile_xy(cc), 1)
    for k, st in enumerate(stages[:-1], 1):
        cc = rig.region(f"cookie{k}", st)
        atts[f"cookie{k}"] = (f"cookie{k}", tile_xy(cc), 1)
    rig.slot("cookie", "cookie", atts, "cookie0")
    for i, cr in enumerate(crumbs):
        rig.region(f"crumb{i}", cr, crop=False)
    N_CR = 12
    for i in range(N_CR):
        rig.bone(f"cr{i}", "body")
        rig.fx(f"cr{i}", f"cr{i}", f"crumb{i % 3}", 1.0, blend=None)
    add_frame_shards(rig, pieces)
    fx_front(rig)
    icon = ["cookie"]

    def bites(fr, t, times, squash=.08, wobble=6):
        k = sum(1 for tt in times if t >= tt)
        fr["a:cookie"] = f"cookie{k}" if k < len(stages) else None
        # chomp: a squash on every bite
        sq = 0.0
        for tt in times:
            sq += bump(t, tt - .05, tt + .12)
        fr["b:cookie"] = {"scale": (1 + squash * sq, 1 - squash * sq), "rotate": wobble * math.sin(t * 9) * min(1, k)}
        # crumbs burst from each bite spot
        for i in range(N_CR):
            bi = i % len(times)
            tt = times[bi]
            x = t - tt
            sx, sy = tile_xy(spots[bi])
            if x < 0 or x > .7:
                fr[f"s:cr{i}"] = (1, 1, 1, 0)
                continue
            a = TAU * (i * .37 + bi * .19)
            v = 160 + 60 * (i % 3)
            fr[f"b:cr{i}"] = {"translate": (sx + v * x * math.cos(a), sy + v * x * abs(math.sin(a)) + .5 * G * x * x), "rotate": 300 * x}
            fr[f"s:cr{i}"] = (1, 1, 1, clamp(1 - (x - .45) / .25))

    def v1(t):
        fr = {}
        intro(fr, t, col)
        bites(fr, t, [.45, .75, 1.05, 1.35, 1.65])
        explode_hp(fr, t, 1.8, "shatter", col, pieces, [], 1)
        return fr

    def v2(t):     # greedy: fast bites
        fr = {}
        intro(fr, t, col)
        bites(fr, t, [.4, .58, .76, .94, 1.12], squash=.12, wobble=10)
        explode_hp(fr, t, 1.3, "firework", col, pieces, [], 2)
        return fr

    def v3(t):     # nibbling with pauses, puff of crumbs and confetti
        fr = {}
        intro(fr, t, col)
        bites(fr, t, [.45, .65, 1.1, 1.3, 1.75], squash=.06, wobble=3)
        explode_hp(fr, t, 1.9, "puff", col, pieces, [], 3)
        return fr

    def v4(t):     # the cookie hops between bites
        fr = {}
        times = [.45, .8, 1.15, 1.5, 1.85]
        intro(fr, t, col)
        bites(fr, t, times)
        hop = sum(math.sin(math.pi * clamp((t - tt - .05) / .3)) for tt in times[:-1])
        b = fr["b:cookie"]
        b["translate"] = (0, 18 * hop)
        explode_hp(fr, t, 2.0, "glitter", col, pieces, [], 4)
        return fr

    def v5(t):     # the richest: rays + a light sweep, gold burst
        fr = {}
        intro(fr, t, col)
        bites(fr, t, [.5, .8, 1.1, 1.4, 1.7], squash=.1)
        fr["b:rays"] = {"rotate": -35 * t, "scale": ((.5 + .6 * out_cubic((t - .3) / .6)),) * 2}
        fr["s:rays"] = (*mix(col, (1, 1, 1), .4), .75 * bump(t, .3, 2.1))
        explode_hp(fr, t, 1.85, "gold", col, pieces, [], 5)
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", {1: 2.75, 2: 2.3, 3: 2.85, 4: 2.95, 5: 2.85}[i], f)
    rig.write(OUT / code)


# ==================================================================== wild ====
def build_wild():
    """the rope unties and falls, the neck opens (the redrawn open sack, split into back rim /
    inside / front so the presents really sit IN it), presents peek out, then the sack bursts."""
    code = "wild"
    col = (1.0, .78, .25)
    rig = Rig(code)
    fx_kit(rig)
    bag = load("wild_bag")
    patch, text = load("wild_patch"), load("wild_text")
    clean, rope_l, rope_r = split_rope(bag)
    ob, oi, of = load("wild_open_back"), load("wild_open_inner"), load("wild_open_front")
    art = json.loads((PARTS / "anim_art.json").read_text())
    mx0, my0, mx1, my1 = art["mouth"]
    gifts = [load(f"gift_{i}") for i in range(4)]
    GS = .7
    rig.bone("body")
    rig.bone("sack", "body", tile_xy((160, 288)))        # squash pivot at the sack's foot
    fx_back(rig)
    rig.region("glow", glow_of(over(bag, patch), 40, 14)[0], crop=False)
    rig.slot("glow", "body", {"glow": ("glow", (0, 0), 1)}, "glow", (*col, 0), "additive")
    rig.part("open_back", ob, "sack", visible=False)
    rig.part("open_inner", oi, "sack", visible=False)
    # presents start deep inside (hidden by the front) and rise to sit in the mouth
    mcx, mby = (mx0 + mx1) / 2, my1
    for i, g in enumerate(gifts):
        rig.bone(f"gift{i}", "sack", tile_xy((mcx, mby + 52)))
        rig.region(f"gift{i}", g)
        rig.slot(f"gift{i}", f"gift{i}", {f"gift{i}": (f"gift{i}", rig.world[f"gift{i}"], GS)}, f"gift{i}", (1, 1, 1, 0))
    rig.part("open_front", of, "sack", visible=False)
    rig.part("bag", clean, "sack")
    rig.bone("patch", "sack", tile_xy((172, 199)))
    rig.part("patch", patch, "patch")
    rig.part("text", text, "patch")
    for nm, img in (("rope_l", rope_l), ("rope_r", rope_r)):
        rig.bone(nm, "sack", tile_xy((171, 97)))
        rig.part(nm, img, nm)
    rig.clip_to("shine_clip", patch, "patch", "shine")
    rig.fx("shine", "patch", "fx_shine", .45)
    opened = over(over(over(over(ob, oi), of), patch), text)
    pieces, _ = shards_of(opened, 12, 77)
    for i, (p, c) in enumerate(pieces):
        rig.bone(f"ws{i}", "body", tile_xy(c))
        cc = rig.region(f"ws{i}", p)
        rig.slot(f"ws{i}", f"ws{i}", {f"ws{i}": (f"ws{i}", tile_xy(cc), 1)}, f"ws{i}", (1, 1, 1, 0))
    fx_front(rig)
    OPEN = ["open_back", "open_inner", "open_front"]

    def grow(fr, t, peak=1.15):
        s = keyed(t, [(0, 1), (.25, peak + .04), (.38, peak)], ease)
        fr["b:body"] = {"scale": (s, s)}
        fr["s:glow"] = (*col, .8 * clamp(t / .25))
        return s

    def untie(fr, t, t0, style=0):
        """the knot is tugged loose, the two rope halves slide off the neck and drop"""
        x = t - t0
        if x < 0:
            return
        tug = math.sin(x * 38) * (1 - ease(x / .28)) * 4
        o = ease(x / .3)
        for nm, side in (("rope_l", -1), ("rope_r", 1)):
            y = x - .22
            tr = (side * (10 * o + tug), 6 * o)
            rot = side * -16 * o
            if y > 0:
                tr = (tr[0] + side * (120 if style else 80) * y, tr[1] + .5 * G * .8 * y * y)
                rot += side * -(300 if style else 180) * y
            fr[f"b:{nm}"] = {"translate": tr, "rotate": rot}
            fr[f"s:{nm}"] = (1, 1, 1, clamp(1 - (y - .12) / .16))

    def open_neck(fr, t, t0):
        """closed -> open sack: a quick cross-fade inside a soft squash, the fabric 'breathes out'"""
        x = t - t0
        k = ease(clamp(x / .16))
        for nm in OPEN:
            fr[f"s:{nm}"] = (1, 1, 1, k)
        fr["s:bag"] = (1, 1, 1, 1 - ease(clamp((x - .04) / .14)))
        if x > 0:
            sq = math.sin(clamp(x / .42) * math.pi) * (1 - clamp(x / .42))
            fr["b:sack"] = {"scale": (1 + .05 * sq, 1 - .06 * sq)}

    def peek(fr, t, t0, slots=((1, 0), (0, -1), (2, 1)), height=80, spread=38, gap=.2, wiggle=1.0, tilt=12):
        """presents rise out of the mouth one after another and settle, peeking out"""
        for k, (gi, side) in enumerate(slots):
            x = t - t0 - gap * k
            if x < 0:
                continue
            p = out_back(clamp(x / .42), 1.8)
            settle = (4 * math.sin((x - .42) * 8) * math.exp(-(x - .42) * 3) * wiggle) if x > .42 else 0
            h = height - 14 * abs(side)
            fr[f"b:gift{gi}"] = {"translate": (side * spread * p, h * p + settle),
                                 "rotate": -side * tilt * p + (2.5 * math.sin(x * 6 + k) * wiggle if x > .42 else 0)}
            fr[f"s:gift{gi}"] = (1, 1, 1, 1)
            si = k
            fr[f"b:st{si}"] = {"translate": (mcx - 160 + side * spread + 10, 160 - my0 + 12), "scale": (.8 * bump(x, .25, .7),) * 2, "rotate": 120 * x}
            fr[f"s:st{si}"] = (1, 1, .85, bump(x, .25, .7))

    def explode(fr, t, t0, style, seed, n_gifts=3):
        x = t - t0
        if x < 0:
            hide(fr, [f"ws{i}" for i in range(len(pieces))])
            return
        hide(fr, ["bag", "patch", "text"] + OPEN)
        shard_fly(fr, t, t0, pieces, "ws", spread=1.2, fall=.8, life=.8, seed=seed)
        for gi in range(4):
            b = fr.setdefault(f"b:gift{gi}", {})
            tx, ty = b.get("translate", (0, 0))
            d = (-1, 0, 1, .5)[gi] if gi < 4 else 0
            b["translate"] = (tx + d * 220 * x, ty + 340 * x + .5 * G * x * x)
            b["rotate"] = b.get("rotate", 0) + (d or .6) * 420 * x
            if f"s:gift{gi}" in fr:
                fr[f"s:gift{gi}"] = (1, 1, 1, clamp(1 - (x - .35) / .3))
        fr["s:glow"] = (*col, .9 * (1 - ease(x / .4)))
        boom(fr, t, t0, style, col, 130, seed)

    def text_shine(fr, t, t0):
        fr["b:shine"] = {"translate": (keyed(t, [(t0, -90), (t0 + .45, 90)], ease), 0), "rotate": -22}
        fr["s:shine"] = (1, 1, 1, .9 * bump(t, t0, t0 + .45))

    def v1(t):   # shine on the patch, untie, open, three presents peek, frame shards
        fr = {}
        grow(fr, t)
        text_shine(fr, t, .25)
        untie(fr, t, .55)
        open_neck(fr, t, .85)
        peek(fr, t, 1.05)
        explode(fr, t, 2.45, "shatter", 1)
        return fr

    def v2(t):   # the sack jiggles, the rope flies off, presents jump up high, firework
        fr = {}
        grow(fr, t)
        fr["b:body"]["rotate"] = 6 * math.sin(t * 22) * bump(t, .3, .75)
        untie(fr, t, .6, 1)
        open_neck(fr, t, .85)
        peek(fr, t, 1.0, height=92, gap=.12, wiggle=1.6)
        explode(fr, t, 2.3, "firework", 2)
        return fr

    def v3(t):   # one present at a time, slow and cosy, snow puff and confetti
        fr = {}
        grow(fr, t, 1.12)
        text_shine(fr, t, .3)
        untie(fr, t, .6)
        open_neck(fr, t, .9)
        peek(fr, t, 1.1, slots=((0, -1), (1, 0), (2, 1)), height=76, gap=.32, wiggle=.6, tilt=8)
        explode(fr, t, 2.65, "puff", 3)
        return fr

    def v4(t):   # the presents push out and the sack bulges, four of them, glitter
        fr = {}
        grow(fr, t)
        untie(fr, t, .5, 1)
        open_neck(fr, t, .78)
        peek(fr, t, .95, slots=((1, -.35), (3, .35), (0, -1.1), (2, 1.1)), height=84, spread=36, gap=.14)
        inf = bump(t, .95, 2.4)
        sc = fr["b:body"]["scale"]
        fr["b:body"]["scale"] = (sc[0] * (1 + .05 * inf), sc[1] * (1 + .025 * inf))
        explode(fr, t, 2.4, "glitter", 4)
        return fr

    def v5(t):   # the richest: rays, sparkle rain, four presents, gold coins
        fr = {}
        grow(fr, t)
        text_shine(fr, t, .25)
        fr["b:rays"] = {"rotate": -30 * t, "scale": ((.55 + .7 * out_cubic((t - .3) / .6)),) * 2}
        fr["s:rays"] = (*col, .85 * bump(t, .3, 2.9))
        untie(fr, t, .55, 1)
        open_neck(fr, t, .82)
        peek(fr, t, 1.0, slots=((1, -.35), (3, .35), (0, -1.1), (2, 1.1)), height=88, gap=.16, wiggle=1.2)
        for i in range(4, N_STAR):
            st = 1.4 + .15 * i
            x = t - st
            fr[f"b:st{i}"] = {"translate": (-110 + 44 * (i - 4), 150 - 140 * clamp(x / 1.2)), "scale": (.5 * bump(x, 0, 1.2),) * 2, "rotate": 160 * x}
            fr[f"s:st{i}"] = (1, .95, .7, bump(x, 0, 1.2))
        explode(fr, t, 2.8, "gold", 5)
        return fr

    def idle(t):
        """4 s loop while the WILD sits on the grid: the sack breathes on its foot, the rope ends
        sway, a light runs over the patch, the glow breathes"""
        fr = {}
        b = math.sin(TAU * t / 2.0)
        fr["b:sack"] = {"scale": (1 - .012 * b, 1 + .018 * b)}
        sw = math.sin(TAU * t / 4.0)
        fr["b:rope_l"] = {"rotate": 3 * sw}
        fr["b:rope_r"] = {"rotate": -3 * sw}
        fr["s:glow"] = (*col, .22 + .14 * (1 - math.cos(TAU * t / 4.0)) / 2)
        text_shine(fr, t, 1.4)
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", {1: 3.4, 2: 3.25, 3: 3.6, 4: 3.35, 5: 3.8}[i], f)
    rig.clip("idle", 4.0, idle)
    rig.write(OUT / code)


# ================================================================== rocket ====
FUSE = [(247, 196), (238, 204), (226, 208), (214, 206), (206, 202)]


def fuse_at(p):
    p = clamp(p) * (len(FUSE) - 1)
    i = min(int(p), len(FUSE) - 2)
    k = p - i
    a, b = FUSE[i], FUSE[i + 1]
    return tile_xy((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))


def build_bomb():
    code = "bomb"
    col = (1.0, .55, .15)
    rig = Rig(code)
    fx_kit(rig)
    rocket = split_rocket(load("bomb"))
    rig.bone("body")
    fx_back(rig)
    rig.region("glow", glow_of(rocket, 40, 14)[0], crop=False)
    rig.slot("glow", "body", {"glow": ("glow", (0, 0), 1)}, "glow", (*col, 0), "additive")
    rig.part("rocket", rocket, "body")
    rig.region("white", white_of(rocket))
    rig.slot("hot", "body", {"hot": ("white", tile_xy(((bbox(rocket)[0] + bbox(rocket)[2]) / 2, (bbox(rocket)[1] + bbox(rocket)[3]) / 2)), 1)}, "hot", (1, .6, .3, 0), "additive")
    rig.bone("spark", "body", fuse_at(0))
    rig.fx("spark_glow", "spark", "fx_soft", .55, color=(1, .75, .3, .9))
    rig.fx("spark", "spark", "fx_star", .42, color=(1, .95, .8, 1))
    N_EM = 8
    for i in range(N_EM):
        rig.bone(f"em{i}", "body", fuse_at(0))
        rig.fx(f"em{i}", f"em{i}", "fx_spark", .35)
    pieces, _ = shards_of(rocket, 11, 31)
    for i, (p, c) in enumerate(pieces):
        rig.bone(f"rs{i}", "body", tile_xy(c))
        cc = rig.region(f"rs{i}", p)
        rig.slot(f"rs{i}", f"rs{i}", {f"rs{i}": (f"rs{i}", tile_xy(cc), 1)}, f"rs{i}", (1, 1, 1, 0))
    fx_front(rig)
    f0 = fuse_at(0)

    def burn(fr, t, t0, dur, flicker=1.0):
        p = clamp((t - t0) / dur)
        x, y = fuse_at(p)
        fr["b:spark"] = {"translate": (x - f0[0], y - f0[1]), "rotate": 900 * t, "scale": ((1 + .35 * math.sin(t * 47) * flicker),) * 2}
        for i in range(N_EM):   # embers flicking off the burning point
            ph = (t * 3.2 + i / N_EM) % 1
            a = TAU * (i * .29) + 1.2
            fr[f"b:em{i}"] = {"translate": (x - f0[0] + 70 * ph * math.cos(a), y - f0[1] + 60 * ph * math.sin(a) + .5 * G * .4 * ph * ph * .2), "scale": ((1 - ph) * .9,) * 2}
            fr[f"s:em{i}"] = (1, .8, .4, (1 - ph) * (1 if p < 1 else 0))
        if p >= 1:
            hide(fr, ["spark", "spark_glow"])
        return p

    def pulse(fr, t, t0, t1, amp=.06, base=1.0, shake=2.0):
        x = t - t0
        if x < 0:
            return
        k = clamp(x / (t1 - t0))
        freq = 3 + 7 * k
        s = base * (1 + amp * (.5 - .5 * math.cos(TAU * freq * x / 2)))
        fr["b:body"] = {"scale": (s, s), "rotate": shake * noise(t, 2) * (.4 + k), "translate": (shake * noise(t, 5) * k, 0)}
        fr["s:glow"] = (*col, .35 + .5 * k * (.5 + .5 * math.sin(TAU * freq * x)))
        fr["s:hot"] = (1, .6, .3, .35 * k * (.5 + .5 * math.sin(TAU * freq * x)))

    def explode(fr, t, t0, style, seed):
        x = t - t0
        if x < 0:
            hide(fr, [f"rs{i}" for i in range(len(pieces))])
            return
        hide(fr, ["rocket", "hot", "spark", "spark_glow"])
        shard_fly(fr, t, t0, pieces, "rs", spread=1.5, fall=.7, life=.8, seed=seed)
        fr["s:glow"] = (*col, .9 * (1 - ease(x / .3)))
        boom(fr, t, t0, style, col, 140, seed)

    def v1(t):
        fr = {}
        burn(fr, t, .15, 1.3)
        pulse(fr, t, .1, 1.5)
        explode(fr, t, 1.55, "shatter", 1)
        return fr

    def v2(t):
        fr = {}
        burn(fr, t, .1, 1.1, 1.4)
        pulse(fr, t, .1, 1.3, .08, shake=3)
        explode(fr, t, 1.35, "firework", 2)
        return fr

    def v3(t):   # a hiss and a big smoky bang
        fr = {}
        burn(fr, t, .2, 1.4)
        pulse(fr, t, .2, 1.65, .05)
        if t > 1.4:
            for i in range(3):
                x = t - 1.4
                fr[f"b:sm{i}"] = {"translate": (fuse_at(1)[0] + 10 * i, fuse_at(1)[1] + 30 * x), "scale": (.3 + .3 * x,) * 2}
                fr[f"s:sm{i}"] = (.9, .9, .9, .4 * bump(x, 0, .3))
        explode(fr, t, 1.7, "puff", 3)
        return fr

    def v4(t):   # the rocket lifts off a little before it bursts into glitter
        fr = {}
        burn(fr, t, .1, 1.2)
        pulse(fr, t, .1, 1.3)
        x = t - 1.3
        if x > 0:
            b = fr.setdefault("b:body", {})
            b["translate"] = (-40 * ease(x / .35), 70 * in_cubic(x / .35))
            b["rotate"] = 8 * math.sin(x * 50)
        explode(fr, t, 1.65, "glitter", 4)
        return fr

    def v5(t):   # the richest: rays, a white-hot flash, gold coins
        fr = {}
        burn(fr, t, .15, 1.35, 1.4)
        pulse(fr, t, .1, 1.6, .07, shake=2.5)
        fr["b:rays"] = {"rotate": 40 * t, "scale": ((.4 + .7 * ease((t - .6) / 1.0)),) * 2}
        fr["s:rays"] = (*col, .8 * clamp((t - .6) / .6) * (1 - clamp((t - 1.9) / .3)))
        fr["s:hot"] = (1, .9, .7, .8 * bump(t, 1.45, 1.7))
        explode(fr, t, 1.7, "gold", 5)
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", {1: 2.6, 2: 2.45, 3: 2.75, 4: 2.7, 5: 2.8}[i], f)
    rig.write(OUT / code)


# ================================================================= scatter ====
def split_unicorn(uni):
    """the bust as two layers: head (hat, mane, face, neck) and the fur collar with the red
    shoulders. The neck is extended ~30 px down under the collar so the head can nod and tilt
    around the neck without opening a gap at the seam."""
    rgb, a = uni[..., :3], uni[..., 3]
    yy, xx = np.mgrid[0:T, 0:T]
    mx, mn = rgb.max(-1), rgb.min(-1)
    fur = (mn > 170) & ((mx - mn) < 70) & (a > 100) & (yy > 180)
    red = (rgb[..., 0] > 150) & (rgb[..., 1] < 90) & (yy > 215) & (a > 100)
    m = cv2.morphologyEx((fur | red).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 300:
            keep[lab == i] = 1
    top = np.where(keep.any(0), keep.argmax(0), T)
    coll = (yy >= top[None, :]) & (a > 10)
    coll = cv2.morphologyEx(coll.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    collar = uni.copy()
    collar[..., 3] *= coll
    head = uni.copy()
    head[..., 3] *= ~coll
    # extend the neck under the collar
    has = (head[..., 3] > 200)
    band = coll & (yy < top[None, :] + 30)
    cols = np.zeros(T, bool)
    for x in range(T):
        y = top[x]
        if 0 < y < T and has[max(0, y - 3):y, x].all():
            cols[x] = True
    band &= cols[None, :]
    rgb8 = np.ascontiguousarray(np.clip(head[..., :3], 0, 255).astype(np.uint8)[..., ::-1])
    hole = (band | (head[..., 3] < 200)).astype(np.uint8) * 255
    fill = cv2.inpaint(rgb8, hole, 9, cv2.INPAINT_TELEA)[..., ::-1].astype(np.float32)
    head[..., :3] = np.where(band[..., None], fill * .9, head[..., :3])
    head[..., 3] = np.where(band, 255, head[..., 3])
    return head, collar


def build_scatter():
    """the Santa-unicorn as a little character: the head moves on the neck under the fur collar
    (nods, tilts, laughs), the face switches to a grin / a wink, a thumbs-up comes up from under
    the plate. Richest of all, no explosion."""
    code = "scatter"
    col = (1.0, .72, .2)
    rig = Rig(code)
    fx_kit(rig)
    sun, uni, rib, txt = (load(f"scatter_{n}") for n in ("sun", "unicorn", "ribbon", "text"))
    head, collar = split_unicorn(uni)
    rig.bone("body")
    rig.bone("sun", "body", tile_xy((165, 161)))
    fx_back(rig)
    rig.region("halo", soft(256, 1.4))
    rig.slot("halo", "sun", {"halo": ("halo", rig.world["sun"], 400 / 256)}, "halo", (*col, 0), "additive")
    rig.part("sun", sun, "sun")
    rig.bone("uni", "body", tile_xy((160, 250)))        # the bust, pivot at the plate
    rig.bone("head", "uni", tile_xy((168, 206)))        # neck pivot, just under the collar line
    rig.part("head", head, "head")
    rig.part("face_grin", load("scatter_face_grin"), "head", visible=False)
    rig.part("face_wink", load("scatter_face_wink"), "head", visible=False)
    rig.part("collar", collar, "uni")
    cc = rig.region("uni_w", white_of(uni))
    rig.slot("uni_flash", "uni", {"uni_flash": ("uni_w", tile_xy(cc), 1)}, "uni_flash", (1, 1, 1, 0), "additive")
    # the thumbs-up hand comes up from UNDER the plate, right of the snout; the cut sleeve end
    # never leaves the plate
    hand = load("scatter_hand")
    HS = .86
    hh, hw = hand.shape[0] * HS, hand.shape[1] * HS
    HX0, HTOP, HRISE = 236, 232, 106
    rig.bone("hand", "body", tile_xy((HX0 + hw / 2, HTOP + hh)))   # wrist pivot = bottom centre
    rig.region("hand", hand)
    PLATE_END, PLATE_TOP_R, PLATE_BOT = 278, 224, 288
    poly = [(110, -160), (420, -160), (420, PLATE_TOP_R), (PLATE_END, PLATE_TOP_R), (PLATE_END, PLATE_BOT), (110, PLATE_BOT)]
    bw = rig.world["body"]
    verts = []
    for px, py in poly[::-1]:
        x, y = tile_xy((px, py))
        verts += [round(x - bw[0], 1), round(y - bw[1], 1)]
    rig.slots.append({"name": "hand_clip", "bone": "body", "attachment": "hand_clip"})
    rig.atts["hand_clip"] = {"hand_clip": {"type": "clipping", "end": "hand", "vertexCount": len(poly), "vertices": verts}}
    rig.setup["hand_clip"] = "ffffffff"
    rig.setup_att["hand_clip"] = "hand_clip"
    rig.slot("hand", "hand", {"hand": ("hand", (rig.world["hand"][0], rig.world["hand"][1] + hh / 2), HS)}, "hand", (1, 1, 1, 0))
    rig.bone("rib", "body", tile_xy((162, 252)))
    rig.part("ribbon", rib, "rib")
    rig.part("text", txt, "rib")
    rig.clip_to("shine_clip", rib, "rib", "shine")
    rig.fx("shine", "rib", "fx_shine", .4)
    rig.clip_to("uni_clip", uni, "uni", "uni_shine")
    rig.fx("uni_shine", "uni", "fx_shine", .7)
    N_RB = 6
    for i in range(N_RB):
        rig.bone(f"ob{i}")
        rig.fx(f"ob{i}", f"ob{i}", "fx_soft", .28)
    fx_front(rig)
    RAINBOW = [(1, .3, .3), (1, .65, .2), (1, .95, .3), (.4, 1, .45), (.35, .7, 1), (.75, .45, 1)]
    END = 3.1

    # ---- the character's body language -------------------------------------------------
    def life(fr, t, amp=1.0):
        """idle: slow breathing in the shoulders, the head floats a touch"""
        br = math.sin(TAU * t / 1.6)
        fr["b:uni"] = {"scale": (1 + .006 * br * amp, 1 + .012 * br * amp)}
        fr["b:head"] = {"rotate": 1.2 * amp * math.sin(TAU * t / 2.3 + .7), "translate": (0, 1.2 * amp * br)}

    def add(fr, bone, rot=0.0, tr=(0.0, 0.0), sc=None):
        b = fr.setdefault(f"b:{bone}", {})
        b["rotate"] = b.get("rotate", 0) + rot
        x, y = b.get("translate", (0, 0))
        b["translate"] = (x + tr[0], y + tr[1])
        if sc:
            ox, oy = b.get("scale", (1, 1))
            b["scale"] = (ox * sc[0], oy * sc[1])

    def face(fr, t, kind, t0, t1, fade=.06):
        k = clamp((t - t0) / fade) * clamp((t1 - t) / fade)
        if k > 0:
            fr[f"s:face_{kind}"] = (1, 1, 1, k)

    def laugh(fr, t, t0, t1, amp=1.0):
        """grin + the head bobs with the laugh (quick, decaying), shoulders hop a little"""
        face(fr, t, "grin", t0, t1)
        if t0 <= t <= t1:
            x = t - t0
            env = clamp(x / .12) * clamp((t1 - t) / .25)
            bob = abs(math.sin(x * 15)) * env
            add(fr, "head", rot=-3 * amp * env + 1.5 * amp * math.sin(x * 15) * env, tr=(0, 4 * amp * bob))
            add(fr, "uni", tr=(0, 2 * amp * bob))

    def wink(fr, t, t0, dur=.55, amp=1.0):
        """a cheeky wink: the head dips and tilts toward the winking eye, then comes back"""
        face(fr, t, "wink", t0, t0 + dur)
        x = t - t0
        if -0.12 <= x <= dur + .2:
            k = bump(x, -.1, dur + .2)
            add(fr, "head", rot=-7 * amp * k, tr=(3 * amp * k, -3 * amp * k))

    def nod(fr, t, t0, amp=1.0):
        x = t - t0
        if 0 <= x <= .6:
            add(fr, "head", rot=0, tr=(0, -6 * amp * math.sin(math.pi * x / .3) * (x < .3) - 3 * amp * math.sin(math.pi * (x - .3) / .3) * (x >= .3)))

    def look(fr, t, t0, t1, side):
        """turn the head to look to one side and back (a tilt + a shift; flat art, no fake 3D)"""
        k = ease(clamp((t - t0) / .25)) * (1 - ease(clamp((t - t1 + .25) / .25)))
        add(fr, "head", rot=side * 6 * k, tr=(-side * 4 * k, 1 * k))

    def thumb(fr, t, t0, t1, pump=1.0):
        x = t - t0
        if x < 0 or t > t1 + .35:
            return
        up = out_back(clamp(x / .36), 1.5) * (1 - in_cubic(clamp((t - t1) / .34)))
        rise = HRISE * min(up, 1.04)
        wob = pump * 5 * math.sin((x - .36) * 13) * math.exp(-(x - .36) * 2.2) if x > .36 else 0
        # a slanted path: low down the hand sits further left, under the plate's body, and only
        # slides right over the plate's end once the fist is above its top edge; so the clip
        # line beyond the plate's end never cuts through the hand on the way in or out
        sl = clamp((up - .55) / .45) ** .7
        fr["b:hand"] = {"translate": (-70 * (1 - sl), rise), "rotate": 12 * (1 - sl) + wob}
        fr["s:hand"] = (1, 1, 1, 1 if up > .01 else 0)
        if x > .3:
            i = N_STAR - 1
            fr[f"b:st{i}"] = {"translate": (HX0 + 55 - 160, 160 - HTOP + rise + 4), "scale": (.9 * bump(x, .3, .75),) * 2, "rotate": 140 * x}
            fr[f"s:st{i}"] = (1, 1, .85, bump(x, .3, .75))
        # he leans into it
        add(fr, "head", rot=-3 * bump(x, .1, t1 - t0), tr=(2 * bump(x, .1, t1 - t0), 0))

    # ---- the stage around him ---------------------------------------------------------
    def sun_spin(fr, t, speed=60, boost=.2):
        k = bump(t, 0, END)
        fr["b:sun"] = {"rotate": -speed * t * (1 - ease((t - END + .5) / .5)), "scale": (1 + boost * k,) * 2}
        fr["s:halo"] = (*col, .8 * k)

    def rays(fr, t, t0, t1, c=col):
        fr["b:rays"] = {"rotate": 30 * t, "scale": ((.6 + .8 * out_cubic((t - t0) / .5)),) * 2}
        fr["s:rays"] = (*c, .9 * bump(t, t0, t1))

    def lift(fr, t, s=1.12, y=10):
        """the whole symbol comes forward a little at the start and settles back at the end"""
        k = keyed(t, [(0, 0), (.3, 1.06), (.45, 1), (END - .45, 1), (END - .1, 0)], ease)
        add(fr, "body", tr=(0, y * k), sc=(1 + (s - 1) * k,) * 2)

    def shine(fr, t, t0, bone="shine"):
        fr[f"b:{bone}"] = {"translate": (keyed(t, [(t0, -110), (t0 + .45, 110)], ease), 0), "rotate": -20}
        fr[f"s:{bone}"] = (1, 1, 1, .9 * bump(t, t0, t0 + .45))

    def twinkles(fr, t, t0, t1, R=150, skip=1):
        for i in range(N_STAR - skip):
            st = t0 + (t1 - t0) * i / N_STAR
            p = bump(t, st, st + .5)
            a = TAU * i / N_STAR + 1
            fr[f"b:st{i}"] = {"translate": (R * math.cos(a), R * math.sin(a)), "scale": (.7 * p,) * 2, "rotate": 160 * t}
            fr[f"s:st{i}"] = (1, .95, .75, p)

    def coins(fr, t, t0):
        """coins fountain out of both ends of the plate, away from his face"""
        for i in range(N_COIN):
            x = t - t0 - .07 * i
            if x <= 0:
                continue
            side = -1 if i % 2 else 1
            a = math.radians(62 + 14 * (i // 2))
            v = 520
            fr[f"b:coin{i}"] = {"translate": (side * (118 + v * x * math.cos(a) * .7), -78 + v * x * math.sin(a) + .5 * G * 1.25 * x * x),
                                "rotate": 380 * x * side, "scale": (1, .35 + .65 * abs(math.cos(x * 9 + i)))}
            fr[f"s:coin{i}"] = (1, 1, 1, clamp(1 - (x - .75) / .3))

    # 1 — showtime: he leans in with a grin, winks at you and gives a thumbs up; rays, coins
    def v1(t):
        fr = {}
        sun_spin(fr, t)
        rays(fr, t, .2, 2.9)
        lift(fr, t)
        life(fr, t)
        laugh(fr, t, .35, 1.2, .8)
        wink(fr, t, 1.3)
        thumb(fr, t, 1.3, 2.4)
        fr["s:uni_flash"] = (1, 1, 1, .35 * bump(t, .25, .55))
        shine(fr, t, .7)
        twinkles(fr, t, .5, 2.4)
        coins(fr, t, 1.45)
        return fr

    # 2 — the belly laugh: big laughing bobs, ribbon wobbles with it, confetti, a wink at the end
    def v2(t):
        fr = {}
        sun_spin(fr, t, 40)
        lift(fr, t, 1.1, 8)
        life(fr, t)
        laugh(fr, t, .2, 1.6, 1.5)
        x = t - .2
        if 0 < x < 1.4:
            fr["b:rib"] = {"rotate": 3 * math.sin(x * 15) * clamp((1.4 - x) / .3), "scale": (1.04,) * 2}
        wink(fr, t, 1.85)
        for i in range(N_CONF):
            st = .3 + .09 * i
            x = t - st
            p = clamp(x / 1.6)
            fr[f"b:cf{i}"] = {"translate": ((-1.1 + .2 * i) * 120 + 16 * math.sin(i * 2.3 + t * 5), 200 - 400 * p), "rotate": 420 * p * (1 if i % 2 else -1), "scale": (1, abs(math.cos(t * 7 + i)) + .1)}
            fr[f"s:cf{i}"] = (1, 1, 1, (1 if p < .85 else (1 - p) / .15) if x > 0 else 0)
        shine(fr, t, 2.2)
        return fr

    # 3 — rainbow magic: orbs circle him, he follows them with his eyes and head, then winks
    def v3(t):
        fr = {}
        sun_spin(fr, t, 80, .25)
        lift(fr, t)
        life(fr, t)
        look(fr, t, .35, 1.0, 1)
        look(fr, t, 1.0, 1.65, -1)
        wink(fr, t, 1.75)
        laugh(fr, t, 2.3, 2.85, .6)
        for i in range(N_RB):
            a = TAU * i / N_RB + 3.2 * t
            on = bump(t, .3, 2.8)
            fr[f"b:ob{i}"] = {"translate": (135 * math.cos(a), 30 + 70 * math.sin(a)), "scale": (1 + .3 * math.sin(t * 8 + i),) * 2}
            fr[f"s:ob{i}"] = (*RAINBOW[i], .95 * on)
        twinkles(fr, t, .6, 2.5, 165)
        shine(fr, t, 1.9, "uni_shine")
        return fr

    # 4 — the big reveal: everything comes forward with a flash and god rays, wide grin + thumbs up
    def v4(t):
        fr = {}
        sun_spin(fr, t, 50, .3)
        lift(fr, t, 1.2, 12)
        life(fr, t)
        fr["s:flash"] = (1, 1, 1, .8 * bump(t, .25, .55))
        fr["b:flash"] = {"scale": (1.3,) * 2}
        rays(fr, t, .3, 2.8, (1, .95, .7))
        fr["b:ring1"] = {"scale": (.4 + 1.6 * out_cubic((t - .3) / .6),) * 2}
        fr["s:ring1"] = (1, .9, .6, .9 * (1 - ease((t - .32) / .55)) if t > .3 else 0)
        laugh(fr, t, .45, 2.4, .7)
        nod(fr, t, .95)
        thumb(fr, t, .85, 2.4)
        for i in range(N_SPARK):
            st = .6 + .1 * i
            x = t - st
            p = clamp(x / 1.0)
            fr[f"b:sp{i}"] = {"translate": ((-1 + 2 * ((i * 7) % 16) / 15) * 150, 190 - 380 * p), "scale": (.6 * bump(x, 0, 1.0),) * 2}
            fr[f"s:sp{i}"] = (1, .9, .55, bump(x, 0, 1.0))
        shine(fr, t, 1.6)
        return fr

    # 5 — the party: laughs, shakes his head to the beat, winks with a pumping thumbs up, fireworks, coins
    def v5(t):
        fr = {}
        sun_spin(fr, t, 70, .25)
        rays(fr, t, .3, 2.9)
        lift(fr, t, 1.14, 10)
        life(fr, t)
        laugh(fr, t, .3, 1.35, 1.1)
        x = t - .3
        if 0 < x < 1.05:
            add(fr, "head", rot=5 * math.sin(x * 11) * clamp((1.05 - x) / .2) * clamp(x / .15))
        wink(fr, t, 1.45)
        thumb(fr, t, 1.45, 2.5, 1.5)
        bursts = [(.5, (-130, 120)), (.9, (130, 105)), (1.3, (-135, 10)), (1.7, (-60, 150))]
        for bi, (t0, (bx, by)) in enumerate(bursts):
            xx = t - t0
            for j in range(4):
                i = bi * 4 + j
                a = TAU * j / 4 + bi
                p = out_cubic(xx / .5)
                fr[f"b:sp{i}"] = {"translate": (bx + 50 * p * math.cos(a), by + 50 * p * math.sin(a)), "scale": (.8 * (1 - p) + .1,) * 2}
                fr[f"s:sp{i}"] = (*RAINBOW[i % 6], (1 - p) if xx > 0 else 0)
        coins(fr, t, 1.6)
        shine(fr, t, 2.2)
        return fr

    def idle(t):
        """4 s loop while the SCATTER sits on the grid: he breathes, the head floats, a quick
        wink, the sun behind him rocks a little, a light runs over the ribbon"""
        fr = {}
        br = math.sin(TAU * t / 2.0)
        fr["b:uni"] = {"scale": (1 + .006 * br, 1 + .012 * br)}
        fr["b:head"] = {"rotate": 1.4 * math.sin(TAU * t / 4.0 + .7), "translate": (0, 1.2 * br)}
        wink(fr, t, 2.5, dur=.42, amp=.6)
        fr["b:sun"] = {"rotate": 5 * math.sin(TAU * t / 4.0)}
        fr["s:halo"] = (*col, .25 + .2 * (1 - math.cos(TAU * t / 4.0)) / 2)
        shine(fr, t, 1.0)
        return fr

    def landing(t):
        """0.5 s right after the SCATTER stops: a soft squash on touchdown, the halo flares and a
        thin ring goes out; ends on the setup pose, so it mixes into 'idle' / 'win'"""
        sx, sy = keyed(t, [(0, (1, 1)), (.07, (1.08, .9)), (.2, (.96, 1.05)), (.32, (1.02, .98)), (.45, (1, 1))], ease)
        fr = {"b:body": {"scale": (sx, sy), "translate": (0, keyed(t, [(0, 0), (.07, -6), (.2, 3), (.32, 0)], ease))},
              "s:halo": (*col, .55 * bump(t, .04, .5)),
              "b:ring1": {"scale": (.4 + .9 * out_cubic((t - .05) / .4),) * 2},
              "s:ring1": (1, .9, .6, .6 * (1 - ease((t - .05) / .4)) if t > .05 else 0)}
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", END, f)
    rig.clip("idle", 4.0, idle)
    rig.clip("landing", .5, landing)
    rig.write(OUT / code)


# ============================================================= multipliers ====
def build_multiplier(code):
    col = (.55, 1.0, .25)
    rig = Rig(code)
    fx_kit(rig)
    img = np.array(Image.open(GAME / f"symbols/{code}.png").convert("RGBA")).astype(np.float32)
    rig.bone("body")
    fx_back(rig)
    rig.region("glow", glow_of(img, 40, 14, 2.2)[0], crop=False)
    rig.slot("glow", "body", {"glow": ("glow", (0, 0), 1)}, "glow", (*col, 0), "additive")
    for g in range(3):
        rig.bone(f"echo{g}", "body")
    rig.region("white", white_of(img))
    for g in range(3):
        cc = bbox(img)
        cen = tile_xy(((cc[0] + cc[2]) / 2, (cc[1] + cc[3]) / 2))
        rig.slot(f"echo{g}", f"echo{g}", {f"echo{g}": ("white", cen, 1)}, f"echo{g}", (*col, 0), "additive")
    rig.part("num", img, "body")
    cc = bbox(img)
    rig.slot("hot", "body", {"hot": ("white", tile_xy(((cc[0] + cc[2]) / 2, (cc[1] + cc[3]) / 2)), 1)}, "hot", (1, 1, 1, 0), "additive")
    rig.clip_to("shine_clip", img, "body", "shine")
    rig.fx("shine", "body", "fx_shine", .5)
    fx_front(rig)
    lite = (.85, 1, .7)

    def shine(fr, t, t0):
        fr["b:shine"] = {"translate": (keyed(t, [(t0, -90), (t0 + .4, 90)], ease), 0), "rotate": -20}
        fr["s:shine"] = (1, 1, 1, .9 * bump(t, t0, t0 + .4))

    def v1(t):   # punch + glow + shine
        s = keyed(t, [(0, 1), (.12, .9), (.3, 1.35), (.45, 1.2), (1.3, 1.22), (1.7, 1)], ease)
        fr = {"b:body": {"scale": (s, s)}, "s:glow": (*col, .9 * bump(t, .15, 1.7)), "s:hot": (1, 1, 1, .6 * bump(t, .26, .42))}
        shine(fr, t, .5)
        return fr

    def v2(t):   # a coin-like 3D flip
        e = ease((t - .15) / .8)
        sx = abs(math.cos(TAU * e)) if .15 < t < .95 else 1
        s = keyed(t, [(0, 1), (.15, 1.25), (1.3, 1.25), (1.7, 1)], ease)
        fr = {"b:body": {"scale": (s * max(.06, sx), s)}, "s:num": (.65 + .35 * sx,) * 3 + (1,), "s:glow": (*col, .85 * bump(t, .1, 1.7))}
        shine(fr, t, 1.0)
        return fr

    def v3(t):   # electric jitter, echoes, ring
        j = 7 * bump(t, .05, .6)
        s = keyed(t, [(0, 1), (.55, 1.1), (.65, 1.32), (.8, 1.2), (1.3, 1.2), (1.7, 1)], ease)
        fr = {"b:body": {"scale": (s, s), "translate": (j * noise(t, 1), j * noise(t, 2))}, "s:glow": (*col, .9 * bump(t, .05, 1.7)),
              "b:ring1": {"scale": (.3 + 1.3 * out_cubic((t - .62) / .5),) * 2}, "s:ring1": (*lite, .9 * (1 - ease((t - .64) / .45)) if t > .62 else 0)}
        for g in range(3):
            p = out_cubic((t - .62 - g * .05) / .5)
            fr[f"b:echo{g}"] = {"scale": (1 + .6 * p,) * 2}
            fr[f"s:echo{g}"] = (*col, .5 * (1 - p) if t > .62 + g * .05 else 0)
        return fr

    def v4(t):   # rises and slams down with a shock ring and dust stars
        y = keyed(t, [(0, 0), (.1, -6), (.4, 40), (.55, 44), (.66, 0)], ease) if t < .66 else 0
        sx, sy = keyed(t, [(0, (1, 1)), (.1, (1.15, .85)), (.4, (.92, 1.12)), (.66, (1.25, .8)), (.8, (1.05, 1.08)), (.95, (1.15, 1.15)), (1.35, (1.15, 1.15)), (1.7, (1, 1))], ease)
        fr = {"b:body": {"translate": (0, y), "scale": (sx, sy)}, "s:glow": (*col, .9 * bump(t, .6, 1.7)),
              "b:ring1": {"scale": (.3 + 1.3 * out_cubic((t - .66) / .5), .12 + .5 * out_cubic((t - .66) / .5)), "translate": (0, -60)},
              "s:ring1": (*lite, .9 * (1 - ease((t - .68) / .45)) if t > .66 else 0)}
        for i in range(6):
            x = t - .66
            side = 1 if i % 2 else -1
            p = clamp(x / .6)
            fr[f"b:st{i}"] = {"translate": (side * (40 + 80 * p) + side * 10 * i, -60 + 40 * p), "scale": (.5 * (1 - p),) * 2, "rotate": 200 * x}
            fr[f"s:st{i}"] = (*lite, (1 - p) if x > 0 else 0)
        return fr

    def v5(t):   # double heartbeat, then a star burst and rays
        beat = bump(t, .1, .32) + bump(t, .42, .64)
        s = 1 + .18 * beat + (.2 * ease((t - .7) / .15) * (1 - ease((t - 1.3) / .4)) if t > .7 else 0)
        fr = {"b:body": {"scale": (s, s)}, "s:glow": (*col, .5 * beat + .9 * bump(t, .7, 1.7)), "s:hot": (1, 1, 1, .5 * bump(t, .7, .85))}
        fr["b:rays"] = {"rotate": 40 * t, "scale": ((.4 + .5 * out_cubic((t - .7) / .4)),) * 2}
        fr["s:rays"] = (*lite, .8 * bump(t, .7, 1.7))
        for i in range(N_STAR):
            x = t - .72
            a = TAU * i / N_STAR
            p = out_cubic(x / .6)
            fr[f"b:st{i}"] = {"translate": (110 * p * math.cos(a), 110 * p * math.sin(a)), "scale": (.55 * (1 - p) + .1,) * 2, "rotate": 180 * x}
            fr[f"s:st{i}"] = (*lite, (1 - p) if x > 0 else 0)
        return fr

    for i, f in enumerate((v1, v2, v3, v4, v5), 1):
        rig.clip(f"win_{i}", 1.8, f)
    rig.write(OUT / code)


BUILDERS = {
    **{c: (lambda c=c: build_lp(c)) for c in LP},
    "hp_candy": build_candy, "hp_whiskey": build_whiskey, "hp_cookie": build_cookie,
    "wild": build_wild, "bomb": build_bomb, "scatter": build_scatter,
    **{f"x{n}": (lambda n=n: build_multiplier(f"x{n}")) for n in (2, 3, 5, 7, 9)},
}

if __name__ == "__main__":
    for code in sys.argv[1:] or list(BUILDERS):
        BUILDERS[code]()
