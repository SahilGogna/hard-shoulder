"""Every engine, impact, voice and machine noise in the game.   blender -b -P fx.py -- <out> <part> [part...]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *

BANK = {}


# How much of each sound may live below 200 Hz.  Laptop speakers throw that part away, so the rest has to carry the hit.
LOW = dict(punch=.46, kick=.52, bat=.30, thud=.62, body=.55, land=.55, ko=.60, crash=.42, whip=.42, no=.60, start=.42, barrel=.45, go_=.5, ribs=.55, truck=.5, fit=.3)
LOW.update({'eng0_%d' % i: v for i, v in enumerate((.46, .38, .30, .24))}, **{'eng1_%d' % i: v for i, v in enumerate((.46, .36, .28, .22))}, **{'eng2_%d' % i: v for i, v in enumerate((.58, .50, .42, .34))},
           **{'eng3_%d' % i: v for i, v in enumerate((.36, .22, .12, .07))}, **{'eng4_%d' % i: v for i, v in enumerate((.40, .26, .15, .09))})


def balance(x, share, loop):
    n = x.shape[-1]
    P = np.abs(np.fft.rfft(np.atleast_2d(x))) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    lo, hi = P[:, (f > 15) & (f < 200)].sum(), P[:, f >= 200].sum()
    g = 10 * np.log10(share / (1 - share) * hi / (lo + 1e-12))
    if g > -.5:
        return x
    pts = [(8, g), (150, g), (290, g * .28), (420, 0)]
    for _ in range(3):                       # the shoulder of the shelf leaks a little, so close in on it
        y = ceq(x, pts) if loop else eq(x, pts)
        P = np.abs(np.fft.rfft(np.atleast_2d(y))) ** 2
        s = P[:, (f > 15) & (f < 200)].sum() / P.sum()
        g += 10 * np.log10(share / (1 - share) * (1 - s) / s)
        g = min(g, 0)
        pts = [(8, g), (150, g), (290, g * .28), (420, 0)]
    return y


def out(name, x, peak=.95, loop=False):
    """Everything leaves here at the same loudness: loops by average level, hits by their loudest 60 ms."""
    x = np.asarray(x, float)
    if loop:
        x = x - x.mean(-1, keepdims=True)
    if name in LOW:
        x = balance(x, LOW[name], loop)
    if loop:
        x = x / x.std() * .22
        x = np.tanh(x / .9) * .9
        x = x - x.mean(-1, keepdims=True)
    else:
        h = hp(x, 130) if x.ndim == 1 else x
        x = x / (follow(h, .06).max() + 1e-9) * .30
        x = fades(limit(x, .95), .0006, .012)
    BANK.setdefault(name, []).append((x, loop))


# ================================================================================================ engines
def cconv(x, ir):
    """Circular convolution: the tail comes round to the front, so the loop has no seam."""
    n = len(x)
    k = np.zeros(n)
    for i in range(0, len(ir), n):
        s = ir[i:i + n]
        k[:len(s)] += s
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(k), n)


def ceq(x, pts):
    n = len(x)
    return np.fft.irfft(np.fft.rfft(x) * db(curve(pts, n // 2 + 1)), n)


def pipe_ir(length, refl=.62, open_=5200, body=(), sec=.09):
    """Exhaust pipe: every bounce comes back upside down and duller."""
    n = n_(sec)
    y = np.zeros(n)
    y[0] = 1
    T = 2 * length / 480.
    for k in range(1, 40):
        p = k * T * SR
        if p + 60 > n:
            break
        w = 1.5 + k * 1.6
        i = np.arange(int(p - 4 * w), int(p + 4 * w) + 1)
        g = np.exp(-.5 * ((i - p) / w) ** 2)
        ok = (i >= 0) & (i < n)
        y[i[ok]] += (-refl) ** k * g[ok] / g.sum()
    for f, t60, a in body:
        y += a * decay(n, t60) * np.sin(TAU * f * tt(n))
    return y


ENG = {   # firing points across two turns of the crank, per-cylinder strength, pipe metres, red line, character
    0: dict(fire=[0.], amp=[1.], pipe=1.05, red=8600, drive=2.0, body=[(118, .05, .05), (610, .012, .03)], tone=[(40, -14), (75, 0), (160, 3), (420, 1), (900, 2), (2200, 1), (4500, -8), (12000, -26)], pulse=.0026, hiss=.42, tick=.022),
    1: dict(fire=[0., .375], amp=[1., .93], pipe=.86, red=9800, drive=2.6, body=[(140, .04, .05), (820, .010, .04)], tone=[(40, -12), (80, 1), (200, 3), (520, 2), (1200, 3), (2600, 2), (5200, -6), (13000, -24)], pulse=.0020, hiss=.42, tick=.05),
    2: dict(fire=[0., .4375], amp=[1., .86], pipe=1.30, red=6000, drive=2.8, body=[(82, .08, .09), (240, .03, .04)], tone=[(30, -8), (55, 4), (120, 4), (300, 3), (700, 4), (1500, 1), (3600, -10), (12000, -30)], pulse=.0036, hiss=.40, tick=.016),
    3: dict(fire=[0., .25, .5, .75], amp=[1., .93, .97, .90], pipe=.62, red=14200, drive=2.4, body=[(260, .02, .04), (1450, .008, .05)], tone=[(50, -16), (110, -2), (300, 2), (700, 1), (1500, 4), (3200, 4), (6200, -2), (14000, -20)], pulse=.0012, hiss=.34, tick=.03),
    4: dict(fire=[0., .125, .5, .625], amp=[1., .88, .95, .84], pipe=.70, red=14600, drive=3.0, body=[(190, .03, .06), (980, .010, .05)], tone=[(45, -12), (95, 1), (260, 3), (600, 2), (1300, 4), (2800, 4), (5600, 0), (14000, -18)], pulse=.0014, hiss=.38, tick=.03),
}


def pulses(E, phase, r, spread=.10):
    """Exhaust pressure for a crank phase track (turns/2).  Amplitudes wander from firing to firing."""
    n = len(phase)
    y = np.zeros(n)
    hiss = np.zeros(n)
    k0, k1 = int(np.floor(phase[0])) - 1, int(np.ceil(phase[-1])) + 1
    ev = np.array([(k + f) for k in range(k0, k1) for f in E['fire']])
    am = np.array([a * (1 + spread * r.randn()) for k in range(k0, k1) for a in E['amp']])
    ok = (ev >= phase[0]) & (ev < phase[-1])
    p = np.interp(ev[ok], phase, np.arange(n))
    i = p.astype(int)
    f = p - i
    np.add.at(y, np.minimum(i, n - 1), am[ok] * (1 - f))
    np.add.at(y, np.minimum(i + 1, n - 1), am[ok] * f)
    return y


def engine_loop(tone, frac, seed, sec=1.15):
    E = ENG[tone]
    rpm = E['red'] * frac
    cyc = 120. / rpm
    m = max(int(round(sec / cyc)), 6)
    n = int(round(m * cyc * SR))
    r = rng(seed)
    y = np.zeros(n)
    for k in range(m):
        for f, a in zip(E['fire'], E['amp']):
            p = ((k + f) / m * n + r.randn() * .0035 * cyc * SR) % n
            i = int(p)
            u = p - i
            g = a * (1 + r.randn() * (.13 if frac < .3 else .07))
            y[i % n] += g * (1 - u)
            y[(i + 1) % n] += g * u
    ns = n_(.03)
    t = tt(ns)
    w = E['pulse'] * (1.25 - .45 * frac)
    shape = (t / w) * np.exp(1 - t / w) - .42 * np.exp(-((t - w * 4.2) / (w * 2.0)) ** 2)
    press = cconv(y, shape)
    turb = loop_noise(n, seed + 3, ((40, -20), (300, -4), (1200, 0), (4000, -2), (9000, -10), (20000, -26)))
    gate = np.maximum(cconv(y, np.exp(-t / (w * 2.6)) * (t > .0003)), 0)
    gate /= gate.max()
    x = press / np.abs(press).max() + turb * gate * E['hiss'] * (.30 + .5 * frac)
    x = cconv(x, pipe_ir(E['pipe'], .60 - .12 * frac, body=E['body']))
    x /= np.abs(x).max()
    k = 3                                # periodic, so the FFT oversampler wraps correctly too
    X = np.fft.rfft(x)
    up = np.fft.irfft(np.concatenate([X, np.zeros(n * k // 2 + 1 - len(X))]), n * k) * k
    up = np.tanh(up * E['drive'] * (.8 + .7 * frac) + .22) - np.tanh(.22)
    x = np.fft.irfft(np.fft.rfft(up)[:n // 2 + 1], n) / k
    x = ceq(x, E['tone'])
    x /= x.std()
    # the machine around the exhaust: cams, chain, intake
    tk = np.zeros(n)
    q = m * 4
    for j in range(q):
        tk[int((j + .3 * r.random_sample()) / q * n) % n] += r.uniform(.5, 1)
    tick = cconv(tk, decay(n_(.012), .008) * noise(n_(.012), seed + 9))
    x += ceq(tick / (tick.std() + 1e-9), [(1200, -30), (3000, 0), (7000, 0), (14000, -20)]) * E['tick'] * (1.4 - frac)
    th = np.arange(n) / n * TAU * m
    whine = sum(a * np.sin(th * h + np.sin(th * 2) * .5) for h, a in ((23, 1), (46, .5), (31, .6)))
    x += whine * (.012 if tone < 3 else .030) * (.3 + frac)
    if tone == 4:                         # something is spinning in there that is not on the parts list
        x += sum(a * np.sin(th * h + .8 * np.sin(th * 3)) for h, a in ((61, 1), (62, .7), (122, .35))) * .055 * (.3 + frac)
    return x


def do_engines():
    for tone in ENG:
        for b, fr in enumerate((.20, .42, .68, .96)):
            out('eng%d_%d' % (tone, b), engine_loop(tone, fr, 100 * tone + b * 7 + 1, 1.35 if b < 2 else 1.05), .8, True)


def rev(tone, pts, dur, seed, g=1.):
    """An engine actually changing speed: rpm fraction over time."""
    E = ENG[tone]
    n = n_(dur)
    fr = path(n, pts)
    ph = np.cumsum(fr * E['red'] / 120.) / SR
    r = rng(seed)
    y = pulses(E, ph, r, .12)
    t = tt(n_(.03))
    w = E['pulse']
    x = conv(y, (t / w) * np.exp(1 - t / w) - .42 * np.exp(-((t - w * 4.2) / (w * 2.)) ** 2))[:n]
    gate = np.maximum(conv(y, np.exp(-t / (w * 2.6)))[:n], 0)
    x = x / np.abs(x).max() + noise(n, seed + 1, -3) * gate / gate.max() * E['hiss'] * .4
    x = conv(x, pipe_ir(E['pipe'], .58, body=E['body']))[:n]
    x = sat(x / np.abs(x).max(), E['drive'] * 1.2, .2)
    return eq(x, E['tone']) * g


# ================================================================================================ rolling and rushing
def do_loops():
    n = n_(4.)
    a = loop_noise(n, 11, ((20, -10), (60, 2), (140, 4), (400, 0), (1000, -7), (3000, -18), (12000, -38)))
    m = 1 + .34 * smooth_rand(n, 5, 12, True) + .16 * smooth_rand(n, 17, 13, True)
    out('wind_lo', a * m, .8, True)
    a = loop_noise(n, 14, ((100, -34), (500, -10), (1300, 0), (3200, 1), (6000, -5), (14000, -18)))
    m = 1 + .30 * smooth_rand(n, 7, 15, True) + .22 * smooth_rand(n, 26, 16, True)
    out('wind_hi', a * m, .8, True)
    # tyre squeal: a few narrow, nervous bands
    n = n_(1.7)
    y = np.zeros(n)
    for i, (f, bw, g) in enumerate(((760, 34, 1.), (1180, 50, .8), (1520, 46, .55), (2290, 90, .35), (3050, 130, .18))):
        c = np.abs(np.fft.rfftfreq(n, 1 / SR) - f)
        X = np.exp(-(c / bw) ** 2) * np.exp(1j * rng(40 + i).uniform(0, TAU, len(c)))
        z = np.fft.irfft(X, n)
        y += z / z.std() * g
    y += loop_noise(n, 47, ((200, -20), (700, -6), (1600, 0), (4000, -8), (12000, -26))) * .55
    out('skid', np.tanh(y * .55) * (1 + .22 * smooth_rand(n, 22, 48, True)), .75, True)
    # loose ground: thousands of little stones
    n = n_(2.2)
    r = rng(51)
    y = np.zeros(n)
    for i in range(2600):
        k = n_(r.uniform(.001, .007))
        p = r.randint(0, n)
        z = r.randn(k) * np.exp(-np.arange(k) / k * 5) * r.uniform(.1, 1) ** 3
        idx = (p + np.arange(k)) % n
        y[idx] += z
    y = ceq(y, [(60, -20), (300, -3), (1500, 2), (5000, 0), (12000, -12)])
    y = y / y.std() + loop_noise(n, 52, ((30, -6), (90, 3), (220, 0), (700, -9), (3000, -22), (12000, -40))) * .9
    out('gravel', y, .85, True)
    # the ribbed shoulder: a hard buzz of the tyre falling into every groove
    n = n_(1.)
    m = 46
    y = np.zeros(n)
    for i in range(m):
        y[int((i + .5 + r.uniform(-.03, .03)) / m * n) % n] += r.uniform(.8, 1)
    ir = modes(n_(.05), [74, 131, 236, 410], [.05, .035, .02, .012], [1, .8, .5, .4], 3) + noise(n_(.05), 5) * decay(n_(.05), .006) * .25
    out('ribs', np.tanh(cconv(y, ir) * 1.3), .85, True)
    # metal on tarmac
    n = n_(1.6)
    y = loop_noise(n, 61, ((100, -20), (400, -4), (1100, 0), (2600, 3), (5200, 1), (9000, -5), (16000, -18)))
    for f, bw, g in ((1330, 26, .7), (2070, 40, .7), (3480, 60, .6), (4730, 80, .4)):
        c = np.abs(np.fft.rfftfreq(n, 1 / SR) - f)
        z = np.fft.irfft(np.exp(-(c / bw) ** 2) * np.exp(1j * rng(int(f)).uniform(0, TAU, len(c))), n)
        y += z / z.std() * g
    grain = np.abs(loop_noise(n, 62, ((10, 0), (45, 0), (120, -14), (400, -50)))) ** 1.5
    out('slide', np.tanh(y * (.25 + grain) * .7), .85, True)
    # nerve: a blowtorch with a heartbeat
    n = n_(2.)
    t = np.arange(n) / n
    y = loop_noise(n, 71, ((40, -4), (110, 4), (300, 2), (900, 0), (2500, -4), (7000, -12), (15000, -26))) * (1 + .35 * np.sin(TAU * 58 * t) + .2 * smooth_rand(n, 30, 72, True))
    y += np.tanh(3 * sum(np.sin(TAU * f * t + i) / (i + 1) for i, f in enumerate((110, 164, 220, 330)))) * .55 * (1 + .4 * np.sin(TAU * 58 * t))
    out('nerve', np.tanh(y * .6), .85, True)
    # patrol wail
    n = n_(3.4)
    t = np.arange(n) / n
    f = 640 * (1430 / 640) ** (.5 - .5 * np.cos(TAU * t ** .82))
    ph = np.cumsum(f) / SR
    ph *= np.round(ph[-1]) / ph[-1]
    y = sum(np.sin(TAU * ph * k) * g for k, g in ((1, 1), (2, .34), (3, .52), (4, .16), (5, .24), (6, .1), (7, .1)))
    out('siren', ceq(np.tanh(y * 1.5), [(200, -20), (700, -2), (1500, 3), (3000, 1), (6000, -10), (12000, -30)]), .7, True)
    # rain
    n = n_(3.)
    r = rng(81)
    y = loop_noise(n, 82, ((100, -26), (600, -9), (2000, -2), (6000, 0), (12000, -3), (18000, -12))) * .35
    for i in range(1500):
        k = n_(r.uniform(.0008, .004))
        idx = (r.randint(0, n) + np.arange(k)) % n
        y[idx] += np.sin(TAU * r.uniform(1500, 7000) * np.arange(k) / SR) * np.exp(-np.arange(k) / k * 4) * r.uniform(.2, 1) ** 2 * 1.5
    out('rain', y, .7, True)
    # what other traffic sounds like from outside
    n = n_(3.)
    y = loop_noise(n, 91, ((30, -8), (80, 0), (250, 1), (800, 2), (1500, -2), (4000, -14), (12000, -34))) * (1 + .15 * smooth_rand(n, 6, 92, True))
    t = np.arange(n) / n
    y += sum(np.sin(TAU * round(3 * f) * t + i) * g for i, (f, g) in enumerate(((62, .5), (93, .35), (124, .3), (186, .15)))) * .5
    out('car', y, .8, True)
    n = n_(2.4)
    m = 6 * 24
    y = np.zeros(n)
    for i in range(m):
        y[int((i + r.uniform(-.04, .04)) / m * n) % n] += r.uniform(.6, 1) * (1.25 if i % 6 == 0 else 1)
    ir = modes(n_(.12), [52, 88, 143, 310, 760, 1400], [.12, .09, .05, .03, .015, .01], [1, 1, .7, .4, .25, .2], 4)
    y = cconv(y, ir)
    y = y / y.std() + loop_noise(n, 93, ((30, -4), (90, 2), (300, 0), (900, -2), (2500, -12), (12000, -34))) * .7
    out('truck', np.tanh(y * .5), .85, True)


def do_crowd():
    n = n_(5.)
    y = np.zeros((2, n))
    r = rng(7)
    for i in range(90):
        d = r.uniform(.5, 1.8)
        fem = r.random_sample() < .45
        f = r.uniform(190, 330) * (1.45 if fem else 1)
        v = voice(d, [(0, f * .8), (d * .3, f * r.uniform(1., 1.25)), (d, f * .75)], [(0, 'o'), (d * .25, r.choice(['a', 'ae', 'e'])), (d, 'a')], 300 + i, fem, .30, .25, tilt=-7)
        v *= adsr(len(v), .08, .3, .8, .25)
        v = lp(v, r.uniform(1800, 5000)) * r.uniform(.2, 1)
        s = pan(v, r.uniform(-1, 1))
        idx = (r.randint(0, n) + np.arange(len(v))) % n
        y[:, idx] += s
    for i in range(260):          # clapping, and somebody with a cowbell
        k = n_(.03)
        idx = (r.randint(0, n) + np.arange(k)) % n
        y[:, idx] += pan(noise(k, i) * decay(k, .02) * r.uniform(.1, .5), r.uniform(-1, 1))
    ir = room(.7, 9)
    w = np.stack([cconv(c, i) for c, i in zip(y, ir)])
    y = y / y.std() + w / w.std() * .8
    out('crowd', np.tanh(y * .4), .8, True)


# ================================================================================================ voices
VOW = dict(a=(740, 1130, 2480, 3450, 4400), ae=(690, 1690, 2450, 3500, 4500), e=(530, 1840, 2480, 3500, 4500), i=(290, 2250, 2950, 3600, 4600), o=(540, 860, 2420, 3300, 4300), u=(330, 870, 2260, 3200, 4200), uh=(640, 1200, 2400, 3400, 4300), er=(480, 1330, 1720, 3300, 4300), m=(260, 1100, 2150, 3200, 4200))


def voice(dur, f0, vowels, seed, fem=False, breath=.2, rough=.3, tilt=-9., push=1.):
    """A throat: harmonics of a wobbling pitch, shaped by moving formants."""
    n = n_(dur)
    f = path(n, f0) * (1 + .012 * smooth_rand(n, 9, seed) + .010 * smooth_rand(n, 45, seed + 1) + .006 * smooth_rand(n, 160, seed + 2))
    ph = TAU * np.cumsum(f) / SR
    hop = 96
    c = np.arange(0, n + hop, hop)
    fc = np.interp(c, np.arange(n), f)
    k_f = 1.16 if fem else 1.
    tv = [v[0] for v in vowels]
    F = np.stack([np.interp(c / SR, tv, [VOW[v[1]][j] * k_f for v in vowels]) for j in range(5)])
    B = np.array([90, 110, 160, 220, 300])[:, None] * (1.25 if fem else 1.)
    A = np.array([1., .72, .42, .26, .16])[:, None]

    def env(fr):
        return (A * (B * F) ** 1. / np.sqrt((F ** 2 - fr ** 2) ** 2 + (B * fr) ** 2 + 1)).sum(0) + .004

    y = np.zeros(n)
    x = np.arange(n)
    r = rng(seed)
    K = int(min(10500 / f.min(), 90))
    for k in range(1, K + 1):
        fr = fc * k
        g = env(fr) * k ** (tilt / 6.02) * np.clip((11000 - fr) / 2500, 0, 1)
        if g.max() < 1e-5:
            continue
        y += np.interp(x, c, g) * np.sin(ph * k + r.uniform(0, 6.28) * .4)
    y /= y.std() + 1e-9
    # grit: the voice breaking up at half its own pitch
    rr = rough * (1 + .5 * smooth_rand(n, 12, seed + 5))
    y *= 1 + rr * np.sin(ph * .5 + .6 * smooth_rand(n, 30, seed + 6)) + rr * .5 * smooth_rand(n, 85, seed + 7)
    vm = [np.mean([VOW[v[1]][j] for v in vowels]) * k_f for j in range(4)]
    air = noise(n, seed + 8)
    air = sum(bp(air, q, 5.) * a for q, a in zip(vm, (1., .9, .8, .7))) + hp(air, 3500) * .12
    y += air / air.std() * breath * (1 + .6 * np.sin(ph))
    return sat(y * .33 * push, 1.3, .1, 2)


def do_voices():
    ir = room(.35, 21, pre=.004)
    def fin(v, wet=.10):
        w = conv(v, ir.mean(0))[:len(v) + 6000]
        y = np.zeros(len(v) + 6000)
        y[:len(v)] = v
        return eq(y / (np.abs(y).max() + 1e-9) + w / (np.abs(w).max() + 1e-9) * wet, [(60, -24), (130, -2), (400, 0), (2500, 3), (6000, 0), (14000, -14)])
    G = [('uh', 'm', .26, 175, 96), ('o', 'u', .30, 190, 88), ('ae', 'uh', .24, 210, 120), ('er', 'uh', .34, 150, 92), ('a', 'uh', .30, 230, 110)]
    for i, (a, b, d, f1, f2) in enumerate(G):
        v = voice(d, [(0, f1 * .8), (.04, f1), (d, f2)], [(0, a), (d * .4, a), (d, b)], 500 + i * 13, False, .42, .55, -8, 1.3)
        n = len(v)
        e = np.minimum(1, tt(n) / .006) * np.exp(-tt(n) / d * 2.6)
        burst = eq(noise(n, 700 + i), [(200, -20), (900, 0), (2500, -4), (8000, -14)]) * decay(n, .05) * .35
        out('grunt', fin(v * e + burst))
    G = [('uh', 'm', .22, 330, 210), ('a', 'uh', .26, 400, 240), ('e', 'uh', .24, 380, 260), ('o', 'u', .28, 350, 190)]
    for i, (a, b, d, f1, f2) in enumerate(G):
        v = voice(d, [(0, f1 * .85), (.04, f1), (d, f2)], [(0, a), (d * .4, a), (d, b)], 540 + i * 13, True, .40, .35, -8, 1.2)
        n = len(v)
        out('grunt_f', fin(v * np.minimum(1, tt(n) / .006) * np.exp(-tt(n) / d * 2.4)))
    Y = [(1.25, [(0, 240), (.10, 400), (.35, 455), (.8, 380), (1.25, 210)], [(0, 'uh'), (.12, 'a'), (.8, 'a'), (1.25, 'o')], .55),
         (1.05, [(0, 200), (.12, 330), (.5, 350), (1.05, 170)], [(0, 'm'), (.08, 'o'), (.6, 'o'), (1.05, 'u')], .45),
         (1.45, [(0, 260), (.08, 430), (.22, 360), (.36, 470), (.50, 370), (.64, 450), (.80, 340), (1.45, 200)], [(0, 'u'), (.10, 'o'), (.4, 'a'), (1.45, 'o')], .40),
         (.95, [(0, 300), (.06, 500), (.45, 430), (.95, 220)], [(0, 'ae'), (.3, 'a'), (.95, 'er')], .75)]
    for i, (d, f0, vw, ro) in enumerate(Y):
        v = voice(d, f0, vw, 600 + i * 17, False, .26, ro, -6.5, 1.6)
        out('yell', fin(v * adsr(len(v), .02, .4, .82, d * .45), .16))
    Y = [(1.2, [(0, 420), (.08, 760), (.4, 820), (1.2, 380)], [(0, 'uh'), (.1, 'a'), (.7, 'ae'), (1.2, 'uh')], .35),
         (1.0, [(0, 380), (.1, 640), (.45, 600), (1., 300)], [(0, 'm'), (.08, 'o'), (.5, 'o'), (1., 'u')], .30),
         (1.35, [(0, 450), (.1, 800), (.28, 640), (.45, 860), (.65, 620), (1.35, 340)], [(0, 'u'), (.1, 'o'), (.4, 'a'), (1.35, 'o')], .28)]
    for i, (d, f0, vw, ro) in enumerate(Y):
        v = voice(d, f0, vw, 660 + i * 17, True, .24, ro, -7, 1.4)
        out('yell_f', fin(v * adsr(len(v), .02, .4, .82, d * .45), .16))


# ================================================================================================ impacts
def thump(n, f0, f1, t60, seed=1, click=.5):
    f = f1 + (f0 - f1) * np.exp(-tt(n) / .018)
    y = chirp(n, f) * decay(n, t60) * np.minimum(1, tt(n) / .0008)
    return y + lp(noise(n, seed), 2600) * decay(n, .012) * click


def smack(n, seed, lo=900, hi=4200, t60=.03):
    return eq(noise(n, seed), [(lo * .4, -26), (lo, 0), (hi, 0), (hi * 2.2, -20)]) * decay(n, t60) * np.minimum(1, tt(n) / .0006)


def metal_bank(n, r, lo, hi, count, t60, seed):
    f = np.exp(r.uniform(np.log(lo), np.log(hi), count))
    return modes(n, f, t60 * r.uniform(.35, 1.2, count) * (lo * 3 / f) ** .35, r.uniform(.2, 1, count) * (lo / f) ** .25, seed)


def scatter_hits(n, r, count, fn, spread, p=1.6):
    y = np.zeros(n)
    for i in range(count):
        at = int(r.random_sample() ** p * spread * SR)
        z = fn(i)
        add(y, z, at, r.uniform(.15, 1) * (1 - .75 * at / (spread * SR)))
    return y


def wet(x, sec=.5, g=.14, seed=31, bright=5000):
    ir = room(sec, seed, bright).mean(0)
    w = conv(x, ir)
    y = np.zeros(len(w))
    y[:len(x)] = x / (np.abs(x).max() + 1e-9)
    return y + w / (np.abs(w).max() + 1e-9) * g


def do_hits():
    r = rng(3)
    for i in range(4):
        n = n_(.32)
        y = thump(n, 190 - i * 9, 62 + i * 4, .15, 10 + i, .5) * 1.1 + smack(n, 20 + i, 1100, 3600, .028) * .85 + smack(n, 24 + i, 350, 900, .07) * .5
        out('punch', wet(sat(y, 1.7, .1), .28, .10, 30 + i))
    for i in range(3):
        n = n_(.42)
        y = thump(n, 150 - i * 8, 50 + i * 3, .22, 40 + i, .4) * 1.3 + smack(n, 44 + i, 500, 1900, .05) * .7
        y += metal_bank(n, r, 380, 2600, 9, .13, 48 + i) * .10
        out('kick', wet(sat(y, 1.8, .1), .3, .10, 50 + i))
    for i in range(3):
        n = n_(.40)
        k = 1 + i * .06
        y = modes(n, np.array([410, 930, 1610, 2480, 3550]) * k, np.array([.13, .09, .06, .045, .03]), [1, .8, .55, .4, .25], 60 + i, .0004)
        y += thump(n, 200, 70, .13, 63 + i, .8) * .9 + smack(n, 66 + i, 1800, 6000, .012) * .8
        out('bat', wet(sat(y, 1.5, .1), .3, .12, 70 + i))
    for i in range(3):
        n = n_(.75)
        y = metal_bank(n, r, 820, 7800, 22, .55, 72 + i) * .33 + thump(n, 210, 74, .12, 75 + i, .9) + smack(n, 78 + i, 2500, 9000, .010)
        out('metal', wet(sat(y, 1.5, .08), .4, .12, 80 + i))
    for i in range(3):
        n = n_(.62)
        y = scatter_hits(n, r, 26, lambda j: metal_bank(n_(.16), r, 1900, 9000, 6, .11, 100 + j) * .5, .30, 1.3)
        y += thump(n, 180, 66, .12, 85 + i, .7) * .9 + smack(n, 88 + i, 1500, 5500, .02) * .7
        out('chain', wet(sat(y, 1.4, .05), .35, .10, 90 + i))
    for i in range(2):           # a road sign, applied flat
        n = n_(1.9)
        q = [(a * a + 1.9 * b * b) for a in range(1, 8) for b in range(1, 7)]
        f = np.array(sorted(q)[:34]) * (47 + i * 5) * (1 + .01 * r.randn(34))
        w = modes(n, f, 1.7 * (200 / np.maximum(f, 200)) ** .55, (300 / (f + 300)) ** .6 * r.uniform(.5, 1, 34), 95 + i)
        w = warp(w, 1 + .012 * np.sin(TAU * 6.5 * tt(n)) * decay(n, 1.5))
        y = w / np.abs(w).max() + thump(n, 200, 70, .12, 97 + i, .7) * .55
        out('gong', wet(sat(y, 1.3, .05), .6, .12, 99))
    for i in range(4):
        d = .24 + .03 * i
        n = n_(d)
        u = tt(n) / d
        y = sweep(noise(n, 110 + i, -1), 500 + (1500 + 250 * i) * np.sin(np.pi * np.minimum(u * 1.15, 1)) ** 2, .5)
        y = hp(y, 220) * np.sin(np.pi * u) ** 1.7
        out('whoosh', y, .8)
    n = n_(.55)
    u = tt(n)
    y = hp(sweep(noise(n, 120, -1), path(n, [(0, 600), (.12, 3600), (.30, 700)]), .6), 300) * path(n, [(0, 0), (.10, 1), (.26, 0), (.55, 0)])
    add(y, metal_bank(n_(.40), r, 1400, 7000, 12, .32, 121) * .16 + thump(n_(.40), 170, 90, .06, 122, 1.) * .5, n_(.11))
    out('snatch', wet(y, .3, .1))
    # someone leaves the race
    for i in range(2):
        n = n_(2.1)
        sub = chirp(n, 34 + 78 * np.exp(-tt(n) / .16)) * decay(n, 1.25) * np.minimum(1, tt(n) / .002)
        y = sub * 1.25 + thump(n, 240, 60, .22, 130 + i, 1.) + smack(n, 132 + i, 700, 5200, .07) * 1.1
        y += metal_bank(n, r, 260, 4200, 26, .5, 134 + i) * .16
        y += eq(noise(n, 136 + i, -3), [(40, 0), (400, 0), (1500, -12), (8000, -30)]) * decay(n, .9) * .28
        out('ko', wet(sat(y, 1.5, .1), 1.4, .30, 138 + i))
    for i in range(3):
        n = n_(1.7)
        y = thump(n, 170 - 12 * i, 46, .34, 140 + i, 1.) * 1.3
        y += metal_bank(n, r, 170, 5200, 46, .42, 143 + i) * .14
        y += scatter_hits(n, r, 34, lambda j: (smack(n_(.12), 200 + j, 600, 5200, .03) + metal_bank(n_(.12), r, 500, 5000, 6, .08, 240 + j) * .5) * .8, .85, 2.0)
        y += scatter_hits(n, r, 22, lambda j: metal_bank(n_(.22), r, 1700, 8000, 5, .18, 300 + j) * .22, 1.5, 1.2)
        out('crash', wet(sat(y, 1.6, .1), .7, .16, 150 + i))
    for i in range(2):
        n = n_(1.2)
        y = scatter_hits(n, r, 80, lambda j: metal_bank(n_(.20), r, 2600, 12000, 4, .16, 400 + j) * .4 + smack(n_(.20), 480 + j, 3500, 11000, .006) * .5, .9, 2.2)
        y += smack(n, 160 + i, 2500, 9000, .05) * .9
        out('glass', wet(y, .4, .12, 161, 9000))
    for i in range(3):           # something large going past your ear
        n = n_(.75)
        u = tt(n) - .24
        d = 1 / np.sqrt(1 + (u / .055) ** 2)
        f = 850 * (1 - .42 * np.tanh(u / .05)) * (1 + .08 * i)
        y = sweep(noise(n, 170 + i, -2), f * 1.7, .5) * d ** 1.25 + chirp(n, 92 * (1 - .34 * np.tanh(u / .05))) * d ** 2 * .9
        y += eq(noise(n, 173 + i), [(30, 0), (90, 0), (300, -24), (3000, -60)]) * d * 1.2
        out('whip', y * np.minimum(1, (.75 - tt(n)) * 8))
    for i in range(2):
        n = n_(.6)
        g = np.abs(smooth_rand(n, 70, 180 + i)) ** .7
        y = eq(noise(n, 182 + i), [(200, -18), (900, -2), (2400, 3), (5200, 0), (12000, -14)]) * g + metal_bank(n, r, 900, 5000, 12, .4, 184 + i) * .20 * (1 + g)
        out('scrape', sat(y * path(n, [(0, 0), (.02, 1), (.35, .7), (.6, 0)]), 1.2))
    for i in range(3):
        n = n_(.5)
        y = thump(n, 130 - 9 * i, 44 + 3 * i, .26, 190 + i, .6) * 1.3 + smack(n, 193 + i, 220, 1100, .08) * .6
        out('thud', wet(sat(y, 1.6, .08), .3, .10, 196))
    for i in range(2):
        n = n_(1.1)
        y = modes(n, np.array([98, 171, 246, 388, 512, 733, 1060, 1490]) * (1 + .07 * i), [.55, .5, .42, .36, .3, .22, .16, .1], [1, .9, .7, .7, .5, .4, .35, .25], 200 + i) * .5
        y += thump(n, 160, 60, .16, 202 + i, 1.) + smack(n, 204 + i, 900, 4000, .03) * .7
        out('barrel', wet(sat(y, 1.5, .1), .5, .14, 206))
    for i in range(2):
        n = n_(.35)
        y = modes(n, np.array([236, 417, 688]) * (1 + .1 * i), [.10, .07, .04], [1, .6, .35], 210 + i) + smack(n, 212 + i, 500, 2400, .02) * .8 + thump(n, 210, 110, .05, 214 + i, .3) * .6
        out('cone', wet(sat(y, 1.4), .25, .1, 216))
    for i in range(2):
        n = n_(.55)
        y = thump(n, 140, 48, .20, 220 + i, .5) * 1.3
        add(y, metal_bank(n_(.3), r, 900, 4600, 10, .12, 222 + i) * .22, n_(.012))
        add(y, thump(n_(.3), 100, 60, .10, 224, .3) * .5, n_(.13))
        sq = chirp(n_(.16), path(n_(.16), [(0, 900), (.08, 1500), (.16, 1050)])) * np.hanning(n_(.16)) * .10
        add(y, sat(sq * 4, 2.) * .06, n_(.05))
        out('land', wet(sat(y, 1.5, .1), .25, .08, 226))
    for i in range(3):
        n = n_(.55)
        y = thump(n, 120 - 8 * i, 55, .15, 230 + i, .3) + smack(n, 233 + i, 260, 1300, .09) * .7
        add(y, thump(n_(.3), 110, 60, .10, 236, .3) * .6 + smack(n_(.3), 237 + i, 300, 1500, .07) * .5, n_(.10 + .03 * i))
        out('body', wet(sat(y, 1.4), .25, .08, 239))
    # exhaust pops when you shut the throttle
    for i in range(4):
        n = n_(.22)
        y = thump(n, 260 + 30 * i, 90, .06, 250 + i, 1.) + smack(n, 254 + i, 500, 3600, .03)
        out('pop', conv(sat(y, 2.4, .15), pipe_ir(.8, .6))[:n])
    n = n_(.16)
    y = metal_bank(n, r, 700, 4200, 9, .05, 258) * .5 + thump(n, 170, 80, .05, 259, .8)
    out('shift', y)
    n = n_(.95)                   # nerve catches
    y = sweep(noise(n, 260, -2), path(n, [(0, 200), (.07, 5200), (.30, 1500), (.95, 300)]), .4) * path(n, [(0, 0), (.035, 1), (.25, .5), (.95, 0)])
    y += chirp(n, 46 + 110 * np.exp(-tt(n) / .10)) * decay(n, .7) * 1.1
    out('nerve_on', wet(sat(y, 1.6, .1), .5, .12, 262))


# ================================================================================================ machines and menus
def do_things():
    for i, (a, b) in enumerate(((415, 523), (349, 440), (466, 554))):
        n = n_(.85)
        t = tt(n)
        y = sum(np.tanh(2.2 * sum(np.sin(TAU * f * k * t * (1 + .0007 * d)) / k for k in (1, 2, 3, 4, 5))) for d, f in ((0, a), (3, b)))
        y = eq(y, [(150, -24), (400, -2), (1300, 4), (2600, 3), (5000, -8), (12000, -30)]) * path(n, [(0, 0), (.012, 1), (.62, 1), (.68, 0), (.85, 0)])
        out('horn', wet(y, .5, .16, 270, 4000))
    for i in range(2):
        n = n_(1.5)
        t = tt(n)
        y = 0
        for j, f in enumerate((147, 185, 220, 277)):
            f = f * (1 + .05 * i) * path(n, [(0, .93), (.09, 1), (1.05, 1), (1.3, .94), (1.5, .9)])
            p = np.cumsum(f) / SR
            y = y + np.tanh(3 * sum(np.sin(TAU * p * k + j) / k ** .8 for k in range(1, 9)))
        y += noise(n, 275, -2) * .25
        y = eq(y, [(60, -20), (140, 0), (500, 2), (1500, 2), (3000, -6), (9000, -30)]) * path(n, [(0, 0), (.05, 1), (1.05, 1), (1.22, 0), (1.5, 0)])
        out('horn_big', wet(y, 1.1, .22, 276, 3500))
    n = n_(1.5)
    f = path(n, [(0, 420), (.42, 1500), (.60, 1560), (.62, 520), (1.02, 1560), (1.30, 1500)])
    ph = np.cumsum(f) / SR
    y = sum(np.sin(TAU * ph * k) * g for k, g in ((1, 1), (2, .34), (3, .52), (4, .16), (5, .24), (7, .1)))
    out('siren_up', wet(eq(np.tanh(y * 1.5), [(200, -20), (700, -2), (1500, 3), (3000, 1), (6000, -10), (12000, -30)]) * path(n, [(0, 0), (.03, 1), (1.05, 1), (1.3, 0)]), .9, .2, 280, 4000), .75)
    # kick it over: starter, two coughs, then it catches
    n = n_(2.6)
    y = np.zeros(n)
    k = n_(.52)
    st = np.tanh(3 * sum(np.sin(TAU * np.cumsum(f * (1 + .10 * np.sin(TAU * 11 * tt(k)))) / SR) for f in (np.full(k, 214.), np.full(k, 431.), np.full(k, 1290.) * .999))) * .22 + noise(k, 281) * .05
    add(y, eq(st, [(100, -12), (400, 0), (2000, 0), (5000, -14)]) * path(k, [(0, 0), (.02, 1), (.48, 1), (.52, 0)]), 0)
    add(y, rev(1, [(0, .06), (.3, .09), (.55, .10), (.75, .62), (.98, .55), (1.35, .22), (2.1, .16)], 2.1, 282) * path(n_(2.1), [(0, .15), (.45, .4), (.6, 1.), (1.0, .95), (1.5, .55), (2.1, 0)]), n_(.46))
    out('start', wet(y, .6, .12, 283))
    # menus: switchgear, not chimes
    for i in range(3):
        n = n_(.05)
        out('tick', metal_bank(n, r_(290 + i), 1500, 6500, 7, .018, 291 + i) * .6 + smack(n, 294 + i, 1800, 7000, .006), .7)
    n = n_(.34)
    y = thump(n, 150, 58, .13, 300, .5) * 1.1
    for j, at in enumerate((0, .028, .052)):
        add(y, metal_bank(n_(.12), r_(301 + j), 900, 5200, 9, .05, 304 + j) * .5 + smack(n_(.12), 307 + j, 1500, 7000, .008) * .7, n_(at), .6 + .2 * j)
    out('go_', wet(sat(y, 1.4), .3, .1, 309))
    n = n_(.30)
    y = thump(n, 105, 74, .10, 310, .3)
    add(y, thump(n_(.18), 90, 64, .10, 311, .3), n_(.10))
    out('no', wet(sat(y * 1.2, 2.), .2, .06, 312), .8)
    for i in range(2):            # a wide brush dragged across tin
        n = n_(.42)
        g = .55 + .45 * np.abs(smooth_rand(n, 120, 320 + i))
        y = sweep(noise(n, 322 + i, -1), path(n, [(0, 900), (.16, 5200), (.42, 1200)]), .3) * g * path(n, [(0, 0), (.03, .8), (.18, 1), (.42, 0)])
        out('wipe', hp(y, 380), .75)
    n = n_(1.15)                  # ratchet, ratchet, impact gun
    y = np.zeros(n)
    for j in range(7):
        add(y, metal_bank(n_(.07), r_(330 + j), 1300, 6000, 8, .03, 337 + j) * .55 + smack(n_(.07), 344 + j, 2200, 8000, .006) * .5, n_(.03 + j * .046))
    for j in range(17):
        add(y, metal_bank(n_(.09), r_(350 + j), 500, 4200, 10, .05, 367 + j) * .5 + thump(n_(.09), 190, 90, .05, 384 + j, .8) * .7, n_(.46 + j * .027), .9)
    add(y, thump(n_(.2), 140, 60, .12, 401, 1.) + metal_bank(n_(.2), r_(402), 700, 4000, 12, .16, 403) * .4, n_(.94))
    out('fit', wet(sat(y, 1.4), .5, .14, 404))


def r_(s):
    return rng(s)


PARTS = dict(engines=do_engines, loops=do_loops, crowd=do_crowd, voices=do_voices, hits=do_hits, things=do_things)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    os.makedirs(a[0], exist_ok=True)
    for p in a[1:]:
        BANK.clear()
        PARTS[p]()
        tot = 0
        for name, L in BANK.items():
            for i, (x, loop) in enumerate(L):
                assert np.isfinite(x).all(), name
                tot += save(name if loop or len(L) == 1 else '%s~%d' % (name, i), x, a[0])
        print('PART', p, len(BANK), 'sounds', '%.2f MB' % (tot / 1e6))
