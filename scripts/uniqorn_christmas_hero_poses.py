"""UNIQristmas hero: drawn poses (replacement animation) + a breathing mesh on the start pose.

    python -I scripts/uniqorn_christmas_hero_poses.py

Start pose = the hero with his free arm resting (src/hero/poses/base_rest.png, a ChatGPT edit of
the designer's drawing), as ONE weighted mesh (breathing, head drift, boots sway). Faces drawn on
that pose: drowsy (heavy lids), asleep (eyes shut, mouth open); a blink = the asleep eyes only.
The pointing pose is the designer's original art (src/hero/santa_src.png), reached through a
drawn in-between (poses/arm_mid.png), with the wink face (parts/face_wink).
Every redraw is registered onto santa_src by ECC. The armchair (parts/chair) never moves.
Clips (2026-12-03, the client's set):
    idle   6 s loop: asleep — head on the chest, slow snoring breaths
    idle2  9 s loop: nodding off — wakes with a snort, heavy lids, the head sinks, he catches himself,
           drifts off again; starts and ends on the idle's pose
    win    4 s: a snort, CUT to the toast drawing (poses/gen_toast.png): glass waved, laughing, bleary
           eyes; CUT back, heavy lids, dozes off — ends on the idle's pose
(The pointing poses / wink, wake, drowsy, doze are no longer exported.)
Output: front/img/uniqorn-christmas/spine/hero/
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def _mod(name, file):
    s = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


sa = _mod("symanim", "uniqorn_christmas_symbol_anims.py")
ha = _mod("ha", "uniqorn_christmas_hero_art.py")
SRC = ROOT / "front/img/uniqorn-christmas/src/hero"
POSES = SRC / "poses"
SNOUT_OUT = ROOT / "front/img/uniqorn-christmas/src/snout/out"
SNOUT_OUT2 = ROOT / "front/img/uniqorn-christmas/src/snout/out2"   # emotions redrawn FROM out/base_rest.png
OUT = ROOT / "front/img/uniqorn-christmas/spine/hero_s"   # straight-alpha atlas (2026-12-03); spine/hero = the old PMA one, kept for stale clients
FW, FH = 1312, 1172
W, H = 1271, 1230
GRID = 22
TAU = math.tau
IN_TB = (45.851614975147825, 55.0, 1209.425386636889, 1181.039133866201)


def fxy(p):
    return p[0] - FW / 2, FH / 2 - p[1]


def s2f(p):
    return 73.1 + .9009 * p[0], 10.1 + .9009 * p[1]


sa.tile_xy = fxy
ease, clamp, bump, in_cubic, out_cubic = sa.ease, sa.clamp, sa.bump, sa.in_cubic, sa.out_cubic

HEAD_POLY = [(230, 0), (800, 0), (800, 380), (760, 425), (700, 445), (470, 448), (425, 425),
             (390, 402), (360, 372), (300, 348), (230, 342)]
CHEST_POLY = [(330, 410), (820, 420), (900, 540), (905, 700), (860, 790), (430, 800), (380, 700), (360, 560)]
BOOT_L = [(150, 780), (250, 760), (340, 790), (400, 850), (470, 900), (480, 1000), (420, 1060), (330, 1120),
          (250, 1110), (170, 1000), (145, 880)]
BOOT_R = [(1100, 790), (1200, 780), (1265, 830), (1270, 950), (1220, 1080), (1140, 1115), (1050, 1100),
          (960, 1060), (920, 990), (930, 900), (1000, 850), (1060, 820)]
# the toast redraw (poses/gen_toast.png, santa_src px): the raised arm + glass, and the head
TOAST_ARM = [(95, 80), (338, 80), (338, 318), (312, 430), (300, 560), (330, 690), (210, 760), (85, 700), (75, 450)]
TOAST_SHOULDER = (250, 640)
TOAST_HEAD = [(338, 0), (795, 0), (805, 380), (765, 428), (700, 450), (470, 455), (425, 430), (385, 404), (338, 330)]
# the pointing redraw (src/snout/out/base_point_cut.png, santa_src px): the arm stretched out right
POINT_ARM = [(735, 360), (930, 330), (1010, 275), (1271, 270), (1271, 490), (1040, 505), (930, 525), (800, 565), (735, 505)]
POINT_SHOULDER = (790, 455)
JOINTS = {"root": (640, 1000), "chest": (640, 815), "head": (600, 440), "arm_l": (300, 455),
          "arm_r": (840, 475), "foot_l": (440, 915), "foot_r": (975, 925)}
FACE_BOX = (415, 160, 845, 455)       # x0, y0, x1, y1 (santa_src px); right edge 790 -> 845 (2026-12-02): the soft
                                      # edge must clear the horse snout tip, or the old nostril shows through
# the areas the emotions may change (santa px, on the new start pose): brows + eyes, and the mouth;
# the snout between them is never taken from an emotion
EYES_POLY = [(505, 212), (620, 200), (725, 222), (732, 292), (705, 316), (640, 318), (600, 330),
             (520, 322), (500, 272)]
MOUTH_POLY = [(512, 345), (548, 362), (566, 398), (640, 402), (700, 400), (768, 392), (780, 420),
              (758, 455), (650, 465), (565, 452), (530, 420), (505, 380)]   # + the smirk's crease up the cheek
# the snout pad of the start pose (santa px): every face patch leaves it to the start pose, so the
# nose never changes between the emotions (the redraws' snouts differ by a few px — a double rim)
SNOUT_POLY = [(598, 330), (640, 313), (700, 316), (748, 326), (790, 340), (812, 365), (806, 392),
              (770, 399), (700, 397), (630, 399), (598, 382)]
TIP_ZONE = (715, 280, 845, 470)       # the pocket by the snout tip (paper_mask only looks here)
EYES_Y = 340                          # the blink keeps only what is above this line


def rgba(p):
    return np.array(Image.open(p).convert("RGBA")).astype(np.float32)


def on_white(a):
    o = a[..., :3] * a[..., 3:4] / 255 + 255 * (1 - a[..., 3:4] / 255)
    return o


def register(path, ref_rgb, mask=None):
    g = on_white(np.array(Image.open(path).convert("RGBA")).astype(np.float32))   # a hand cut-out: on white
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA)
    w = ha.ecc(ref_rgb, g, mask=mask, scale=.5 if mask is None else 1.0)
    gw = ha.warp_to(g, w, (W, H))
    return gw, w


def cut_white(rgb, orig_a=None):
    al = ha.white_alpha(rgb)
    if orig_a is not None:
        # the white flood can't reach background enclosed by the drawing (the wedge between the
        # hat and the mane): where the designer's art is transparent, near-white is background too
        # (head area only, so the redrawn white cuffs/fur elsewhere stay)
        bad = (orig_a < 8) & (rgb.min(-1) >= 228)
        bad[620:] = False
        bad = cv2.dilate(bad.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        al = np.where(bad & (orig_a < 8), 0, al)
        # the hat top: the redraw has a pale nub above the hat outline; keep the silhouette of
        # the designer's hat there (dilated a little for registration slack)
        hat = cv2.dilate((orig_a > 8).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
        al[:120] = np.minimum(al[:120], hat[:120])
        pale = rgb[:16].min(-1) >= 170              # the nub itself sits on the top rows
        al[:16] = np.where(cv2.dilate(pale.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, 0, al[:16])
        # stray specks cut off from the figure
        n, lab, st, _ = cv2.connectedComponentsWithStats((al > .5).astype(np.uint8))
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] < 600:
                al[lab == i] = 0
    # background the flood never reached: any near-white blob inside the figure is paper, not fur
    # (the fur trim tops out below 238 in its darkest channel); the gap between the resting glove
    # and the fur cuff, a pocket by the mane
    nw = (rgb.min(-1) >= 238) & (al > .5)
    n, lab, st, _ = cv2.connectedComponentsWithStats(nw.astype(np.uint8))
    # ...but a gloss highlight on skin (the horse snout's bridge, 2026-12-02) is not paper: a blob
    # whose rim is skin stays
    def on_skin(i):
        x, y, w, h = st[i, :4]
        sl = (slice(max(0, y - 6), y + h + 6), slice(max(0, x - 6), x + w + 6))
        blob = lab[sl] == i
        rim = (cv2.dilate(blob.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~blob
        px = rgb[sl][rim]
        return len(px) and np.median(px[:, 0] - px[:, 2]) > 40 and np.median(px[:, 0]) > 170
    def see_through(i):
        # with the designer's art at hand, paper is only where that art is transparent (the new,
        # whiter fur of the 2026-12-02 start pose has near-white highlights — not holes)
        if orig_a is None:
            return True
        x, y, w, h = st[i, :4]
        blob = lab[y:y + h, x:x + w] == i
        return float(orig_a[y:y + h, x:x + w][blob].mean()) < 128
    holes = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 30 and see_through(i)
                          and not (st[i, cv2.CC_STAT_AREA] < 400 and on_skin(i))])   # a gloss is small
    al = np.where(cv2.dilate(holes.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, 0, al)
    # the redraw's white margin along the frame edges (too thin for the opened flood): the strip
    # on the right boot's sole
    rim = np.zeros(al.shape, bool)
    rim[:, -10:] = rim[:, :10] = rim[-10:] = True
    al = np.where(rim & (rgb.min(-1) >= 225), 0, al)
    al = cv2.erode((al > .5).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    al = cv2.GaussianBlur(al, (0, 0), .8)
    # pull the white fringe out of the edge pixels
    k = np.clip(al, .05, 1)[..., None]
    edge = (al > 0) & (al < .98)
    rgb2 = np.where(edge[..., None], np.clip((rgb - 255 * (1 - k)) / k, 0, 255), rgb)
    # the halo: a contour band 3 px deep still carries the paper's light; where a band pixel is
    # lighter than the nearest solid pixel of the drawing, take that pixel's colour
    solid = (al >= .98).astype(np.uint8)
    dist, lbl = cv2.distanceTransformWithLabels(1 - solid, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(solid)
    src = np.zeros((lbl.max() + 1, 3), np.float32)
    src[lbl[ys, xs]] = rgb2[ys, xs]
    near = src[lbl]
    band = (al > 0) & (dist <= 4)
    lighter = rgb2.min(-1) > near.min(-1) + 12
    rgb2 = np.where((band & lighter)[..., None], near, rgb2)
    return np.dstack([rgb2, al * 255])


def paper_mask(rgb, weight):
    """the redraw's own paper where it would show inside the old outline (the pocket between the
    shorter far nostril, the mane and the fur, 2026-12-02): pure white, no tint, and NOT ringed by
    skin (that is the snout's gloss) -> 0..1 to take off the alpha"""
    mx, mn = rgb.max(-1), rgb.min(-1)
    zone = np.zeros(mn.shape, bool)
    x0, y0, x1, y1 = TIP_ZONE
    zone[y0:y1, x0:x1] = True
    cand = ((mn > 232) & (mx - mn < 16) & (weight > .3) & zone).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand)
    out = np.zeros(cand.shape, np.uint8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 20:
            continue
        x, y, w, h = st[i, :4]
        sl = (slice(max(0, y - 6), y + h + 6), slice(max(0, x - 6), x + w + 6))
        blob = lab[sl] == i
        rim = (cv2.dilate(blob.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~blob
        px = rgb[sl][rim]
        skin = (px[:, 0] - px[:, 2] > 40) & (px[:, 0] > 170) & (px[:, 1] > 110)
        if skin.mean() > .8:
            continue                      # a gloss highlight
        out[sl][blob] = 1
    out = cv2.dilate(out, np.ones((5, 5), np.uint8)).astype(np.float32)
    return cv2.GaussianBlur(out, (0, 0), 1.2)


def face_patch(face_rgb, base_rgb, base_a, keep_above=None, own_a=None, region=None):
    """own_a: the redraw's own silhouette — lets the patch reach past the old outline (the horse
    snout sticks out further than the old nose, 2026-12-02)"""
    if own_a is not None:
        # only a little past the old outline (the snout tip), never far out (paper specks)
        near = cv2.dilate((base_a > 128).astype(np.uint8), np.ones((41, 41), np.uint8)).astype(np.float32)
        base_a = np.maximum(base_a, own_a * near)
    fx0, fy0, fx1, fy1 = FACE_BOX
    box = np.zeros((H, W), bool)
    box[fy0:fy1, fx0:fx1] = True
    # soft box edges (2026-12-02): the full redraws differ from the drawing almost everywhere in the
    # box, so a hard box left straight seams through the mane, the fur and the hat
    ch = ha.changed(np.dstack([face_rgb, base_a[..., None]]), np.dstack([base_rgb, base_a[..., None]]), 26) & box
    ch = ha.components(ch, 200)
    ch = cv2.morphologyEx(ch.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8)) > 0
    soft_box = cv2.GaussianBlur(cv2.erode(box.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(np.float32), (0, 0), 14)
    m = ha.feather(ch, 12, 6.0) * soft_box * (base_a / 255)
    if keep_above is not None:
        yy = np.arange(H)[:, None]
        m *= np.clip((keep_above + 10 - yy) / 20, 0, 1)
    m = m * (1 - paper_mask(face_rgb, m))
    if region is not None:
        rg = np.zeros((H, W), np.float32)
        for poly in region:
            cv2.fillPoly(rg, [np.int32(poly)], 1)
        m = m * cv2.GaussianBlur(rg, (0, 0), 5)
    ring = (m > .05) & (m < .5)
    out = np.dstack([face_rgb, m * 255])
    return ha.tone_match(out, np.dstack([base_rgb, base_a[..., None]]), ring & ~ha.changed(
        np.dstack([face_rgb, base_a[..., None]]), np.dstack([base_rgb, base_a[..., None]]), 14))


def field(poly, blur):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.int32(poly)], 1)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), blur)


def over(dst, src):
    sa_ = src[..., 3:4] / 255
    da = dst[..., 3:4] / 255
    oa = sa_ + da * (1 - sa_)
    rgb = (src[..., :3] * sa_ + dst[..., :3] * da * (1 - sa_)) / np.maximum(oa, 1e-6)
    return np.dstack([rgb, oa[..., 0] * 255])


def frame(a):
    return ha.to_frame(a, W, H, IN_TB)


def step_cuts(rig, jump=.5):
    """a drawing swap is a CUT: where a slot's alpha jumps by more than `jump` between two
    neighbouring frames, the earlier key is made stepped, so the runtime never shows the two
    drawings half-transparent over each other (2026-12-03)"""
    for a in rig.anims.values():
        for tl in a["slots"].values():
            keys = tl.get("rgba", [])
            for k0, k1 in zip(keys, keys[1:]):
                if abs(int(k0["color"][6:], 16) - int(k1["color"][6:], 16)) > jump * 255 and k1["time"] - k0["time"] < .05:
                    k0["curve"] = "stepped"


def chair_img():
    """the armchair (frame px). Its inside — the back behind the hero — is drawn near-black by the
    designer (the hero always covered it); the raised arm of the toast / point opens it up and it
    read as a black blot (2026-12-03): the dark inside is made see-through (the room shows), its
    lit leather and the edges stay"""
    c = rgba(SRC / "parts/chair.png")
    lum = c[..., :3] @ np.float32([.299, .587, .114])
    dark = np.clip((60 - lum) / 35, 0, 1) * (c[..., 3] > 200)
    # only the inner back: a big dark area, not the creases and studs of the leather
    n, lab, st, _ = cv2.connectedComponentsWithStats((dark > .5).astype(np.uint8))
    big = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 20000])
    big = cv2.morphologyEx(big.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)).astype(np.float32)
    k = cv2.GaussianBlur(big, (0, 0), 12) * np.maximum(dark, cv2.GaussianBlur(dark, (0, 0), 6))
    # the back only, above the seat cushion (the seat, the floor shadow keep their darkness)
    yy = np.arange(c.shape[0], dtype=np.float32)[:, None]
    k *= np.clip((CHAIR_BACK_TO - yy) / 60, 0, 1)
    c[..., 3] *= 1 - CHAIR_SEE_THROUGH * np.clip(k, 0, 1)
    return c


CHAIR_SEE_THROUGH = 0.0   # how much of the dark inside goes (1 = all); 0: off — the user retouches parts/chair.png himself (2026-12-03)
CHAIR_BACK_TO = 700       # frame px: the back ends here, fading out over 60 px above (the seat is below)


def build():
    orig = rgba(SRC / "santa_src.png")
    ref = on_white(orig)
    # the start pose (2026-12-02): the WHOLE ChatGPT redraw with the horse snout (src/snout/out/
    # base_rest.png) — no patching of the new snout onto the old drawing any more (the nose broke at
    # every seam). The emotions were redrawn FROM it changing only the eyes and the mouth (src/snout/
    # out2/), and only those two areas are taken from them, so the nose is always this one.
    base_rgb, bw_ = register(SNOUT_OUT / "base_rest.png", ref)
    hb = np.zeros((H, W), bool)
    fx0, fy0, fx1, fy1 = FACE_BOX
    hb[fy0 - 80:fy1, fx0 - 120:fx1 + 30] = True

    def head_fit(g):
        # a redraw already in santa_src px: a local fit on the head
        wl = ha.ecc(base_rgb, g, mask=hb, scale=1.0)
        return ha.warp_to(g, wl, (W, H))

    # (2026-12-03) base_rest.png is now the user's hand cut-out (transparent PNG, the same 1254
    # frame; white bits in the mane cleaned): its own alpha, no automatic white cut
    src = cv2.resize(np.array(Image.open(SNOUT_OUT / "base_rest.png").convert("RGBA")).astype(np.float32),
                     (W, H), interpolation=cv2.INTER_AREA)
    src[..., :3] *= src[..., 3:4] / 255                                   # premultiplied for the warp
    src = cv2.warpAffine(src, bw_, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
    a_ = src[..., 3:4]
    base = np.dstack([np.where(a_ > 0, src[..., :3] * 255 / np.maximum(a_, 1e-3), 0), a_[..., 0]])   # straight, no white fringe
    faces = {}
    for k in ("drowsy", "asleep"):
        g, _ = register(SNOUT_OUT2 / f"base_{k}.png", ref)
        faces[k] = head_fit(g)
    pf = {k: face_patch(v, base_rgb, base[..., 3], region=(EYES_POLY, MOUTH_POLY)) for k, v in faces.items()}
    pf["blink"] = face_patch(faces["asleep"], base_rgb, base[..., 3], region=(EYES_POLY,))
    mid_rgb, _ = register(POSES / "arm_mid.png", ref)
    mid = cut_white(mid_rgb, orig[..., 3])
    lift_rgb, _ = register(POSES / "arm_lift.png", ref)
    lift = cut_white(lift_rgb, orig[..., 3])

    rig = sa.Rig("hero")
    rig.bone("chair_b")
    chair = chair_img()
    rig.part("chair", chair, "chair_b")
    J = {k: fxy(s2f(v)) for k, v in JOINTS.items()}
    rig.bone("root_b", "root", J["root"])
    rig.bone("chest", "root_b", J["chest"])
    rig.bone("head", "chest", J["head"])
    rig.bone("arm_l", "chest", J["arm_l"])
    rig.bone("arm_r", "chest", J["arm_r"])
    rig.bone("foot_l", "root_b", J["foot_l"])
    rig.bone("foot_r", "root_b", J["foot_r"])
    names = [b["name"] for b in rig.bones]
    bones = ["root_b", "chest", "head", "arm_l", "arm_r", "foot_l", "foot_r"]
    F = [field(HEAD_POLY, 18), field(ha.ZONES["glass"], 14), field(ha.ZONES["rest"], 14),
         field(CHEST_POLY, 40), field(BOOT_L, 16), field(BOOT_R, 16)]

    # ---- the start pose as one weighted mesh
    al = base[..., 3] > 4
    ys, xs = np.nonzero(al)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    crop = base[y0:y1, x0:x1]
    k = .9009
    pm = crop.copy()
    pm[..., :3] *= pm[..., 3:4] / 255
    reg = cv2.resize(pm, (round(crop.shape[1] * k), round(crop.shape[0] * k)), interpolation=cv2.INTER_AREA)
    a_ = reg[..., 3:4]
    reg[..., :3] = np.where(a_ > 0, reg[..., :3] * 255 / np.maximum(a_, 1e-3), 0)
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
        ix, iy = int(min(W - 1, sx)), int(min(H - 1, sy))
        wh, wl, wr, wc0, fl, fr_ = (float(f[iy, ix]) for f in F)
        wc = wc0 * (1 - wh) * (1 - wl) * (1 - wr)
        ws = [max(0.0, 1 - wh - wl - wr - wc - fl - fr_), wc, wh, wl, wr, fl, fr_]
        tot = sum(ws)
        used = [(i, w / tot) for i, w in enumerate(ws) if w / tot > .004]
        t2 = sum(w for _, w in used)
        vdata.append(len(used))
        wx, wy = fxy(s2f((sx, sy)))
        for i, w in used:
            bx, by = rig.world[bones[i]]
            vdata += [names.index(bones[i]), round(wx - bx, 2), round(wy - by, 2), round(w / t2, 4)]
    rig.slots.append({"name": "unicorn", "bone": "root_b", "color": "ffffffff", "attachment": "unicorn"})
    rig.atts["unicorn"] = {"unicorn": {"type": "mesh", "path": "unicorn", "uvs": uvs, "triangles": tris,
                                       "vertices": vdata, "hull": 0, "width": reg.shape[1], "height": reg.shape[0]}}
    rig.setup["unicorn"] = "ffffffff"
    rig.setup_att["unicorn"] = "unicorn"
    print("start pose mesh: verts", len(verts), "tris", len(tris) // 3)
    for kf in ("blink", "drowsy", "asleep"):
        rig.part(f"face_{kf}", frame(pf[kf]), "head", visible=False)
    # ---- the drawn poses for pointing (static, swapped in)
    # the arm poses as overlays of only the area that differs from the start pose: the pose over
    # the (static) armchair, so painting it also covers the resting arm it replaces
    comp_base = over(chair, frame(base))
    hz = np.zeros((H, W), np.float32)
    hz[100:470, 415:870] = 255                      # the head (santa px)
    head_f = frame(np.dstack([np.zeros((H, W, 3), np.float32), hz]))[..., 3] > 128
    for nm, img in (("pose_lift", lift), ("pose_mid", mid), ("pose_point", orig)):
        comp = over(chair, frame(img))
        d = ha.changed(comp, comp_base, 28, 2.0)
        yy, xx = np.mgrid[0:FH, 0:FW]
        d &= (xx > 760) & (yy < 940) & (yy > 250)
        d &= ~head_f                                # only the arm: never the old drawings' nose (2026-12-02)
        d = ha.components(cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)) > 0, 3000)
        d = ha.fill_holes(d)
        m = ha.feather(d, 10, 5.0)
        ov = comp.copy()
        ov[..., 3] = comp[..., 3] * m
        rig.part(nm, ov, "root_b", visible=False)
    # the wink: redrawn from the start pose like the others (src/snout/out2/base_wink.png)
    wk, _ = register(SNOUT_OUT2 / "base_wink.png", ref)
    wk = head_fit(wk)
    rig.part("face_wink", frame(face_patch(wk, base_rgb, base[..., 3], region=(EYES_POLY, MOUTH_POLY))), "root_b", visible=False)
    # ---- the toast (win): a whole ChatGPT redraw of the start pose — awake, grinning, the glass up
    # (poses/gen_toast.png, 2026-11-30); only the area that differs from the start pose is kept
    # (2026-12-03) redrawn FROM base_rest (same face, intact glass) and cut out BY HAND by the user
    # (base_toast_v2_cut.png, transparent PNG on the same 1254 frame) — no white-cut here: the
    # automatic one ate the clear glass (its inside is the paper's white) and tore the white cuff
    def to_frame_mask(poly, blur):
        f = field(poly, blur)
        return frame(np.dstack([f * 255] * 4))[..., 3] / 255
    yyf = np.mgrid[0:FH, 0:FW][0].astype(np.float32)
    upper = np.clip((s2f((0, 800))[1] - yyf) / 40 + .5, 0, 1)          # 1 above the belt, 0 on the legs

    def pose_overlay(prefix, rgb_path, cut_path, head_poly, arm_poly, shoulder, full=False):
        """a hand-cut redraw of the start pose as three parts: body (chest bone), head (head bone),
        the moving arm (its own bone at the shoulder). The upper body is laid FULLY opaque over the
        base mesh (2026-11-30: under a raised arm the base mesh still has its own resting arm — any
        gap would show it); the arm part sits on a body layer that keeps the arm's own pixels, so its
        small rotation never opens a hole; nothing below the belt (the legs are the base mesh only,
        or the two pairs of boots overlapped)."""
        _, tw = register(rgb_path, ref)
        cut = np.array(Image.open(cut_path).convert("RGBA")).astype(np.float32)
        cut = cv2.resize(cut, (W, H), interpolation=cv2.INTER_AREA)
        cut_a = cv2.warpAffine(cut[..., 3], tw, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
        cut_rgb = cv2.warpAffine(cut[..., :3], tw, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=(255, 255, 255))
        comp = over(chair, frame(np.dstack([cut_rgb, cut_a])))
        w_head = to_frame_mask(head_poly, 10)
        w_arm = to_frame_mask(arm_poly, 8)
        fig_a = comp[..., 3] / 255
        # full: the WHOLE figure, legs too, and the clip switches the base mesh off meanwhile (the
        # pointing arm leaves the base's own resting arm uncovered — it showed under the raised arm)
        up_ = 1.0 if full else upper
        # arm pixels stay in the body layer; with the base mesh off (full) the head pixels stay too —
        # two complementary soft masks composited leave the seam part-transparent (a pale smear on
        # the fur collar) and nothing under them fills it
        body_a = fig_a * up_ * (1 if full else (1 - w_head))
        arm_a = fig_a * w_arm * up_
        if full:
            # the arm leaves the body layer (its jab never shows a second, still arm under it; the
            # gap it opens shows the chair and the room — right, the base mesh is off): a hard arm
            # mask, the hole 3 px inside it and the arm layer 6 px past it, so where the two meet at
            # the shoulder both are opaque and nothing shows through
            P = (to_frame_mask(arm_poly, .5) > .5).astype(np.uint8)
            hole = cv2.GaussianBlur(cv2.erode(P, np.ones((7, 7), np.uint8)).astype(np.float32), (0, 0), 1.0)
            body_a = body_a * (1 - hole)
            arm_a = fig_a * cv2.GaussianBlur(cv2.dilate(P, np.ones((13, 13), np.uint8)).astype(np.float32), (0, 0), 1.0)
        rig.bone(f"{prefix}_arm_b", "chest", fxy(s2f(shoulder)))
        for nm, a_, bone in ((f"{prefix}_body", body_a, "root_b" if full else "chest"), (f"{prefix}_head", fig_a * w_head, "head"),
                             (f"{prefix}_arm", arm_a, f"{prefix}_arm_b")):
            ov = comp.copy()
            ov[..., 3] = a_ * 255
            rig.part(nm, ov, bone, visible=False)

    # ---- the toast (win): redrawn FROM base_rest (same face, intact glass) and cut out BY HAND by
    # the user (2026-12-03; the automatic white cut ate the clear glass and tore the white cuff)
    pose_overlay("toast", SNOUT_OUT / "base_toast_v2.png", SNOUT_OUT / "base_toast_v2_cut.png", TOAST_HEAD, TOAST_ARM, TOAST_SHOULDER)
    # ---- point: points at BUY BONUS (2026-12-03): the toast drawing with the other arm stretched out to
    # the right, a sly look that way; hand cut by the user (base_point_cut.png, RGBA on the 1254 frame)
    pose_overlay("point", SNOUT_OUT / "base_point_cut.png", SNOUT_OUT / "base_point_cut.png", TOAST_HEAD, POINT_ARM, POINT_SHOULDER,
                 full=True)

    # drawing swaps go through ATTACHMENT timelines, not alpha (2026-12-03): an attachment switches
    # in one frame even while the runtime mixes two clips (alpha would be cross-faded over the
    # 0.25 s mix and show two faces / two arms half-transparent). These slots are opaque; the
    # asleep face is on in the setup pose, the drowsy face is on exactly when it is off, the toast
    # parts off.
    SWAP = {"face_asleep": True, "face_drowsy": False, "toast_body": False, "toast_head": False, "toast_arm": False,
            "point_body": False, "point_head": False, "point_arm": False, "unicorn": True}
    for nm, on in SWAP.items():
        sl = next(x for x in rig.slots if x["name"] == nm)
        sl["color"] = rig.setup[nm] = "ffffffff"
        if not on:
            sl.pop("attachment", None)
            rig.setup_att[nm] = None

    def show(fr, slot, k):
        if slot == "face_drowsy":
            return                      # always the opposite of the asleep face (below)
        if slot == "face_asleep":       # exactly one of the two faces is on: nothing shows through
            fr["a:face_asleep"] = "face_asleep" if k >= .5 else None
            fr["a:face_drowsy"] = None if k >= .5 else "face_drowsy"
        elif slot in SWAP:
            fr[f"a:{slot}"] = slot if k >= .5 else None
        else:
            fr[f"s:{slot}"] = (1, 1, 1, clamp(k))

    def breath(fr, t, period=2.0, amp=1.0, head=(0.0, 0.0, 0.0), drift=4.0):
        b = math.sin(TAU * t / period)
        bl = math.sin(TAU * (t - .18) / period)
        fr["b:chest"] = {"scale": (1 + .006 * amp * b, 1 + .016 * amp * b)}
        hr, hx, hy = head
        fr["b:head"] = {"rotate": .7 * math.sin(TAU * t / drift) + hr, "translate": (hx, 1.2 * amp * b + hy)}
        fr["b:arm_l"] = {"rotate": -.5 * amp * bl + .3 * math.sin(TAU * t / drift + 1.2)}
        fr["b:arm_r"] = {"rotate": .4 * amp * bl}

    def feet(fr, t, amp=1.0, period=8.0):
        fr["b:foot_l"] = {"rotate": 2.2 * amp * math.sin(TAU * t / period)}
        fr["b:foot_r"] = {"rotate": -2.0 * amp * math.sin(TAU * t / period + 1.9)}

    def blink(fr, t, t0):
        k = clamp((t - t0) / .05) * clamp((t0 + .15 - t) / .05)
        if k > 0:
            show(fr, "face_blink", k)

    # head poses (rotate, dx, dy): asleep = drooped on the chest, sleepy = a little sunk
    def head_at(droop, jolt=0.0):
        return (-4.5 * droop - 1.5 * jolt, 4 * droop, -9 * droop + 5 * jolt)
    SLEEPY = .3

    def asleep(t, drift=6.0):
        """fast asleep, head on the chest, slow deep snoring breaths (the pose every clip starts and
        ends on)"""
        fr = {}
        breath(fr, t, 3.0, 1.8, head=head_at(1.0), drift=drift)
        feet(fr, t, .3, period=drift)
        show(fr, "face_asleep", 1)
        return fr

    def idle(t):
        """6 s loop: asleep"""
        return asleep(t)

    # idle2: nodding off — he wakes with a snort, sits there with heavy lids, his head sinks, he
    # catches himself, then drifts off for good. The drowsy face sits under the asleep one the
    # whole clip, so opening the eyes is only the asleep face fading OUT (never two faces
    # half-transparent over the start pose). Starts and ends on the asleep pose.
    I2 = 9.0
    I2_DROOP = [(0, 1.0), (1.0, 1.0), (1.3, SLEEPY), (3.3, SLEEPY + .05), (4.55, .85), (4.75, SLEEPY),
                (6.0, SLEEPY + .05), (7.6, 1.0), (I2, 1.0)]
    # 1 = eyes shut (the asleep face), 0 = heavy lids (the drowsy face); every change is a cut
    I2_SHUT = [(1.22, 0), (2.05, 1), (2.2, 0), (4.4, 1), (4.7, 0), (5.6, 1), (5.72, 0), (7.15, 1)]

    def shut(t, keys, start=1):
        v = start
        for kt, kv in keys:
            if t >= kt:
                v = kv
        return v

    def idle2(t):
        fr = {}
        droop = sa.keyed(t, I2_DROOP, ease)
        jolt = math.exp(-((t - 1.16) / .1) ** 2) + .7 * math.exp(-((t - 4.68) / .08) ** 2)
        awake = 1 - clamp((droop - SLEEPY) / (1 - SLEEPY))
        breath(fr, t, 3.0, 1.8 - .6 * awake, head=head_at(droop, jolt), drift=4.5)
        feet(fr, t, .3 + .4 * awake, period=4.5)
        show(fr, "face_drowsy", 1)
        show(fr, "face_asleep", shut(t, I2_SHUT))
        return fr

    # win: he jolts awake, the drawing CUTS to the toast (glass up, laughing, bleary eyes), he waves
    # the glass and laughs, cuts back to the start pose with heavy lids and dozes off again.
    # The cuts are one frame and come after the 0.25 s mix from the idle, and every bone is at rest
    # at both cuts, so the two drawings are never seen half-transparent over each other.
    W_IN, W_OUT, W_END = .40, 3.0, 4.0

    def win(t):
        fr = {}
        if t < W_IN:
            # asleep -> a snort: the head comes up, eyes still shut
            up = ease(clamp((t - .1) / (W_IN - .12)))
            breath(fr, t, 3.0, 1.8 * (1 - up), head=head_at(1.0 - up, math.exp(-((t - .16) / .07) ** 2)))
            feet(fr, t, .3)
            show(fr, "face_drowsy", 1)
            show(fr, "face_asleep", 1)
            return fr
        if t < W_OUT:
            x = t - W_IN
            D = W_OUT - W_IN
            for nm in ("toast_body", "toast_head", "toast_arm"):
                show(fr, nm, 1)
            show(fr, "face_drowsy", 1)
            show(fr, "face_asleep", 0)
            env = ease(clamp(x / .25)) * ease(clamp((D - .05 - x) / .4))
            laugh = math.sin(TAU * x / .34)
            fr["b:chest"] = {"scale": (1 + .004 * env * (1 + laugh), 1 + .012 * env * (1 + laugh))}
            fr["b:head"] = {"rotate": 1.6 * laugh * env, "translate": (0, 2.2 * env * (1 + laugh))}
            # the glass waved: a slow sway with a little clink on top (the arm drawing turns on its
            # shoulder; kept small, the body layer under it holds the same arm)
            fr["b:toast_arm_b"] = {"rotate": env * (-.6 + .9 * math.sin(TAU * x / .9) + .3 * math.sin(TAU * x / .22))}
            fr["b:arm_r"] = {"rotate": .6 * laugh * env}
            fr["b:foot_l"] = {"rotate": 2.2 * env * math.sin(TAU * x / .68)}
            fr["b:foot_r"] = {"rotate": -2.0 * env * math.sin(TAU * x / .68 + 1.9)}
            return fr
        # back on the start pose: heavy lids, the head sinks, eyes shut — the idle's pose at the end
        x = t - W_OUT
        D = W_END - W_OUT
        droop = ease(clamp((x - .1) / (D - .3)))
        breath(fr, t, 3.0, 1.8 * droop, head=head_at(droop))
        feet(fr, t, .3 * droop)
        show(fr, "face_drowsy", 1)
        show(fr, "face_asleep", 1 if x >= .55 else 0)
        return fr

    # point: a snort, CUT to the pointing drawing (the arm stretched out at BUY BONUS, a sly look),
    # two little jabs of the finger, CUT back, heavy lids, dozes off — ends on the idle's pose
    P_IN, P_OUT, P_END = .40, 2.6, 3.6

    def point(t, lift=0.0):
        """lift: extra degrees up for the arm (the phone layout's BUY BONUS sits higher, 2026-12-03)"""
        fr = {}
        if t < P_IN or t >= P_OUT:
            return win(t if t < P_IN else W_OUT + (t - P_OUT))   # the same snort / doze-off as the win
        x = t - P_IN
        D = P_OUT - P_IN
        for nm in ("point_body", "point_head", "point_arm"):
            show(fr, nm, 1)
        show(fr, "unicorn", 0)                  # the whole figure is the pointing drawing meanwhile
        fr["a:face_asleep"] = fr["a:face_drowsy"] = None
        env = ease(clamp(x / .25)) * ease(clamp((D - .05 - x) / .35))
        jab = sum(math.exp(-((x - c) / .07) ** 2) for c in (.45, .75, 1.35))
        up = lift * ease(clamp(x / .2)) * ease(clamp((D - x) / .2))
        fr["b:point_arm_b"] = {"rotate": up + env * (.3 * math.sin(TAU * x / 1.6)) - 1.1 * jab}
        # (the head holds still: its layer's soft edge over the fur collar ghosted the fur when it moved)
        return fr

    rig.clip("idle", 6.0, idle)
    rig.clip("idle2", I2, idle2)
    rig.clip("win", W_END, win)
    rig.clip("point", P_END, point)
    step_cuts(rig)
    # straight alpha (2026-12-03): the atlases go through a palette compressor, which wrecks PMA
    # files; herofx.js loads them with premultiplyOnUpload
    rig.straight = True
    rig.write(OUT)


if __name__ == "__main__":
    build()
