"""Round 3 orb v2 (client: "like the plasma ball in Zeus's hand: gold frame, white-blue core with discharges; 2-3
tiers by value; its own silhouette, not a circle like the wreath").
The ball IS the one Zeus holds (cut from tides3/hero.webp, no generation); a code-drawn gold sceptre head holds it
from below (the cup also hides his fingers), so the silhouette is a tall goblet / sceptre, not a round badge:
  t1 x2..x5    — cup + stem + 2 bolt prongs, cool cyan ball, a couple of arcs
  t2 x6..x25   — + bolt wings left/right, brighter ball, more arcs, cyan halo
  t3 x50..x100 — + crown of 3 prongs over the top with a star gem, white-hot violet ball, big halo, many arcs
    olympus_r3_orb.py OUT_DIR"""
import base64, io, math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
HERO = Path(__file__).resolve().parents[1] / "front/img/olympus-thunder/tides3/hero.webp"
CX, CY, R0 = 1061, 856, 111          # the ball in Zeus's left hand
C, Y0, R = 160, 134, 92               # where it sits in the 320 x 320 symbol


def ball(tint):
    h = Image.open(HERO).convert("RGBA")
    k = 1.02
    box = (CX - R0 * k, CY - R0 * k, CX + R0 * k, CY + R0 * k)
    b = h.crop(tuple(round(v) for v in box)).resize((512, 512), Image.LANCZOS)
    m = Image.new("L", (2048, 2048)); ImageDraw.Draw(m).ellipse((40, 40, 2008, 2008), fill=255)
    b.putalpha(m.resize((512, 512), Image.LANCZOS))
    if tint == 2: b = ImageEnhance.Brightness(b).enhance(1.12)
    if tint == 3: b = ImageEnhance.Brightness(b).enhance(1.2)
    out = io.BytesIO(); b.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def bolt_prong(x0, y0, x1, y1, w, kink=10):
    """a gold lightning prong from (x0,y0) to a point at (x1,y1): one zigzag"""
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; px, py = -uy, ux
    P = lambda t, s: f"{x0 + ux * t + px * s:.1f},{y0 + uy * t + py * s:.1f}"
    return "M" + " L".join([P(0, -w), P(L * .55, -w * .3), P(L * .5, kink), P(L, 0), P(L * .62, -kink * .3), P(L * .67, w * .45), P(0, w)]) + "Z"


def arcs(seed, n, r_in, r_out):
    rnd = random.Random(seed); out = []
    for i in range(n):
        a = math.radians(-160 + 140 * (i + rnd.random() * .6) / n)       # upper half only
        pts = []; j = 0
        for k in range(7):
            t = r_in + (r_out - r_in) * k / 6; j += rnd.uniform(-.13, .13)
            pts.append((C + math.cos(a + j) * t, Y0 + math.sin(a + j) * t))
        out.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts))
    return out


def orb(tier):
    halo = {1: ("#7fe0ff", .0), 2: ("#7fe0ff", .55), 3: ("#c9b6ff", .8)}[tier]
    arc_col = "#e9fbff" if tier < 3 else "#f3edff"
    A = "".join(f'<path d="{d}" fill="none" stroke="{arc_col}" stroke-width="2.4" stroke-linejoin="round" filter="url(#glow)"/>'
                for d in arcs(tier * 13, [0, 3, 6, 9][tier], R - 4, R + [0, 18, 28, 42][tier]))
    g = []
    # wings (t2, t3): gold bolts sweeping out and up from the cup
    if tier >= 2:
        ln = 64 if tier == 2 else 84
        for s in (-1, 1):
            g.append(f'<path d="{bolt_prong(C + s * 66, Y0 + 66, C + s * (66 + ln), Y0 + 66 - ln * .7, 11, 8 * s)}"/>')
    # crown (t3): three prongs over the top meeting the star gem
    if tier == 3:
        for s, h in ((-1, 0), (1, 0)):
            g.append(f'<path d="{bolt_prong(C + s * 66, Y0 - 50, C + s * 10, Y0 - R - 22, 9, 6 * s)}"/>')
    # side prongs hugging the ball (all tiers)
    for s in (-1, 1):
        g.append(f'<path d="{bolt_prong(C + s * 82, Y0 + 40, C + s * 96, Y0 - 34, 8, 6 * s)}"/>')
    # cup: a crescent that holds the lower third of the ball, a collar, the stem and a bolt foot
    cup = (f'<path d="M{C - 92},{Y0 + 26} Q{C - 80},{Y0 + 84} {C},{Y0 + 88} Q{C + 80},{Y0 + 84} {C + 92},{Y0 + 26} '
           f'Q{C},{Y0 + 46} {C - 92},{Y0 + 26}Z"/>')
    stem = (f'<path d="M{C - 20},{Y0 + 84} L{C + 20},{Y0 + 84} L{C + 10},{Y0 + 112} L{C + 26},{Y0 + 122} L{C},{Y0 + 160} '
            f'L{C - 26},{Y0 + 122} L{C - 10},{Y0 + 112}Z"/>')
    g = "".join(g) + cup + stem
    rivets = "".join(f'<circle cx="{C + x}" cy="{Y0 + y}" r="4.2" fill="url(#rivet)" stroke="#4a2600" stroke-width="1"/>'
                     for x, y in ((-60, 46), (-30, 52), (0, 54), (30, 52), (60, 46)))
    band = (f'<path d="M{C - 84},{Y0 + 50} Q{C},{Y0 + 72} {C + 84},{Y0 + 50}" fill="none" stroke="#3a1c00" stroke-width="2.4"/>'
            f'<path d="M{C - 88},{Y0 + 30} Q{C},{Y0 + 48} {C + 88},{Y0 + 30}" fill="none" stroke="#fff4c0" stroke-width="2.2" opacity=".85"/>')
    gem = {1: "#3fb7ff", 2: "#3fb7ff", 3: "#b28cff"}[tier]
    stone = (f'<path d="M{C},{Y0 + 92} L{C + 10},{Y0 + 103} L{C},{Y0 + 114} L{C - 10},{Y0 + 103}Z" fill="{gem}" stroke="#1a0c00" stroke-width="2" filter="url(#glow)"/>')
    star = ""
    if tier == 3:
        star = (f'<g transform="translate({C} {Y0 - R - 22})"><path d="M0,-18 L5,-5 L18,0 L5,5 L0,18 L-5,5 L-18,0 L-5,-5Z" fill="#fff" '
                f'stroke="#b28cff" stroke-width="2" filter="url(#glow)"/></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 320" width="320" height="320">
<defs>
 <linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6c4"/><stop offset=".32" stop-color="#f4c94f"/><stop offset=".7" stop-color="#b87412"/><stop offset="1" stop-color="#6a3a04"/></linearGradient>
 <radialGradient id="rivet" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".4" stop-color="#ffe08a"/><stop offset="1" stop-color="#8a5208"/></radialGradient>
 <radialGradient id="halo"><stop offset=".5" stop-color="{halo[0]}" stop-opacity="{halo[1]}"/><stop offset="1" stop-color="{halo[0]}" stop-opacity="0"/></radialGradient>
 <radialGradient id="core"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".5" stop-color="#f4eeff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
 <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.4" result="b"/><feFlood flood-color="#7fe0ff"/><feComposite in2="b" operator="in" result="c"/><feMerge><feMergeNode in="c"/><feMergeNode in="c"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="4" stdDeviation="3.5" flood-color="#000" flood-opacity=".6"/></filter>
</defs>
<circle cx="{C}" cy="{Y0}" r="{R + 70}" fill="url(#halo)"/>
{A}
<g filter="url(#shadow)"><circle cx="{C}" cy="{Y0}" r="{R + 2}" fill="#bff3ff" opacity=".35"/>
<image href="{ball(tier)}" x="{C - R}" y="{Y0 - R}" width="{2 * R}" height="{2 * R}"/>
{f'<circle cx="{C}" cy="{Y0 + 4}" r="{R * .62}" fill="url(#core)"/><circle cx="{C}" cy="{Y0}" r="{R - 1}" fill="none" stroke="#e2d4ff" stroke-width="3" opacity=".9"/>' if tier == 3 else ''}</g>
<g filter="url(#shadow)"><g fill="url(#gold)" stroke="#3a1c00" stroke-width="3" stroke-linejoin="round">{g}</g>{band}{rivets}{stone}{star}</g>
</svg>'''


for t in (1, 2, 3):
    (OUT / f"orb_t{t}.svg").write_text(orb(t))
print("ok")
