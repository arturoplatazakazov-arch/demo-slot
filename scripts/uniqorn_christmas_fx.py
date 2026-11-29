"""UNIQristmas — the frame and the logo as Spine FX generated in code.

    python scripts/uniqorn_christmas_fx.py

Same toolkit as Great Uniqorn / Gold of Baku (spine_screen_kit + ice_spin_deluxe_fx helpers).
Output: front/img/uniqorn-christmas/spine/fx/{logo,frame_desk,frame_mob}/

  logo        the logo picture itself (logo.png pixel space, origin at the centre) + FX:
              idle 4 s   a slow breath, a warm halo, a light sweep over the letters, sparkles
                         twinkling on the snow caps and the gold
              win  1.4 s a springy punch, a gold flash, rays turning behind, a double sweep,
                         sparkles popping, a puff of snowflakes off the snow caps
  frame_*     an OVERLAY of frame_desk.png / frame_mob.png (their own pixel space): the picture
              stays in the DOM, the skeleton only adds light.
              idle 4 s   warm halo breathing round the gold, a light sweep through the bevel,
                         glints (the comets running round the band were dropped, 2026-11-29)
              win  1.4 s the halo flares, a glow on the inner edge, a fast sweep, glints popping
Every FX slot is transparent in the setup pose and both clips end on it, so frame 0 is the
plain picture.
"""
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import ice_spin_deluxe_fx as ice  # noqa: E402
from spine_screen_kit import in_out_sine, lerp, out_cubic, pulse, rays, soft_glow  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..', 'front', 'img', 'uniqorn-christmas')
OUT = os.path.join(ROOT, 'spine', 'fx')
GOLD = (255, 205, 110)
WARM = (255, 236, 190)
IDLE, WIN = 4.0, 1.4

# gold band centre line of each frame picture: inset from the outer edge, chamfer of the corners
FRAMES = {
    'frame_desk': {'inset': 23, 'chamfer': 32, 'inner': (44, 45, 1220, 1054)},
    'frame_mob': {'inset': 20, 'chamfer': 30, 'inner': (37, 41, 1131, 980)},
}


def env(t, a, b, c, d):
    """0 -> 1 over a..b, hold, 1 -> 0 over c..d (smootherstep)."""
    def e(u):
        u = max(0.0, min(1.0, u))
        return u * u * u * (u * (6 * u - 15) + 10)
    if t <= a or t >= d:
        return 0.0
    if t < b:
        return e((t - a) / (b - a))
    if t > c:
        return 1.0 - e((t - c) / (d - c))
    return 1.0


def frac(x):
    return x - math.floor(x)


def sweep_fn(cx, t0, dur, peak, sigma, span):
    def f(t):
        if not t0 <= t <= t0 + dur:
            return 0.0
        sx = lerp(-260, span + 260, in_out_sine((t - t0) / dur))
        return peak * math.exp(-((cx - sx) / sigma) ** 2)
    return f


def snowflake(size=96):
    """six-arm flake, soft glow"""
    big = size * 4
    im = Image.new('L', (big, big))
    d = ImageDraw.Draw(im)
    c = big / 2
    for k in range(6):
        a = math.pi * k / 3
        x, y = c + math.cos(a) * big * .42, c + math.sin(a) * big * .42
        d.line((c, c, x, y), fill=255, width=big // 22)
        for f in (.55, .75):
            bx, by = c + math.cos(a) * big * .42 * f, c + math.sin(a) * big * .42 * f
            for s in (-1, 1):
                b2 = a + s * math.pi / 4
                d.line((bx, by, bx + math.cos(b2) * big * .12, by + math.sin(b2) * big * .12), fill=255, width=big // 28)
    im = im.resize((size, size), Image.LANCZOS)
    glow = im.filter(ImageFilter.GaussianBlur(size / 14))
    a = ImageChops.lighter(im, glow.point(lambda v: int(v * .8)))
    out = Image.new('RGBA', (size, size), (235, 245, 255, 0))
    out.putalpha(a)
    return out


# --------------------------------------------------------------------------
# logo

def build_logo():
    logo = Image.open(os.path.join(ROOT, 'img', 'logo.png')).convert('RGBA')
    W, H = logo.size
    sk = ice.Fx('logo', W, H, 0.8, {'idle': IDLE, 'win': WIN})
    sk.out_dir = OUT

    sk.image('halo', ice.tint(soft_glow(512), GOLD))
    sk.res_of['halo'] = 0.25
    sk.image('rays', rays(1024, n=18, col=WARM))
    sk.res_of['rays'] = 0.5
    sk.image('logo', logo)
    flash = Image.new('RGBA', logo.size, WARM + (0,))
    flash.putalpha(logo.getchannel('A').filter(ImageFilter.GaussianBlur(1)))
    sk.image('flash', flash)
    sk.res_of['flash'] = 0.5

    sk.bone('fxback')
    sk.bone('logo')
    sk.hidden_slot('halo', 'fxback', 'halo', w=W * 1.15, h=H * 1.9, blend='additive')
    sk.hidden_slot('rays', 'fxback', 'rays', w=W * 0.95, blend='additive')
    sk.slot('logo', 'logo', 'logo', w=W)
    hl = ice.highlight(logo, gamma=1.3, gain=1.5)
    sweep = []
    for i, (im, x0, x1) in enumerate(ice.strips(hl, 16)):
        r = f'sw{i}'
        sk.image(r, im)
        sk.hidden_slot(r, 'logo', r, w=x1 - x0, x=(x0 + x1) / 2 - W / 2, blend='additive')
        sweep.append((r, (x0 + x1) / 2))
    sk.hidden_slot('flash', 'logo', 'flash', w=W, blend='additive')
    sk.image('glint', ice.star4(192, col=WARM))
    # sparkles: the snow caps (top third, the whitest) and the gold of the letters / crown
    pts = ice.bright_points(logo, 6, seed=4, lum_min=238, region=lambda X, Y: Y < H * .42)
    pts += ice.bright_points(logo, 4, seed=9, lum_min=200, region=lambda X, Y: Y > H * .42 and W * .15 < X < W * .85)
    for gi, (X, Y) in enumerate(pts):
        sk.bone(f'g{gi}', parent='logo', x=X - W / 2, y=H / 2 - Y)
        sk.hidden_slot(f'g{gi}', f'g{gi}', 'glint', w=110, blend='additive')
    # snowflakes puffed off the snow caps on a win
    sk.image('flake', snowflake(96))
    caps = ice.bright_points(logo, 10, seed=12, lum_min=236, region=lambda X, Y: Y < H * .4)
    rnd = random.Random(21)
    flakes = []
    for fi, (X, Y) in enumerate(caps):
        bx, by = X - W / 2, H / 2 - Y
        sk.bone(f'f{fi}', parent='logo', x=bx, y=by)
        sk.hidden_slot(f'f{fi}', f'f{fi}', 'flake', w=rnd.uniform(26, 44))
        ang = math.radians(rnd.uniform(60, 120))
        flakes.append((f'f{fi}', bx, by, ang, rnd.uniform(90, 170), rnd.uniform(0, .25), rnd.uniform(-200, 200)))

    fade = lambda t: env(t, 0.0, 0.4, IDLE - 0.4, IDLE)
    sk.anim('idle', 'logo', 'scale', lambda t: (1 + 0.014 * (1 - math.cos(2 * math.pi * t / 2)) / 2,) * 2)
    sk.anim('idle', 'halo', 'alpha', lambda t: (0.16 + 0.12 * (1 - math.cos(2 * math.pi * t / IDLE)) / 2) * fade(t))
    sk.anim('idle', 'rays', 'alpha', lambda t: 0.0)
    sk.anim('idle', 'fxback', 'rotate', lambda t: 0.0)
    sk.anim('idle', 'flash', 'alpha', lambda t: 0.0)
    for r, cx in sweep:
        sk.anim('idle', r, 'alpha', sweep_fn(cx, 0.6, 1.2, 0.85, 110, W))
        sk.anim('win', r, 'alpha', lambda t, a=sweep_fn(cx, 0.05, 0.5, 1.0, 140, W), b=sweep_fn(cx, 0.6, 0.5, 0.8, 140, W): max(a(t), b(t)))
    rnd = random.Random(7)
    for gi in range(len(pts)):
        ph, ph2 = rnd.random(), rnd.random()
        sk.anim('idle', f'g{gi}', 'alpha', lambda t, ph=ph: pulse(t, 2.0, ph, 10) * fade(t))
        sk.anim('idle', f'g{gi}', 'scale', lambda t, ph=ph: (0.3 + 0.9 * pulse(t, 2.0, ph, 6),) * 2)
        sk.anim('idle', f'g{gi}', 'rotate', lambda t: 90 * t / IDLE)
        sk.anim('win', f'g{gi}', 'alpha', lambda t, ph=ph2: pulse(t, 0.6, ph, 5) * env(t, 0.0, 0.08, WIN - 0.2, WIN))
        sk.anim('win', f'g{gi}', 'scale', lambda t, ph=ph2: (0.4 + 1.3 * pulse(t, 0.6, ph, 4),) * 2)
        sk.anim('win', f'g{gi}', 'rotate', lambda t: 90 * t / WIN)
    for name, bx, by, ang, sp, dl, rot in flakes:
        def pos(t, bx=bx, by=by, ang=ang, sp=sp, dl=dl):
            u = max(0.0, t - .08 - dl)
            return (bx + math.cos(ang) * sp * u * 1.2, by + math.sin(ang) * sp * u * 1.3 - 160 * u * u)
        sk.anim('win', name, 'translate', pos)
        sk.anim('win', name, 'alpha', lambda t, dl=dl: env(t, .08 + dl, .2 + dl, .7 + dl, 1.15 + dl * .6))
        sk.anim('win', name, 'rotate', lambda t, rot=rot: rot * t)
        sk.anim('idle', name, 'alpha', lambda t: 0.0)
        sk.anim('idle', name, 'translate', lambda t, bx=bx, by=by: (bx, by))

    def punch(t):
        if t < 0.12:
            v = 1 + 0.1 * out_cubic(t / 0.12)
        else:
            u = t - 0.12
            v = 1 + 0.1 * math.exp(-5.5 * u) * math.cos(15 * u)
        taper = 1.0 if t < WIN - 0.25 else max(0.0, (WIN - t) / 0.25)
        return 1 + (v - 1) * taper
    sk.anim('win', 'logo', 'scale', lambda t: (punch(t),) * 2)
    sk.anim('win', 'flash', 'alpha', lambda t: (0.7 * math.exp(-8 * t) if t > 0.03 else 0.7 * t / 0.03) * env(t, 0, 0.01, WIN - 0.3, WIN))
    sk.anim('win', 'halo', 'alpha', lambda t: (0.42 + 0.33 * math.exp(-4 * t)) * env(t, 0.0, 0.08, WIN - 0.35, WIN))
    sk.anim('win', 'rays', 'alpha', lambda t: (0.3 + 0.18 * (1 + math.cos(2 * math.pi * t / 0.7)) / 2) * env(t, 0.0, 0.1, WIN - 0.4, WIN))
    sk.anim('win', 'fxback', 'rotate', lambda t: -20 * t / WIN)
    sk.write()


# --------------------------------------------------------------------------
# frame overlay

def build_frame(name):
    cfg = FRAMES[name]
    pic = Image.open(os.path.join(ROOT, 'img', f'{name}.png')).convert('RGBA')
    CW, CH = pic.size

    def xy(ix, iy):
        return ix - CW / 2, CH / 2 - iy

    sk = ice.Fx(name, CW, CH, 0.8, {'idle': IDLE, 'win': WIN})
    sk.out_dir = OUT

    # outer halo: the frame's alpha blurred, minus the frame itself
    al = pic.getchannel('A')
    pad = 60
    big = Image.new('L', (CW + 2 * pad, CH + 2 * pad))
    big.paste(al, (pad, pad))
    blur = big.filter(ImageFilter.GaussianBlur(24)).point(lambda v: min(255, int(v * 1.7)))
    inner = Image.new('L', big.size)
    inner.paste(al.point(lambda v: int(v * 0.85)), (pad, pad))
    halo = Image.new('RGBA', big.size, (255, 176, 70, 0))
    halo.putalpha(ImageChops.subtract(blur, inner))
    sk.image('halo', halo)
    sk.res_of['halo'] = 0.4
    sk.hidden_slot('halo', 'root', 'halo', w=CW + 2 * pad, blend='additive')

    # inner edge glow (win)
    L, T, R, B = cfg['inner']
    ew, eh = int(R - L), int(B - T)
    sk.image('edge', ice.rrect_frame(ew, eh, 30, 6, 12))
    sk.res_of['edge'] = 0.5
    ex, ey = xy((L + R) / 2, (T + B) / 2)
    sk.hidden_slot('edge', 'root', 'edge', 'ffd77a', w=ew + 60, x=ex, y=ey, blend='additive')

    hl = ice.highlight(pic, gamma=1.4, gain=1.4)
    sweep = []
    for i, (im, x0, x1) in enumerate(ice.strips(hl, 18)):
        r = f'sweep{i}'
        sk.image(r, im)
        sk.res_of[r] = 0.5
        sk.hidden_slot(r, 'root', r, w=x1 - x0, x=xy((x0 + x1) / 2, 0)[0], blend='additive')
        sweep.append((r, (x0 + x1) / 2))

    sk.image('glint', ice.star4(192, col=(255, 240, 200)))
    pts = ice.bright_points(pic, 12, seed=4, lum_min=215)
    glints = []
    for gi, (X, Y) in enumerate(pts):
        b = sk.bone(f'g{gi}', x=xy(X, Y)[0], y=xy(X, Y)[1])
        sk.hidden_slot(f'g{gi}', b, 'glint', w=90, blend='additive')
        glints.append(b)

    sk.anim('idle', 'halo', 'alpha', lambda t: 0.22 + 0.16 * (1 - math.cos(2 * math.pi * t / IDLE)) / 2)
    sk.anim('win', 'halo', 'alpha', lambda t: (0.5 + 0.4 * (1 - math.cos(2 * math.pi * t / 0.45)) / 2) * env(t, 0, .06, WIN - .3, WIN) + 0.22 * (1 - env(t, 0, .06, WIN - .3, WIN)))
    sk.anim('idle', 'edge', 'alpha', lambda t: 0.0)
    sk.anim('win', 'edge', 'alpha', lambda t: (0.3 + 0.25 * (1 + math.cos(2 * math.pi * t / 0.45)) / 2) * env(t, 0, .08, WIN - .35, WIN))
    for r, cx in sweep:
        sk.anim('idle', r, 'alpha', sweep_fn(cx, 1.2, 1.4, 0.65, 120, CW))
        sk.anim('win', r, 'alpha', sweep_fn(cx, 0.05, 0.8, 1.0, 150, CW))
    rnd = random.Random(9)
    for gi, b in enumerate(glints):
        ph, ph2 = rnd.random(), rnd.random()
        sk.anim('idle', f'g{gi}', 'alpha', lambda t, ph=ph: pulse(t, 2.0, ph, 10))
        sk.anim('win', f'g{gi}', 'alpha', lambda t, ph=ph2: pulse(t, 0.7, ph, 6) * env(t, 0, .05, WIN - .2, WIN))
        sk.anim('idle', b, 'scale', lambda t, ph=ph: (0.3 + 0.9 * pulse(t, 2.0, ph, 6),) * 2)
        sk.anim('win', b, 'scale', lambda t, ph=ph2: (0.4 + 1.1 * pulse(t, 0.7, ph, 4),) * 2)
        sk.anim('idle', b, 'rotate', lambda t: 90 * t / IDLE)
        sk.anim('win', b, 'rotate', lambda t: 90 * t / WIN)
    sk.write()


if __name__ == '__main__':
    only = sys.argv[1:]          # e.g. `frame_desk frame_mob` (re-rendering overwrites an optimized atlas)
    if not only or 'logo' in only:
        build_logo()
    for n in FRAMES:
        if not only or n in only:
            build_frame(n)
