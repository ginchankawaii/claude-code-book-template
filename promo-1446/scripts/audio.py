"""Synthesise the whole 30 s soundtrack with numpy (no recordings, no voices).

Every sound is generated here: surf, gull-like calls, wind, ground rumble,
rattles, tile impacts, radio static, an original three-pulse alert tone,
footsteps and the roar of water. It deliberately does not imitate the real
earthquake early-warning chime, the municipal disaster radio siren, any
broadcast or any person's voice. 27-30 s is digital silence.

  python3 scripts/audio.py   ->  out/soundtrack.wav (48 kHz, 16-bit stereo)
"""
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import layout as L  # noqa: E402

SR = 48000
DUR = 30.0
N = int(SR * DUR)
rng = np.random.default_rng(1446)
t = np.arange(N) / SR


def band(sig, lo, hi):
    f = np.fft.rfft(sig)
    fr = np.fft.rfftfreq(len(sig), 1 / SR)
    m = 1 / (1 + (lo / np.maximum(fr, 1e-6)) ** 6) / (1 + (fr / hi) ** 6)
    return np.fft.irfft(f * m, len(sig))


def noise(n=N):
    return rng.standard_normal(n)


def env(points):
    """Piecewise-linear envelope from (time, value) pairs."""
    ts, vs = zip(*points)
    return np.interp(t, ts, vs)


def place(dst, sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    n = min(len(sig), N - i)
    if n <= 0 or i < 0:
        return
    dst[0, i:i + n] += sig[:n] * gain * (1 - max(pan, 0))
    dst[1, i:i + n] += sig[:n] * gain * (1 + min(pan, 0))


mix = np.zeros((2, N))

# ---- cut 1 (0-4 s): surf, light wind, gull-like calls ---------------------
swell = 0.55 + 0.45 * np.sin(2 * np.pi * t / 4.6 - 1.2) ** 2
surf = band(noise(), 180, 2400) * swell * 0.16 + band(noise(), 60, 300) * 0.05
e1 = env([(0, 0), (0.4, 1), (3.8, 1), (4.05, 0), (30, 0)])
mix += np.stack([surf * e1, np.roll(surf, 900) * e1])


def gull_call(n_notes, base, seed):
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * (0.26 * n_notes + 0.3)))
    for k in range(n_notes):
        d = r.uniform(0.16, 0.24)
        tt = np.arange(int(SR * d)) / SR
        f = base * (1.18 - 0.38 * tt / d) * (1 + 0.03 * np.sin(2 * np.pi * 38 * tt))
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = np.sin(ph) + 0.55 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph) + 0.15 * r.standard_normal(len(tt))
        a = np.sin(np.pi * tt / d) ** 0.7
        i = int(SR * 0.26 * k)
        out[i:i + len(tt)] += s * a * (0.7 + 0.3 * r.random())
    return band(out, 900, 6000)


place(mix, gull_call(4, 1650, 1), 0.7, 0.05, pan=0.5)
place(mix, gull_call(3, 1500, 2), 2.0, 0.035, pan=-0.6)
place(mix, gull_call(5, 1750, 3), 2.9, 0.028, pan=0.2)

# ---- cut 2 (4-10 s): shaking ----------------------------------------------
b0, b1 = L.BLACKOUT2[0] / L.FPS, (L.BLACKOUT2[1] + 1) / L.FPS
I = env([(0, 0), (4.0, 0), (4.4, 0.12), (b0, 0.6), (b0 + 0.01, 0.3), (b1, 0.3), (b1 + 0.05, 1.0), (9.7, 1.0), (10.0, 0.75), (10.05, 0), (30, 0)])
rumble = band(noise(), 22, 95) * 0.9 + band(noise(), 95, 240) * 0.3
rumble *= I * (0.85 + 0.15 * np.sin(2 * np.pi * 2.7 * t))
mix += np.stack([rumble, np.roll(rumble, 400)]) * 0.5
# rattling: dense short clicks whose rate follows the intensity
clicks = np.zeros(N)
for tc in np.arange(4.3, 10.0, 0.004):
    if b0 < tc < b1:
        continue
    if rng.random() < 0.09 * float(np.interp(tc, t[::480], I[::480])) + 0.002:
        i = int(tc * SR)
        ln = int(SR * rng.uniform(0.004, 0.02))
        clicks[i:i + ln] += rng.standard_normal(ln) * np.exp(-np.arange(ln) / (ln / 4)) * rng.uniform(0.3, 1)
rattle = band(clicks, 700, 6500)
mix += np.stack([rattle, np.roll(rattle, 150)]) * 0.16
# creaking: slow frequency-modulated resonances
for k, (f0, pan) in enumerate(((310, -0.5), (470, 0.4), (640, 0.0))):
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.12 * np.sin(2 * np.pi * (1.3 + 0.4 * k) * t + k))) / SR
    cr = np.sign(np.sin(ph)) * np.abs(np.sin(ph)) ** 3 * I ** 2 * (np.sin(2 * np.pi * (2.1 + 0.6 * k) * t + k) > 0.3)
    cr = band(cr, 250, 2500) * 0.035
    mix[0] += cr * (1 - max(pan, 0))
    mix[1] += cr * (1 + min(pan, 0))
# roof tiles breaking on the road (after the blackout)
for i in range(9):
    t0 = (L.SHOTS[2][0] / L.FPS) + (b1 - L.SHOTS[2][0] / L.FPS) + 0.15 + ((i * 5) % 9) * 0.2 + 0.8
    if t0 > 9.9:
        continue
    ln = int(SR * 0.22)
    tt = np.arange(ln) / SR
    crack = band(rng.standard_normal(ln) * np.exp(-tt / 0.035), 1400, 9000) * 0.9
    crack += np.sin(2 * np.pi * 150 * tt) * np.exp(-tt / 0.03) * 0.6
    place(mix, crack, t0, 0.22, pan=-0.4 + 0.08 * (i % 3))

# ---- cut 3 (10-14 s): dark room, battery radio ----------------------------
e3 = env([(0, 0), (10.0, 0), (10.15, 1), (13.85, 1), (14.0, 0), (30, 0)])
static = band(noise(), 350, 3400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t + 1) ** 2)
crackle = band((rng.random(N) < 0.0006) * rng.standard_normal(N) * 6, 500, 4000)
radio = (static * 0.035 + crackle * 0.05)
# original alert tone: three soft pulses, repeated (not modelled on any real warning sound)
tone = np.zeros(N)
for rep in np.arange(10.35, 13.8, 1.25):
    for k in range(3):
        ln = int(SR * 0.13)
        tt = np.arange(ln) / SR
        s = (np.sin(2 * np.pi * 587 * tt) + 0.35 * np.sin(2 * np.pi * 1174 * tt)) * np.sin(np.pi * tt / 0.13) ** 0.5
        i = int((rep + k * 0.21) * SR)
        tone[i:i + ln] += s
radio += np.tanh(band(tone, 450, 2800) * 1.6) * 0.06
radio *= e3
mix += np.stack([radio * 0.8, radio])
room = band(noise(), 30, 120) * 0.035 * e3      # low after-rumble felt in the room
mix += np.stack([room, room])

# ---- cuts 4-6 (14-27 s): wind, footsteps, rising roar of water ------------
gust = 0.6 + 0.4 * np.sin(2 * np.pi * t / 3.7 + 0.5) * np.sin(2 * np.pi * t / 1.9)
ew = env([(0, 0), (13.9, 0), (14.3, 0.5), (18, 0.6), (22, 0.7), (26.9, 0.6), (27.0, 0), (30, 0)])
wind = band(noise(), 90, 700) * gust * ew * 0.2
mix += np.stack([wind, np.roll(wind, 2000)])
steps = np.zeros(N)
for p in range(9):
    rate = rng.uniform(1.7, 2.1)
    ph = rng.uniform(0, 1)
    for ts in np.arange(14.1 + ph / rate, 17.95, 1 / rate):
        ln = int(SR * 0.09)
        tt = np.arange(ln) / SR
        s = rng.standard_normal(ln) * np.exp(-tt / 0.018)
        i = int(ts * SR)
        steps[i:i + ln] += s * rng.uniform(0.4, 1.0)
steps = band(steps, 90, 1800) * env([(0, 0), (14.0, 0), (14.2, 1), (17.8, 1), (18.0, 0), (30, 0)])
mix += np.stack([steps, np.roll(steps, 300)]) * 0.16
er = env([(0, 0), (17.5, 0), (18.0, 0.04), (22.0, 0.22), (22.3, 0.5), (26.6, 1.0), (26.96, 1.0), (27.0, 0), (30, 0)])
roar = band(noise(), 35, 300) * 0.5 + band(noise(), 300, 2600) * 0.22 * er + band(noise(), 2600, 7000) * 0.07 * er ** 2
roar *= er * (0.9 + 0.1 * np.sin(2 * np.pi * t / 0.9))
mix += np.stack([roar, np.roll(roar, 1300)]) * 0.5
# drifting floats and crates knocking together (no voices)
for tk in (23.1, 23.9, 24.6, 25.2, 25.9, 26.3, 26.7):
    ln = int(SR * 0.16)
    tt = np.arange(ln) / SR
    f0 = rng.uniform(140, 260)
    s = np.sin(2 * np.pi * f0 * tt) * np.exp(-tt / 0.04) + 0.3 * rng.standard_normal(ln) * np.exp(-tt / 0.01)
    place(mix, band(s, 100, 2500), tk, 0.1, pan=rng.uniform(-0.5, 0.5))

# ---- master: silence from 27 s, gentle limiter, 16-bit --------------------
mix[:, int(27.0 * SR):] = 0.0
mix *= np.minimum(1.0, t / 0.25)
peak = np.abs(mix).max()
mix = np.tanh(mix / peak * 1.25) / np.tanh(1.25) * 0.89
os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
path = os.path.join(ROOT, 'out', 'soundtrack.wav')
with wave.open(path, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix.T * 32767).astype('<i2').tobytes())
print('wrote', path, 'peak', round(float(np.abs(mix).max()), 3), 'samples', N)
