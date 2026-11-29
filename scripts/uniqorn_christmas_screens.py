"""UNIQristmas — feature (preview) screen + bonus screen as Spine 4.1 skeletons.

Built on scripts/sugar_galaxy_screens.py (same mechanic: 8+ anywhere tumbles, x-tokens, rockets
= bombs, 3+ scatters = 7 free spins), same contract: a full-screen skeleton on the game's design
canvas (origin = centre, 1 unit = 1 design px, y up), `intro` (3s) -> `idle` (4s seamless loop).
Four variants: feature/bonus x desk (1932x940) / mob (780x1416). The background is NOT in the
skeleton — js/uniqorn-christmas/screensfx.js puts the game's own bg under the canvas (cover).

Art is the game's own: symbols, logo, the free-spins counter plate, the last-wins plate (chip
band), the popups' light and the hero in his armchair (PSB original, awake); card panels, snow caps and the snowfall are drawn here.

Texts come from uniqorn_christmas_texts/fitlib.py (one fixed size per field for EN + the 11
client languages); --lang xx draws another language, --notext leaves bare txt bones
(+ text_fields.json) for the localisation hand-off.

Usage:
  python scripts/uniqorn_christmas_screens.py [out_dir] [--lang ru] [--notext]
"""

import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'uniqorn_christmas_texts'))
from spine_screen_kit import (  # noqa: E402
    Skel, breathe, clamp, flash_of, hexc, out_back, out_cubic, pulse, rays, seg,
    soft_glow, spark, trim, vgrad, wave,
)
import fitlib  # noqa: E402
import ice_spin_deluxe_fx as _ice  # noqa: E402


class Skel(Skel):  # noqa: F811
    """The kit's Skel, written without the 256-colour quantisation (Uniqorn art is shipped
    lossless — memory: Uniqorn assets are not crunched)."""
    quantize = False
    write = _ice.Fx.write

ROOT = os.path.dirname(HERE)
ART_DIR = os.path.join(ROOT, 'front', 'img', 'uniqorn-christmas')
_ap = argparse.ArgumentParser()
_ap.add_argument('out', nargs='?', default=os.path.join(ART_DIR, 'screens'))
_ap.add_argument('--lang', default='en')
_ap.add_argument('--notext', action='store_true')
_A = _ap.parse_args()
OUT, LANG, NOTEXT = _A.out, _A.lang, _A.notext
RECS = {(r['screen'], r['dev'], r['key']): r for r in fitlib.fields()}
TEXT_FIELDS = []
PANEL_DESK, PANEL_MOB = fitlib.texts.PANEL['desk'], fitlib.texts.PANEL['mob']
CHIP_W = fitlib.texts.CHIP_W

INTRO = 3.0
IDLE = 4.0
DESK = (1932, 940)
MOB = (780, 1416)


# --------------------------------------------------------------------------
# source art

def rgba(*p):
    return Image.open(os.path.join(ART_DIR, *p)).convert('RGBA')


def symbol(code):
    return trim(rgba('symbols', f'{code}.png'))


GOLD = [(0, hexc('fffbd0')), (0.42, hexc('ffd83a')), (1, hexc('ff8a00'))]


# --------------------------------------------------------------------------
# translatable text fields (see sugar_galaxy_screens.py — same machinery)

def field(screen, dev, key):
    r = RECS[(screen, dev, key)]
    im, sc = fitlib.block(key, LANG, r)
    return dict(rec=r, im=im, reg=f'{key}_{dev}', w=im.width * sc, h=im.height * sc,
                bw=r['box_w'], bh=r['box_h'])


def place(sk, slot, bone, f):
    r = f['rec']
    if NOTEXT:
        TEXT_FIELDS.append(dict(skeleton=sk.name, screen=r['screen'], device=r['dev'], key=r['key'],
                                bone=bone, slot=slot, box_w=r['box_w'], box_h=r['box_h'],
                                font_px=r['px'], en_font_px=r['en_px'], limit=r['limit'],
                                style=fitlib.TEXTS[r['key']]['style']))
        return sk.slot_empty(slot, bone)
    sk.image(f['reg'], f['im'])
    return sk.slot(slot, bone, f['reg'], w=f['w'])


def xmas_panel(w, h, radius=34):
    """Card: the reels' deep plum glass in a gold rim, a snow cap sitting on its top edge."""
    pad = 40
    W, H = w + 2 * pad, h + 2 * pad
    box = [pad, pad, pad + w - 1, pad + h - 1]
    m = Image.new('L', (W, H))
    ImageDraw.Draw(m).rounded_rectangle(box, radius, fill=255)
    out = Image.new('RGBA', (W, H))
    # warm outer glow
    rim = Image.new('L', (W, H))
    ImageDraw.Draw(rim).rounded_rectangle(box, radius, outline=255, width=12)
    out.paste(Image.new('RGBA', (W, H), hexc('ffb24a')), (0, 0), rim.filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.7))
    body = vgrad((W, H), [(0, hexc('5b1a52', 240)), (0.5, hexc('3a0d3c', 244)), (1, hexc('200626', 248))])
    gloss = Image.new('L', (W, H))
    gd = ImageDraw.Draw(gloss)
    for x0, bw, a in ((-0.15, 0.22, 26), (0.22, 0.08, 16), (0.55, 0.3, 12)):
        x0, bw = x0 * W, bw * W
        gd.polygon([(x0 + H * 0.6, 0), (x0 + bw + H * 0.6, 0), (x0 + bw, H), (x0, H)], fill=a)
    body.paste(Image.new('RGBA', (W, H), (255, 240, 220, 255)), (0, 0), ImageChops.multiply(gloss, m))
    out.paste(body, (0, 0), m)
    # gold rim: dark outer line, bright gold band, pale inner line
    for width, col, inset in ((10, '8a4a08', 0), (7, 'f2c24a', 1), (2, 'fff1b8', 3)):
        ln = Image.new('L', (W, H))
        bx = [box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset]
        ImageDraw.Draw(ln).rounded_rectangle(bx, radius - inset, outline=255, width=width)
        out.paste(Image.new('RGBA', (W, H), hexc(col)), (0, 0), ln)
    # snow cap: a lumpy white band hanging over the top edge, blue-grey underside shadow
    rnd = random.Random(w * 7 + h)
    cap = Image.new('L', (W, H))
    cd = ImageDraw.Draw(cap)
    top = pad - 10
    x = pad - 8
    while x < pad + w + 8:
        r = rnd.uniform(16, 30)
        cd.ellipse([x - r, top - r * 0.55, x + r, top + r * 0.95], fill=255)
        x += r * rnd.uniform(0.9, 1.3)
    cd.rounded_rectangle([pad - 6, top - 6, pad + w + 5, top + 16], 12, fill=255)
    # drips
    for _ in range(max(3, w // 110)):
        dx = rnd.uniform(pad + radius, pad + w - radius)
        dl = rnd.uniform(18, 36)
        cd.ellipse([dx - 11, top + 4, dx + 11, top + dl], fill=255)
    cap = cap.filter(ImageFilter.GaussianBlur(1.2))
    shadow = ImageChops.offset(cap, 0, 6).filter(ImageFilter.GaussianBlur(5))
    out.paste(Image.new('RGBA', (W, H), (40, 10, 30, 255)), (0, 0), shadow.point(lambda v: int(v * 0.55)))
    snow = vgrad((W, H), [(0, hexc('ffffff')), (0.06, hexc('f4f8ff')), (0.12, hexc('c9d8f0'))])
    out.paste(snow, (0, 0), cap)
    sparkle = Image.new('L', (W, H))
    sd = ImageDraw.Draw(sparkle)
    for _ in range(w // 16):
        sx, sy = rnd.uniform(pad, pad + w), rnd.uniform(top - 18, top + 6)
        sd.ellipse([sx - 1.3, sy - 1.3, sx + 1.3, sy + 1.3], fill=255)
    out.paste(Image.new('RGBA', (W, H), (255, 255, 255, 255)), (0, 0), ImageChops.multiply(sparkle, cap))
    return out


def hslice(im, w, h=None, edge=0.26):
    """3-slice a plate horizontally to width w (ends keep their art), optional height."""
    if h:
        im = im.resize((round(im.width * h / im.height), round(h)), Image.LANCZOS)
    e = round(im.width * edge)
    mid = im.crop((e, 0, im.width - e, im.height)).resize((max(1, round(w) - 2 * e), im.height), Image.LANCZOS)
    out = Image.new('RGBA', (round(w), im.height))
    out.alpha_composite(im.crop((0, 0, e, im.height)), (0, 0))
    out.alpha_composite(mid, (e, 0))
    out.alpha_composite(im.crop((im.width - e, 0, im.width, im.height)), (round(w) - e, 0))
    return out


def hero_still():
    """The hero in his armchair, awake (PSB original), as on the catalog cover."""
    hero = Image.new('RGBA', (1312, 1172))
    hero.alpha_composite(rgba('src', 'hero', 'parts', 'chair.png'))
    s = rgba('src', 'hero', 'santa_src.png')
    s = s.resize((round(s.width * .9009), round(s.height * .9009)), Image.LANCZOS)
    hero.alpha_composite(s, (73, 10))
    return trim(hero)


def snowflake(size=96):
    sys.path.insert(0, HERE)
    from uniqorn_christmas_fx import snowflake as sf
    return sf(size)


def star4(size=96):
    """Four-point twinkle: two crossed streaks + a hot core."""
    s = spark(size, max(6, size // 7))
    im = Image.new('RGBA', (size, size))
    im.alpha_composite(s, (0, (size - s.height) // 2))
    im.alpha_composite(s.rotate(90, expand=True), ((size - s.height) // 2, 0))
    core = soft_glow(size // 2)
    im.alpha_composite(core, (size // 4, size // 4))
    return im


def soft(im, w):
    """Blurry glow art gains nothing from full res — keep it small, stretch on screen."""
    return im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)


ART = {
    'logo': trim(rgba('img', 'logo.png')),
    'burst': soft(rgba('popups', 'rays_glow.png'), 720),
    'galaxy': soft(rgba('popups', 'rays_star.png'), 560),
    'plate': trim(rgba('img', 'plate_counter.png')),
    'band': hslice(trim(rgba('img', 'lastwin_row.png')), 1560, 150),
    'chipband': hslice(trim(rgba('img', 'lastwin_row.png')), 760, 132),
    'hero': hero_still(),
    'glow': soft_glow(256),
    'star': star4(96),
    'flake': snowflake(96),
    'rays': rays(560, n=16),
}
for code in ('x2', 'x3', 'x5', 'x7', 'x9', 'bomb', 'scatter', 'wild', 'lp_red', 'lp_blue', 'lp_yellow',
             'lp_green', 'hp_candy'):
    ART[code] = symbol(code)
ART['logo_flash'] = flash_of(ART['logo'], 0.9)
ART['bomb_flash'] = flash_of(ART['bomb'], 0.9)
ART['scatter_flash'] = flash_of(ART['scatter'], 0.8)

# Feature cards — copy matches the seed (app/seed/uniqorn_christmas.py): 8+ of a kind anywhere
# pays and tumbles, x-tokens add into the step multiplier, rockets clear their row + column,
# 3+ scatters = 7 free spins (retriggers +7).
CARDS = ['tumble', 'multi', 'rocket', 'fs']
ART['panel_desk'] = xmas_panel(PANEL_DESK[0], PANEL_DESK[1])
ART['panel_mob'] = xmas_panel(PANEL_MOB[0], PANEL_MOB[1], radius=30)


# --------------------------------------------------------------------------
# motion helpers (all idle offsets are 0 at t=0 so idle starts where intro ends)

def bob(t, amp, period=IDLE, phase=0.0):
    return amp * (wave(t, period, phase) - wave(0, period, phase))


def pop(t, t0, dur=0.55, s0=0.3):
    """Scale-in with overshoot, 1 after t0+dur."""
    return seg(t, t0, t0 + dur, s0, 1.0, out_back)


def fade(t, t0, dur=0.3):
    return seg(t, t0, t0 + dur, 0.0, 1.0, out_cubic)


def move(sk, bone, intro_fn, idle_fn):
    """Translate written as an offset from the bone's setup position (the kit
    wants the absolute local position, so the setup x/y is added back)."""
    d = next(b for b in sk.bones if b['name'] == bone)
    bx, by = d.get('x', 0), d.get('y', 0)

    def absolute(f):
        return lambda t: (bx + f(t)[0], by + f(t)[1])

    sk.both(bone, 'translate', absolute(intro_fn), absolute(idle_fn))


def uniform(fn):
    return lambda t: (fn(t),) * 2


def add_art(sk, *keys):
    for k in keys:
        sk.image(k, ART[k])


def twinkles(sk, parent, spots, seed, start=1.4, tint='fff2d8ff'):
    """Additive 4-point stars blinking out of phase; seamless over IDLE."""
    rnd = random.Random(seed)
    for i, (x, y, s) in enumerate(spots):
        b = sk.bone(f'tw{i}', parent, x, y)
        sk.slot(f'tw{i}', b, 'star', w=96 * s, blend='additive', color=tint)
        ph = rnd.random()
        per = rnd.choice((1.0, 2.0, 4.0))

        def blink(tau, ph=ph, per=per):
            return math.sin(math.pi * (((tau / per) + ph) % 1.0)) ** 4

        env = lambda t: clamp((t - start) / 0.6)  # noqa: E731
        sk.both(b, 'scale', uniform(lambda t, f=blink: 0.25 + 0.75 * f(t - INTRO) * env(t)),
                uniform(lambda t, f=blink: 0.25 + 0.75 * f(t)))
        # 4-point star: a 90deg turn per loop is seamless
        sk.both(b, 'rotate', lambda t: 90 * (t - INTRO) / IDLE, lambda t: 90 * t / IDLE)
        sk.both(f'tw{i}', 'alpha', lambda t, f=blink: f(t - INTRO) * env(t), lambda t, f=blink: f(t))


def light_burst(sk, name, parent, x, y, w, t0=0.0, alpha=0.9, rays_w=None, rays_alpha=0.35):
    """popup_light burst (breathing) + slowly turning rays behind it."""
    rw = rays_w or w * 0.75
    rb = sk.bone(f'{name}_rays', parent, x, y)
    sk.slot(f'{name}_rays', rb, 'rays', w=rw, blend='additive', color='ffd59aff')
    # 16 rays: a 22.5deg turn per loop is seamless
    sk.both(rb, 'rotate', lambda t: -22.5 * (t - INTRO) / IDLE, lambda t: -22.5 * t / IDLE)
    sk.both(rb, 'scale', uniform(lambda t: seg(t, t0, t0 + 0.8, 0.4, 1.0)), uniform(lambda t: 1))
    sk.both(f'{name}_rays', 'alpha', lambda t: rays_alpha * fade(t, t0, 0.6),
            lambda t: rays_alpha * (1 - 0.3 * (1 - math.cos(2 * math.pi * t / 2.0)) / 2))
    b = sk.bone(name, parent, x, y)
    sk.slot(name, b, 'burst', w=w, blend='additive', color='ffcf8cff')
    sk.both(b, 'scale', uniform(lambda t: seg(t, t0, t0 + 0.7, 0.3, 1.0)), uniform(lambda t: breathe(t, 2.0, 0.05)))
    sk.both(name, 'alpha', lambda t: alpha * fade(t, t0, 0.5),
            lambda t: alpha * (1 - 0.18 * (1 - math.cos(2 * math.pi * t / 2.0)) / 2))


def snowfall(sk, w, h, n, seed, t0=0.6):
    """Soft flakes drifting down the whole screen; every fall period divides IDLE and a flake is
    hidden while it wraps (off screen), so the loop is seamless."""
    rnd = random.Random(seed)
    top, bot = h / 2 + 60, -h / 2 - 60
    for i in range(n):
        x0 = -w / 2 + w * (i + rnd.uniform(0.1, 0.9)) / n
        size = rnd.uniform(18, 46)
        period = rnd.choice((IDLE, IDLE, IDLE / 2))
        ph = rnd.random()
        sway = rnd.uniform(10, 34)
        alpha = rnd.uniform(0.45, 0.9) * (0.75 if size < 26 else 1)
        b = sk.bone(f'snow{i}', 'root', x0, top)
        sk.slot(f'snow{i}', b, 'flake', w=size)

        def pos(tau, x0=x0, period=period, ph=ph, sway=sway):
            f = (tau / period + ph) % 1.0
            return (x0 + sway * math.sin(2 * math.pi * tau / IDLE + ph * 6), top + (bot - top) * f)

        def al(tau, period=period, ph=ph, alpha=alpha):
            f = (tau / period + ph) % 1.0
            return alpha if 0.02 < f < 0.98 else 0.0

        d = next(bb for bb in sk.bones if bb['name'] == b)
        bx, by = d.get('x', 0), d.get('y', 0)
        sk.both(b, 'translate', lambda t, p=pos: p(t - INTRO), lambda t, p=pos: p(t))
        sk.both(b, 'rotate', lambda t, i=i: 60 * (t - INTRO) / IDLE * (1 if i % 2 else -1),
                lambda t, i=i: 60 * t / IDLE * (1 if i % 2 else -1))
        sk.both(f'snow{i}', 'alpha', lambda t, a=al: a(t - INTRO) * clamp((t - t0) / 0.8), lambda t, a=al: a(t))


def floater(sk, name, region, parent, x, y, w, t0, amp=10, period=IDLE, phase=0.0, rot_amp=0.0,
            slide=(0, -40), alpha=1.0):
    b = sk.bone(name, parent, x, y)
    sk.slot(name, b, region, w=w)

    def pos(t, idle_t):
        k = seg(t, t0, t0 + 0.8, 1.0, 0.0)
        return (slide[0] * k, slide[1] * k + bob(idle_t, amp, period, phase))

    move(sk, b, lambda t: pos(t, 0), lambda t: pos(99, t))
    if rot_amp:
        sk.both(b, 'rotate', lambda t: 0, lambda t: bob(t, rot_amp, period, phase + 0.25))
    sk.both(b, 'scale', uniform(lambda t: pop(t, t0, 0.7, 0.5)), uniform(lambda t: 1))
    sk.both(name, 'alpha', lambda t: alpha * fade(t, t0, 0.4), lambda t: alpha)
    return b


def tap_hint(sk, screen, dev, key, y):
    b = sk.bone('tap', 'root', 0, y)
    place(sk, 'tap', b, field(screen, dev, key))
    sk.both(b, 'scale', uniform(lambda t: seg(t, 2.2, 2.7, 0.8, 1.0, out_back)), uniform(lambda t: breathe(t, 2.0, 0.04)))
    sk.both('tap', 'alpha', lambda t: fade(t, 2.2, 0.5),
            lambda t: 0.775 + 0.225 * math.cos(2 * math.pi * t / 2.0))


# --------------------------------------------------------------------------
# feature (preview) screen

def card_icons(sk, key, parent, t0, s):
    """Card illustration, centred on `parent`; s = icon scale (1 = 150 units)."""
    if key == 'tumble':
        for i, (code, x, y, sz, ph) in enumerate((('lp_blue', -74, -6, 116, 0.0), ('lp_yellow', 74, -6, 116, 0.33),
                                                  ('lp_red', 0, 22, 136, 0.66))):
            b = sk.bone(f'{key}_i{i}', parent, x * s, y * s)
            sk.slot(f'{key}_i{i}', b, code, w=sz * s)
            sk.both(b, 'scale', uniform(lambda t, d=t0 + 0.1 * i: pop(t, d, 0.5, 0.0)), uniform(lambda t: 1))
            # tumble: each bauble drops in from above, then bobs
            move(sk, b, lambda t, d=t0 + 0.1 * i: (0, seg(t, d, d + 0.45, 90 * s, 0, out_back)),
                    lambda t, ph=ph: (0, bob(t, 7 * s, 2.0, ph)))
            sk.both(b, 'rotate', lambda t: 0, lambda t, ph=ph: bob(t, 6, IDLE, ph))
    elif key == 'multi':
        for i, code in enumerate(('x2', 'x5', 'x7', 'x9')):
            col, row = i % 2, i // 2
            b = sk.bone(f'{key}_i{i}', parent, (col - 0.5) * 130 * s, (0.5 - row) * 88 * s)
            sk.slot(f'{key}_i{i}', b, code, w=(92 + 5 * i) * s)
            sk.both(b, 'scale', uniform(lambda t, d=t0 + 0.08 * i: pop(t, d, 0.45, 0.0)),
                    uniform(lambda t, i=i: 1 + 0.12 * pulse(t, 2.0, i * 0.12, sharp=6)))
            sk.both(b, 'rotate', lambda t: 0, lambda t, i=i: bob(t, 7, 2.0, i * 0.25))
    elif key == 'rocket':
        g = sk.bone(f'{key}_glow', parent, 0, -6 * s)
        sk.slot(f'{key}_glow', g, 'glow', w=260 * s, blend='additive', color='ff7a3aff')
        sk.both(g, 'scale', uniform(lambda t: pop(t, t0, 0.5, 0.0)), uniform(lambda t: breathe(t, 1.0, 0.18)))
        sk.both(f'{key}_glow', 'alpha', lambda t: 0.7 * fade(t, t0), lambda t: 0.7 - 0.3 * pulse(t, 1.0, 0.0, 2))
        b = sk.bone(f'{key}_i0', parent)
        sk.slot(f'{key}_i0', b, 'bomb', w=170 * s)
        fl = sk.slot(f'{key}_fl', b, 'bomb_flash', w=170 * s, blend='additive')
        sk.both(b, 'scale', uniform(lambda t: pop(t, t0, 0.5, 0.0)),
                uniform(lambda t: 1 + 0.06 * pulse(t, 1.0, 0.0, 4)))
        # the rocket strains to take off: a quick shake in the first quarter of every second
        sk.both(b, 'rotate', lambda t: 0,
                lambda t: 5 * math.sin(2 * math.pi * t * 6) * pulse(t, 1.0, 0.0, 2))
        sk.both(fl, 'alpha', lambda t: seg(t, t0 + 0.35, t0 + 0.75, 0.8, 0.0) if t > t0 + 0.35 else 0,
                lambda t: 0.45 * pulse(t, 1.0, 0.0, 6))
    elif key == 'fs':
        g = sk.bone(f'{key}_glow', parent, 0, 0)
        sk.slot(f'{key}_glow', g, 'glow', w=260 * s, blend='additive', color='ffd45aff')
        sk.both(g, 'scale', uniform(lambda t: pop(t, t0, 0.5, 0.0)), uniform(lambda t: breathe(t, 2.0, 0.15)))
        sk.both(f'{key}_glow', 'alpha', lambda t: 0.6 * fade(t, t0), lambda t: 0.6)
        b = sk.bone(f'{key}_i0', parent)
        sk.slot(f'{key}_i0', b, 'scatter', w=180 * s)
        fl = sk.slot(f'{key}_fl', b, 'scatter_flash', w=180 * s, blend='additive')
        sk.both(b, 'scale', uniform(lambda t: pop(t, t0, 0.55, 0.0)), uniform(lambda t: 1))
        move(sk, b, lambda t: (0, 0), lambda t: (0, bob(t, 9 * s, 2.0)))
        sk.both(fl, 'alpha', lambda t: 0, lambda t: 0.5 * pulse(t, 4.0, 0.5, 8))


def feature_card(sk, dev, idx, key, x, y, panel, pw, ph, t0, s):
    c = sk.bone(f'card{idx}', 'root', x, y)
    sk.slot(f'card{idx}', c, panel, w=pw + 80)  # panel png carries a 40px glow pad
    sk.both(c, 'scale', uniform(lambda t: pop(t, t0, 0.55, 0.4)), uniform(lambda t: 1))
    move(sk, c, lambda t: (0, seg(t, t0, t0 + 0.55, -70, 0)),
            lambda t: (0, bob(t, 5, IDLE, idx * 0.25)))
    sk.both(f'card{idx}', 'alpha', lambda t: fade(t, t0, 0.25), lambda t: 1)

    # fixed text boxes: the title box hangs from the card's top, the caption box stands on
    # its bottom, and the illustration takes whatever is left between them.
    tf, df = field('feature', dev, f't_{key}'), field('feature', dev, f'd_{key}')
    t_y = ph * 0.5 - 26 * s - tf['bh'] / 2
    d_y = -ph * 0.5 + 26 * s + df['bh'] / 2
    tb = sk.bone(f'card{idx}_t', c, 0, t_y)
    place(sk, f'card{idx}_t', tb, tf)
    sk.both(f'card{idx}_t', 'alpha', lambda t: fade(t, t0 + 0.15), lambda t: 1)

    # illustration centred in the gap between the title and the caption boxes
    gap_top = t_y - tf['bh'] / 2
    gap_bot = d_y + df['bh'] / 2
    ib = sk.bone(f'card{idx}_icon', c, 0, (gap_top + gap_bot) / 2)
    card_icons(sk, key, ib, t0 + 0.25, s)

    db = sk.bone(f'card{idx}_d', c, 0, d_y)
    place(sk, f'card{idx}_d', db, df)
    sk.both(f'card{idx}_d', 'alpha', lambda t: fade(t, t0 + 0.3), lambda t: 1)


def build_feature(variant):
    w, h = DESK if variant == 'desk' else MOB
    sk = Skel(f'feature_{variant}', w, h, res=1.0, out_dir=OUT, intro=INTRO, idle=IDLE)
    add_art(sk, 'logo', 'logo_flash', 'burst', 'rays', 'glow', 'star', 'flake', 'lp_blue', 'lp_yellow', 'lp_red',
            'lp_green', 'hp_candy', 'wild', 'x2', 'x5', 'x7', 'x9', 'bomb', 'bomb_flash', 'scatter', 'scatter_flash',
            'panel_desk' if variant == 'desk' else 'panel_mob')

    if variant == 'desk':
        logo_y, logo_w = 318, 560
        cards = [(-588 + 392 * i, -95) for i in range(4)]   # inside the 1612-wide safe area
        panel, pw, ph, s = 'panel_desk', PANEL_DESK[0], PANEL_DESK[1], 1.0
        tap_y = -400
        deco = [('wild', -640, 320, 150, 0.1), ('hp_candy', 650, 320, 130, 0.6), ('lp_green', 470, 410, 70, 0.35),
                ('lp_red', -470, 410, 64, 0.8)]
        spots = [(-430, 380, 0.8), (420, 400, 1.0), (-900, 330, 0.7), (880, 380, 0.6), (-240, 210, 0.5),
                 (250, 220, 0.6), (-910, -60, 0.6), (930, -120, 0.7), (0, -420, 0.5)]
        flakes = 34
    else:
        logo_y, logo_w = 525, 460   # the phone frame shows y within +-608
        cards = [(-193, 215), (193, 215), (-193, -230), (193, -230)]
        panel, pw, ph, s = 'panel_mob', PANEL_MOB[0], PANEL_MOB[1], 0.86
        tap_y = -540
        deco = [('lp_red', 320, 560, 64, 0.1), ('lp_green', -325, 565, 58, 0.6)]
        spots = [(-250, 660, 0.7), (230, 470, 0.8), (-330, 470, 0.5), (340, -10, 0.6), (-340, -460, 0.6),
                 (300, -620, 0.5), (0, 680, 0.5)]
        flakes = 18

    light_burst(sk, 'burst', 'root', 0, logo_y - 10, logo_w * 2.2, t0=0.0, alpha=0.7)
    snowfall(sk, w, h, flakes, seed=3)
    for i, (region, x, y, dw, ph_) in enumerate(deco):
        floater(sk, f'deco{i}', region, 'root', x, y, dw, 0.5 + 0.15 * i, amp=12, phase=ph_, rot_amp=6)

    lb = sk.bone('logo', 'root', 0, logo_y)
    sk.slot('logo', lb, 'logo', w=logo_w)
    sk.slot('logo_flash', lb, 'logo_flash', w=logo_w, blend='additive')
    sk.both(lb, 'scale', uniform(lambda t: seg(t, 0.15, 0.85, 0.2, 1.0, out_back)),
            uniform(lambda t: breathe(t, IDLE, 0.025)))
    move(sk, lb, lambda t: (0, 0), lambda t: (0, bob(t, 6)))
    sk.both('logo', 'alpha', lambda t: fade(t, 0.15, 0.25), lambda t: 1)
    sk.both('logo_flash', 'alpha', lambda t: seg(t, 0.6, 1.1, 0.85, 0.0) if t >= 0.6 else 0,
            lambda t: 0.4 * pulse(t, IDLE, 0.55, 10))

    for i, ((x, y), key) in enumerate(zip(cards, CARDS)):
        feature_card(sk, variant, i, key, x, y, panel, pw, ph, 0.75 + 0.18 * i, s)

    twinkles(sk, 'root', spots, seed=7)
    tap_hint(sk, 'feature', variant, 'tap_continue', tap_y)
    sk.write()


# --------------------------------------------------------------------------
# bonus screen

def info_chip(sk, dev, idx, icon, key, x, y, cw, t0, from_x, icon_w, ribbon=True):
    """Compact "icon + caption" group, optionally on its own ribbon of width cw."""
    c = sk.bone(f'chip{idx}', 'root', x, y)
    if ribbon:
        sk.slot(f'chip{idx}', c, 'chipband', w=cw + 40)
        sk.both(f'chip{idx}', 'alpha', lambda t: fade(t, t0, 0.4), lambda t: 1)
    move(sk, c, lambda t: (seg(t, t0, t0 + 0.6, from_x, 0), 0), lambda t: (0, bob(t, 4, IDLE, idx * 0.5)))
    f = field('bonus', dev, key)
    gap = 26
    total = icon_w + gap + f['bw']
    ib = sk.bone(f'chip{idx}_i', c, -total / 2 + icon_w / 2, 4)
    sk.slot(f'chip{idx}_i', ib, icon, w=icon_w)
    sk.both(ib, 'scale', uniform(lambda t: pop(t, t0 + 0.3, 0.5, 0.0)),
            uniform(lambda t: 1 + 0.1 * pulse(t, 2.0, idx * 0.25, 6)))
    sk.both(ib, 'rotate', lambda t: 0, lambda t: bob(t, 8, 2.0, idx * 0.5))
    tb = sk.bone(f'chip{idx}_t', c, total / 2 - f['bw'] / 2, 0)
    place(sk, f'chip{idx}_t', tb, f)
    sk.both(f'chip{idx}_t', 'alpha', lambda t: fade(t, t0 + 0.25, 0.4), lambda t: 1)


def build_bonus(variant):
    w, h = DESK if variant == 'desk' else MOB
    sk = Skel(f'bonus_{variant}', w, h, res=1.0, out_dir=OUT, intro=INTRO, idle=IDLE)
    add_art(sk, 'burst', 'rays', 'galaxy', 'glow', 'star', 'flake', 'plate', 'x2', 'x5', 'x7', 'x9', 'scatter',
            'lp_red', 'lp_green', 'hp_candy', 'wild')

    if variant == 'desk':
        won_y, title_y = 380, 235
        plate_y, plate_w = 20, 300
        chips = [(-380, -235, CHIP_W['desk'][0], -300), (380, -235, CHIP_W['desk'][0], 300)]
        band = (0, -235, 1560)  # one plate under both groups
        chip_icon = CHIP_W['desk'][1]
        tap_y = -395
        deco = [('lp_red', 620, 330, 80, 0.1), ('lp_green', -620, 330, 74, 0.6)]
        tokens = [('x2', -262, 85), ('x5', 262, 85), ('x7', -262, -55), ('x9', 262, -55)]
        token_w = 120
        spots = [(-480, 330, 0.8), (480, 340, 0.9), (-880, -280, 0.7), (870, -260, 0.6), (-160, 120, 0.5),
                 (170, -60, 0.5), (0, 440, 0.5)]
        flakes = 34
    else:
        won_y, title_y = 555, 440   # inside the phone frame's +-608
        plate_y, plate_w = 170, 290
        chips = [(0, -230, CHIP_W['mob'][0], -420), (0, -400, CHIP_W['mob'][0], 420)]
        band = None
        chip_icon = CHIP_W['mob'][1]
        tap_y = -570
        deco = [('wild', -305, 560, 96, 0.1), ('hp_candy', 310, 560, 84, 0.6)]
        tokens = [('x2', -250, 300), ('x5', 250, 300), ('x7', -250, 60), ('x9', 250, 60)]
        token_w = 112
        spots = [(-300, 560, 0.6), (300, 520, 0.7), (-340, 140, 0.5), (340, 0, 0.6), (-300, -560, 0.5),
                 (300, -650, 0.5)]
        flakes = 18

    # star light behind the counter
    gb = sk.bone('galaxy', 'root', 0, plate_y)
    sk.slot('galaxy', gb, 'galaxy', w=plate_w * 3.2, blend='additive', color='ffe2b0ff')
    sk.both(gb, 'scale', uniform(lambda t: seg(t, 0.0, 1.0, 0.4, 1.0)), uniform(lambda t: breathe(t, IDLE, 0.06)))
    sk.both(gb, 'rotate', lambda t: seg(t, 0.0, 1.2, 40, 0), lambda t: bob(t, 6))
    sk.both('galaxy', 'alpha', lambda t: 0.7 * fade(t, 0.0, 0.8), lambda t: 0.7)
    light_burst(sk, 'burst', 'root', 0, plate_y + 40, plate_w * 4.2, t0=0.6, alpha=0.6, rays_w=plate_w * 3.4,
                rays_alpha=0.3)
    snowfall(sk, w, h, flakes, seed=5)

    if variant == 'desk':
        # the hero in his armchair, left (the gifts-in-snow pile on the right was dropped, 2026-11-29)
        add_art(sk, 'hero')
        floater(sk, 'hero', 'hero', 'root', -615, 40, 520, 0.3, amp=6, slide=(-120, 0))
    for i, (region, x, y, dw, ph_) in enumerate(deco):
        floater(sk, f'deco{i}', region, 'root', x, y, dw, 0.5 + 0.15 * i, amp=12, phase=ph_, rot_amp=7)

    # "YOU HAVE WON" drops in, "FREE SPINS" slams down with a flash
    yb = sk.bone('won', 'root', 0, won_y)
    place(sk, 'won', yb, field('bonus', variant, 't_you_won'))
    move(sk, yb, lambda t: (0, seg(t, 0.2, 0.7, 50, 0)), lambda t: (0, 0))
    sk.both('won', 'alpha', lambda t: fade(t, 0.2, 0.4), lambda t: 1)

    tb = sk.bone('title', 'root', 0, title_y)
    tfs = field('bonus', variant, 't_free_spins')
    place(sk, 'title', tb, tfs)
    if NOTEXT:
        sk.slot_empty('title_flash', tb)
    else:
        sk.image('t_free_spins_flash', flash_of(tfs['im'], 0.9))
        sk.slot('title_flash', tb, 't_free_spins_flash', w=tfs['w'], blend='additive')

    def slam(t):
        return seg(t, 0.35, 0.8, 2.2, 0.94, out_cubic) if t < 0.8 else seg(t, 0.8, 1.05, 0.94, 1.0, out_back)

    sk.both(tb, 'scale', uniform(slam), uniform(lambda t: breathe(t, 2.0, 0.025)))
    sk.both('title', 'alpha', lambda t: fade(t, 0.35, 0.2), lambda t: 1)
    sk.both('title_flash', 'alpha', lambda t: seg(t, 0.8, 1.3, 0.9, 0.0) if t >= 0.8 else 0,
            lambda t: 0.35 * pulse(t, IDLE, 0.5, 10))

    # soft glow UNDER the plate (additive on top would wash the plate out)
    rg = sk.bone('plate_glow', 'root', 0, plate_y)
    sk.slot('plate_glow', rg, 'glow', w=plate_w * 1.9, blend='additive', color='ffb04aff')
    sk.both(rg, 'scale', uniform(lambda t: seg(t, 1.0, 1.6, 0.2, 1.0)), uniform(lambda t: breathe(t, 2.0, 0.1)))
    sk.both('plate_glow', 'alpha', lambda t: seg(t, 1.0, 1.4, 0.0, 1.0) * (1 - 0.5 * fade(t, 1.4, 0.8)),
            lambda t: 0.5)

    # the free-spins counter plate of the game (the live count is DOM, glued to bone "count")
    pb = sk.bone('plate', 'root', 0, plate_y)
    sk.slot('plate', pb, 'plate', w=plate_w)
    sk.bone('count', pb, 0, -plate_w * 0.0124)   # the green panel's centre (51% of the plate)
    sk.both(pb, 'scale', uniform(lambda t: pop(t, 1.0, 0.6, 0.0)),
            uniform(lambda t: 1 + 0.05 * pulse(t, 2.0, 0.0, 6)))
    sk.both('plate', 'alpha', lambda t: fade(t, 1.0, 0.2), lambda t: 1)

    # multiplier tokens round the plate (pop in, then bob)
    for i, (code, x, y) in enumerate(tokens):
        b = sk.bone(f'tok{i}', 'root', x, y)
        sk.slot(f'tok{i}', b, code, w=token_w)
        d = 1.3 + 0.12 * i
        sk.both(b, 'scale', uniform(lambda t, d=d: pop(t, d, 0.5, 0.0)),
                uniform(lambda t, i=i: 1 + 0.1 * pulse(t, 2.0, i * 0.12, 6)))
        move(sk, b, lambda t, d=d, x=x: (seg(t, d, d + 0.5, -x * 0.5, 0), 0),
                lambda t, i=i: (0, bob(t, 10, 2.0, i * 0.25)))
        sk.both(b, 'rotate', lambda t: 0, lambda t, i=i: bob(t, 8, IDLE, i * 0.25))
        sk.both(f'tok{i}', 'alpha', lambda t, d=d: fade(t, d, 0.25), lambda t: 1)

    if band:
        add_art(sk, 'band')
        bx, by, bw = band
        rb = sk.bone('band', 'root', bx, by)
        sk.slot('band', rb, 'band', w=bw)
        sk.both(rb, 'scale', lambda t: (seg(t, 1.5, 2.0, 0.2, 1.0), 1), uniform(lambda t: 1))
        sk.both('band', 'alpha', lambda t: fade(t, 1.5, 0.4), lambda t: 1)
    else:
        add_art(sk, 'chipband')
    (x0, y0, cw0, f0), (x1, y1, cw1, f1) = chips
    info_chip(sk, variant, 0, 'x5', 'chip_multi', x0, y0, cw0, 1.6, f0, chip_icon, ribbon=not band)
    info_chip(sk, variant, 1, 'scatter', 'chip_fs', x1, y1, cw1, 1.75, f1, chip_icon, ribbon=not band)

    twinkles(sk, 'root', spots, seed=11)
    tap_hint(sk, 'bonus', variant, 'tap_start', tap_y)
    sk.write()


def stamp_pages():
    """animation.png -> animation.png?v=<hash> in every atlas, so a rebuilt page is never served
    from the browser cache under its old name."""
    import hashlib
    for d in os.listdir(OUT):
        at = os.path.join(OUT, d, 'animation.atlas')
        if not os.path.exists(at):
            continue
        lines = open(at).read().split('\n')
        for i, ln in enumerate(lines):
            name = ln.split('?')[0]
            if name.endswith('.png') and ':' not in ln:
                h = hashlib.md5(open(os.path.join(OUT, d, name), 'rb').read()).hexdigest()[:8]
                lines[i] = f'{name}?v={h}'
        open(at, 'w').write('\n'.join(lines))


if __name__ == '__main__':
    for v in ('desk', 'mob'):
        build_feature(v)
        build_bonus(v)
    stamp_pages()
    if NOTEXT:
        with open(os.path.join(OUT, 'text_fields.json'), 'w') as f:
            json.dump(TEXT_FIELDS, f, ensure_ascii=False, indent=1)
        print('text fields', len(TEXT_FIELDS))
