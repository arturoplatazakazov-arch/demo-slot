"""UNIQristmas: the game's short sounds, synthesized to sit with the user's Christmas music
(F major, sleigh bells, celesta, glass baubles, gift paper). Uses the Gangsta Casino DSP kit
(scripts/gc_sound/dsp.py + foley.py).

    python scripts/uniqorn_christmas_sfx.py [event ...]      # needs numpy scipy lameenc

Output: front/sound/uniqorn-christmas/SFX_<event>.mp3 (192 kbps), each levelled to the
loudness of the sound it replaces (Sugar Galaxy / common pack) so the mix stays put.
"""
import os
import sys

import lameenc
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'gc_sound'))
import dsp  # noqa: E402
import foley  # noqa: E402
from dsp import SR, mix  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), '..', 'front', 'sound', 'uniqorn-christmas')
R = np.random.default_rng(7)

# F major: F A C
F5, A5, C6, F6, A6, C7, F7 = 77, 81, 84, 89, 93, 96, 101


def note(m):
    return dsp.hz(float(m))


def sleigh(dur=0.5, n=14, rate=1.0):
    """a shaken sleigh-bell cluster: many tiny bright metallic jingles"""
    parts = []
    for _ in range(n):
        f = R.uniform(3400, 6800)
        parts.append((dsp.coin(f, 0.18, R) * 0.35, (R.random() ** rate) * dur, 0.5 + 0.5 * R.random()))
    return mix(*parts)


def glass(f=2600, dur=0.35):
    return dsp.bell(f, dur, 2.76, 1.3, dur * 0.3) * 0.6 + dsp.bell(f * 1.5, dur, 3.1, 0.8, dur * 0.2) * 0.25


def paper(dur=0.5, density=900, lo=1800, hi=7000, shape=None):
    """gift paper: dense random crinkle clicks through a band, under an envelope"""
    n = dsp.n_of(dur)
    x = np.zeros(n)
    k = int(density * dur)
    pos = R.integers(0, n - 40, k)
    for p in pos:
        L = int(R.integers(8, 40))
        x[p:p + L] += R.normal(0, 1, L) * np.exp(-np.arange(L) / (L / 4)) * R.uniform(0.2, 1)
    x = dsp.bp(dsp.hp(x, lo), (lo + hi) / 2, 0.6) + dsp.noise(dur, R, 'pink')[:n] * 0.15
    env = shape(np.linspace(0, 1, n)) if shape else np.sin(np.linspace(0, np.pi, n)) ** 0.7
    return x * env


def firework():
    rise = dsp.whoosh(0.4, 700, 5500, 3.0, R) * 0.6
    pop = mix((dsp.lp(dsp.noise(0.25, R) * dsp.env_exp(0.25, 0.05), 2500) * 1.2, 0.0), (dsp.kick(0.3, 120, 40, 0.8, 0.4, R) * 0.6, 0.0))
    crackle = mix(*[(dsp.hp(dsp.noise(0.012, R), 3000) * dsp.env_exp(0.012, 0.003), R.uniform(0, 0.8), R.uniform(0.2, 0.7))
                    for _ in range(60)])
    return mix((rise, 0.0), (pop, 0.38), (crackle, 0.45), (foley.sparkle_dust(R, 10, 0.7) * 0.6, 0.45))


def snore_snort():
    t = np.linspace(0, 0.7, dsp.n_of(0.7), endpoint=False)
    pulse = (0.5 + 0.5 * np.sin(2 * np.pi * 28 * t)) ** 3          # throat flutter
    snore = dsp.lp(dsp.noise(0.7, R, 'pink'), 420) * pulse * np.sin(np.linspace(0, np.pi, len(t))) ** 0.6
    snore = dsp.bp(snore, 180, 1.2) * 2.5 + dsp.osc('saw', dsp.sweep(95, 80, 0.7), 0.7) * pulse * 0.08
    snort = mix((dsp.bp(dsp.noise(0.18, R), 900, 2.0) * dsp.env_exp(0.18, 0.05) * 1.4, 0.0),
                (dsp.osc('sine', dsp.sweep(320, 520, 0.18), 0.18) * dsp.env_exp(0.18, 0.06) * 0.3, 0.0))
    return mix((snore, 0.0), (snort, 0.66))


def build():
    return {
        # spin: a festive whoosh with a sleigh-bell shake
        'spinStart': (mix((dsp.whoosh(0.4, 500, 4200, 2.0, R) * 0.5, 0.0), (sleigh(0.35, 16, 0.7), 0.02)), -17.6),
        # a glass bauble landing on felt (fires for every cell: short and soft)
        'cascadeDrop': (glass(R.uniform(2400, 2800), 0.22) * dsp.env_exp(0.22, 0.06), -31.0),
        # every combination: celesta F-C rise + a little jingle
        'smallWin': (mix((foley.celesta([F6, C7, F7], 0.07), 0.0), (sleigh(0.3, 8), 0.05)), -20.5),
        # the winners shatter into sparkles
        'winBoom': (mix((foley.glass_smash(R, 0.6) * 0.8, 0.0), (foley.sparkle_dust(R, 12, 0.6, 3500, 9000), 0.05)), -16.0),
        # the rocket: whoosh up, pop, crackle
        'bombExplode': (firework(), -16.5),
        # the multiplier token flying to the counter, ending on a bell
        'multiplierToken': (mix((dsp.whoosh(0.35, 800, 6000, 3.0, R) * 0.5, 0.0), (dsp.bell(note(C7), 1.0, 3.5, 2.0, 0.4), 0.3),
                                (dsp.bell(note(F7), 0.8, 3.5, 1.5, 0.3) * 0.5, 0.34)), -19.0),
        # scatters launch the bonus: harp gliss up in F, sleigh bells, sparkle
        'scatterWin': (mix((foley.harp_gliss(R, 65, True, 14, 0.045), 0.0), (sleigh(1.2, 26, 0.8), 0.1),
                           (foley.sparkle_dust(R, 16, 1.2), 0.3), (dsp.bell(note(F6), 1.4, 3.5, 2.0, 0.6) * 0.7, 0.65)), -17.0),
        # gift wrap: paper slides in and crinkles
        'wrapIn': (mix((paper(0.55, 1400, shape=lambda u: np.minimum(1, u * 4) * (1 - u) ** 0.6), 0.0),
                       (dsp.whoosh(0.45, 300, 2200, 1.5, R) * 0.35, 0.0)), -20.0),
        # the bow: a satin "fwip", a pop and a bell
        'wrapBow': (mix((dsp.bp(dsp.noise(0.12, R), 3000, 1.5) * dsp.env_exp(0.12, 0.04) * 0.8, 0.0),
                        (dsp.bubble(400, 1300, 0.09) * 0.7, 0.08), (dsp.bell(note(A6), 1.0, 3.5, 2.0, 0.4) * 0.7, 0.1),
                        (dsp.bell(note(C7), 0.9, 3.5, 1.5, 0.35) * 0.5, 0.16)), -19.0),
        # the paper tears open, the new screen sparkles
        'wrapOut': (mix((paper(0.7, 2600, 1200, 8000, shape=lambda u: np.minimum(1, u * 6) * (1 - u) ** 1.2) * 1.2, 0.0),
                        (foley.sparkle_dust(R, 14, 0.7), 0.25), (foley.celesta([C6, F6, A6, C7], 0.05), 0.3)), -18.5),
        # the hero: a snore cut by a surprised snort
        'heroWake': (snore_snort(), -21.0),
        # the hero points at BUY BONUS: a slide-whistle wink and a ding
        'heroPoint': (mix((dsp.osc('sine', dsp.sweep(900, 1900, 0.16), 0.16) * dsp.env_exp(0.16, 0.08) * 0.5, 0.0),
                          (dsp.bell(note(F7), 0.6, 3.5, 1.5, 0.25) * 0.6, 0.14)), -22.0),
        # UI
        'click': (mix((dsp.wood_block(1300, 0.06) * 0.8, 0.0), (dsp.bell(note(F7), 0.15, 3.5, 1.0, 0.05) * 0.2, 0.0)), -24.0),
        'popupOpen': (mix((dsp.whoosh(0.3, 600, 5000, 2.0, R) * 0.45, 0.0), (foley.sparkle_dust(R, 8, 0.35), 0.1),
                          (dsp.bell(note(F6), 0.7, 3.5, 1.8, 0.3) * 0.6, 0.18)), -20.0),
        'popupClose': (mix((dsp.whoosh(0.3, 4000, 600, 2.0, R) * 0.45, 0.0), (dsp.bell(note(C6), 0.6, 3.5, 1.4, 0.25) * 0.45, 0.12)), -21.0),
    }


def level(x, target):
    st = foley.finish(x, R, space=0.16, size=1.1)            # glue + a little room, stereo
    st = dsp.trim_tail(st, -60) if st.ndim == 1 else st[:len(dsp.trim_tail(st.mean(1), -60))]
    m = st.mean(1)
    act = m[np.abs(m) > 0.003 * np.abs(m).max()]
    g = 10 ** ((target - 20 * np.log10(np.sqrt((act ** 2).mean()) + 1e-9)) / 20)
    st = st * g
    peak = np.abs(st).max()
    if peak > 0.94:
        st = np.tanh(st / peak * 1.2) / np.tanh(1.2) * 0.94
    f = int(0.003 * SR)
    st[:f] *= np.linspace(0, 1, f)[:, None]
    g2 = int(0.02 * SR)
    st[-g2:] *= np.linspace(1, 0, g2)[:, None]
    return st


def mp3(path, st):
    e = lameenc.Encoder()
    e.set_bit_rate(192)
    e.set_in_sample_rate(SR)
    e.set_channels(2)
    e.set_quality(2)
    with open(path, 'wb') as f:
        f.write(e.encode((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes()) + e.flush())


def main(only):
    os.makedirs(OUT, exist_ok=True)
    for key, (x, target) in build().items():
        if only and key not in only:
            continue
        st = level(np.asarray(x, float), target)
        mp3(os.path.join(OUT, f'SFX_{key}.mp3'), st)
        print(f'{key:16s} {len(st) / SR:5.2f}s')


if __name__ == '__main__':
    main(sys.argv[1:])
