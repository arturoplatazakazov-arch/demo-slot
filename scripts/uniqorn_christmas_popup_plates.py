"""UNIQristmas: the popup plates from the designer's PSB (2026-12-02, UNIQristmas.psb_5x6_Desk_v1.psb).

    python -I scripts/uniqorn_christmas_popup_plates.py PSB

Group "Popup's" -> one plate per popup: the title, the amount box (input) and the decor around it
(trees, leaves, gifts, crown, ...). Left out: the dim fill, the rays (the Spine popup draws its own),
the flying coins (the game's coin rain stays as it is) and the amount / count type layers (DOM text).
The corner decor of the popup screen (js/uniqorn-christmas/decor.js) is not in here and is unchanged.

Smart objects of hidden groups come back blank from psd-tools, so each one is drawn from its own
embedded PSB/PNG, warped onto its transform quad, at SCALE x the layout (the art inside is 1.5-14x).
Output: front/img/uniqorn-christmas/popups/<plate>.png (old ones kept in popups/_v1/) and the rects
the game needs (fractions of the plate), printed as JSON for slot.js / uniqorn_christmas_popups.py.
"""
import io
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image
from psd_tools import PSDImage

ROOT = os.path.join(os.path.dirname(__file__), '..', 'front', 'img', 'uniqorn-christmas', 'popups')
SCALE = 2
GROUPS = {
    'Big_win': 'big', 'Mega_Win': 'mega', 'Epic_Win': 'epic', 'Buy Free Spins': 'buy',
    'bonus_spins_win': 'fs_win', 'bonus_spins_total_win': 'fs_total',
}
# flying coins are the game's coin rain; the buy popup's two coin piles are part of its plate
SKIP_COINS = {'big', 'mega', 'epic', 'fs_win', 'fs_total'}


def so_image(layer):
    d = layer.smart_object.data
    try:
        im = PSDImage.open(io.BytesIO(d)).composite()
    except Exception:
        im = Image.open(io.BytesIO(d))
    return np.array(im.convert('RGBA')).astype(np.float32)


def quad(layer):
    try:
        tb = layer.smart_object.transform_box
        if tb:
            return np.float32(tb).reshape(4, 2)
    except Exception:
        pass
    x0, y0, x1, y1 = layer.bbox
    return np.float32([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])


def over(dst, src):
    sa = src[..., 3:4] / 255
    da = dst[..., 3:4] / 255
    oa = sa + da * (1 - sa)
    rgb = (src[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    return np.dstack([rgb, oa[..., 0] * 255])


def draw(canvas, layer, size):
    if layer.kind == 'smartobject':
        im = so_image(layer)
        h, w = im.shape[:2]
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        M = cv2.getPerspectiveTransform(src, quad(layer) * SCALE)
        pm = im.copy()
        pm[..., :3] *= pm[..., 3:4] / 255
        out = cv2.warpPerspective(pm, M, size, flags=cv2.INTER_AREA, borderValue=(0, 0, 0, 0))
        a = out[..., 3:4]
        out[..., :3] = np.where(a > 0, out[..., :3] * 255 / np.maximum(a, 1e-3), 0)
        op = layer.opacity / 255
        out[..., 3] *= op
        return over(canvas, out)
    if layer.kind == 'pixel':
        im = layer.composite(force=True)
        if im is None:
            return canvas
        x0, y0, x1, y1 = layer.bbox
        im = np.array(im.convert('RGBA').resize(((x1 - x0) * SCALE, (y1 - y0) * SCALE), Image.LANCZOS)).astype(np.float32)
        tmp = np.zeros_like(canvas)
        tmp[y0 * SCALE:y0 * SCALE + im.shape[0], x0 * SCALE:x0 * SCALE + im.shape[1]] = im
        return over(canvas, tmp)
    return canvas


def build(psb_path):
    psb = PSDImage.open(psb_path)
    pops = [g for g in psb if g.name == "Popup's"][0]
    W, H = psb.size
    size = (W * SCALE, H * SCALE)
    v1 = os.path.join(ROOT, '_v1')
    os.makedirs(v1, exist_ok=True)
    rects = {}
    for g in pops:
        name = GROUPS.get(g.name)
        if not name:
            continue
        canvas = np.zeros((size[1], size[0], 4), np.float32)
        texts = {}
        btns = {}

        def walk(layers, in_coins=False):
            nonlocal canvas
            for c in layers:
                if not c.visible or c.kind == 'solidcolorfill' or c.name.startswith('rays'):
                    continue
                coins = in_coins or c.name.startswith('coins')
                if c.kind == 'type':
                    texts[c.name] = c.bbox
                    continue
                if c.is_group():
                    if coins and name in SKIP_COINS:
                        continue
                    walk(c, coins)
                    continue
                if c.name in ('accept', 'delete'):
                    btns[c.name] = c.bbox
                canvas = draw(canvas, c, size)
        walk(g)
        a = canvas[..., 3] > 2
        ys, xs = np.nonzero(a)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        plate = canvas[y0:y1, x0:x1]
        dst = os.path.join(ROOT, f'{name}.png')
        if os.path.exists(dst) and not os.path.exists(os.path.join(v1, f'{name}.png')):
            shutil.copy(dst, os.path.join(v1, f'{name}.png'))
        Image.fromarray(np.clip(plate, 0, 255).astype(np.uint8), 'RGBA').save(dst, optimize=True)
        pw, ph = (x1 - x0) / SCALE, (y1 - y0) / SCALE
        ox, oy = x0 / SCALE, y0 / SCALE

        def frac(b):
            return [round((b[0] - ox) / pw, 4), round((b[1] - oy) / ph, 4), round((b[2] - ox) / pw, 4), round((b[3] - oy) / ph, 4)]
        rects[name] = {'w': round(pw), 'h': round(ph), 'center': [round(ox + pw / 2), round(oy + ph / 2)],
                       'texts': {k: frac(v) for k, v in texts.items()}, 'btns': {k: frac(v) for k, v in btns.items()}}
        print(name, plate.shape[1], 'x', plate.shape[0], 'layout', round(pw), 'x', round(ph))
    print(json.dumps(rects, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    build(sys.argv[1])
