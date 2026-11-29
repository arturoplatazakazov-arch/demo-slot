"""UNIQristmas: the gift-wrap screen transition's art (ChatGPT, raw sheets in
front/img/uniqorn-christmas/src/gift/) -> front/img/uniqorn-christmas/gift/.

    python3 scripts/uniqorn_christmas_giftwrap.py

  paper.jpg   the wrapping paper, a seamless square tile (as generated)
  ribbon.png  the gold satin ribbon, horizontal, cut out of #00FF00 and made seamless
              left-to-right (its ends crossfaded), for background-repeat: repeat-x
  ribbon_v.png the same ribbon turned upright (repeat-y)
  bow.png     the bow, cut out of #00FF00 and trimmed
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from uniqorn_christmas_decor import key_alpha, trim  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..', 'front', 'img', 'uniqorn-christmas')
SRC = os.path.join(ROOT, 'src', 'gift')
OUT = os.path.join(ROOT, 'gift')


def cut(name):
    rgb = np.array(Image.open(os.path.join(SRC, f'{name}.png')).convert('RGB')).astype(np.float32)
    out, a = key_alpha(rgb, 'green')
    return np.dstack([out, a * 255])


def main():
    os.makedirs(OUT, exist_ok=True)
    Image.open(os.path.join(SRC, 'paper.png')).convert('RGB').save(os.path.join(OUT, 'paper.jpg'), quality=94)

    r = cut('ribbon')
    rows = np.nonzero((r[..., 3] > 128).mean(1) > 0.9)[0]
    band = r[rows.min() - 3:rows.max() + 4, 8:-8]          # the ribbon rows, its ragged ends dropped
    k = 160
    w = band.shape[1]
    seam = band[:, :w - k].copy()
    ramp = np.linspace(0, 1, k)[None, :, None]
    seam[:, :k] = band[:, w - k:] * (1 - ramp) + band[:, :k] * ramp
    rib = Image.fromarray(np.clip(seam, 0, 255).astype(np.uint8), 'RGBA')
    rib.save(os.path.join(OUT, 'ribbon.png'), optimize=True)
    rib.transpose(Image.ROTATE_90).save(os.path.join(OUT, 'ribbon_v.png'), optimize=True)

    b, _ = trim(cut('bow'), pad=6)
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'bow.png'), optimize=True)
    for f in sorted(os.listdir(OUT)):
        print(f, Image.open(os.path.join(OUT, f)).size)


if __name__ == '__main__':
    main()
