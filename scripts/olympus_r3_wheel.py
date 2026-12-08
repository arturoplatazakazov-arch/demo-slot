"""Round 3 jackpot wheel, drawn in code as separate layers (same layer contract as the Savannah Kings wheel:
disc / rim / hub / pointer), 8 sectors: 3 Mini, 2 Minor, 2 Major, 1 Grand. The rim's meander band is the
jackpot-plate corner module repeated around the ring, so frame and plates share one ornament.
    olympus_r3_wheel.py OUT_DIR"""
import math, sys
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SECTORS = ["grand", "mini", "minor", "mini", "major", "mini", "minor", "major"]   # clockwise from 12 o'clock
FILL = {"mini": ("#2f8f55", "#0d3a22"), "minor": ("#2f6fb8", "#0b2550"), "major": ("#7b45c2", "#2a0f55"), "grand": ("#e0a52a", "#7a3c04")}
C, R = 500, 470
GOLD = '<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6c4"/><stop offset=".35" stop-color="#f4c94f"/><stop offset=".7" stop-color="#b87412"/><stop offset="1" stop-color="#6a3a04"/></linearGradient>'


def pt(a, r): a = math.radians(a - 90); return C + math.cos(a) * r, C + math.sin(a) * r


def svg(body, defs=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000"><defs>{GOLD}{defs}</defs>{body}</svg>'


# ---- disc: 8 sectors, radial shading, gold spokes ----
defs, body = "", ""
for i, t in enumerate(SECTORS):
    a0, a1 = i * 45 - 22.5, i * 45 + 22.5
    x0, y0 = pt(a0, R); x1, y1 = pt(a1, R)
    lt, dk = FILL[t]
    defs += f'<radialGradient id="s{i}" cx="500" cy="500" r="{R}" gradientUnits="userSpaceOnUse"><stop offset=".18" stop-color="{dk}"/><stop offset=".75" stop-color="{lt}"/><stop offset="1" stop-color="{dk}"/></radialGradient>'
    body += f'<path d="M{C},{C} L{x0:.1f},{y0:.1f} A{R},{R} 0 0 1 {x1:.1f},{y1:.1f} Z" fill="url(#s{i})"/>'
for i in range(8):
    x, y = pt(i * 45 + 22.5, R)
    body += f'<line x1="{C}" y1="{C}" x2="{x:.1f}" y2="{y:.1f}" stroke="#3a1c00" stroke-width="14"/><line x1="{C}" y1="{C}" x2="{x:.1f}" y2="{y:.1f}" stroke="url(#gold)" stroke-width="7"/>'
(OUT / "wheel_disc.svg").write_text(svg(body, defs))

# ---- rim: gold ring + meander band (the plate-corner module) + 8 electric pegs on the spokes ----
UNIT = "M2 2H22V22H8V8H16V16H12"
band = ""
N = 36
for k in range(N):
    a = k * 360 / N
    band += (f'<g transform="rotate({a} {C} {C}) translate({C - 12} {C - R - 4 - 12})">'
             f'<path d="{UNIT}" fill="none" stroke="#2a1400" stroke-width="4.6" stroke-linecap="square"/>'
             f'<path d="{UNIT}" fill="none" stroke="#ffe08a" stroke-width="2.6" stroke-linecap="square"/></g>')
pegs = ""
for i in range(8):
    x, y = pt(i * 45 + 22.5, R + 2)
    pegs += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="17" fill="url(#gold)" stroke="#3a1c00" stroke-width="3"/>'
             f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="url(#peg)" filter="url(#glow)"/>')
rim = (f'<circle cx="{C}" cy="{C}" r="{R + 4}" fill="none" stroke="#2a1400" stroke-width="64"/>'
       f'<circle cx="{C}" cy="{C}" r="{R + 4}" fill="none" stroke="url(#gold)" stroke-width="58"/>'
       f'<circle cx="{C}" cy="{C}" r="{R + 4}" fill="none" stroke="#0b2a36" stroke-width="34"/>'
       + band +
       f'<circle cx="{C}" cy="{C}" r="{R - 26}" fill="none" stroke="#2a1400" stroke-width="3"/>'
       f'<circle cx="{C}" cy="{C}" r="{R + 34}" fill="none" stroke="#2a1400" stroke-width="3"/>' + pegs)
PEG = ('<radialGradient id="peg" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#9fe6ff"/><stop offset="1" stop-color="#1f7fd0"/></radialGradient>'
       '<filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
(OUT / "wheel_rim.svg").write_text(svg(rim, PEG))

# ---- hub: gold boss with a lightning bolt ----
BOLT = "M18,-62 L-26,6 L-2,6 L-18,62 L28,-10 L4,-10 Z"
hub = (f'<circle cx="{C}" cy="{C}" r="104" fill="#2a1400"/><circle cx="{C}" cy="{C}" r="98" fill="url(#gold)"/>'
       f'<circle cx="{C}" cy="{C}" r="76" fill="url(#hubc)" stroke="#3a1c00" stroke-width="4"/>'
       f'<g transform="translate({C} {C}) scale(1.1)"><path d="{BOLT}" fill="#3a1c00" transform="translate(0 4)"/><path d="{BOLT}" fill="#ffffff" stroke="#bdf0ff" stroke-width="3" filter="url(#glow)"/></g>')
HUBC = '<radialGradient id="hubc" cx=".5" cy=".4" r=".6"><stop offset="0" stop-color="#2a8fd0"/><stop offset="1" stop-color="#06203a"/></radialGradient>'
(OUT / "wheel_hub.svg").write_text(svg(hub, HUBC + PEG))

# ---- pointer: a gold wedge with a blue gem, pointing down ----
ptr = ('<path d="M100,230 L20,60 Q20,20 60,14 L140,14 Q180,20 180,60 Z" fill="#2a1400" transform="translate(0 6)"/>'
       '<path d="M100,224 L24,62 Q26,26 62,20 L138,20 Q174,26 176,62 Z" fill="url(#gold)" stroke="#3a1c00" stroke-width="5"/>'
       '<path d="M100,92 L72,64 L100,40 L128,64 Z" fill="url(#peg)" stroke="#06203a" stroke-width="3" filter="url(#glow)"/>')
(OUT / "wheel_pointer.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 240" width="200" height="240"><defs>{GOLD}{PEG}</defs>{ptr}</svg>')
print("ok", SECTORS)
