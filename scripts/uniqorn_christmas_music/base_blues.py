"""UNIQristmas: the client's blues-rock base track (2026-12-02, a screen recording that stops dead)
-> a seamless loop. The loop was found with loopfind2.py (t0 searched up to 60 s) and is 160 beats
(40 bars at ~112 BPM): 3.146 s .. +85.798 s, cut and crossfaded by render_loop.py.

    python render_loop.py src.wav loop.npy 3.146 85.798
    python base_blues.py loop.npy out.wav      # then: afconvert -f flac -d flac out.wav BG_Base.flac
"""
import numpy as np, wave, sys
a = np.load(sys.argv[1])
m = a.mean(1); x = m[np.abs(m) > 0.003]
g = 10 ** ((-16.0 - 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)) / 20); a = a * g
t = 10 ** (-1.5 / 20); s = np.sign(a); v = np.abs(a)
a = np.where(v > t, s * (t + (1 - t) * np.tanh((v - t) / (1 - t))), a) * 0.97
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print('len', round(len(a) / 44100, 3), 's  peak', round(float(np.abs(a).max()), 3))
