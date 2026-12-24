"""Terrain, road and structure generation for the race tracks (numpy, then real Blender meshes)."""
from kit import *

EDGE = 9.0            # half width of the paved road: two lanes each way plus a hard shoulder
LANE = 3.3
ROW = 2.0             # metres between mesh rows
SROW = 4.0            # metres between rows of rails, bridges and tunnels
DS = 2.0              # metres between road samples
CH = 64               # rows per chunk
KC = 24               # columns per side


def smooth01(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def gauss(a, sig):
    r = int(sig * 3) + 1
    k = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(a, r, mode='edge'), k, 'valid')


_perm = np.random.RandomState(99).permutation(512)


def _h(i, j, s):
    return _perm[(_perm[(i + s * 17) & 511] + j) & 511]


def noise2(x, y, seed=0):
    """Gradient noise, about -1..1"""
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    xf, yf = x - xi, y - yi
    u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)

    def g(i, j, dx, dy):
        a = _h(i, j, seed) * (2 * pi / 512)
        return np.cos(a) * dx + np.sin(a) * dy
    n00, n10 = g(xi, yi, xf, yf), g(xi + 1, yi, xf - 1, yf)
    n01, n11 = g(xi, yi + 1, xf, yf - 1), g(xi + 1, yi + 1, xf - 1, yf - 1)
    return 1.55 * ((n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v)


def fbm(x, y, f, octv=4, seed=0, ridged=False):
    s, a, t = 0, 1., 0
    for o in range(octv):
        n = noise2(x * f, y * f, seed + o * 7)
        s = s + a * ((1 - 2 * np.abs(n)) if ridged else n)
        t += a
        a *= .5
        f *= 2.03
    return s / t


class Road:
    def __init__(self, segs, bumps=(), z0=20., heading=0., smooth=46., zmin=None):
        L = sum(s[0] for s in segs)
        n = int(L / DS) + 1
        s = np.arange(n) * DS
        k, g = np.zeros(n), np.zeros(n)
        a = 0
        for ln, deg, climb in segs:
            m = (s >= a) & (s < a + ln)
            k[m] = rad(deg) / ln
            g[m] = climb / ln
            a += ln
        k, g = gauss(k, smooth / DS / 2), gauss(g, smooth * 1.3 / DS / 2)
        th = heading + np.cumsum(k) * DS          # positive = left turn
        z = z0 + np.cumsum(g) * DS
        for c, ln, h in bumps:
            m = np.abs(s - c) < ln / 2
            z[m] += h * .5 * (1 + np.cos(2 * pi * (s[m] - c) / ln))
        if zmin is not None:
            z = np.maximum(z, zmin)
        z = gauss(z, 3)
        T = np.stack([-np.sin(th), np.cos(th)], 1)
        P = np.cumsum(T, 0) * DS
        P -= (P.max(0) + P.min(0)) / 2
        self.n, self.s, self.k, self.th, self.L = n, s, k, th, s[-1]
        self.P = np.column_stack([P, z])
        self.R = np.stack([np.cos(th), np.sin(th)], 1)    # right-hand side
        self.T = T
        self.grade = np.gradient(z, DS)
        self.bank = np.clip(gauss(-k, 8) * 13., -.11, .11)    # radians, positive lifts the left edge

    def at(self, s):
        i = np.clip(np.asarray(s) / DS, 0, self.n - 1.001)
        a = i.astype(int)
        t = (i - a)
        f = lambda A: A[a] * (1 - t.reshape(t.shape + (1,) * (A.ndim - 1))) + A[a + 1] * t.reshape(t.shape + (1,) * (A.ndim - 1))
        return f

    def point(self, s, d, dz=0.):
        """World position of road space (s along, d right, dz above the surface)."""
        s, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(d, float))
        f = self.at(s)
        P, R, b = f(self.P), f(self.R), f(self.bank)
        x = P[..., 0] + R[..., 0] * d
        y = P[..., 1] + R[..., 1] * d
        z = P[..., 2] - np.tan(b) * np.clip(d, -EDGE, EDGE) - .018 * np.minimum(np.abs(d), EDGE) + dz
        return np.stack([x, y, z], -1)


def style_weights(rows_s, zones, side, names, blend=26.):
    """Per row weights of every terrain style on one side."""
    W = np.zeros((len(names), len(rows_s)))
    for a, b, st in zones:
        nm = st[side]
        hard = nm in ('tunnel',)
        bl = 1. if hard else blend
        W[names.index(nm)] += smooth01(a - bl / 2, a + bl / 2, rows_s) * (1 - smooth01(b - bl / 2, b + bl / 2, rows_s))
    W[:, 0] = np.where(W[:, 0].sum() < .5, 0, W[:, 0])
    first = names.index(zones[0][2][side])
    last = names.index(zones[-1][2][side])
    tot = W.sum(0)
    W[first] += np.where(rows_s < zones[0][1] - 40, np.clip(1 - tot, 0, 1), 0)
    W[last] += np.where(rows_s > zones[-1][0] + 40, np.clip(1 - tot, 0, 1), 0)
    return W / np.maximum(W.sum(0), 1e-6)


def curve(pts, counts):
    """Profile through control points; counts = columns in each span.  Every value may be an array over rows."""
    X, Z = [], []
    n = max([len(np.atleast_1d(v)) for p in pts for v in p])
    B = [(np.broadcast_to(np.asarray(a, float), n), np.broadcast_to(np.asarray(b, float), n)) for a, b in pts]
    for (x0, z0), (x1, z1), c in zip(B, B[1:], counts):
        for i in range(c):
            t = i / c
            X.append(x0 + (x1 - x0) * t)
            Z.append(z0 + (z1 - z0) * t)
    X.append(B[-1][0])
    Z.append(B[-1][1])
    assert len(X) == KC, len(X)
    return np.stack(X, 1), np.stack(Z, 1)


def grid_normals(P):
    a = np.gradient(P, axis=0)
    b = np.gradient(P, axis=1)
    N = np.cross(b, a)
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    return N


def face_normals(P):
    """Vertex normals from the actual triangles, so a folded corner can never point into the wall."""
    a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
    N = np.zeros_like(P)
    f = np.cross(c - a, d - b)                     # both triangles of the quad at once
    f = -f
    N[:-1, :-1] += f
    N[1:, :-1] += f
    N[1:, 1:] += f
    N[:-1, 1:] += f
    N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    # anything still at odds with the ground around it takes its neighbours' word for it
    for _ in range(3):
        Q = np.pad(N, ((1, 1), (1, 1), (0, 0)), mode='edge')
        M = Q[2:, 1:-1] + Q[:-2, 1:-1] + Q[1:-1, 2:] + Q[1:-1, :-2]
        M /= np.linalg.norm(M, axis=2, keepdims=True) + 1e-9
        N = np.where((N * M).sum(2, keepdims=True) < .15, M, N)
    return N


def mesh_np(name, P, F, N=None, col=None, uv=None, uv2=None, mat='terrain', origin=None):
    """Build a mesh straight from arrays.  F: (m,4) quads or (m,3) triangles."""
    P = np.asarray(P, np.float32)
    F = np.asarray(F, np.int32)
    o = np.asarray(origin if origin is not None else (P.max(0) + P.min(0)) / 2, float)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set('co', (P - o).astype(np.float32).ravel())
    w = F.shape[1]
    me.loops.add(F.size)
    me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * w)
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', [True] * len(F))
    lv = F.ravel()
    if col is not None:
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        ca.data.foreach_set('color', np.clip(np.asarray(col, np.float32), 0, 1)[lv].ravel())
        me.color_attributes.active_color = ca
    for nm, u in (('surface', uv), ('paint', uv2)):
        if u is not None:
            l = me.uv_layers.new(name=nm)
            q = np.asarray(u, np.float32)[lv].copy()
            q[:, 1] = 1 - q[:, 1]
            l.data.foreach_set('uv', q.ravel())
    m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = o
    if N is not None:
        me.normals_split_custom_set_from_vertices(np.asarray(N, np.float32).tolist())
    return ob


class Soup:
    """Hand-built structure geometry (rails, bridges, tunnels) with kit-style vertex data."""

    def __init__(self):
        self.P, self.F, self.N, self.C, self.U, self.U2, self.n = [], [], [], [], [], [], 0

    def add(self, P, F, N, mat, ao=1., glow=None):
        P = np.asarray(P, float).reshape(-1, 3)
        F = np.asarray(F, int).reshape(-1, 4)
        hx, met, rough, emit, ch = PAL[mat]
        m = len(P)
        self.P.append(P)
        self.F.append(F + self.n)
        self.N.append(np.broadcast_to(np.asarray(N, float), (m, 3)))
        c = np.ones((m, 4))
        c[:, :3] = hexrgb(hx)
        c[:, 3] = ao
        self.C.append(c)
        self.U.append(np.tile([rough, met if not emit else 2 + emit], (m, 1)))
        self.U2.append(np.tile([ch, 0.], (m, 1)))
        self.n += m

    def strip(self, A, B, N, mat, ao=1., aob=None):
        """Quad strip between two polylines (n,3)."""
        n = len(A)
        P = np.empty((2 * n, 3))
        P[0::2], P[1::2] = A, B
        i = np.arange(n - 1) * 2
        F = np.stack([i, i + 1, i + 3, i + 2], 1)
        NN = np.empty((2 * n, 3))
        NN[0::2], NN[1::2] = N, N
        a = np.empty(2 * n)
        a[0::2], a[1::2] = ao, ao if aob is None else aob
        self.add(P, F, NN, mat, a)

    def profile(self, lines, mat, ao=None, flat=False, flipn=False):
        """Skin several polylines (k, n, 3) running along the road; normals from the section."""
        L = np.asarray(lines, float)
        k, n = L.shape[:2]
        T = np.gradient(L, axis=1)
        ao = [1.] * k if ao is None else ao
        for j in range(k - 1):
            sec = L[j + 1] - L[j]
            N = np.cross(T[j], sec)
            N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            if flipn:
                N = -N
            self.strip(L[j], L[j + 1], N, mat, ao[j], ao[j + 1])

    def box(self, c, ax, ay, az, hx, hy, hz, mat, ao=1.):
        """Oriented boxes: c (n,3), axes (n,3), half sizes."""
        c, ax, ay, az = (np.atleast_2d(np.asarray(v, float)) for v in (c, ax, ay, az))
        n = len(c)
        ax, ay, az = (np.broadcast_to(v, (n, 3)) for v in (ax, ay, az))
        hx, hy, hz = (np.broadcast_to(np.asarray(v, float), n)[:, None] for v in (hx, hy, hz))
        for N, U, W, h, hu, hw in ((ax, ay, az, hx, hy, hz), (-ax, az, ay, hx, hz, hy), (ay, az, ax, hy, hz, hx), (-ay, ax, az, hy, hx, hz), (az, ax, ay, hz, hx, hy), (-az, ay, ax, hz, hy, hx)):
            o = c + N * h
            P = np.stack([o - U * hu - W * hw, o + U * hu - W * hw, o + U * hu + W * hw, o - U * hu + W * hw], 1)
            F = np.arange(n * 4).reshape(n, 4)
            self.add(P.reshape(-1, 3), F, np.repeat(N, 4, 0), mat, ao)

    def tube(self, A, r, mat, seg=5):
        """Round bar along polylines A: (m, n, 3)."""
        A = np.asarray(A, float)
        if A.ndim == 2:
            A = A[None]
        for L in A:
            T = np.gradient(L, axis=0)
            T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
            up = np.tile([0, 0, 1.], (len(L), 1))
            up[np.abs(T[:, 2]) > .95] = (1, 0, 0)
            x = np.cross(T, up)
            x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-9
            y = np.cross(x, T)
            n = len(L)
            P, N = [], []
            for k in range(seg):
                a = 2 * pi * k / seg
                d = x * cos(a) + y * sin(a)
                P.append(L + d * r)
                N.append(d)
            P, N = np.stack(P, 1).reshape(-1, 3), np.stack(N, 1).reshape(-1, 3)
            F = []
            for i in range(n - 1):
                for k in range(seg):
                    F.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
            self.add(P, F, N, mat)

    def build(self, name, chunk_of=None):
        """One mesh, or one per chunk when chunk_of maps positions to chunk ids."""
        if not self.P:
            return []
        P, F, N, C, U, U2 = np.concatenate(self.P), np.concatenate(self.F), np.concatenate(self.N), np.concatenate(self.C), np.concatenate(self.U), np.concatenate(self.U2)
        # make winding agree with the stored normals
        fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        bad = (fn * N[F].mean(1)).sum(1) < 0
        F[bad] = F[bad][:, ::-1]
        if chunk_of is None:
            return [mesh_np(name, P, F, N, C, U, U2, 'struct')]
        cid = chunk_of(P[F].mean(1))
        out = []
        for c in np.unique(cid):
            f = F[cid == c]
            u, inv = np.unique(f, return_inverse=True)
            out.append(mesh_np(f'{name}_{c:03d}', P[u], inv.reshape(-1, 4), N[u], C[u], U[u], U2[u], 'struct'))
        return out
