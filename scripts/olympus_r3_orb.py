"""Round 3 orb, drawn in code (client: "redraw, don't regenerate"): a plasma ball held in a gold lightning cage —
white-blue core with discharges, its own silhouette (a 4-/8-point bolt star, not a round wreath), 3 tiers by value:
  t1 x2..x5   — 4 bolt-spikes, plain gold ring
  t2 x6..x25  — 4 big + 4 small spikes, rivets on the ring, brighter core
  t3 x50..x100 — 8 big spikes, double ring, violet-white core and halo
    olympus_r3_orb.py OUT_DIR"""
import math, random, sys
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
C = 160  # centre of a 320 box


def spike(ang, r0, r1, w):
    """a lightning-bolt spike: from the ring out, one zigzag kink, sharp tip"""
    a = math.radians(ang); ux, uy = math.cos(a), math.sin(a); px, py = -uy, ux
    def P(t, s): return f"{C + ux * t + px * s:.1f},{C + uy * t + py * s:.1f}"
    m = r0 + (r1 - r0) * .5
    return "M" + " L".join([P(r0, -w), P(m, -w * .35), P(m - 4, w * .55), P(r1, 0), P(m + 4, -w * .15), P(m, w * .7), P(r0, w)]) + "Z"


def arcs(seed, n, r):
    rnd = random.Random(seed); out = []
    for i in range(n):
        a = i * 2 * math.pi / n + rnd.uniform(-.3, .3); pts = [(C, C)]; j = 0
        for k in range(1, 8):
            t = r * k / 7; j += rnd.uniform(-.22, .22)
            pts.append((C + math.cos(a + j) * t, C + math.sin(a + j) * t))
        out.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts))
    return out


def orb(tier):
    big = [0, 90, 180, 270] if tier < 3 else [0, 45, 90, 135, 180, 225, 270, 315]
    small = [45, 135, 225, 315] if tier == 2 else []
    R = 74  # ring radius
    rotate = -90
    sp = "".join(f'<path d="{spike(a + rotate, R - 6, 152 if tier == 3 else 150, 22 if tier < 3 else 17)}"/>' for a in big)
    sp += "".join(f'<path d="{spike(a + rotate, R - 6, 118, 14)}"/>' for a in small)
    core = {1: ("#ffffff", "#bff2ff", "#3aa8ff", "#0b2c7a"), 2: ("#ffffff", "#d6f8ff", "#45c0ff", "#0a2f8c"),
            3: ("#ffffff", "#f0e6ff", "#8f7bff", "#2a0e7a")}[tier]
    halo = {1: "rgba(90,200,255,.0)", 2: "rgba(110,210,255,.35)", 3: "rgba(170,140,255,.55)"}[tier]
    a = "".join(f'<path d="{d}" stroke="#ffffff" stroke-width="1.8" fill="none" stroke-linejoin="round" filter="url(#glow)"/>' for d in arcs(tier * 7, 5 + tier * 2, 58))
    rivets = ""
    if tier >= 2:
        for k in range(12):
            t = math.radians(k * 30 + 15)
            rivets += f'<circle cx="{C + math.cos(t) * R:.1f}" cy="{C + math.sin(t) * R:.1f}" r="3.4" fill="url(#rivet)" stroke="#4a2600" stroke-width="1"/>'
    ring2 = f'<circle cx="{C}" cy="{C}" r="{R + 12}" fill="none" stroke="url(#gold)" stroke-width="6"/><circle cx="{C}" cy="{C}" r="{R + 12}" fill="none" stroke="#3a1c00" stroke-width="1.4" stroke-opacity=".7"/>' if tier == 3 else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 320" width="320" height="320">
<defs>
 <linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6c4"/><stop offset=".35" stop-color="#f4c94f"/><stop offset=".7" stop-color="#b87412"/><stop offset="1" stop-color="#6a3a04"/></linearGradient>
 <radialGradient id="rivet" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffffff"/><stop offset=".4" stop-color="#ffe08a"/><stop offset="1" stop-color="#8a5208"/></radialGradient>
 <radialGradient id="core" cx=".5" cy=".45" r=".55"><stop offset="0" stop-color="{core[0]}"/><stop offset=".3" stop-color="{core[1]}"/><stop offset=".7" stop-color="{core[2]}"/><stop offset="1" stop-color="{core[3]}"/></radialGradient>
 <radialGradient id="halo"><stop offset=".45" stop-color="{halo}"/><stop offset="1" stop-color="rgba(0,0,0,0)"/></radialGradient>
 <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/><feFlood flood-color="#7fe0ff"/><feComposite in2="b" operator="in" result="c"/><feMerge><feMergeNode in="c"/><feMergeNode in="c"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="4" stdDeviation="4" flood-color="#000" flood-opacity=".55"/></filter>
 <clipPath id="cc"><circle cx="{C}" cy="{C}" r="{R - 4}"/></clipPath>
</defs>
<circle cx="{C}" cy="{C}" r="156" fill="url(#halo)"/>
<g filter="url(#shadow)">
 <g fill="url(#gold)" stroke="#3a1c00" stroke-width="3" stroke-linejoin="round">{sp}</g>
 {ring2}
 <circle cx="{C}" cy="{C}" r="{R}" fill="#0a1a3a" stroke="url(#gold)" stroke-width="13"/>
 <circle cx="{C}" cy="{C}" r="{R + 6.5}" fill="none" stroke="#3a1c00" stroke-width="2"/>
 <circle cx="{C}" cy="{C}" r="{R - 6.5}" fill="none" stroke="#3a1c00" stroke-width="2"/>
</g>
<g clip-path="url(#cc)">
 <circle cx="{C}" cy="{C}" r="{R - 4}" fill="url(#core)"/>
 {a}
 <circle cx="{C}" cy="{C}" r="13" fill="#ffffff" filter="url(#glow)"/>
 {"".join(f'<circle cx="{C + math.cos(i * 2 * math.pi / 9 + .4) * (R - 6):.1f}" cy="{C + math.sin(i * 2 * math.pi / 9 + .4) * (R - 6):.1f}" r="4" fill="#e8fbff" filter="url(#glow)"/>' for i in range(9))}
 <ellipse cx="{C - 18}" cy="{C - 30}" rx="26" ry="13" fill="#ffffff" opacity=".45" transform="rotate(-25 {C - 18} {C - 30})"/>
</g>
{rivets}
</svg>'''


for t in (1, 2, 3):
    (OUT / f"orb_t{t}.svg").write_text(orb(t))
print("ok")
