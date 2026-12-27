# 用 numpy 合成的乐器和环境声；全部原创，不用任何采样
import numpy as np, wave
SR = 48000; rng = np.random.default_rng(7)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def tt(d): return np.arange(int(d * SR)) / SR
def shelf(x, lo=None, hi=None, w=.25):  # 频域带通，边缘按倍频程渐变
    n = len(x); m = 1
    while m < n: m *= 2
    F = np.fft.rfft(x, m, axis=0); f = np.fft.rfftfreq(m, 1 / SR) + 1e-6; g = np.ones_like(f)
    if lo: g *= 1 / (1 + (lo / f) ** (2 / w))
    if hi: g *= 1 / (1 + (f / hi) ** (2 / w))
    return np.fft.irfft(F * (g if x.ndim == 1 else g[:, None]), m, axis=0)[:n]
def noise(d, lo=None, hi=None, st=False): n = int(d * SR); return shelf(rng.standard_normal((n, 2) if st else n), lo, hi)
def fade(x, a=.005, b=.02):
    x = x.copy(); na, nb = max(1, int(a * SR)), max(1, int(b * SR)); e = np.ones(len(x)); e[:na] *= np.linspace(0, 1, na); e[-nb:] *= np.linspace(1, 0, nb); return x * (e if x.ndim == 1 else e[:, None])
def piano(m, d, v=.7):
    f0 = hz(m); L = min(6.5, d + 1.6); t = tt(L); y = np.zeros_like(t); B = 3.2e-4 * 2 ** ((m - 60) / 14)
    for k in range(1, 15):
        f = f0 * k * np.sqrt(1 + B * k * k)
        if f > 13000: break
        a = np.exp(-.42 * (k - 1) * (1.45 - .55 * v)) * (1 - .55 * (k % 7 == 0)); tau = (2.9 * 2 ** ((60 - m) / 22)) / (1 + .34 * (k - 1))
        y += a * (.72 * np.exp(-t / (tau * .38)) + .28 * np.exp(-t / tau)) * (np.sin(2 * np.pi * f * t + k) + .55 * np.sin(2 * np.pi * f * 1.0009 * t + 2 * k))
    h = noise(.05, 300, 2600) * np.exp(-tt(.05) / .011); y[:len(h)] += .16 * v * h
    rel = np.ones_like(t); i = int(d * SR); r = np.exp(-(t[i:] - d) / .32); rel[i:] = r[:len(rel) - i]; return fade(y * rel * v * .34, .002, .05)
def pluck(m, d=1.8, v=.7, bright=.5):  # 拨弦（琴、筝）
    f = hz(m); t = tt(d); y = np.zeros_like(t); p = .17
    for k in range(1, 26):
        fk = f * k * np.sqrt(1 + 9e-5 * k * k)
        if fk > 14000: break
        y += np.sin(np.pi * k * p) / k ** (1.25 - .5 * bright) * np.exp(-t * (1.5 + .16 * k * k ** .55 * (1.6 - bright)) * 2 ** ((m - 62) / 26)) * np.sin(2 * np.pi * fk * (t + .0016 * np.exp(-t / .03)) + .3 * k)
    return fade(y * v * .42, .0012, .06)
def marimba(m, d=.9, v=.7):
    f = hz(m); t = tt(d); q = 2 ** ((m - 60) / 20); return fade((np.sin(2 * np.pi * f * t) * np.exp(-t * 5.2 * q) + .32 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 17 * q) + .1 * np.sin(2 * np.pi * f * 9.6 * t) * np.exp(-t * 46)) * v * .5, .0015, .05)
def strings(m, d, v=.5, a=.5, r=.9, cut=2600):
    f = hz(m); t = tt(d + r); out = np.zeros((len(t), 2))
    for i, (c, pan) in enumerate([(-7, .15), (-2.5, .75), (3, .3), (8, .9), (0, .5)]):
        vib = 1 + .0032 * np.sin(2 * np.pi * (4.7 + .23 * i) * t + i * 1.7) * np.clip(t / 1.1, 0, 1); ph = 2 * np.pi * np.cumsum(f * 2 ** (c / 1200) * vib) / SR + i * 2.1; y = np.zeros_like(t)
        for k in range(1, 22):
            if f * k > 9000: break
            y += np.sin(k * ph + k * i) / k * np.exp(-(f * k / cut) ** 1.35)
        out[:, 0] += y * np.sqrt(1 - pan); out[:, 1] += y * np.sqrt(pan)
    e = np.clip(t / a, 0, 1) ** 1.4; e *= np.where(t > d, np.exp(-(t - d) / (r * .32)), 1); return fade(out * e[:, None] * v * .13, .01, .08)
def flute(m, d, v=.6, bend=0):
    f = hz(m); t = tt(d + .25); g = np.clip(t / .09, 0, 1); vib = np.clip((t - .28) / .5, 0, 1); fr = f * 2 ** ((bend * np.exp(-t / .05)) / 12) * (1 + .0056 * vib * np.sin(2 * np.pi * 5.1 * t)); ph = 2 * np.pi * np.cumsum(fr) / SR
    y = np.sin(ph) + .34 * np.sin(2 * ph + .4) + .13 * np.sin(3 * ph) + .05 * np.sin(4 * ph); br = shelf(rng.standard_normal(len(t)), f * .85, f * 2.6) * .22; e = g * (1 + .13 * vib * np.sin(2 * np.pi * 5.1 * t + .6)) * np.where(t > d, np.exp(-(t - d) / .07), 1); return fade((y + br) * e * v * .25, .01, .03)
def bass(m, d, v=.7): f = hz(m); t = tt(d + .12); y = np.sin(2 * np.pi * f * t) + .42 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3) + .16 * np.sin(6 * np.pi * f * t) * np.exp(-t * 6); return fade(y * np.exp(-t * .9) * np.where(t > d, np.exp(-(t - d) / .04), 1) * v * .42, .006, .03)
def taiko(v=.8, f=62): t = tt(1.3); return fade((np.sin(2 * np.pi * (f * t + 1.5 * (1 - np.exp(-t * 26)))) * np.exp(-t * 4.6) + .45 * noise(1.3, 60, 420) * np.exp(-t * 22)) * v, .001, .1)
def kick(v=.7): t = tt(.36); return fade(np.sin(2 * np.pi * (47 * t + 2.6 * (1 - np.exp(-t * 42)))) * np.exp(-t * 10) * v, .001, .04)
def clap(v=.4): t = tt(.24); return fade(noise(.24, 900, 5200) * (np.exp(-t * 30) + .7 * np.exp(-np.abs(t - .011) * 190)) * v * .5, .001, .03)
def shaker(v=.2): t = tt(.09); return fade(noise(.09, 5200, 13500) * np.exp(-np.abs(t - .014) * 58) * v, .003, .02)
def rim(v=.3): t = tt(.12); return fade((np.sin(2 * np.pi * 1720 * t) + .6 * np.sin(2 * np.pi * 2410 * t)) * np.exp(-t * 62) * v * .5, .0005, .02)
def bell(m, d=3, v=.4): f = hz(m); t = tt(d); return fade(sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, a, k in [(1, 1, 1.2), (2.01, .5, 1.9), (2.99, .28, 3), (4.21, .2, 4.6), (5.43, .11, 6.5)]) * v * .36, .0015, .1)
def swell(d, v=.3): t = tt(d); return fade(shelf(rng.standard_normal((len(t), 2)), 700, 7500) * ((t / d) ** 3)[:, None] * v, .05, .05)
# —— 环境声 ——
def waves(d, v=.2): t = tt(d); lfo = (.5 + .5 * np.sin(2 * np.pi * t / 6.8 - 1.2)) ** 2.2; a = noise(d, 90, 900, True) * (.35 + .65 * lfo)[:, None]; b = noise(d, 1600, 7000, True) * (lfo ** 2 * .5)[:, None]; return fade((a + b) * v, .5, .6)
def stream(d, v=.15): t = tt(d); return fade((noise(d, 300, 2600, True) * .8 + noise(d, 2600, 8000, True) * .35) * (1 + .15 * np.sin(2 * np.pi * .7 * t))[:, None] * v, .4, .5)
def wind(d, v=.12): t = tt(d); return fade(noise(d, 130, 620, True) * (.55 + .45 * np.sin(2 * np.pi * t / 5.3 + 1))[:, None] * v, .6, .6)
def bird(v=.1):
    out = np.zeros(int(.9 * SR)); base = rng.uniform(3100, 4600)
    for i in range(rng.integers(2, 5)):
        d = rng.uniform(.06, .13); t = tt(d); y = np.sin(2 * np.pi * np.cumsum(base * (1 + rng.uniform(-.12, .2) * t / d + .02 * np.sin(2 * np.pi * 32 * t))) / SR) * np.sin(np.pi * t / d) ** 1.3; s = int(i * rng.uniform(.13, .2) * SR); y = y[:len(out) - s]; out[s:s + len(y)] += y
    return out * v
def step(kind='stone', v=.2): t = tt(.16); lo, hi, k = {'stone': (500, 3400, 40), 'grass': (900, 5200, 26), 'snow': (700, 3800, 17), 'wood': (120, 1100, 34)}[kind]; y = noise(.16, lo, hi) * (np.exp(-t * k) + .55 * np.exp(-np.abs(t - .055) * 70)); return fade(y * v, .003, .03)
def boom(v=.6, far=.3): t = tt(2.4); y = np.sin(2 * np.pi * (44 * t + 1.9 * (1 - np.exp(-t * 20)))) * np.exp(-t * 3.4) + noise(2.4, 40, 380) * np.exp(-t * 4.2) * .9; c = noise(2.4, 1800, 9000) * (rng.random(len(t)) > .9986).astype(float); c = np.convolve(c, np.exp(-tt(.012) * 420), 'same') * np.clip((t - .35) * 3, 0, 1) * np.exp(-t * 1.6) * 3; return fade((y + c * (1 - far)) * v, .004, .3)
def crossing(d, v=.12):
    out = np.zeros(int((d + .6) * SR))
    for i in range(int(d / .42)):
        t = tt(.5); f = 705 if i % 2 else 745; y = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.76 * t) + .25 * np.sin(2 * np.pi * f * 5.4 * t)) * np.exp(-t * 8); s = int(i * .42 * SR); out[s:s + len(y)] += y
    return fade(out * v, .002, .1)
def train(d, v=.2):
    t = tt(d); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.4; y = noise(d, 50, 520, True) * e[:, None]
    for i in range(int(d / .62)):
        for o in (0, .11):
            s = int((i * .62 + o) * SR); k = noise(.12, 160, 1900) * np.exp(-tt(.12) * 38) * 1.3; k = k[:max(0, len(y) - s)]; y[s:s + len(k)] += (k * e[min(s, len(e) - 1)])[:, None]
    return fade(y * v, .2, .3)
def engine(d, v=.12, f0=70, f1=110): t = tt(d); f = np.linspace(f0, f1, len(t)); ph = 2 * np.pi * np.cumsum(f) / SR; y = sum(np.sin(k * ph + k) / k ** .8 for k in range(1, 9)) + .5 * noise(d, 80, 800); return fade(y * v * .5, .2, .3)
def screech(d, v=.08): t = tt(d); return fade((np.sin(2 * np.pi * np.cumsum(980 + 90 * np.sin(2 * np.pi * 7 * t) + 60 * np.cumsum(rng.standard_normal(len(t))) / 400) / SR) * .5 + noise(d, 900, 2600)) * np.sin(np.pi * t / d) ** .7 * v, .05, .15)
class Mix:
    def __init__(s, d): s.n = int(d * SR); s.dry = np.zeros((s.n, 2)); s.wet = np.zeros((s.n, 2))
    def add(s, y, at, pan=.5, send=.25, g=1.):
        i = int(at * SR)
        if i < 0: y = y[-i:]; i = 0
        y = y[:max(0, s.n - i)]
        if not len(y): return
        if y.ndim == 1: y = np.stack([y * np.sqrt(1 - pan), y * np.sqrt(pan)], 1) * 1.414
        s.dry[i:i + len(y)] += y * g; s.wet[i:i + len(y)] += y * g * send
    def out(s, path, room=2.6, peak=.89, tail=2.5, duck=None):
        t = tt(room); ir = rng.standard_normal((len(t), 2)) * np.exp(-t * 6.9 / room)[:, None]; ir = shelf(ir, 180, 6200); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); m = 1
        while m < s.n + len(ir): m *= 2
        w = np.fft.irfft(np.fft.rfft(s.wet, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)[:s.n]; y = shelf(s.dry + w * .9, 28, None)
        env = np.sqrt(np.convolve((y ** 2).mean(1), np.ones(4800) / 4800, 'same')) + 1e-5; th = np.percentile(env, 82); y *= np.minimum(1, (th / env) ** .45)[:, None]  # 轻压一下动态
        y /= np.percentile(np.abs(y), 99.9) * 1.25; y = np.tanh(y * 1.02) * peak; n = int(tail * SR); y[-n:] *= (np.linspace(1, 0, n) ** 1.6)[:, None]; y[:480] *= np.linspace(0, 1, 480)[:, None]
        with wave.open(path, 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
        return dict(rms=float(20 * np.log10(np.sqrt((y ** 2).mean()))), peak=float(np.abs(y).max()), sec=len(y) / SR)
