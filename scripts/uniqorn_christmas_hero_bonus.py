"""UNIQristmas: the bonus-level hero (Santa unicorn in the red velvet suit, cigar + whiskey) as Spine.

    python -I scripts/uniqorn_christmas_hero_bonus.py SRC_DIR

SRC_DIR = the designer's "бонусный экран отличающиеся картинки" folder: hero-bonus.psd (the hero
box, 656x586 = the SAME box as the base hero, with a nested 1254 canvas: armchair, its shadow and
the hero), hero-bonus.png (the hero alone, full res). Copies of the PSD layers go to
front/img/uniqorn-christmas/src/hero_bonus/.

The frame is the base hero's 2x box (1312x1172, origin centre) so herofx.js can swap the two
skeletons on the same canvas. The armchair and the floor shadows never move; the hero is ONE
weighted mesh (bones: hips, chest, head, the glass arm, the cigar arm, boots) — micro motion only,
the drawing itself is never bent (the user's rule for the base hero).
Clips:
    idle          6 s loop  breathing, head drift, boots sway, the cigar ember glowing, smoke curls
    win           2.4 s     a chuckle that bounces him in the chair, the glass lifted for a toast,
                            a puff of smoke, the ember flaring, sparkles at the glass; ends on idle
(the 'anticipation' clip is no longer exported — the client's set is idle + win, 2026-12-03;
 the faces swap as cuts, the grin's snout moved onto the drawing's snout)
Output: front/img/uniqorn-christmas/spine/hero_bonus/
"""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]


def _mod(name, file):
    s = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


sa = _mod("symanim", "uniqorn_christmas_symbol_anims.py")
ha = _mod("ha", "uniqorn_christmas_hero_art.py")
FACES = ROOT / "front/img/uniqorn-christmas/src/hero_bonus/faces"
BLINK_Y = 326                     # hero-bonus.png px: the blink patch ends here (above the snout)
SNOUT_OUT = ROOT / "front/img/uniqorn-christmas/src/snout/out"
# the faces were redrawn by ChatGPT from the hero on a white 1179 square (hero-bonus.png pasted at
# (0, 28)); only the area of the face that changed is kept, in hero-bonus.png px
FACE_BOX = (395, 165, 760, 545)   # (soft edges; the left side clears the ear)
OUT = ROOT / "front/img/uniqorn-christmas/spine/hero_bonus_s"   # straight-alpha atlas (2026-12-03); spine/hero_bonus = the old PMA one
KEEP = ROOT / "front/img/uniqorn-christmas/src/hero_bonus"
FW, FH = 1312, 1172
GRID = 22
TAU = math.tau
clamp, bump, ease, out_cubic = sa.clamp, sa.bump, sa.ease, sa.out_cubic


def fxy(p):
    return p[0] - FW / 2, FH / 2 - p[1]


sa.tile_xy = fxy

# hero-bonus.psd: box 656x586 <- Layer 110 (transform 14..631 x -22..595) <- 1254 canvas, where the
# hero sits at (126, 57) as 1071 px wide (hero-bonus.png is 1179). The frame is the box at 2x.
K1254 = 617 / 1254 * 2
O1254 = (14 * 2, -22 * 2)
HK = 1071 / 1179 * K1254
HO = (O1254[0] + 126 * K1254, O1254[1] + 57 * K1254)


def h2f(p):
    """hero-bonus.png px -> frame px"""
    return HO[0] + p[0] * HK, HO[1] + p[1] * HK


# zones on hero-bonus.png (px)
HEAD = [(150, 0), (720, 0), (735, 420), (640, 470), (470, 482), (330, 432), (150, 330)]
GLASS_ARM = [(0, 470), (265, 450), (405, 600), (385, 765), (150, 765), (0, 700)]
CIGAR_ARM = [(690, 380), (1060, 270), (1179, 320), (1155, 565), (900, 625), (720, 560)]
CHEST = [(230, 380), (870, 400), (950, 560), (905, 805), (300, 822), (200, 650)]
BOOT_L = [(40, 780), (335, 790), (365, 1000), (250, 1123), (40, 1100)]
BOOT_R = [(840, 780), (1155, 770), (1179, 1000), (1060, 1123), (865, 1060)]
JOINTS = {"root": (600, 950), "chest": (600, 790), "head": (480, 455), "arm_l": (255, 475),
          "arm_r": (790, 440), "foot_l": (290, 870), "foot_r": (925, 870)}
CIGAR_TIP = (1112, 334)
GLASS = (300, 600)


def rgba_im(im):
    return np.array(im.convert("RGBA")).astype(np.float32)


def place(canvas, im, x, y, k):
    """alpha-composite RGBA image `im` (PIL) scaled by k at (x, y) onto float canvas (straight alpha)"""
    w, h = max(1, round(im.width * k)), max(1, round(im.height * k))
    a = rgba_im(im.resize((w, h), Image.LANCZOS))
    X, Y = round(x), round(y)
    x0, y0 = max(0, X), max(0, Y)
    x1, y1 = min(FW, X + w), min(FH, Y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = a[y0 - Y:y1 - Y, x0 - X:x1 - X]
    d = canvas[y0:y1, x0:x1]
    sa_, da = s[..., 3:4] / 255, d[..., 3:4] / 255
    oa = sa_ + da * (1 - sa_)
    rgb = (s[..., :3] * sa_ + d[..., :3] * da * (1 - sa_)) / np.maximum(oa, 1e-6)
    canvas[y0:y1, x0:x1] = np.dstack([rgb, oa[..., 0] * 255])


def field(poly, blur):
    m = np.zeros((FH, FW), np.uint8)
    cv2.fillPoly(m, [np.int32([h2f(p) for p in poly])], 1)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), blur)


def glow_img(size, col, core=0.0):
    g = Image.radial_gradient("L").resize((size, size))
    a = g.point(lambda v: int(255 * max(0.0, 1 - v / 175) ** 2.0))
    im = Image.new("RGBA", (size, size), col + (0,))
    im.putalpha(a)
    arr = rgba_im(im)
    if core:
        c = Image.radial_gradient("L").resize((size, size)).point(lambda v: int(255 * max(0.0, 1 - v / (175 * core)) ** 2))
        arr[..., :3] = arr[..., :3] * (1 - np.asarray(c)[..., None] / 255) + 255 * np.asarray(c)[..., None] / 255
    return arr


def smoke_img(w=90, h=150, seed=0):
    rnd = np.random.default_rng(seed)
    m = Image.new("L", (w, h))
    from PIL import ImageDraw
    d = ImageDraw.Draw(m)
    for _ in range(10):
        cx, cy, r = rnd.uniform(.3, .7) * w, rnd.uniform(.25, .8) * h, rnd.uniform(.15, .3) * w
        d.ellipse([cx - r, cy - r * 1.3, cx + r, cy + r * 1.3], fill=int(rnd.uniform(90, 170)))
    m = m.filter(ImageFilter.GaussianBlur(w / 9))
    im = Image.new("RGBA", (w, h), (226, 222, 230, 0))
    im.putalpha(m)
    return rgba_im(im)


def star_img(size=96):
    m = Image.new("L", (size * 2, size * 2))
    from PIL import ImageDraw
    d = ImageDraw.Draw(m)
    c, t = size, size * .07
    d.polygon([(0, c), (c, c - t), (2 * c, c), (c, c + t)], fill=255)
    d.polygon([(c, 0), (c + t, c), (c, 2 * c), (c - t, c)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(size / 40)).resize((size, size), Image.LANCZOS)
    im = Image.new("RGBA", (size, size), (255, 236, 190, 0))
    im.putalpha(m)
    return rgba_im(im)



def _square(hero_png):
    hero_a = np.array(hero_png).astype(np.float32)
    sq = np.full((1179, 1179, 3), 255, np.float32)
    al_ = hero_a[..., 3:4] / 255
    sq[28:28 + hero_a.shape[0], :hero_a.shape[1]] = hero_a[..., :3] * al_ + 255 * (1 - al_)
    return hero_a, sq


def snout_shift(g, dx, dy, y0, y1, cx, rx, yb, ryb):
    """move the snout + mouth of a redraw by (dx, dy) (square px): full inside a soft box around
    them, nothing above y0 (the eyes), fading out sideways past rx from cx (the cheeks and the jaw
    outline stay) and below yb (the chin, the chain)"""
    h, w = g.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    k = np.clip((yy - y0) / (y1 - y0), 0, 1)
    k = k * k * (3 - 2 * k)
    k *= np.exp(-((xx - cx) / rx) ** 4) * np.exp(-(np.maximum(yy - yb, 0) / ryb) ** 4)
    return cv2.remap(g, xx - dx * k, yy - dy * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


# the grin's own snout came out ~24 px higher than the drawing's (nostrils at hero px (564, 338) /
# (655, 346) vs the drawing's (570, 362) / (656, 372)) — the nose jumped whenever the face swapped
# (2026-12-03); its snout and mouth are moved down onto the drawing's snout, the eyes, the cheeks
# and the jaw outline stay
GRIN_SHIFT = dict(dx=3.0, dy=24.0, y0=290, y1=355, cx=610, rx=170, yb=430, ryb=80)   # hero-bonus.png px


def face_patch(hero_png, path, keep_above=None, shift=None):
    """RGBA patch (hero-bonus.png coords) of the face of a ChatGPT redraw `path` (the hero on the
    1179 white square, at (0, 28)): ECC on the figure, then on the head; only what differs from the
    drawing, in a soft FACE_BOX, tone-matched, kept inside the designer's outline."""
    hero_a, sq = _square(hero_png)
    fx0, fy0, fx1, fy1 = FACE_BOX
    box = np.zeros((1179, 1179), bool)
    box[fy0 + 28:fy1 + 28, fx0:fx1] = True
    g = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    g = cv2.resize(g, (1179, 1179), interpolation=cv2.INTER_AREA)
    w = ha.ecc(sq, g, scale=.5)                                # whole-figure fit
    g = ha.warp_to(g, w, (1179, 1179))
    hm = cv2.dilate(box.astype(np.uint8), np.ones((61, 61), np.uint8)).astype(bool)
    w2 = ha.ecc(sq, g, mask=hm, scale=1.0)                     # then the head
    g = ha.warp_to(g, w2, (1179, 1179))
    if shift is not None:
        sh = dict(shift)
        for k in ("y0", "y1", "yb"):
            sh[k] += 28
        g = snout_shift(g, **sh)
    ch = ha.changed(g, sq, 24, 2.0) & box
    ch = ha.components(ch, 150)
    ch = cv2.morphologyEx(ch.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((35, 35), np.uint8)) > 0
    ch = ha.fill_holes(ch)
    # a soft frame (not the hard box), so the patch never ends on a straight seam
    soft_box = cv2.GaussianBlur(cv2.erode(box.astype(np.uint8), np.ones((31, 31), np.uint8)).astype(np.float32), (0, 0), 14)
    m = ha.feather(ch, 10, 6.0) * soft_box
    ring = (m > .05) & (m < .5)
    patch = np.dstack([g, m * 255])
    patch = ha.tone_match(patch, np.dstack([sq, np.full(sq.shape[:2], 255.0)]), ring & ~ha.changed(g, sq, 12, 2.0))
    patch = patch[28:28 + hero_a.shape[0], :hero_a.shape[1]]
    # stop a few px INSIDE the hero's own outline (2026-12-02, client: a white rim round the mane):
    # the redraw's edge pixels are blended with its white paper, so the outline itself always comes
    # from the designer's clean art
    inner = cv2.erode((hero_a[..., 3] > 200).astype(np.uint8), np.ones((11, 11), np.uint8)).astype(np.float32)
    inner = cv2.GaussianBlur(inner, (0, 0), 2.0)
    patch[..., 3] *= inner
    if keep_above is not None:
        # only the eyes (2026-12-02: the blink's own snout came out a little shorter — the nose
        # jumped on every blink); fades out over 10 px above the snout's bridge
        yy = np.arange(patch.shape[0])[:, None]
        patch[..., 3] *= np.clip((keep_above - yy) / 10, 0, 1)
    return Image.fromarray(np.clip(patch, 0, 255).astype(np.uint8), "RGBA"), int(ch.sum())


def bake_face(hero_png, path):
    pim, area = face_patch(hero_png, path)
    print("baked face", path.name, "area", area)
    h = np.array(hero_png).astype(np.float32)
    p = np.array(pim).astype(np.float32)
    a = p[..., 3:4] / 255
    h[..., :3] = h[..., :3] * (1 - a) + p[..., :3] * a
    return Image.fromarray(np.clip(h, 0, 255).astype(np.uint8), "RGBA")


def build(src_dir):
    from psd_tools import PSDImage
    import io
    src_dir = Path(src_dir)
    KEEP.mkdir(parents=True, exist_ok=True)
    psd = PSDImage.open(src_dir / "hero-bonus.psd")
    box = list(psd.descendants())[0]                     # 'santa copy' smart object = the 656 box
    inner = PSDImage.open(io.BytesIO(box.smart_object.data))
    layers = {l.name: l for l in inner.descendants()}
    nested = PSDImage.open(io.BytesIO(layers["Layer 110"].smart_object.data))
    nl = {l.name: l for l in nested.descendants()}
    hero_png = Image.open(src_dir / "hero-bonus.png").convert("RGBA")
    # the horse-like snout (2026-12-02, client: "the nostril comes out of the cheek"; the partner's
    # ref): ChatGPT redrew all three faces with it (src/snout/out/bonus_{base,blink,grin}.png). The
    # neutral one is baked into the drawing here, so the mesh carries the new snout; the blink and
    # the grin are patches over it, as before.
    hero_png = bake_face(hero_png, SNOUT_OUT / "bonus_base.png")

    # static back: floor shadows (box layers 108/109), chair shadow, chair
    back = np.zeros((FH, FW, 4), np.float32)
    for nm in ("Layer 109", "Layer 108"):
        l = layers[nm]
        im = l.composite()
        im.save(KEEP / f"box_{nm.replace(' ', '_')}.png")
        place(back, im, l.bbox[0] * 2, l.bbox[1] * 2, 2)
    for nm in ("shadow", "Layer 108 copy 4"):
        l = nl[nm]
        im = l.composite()
        im.save(KEEP / f"nested_{nm.replace(' ', '_')}.png")
        place(back, im, O1254[0] + l.bbox[0] * K1254, O1254[1] + l.bbox[1] * K1254, K1254)
    hero_png.save(KEEP / "hero-bonus.png")

    heroF = np.zeros((FH, FW, 4), np.float32)
    place(heroF, hero_png, HO[0], HO[1], HK)

    rig = sa.Rig("hero_bonus")
    rig.bone("chair_b")
    rig.part("chair", back, "chair_b")
    J = {k: fxy(h2f(v)) for k, v in JOINTS.items()}
    rig.bone("root_b", "root", J["root"])
    rig.bone("chest", "root_b", J["chest"])
    rig.bone("head", "chest", J["head"])
    rig.bone("arm_l", "chest", J["arm_l"])
    rig.bone("arm_r", "chest", J["arm_r"])
    rig.bone("foot_l", "root_b", J["foot_l"])
    rig.bone("foot_r", "root_b", J["foot_r"])
    names = [b["name"] for b in rig.bones]
    bones = ["root_b", "chest", "head", "arm_l", "arm_r", "foot_l", "foot_r"]
    F = [field(HEAD, 16), field(GLASS_ARM, 14), field(CIGAR_ARM, 14), field(CHEST, 36), field(BOOT_L, 14), field(BOOT_R, 14)]

    # ---- the hero as one weighted mesh
    al = heroF[..., 3] > 4
    ys, xs = np.nonzero(al)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    reg = heroF[y0:y1, x0:x1].copy()
    rig.regions["unicorn"] = reg
    rw, rh = x1 - x0, y1 - y0
    gx = np.unique(np.r_[np.arange(0, rw, GRID), rw])
    gy = np.unique(np.r_[np.arange(0, rh, GRID), rh])
    dil = cv2.dilate(al[y0:y1, x0:x1].astype(np.uint8), np.ones((2 * GRID + 1, 2 * GRID + 1), np.uint8)).astype(bool)
    idx, verts, tris = {}, [], []
    for r in range(len(gy) - 1):
        for c in range(len(gx) - 1):
            cx, cy = int((gx[c] + gx[c + 1]) / 2), int((gy[r] + gy[r + 1]) / 2)
            if not dil[min(cy, rh - 1), min(cx, rw - 1)]:
                continue
            q = []
            for rr, cc in ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)):
                if (rr, cc) not in idx:
                    idx[(rr, cc)] = len(verts)
                    verts.append((float(gx[cc]), float(gy[rr])))
                q.append(idx[(rr, cc)])
            tris += [int(v) for v in (q[0], q[1], q[2], q[0], q[2], q[3])]
    uvs, vdata = [], []
    for vx, vy in verts:
        uvs += [round(vx / rw, 5), round(vy / rh, 5)]
        sx, sy = x0 + vx, y0 + vy
        ix, iy = int(min(FW - 1, sx)), int(min(FH - 1, sy))
        wh, wl, wr, wc0, fl, fr_ = (float(f[iy, ix]) for f in F)
        wc = wc0 * (1 - wh) * (1 - wl) * (1 - wr)
        ws = [max(0.0, 1 - wh - wl - wr - wc - fl - fr_), wc, wh, wl, wr, fl, fr_]
        tot = sum(ws)
        used = [(i, w / tot) for i, w in enumerate(ws) if w / tot > .004]
        t2 = sum(w for _, w in used)
        vdata.append(len(used))
        wx, wy = fxy((sx, sy))
        for i, w in used:
            bx, by = rig.world[bones[i]]
            vdata += [names.index(bones[i]), round(wx - bx, 2), round(wy - by, 2), round(w / t2, 4)]
    rig.slots.append({"name": "unicorn", "bone": "root_b", "color": "ffffffff", "attachment": "unicorn"})
    rig.atts["unicorn"] = {"unicorn": {"type": "mesh", "path": "unicorn", "uvs": uvs, "triangles": tris,
                                       "vertices": vdata, "hull": 0, "width": rw, "height": rh}}
    rig.setup["unicorn"] = "ffffffff"
    rig.setup_att["unicorn"] = "unicorn"
    print("hero mesh: verts", len(verts), "tris", len(tris) // 3)

    # ---- faces (2026-11-30): blink, wide grin — replacement face patches on the head bone, so they
    # ride the head's nods (yu / hoo / ho / ho2 dropped 2026-12-02; since then both are the redraws
    # with the horse snout)
    for k in ("blink", "grin"):
        pim, area = face_patch(hero_png, SNOUT_OUT / f"bonus_{k}.png", keep_above=BLINK_Y if k == "blink" else None,
                               shift=GRIN_SHIFT if k == "grin" else None)
        pim.save(KEEP / f"face_{k}.png")
        pf = np.zeros((FH, FW, 4), np.float32)
        place(pf, pim, HO[0], HO[1], HK)
        rig.part(f"face_{k}", pf, "head", visible=False)
        print("face", k, "area", area)

    # ---- effects (all transparent in the setup pose)
    rig.regions["ember"] = glow_img(96, (255, 120, 40), core=.25)
    rig.regions["warm"] = glow_img(128, (255, 190, 110))
    rig.regions["star"] = star_img(96)
    for i in range(3):
        rig.regions[f"smoke{i}"] = smoke_img(90, 150, seed=i)
    tip = fxy(h2f(CIGAR_TIP))
    rig.bone("ember_b", "arm_r", tip)
    rig.slot("ember", "ember_b", {"ember": ("ember", tip, .55)}, "ember", (1, 1, 1, 0), "additive")
    NS = 5
    for i in range(NS):
        rig.bone(f"smk{i}", "arm_r", tip)
        rig.slot(f"smk{i}", f"smk{i}", {f"smk{i}": (f"smoke{i % 3}", (tip[0], tip[1] + 50), .7)}, f"smk{i}", (1, 1, 1, 0))
    glass = fxy(h2f(GLASS))
    rig.bone("toast_b", "arm_l", glass)
    rig.slot("toast", "toast_b", {"toast": ("warm", glass, 1.6)}, "toast", (1, 1, 1, 0), "additive")
    stars = [(-70, 80, .8), (60, 110, .6), (95, 10, .7), (-95, -20, .5), (10, 150, .55)]
    for i, (dx, dy, s) in enumerate(stars):
        at = (glass[0] + dx, glass[1] + dy)
        rig.bone(f"st{i}", "toast_b", at)
        rig.slot(f"st{i}", f"st{i}", {f"st{i}": ("star", at, s)}, f"st{i}", (1, 1, 1, 0), "additive")

    # the face swaps are ATTACHMENT timelines (2026-12-03): they switch in one frame even inside
    # the runtime's 0.25 s mix between clips, never two faces half-transparent over each other
    SWAP = ("face_blink", "face_grin")
    for nm in SWAP:
        sl = next(x for x in rig.slots if x["name"] == nm)
        sl["color"] = rig.setup[nm] = "ffffffff"
        sl.pop("attachment", None)
        rig.setup_att[nm] = None

    def show(fr, slot, k, rgb=(1, 1, 1)):
        if slot in SWAP:
            fr[f"a:{slot}"] = slot if k >= .5 else None
            return
        fr[f"s:{slot}"] = (*rgb, clamp(k))

    def breath(fr, t, period=3.0, amp=1.0, head=(0.0, 0.0, 0.0), drift=6.0, lean=0.0):
        b = math.sin(TAU * t / period)
        bl = math.sin(TAU * (t - .18) / period)
        fr["b:chest"] = {"scale": (1 + .005 * amp * b, 1 + .014 * amp * b), "rotate": lean}
        hr, hx, hy = head
        fr["b:head"] = {"rotate": .8 * math.sin(TAU * t / drift) + hr, "translate": (hx, 1.1 * amp * b + hy)}
        fr["b:arm_l"] = {"rotate": -.4 * amp * bl}
        fr["b:arm_r"] = {"rotate": .35 * amp * bl + .3 * math.sin(TAU * t / drift + 1.0)}

    def feet(fr, t, amp=1.0, period=6.0):
        fr["b:foot_l"] = {"rotate": 1.6 * amp * math.sin(TAU * t / period)}
        fr["b:foot_r"] = {"rotate": -1.5 * amp * math.sin(TAU * t / period + 1.9)}

    def smoke(fr, t, period=3.0, strength=1.0, rise=170):
        """curls leaving the cigar tip, staggered, each one rising, swelling, drifting, fading"""
        for i in range(NS):
            u = ((t / period) + i / NS) % 1.0
            x = 26 * math.sin(TAU * (u * 1.3 + i * .37)) + 30 * u
            fr[f"b:smk{i}"] = {"translate": (x, rise * u), "scale": (.5 + 1.1 * u, .5 + 1.3 * u), "rotate": 18 * math.sin(TAU * (u + i * .2))}
            show(fr, f"smk{i}", strength * .55 * math.sin(math.pi * u) ** 1.4)

    def ember(fr, t, k=1.0, period=2.0):
        p = .5 + .5 * math.sin(TAU * t / period)
        fr["b:ember_b"] = {"scale": (.8 + .35 * p * k, .8 + .35 * p * k)}
        show(fr, "ember", (.35 + .45 * p) * k)

    def blink(fr, t, t0, d=.16):
        # a cut, not a dissolve (2026-12-03): two eye drawings half-transparent = doubled lids
        if t0 <= t < t0 + d:
            show(fr, "face_blink", 1)

    def idle(t):
        fr = {}
        breath(fr, t)
        feet(fr, t, .6)
        ember(fr, t)
        smoke(fr, t)
        blink(fr, t, 1.2)
        blink(fr, t, 4.1)
        blink(fr, t, 4.45, .14)
        # (the wide grin that now and then crossed the idle was dropped 2026-12-02 — the client
        # didn't like it; the grin is the win's face only)
        return fr

    W_D = 3.0

    def win(t):
        """a chuckle in the chair: the seat never moves (user 2026-11-30) — the chest heaves with the
        laugh, the head nods, the glass is lifted for a toast and clinks, the boots kick, a puff of
        smoke, the ember flares, sparkles at the glass; ends back on idle"""
        fr = {}
        env = clamp(t / .2) * clamp((W_D - t) / .45)
        laugh = math.sin(TAU * t / .34)
        lift = ease(clamp((t - .1) / .35)) * ease(clamp((W_D - .25 - t) / .5))
        breath(fr, t, 3.0, 1.0, head=(1.5 * laugh * env + .8 * lift, 0, 2.0 * env * (1 + laugh)))
        fr["b:chest"] = {"scale": (1 + .004 * env * (1 + laugh), 1 + .012 * env * (1 + laugh))}
        fr["b:arm_l"] = {"rotate": -3.0 * lift + .9 * math.sin(TAU * t / .26) * env}
        fr["b:arm_r"] = {"rotate": .7 * laugh * env}
        feet(fr, t, .6 + 1.6 * env, period=.68)
        ember(fr, t, 1 + 1.2 * env, period=.5)
        smoke(fr, t + 1.0, 1.2, 1.0 + .6 * env, rise=230)
        show(fr, "toast", .55 * lift * (0.8 + .2 * math.sin(TAU * t / .4)))
        fr["b:toast_b"] = {"scale": (1 + .15 * lift, 1 + .15 * lift)}
        for i in range(len(stars)):
            ph = i * .17
            k = math.sin(math.pi * clamp((t - .25 - ph) / .55)) ** 2 + .8 * math.sin(math.pi * clamp((t - 1.1 - ph) / .55)) ** 2
            show(fr, f"st{i}", k * lift)
            fr[f"b:st{i}"] = {"scale": (.4 + 1.0 * k, .4 + 1.0 * k), "rotate": 90 * t}
        # the face: the famous HO-HO-HO — three belly laughs (open "HO", eyes shut), the half-open
        # laugh between them, each HO with a nod and a heave of the chest; then a content grin
        def seg_(a, b, f=.05):
            return clamp((t - a) / f) * clamp((b - t) / f)
        HOS = (.3, .8, 1.3)                                 # each HO starts here, holds .32 s
        # (2026-12-02: the shut-eye laugh faces ho / ho2 looked bad — dropped; the HO beats stay,
        # with the wide open-eyed grin over the whole win)
        # the grin is a CUT (2026-12-03): in after the 0.25 s mix from the idle, out before the end,
        # never half-transparent over the drawing (that showed two snouts and two mouths)
        show(fr, "face_grin", 1 if .28 <= t < W_D - .3 else 0)
        beat = sum(math.exp(-((t - a - .08) / .09) ** 2) for a in HOS)
        hb = fr["b:head"]
        hb["rotate"] = hb.get("rotate", 0) + 1.8 * beat
        tx, ty = hb.get("translate", (0, 0))
        hb["translate"] = (tx, ty - 3.5 * beat)
        sx, sy = fr["b:chest"]["scale"]
        fr["b:chest"]["scale"] = (sx + .004 * beat, sy + .016 * beat)
        return fr

    def anticipation(t):
        """2 s loop: leans in, eyes on the reels; the ember burns hot, short quick puffs"""
        fr = {}
        breath(fr, t, 1.0, 1.4, head=(-1.4, 4, -3), drift=2.0, lean=-1.2)
        feet(fr, t, 1.4, period=.5)
        ember(fr, t, 1.8, period=.5)
        smoke(fr, t, 1.0, 1.2, rise=140)
        return fr

    rig.clip("idle", 6.0, idle)
    rig.clip("win", W_D, win)
    for a in rig.anims.values():          # the face cuts: hold the key before each jump (stepped)
        for tl in a["slots"].values():
            keys = tl.get("rgba", [])
            for k0, k1 in zip(keys, keys[1:]):
                if abs(int(k0["color"][6:], 16) - int(k1["color"][6:], 16)) > 127 and k1["time"] - k0["time"] < .05:
                    k0["curve"] = "stepped"
    # straight alpha (2026-12-03): the atlases go through a palette compressor, which wrecks PMA
    # files; herofx.js loads them with premultiplyOnUpload
    rig.straight = True
    rig.write(OUT)


if __name__ == "__main__":
    build(sys.argv[1])
