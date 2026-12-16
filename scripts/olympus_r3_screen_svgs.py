"""Olympus Thunder · Round 3 -> one layered SVG per screen (desk/mob x base/bonus/wheel).

    python scripts/olympus_r3_screen_svgs.py LAYER_DIR OUT_DIR

LAYER_DIR = output of olympus_figma_layers.py r3 (states solid_desk_base, solid_desk_fs, solid_mob_base,
solid_mob_fs, wheel_desk, wheel_mob). Each SVG is one frame; its children are the captured layers,
bottom to top, named (= layers in Figma). Mobile captures are 2x: frames are 390x844 with 2x bitmaps.
"""
import base64, html, io, json, sys
from pathlib import Path
from PIL import Image

LAY, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
STATES = {"solid_desk_base": "olympus-r3_desk_base", "solid_desk_fs": "olympus-r3_desk_bonus", "wheel_desk": "olympus-r3_desk_wheel",
          "solid_mob_base": "olympus-r3_mob_base", "solid_mob_fs": "olympus-r3_mob_bonus", "wheel_mob": "olympus-r3_mob_wheel"}


def href(im, jpg=False):
    b = io.BytesIO()
    if jpg:
        im.convert("RGB").save(b, "JPEG", quality=92); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    im.save(b, "PNG", optimize=True); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


for state, fname in STATES.items():
    d = LAY / state
    if not (d / "layers.json").exists(): continue      # a partial capture (e.g. only the wheel states)
    L = json.loads((d / "layers.json").read_text())
    k = 2 if L["width"] == 780 else 1
    fw, fh = L["width"] // k, L["height"] // k
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{fw}" height="{fh}" viewBox="0 0 {fw} {fh}">']
    for l in L["layers"]:
        im = Image.open(d / l["file"]).convert("RGBA")
        bb = im.getbbox()
        if not bb: continue
        opaque = l["name"].startswith(("background", "screen_under"))
        if not opaque:
            im = im.crop(bb); ox, oy = l["x"] + bb[0], l["y"] + bb[1]
        else:
            ox, oy = l["x"], l["y"]
        out.append(f'<image id="{html.escape(l["name"], quote=True)}" x="{ox / k:.1f}" y="{oy / k:.1f}" width="{im.size[0] / k:.1f}"'
                   f' height="{im.size[1] / k:.1f}" preserveAspectRatio="none" href="{href(im, opaque)}"/>')
    out.append("</svg>")
    p = OUT / f"{fname}.svg"
    p.write_text("".join(out))
    print(p.name, f"{p.stat().st_size / 1e6:.1f} MB", len(out) - 2, "layers")
