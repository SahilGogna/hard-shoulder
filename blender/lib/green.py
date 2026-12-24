"""Foliage and rock builders.  Every leaf is a polygon."""
from kit import *

LEAF = {
    'leaf_pine1': '#4E6B32', 'leaf_pine2': '#5F7D38', 'leaf_pine3': '#3E5829', 'leaf_pine4': '#7A8F45',
    'leaf_cyp1': '#33502E', 'leaf_cyp2': '#416238', 'leaf_cyp3': '#294326',
    'leaf_bush1': '#6A7B3A', 'leaf_bush2': '#82904A', 'leaf_bush3': '#556530', 'leaf_olive': '#8C9468',
    'leaf_gr1': '#B79E55', 'leaf_gr2': '#9A8E48', 'leaf_gr3': '#C9B067', 'leaf_gr4': '#7F8A3F',
    'leaf_dry1': '#B59B62', 'leaf_dry2': '#9C8150', 'leaf_dry3': '#CDB57C', 'leaf_sage': '#8E9272',
    'leaf_fl1': '#E8743B', 'leaf_fl2': '#E9C23F', 'leaf_fl3': '#D9628B', 'leaf_fl4': '#F1EAD8',
    'leaf_fir1': '#2F4A35', 'leaf_fir2': '#3B5A3F', 'leaf_fir3': '#26402E',
    'leaf_snow': '#E9F0F6', 'leaf_agave': '#7C9276', 'leaf_agave2': '#94A789', 'leaf_joshua': '#76834C', 'leaf_joshua2': '#5F6C3C',
    'leaf_city1': '#3E5A34', 'leaf_city2': '#4E6C3C',
}
for k, v in LEAF.items():
    define(k, v, 0, .72 if 'snow' not in k else .55)
define('bark', '#6B5442', 0, .92)
define('bark_dk', '#4A3A30', 0, .92)
define('bark_gr', '#7D7268', 0, .92)


class Leaves:
    """Collects leaf polygons with their shading normals, one mesh at the end."""

    def __init__(self, mats):
        self.v, self.f, self.n, self.m, self.mats = [], [], [], [], mats

    def add(self, pts, faces, nrm, mat):
        b = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.n += [tuple(n) for n in (nrm if hasattr(nrm[0], '__len__') else [nrm] * len(pts))]
        self.f += [tuple(b + i for i in f) for f in faces]
        self.m += [mat % len(self.mats)] * len(faces)

    def blade(self, p, d, side, L, w, nrm, mat, bend=.0, down=V((0, 0, -1)), seg=2):
        """Pointed leaf: quad strip that tapers to a tip."""
        d, side = V(d).normalized(), V(side).normalized()
        P = []
        for k in range(seg + 1):
            t = k / seg
            c = V(p) + d * L * t + down * bend * L * t * t
            ww = w * (1 - t) ** .7 if k else w * .7
            if k == seg:
                P.append(c)
            else:
                P += [c - side * ww / 2, c + side * ww / 2]
        F = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(seg - 1)] + [(2 * seg - 2, 2 * seg - 1, 2 * seg)]
        self.add(P, F, nrm, mat)

    def rhomb(self, p, d, side, L, w, nrm, mat, fold=.12):
        d, side = V(d).normalized(), V(side).normalized()
        up = d.cross(side)
        p = V(p)
        self.add([p, p + d * L * .45 - side * w / 2 + up * fold * w, p + d * L, p + d * L * .45 + side * w / 2 + up * fold * w], [(0, 1, 2), (0, 2, 3)], nrm, mat)

    def build(self, name='leaves'):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for n in self.mats:
            me.materials.append(M(n))
        me.polygons.foreach_set('material_index', self.m)
        at = me.attributes.new('sdf_n', 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', np.array(self.n, dtype=np.float32).ravel())
        me.update()
        return link(me, name, None)


def rnd(a=0., b=1.):
    return random.uniform(a, b)


def rdir():
    while True:
        v = V((rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)))
        if .05 < v.length < 1:
            return v.normalized()


def clump(L, c, r, n, size, mats=(0, 1, 2), flat=.8, up=.35, shell=.55, width=.42):
    """A ball of leaves whose shading follows the ball, not each leaf."""
    c = V(c)
    r = V(r) if hasattr(r, '__len__') else V((r, r, r))
    for _ in range(n):
        d = rdir()
        k = shell + (1 - shell) * sqrt(rnd())
        p = c + V((d.x * r.x, d.y * r.y, d.z * r.z)) * k
        out = (d + V((0, 0, up)) + rdir() * .55).normalized()
        s = out.cross(rdir()).normalized()
        nrm = (V((d.x / r.x, d.y / r.y, d.z / r.z)).normalized() + V((0, 0, .25))).normalized()
        L.rhomb(p, out, s, size * rnd(.7, 1.25), size * width * rnd(.8, 1.2), nrm, random.choice(mats))


def join_tree(obs, name, angle=40):
    """Join and restore the leaf shading normals."""
    for o in obs:
        apply(o)
        for a in ('sdf_n', 'room'):
            if a not in o.data.attributes:
                o.data.attributes.new(a, 'FLOAT_VECTOR', 'POINT')
    ob = join(obs, name, angle, weighted=False)
    me = ob.data
    N = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.attributes['sdf_n'].data.foreach_get('vector', N)
    N = N.reshape(-1, 3)
    lv = np.empty(len(me.loops), dtype=np.int32)
    me.loops.foreach_get('vertex_index', lv)
    cn = np.empty(len(me.loops) * 3, dtype=np.float32)
    me.corner_normals.foreach_get('vector', cn)
    cn = cn.reshape(-1, 3)
    has = np.linalg.norm(N[lv], axis=1) > .5
    cn[has] = N[lv][has]
    me.normals_split_custom_set(cn.tolist())
    me.attributes.remove(me.attributes['sdf_n'])
    return ob


def trunk(pts, radii, mat='bark', segs=9, n=5):
    ob = sweep(pts, radii, mat, segs, n, caps=False)
    for i, v in enumerate(ob.data.vertices):   # knots and ridges
        a = i % segs
        v.co += V((sin(a * 2.6 + i * .13), cos(a * 1.9 + i * .11), 0)) * radii[0] * .07
    return ob


# --------------------------------------------------------------------------------------- plants
def pine_umbrella(q, seed):
    random.seed(seed)
    H = rnd(8.0, 11.0)
    lean = V((rnd(-1.6, 1.6), rnd(-1.2, 1.2), 0))
    top = V((lean.x, lean.y, H * .66))
    trunk([(0, 0, -.4), (lean.x * .1, lean.y * .05, H * .2), (lean.x * .6, lean.y * .5, H * .44), top], [.34, .27, .22, .17], 'bark', 9 if q else 5, 5 if q else 1)
    L = Leaves(['leaf_pine1', 'leaf_pine2', 'leaf_pine3', 'leaf_pine4'])
    n = 9
    for k in range(n):
        a = k * 2.4 + rnd(-.3, .3)
        R = 0 if k == 0 else rnd(1.7, 3.1)
        c = top + V((R * cos(a), R * sin(a), H * .20 + rnd(-.35, .45) - R * .10))
        if q or k % 3 == 0:
            m = top.lerp(c, .55) + V((0, 0, -.45))
            trunk([top - V((0, 0, .5)), m, c - V((0, 0, .1))], [.13, .09, .05], 'bark', 6 if q else 4, 4 if q else 1)
        rr = V((rnd(1.35, 1.9), rnd(1.35, 1.9), rnd(.62, .85)))
        if q:
            clump(L, c, rr, 150, .46, (0, 1, 1, 2, 3), up=.7, width=.34)
        else:
            clump(L, c, rr, 26, 1.10, (0, 1, 2, 3), up=.4, width=.62)
    L.build()


def cypress(q, seed):
    random.seed(seed)
    H, R = rnd(7.5, 10.5), rnd(.80, 1.05)
    trunk([(0, 0, -.3), (0, 0, H * .3)], [.16, .12], 'bark_gr', 7 if q else 4, 0)
    L = Leaves(['leaf_cyp1', 'leaf_cyp2', 'leaf_cyp3'])
    n = 1150 if q else 170
    for i in range(n):
        t = (i + rnd()) / n
        a = i * 2.399
        prof = (1 - t) ** .62 * min(1, (t + .03) * 7) ** .5
        r = R * prof * rnd(.78, 1.06) * (1 + .16 * sin(a * 3 + t * 9))
        p = V((r * cos(a), r * sin(a), .45 + t * (H - .7)))
        out = V((cos(a), sin(a), 0))
        d = (V((0, 0, 1)) + out * .42 + rdir() * .22).normalized()
        L.rhomb(p, d, out.cross(V((0, 0, 1))) + rdir() * .4, (.62 if q else 1.5) * rnd(.8, 1.2), (.20 if q else .62), (out + V((0, 0, .3))).normalized(), random.choice((0, 0, 1, 2)))
    L.build()


def bush(q, seed, mats, R=.9, size=.24, H=.75):
    random.seed(seed)
    L = Leaves(mats)
    for k in range(4 if q else 2):
        a = k * 2.1 + rnd()
        c = V((cos(a) * R * .45, sin(a) * R * .45, R * H * .45 * rnd(.8, 1.2)))
        clump(L, c, (R * .70, R * .70, R * H * .66), 175 if q else 24, size if q else size * 2.4, range(len(mats)), up=.5, width=.56, shell=.42)
    if q:
        for k in range(5):
            a = k * 1.3
            trunk([(0, 0, -.1), (cos(a) * R * .35, sin(a) * R * .35, R * .5)], [.03, .015], 'bark_dk', 4, 0)
    L.build()


def grass(q, seed, mats, h=.55, n=30, spread=.30, flowers=None):
    random.seed(seed)
    L = Leaves(mats + (flowers or []))
    for k in range(n if q else 9):
        a, r = rnd(0, 2 * pi), spread * sqrt(rnd())
        p = V((r * cos(a), r * sin(a), -.03))
        out = V((cos(a), sin(a), 0))
        d = (V((0, 0, 1)) + out * rnd(.1, .55) + rdir() * .15).normalized()
        hh = h * rnd(.55, 1.15)
        L.blade(p, d, out.cross(V((0, 0, 1))) + rdir() * .5, hh, (.026 if q else .065) * (1 + h), (V((0, 0, 1)) + out * .35).normalized(), random.randrange(len(mats)), rnd(.05, .35), out * .7 - V((0, 0, .5)), 2 if q else 1)
    if flowers and q:
        for k in range(7):
            a, r = rnd(0, 2 * pi), spread * 1.1 * sqrt(rnd())
            c = V((r * cos(a), r * sin(a), h * rnd(.55, .95)))
            L.blade(c - V((0, 0, c.z)), V((0, 0, 1)), V((1, 0, 0)), c.z, .010, (0, 0, 1), 0, 0, seg=1)
            m = len(mats) + random.randrange(len(flowers))
            for j in range(5):
                b = 2 * pi * j / 5 + k
                e = V((cos(b), sin(b), .45))
                L.rhomb(c, e, V((-sin(b), cos(b), 0)), .055, .040, (e + V((0, 0, 1))).normalized(), m)
    L.build()


def agave(q, seed):
    random.seed(seed)
    L = Leaves(['leaf_agave', 'leaf_agave2'])
    n = 30 if q else 12
    for k in range(n):
        a, t = k * 2.399, k / n
        out = V((cos(a), sin(a), 0))
        el = .15 + 1.25 * t
        d = out * cos(el) + V((0, 0, sin(el)))
        s = V((-sin(a), cos(a), 0))
        ln = 1.05 * (1 - .35 * t)
        p = V((0, 0, .06 + .12 * t)) + out * .07
        up = d.cross(s) * -1
        W = .15
        P = []
        for u, w in ((0, .7), (.35, 1), (.7, .62)):
            c = p + d * ln * u + V((0, 0, -.10 * u * u))
            P += [c - s * W * w / 2 + up * .035, c - up * .03, c + s * W * w / 2 + up * .035]
        P.append(p + d * ln - V((0, 0, .08)))
        F = []
        for i in (0, 3):
            F += [(i, i + 1, i + 4, i + 3), (i + 1, i + 2, i + 5, i + 4)]
        F += [(6, 7, 9), (7, 8, 9)]
        L.add(P, F, (up + V((0, 0, .5))).normalized(), k)
    L.build()


def fir(q, seed, snow=True, H=None):
    """Conifer with drooping boughs; snow is a second layer of geometry on top."""
    random.seed(seed)
    H = H or rnd(9, 13)
    R = H * rnd(.19, .24)
    trunk([(0, 0, -.4), (rnd(-.1, .1), rnd(-.1, .1), H * .5), (0, 0, H * .97)], [.24, .15, .03], 'bark_dk', 7 if q else 4, 3 if q else 0)
    L = Leaves(['leaf_fir1', 'leaf_fir2', 'leaf_fir3', 'leaf_snow'])
    layers = 13 if q else 7
    for i in range(layers):
        t = i / (layers - 1)
        z = H * (.12 + .855 * t)
        r = R * (1 - t) ** .85 + .30
        nb = (8 if q else 5) if t < .8 else 6
        for k in range(nb):
            a = 2 * pi * (k + rnd(-.25, .25)) / nb + i * 1.3
            out = V((cos(a), sin(a), 0))
            s = V((-sin(a), cos(a), 0))
            rr = r * rnd(.8, 1.12)
            W = rr * (.52 if q else .95)
            droop = -.30 - .25 * (1 - t) + rnd(-.08, .08)
            if q:
                prof = ((0, .10), (.26, .62), (.36, .40), (.62, 1.0), (.72, .56), (1.0, .0))
            else:
                prof = ((0, .2), (.5, 1.), (1., 0))
            up = V((0, 0, 1))
            P, S = [], []
            for u, w in prof:
                c = V((0, 0, z)) + out * rr * u + up * (droop * rr * u * u + .10 * rr * u)
                sag = up * -.10 * W * w
                P += [c - s * W * w / 2 + sag, c, c + s * W * w / 2 + sag]
            m = len(prof)
            F = []
            for j in range(m - 1):
                b = 3 * j
                F += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
            N = (out * .75 + up * .7).normalized()
            L.add(P, F, N, random.randrange(3))
            if snow and (q or k % 2 == 0):
                Q = [p + up * .07 + (P[3 * (j // 3) + 1] - p) * .30 for j, p in enumerate(P)]
                L.add(Q, F, (up + out * .25).normalized(), 3)
    L.build()


def joshua(q, seed):
    random.seed(seed)
    L = Leaves(['leaf_joshua', 'leaf_joshua2', 'leaf_dry2'])

    def tuft(c, d, r):
        for k in range(46 if q else 12):
            e = (rdir() + d * .9).normalized()
            L.blade(c + e * r * .1, e, e.cross(rdir()), r * rnd(.8, 1.15), .055 if q else .15, (e + V((0, 0, .3))).normalized(), 0 if rnd() < .55 else 1, .06, seg=1)

    def grow(p, d, ln, r, depth):
        e = p + d * ln
        m = p.lerp(e, .5) + rdir() * ln * .10
        trunk([p, m, e], [r, r * .9, r * .8], 'bark_gr', 7 if q else 4, 3 if q else 0)
        if depth == 0:
            return tuft(e, d, .62)
        for k in range(2 if depth < 2 else 3):
            a = rnd(0, 2 * pi)
            nd = (d * .75 + V((cos(a), sin(a), rnd(.1, .6))) * .8).normalized()
            grow(e, nd, ln * rnd(.55, .8), r * .72, depth - 1)
    grow(V((0, 0, -.2)), V((rnd(-.15, .15), rnd(-.15, .15), 1)).normalized(), 1.7, .22, 2)
    L.build()


define('cactus', '#5E7A48', 0, .62)
define('cactus2', '#6F8B52', 0, .62)


def ribbed(pts, radii, ribs=14, mat='cactus', n=7, dome=True, q=1):
    P = catmull(pts, n if q else 2)
    m = len(P)
    seg = ribs * 2 if q else ribs // 2
    v, f = [], []
    for i in range(m):
        T = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized()
        x = T.orthogonal().normalized() if i == 0 else (x - T * x.dot(T)).normalized()
        y = T.cross(x)
        t = i / (m - 1)
        r = lerp_list(radii, t)
        if dome:
            r *= min(1, sqrt(max(0, 1 - max(0, t - .90) ** 2 / .0102)) + .05)
        for k in range(seg):
            a = 2 * pi * k / seg
            rr = r * (1.0 if k % 2 == 0 else .82) if q else r * .92
            v.append(P[i] + (x * cos(a) + y * sin(a)) * rr)
    for i in range(m - 1):
        for k in range(seg):
            f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    f.append(tuple(range((m - 1) * seg, m * seg)))
    return raw(v, f, mat, True, 'rib')


def saguaro(q, seed):
    random.seed(seed)
    H = rnd(4.6, 6.4)
    ribbed([(0, 0, -.3), (rnd(-.06, .06), 0, H * .5), (rnd(-.1, .1), 0, H)], [.27, .33, .30, .22], 14, 'cactus', 7, True, q)
    a0 = rnd(0, 6)
    for k in range(random.choice((2, 3, 3, 4))):
        a = a0 + k * 2.2
        o = V((cos(a), sin(a), 0))
        z = H * rnd(.32, .52)
        R = rnd(.62, .85)
        ribbed([o * .15 + V((0, 0, z)), o * R * .85 + V((0, 0, z + .02)), o * R + V((0, 0, z + .5)), o * R * 1.02 + V((0, 0, z + rnd(1.2, 2.3)))], [.15, .185, .19, .15], 10, 'cactus2', 6, True, q)


# --------------------------------------------------------------------------------------- rocks
def rock(seed, size=(1, 1, 1), mat='rock', sub=3, cuts=16, rough=.06, strata=0.):
    rs = np.random.RandomState(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    P = np.array([v.co for v in bm.verts])
    for _ in range(cuts):
        n = rs.normal(size=3)
        n /= np.linalg.norm(n)
        d = rs.uniform(.62, .92)
        k = P @ n - d
        P -= np.outer(np.maximum(k, 0) * .96, n)
    if strata:
        z = P[:, 2] * 5.5 + rs.uniform(0, 3)
        P[:, :2] *= (1 + strata * (np.abs(((z + .4 * np.sin(P[:, 0] * 3)) % 1) - .5) * 2 - .5))[:, None]
    nn = np.zeros(len(P))
    for f, a in ((2.1, .6), (4.7, .3), (9.3, .15)):
        for _ in range(3):
            d = rs.normal(size=3)
            nn += a * np.sin(P @ d * f + rs.uniform(0, 6))
    P *= (1 + rough * nn)[:, None]
    P *= np.array(size)
    for v, p in zip(bm.verts, P):
        v.co = p
    return from_bm(bm, mat, True, 'rock')
