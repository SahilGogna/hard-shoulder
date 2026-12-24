"""The band.  Plucked strings, amps, a drum kit, an organ and some synths, all built from arithmetic."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import *
from fx import voice, metal_bank

NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def midi(s):
    """'F#4' -> 66"""
    if not isinstance(s, str):
        return s
    k = NOTE[s[0]]
    i = 1
    while s[i] in '#b':
        k += 1 if s[i] == '#' else -1
        i += 1
    return k + 12 * (int(s[i:]) + 1)


def hz(m):
    return 440. * 2 ** ((midi(m) - 69) / 12.)


# ================================================================================================ strings
_cache = {}


def string(m, dur, t60=5., damp=.3, bright=6500, pos=.13, seed=0, soft=.0):
    """A plucked string: a burst of noise going round a loop that gets duller every lap."""
    key = (round(float(m), 3), round(dur, 3), t60, damp, bright, pos, seed, soft)
    if key in _cache:
        return _cache[key]
    f = hz(m)
    n = n_(dur)
    P = SR / f
    D = P - 1.
    L = int(D)
    fr = D - L
    b = np.convolve([damp / 2, 1 - damp, damp / 2], [1 - fr, fr]) * 10 ** (-3 * P / SR / t60)
    k = int(P) + 1
    e = rng(seed * 7919 + int(m * 100)).uniform(-1, 1, k + 400)
    e = lp(e, bright, 1)[200:200 + k]
    e -= e.mean()
    x = np.zeros(n + k + 8)
    x[:k] = e
    q = max(int(pos * P), 1)
    x[q:q + k] -= e * .9
    if soft:
        x[:k] *= np.minimum(1, np.arange(k) / (soft * SR))
    o = L + 3
    y = np.zeros(n + o + L)
    for i in range(0, n, L):
        s = y[i:i + L + 3]
        seg = b[0] * s[3:3 + L] + b[1] * s[2:2 + L] + b[2] * s[1:1 + L] + b[3] * s[0:L]
        w = x[i:i + L]
        seg[:len(w)] += w
        y[o + i:o + i + L] = seg
    y = y[o:o + n]
    y = y / (np.abs(y[:n_(.05)]).max() + 1e-9)
    if len(_cache) < 6000:
        _cache[key] = y
    return y


def ring(m, dur, seed=0, mute=False, bright=6500, t60=5., pos=.13):
    """One note as played: open, or with the palm resting on the bridge."""
    if mute:
        y = string(m, min(dur, .34) + .03, .42, .62, bright * .62, pos, seed)
        y = y * decay(len(y), .42)
    else:
        y = string(m, dur + .03, t60, .24, bright, pos, seed)
    return fades(y, 0, .028)


def bend(y, cents, rate=0., depth=0., delay=.12):
    """Pitch movement on a finished note: (seconds, cents) points, plus vibrato."""
    n = len(y)
    c = np.interp(tt(n), [p[0] for p in cents], [p[1] for p in cents]) if cents else np.zeros(n)
    if depth:
        c = c + depth * np.sin(TAU * rate * tt(n)) * np.clip((tt(n) - delay) / .15, 0, 1)
    return warp(y, 2 ** (c / 1200))


class Track:
    """A circular tape: what runs off the end lands on the beginning."""
    def __init__(self, n, ch=1):
        self.n = n
        self.x = np.zeros((ch, n))

    def put(self, y, at, g=1.):
        y = np.atleast_2d(y)
        at = int(at) % self.n
        L = y.shape[1]
        i = 0
        while i < L:
            k = min(L - i, self.n - at)
            self.x[:, at:at + k] += y[:, i:i + k] * g
            i += k
            at = 0

    def run(self, fn, pad=2.5):
        """Process as if the loop had been going for ever."""
        p = min(n_(pad), self.n)
        x = np.concatenate([self.x[:, -p:], self.x, self.x[:, :p // 4]], 1)
        y = np.atleast_2d(fn(x if x.shape[0] > 1 else x[0]))
        self.x = y[:, p:p + self.n]
        return self


# ================================================================================================ amps and rooms
CAB = [(40, -34), (75, -14), (105, -1), (180, 1), (380, -3), (650, -1), (1200, 1), (2100, 4), (3000, 5), (3900, 2), (4800, -8), (6200, -24), (9000, -44), (16000, -70)]
CAB_BRIGHT = [(40, -34), (80, -16), (130, -2), (300, 0), (600, -2), (1300, 1), (2400, 5), (3600, 6), (5200, 1), (6800, -10), (9500, -30), (16000, -60)]


def amp(x, gain=24., tight=140., mid=3., cab=CAB, bias=.12):
    x = x / (np.abs(x).max() + 1e-9)
    x = eq(x, [(30, -30), (tight * .6, -10), (tight, -3), (tight * 2.2, 0), (800, mid), (1600, mid), (4200, 0), (9000, -10), (16000, -30)])
    x = sat(x * db(gain * .55), 1., bias)
    x = eq(x, [(30, -24), (120, -2), (700, 1), (3000, 1), (8000, -6), (16000, -24)])
    x = sat(x * db(gain * .32), 1., -bias * .5)
    x = eq(x, cab)
    return x / (np.abs(x).max() + 1e-9)


def clean(x, drive=1.4, cab=CAB_BRIGHT):
    x = x / (np.abs(x).max() + 1e-9)
    return eq(sat(eq(x, [(30, -24), (110, -3), (400, 0), (2500, 4), (7000, 0)]), drive, .1), cab)


def spring(sec=2.0, seed=3):
    """Two coil springs in a tank: each bounce arrives as a little downward chirp."""
    n = n_(sec)
    out = []
    for c in range(2):
        y = np.zeros(n)
        r = rng(seed + c)
        for T, g in ((.037 + .004 * c, 1.), (.0435 - .003 * c, .8)):
            for k in range(1, int(sec / T)):
                m = n_(.012 + .0045 * min(k, 14))
                t = tt(m)
                ph = TAU * (4200 * t - (4200 - 380) * t * t / (2 * m / SR))
                z = np.sin(ph + r.uniform(0, 6)) * np.hanning(m) / np.sqrt(m)
                add(y, z, n_(k * T), g * (-1) ** k * np.exp(-k * T * 3.0))
        out.append(eq(y, [(150, -20), (400, 0), (2600, 0), (4500, -8), (8000, -40)]))
    y = np.stack(out)
    return y / np.sqrt((y ** 2).sum(1).mean())


def echo(x, sec, fb=.35, g=.3, pingpong=True, lo=3200, n=5):
    x = np.atleast_2d(x)
    if x.shape[0] == 1:
        x = np.repeat(x, 2, 0)
    y = x.copy()
    d = n_(sec)
    w = x * g
    for k in range(1, n + 1):
        w = eq(w, [(150, -8), (500, 0), (lo, -2), (lo * 2.5, -18)])
        if pingpong:
            w = w[::-1]
        if d * k < x.shape[1]:
            y[:, d * k:] += w[:, :-d * k]
        w = w * fb
    return y


def verb(x, ir, g=.2):
    x = np.atleast_2d(x)
    if x.shape[0] == 1:
        x = np.repeat(x, 2, 0)
    return x + conv(x, ir)[:, :x.shape[1]] * g


# ================================================================================================ drums
class Kit:
    def __init__(self, seed=1, tight=1., boom=1., wood=1.):
        self.r = r = rng(seed)
        self.k = []
        for i in range(3):
            n = n_(.42)
            f = 46 * boom ** -.2 + 120 * np.exp(-tt(n) / .011) + 26 * np.exp(-tt(n) / .05)
            y = chirp(n, f) * decay(n, .34 * boom) * np.minimum(1, tt(n) / .0006)
            y += eq(noise(n, 11 + i), [(800, -30), (2600, 0), (5200, 2), (9000, -10)]) * decay(n, .014) * .55
            y += eq(noise(n, 14 + i), [(100, -20), (300, 0), (900, -14)]) * decay(n, .05) * .10
            self.k.append(eq(sat(y, 1.8), [(30, -6), (60, 3), (110, 1), (320, -5), (900, -2), (3500, 4), (8000, 0)]))
        self.s = []
        for i in range(4):
            n = n_(.42)
            y = modes(n, np.array([187, 332, 489, 612]) * (1 + .006 * i) * wood, [.13, .10, .07, .05], [1, .65, .35, .2], 20 + i, .0004) * 1.0
            y *= 1
            y += eq(noise(n, 24 + i), [(200, -26), (900, -5), (2500, 0), (6000, 2), (11000, 0)]) * (decay(n, .19 * tight) * .75 + decay(n, .035) * .9)
            y += eq(noise(n, 28 + i), [(1500, -20), (3500, 0), (7000, 0)]) * decay(n, .006) * .8
            self.s.append(sat(y, 1.5))
        n = n_(1.8)
        hf = np.array([3170, 4210, 5380, 5920, 6710, 7430, 8240, 9110, 10350, 11800])
        def hat(t60, sd):
            m = n_(min(t60 * 1.4 + .03, 1.2))
            y = sum(np.sign(np.sin(TAU * f * .5 * tt(m) + j)) for j, f in enumerate(hf[:6] * 1.0)) * .2 + noise(m, sd) * .7
            return eq(y, [(2500, -40), (5500, -8), (8000, 0), (12000, 1), (18000, -6)]) * decay(m, t60)
        self.h = [hat(.055, 40 + i) for i in range(4)]
        self.o = [hat(.42, 45 + i) for i in range(2)]
        def cym(t60, lo, hi, cnt, sd, stick):
            m = n_(t60)
            q = rng(sd)
            f = np.exp(q.uniform(np.log(lo), np.log(hi), cnt))
            y = modes(m, f, t60 * (900 / f) ** .28 * q.uniform(.5, 1.1, cnt), q.uniform(.3, 1, cnt), sd)
            y = y / y.std() * .5 + eq(noise(m, sd + 1), [(1500, -30), (4500, -3), (9000, 0), (15000, -4)]) * decay(m, t60 * .55)
            y *= 1 - .5 * np.exp(-tt(m) / .02)
            return hp(y, 350) + hp(noise(m, sd + 2), 3000) * decay(m, .01) * stick
        self.c = [cym(3.0, 420, 12500, 120, 50 + 5 * i, 1.5) for i in range(2)]
        self.rd = [cym(1.5, 620, 9500, 46, 70 + 3 * i, 3.2) * .6 for i in range(2)]
        bell = cym(1.0, 700, 5200, 12, 80, 2.)
        self.b = [bell]
        self.t = []
        for f in (168, 128, 94, 72):
            m = n_(.62)
            y = chirp(m, f + f * .55 * np.exp(-tt(m) / .03)) * decay(m, .42) + eq(noise(m, int(f)), [(200, -14), (900, 0), (3500, -4), (9000, -20)]) * decay(m, .03) * .5
            self.t.append(sat(y, 1.5))
        m = n_(.32)
        cl = sum(np.roll(noise(m, 90 + j) * decay(m, .012 if j < 3 else .10), n_(.0105 * j)) * (tt(m) >= .0105 * j) for j in range(4))
        self.cl = [eq(cl, [(300, -24), (900, 0), (1700, 3), (3500, 0), (9000, -10)])]
        self.cb = [modes(n_(.35), [562, 845, 1410, 2210], [.24, .16, .09, .06], [1, .8, .3, .2], 95, .0004)]
        self.sh = [eq(noise(n_(.09), 96 + j), [(2500, -30), (6000, 0), (12000, 0)]) * np.hanning(n_(.09)) ** .7 for j in range(3)]
        self.st = [eq(sat(chirp(n_(.4), 58 + 60 * np.exp(-tt(n_(.4)) / .02)) * decay(n_(.4), .26) + eq(noise(n_(.4), 99), [(80, -10), (260, 0), (900, -6), (3000, -22)]) * decay(n_(.4), .09), 2.), [(40, -4), (90, 2), (900, 0)])]
        P = dict(k=(self.k, 0., 1.0), s=(self.s, .04, .92), h=(self.h, .32, .30), o=(self.o, .32, .30), c=(self.c, -.45, .50), C=(self.c[::-1], .5, .46), r=(self.rd, -.42, .40), b=(self.b, -.42, .42),
                 t=(self.t[:1], .35, .85), T=(self.t[1:2], .05, .9), f=(self.t[2:3], -.35, .95), F=(self.t[3:4], -.5, 1.), x=(self.cl, -.1, .62), w=(self.cb, .45, .30), j=(self.sh, .55, .22), m=(self.st, 0., 1.))
        self.P = {}
        for q, (L, p, g) in P.items():
            self.P[q] = [pan(y / np.abs(y).max(), p) * g for y in L]

    def play(self, tr, rm, at, sym, vel=1.):
        L = self.P[sym]
        y = L[self.r.randint(len(L))]
        tr.put(y, at, vel)
        rm.put(y, at, vel * dict(k=.25, h=.25, o=.3, j=.2, r=.3).get(sym, .8))


class Song:
    def __init__(self, bpm, bars, steps=16, swing=0., seed=1):
        self.bpm, self.bars, self.steps, self.swing = bpm, bars, steps, swing
        self.bar = 240. / bpm * SR
        self.n = int(round(self.bar * bars))
        self.r = rng(seed)
        self.tr = {}

    def track(self, name, ch=1):
        return self.tr.setdefault(name, Track(self.n, ch))

    def at(self, bar, step, loose=.003):
        s = step
        if self.swing and self.steps == 16:
            q = step % 4
            s = step + (self.swing if int(q) == 2 else 0)
        return (bar + s / self.steps) * self.bar + self.r.randn() * loose * SR

    def len(self, steps):
        return steps / self.steps * self.bar / SR

    # drums from strings such as  k:'x...x...'  (x normal, X accent, o ghost)
    def drums(self, kit, bar, pat, count=1, vel=1.):
        tr, rm = self.track('drums', 2), self.track('room', 2)
        for b in range(count):
            for sym, p in pat.items():
                L = len(p)
                for i, c in enumerate(p):
                    if c in '. |':
                        continue
                    v = {'x': .82, 'X': 1., 'o': .34, 'O': .58}[c] * vel * (1 + .05 * self.r.randn())
                    kit.play(tr, rm, self.at(bar + b, i * self.steps / L, .0022), sym, v)

    def fill(self, kit, bar, seq, start=8, step=1., vel=.9):
        """Drum fill: a string of kit letters, one every `step`, starting at `start`."""
        tr, rm = self.track('drums', 2), self.track('room', 2)
        for i, c in enumerate(seq):
            if c != '.':
                kit.play(tr, rm, self.at(bar, start + i * step, .002), c, vel * (.72 + .28 * i / len(seq)))

    def chord(self, names, bar, step, notes, steps, mute=False, vel=1., seed=0, strum=.004, t60=5., bright=6500, up=False):
        """Same chord, a different performance on every named guitar."""
        for gi, nm in enumerate(names):
            tr = self.track(nm)
            a = self.at(bar, step, .0035)
            L = sorted(midi(q) for q in notes)
            if up:
                L = L[::-1]
            for i, m in enumerate(L):
                y = ring(m + (gi - .5) * .05 * (len(names) > 1), self.len(steps) * (.92 if not mute else 1.), (seed + gi * 31 + i * 7 + self.r.randint(3)) % 23, mute, bright, t60, .13 + .03 * gi)
                tr.put(y, a + i * strum * SR * self.r.uniform(.7, 1.3), vel * (.94 ** i) * self.r.uniform(.93, 1.05))

    def riff(self, names, bar, seq, power=True, vel=1., oct=0, bright=6500):
        """seq: (step, note, steps[, 'm']) power chords or single notes."""
        for q in seq:
            m = midi(q[1]) + oct
            self.chord(names, bar, q[0], [m, m + 7, m + 12] if power else [m], q[2], len(q) > 3 and 'm' in q[3], vel * (1.12 if len(q) > 3 and 'a' in q[3] else 1.), bright=bright)

    def bass(self, bar, seq, name='bass', vel=1.):
        tr = self.track(name)
        for q in seq:
            m = midi(q[1])
            y = string(m, self.len(q[2]) + .04, 3.2, .34, 2600, .18, self.r.randint(4))
            tr.put(fades(y, 0, .04), self.at(bar, q[0], .003), vel * self.r.uniform(.92, 1.04))

    def lead(self, name, bar, seq, vel=1., vib=22., bright=7500, t60=6., pos=.10, oct=0, trem=0):
        """Melody.  (step, note, steps[, slide-from-semitones])   trem = picks per step for tremolo picking."""
        tr = self.track(name)
        for q in seq:
            m = midi(q[1]) + oct
            d = self.len(q[2])
            if trem:
                k = max(int(round(q[2] * trem)), 1)
                for i in range(k):
                    y = string(m, d / k + .05, 2.2, .26, bright, pos, (i * 5 + self.r.randint(3)) % 11)
                    tr.put(fades(y, 0, .03), self.at(bar, q[0] + i / trem, .002), vel * (1. if i % 2 == 0 else .78))
                continue
            y = string(m, d + .35, t60, .20, bright, pos, self.r.randint(6))
            s = [(0, q[3] * 100), (min(.11, d * .5), 0)] if len(q) > 3 else None
            y = bend(y, s, 5.6, vib if d > .22 else 0, .13)[:n_(d + .03)]
            tr.put(fades(y, 0, .03), self.at(bar, q[0], .004), vel)


# ================================================================================================ keys
def organ(m, dur, bars=(.8, 1., .7, .6, .0, .35, .0, .2), seed=0):
    n = n_(dur + .05)
    t = tt(n)
    f = hz(m)
    lfo = TAU * 6.3 * t + seed
    y = sum(b * np.sin(TAU * f * h * t + .35 * np.sin(lfo) * h ** .5 + j) for j, (h, b) in enumerate(zip((.5, 1, 1.5, 2, 2.5, 3, 4, 6), bars)))
    y = y * (1 + .16 * np.sin(lfo + 1)) + hp(noise(n, seed), 2500) * decay(n, .012) * .5
    return fades(y, .006, .05)


def saw(m, dur, det=(0,), seed=0, glide=None):
    n = n_(dur)
    k = 4
    r = rng(seed + int(midi(m)))
    y = np.zeros(n * k)
    t = np.arange(n * k) / (SR * k)
    for d in det:
        f = hz(midi(m) + d / 100.)
        if glide:
            f = f * 2 ** (np.interp(t, [0, glide[0]], [glide[1], 0]) / 12)
            p = np.cumsum(f) / (SR * k)
        else:
            p = f * t
        y += 2 * ((p + r.random_sample()) % 1.) - 1
    return downsample(y, k) / np.sqrt(len(det))


def choir(m, dur, vow='a', seed=0, fem=None):
    f = hz(m)
    fem = midi(m) > 62 if fem is None else fem
    y = 0
    for i in range(4):
        c = 2 ** ((rng(seed * 7 + i).uniform(-14, 14)) / 1200)
        y = y + voice(dur + .5, [(0, f * c * .985), (.14, f * c), (dur + .5, f * c)], [(0, 'u' if vow == 'a' else vow), (.35, vow), (dur + .5, vow)], 900 + seed * 11 + i, fem, .10, .02, -11)
    y = y / 4
    n = len(y)
    return y * np.clip(tt(n) / .22, 0, 1) * np.clip((dur + .5 - tt(n)) / .5, 0, 1)


# ================================================================================================ mixdown
def level(x, dbfs):
    """Set average loudness of the parts where something is playing."""
    x = np.atleast_2d(x)
    e = follow(hp(x[0], 90) if x.shape[0] == 1 else np.stack([hp(c, 90) for c in x]), .4)
    act = e > e.max() * .12
    return x * (db(dbfs) / (np.sqrt((e[act] ** 2).mean()) + 1e-9))


def st(x, p=0.):
    x = np.atleast_2d(x)
    return pan(x[0], p) if x.shape[0] == 1 else x


def duck(x, trig, depth=.55, rel=.16):
    """Pump x whenever trig hits."""
    e = follow(trig, .012)
    e = e / (e.max() + 1e-9)
    h = n_(.005)
    m = len(e) // h + 1
    E = np.pad(e, (0, m * h - len(e))).reshape(m, h).max(1)
    k = np.exp(-.005 / rel)
    for i in range(1, m):
        E[i] = max(E[i], E[i - 1] * k)
    return x * (1 - depth * np.interp(np.arange(len(e)), (np.arange(m) + .5) * h, np.clip(E * 1.4, 0, 1)))


def master(a, b, target=-12.5):
    """Two stems, one loudness, one limiter, so they add up to a finished record."""
    p = n_(1.)
    wrap = lambda x: np.concatenate([x[:, -p:], x, x[:, :p]], 1)
    a, b = wrap(a), wrap(b)
    # match the long-term balance of a well-mixed rock record, most of the way, in gentle octave-wide moves
    ed = np.array([31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000])
    want = np.array([-13, 0, -.5, -2.5, -4.5, -6, -8, -11, -15, -22.])
    for _ in range(2):
        X = (np.abs(np.fft.rfft(a + b)) ** 2).sum(0)
        f = np.fft.rfftfreq(a.shape[1], 1 / SR)
        have = np.array([10 * np.log10(X[(f >= e / 1.414) & (f < e * 1.414)].sum() + 1e-9) for e in ed])
        d = (want - want.mean()) - (have - have.mean())
        d = np.clip(d - np.median(d), -9, 7) * .8
        tone = [(20, d[0] - 10)] + list(zip(ed, d)) + [(21000, d[-1] - 6)]
        a, b = eq(a, tone), eq(b, tone)
    s = a + b
    e = 20 * np.log10(follow(s, .18) + 1e-9)
    thr = np.percentile(e, 70) - 5
    g = np.minimum(0, (thr - e) * (1 - 1 / 2.2))
    w = n_(.06)
    c = np.cumsum(np.concatenate([[0], g]))
    i = np.arange(len(g))
    g = db((c[np.minimum(i + w, len(g))] - c[np.maximum(i - w, 0)]) / (np.minimum(i + w, len(g)) - np.maximum(i - w, 0)))
    a, b, s = a * g, b * g, s * g
    k = db(target) / np.sqrt((s ** 2).mean())
    a, b, s = a * k, b * k, s * k
    q = np.maximum(np.abs(s), 1e-9)                       # gentle shared clip before the limiter, then the limiter itself
    c = np.tanh(q * .92) / (q * .92)
    a, b, s = a * c, b * c, s * c
    gl = limit(s, .90, gain=True)
    return (a * gl)[:, p:-p], (b * gl)[:, p:-p]
