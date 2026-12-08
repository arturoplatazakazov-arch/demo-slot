"""Round 3: strip the painted (generated) SCATTER lettering off the scatter art; the word is set in Cinzel by CSS.
The gold letters (+ their dark outline) on the cloud are masked by colour inside the text band and inpainted
from the surrounding cloud.   olympus_r3_scatter_clean.py SRC DST"""
import sys
import cv2
import numpy as np
from PIL import Image
src, dst = sys.argv[1:3]
im = np.asarray(Image.open(src).convert("RGBA")).copy()
H, W = im.shape[:2]
rgb = im[..., :3].astype(np.float32) / 255
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx, mn = rgb.max(2), rgb.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
y0, y1, x0, x1 = int(.69 * H), int(.92 * H), int(.03 * W), int(.97 * W)
band = np.zeros((H, W), bool); band[y0:y1, x0:x1] = True
letters = band & ((sat > .28) | (mx < .45)) & (im[..., 3] > 30)
m = cv2.dilate(letters.astype(np.uint8) * 255, np.ones((5, 5), np.uint8), iterations=2)
bgr = cv2.cvtColor(im[..., :3], cv2.COLOR_RGB2BGR)
fill = cv2.inpaint(bgr, m, 9, cv2.INPAINT_TELEA)
im[..., :3] = cv2.cvtColor(fill, cv2.COLOR_BGR2RGB)
# alpha: where the letters stuck out of the cloud, take the cloud's own outline (close the alpha over the band)
a = im[..., 3]
closed = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
a2 = a.copy(); a2[m > 0] = np.minimum(a[m > 0], cv2.erode(closed, np.ones((15, 15), np.uint8))[m > 0])
im[..., 3] = a2
Image.fromarray(im).save(dst)
print(dst, int(letters.sum()))
