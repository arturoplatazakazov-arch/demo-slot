"""A tiny offline Spine 4.1 JSON renderer for the code-generated rigs (sa.Rig / hero rigs):
bones (translate / rotate / scale, no shear), region + weighted-mesh attachments, slot rgba,
normal / additive blend, PMA atlas, linear keys only. For frame-by-frame checks at full res.

    python -I scripts/spine_mini_render.py SKEL_DIR CLIP T [T ...] --out DIR [--box W H] [--bg r,g,b]
    (T in seconds; writes DIR/<clip>_<t>.png)
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def load_atlas(d):
    at = next(Path(d).glob("*.atlas")).read_text().splitlines()
    pages, regs, page, cur = {}, {}, None, None
    for ln in at:
        if not ln.strip():
            continue
        if ":" not in ln:
            if re.search(r"\.png(\?.*)?$", ln):
                fn = re.sub(r"\?.*$", "", ln)
                page = np.asarray(Image.open(Path(d) / fn).convert("RGBA")).astype(np.float32) / 255
                if "pma:true" not in "\n".join(at):          # a straight-alpha atlas: premultiply here
                    page = page.copy()
                    page[..., :3] *= page[..., 3:4]
                pages[fn] = page
                cur = None
            else:
                cur = ln.strip()
                regs[cur] = {"page": page}
        elif cur:
            k, v = ln.split(":", 1)
            if k.strip() == "bounds":
                x, y, w, h = map(int, v.split(","))
                regs[cur]["img"] = regs[cur]["page"][y:y + h, x:x + w]
    return regs


def sample(tl, t, keys):
    if not tl:
        return None
    if t <= tl[0]["time"] if "time" in tl[0] else t <= 0:
        k = tl[0]
        return [k.get(x, d) for x, d in keys]
    prev = tl[0]
    for k in tl[1:]:
        kt = k.get("time", 0)
        if t < kt:
            pt = prev.get("time", 0)
            f = 0 if prev.get("curve") == "stepped" else ((t - pt) / (kt - pt) if kt > pt else 0)
            return [prev.get(x, d) + (k.get(x, d) - prev.get(x, d)) * f for x, d in keys]
        prev = k
    return [prev.get(x, d) for x, d in keys]


def color_at(tl, t):
    def hx(h):
        return [int(h[i:i + 2], 16) / 255 for i in range(0, 8, 2)]
    if not tl:
        return None
    if t <= tl[0].get("time", 0):
        return hx(tl[0]["color"])
    prev = tl[0]
    for k in tl[1:]:
        if t < k.get("time", 0):
            pt, kt = prev.get("time", 0), k["time"]
            f = 0 if prev.get("curve") == "stepped" else (t - pt) / (kt - pt)
            a, b = hx(prev["color"]), hx(k["color"])
            return [x + (y - x) * f for x, y in zip(a, b)]
        prev = k
    return hx(prev["color"])


class Skel:
    def __init__(self, d):
        self.d = Path(d)
        self.j = json.loads((self.d / "animation.json").read_text())
        self.regs = load_atlas(d)
        self.bones = self.j["bones"]
        self.atts = self.j["skins"][0]["attachments"]

    def world(self, anim, t):
        A = self.j["animations"].get(anim, {}) if anim else {}
        ab = A.get("bones", {})
        W = {}
        for b in self.bones:
            tl = ab.get(b["name"], {})
            x, y = b.get("x", 0), b.get("y", 0)
            r = b.get("rotation", 0)
            sx, sy = b.get("scaleX", 1), b.get("scaleY", 1)
            v = sample(tl.get("translate"), t, (("x", 0), ("y", 0)))
            if v:
                x, y = x + v[0], y + v[1]
            v = sample(tl.get("rotate"), t, (("value", 0),))
            if v:
                r += v[0]
            v = sample(tl.get("scale"), t, (("x", 1), ("y", 1)))
            if v:
                sx, sy = sx * v[0], sy * v[1]
            c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
            L = np.array([[c * sx, -s * sy, x], [s * sx, c * sy, y], [0, 0, 1]])
            W[b["name"]] = W[b["parent"]] @ L if "parent" in b else L
        return W

    def render(self, anim, t, box=(1312, 1172), bg=None, skip=()):
        FW, FH = box
        out = np.zeros((FH, FW, 4), np.float32)
        if bg is not None:
            out[..., :3] = np.array(bg, np.float32) / 255
            out[..., 3] = 1
        W = self.world(anim, t)
        A = self.j["animations"].get(anim, {}) if anim else {}
        to_px = np.array([[1, 0, FW / 2], [0, -1, FH / 2], [0, 0, 1]])
        for sl in self.j["slots"]:
            nm = sl["name"]
            if nm in skip:
                continue
            col = color_at(A.get("slots", {}).get(nm, {}).get("rgba"), t)
            if col is None:
                h = sl.get("color", "ffffffff")
                col = [int(h[i:i + 2], 16) / 255 for i in range(0, 8, 2)]
            an = sl.get("attachment")
            for k in A.get("slots", {}).get(nm, {}).get("attachment", []):
                if k.get("time", 0) <= t:
                    an = k["name"]
            if col[3] <= 0.002 or not an:
                continue
            att = self.atts[nm][an]
            typ = att.get("type", "region")
            reg = self.regs[att.get("path", an)]["img"]
            tint = np.array([col[0] * col[3], col[1] * col[3], col[2] * col[3], col[3]], np.float32)
            layer = np.zeros_like(out)
            if typ == "region":
                h, w = reg.shape[:2]
                sx, sy = att.get("scaleX", 1), att.get("scaleY", 1)
                aw, ah = att["width"] * sx, att["height"] * sy
                # image px -> attachment local -> bone -> canvas
                M_img = np.array([[aw / w, 0, att.get("x", 0) - aw / 2], [0, -ah / h, att.get("y", 0) + ah / 2], [0, 0, 1]])
                M = to_px @ W[sl["bone"]] @ M_img
                layer = cv2.warpAffine(reg, M[:2], (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            else:
                v = att["vertices"]
                uvs = np.array(att["uvs"]).reshape(-1, 2)
                n = len(uvs)
                pts = np.zeros((n, 2))
                i = 0
                for k in range(n):
                    c = int(v[i]); i += 1
                    p = np.zeros(2)
                    for _ in range(c):
                        bi, bx, by, wgt = int(v[i]), v[i + 1], v[i + 2], v[i + 3]; i += 4
                        q = W[self.bones[bi]["name"]] @ np.array([bx, by, 1])
                        p += wgt * q[:2]
                    pts[k] = (to_px @ np.array([p[0], p[1], 1]))[:2]
                h, w = reg.shape[:2]
                src = uvs * [w, h]
                tri = np.array(att["triangles"]).reshape(-1, 3)
                for a, b, c in tri:
                    s3 = np.float32([src[a], src[b], src[c]])
                    d3 = np.float32([pts[a], pts[b], pts[c]])
                    x0, y0 = np.floor(d3.min(0)).astype(int) - 1
                    x1, y1 = np.ceil(d3.max(0)).astype(int) + 2
                    x0, y0 = max(x0, 0), max(y0, 0)
                    x1, y1 = min(x1, FW), min(y1, FH)
                    if x1 <= x0 or y1 <= y0:
                        continue
                    M = cv2.getAffineTransform(s3, np.float32(d3 - [x0, y0]))
                    patch = cv2.warpAffine(reg, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
                    cv2.fillConvexPoly(m, np.int32(np.round((d3 - [x0, y0]) * 16)), 1, cv2.LINE_8, 4)
                    m = cv2.dilate(m, np.ones((2, 2), np.uint8)).astype(bool)
                    sub = layer[y0:y1, x0:x1]
                    sub[m] = patch[m]
            layer *= tint
            if sl.get("blend") == "additive":
                out[..., :3] += layer[..., :3]
            else:
                out = layer + out * (1 - layer[..., 3:4])
        return out


def save(img, path):
    a = np.clip(img[..., 3:4], 1e-6, 1)
    rgb = np.where(img[..., 3:4] > 0, img[..., :3] / a, 0)
    Image.fromarray((np.clip(np.dstack([rgb, img[..., 3]]), 0, 1) * 255).astype(np.uint8), "RGBA").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("skel")
    ap.add_argument("clip")
    ap.add_argument("times", nargs="+", type=float)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bg", default="59,26,46")
    a = ap.parse_args()
    sk = Skel(a.skel)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    bg = tuple(int(x) for x in a.bg.split(","))
    for t in a.times:
        save(sk.render(a.clip, t, bg=bg), Path(a.out) / f"{a.clip}_{t:.2f}.png")
