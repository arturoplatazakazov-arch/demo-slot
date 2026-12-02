"""UNIQristmas: the popups as Spine, generated in code (SLOT_ANIMATION_GUIDE.md, popups:
`start` -> `idle` (loop) -> `end`; start begins empty, end ends empty, and the end of
`start` = the start of `idle` = the start of `end`).

    python scripts/uniqorn_christmas_popups.py [plate ...]

One skeleton per plate (img/uniqorn-christmas/popups/<plate>.png — since 2026-12-02 cut from the
PSB by uniqorn_christmas_popup_plates.py, no amount on it), authored in the plate's own pixel space (origin = its centre, y up), so the
game anchors it to the popup's DOM box with bounds = the plate. The amount stays DOM text over it.
Output: front/img/uniqorn-christmas/spine/popups/<plate>/

  start 1 s    the plate drops in from above, overshoots and settles; a white flash on impact,
               a starburst, rays and a warm glow open up behind it, snowflakes and sparks
               burst out of the plate, a light sweep runs over the gold
  idle  4 s    rays turning (one ray step per loop, so the wrap is invisible), the glow and the
               plate breathing, a light sweep over the gold, glints twinkling, snow falling
  end   1 s    a small push, then the plate shrinks away; every light fades out still moving

Richer the pricier the popup: buy < big < mega < epic (rays, second ray layer, glints, snow,
burst, sweeps). Every loop period divides 4 s; falling flakes are hidden while they wrap.
"""
import math
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import ice_spin_deluxe_fx as ice  # noqa: E402
from spine_screen_kit import in_cubic, in_out_sine, lerp, out_cubic, pulse, rays, seg, soft_glow  # noqa: E402
from uniqorn_christmas_fx import env, snowflake, sweep_fn  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..', 'front', 'img', 'uniqorn-christmas')
POP = os.path.join(ROOT, 'popups')
OUT = os.path.join(ROOT, 'spine', 'popups')
START, IDLE, END = 0.9, 4.0, 0.45
# the brief: start and end 1 s each — the motion is authored on the times above and played
# stretched evenly onto these lengths (2026-12-02)
START_OUT, END_OUT = 1.0, 1.0
LAND = 0.42  # the moment the plate hits its place in `start`

GOLD = (255, 205, 110)
WARM = (255, 236, 190)

# text: the DOM amount's rect on the plate (slot.js POPUP_CONFIG) — no glints there
PLATES = {
    'buy': dict(text=[0.3925, 0.4504, 0.6258, 0.589], tint=GOLD, rays=0.22, rays2=0, glow=0.30, glints=5,
                snow=8, burst=10, sweeps=1, breathe=0.004),
    'big': dict(text=[0.177, 0.617, 0.83, 0.856], tint=GOLD, rays=0.42, rays2=0, glow=0.40, glints=7,
                snow=14, burst=16, sweeps=1, breathe=0.010),
    'mega': dict(text=[0.175, 0.563, 0.801, 0.748], tint=(255, 170, 100), rays=0.50, rays2=0.22, glow=0.50,
                 glints=9, snow=18, burst=22, sweeps=1, breathe=0.012),
    'epic': dict(text=[0.124, 0.58, 0.88, 0.776], tint=(235, 160, 255), rays=0.60, rays2=0.30, glow=0.60,
                 glints=12, snow=24, burst=30, sweeps=2, breathe=0.014),
    'fs_win': dict(text=[0.4033, 0.5579, 0.5913, 0.731], tint=GOLD, rays=0.48, rays2=0.20, glow=0.45, glints=8,
                   snow=16, burst=18, sweeps=1, breathe=0.010),
    'fs_total': dict(text=[0.132, 0.602, 0.846, 0.783], tint=GOLD, rays=0.50, rays2=0.22, glow=0.48, glints=9,
                     snow=18, burst=20, sweeps=1, breathe=0.010),
}


def start_of(f, ramp=None):
    """the start-clip version of an idle timeline: it ARRIVES at idle(0) when start ends"""
    if ramp is None:
        return lambda t: f(t - START)
    return lambda t: f(t - START) * ramp(t)


def plate_scale(t):
    if t < LAND:
        return lerp(0.35, 1.08, out_cubic(t / LAND))
    if t < 0.62:
        return lerp(1.08, 0.97, in_out_sine((t - LAND) / (0.62 - LAND)))
    if t < 0.84:
        return lerp(0.97, 1.0, in_out_sine((t - 0.62) / 0.22))
    return 1.0


def build(name):
    cfg = PLATES[name]
    plate = Image.open(os.path.join(POP, f'{name}.png')).convert('RGBA')
    W, H = plate.size
    sk = ice.Fx(name, W, H, 0.8, {'start': START_OUT, 'idle': IDLE, 'end': END_OUT})
    _anim = sk.anim

    def stretched(which, target, prop, fn):
        k = {'start': START / START_OUT, 'end': END / END_OUT}.get(which)
        _anim(which, target, prop, fn if k is None else (lambda t: fn(t * k)))
    sk.anim = stretched
    sk.out_dir = OUT
    tint = cfg['tint']
    rnd = random.Random(name)
    fade_end = lambda t: seg(t, 0.0, END * 0.8, 1, 0, ease=in_out_sine)  # noqa: E731

    # ---- images ---------------------------------------------------------------------------
    sk.image('glow', ice.tint(soft_glow(512), tint))
    sk.res_of['glow'] = 0.25
    sk.image('rays', rays(1024, n=16, col=tint))
    sk.res_of['rays'] = 0.5
    sk.image('rays2', rays(1024, n=11, col=WARM, width=0.25))
    sk.res_of['rays2'] = 0.5
    sk.image('star', Image.open(os.path.join(POP, 'rays_star.png')).convert('RGBA'))
    sk.image('plate', plate)
    flash = ice.tint(plate, (255, 250, 235))
    sk.image('flash', flash)
    sk.res_of['flash'] = 0.3
    sk.image('glint', ice.star4(192, col=WARM))
    sk.image('flake', snowflake(96))
    sk.image('dot', ice.glow_dot(96, col=(255, 225, 160)))

    # ---- skeleton -------------------------------------------------------------------------
    ry = H * 0.06  # the light centre: a little over the plate's middle (the title)
    sk.bone('back', y=ry)
    sk.bone('back2', y=ry)
    sk.bone('plate')
    sk.hidden_slot('glow', 'back', 'glow', w=W * 1.5, h=H * 1.55, blend='additive')
    sk.hidden_slot('rays', 'back', 'rays', w=W * 1.75, blend='additive')
    sk.hidden_slot('rays2', 'back2', 'rays2', w=W * 1.6, blend='additive')
    sk.bone('star', y=ry)
    sk.hidden_slot('star', 'star', 'star', w=W * 0.9, blend='additive')
    sk.slot('plate', 'plate', 'plate', w=W)
    hl = ice.highlight(plate, gamma=1.4, gain=1.5)
    sweep = []
    for i, (im, x0, x1) in enumerate(ice.strips(hl, 18)):
        r = f'sw{i}'
        sk.image(r, im)
        sk.res_of[r] = 0.4
        sk.hidden_slot(r, 'plate', r, w=x1 - x0, x=(x0 + x1) / 2 - W / 2, blend='additive')
        sweep.append((r, (x0 + x1) / 2))
    sk.hidden_slot('flash', 'plate', 'flash', w=W, blend='additive')

    tx0, ty0, tx1, ty1 = cfg['text']
    pts = ice.bright_points(plate, cfg['glints'], seed=len(name), lum_min=215,
                            region=lambda X, Y: not (tx0 * W - 30 < X < tx1 * W + 30 and ty0 * H - 30 < Y < ty1 * H + 30))
    for gi, (X, Y) in enumerate(pts):
        sk.bone(f'g{gi}', parent='plate', x=X - W / 2, y=H / 2 - Y)
        sk.hidden_slot(f'g{gi}', f'g{gi}', 'glint', w=rnd.uniform(90, 140), blend='additive')

    # falling snow, in front of the plate's sides and behind nothing (big screen-wide fall)
    flakes = []
    for fi in range(cfg['snow']):
        x0 = lerp(-W * 0.85, W * 0.85, (fi + rnd.uniform(0.15, 0.85)) / cfg['snow'])
        kind = 'flake' if fi % 3 else 'dot'
        size = rnd.uniform(28, 58) if kind == 'flake' else rnd.uniform(40, 70)
        sk.bone(f's{fi}', x=x0, y=H)
        sk.hidden_slot(f's{fi}', f's{fi}', kind, w=size)
        flakes.append((f's{fi}', x0, rnd.choice([IDLE, IDLE / 2]), rnd.random(), rnd.uniform(14, 40),
                       rnd.choice([1, 2]), rnd.choice([-1, 1]) * rnd.uniform(40, 120), rnd.uniform(0.55, 0.95)))
    # the burst out of the plate on impact
    burst = []
    for bi in range(cfg['burst']):
        kind = 'flake' if bi % 2 else 'dot'
        sk.bone(f'b{bi}', y=ry * 0.5)
        sk.hidden_slot(f'b{bi}', f'b{bi}', kind, w=rnd.uniform(34, 70))
        ang = math.radians(rnd.uniform(0, 360))
        sp = rnd.uniform(0.55, 1.0) * W * 0.75
        burst.append((f'b{bi}', ang, sp, rnd.uniform(0, 0.08), rnd.uniform(-360, 360)))

    # ---- timelines ------------------------------------------------------------------------
    def anim3(target, prop, idle_fn, start_fn=None, end_fn=None):
        sk.anim('idle', target, prop, idle_fn)
        sk.anim('start', target, prop, start_fn or start_of(idle_fn))
        sk.anim('end', target, prop, end_fn or ((lambda t: idle_fn(t) * fade_end(t)) if prop == 'alpha' else idle_fn))

    # plate: drops in, breathes, pushes and shrinks away
    br = cfg['breathe']
    plate_idle = lambda t: (1 + br * (1 - math.cos(2 * math.pi * t / 2.0)) / 2,) * 2  # noqa: E731
    anim3('plate', 'scale', plate_idle,
          start_fn=lambda t: (plate_scale(t),) * 2,
          end_fn=lambda t: ((lerp(1.0, 1.05, out_cubic(t / 0.12)) if t < 0.12
                             else lerp(1.05, 0.5, in_cubic((t - 0.12) / (END - 0.12)))),) * 2)
    anim3('plate', 'translate', lambda t: (0, 0),
          start_fn=lambda t: (0, lerp(H * 0.22, 0, out_cubic(min(1, t / LAND)))))
    anim3('plate', 'rotate', lambda t: 0,
          start_fn=lambda t: lerp(-5, 0, out_cubic(min(1, t / 0.62))))
    anim3('plate', 'alpha', lambda t: 1,
          start_fn=lambda t: seg(t, 0.0, 0.14, 0, 1),
          end_fn=lambda t: seg(t, 0.14, END, 1, 0, ease=in_out_sine))
    anim3('flash', 'alpha', lambda t: 0,
          start_fn=lambda t: 0 if t < LAND - 0.04 else (seg(t, LAND - 0.04, LAND + 0.02, 0, 0.5) if t < LAND + 0.02
                                                         else 0.5 * math.exp(-7 * (t - LAND - 0.02)) * seg(t, 0.8, START, 1, 0)),
          end_fn=lambda t: 0.35 * env(t, 0.0, 0.06, 0.08, 0.2))

    ramp = lambda t: seg(t, 0.25, 0.8, 0, 1, ease=in_out_sine)  # noqa: E731
    anim3('glow', 'alpha', lambda t: cfg['glow'] + 0.07 * (1 - math.cos(2 * math.pi * t / 2.0)) / 2, start_fn=None)
    sk.anim('start', 'glow', 'alpha', start_of(lambda t: cfg['glow'] + 0.07 * (1 - math.cos(2 * math.pi * t / 2.0)) / 2, ramp))
    anim3('rays', 'alpha', lambda t: cfg['rays'] + 0.08 * (1 - math.cos(2 * math.pi * t / 2.0)) / 2)
    sk.anim('start', 'rays', 'alpha', start_of(lambda t: cfg['rays'] + 0.08 * (1 - math.cos(2 * math.pi * t / 2.0)) / 2, ramp))
    anim3('back', 'rotate', lambda t: -22.5 * t / IDLE)           # one ray step (360/16) per loop
    anim3('back', 'scale', lambda t: (1.0, 1.0), start_fn=lambda t: (seg(t, 0.25, 0.8, 0.4, 1.0),) * 2,
          end_fn=lambda t: (lerp(1.0, 1.15, t / END),) * 2)
    if cfg['rays2']:
        anim3('rays2', 'alpha', lambda t: cfg['rays2'] * (0.8 + 0.2 * math.cos(2 * math.pi * t / 4.0)))
        sk.anim('start', 'rays2', 'alpha', start_of(lambda t: cfg['rays2'] * (0.8 + 0.2 * math.cos(2 * math.pi * t / 4.0)), ramp))
        anim3('back2', 'rotate', lambda t: 360 / 11 * t / IDLE)  # the other way, one step per loop
    else:
        anim3('rays2', 'alpha', lambda t: 0)
        anim3('back2', 'rotate', lambda t: 0)

    # the starburst on impact
    anim3('star', 'alpha', lambda t: 0,
          start_fn=lambda t: 0 if t < LAND - 0.05 else (seg(t, LAND - 0.05, LAND + 0.03, 0, 1) if t < LAND + 0.03
                                                         else seg(t, LAND + 0.03, START, 1, 0, ease=in_out_sine)))
    anim3('star', 'scale', lambda t: (1, 1), start_fn=lambda t: (seg(t, LAND - 0.05, START, 0.4, 2.4),) * 2)
    anim3('star', 'rotate', lambda t: 0, start_fn=lambda t: seg(t, LAND, START, 0, 25))

    # light sweeps over the gold: once in start (after the impact), 1-2 times a loop
    for r, cx in sweep:
        f_start = sweep_fn(cx, LAND + 0.05, START - LAND - 0.05, 0.9, 150, W)
        if cfg['sweeps'] == 2:
            a, b = sweep_fn(cx, 0.5, 1.0, 0.75, 130, W), sweep_fn(cx, 2.4, 1.0, 0.75, 130, W)
            f_idle = lambda t, a=a, b=b: max(a(t), b(t))  # noqa: E731
        else:
            f_idle = sweep_fn(cx, 0.9, 1.3, 0.7, 140, W)
        anim3(r, 'alpha', f_idle, start_fn=f_start, end_fn=lambda t: 0)

    # glints: twinkle (2 s period), pop in after the impact
    for gi in range(len(pts)):
        ph = rnd.random()
        a_fn = lambda t, ph=ph: pulse(t, 2.0, ph, 10)  # noqa: E731
        anim3(f'g{gi}', 'alpha', a_fn)
        sk.anim('start', f'g{gi}', 'alpha', start_of(a_fn, lambda t: seg(t, LAND, START, 0, 1)))
        anim3(f'g{gi}', 'scale', lambda t, ph=ph: (0.3 + 0.9 * pulse(t, 2.0, ph, 6),) * 2)
        anim3(f'g{gi}', 'rotate', lambda t: 90 * t / IDLE)

    # snow: falls through the whole screen around the plate, hidden while it wraps
    top, bot = H * 0.95, -H * 0.95
    for nm, x0, period, ph, sway, sk_k, spin, alpha in flakes:
        def pos(t, x0=x0, period=period, ph=ph, sway=sway, sk_k=sk_k):
            f = (t / period + ph) % 1.0
            return (x0 + sway * math.sin(2 * math.pi * sk_k * t / IDLE), lerp(top, bot, f))

        def al(t, period=period, ph=ph, alpha=alpha):
            f = (t / period + ph) % 1.0
            return alpha * (1.0 if 0.03 < f < 0.97 else 0.0)
        anim3(nm, 'translate', pos)
        anim3(nm, 'alpha', al)
        sk.anim('start', nm, 'alpha', start_of(al, lambda t: seg(t, 0.3, START, 0, 1)))
        anim3(nm, 'rotate', lambda t, spin=spin: spin * t / IDLE * 4 / 4)

    # burst: start only
    for nm, ang, sp, dl, rot in burst:
        def bpos(t, ang=ang, sp=sp, dl=dl):
            u = max(0.0, t - LAND + 0.02 - dl)
            k = out_cubic(min(1.0, u / 0.45))
            return (math.cos(ang) * sp * k, ry * 0.5 + math.sin(ang) * sp * k * 0.75 - 260 * u * u)
        sk.anim('start', nm, 'translate', bpos)
        sk.anim('start', nm, 'alpha', lambda t, dl=dl: env(t, LAND - 0.02 + dl, LAND + 0.04 + dl, START - 0.3, START))
        sk.anim('start', nm, 'rotate', lambda t, rot=rot: rot * max(0.0, t - LAND))
        sk.anim('idle', nm, 'alpha', lambda t: 0)
        sk.anim('end', nm, 'alpha', lambda t: 0)

    sk.write()


if __name__ == '__main__':
    only = sys.argv[1:]
    for p in PLATES:
        if not only or p in only:
            build(p)
