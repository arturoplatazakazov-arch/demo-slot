"""One Figma board (SVG) per Olympus variant from the layered captures of olympus_figma_layers.py.

    python scripts/olympus_figma_board.py VARIANT LAYER_DIR OUT.svg

Sections: 01 Glass underlay (desk/mob x base/bonus) · 02 Solid underlay · 03 logo x3 · 04 assets
(backgrounds, symbols, plates, buttons, titles) · 05 popups desk + mob. Every screen is a nested <svg>
(= a frame in Figma) whose children are the captured layers, bottom to top, named.
Mobile captures are 2x: the frames are 390x844 with 2x bitmaps inside.
"""
import base64, html, io, json, sys
from pathlib import Path
from PIL import Image

VAR, LAY, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
ROOT = Path(__file__).resolve().parents[1] / "front/img/olympus-thunder"
D = ROOT / VAR
SYM = D / ("symbols_classic" if VAR == "tides2" else "symbols")
TITLE = {"tides2": "Olympus Thunder · Tides 2", "tides3": "Olympus Thunder · Tides 3"}[VAR]
W, PAD, GAP = 5000, 100, 60
body = []
PARTS = []      # (name, x, y, w, h, standalone svg) -> uploaded one by one (Figma MCP: <= 10 MB per asset)
LABELS = []     # (text, x, y, size, color) -> drawn as Figma text by the arranging script
y = PAD


def href(im, jpg=False):
    b = io.BytesIO()
    if jpg:
        im.convert("RGB").save(b, "JPEG", quality=90); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    im.save(b, "PNG", optimize=True); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def esc(s): return html.escape(str(s), quote=True)
def text(t, x, yy, size, fill="#ffffff", weight=700):
    LABELS.append((str(t), x, yy - size, size, fill, weight))
    body.append(f'<text x="{x}" y="{yy}" font-family="Inter" font-size="{size}" font-weight="{weight}" fill="{fill}">{esc(t)}</text>')


def heading(t):
    global y
    y += 60
    body.append(f'<rect x="0" y="{y}" width="{W}" height="8" fill="#ffd75a"/>'); y += 110
    text(t, PAD, y, 84); y += 70


def screen(name, x, yy, label):
    """returns (svg, w, h) of one captured state as a frame"""
    d = LAY / name
    L = json.loads((d / "layers.json").read_text())
    k = 2 if L["width"] == 780 else 1
    fw, fh = L["width"] // k, L["height"] // k
    parts = [f'<svg id="{esc(label)}" x="{x}" y="{yy}" width="{fw}" height="{fh}" viewBox="0 0 {fw} {fh}" overflow="hidden">']
    for l in L["layers"]:
        im = Image.open(d / l["file"]).convert("RGBA")
        bb = im.getbbox()
        if not bb: continue
        opaque = l["name"].startswith(("background", "screen_under"))
        if not opaque:
            im = im.crop(bb); ox, oy = l["x"] + bb[0], l["y"] + bb[1]
        else:
            ox, oy = l["x"], l["y"]
        parts.append(f'<image id="{esc(l["name"])}" x="{ox / k:.1f}" y="{oy / k:.1f}" width="{im.size[0] / k:.1f}" height="{im.size[1] / k:.1f}"'
                     f' preserveAspectRatio="none" href="{href(im, opaque)}"/>')
    parts.append("</svg>")
    inner = "".join(parts[1:-1])
    PARTS.append((label, x, yy, fw, fh, f'<svg xmlns="http://www.w3.org/2000/svg" width="{fw}" height="{fh}" viewBox="0 0 {fw} {fh}">{inner}</svg>'))
    return "".join(parts), fw, fh


def row(items, cap_size=30):
    """items: (state, label) -> lays the frames out left to right with labels above"""
    global y
    x = PAD; h = 0
    for st, label in items:
        svg, fw, fh = screen(st, x, y + 50, label)
        text(label, x, y + 34, cap_size, "#9fd8ff", 600)
        body.append(svg)
        x += fw + GAP; h = max(h, fh)
    y += h + 50 + GAP


def assets(title, items, scale=1.0, maxh=None):
    """items: (layer name, PIL image, caption)"""
    global y
    text(title, PAD, y + 44, 44); y += 80
    x = PAD; h = 0
    body.append(f'<g id="{esc(title)}">')
    gx0, gy0, gpart, gw, gh = PAD, y, [], 0, 0
    for name, im, cap in items:
        bb = im.getbbox()
        if bb and not name.startswith("bg_"): im = im.crop(bb)
        w, hh = im.size[0] * scale, im.size[1] * scale
        if maxh and hh > maxh: w, hh = w * maxh / hh, maxh
        if x > PAD and x + w > W - PAD: y += h + 80; x = PAD; h = 0
        tag = f'<image id="{esc(name)}" x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{hh:.0f}" preserveAspectRatio="none" href="{href(im, name.startswith("bg_"))}"/>'
        body.append(tag)
        gpart.append(f'<image id="{esc(name)}" x="{x - gx0:.0f}" y="{y - gy0:.0f}" width="{w:.0f}" height="{hh:.0f}" preserveAspectRatio="none" href="{href(im, name.startswith("bg_"))}"/>')
        gw = max(gw, x + w - gx0); gh = max(gh, y + hh - gy0)
        text(cap, x, y + hh + 32, 24, "#9fb3c8", 400)
        x += w + GAP; h = max(h, hh)
    body.append("</g>")
    PARTS.append((title, gx0, gy0, round(gw), round(gh), f'<svg xmlns="http://www.w3.org/2000/svg" width="{gw:.0f}" height="{gh:.0f}" viewBox="0 0 {gw:.0f} {gh:.0f}">{"".join(gpart)}</svg>'))
    y += h + 100


def img(p): return Image.open(p).convert("RGBA")


text(TITLE, PAD, y + 90, 120); y += 150
for under, lbl in (("glass", "Glass"), ("solid", "Solid")):
    heading(f"{'01' if under == 'glass' else '02'} · Андерлей {lbl}: база и бонус, деск и моби")
    row([(f"{under}_desk_base", f"Деск · база · {lbl}"), (f"{under}_desk_fs", f"Деск · бонус · {lbl}"),
         (f"{under}_mob_base", f"Моби · база · {lbl}"), (f"{under}_mob_fs", f"Моби · бонус · {lbl}")])

heading("03 · Логотип: 3 варианта")
logos = []
for t, cap in ((1, "Вариант 1 · Cinzel Black (по умолчанию)"), (2, "Вариант 2 · Marcellus SC"), (3, "Вариант 3 · Forum")):
    f = next((LAY / f"logo_{t}").glob("*_logo.png"))
    logos.append((f"logo_{t}", img(f), cap))
assets("Логотип", logos, scale=1.6)

heading("04 · Ассеты")
assets("Фоны · база деск / моби, бонус деск / моби", [
    ("bg_desk", img(D / "sky.jpg"), "sky.jpg · деск база 1920×1080"), ("bg_mob", img(D / "sky_mob_b.jpg"), "sky_mob_b.jpg · моби база"),
    ("bg_fs_desk", img(D / "sky_fs.jpg"), "sky_fs.jpg · деск бонус"), ("bg_fs_mob", img(D / "sky_fs_mob.jpg"), "sky_fs_mob.jpg · моби бонус")], maxh=1080)
assets("Зевс и облака", [("zeus", img(D / "hero.webp"), "Зевс")] +
       [(f"zeus_cloud_{i}", img(D / f"zeus_clouds/c{i}.webp"), f"облако под Зевсом {i}") for i in (1, 2, 3)] +
       [(f"sky_cloud_{i}", img(D / f"clouds/cloud{i}.webp"), f"облако неба {i}") for i in range(1, 5)], maxh=700)
HIGH, SPEC, LOW = ["helmet", "lyre", "amphora", "wreath"], ["eagle", "orb", "scatter"], ["citrine", "emerald", "ruby", "amethyst", "sapphire"]
assets("Элементы (символы)", [(f"sym_{n}", img(SYM / f"{n}.webp"), n) for n in HIGH + SPEC + LOW])
assets("Плашки и рама", [("frame", img(D / "frame.webp"), "рама поля · 9-slice"),
                          ("plate_jackpot", img(D / "ui/plate_light.webp"), "плашка джекпота · деск"),
                          ("plate_jackpot_mob_grand", img(D / "ui/plate_mob_grand.webp"), "GRAND · моби"),
                          ("plate_jackpot_mob_small", img(D / "ui/plate_mob_small.webp"), "MAJOR / MINOR / MINI · моби"),
                          ("plate_win", img(D / "ui/plate_dark.webp"), "плашка UP TO / выигрыш")], maxh=420)
assets("Надписи джекпотов", [(f"jp_{t}", img(D / f"ui/jp_{t}.webp"), t.upper()) for t in ("grand", "major", "minor", "mini")])
assets("Счётчики бонуса", [(f"counter_{k}", img(D / f"ui/cnt_{k}.webp"), c) for k, c in (("fs", "FREE SPINS"), ("win", "BONUS WIN"), ("mult", "MULTIPLIER"))])
base = LAY / "glass_desk_base"; LB = json.loads((base / "layers.json").read_text())["layers"]
btn = {l["name"]: l["file"] for l in LB}
assets("Кнопки (нижняя панель)", [(n, img(base / btn[n]), c) for n, c in (("btn_menu", "меню"), ("btn_auto", "автоспин"), ("btn_spin", "спин"),
                                  ("btn_turbo", "турбо"), ("btn_bet", "ставка")) if n in btn], scale=1.5)
assets("Попапы · надписи", [(f"popup_{k}", img(D / f"pop/{k}.webp"), k.upper()) for k in ("big", "mega", "epic", "mini", "minor", "major", "grand")], maxh=300)

heading("05 · Экраны с попапами")
PK = [("big", "BIG WIN"), ("mega", "MEGA WIN"), ("epic", "EPIC WIN"), ("mini", "MINI"), ("minor", "MINOR"), ("major", "MAJOR"), ("grand", "GRAND")]
for i in range(0, 7, 2):
    row([(f"pop_desk_{k}", f"Деск · {c}") for k, c in PK[i:i + 2]])
row([(f"pop_mob_{k}", f"Моби · {c}") for k, c in PK])

H = y + PAD
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<rect id="board-bg" width="{W}" height="{H}" fill="#0d1b26"/>' + "\n".join(body) + "</svg>")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(svg)
print(OUT, H, round(len(svg) / 1e6, 1), "MB")
PD = OUT.parent / (OUT.stem + "_parts"); PD.mkdir(exist_ok=True)
man = []
for k, (name, x, yy, w, h, sv) in enumerate(PARTS):
    fn = f"{k:02d}.svg"; (PD / fn).write_text(sv)
    man.append({"file": fn, "name": name, "x": x, "y": yy, "w": w, "h": h, "mb": round(len(sv) / 1e6, 2)})
(PD / "manifest.json").write_text(json.dumps({"W": W, "H": H, "parts": man, "labels": LABELS}, ensure_ascii=False, indent=1))
print(len(man), "parts, max", max(m["mb"] for m in man), "MB")
