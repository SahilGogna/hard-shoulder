"""A small sound workshop in plain numpy.  Everything you hear in the game is computed from here: no samples, no recordings."""
import numpy as np, os, subprocess, wave

SR = 44100
TAU = 2 * np.pi


def tt(n):
    return np.arange(int(n)) / SR


def n_(sec):
    return int(round(sec * SR))


def rng(seed):
    return np.random.RandomState(seed)


def db(x):
    return 10 ** (np.asarray(x) / 20)


# ------------------------------------------------------------------ filtering, all through the FFT
def fast(n):
    """Next length the FFT likes."""
    k = 2 ** int(np.ceil(np.log2(max(n, 2))))
    for m in (k * 9 // 16, k * 5 // 8, k * 3 // 4, k * 27 // 32, k):
        if m >= n:
            return int(m)
    return k


def curve(points, nf):
    """Gain at every FFT bin from (Hz, dB) points, straight lines on a log axis."""
    f = np.linspace(0, SR / 2, nf)
    p = sorted(points)
    return np.interp(np.log2(np.maximum(f, 8)), [np.log2(max(a, 8)) for a, _ in p], [b for _, b in p])


def eq(x, points, tail=.08, zero=False):
    """Minimum-phase EQ, so sharp hits stay sharp."""
    x = np.atleast_2d(x)
    n = x.shape[1]
    N = fast(n + n_(tail))
    g = curve(points, N // 2 + 1) * np.log(10) / 20
    if zero:
        H = np.exp(g)
    else:
        full = np.concatenate([g, g[-2 + (N % 2):0:-1]])[:N]
        c = np.fft.ifft(full).real
        w = np.zeros(N)
        w[0] = 1
        w[1:N // 2] = 2
        w[N // 2] = 1
        H = np.exp(np.fft.fft(c * w))[:N // 2 + 1]
    y = np.fft.irfft(np.fft.rfft(x, N) * H, N)[:, :n]
    return y if y.shape[0] > 1 else y[0]


def lp(x, f, order=2):
    return eq(x, [(f * .5, 0), (f, -3), (f * 2, -6 * order - 1), (f * 8, -6 * order * 3), (22050, -6 * order * 4 - 20)] if f * 8 < 22050 else [(f * .5, 0), (f, -3), (22050, -6 * order * np.log2(22050 / f) - 3)])


def hp(x, f, order=2):
    return eq(x, [(8, -6 * order * np.log2(f / 8)), (f, -3), (f * 2, 0)])


def bp(x, f, q=1.):
    """Bell-shaped band."""
    f0 = np.fft.rfftfreq(fast(len(x) + 2000), 1 / SR)
    H = 1 / np.sqrt(1 + (q * (f0 / f - f / np.maximum(f0, 1))) ** 2)
    return np.fft.irfft(np.fft.rfft(x, fast(len(x) + 2000)) * H)[:len(x)]


def conv(x, ir):
    x, ir = np.atleast_2d(x), np.atleast_2d(ir)
    n = x.shape[1] + ir.shape[1]
    N = fast(n)
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:, :n]
    return y if y.shape[0] > 1 else y[0]


def sweep(x, cut, res=0., lo=80., hi=16000., K=14):
    """Low-pass whose corner moves: crossfades a ladder of fixed filters."""
    f = np.geomspace(lo, hi, K)
    N = fast(len(x) + 4000)
    X = np.fft.rfft(x, N)
    w = np.fft.rfftfreq(N, 1 / SR)
    pos = np.clip(np.interp(np.log(np.maximum(cut, 20)), np.log(f), np.arange(K)), 0, K - 1.001)
    pos = np.broadcast_to(pos, len(x))
    y = np.zeros(len(x))
    for k in range(K):
        g = np.clip(1 - np.abs(pos - k), 0, 1)
        if g.max() <= 0:
            continue
        s = 1j * w / f[k]
        q = .72 + res
        H = 1 / (1 + s / q + s * s)
        H = H / (1 + .6 * s)
        y += np.fft.irfft(X * H, N)[:len(x)] * g
    return y


# ------------------------------------------------------------------ raw material
def noise(n, seed=0, tilt=0.):
    """White noise; tilt in dB per octave (-3 is pink, -6 is brown)."""
    r = rng(seed)
    n = int(n)
    N = fast(n)
    x = r.randn(N)
    if tilt:
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(N, 1 / SR)
        X *= (np.maximum(f, 20) / 1000) ** (tilt / 6.02)
        x = np.fft.irfft(X, N)
        x /= x.std()
    return x[:n]


def loop_noise(n, seed=0, points=((20, 0), (20000, 0))):
    """Noise that joins its own tail perfectly: random phases on exact bins."""
    r = rng(seed)
    g = db(curve(points, n // 2 + 1))
    X = g * np.exp(1j * r.uniform(0, TAU, n // 2 + 1)) * r.rayleigh(1, n // 2 + 1)
    X[0] = 0
    x = np.fft.irfft(X, n)
    return x / x.std()


def modes(n, f, t60, a, seed=None, attack=0.):
    """Struck object: a pile of decaying sines."""
    t = tt(n)
    r = rng(seed if seed is not None else 1)
    y = np.zeros(int(n))
    for i in range(len(f)):
        if f[i] > SR * .46:
            continue
        m = min(int(n), n_(t60[i] * 1.3) + 32)
        y[:m] += a[i] * np.exp(-6.91 * t[:m] / t60[i]) * np.sin(TAU * f[i] * t[:m] + r.uniform(0, TAU) * (seed is not None))
    if attack:
        y *= np.minimum(1, t / attack)
    return y


def chirp(n, f):
    """Sine that follows a frequency track (scalar per sample)."""
    return np.sin(TAU * np.cumsum(np.broadcast_to(f, int(n))) / SR)


def path(n, pts, power=1.):
    """Straight lines through (seconds, value)."""
    return np.interp(tt(n), [p[0] for p in pts], [p[1] for p in pts]) ** power


def adsr(n, a, d, s, r):
    n = int(n)
    a, d, r = n_(a), n_(d), n_(r)
    e = np.ones(n) * s
    k = min(a, n)
    e[:k] = np.linspace(0, 1, a, endpoint=False)[:k] if a else 1
    m = min(a + d, n) - k
    if m > 0:
        e[k:k + m] = s + (1 - s) * np.exp(-4 * np.arange(m) / max(d, 1))
    if r:
        q = min(r, n)
        e[-q:] *= np.linspace(1, 0, q) ** 1.5
    return e


def decay(n, t60):
    return np.exp(-6.91 * tt(n) / t60)


def smooth_rand(n, rate, seed=0, loop=False):
    """Slow random wobble, roughly -1..1, `rate` corners a second."""
    r = rng(seed)
    k = max(int(n / SR * rate) + (0 if loop else 3), 3)
    v = r.uniform(-1, 1, k + 1)
    if loop:
        v[-1] = v[0]
        x = np.linspace(0, k, int(n), endpoint=False)
    else:
        x = np.arange(int(n)) / SR * rate
    i = np.minimum(x.astype(int), k - 1)
    f = x - i
    f = f * f * (3 - 2 * f)
    return v[i] * (1 - f) + v[i + 1] * f


# ------------------------------------------------------------------ colour and weight
def upsample(x, k):
    N = fast(len(x))
    X = np.fft.rfft(x, N)
    Y = np.zeros(N * k // 2 + 1, complex)
    m = min(len(X), len(Y))
    Y[:m] = X[:m]
    return np.fft.irfft(Y, N * k)[:len(x) * k] * k


def downsample(x, k):
    n = len(x) // k
    N = fast(n) * k
    X = np.fft.rfft(x, N)
    f = np.linspace(0, .5 * k, len(X))
    X *= np.clip((.5 - f) / .035, 0, 1) ** .5
    return np.fft.irfft(X[:N // k // 2 + 1], N // k)[:n] / k


def sat(x, drive=1., bias=0., k=4):
    """Valve-ish clipping, oversampled so it does not fizz."""
    if x.ndim > 1:
        return np.stack([sat(c, drive, bias, k) for c in x])
    y = upsample(x, k) if k > 1 else x
    y = np.tanh(y * drive + bias) - np.tanh(bias)
    return downsample(y, k) if k > 1 else y


def warp(x, rate):
    """Play x at a changing speed (rate per output sample)."""
    p = np.cumsum(rate)
    return np.interp(p, np.arange(len(x)), x, right=0.)


def follow(x, win=.01):
    """Loudness over time."""
    x = np.atleast_2d(x)
    p = (x ** 2).mean(0)
    w = max(n_(win), 1)
    c = np.cumsum(np.concatenate([[0], p]))
    i = np.arange(len(p))
    a, b = np.maximum(i - w // 2, 0), np.minimum(i + w // 2 + 1, len(p))
    return np.sqrt(np.maximum((c[b] - c[a]) / (b - a), 1e-12))


def squash(x, thr=-18., ratio=4., win=.012, makeup=0., rel=.12):
    """Compressor."""
    e = 20 * np.log10(follow(x, win) + 1e-9)
    g = np.minimum(0, (thr - e) * (1 - 1 / ratio))
    # slow release: running minimum by coarse blocks, then smoothing
    h = max(n_(rel) // 4, 1)
    m = len(g) // h + 1
    G = np.pad(g, (0, m * h - len(g)), mode='edge').reshape(m, h).min(1)
    for i in range(1, m):
        G[i] = min(G[i], G[i - 1] + 3.)
    s = np.interp(np.arange(len(g)), (np.arange(m) + .5) * h, G)
    return x * db(np.minimum(s, g * .5) + makeup)


def limit(x, peak=.94, key=None, gain=False):
    """Look-ahead limiter that never clips.  `key` lets several stems share one gain curve."""
    a = np.abs(np.atleast_2d(x if key is None else key)).max(0)
    h = n_(.004)
    m = len(a) // h + 1
    A = np.pad(a, (0, m * h - len(a))).reshape(m, h).max(1)
    A = np.maximum.reduce([np.roll(A, 1), A, np.roll(A, -1)])
    g = np.minimum(1, peak / np.maximum(A, 1e-9))
    for i in range(1, m):
        g[i] = min(g[i], g[i - 1] + .012)
    g = np.minimum.reduce([np.roll(g, 1), g, np.roll(g, -1)])
    s = np.interp(np.arange(len(a)), (np.arange(m) + .5) * h, g)
    if gain:
        return s
    return np.clip(x * s, -peak, peak)


def norm(x, peak=.9):
    return x * (peak / (np.abs(x).max() + 1e-9))


def fades(x, a=.002, b=.01):
    x = np.array(x, float)
    n = x.shape[-1]
    p, q = min(n_(a), n), min(n_(b), n)
    if p:
        x[..., :p] *= np.linspace(0, 1, p)
    if q:
        x[..., -q:] *= np.linspace(1, 0, q)
    return x


def room(sec=1.2, seed=5, bright=6000, pre=.008, low=1., spread=1.):
    """Stereo room: noise that dies faster at the top."""
    n = n_(sec)
    out = []
    for c in range(2):
        y = np.zeros(n)
        for lo, hi, k in ((60, 400, 1.15 * low), (400, 1800, 1.), (1800, 5000, .72), (5000, 14000, .45)):
            b = eq(noise(n, seed + c * 17 + int(lo)), [(lo * .5, -30), (lo, 0), (hi, 0), (min(hi * 2, 21000), -30)])
            y += b * decay(n, sec * k) * (1. if hi <= bright else .4)
        # a few hard early bounces
        r = rng(seed + c)
        for i in range(9):
            p = n_(pre + r.uniform(.002, .055))
            if p < n:
                y[p] += r.choice([-1, 1]) * 9 * np.exp(-i * .16)
        y[:n_(pre)] = 0
        out.append(y)
    y = np.stack(out)
    if spread < 1:
        m = y.mean(0)
        y = m + (y - m) * spread
    return y / np.sqrt((y ** 2).sum(1).mean())


def add(buf, x, at, g=1.):
    """Mix x into buf at a sample position (clips at the ends)."""
    at = int(at)
    a, b = max(at, 0), min(at + x.shape[-1], buf.shape[-1])
    if b > a:
        buf[..., a:b] += x[..., a - at:b - at] * g


def pan(x, p):
    """Mono to stereo, p from -1 to 1."""
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)]) * 1.2


# ------------------------------------------------------------------ files
def write_wav(path, x):
    x = np.atleast_2d(x)
    d = (np.clip(x, -1, 1) * 32767).round().astype('<i2').T.tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(x.shape[0])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(d)


def save(name, x, out, kind='flac', q='128k'):
    tmp = os.path.join(out, name + '.tmp.wav')
    write_wav(tmp, x)
    dst = os.path.join(out, name + '.' + kind)
    a = ['-c:a', 'flac', '-compression_level', '12'] if kind == 'flac' else ['-c:a', 'libmp3lame', '-b:a', q, '-joint_stereo', '1']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, *a, '-map_metadata', '-1', dst], check=True)
    os.remove(tmp)
    return os.path.getsize(dst)
