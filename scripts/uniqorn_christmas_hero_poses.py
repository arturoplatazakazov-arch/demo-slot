"""UNIQristmas hero: drawn poses (replacement animation) + a breathing mesh on the start pose.

    python -I scripts/uniqorn_christmas_hero_poses.py

Start pose = the hero with his free arm resting (src/hero/poses/base_rest.png, a ChatGPT edit of
the designer's drawing), as ONE weighted mesh (breathing, head drift, boots sway). Faces drawn on
that pose: drowsy (heavy lids), asleep (eyes shut, mouth open); a blink = the asleep eyes only.
The pointing pose is the designer's original art (src/hero/santa_src.png), reached through a
drawn in-between (poses/arm_mid.png), with the wink face (parts/face_wink).
Every redraw is registered onto santa_src by ECC. The armchair (parts/chair) never moves.
Clips:
    idle   8 s loop: breathing, two blinks, boots sway slowly
    sleep  11 s: gets drowsy, head droops, falls asleep and snores, startles awake
    point  2.6 s: only the arm: rest -> lift -> mid -> point (short dissolves), a wink, back down
    toast  2.8 s: the win — a jolt into the toast drawing (poses/gen_toast.png), a happy bounce, back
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
OUT = ROOT / "front/img/uniqorn-christmas/spine/hero"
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
    g = np.array(Image.open(path).convert("RGB")).astype(np.float32)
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


def build():
    orig = rgba(SRC / "santa_src.png")
    ref = on_white(orig)
    # the start pose (2026-12-02): the WHOLE ChatGPT redraw with the horse snout (src/snout/out/
    # base_rest.png) — no patching of the new snout onto the old drawing any more (the nose broke at
    # every seam). The emotions were redrawn FROM it changing only the eyes and the mouth (src/snout/
    # out2/), and only those two areas are taken from them, so the nose is always this one.
    base_rgb, _ = register(SNOUT_OUT / "base_rest.png", ref)
    hb = np.zeros((H, W), bool)
    fx0, fy0, fx1, fy1 = FACE_BOX
    hb[fy0 - 80:fy1, fx0 - 120:fx1 + 30] = True

    def head_fit(g):
        # a redraw already in santa_src px: a local fit on the head
        wl = ha.ecc(base_rgb, g, mask=hb, scale=1.0)
        return ha.warp_to(g, wl, (W, H))

    base = cut_white(base_rgb, orig[..., 3])
    base[..., 3] *= 1 - paper_mask(base_rgb, np.ones((H, W), np.float32))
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
    rig.part("chair", rgba(SRC / "parts/chair.png"), "chair_b")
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
    chair = rgba(SRC / "parts/chair.png")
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
    toast_rgb, _ = register(SNOUT_OUT / "base_toast.png", ref)     # (with the horse snout, 2026-12-02)
    toast = cut_white(toast_rgb, orig[..., 3])
    # the raised cuff meets the white background in the redraw: the cut leaves ragged bits along it
    # ("broken textures under the arm") — open the silhouette there and re-feather its edge
    zone = field(TOAST_ARM, 1) > .5
    zone = cv2.dilate(zone.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
    solid = (toast[..., 3] > 128).astype(np.uint8)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    clean = cv2.morphologyEx(solid, cv2.MORPH_OPEN, ker)
    clean = ha.components(clean > 0, 3000)
    soft = cv2.GaussianBlur(clean.astype(np.float32), (0, 0), 1.0)
    toast[..., 3] = np.where(zone, np.minimum(toast[..., 3], soft * 255), toast[..., 3])
    # and the fur the cut took for background (white enclosed by the figure): small holes there are
    # filled back with the redraw's own pixels
    n, lab, st, _ = cv2.connectedComponentsWithStats((1 - clean).astype(np.uint8))
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    holes = np.isin(lab, [i for i in range(1, n) if i not in border and st[i, cv2.CC_STAT_AREA] < 2500]) & zone
    holes = cv2.dilate(holes.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    toast[..., :3] = np.where(holes[..., None], toast_rgb, toast[..., :3])
    toast[..., 3] = np.where(holes, 255, toast[..., 3])
    comp = over(chair, frame(toast))
    d = ha.changed(comp, comp_base, 28, 2.0)
    yy, xx = np.mgrid[0:FH, 0:FW]
    d &= yy < 860                                   # the legs / boots are the same drawing
    d = ha.components(cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)) > 0, 3000)
    d = ha.fill_holes(d)
    m = ha.feather(d, 12, 6.0)
    # split into parts on their own bones (2026-11-30, user: "the seat stays still, the limbs, the head
    # and the breathing move"). The upper body is laid FULLY opaque over the base mesh (not only where
    # the drawing differs): under the raised arm the base mesh still has the old resting glass arm, and
    # any gap would show it ("broken textures under the arm"). The arm part sits on top of a body
    # layer that keeps the arm's own pixels, so its small rotation never opens a hole. The legs keep
    # the diff mask, so the base mesh's boots still show (and sway) there.
    def to_frame_mask(poly, blur):
        f = field(poly, blur)
        return frame(np.dstack([f * 255] * 4))[..., 3] / 255
    yyf = np.mgrid[0:FH, 0:FW][0].astype(np.float32)
    upper = np.clip((s2f((0, 800))[1] - yyf) / 40 + .5, 0, 1)          # 1 above the belt, 0 on the legs
    w_head = to_frame_mask(TOAST_HEAD, 10)
    w_arm = to_frame_mask(TOAST_ARM, 8)
    fig_a = comp[..., 3] / 255
    # nothing of the redraw below the belt (2026-11-30): its boots sat on the chest bone over the base
    # mesh's swaying boots and the two overlapped ("the feet break"); the legs are the base mesh only
    body_a = fig_a * upper * (1 - w_head)                             # arm pixels stay in the body layer
    parts = (("toast_body", body_a * (1 - upper) + body_a * upper, "chest"),
             ("toast_head", fig_a * w_head, "head"),
             ("toast_arm", fig_a * w_arm * upper, "toast_arm_b"))
    rig.bone("toast_arm_b", "chest", fxy(s2f(TOAST_SHOULDER)))
    for nm, a_, bone in parts:
        ov = comp.copy()
        ov[..., 3] = a_ * 255
        rig.part(nm, ov, bone, visible=False)

    def show(fr, slot, k):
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

    def asleep(t):
        """6 s loop: fast asleep, head on the chest, two slow deep snoring breaths"""
        fr = {}
        breath(fr, t, 3.0, 1.8, head=head_at(1.0), drift=6.0)
        feet(fr, t, .3, period=6.0)
        show(fr, "face_asleep", 1)
        return fr

    def wake(t):
        """1.6 s: a snort, the head snaps up, eyes half open (sleepy), a heavy blink; ends sleepy"""
        fr = {}
        jolt = math.exp(-((t - .22) / .12) ** 2)
        up = out_cubic(clamp((t - .12) / .35))
        droop = 1 - (1 - SLEEPY) * up
        breath(fr, t, 3.0 - .6 * up, 1.8 - .8 * up, head=head_at(droop, jolt))
        feet(fr, t, .3 + .7 * up)
        show(fr, "face_asleep", 1 - clamp((t - .3) / .1) + bump(t, 1.0, 1.3))
        show(fr, "face_drowsy", clamp((t - .28) / .1))
        return fr

    def drowsy(t):
        """6 s loop: awake but sleepy: heavy lids, slow breaths, long slow blinks and a doze-off
        nod that he catches"""
        fr = {}
        nod = bump(t, 3.4, 4.6) ** 1.5
        catch = math.exp(-((t - 4.55) / .1) ** 2)
        breath(fr, t, 3.0, 1.2, head=head_at(SLEEPY + .45 * nod, .6 * catch), drift=6.0)
        feet(fr, t, .7, period=6.0)
        show(fr, "face_drowsy", 1)
        show(fr, "face_asleep", max(bump(t, 1.4, 1.85), clamp((t - 3.6) / .25) * clamp((4.5 - t) / .08)))
        return fr

    def doze(t):
        """3 s: lids get heavier, the head sinks, he is asleep; ends on the asleep loop's pose"""
        fr = {}
        d = ease(clamp((t - .3) / 2.2))
        breath(fr, t, 3.0, 1.2 + .6 * d, head=head_at(SLEEPY + (1 - SLEEPY) * d), drift=6.0)
        feet(fr, t, .7 - .4 * d, period=6.0)
        show(fr, "face_drowsy", 1)
        show(fr, "face_asleep", bump(t, .6, 1.0) + clamp((t - 1.5) / .35))
        return fr

    def point(t):
        """replacement animation of the arm only (the body never shifts): rest -> lift -> mid ->
        point, each drawing dissolving into the next over a few frames; hold the point with a wink;
        then the same way back down"""
        fr = {}
        # the overlays are drawn on the setup pose: the body holds still (the transition into this
        # clip mixes the breathing out)
        seq = ["unicorn", "pose_lift", "pose_mid", "pose_point"]
        up = [.30, .42, .54]          # dissolve centres going up
        down = [2.05, 2.17, 2.29]     # and going down
        D = .07                       # dissolve half-width
        def level(t):
            """continuous index into seq: 0..3"""
            x = 0.0
            for c in up:
                x += clamp((t - (c - D)) / (2 * D))
            for c in down:
                x -= clamp((t - (c - D)) / (2 * D))
            return x
        lv = level(t)
        # each drawing fades in ON TOP of the previous one (which stays opaque under it), so the
        # body never turns see-through mid-dissolve; a drawing hides once the next is fully in
        for i, nm in enumerate(seq[1:], 1):
            a_ = clamp(lv - (i - 1))
            if lv >= i + 1:
                a_ = 0.0
            show(fr, nm, a_)
        wk = clamp((t - .75) / .08) * clamp((1.85 - t) / .08) if lv > 2.99 else 0.0
        show(fr, "face_wink", wk)
        # still sleepy: heavy lids before and after the wink
        show(fr, "face_drowsy", 1 - wk)
        return fr

    def toast(t):
        """2.8 s win: he jolts awake into the toast drawing (glass up, big grin) and laughs: the seat
        never moves — only the head nods, the glass arm clinks, the chest heaves with the laugh,
        the boots kick a little; then back to the sleepy pose (the clip after it is 'drowsy')"""
        fr = {}
        k = clamp((t - .06) / .1) * clamp((2.62 - t) / .14)
        for nm in ("toast_body", "toast_head", "toast_arm"):
            show(fr, nm, k)
        show(fr, "face_drowsy", 1 - k)
        env = clamp((t - .12) / .2) * clamp((2.45 - t) / .35)
        laugh = math.sin(TAU * t / .34)                       # ~3 laughs a second
        fr["b:chest"] = {"scale": (1 + .004 * env * (1 + laugh), 1 + .012 * env * (1 + laugh))}
        jolt = math.exp(-((t - .14) / .08) ** 2)
        fr["b:head"] = {"rotate": (1.6 * laugh * env - 2.2 * jolt), "translate": (0, 2.2 * env * (1 + laugh) + 4 * jolt)}
        lift = ease(clamp((t - .1) / .3)) * clamp((2.5 - t) / .3)
        # only the raised drawn arm moves (its own bone); the base mesh's resting arm stays put under it
        fr["b:toast_arm_b"] = {"rotate": -.8 * lift + .6 * math.sin(TAU * t / .26) * env}
        fr["b:arm_r"] = {"rotate": .6 * laugh * env}
        feet(fr, t, 1.0, period=8.0)                        # the same slow sway as at rest
        return fr

    rig.clip("toast", 2.8, toast)
    rig.clip("asleep", 6.0, asleep)
    rig.clip("wake", 1.6, wake)
    rig.clip("drowsy", 6.0, drowsy)
    rig.clip("doze", 3.0, doze)
    rig.clip("point", 2.6, point)
    rig.write(OUT)


if __name__ == "__main__":
    build()
