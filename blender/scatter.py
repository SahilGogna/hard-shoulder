"""Places every prop on a finished track and writes the game's binary level file."""
from land import *

SETS = {}
for st, names in (('common', 'lamp_hwy pole_wood delin cone barrel chevron chevron_l sign_speed sign_curve sign_shoulder arch_finish arch_start bb_burger bb_tooth bb_law crowd_barrier fan_a fan_b fan_c fan_d fan_e fan_f'),
                  ('coast', 'pine_a pine_b cypress_a cypress_b bush_a bush_b grass_a grass_b flower_a flower_b agave rock_a rock_b rock_c stack_a stack_b house_a house_b house_c lighthouse boat gantry_coast'),
                  ('desert', 'saguaro_a saguaro_b joshua shrub_dry sage grass_dry rred_a rred_b rred_c hoodoo_a hoodoo_b arch_rock motel gas_station water_tower pumpjack windpump wreck gantry_desert'),
                  ('city', 'bld_a bld_b bld_c bld_d bld_e bld_f bld_g bld_h tower_a tower_b tower_c tower_d neon_a neon_b neon_c lamp_city crane containers_a containers_b ferris bollard citytree gantry_city'),
                  ('snow', 'fir_a fir_b fir_c fir_d srock_a srock_b srock_c cabin inn lift_pylon lift_chair snow_pole gantry_snow')):
    for n in names.split():
        SETS[n] = st
LOWS = {'pine_a', 'pine_b', 'cypress_a', 'cypress_b', 'bush_a', 'bush_b', 'grass_a', 'grass_b', 'flower_a', 'flower_b', 'agave', 'saguaro_a', 'saguaro_b', 'joshua', 'shrub_dry', 'sage', 'grass_dry', 'fir_a', 'fir_b', 'fir_c', 'fir_d', 'citytree'}
# solid footprint: half size along the road, half size across, and height
SOLID = dict(lamp_hwy=(.2, .2, 9), pole_wood=(.2, .2, 9), sign_speed=(.1, .1, 3), sign_curve=(.1, .1, 3), sign_shoulder=(.15, .8, 3), lamp_city=(.2, .2, 7), pine_a=(.35, .35, 9), pine_b=(.35, .35, 9), cypress_a=(.45, .45, 9), cypress_b=(.45, .45, 9), agave=(.5, .5, .6),
             rock_a=(.8, .8, 1), rock_b=(.8, .8, 1), rock_c=(.8, .8, 1), saguaro_a=(.35, .35, 6), saguaro_b=(.35, .35, 6), joshua=(.35, .35, 4), rred_a=(.8, .8, 1), rred_b=(.8, .8, 1), rred_c=(.8, .8, 1), hoodoo_a=(1.8, 1.8, 9), hoodoo_b=(1.8, 1.8, 9), wreck=(2.1, 1., 1.3), windpump=(1.2, 1.2, 9), pumpjack=(3, 1.2, 4),
             fir_a=(.35, .35, 9), fir_b=(.35, .35, 9), fir_c=(.3, .3, 6), fir_d=(.35, .35, 9), srock_a=(.8, .8, 1), srock_b=(.8, .8, 1), srock_c=(1.1, .9, 1), containers_a=(4, 6, 8), containers_b=(4, 6, 8), house_a=(4.4, 4, 7), house_b=(3.7, 4, 7), house_c=(5.9, 3.6, 5), neon_a=(.9, .4, 9), neon_b=(.9, .4, 9), neon_c=(.9, .4, 9), lift_pylon=(.6, .6, 12))


class Scatter:
    def __init__(self, road, rs, nr, nch, ST, TN, XX, WT, NAMES, height, tree, sun, seed, limit):
        self.__dict__.update(road=road, rs=rs, nr=nr, nch=nch, ST=ST, TN=TN, XX=XX, WT=WT, NAMES=NAMES, height=height, tree=tree, sun=sun, limit=limit)
        self.R = np.random.RandomState(seed)
        self.inst = {}
        self.solid = []
        self.keep = []      # reserved rectangles (side, s0, s1, x0, x1)
        self.lamps = []
        self.loose = []
        self.parked = []

    # ---- finding the ground
    def ground(self, side, s, x):
        """Point and normal on the roadside strip, x metres out from the paved edge."""
        i = min(max(s / ROW, 0), self.nr - 1.001)
        a = int(i)
        t = i - a
        X = self.XX[side][a]
        c = min(max(int(np.searchsorted(X, x)) - 1, 0), KC - 2)
        u = min(max((x - X[c]) / (X[c + 1] - X[c] + 1e-6), 0), 1)
        P = self.ST[side]
        p = (P[a, c] * (1 - u) + P[a, c + 1] * u) * (1 - t) + (P[a + 1, c] * (1 - u) + P[a + 1, c + 1] * u) * t
        return p, self.TN[side][a, c if u < .5 else c + 1]

    def weight(self, side, s, styles):
        i = min(int(s / ROW), self.nr - 1)
        return sum(self.WT[side][self.NAMES.index(q)][i] for q in styles)

    def free(self, side, s, x, r=0.):
        for sd, a, b, c, d in self.keep:
            if sd == side and a - r < s < b + r and c - r < x < d + r:
                return False
        return True

    def reserve(self, side, a, b, c, d):
        self.keep.append((side, a, b, c, d))

    def th(self, s):
        return float(self.road.at(np.array([s]))(self.road.th)[0])

    # ---- putting things down
    def put(self, model, p, yaw, scale=1., s=None, d=None, tint=None, solid=True, far=False):
        sc = (scale,) * 3 if np.isscalar(scale) else scale
        self.inst.setdefault(model + ('@' if far and model in LOWS else ''), []).append((float(p[0]), float(p[1]), float(p[2]), yaw, *sc, self.R.random_sample() if tint is None else tint, -1. if s is None else s))
        if solid and s is not None and d is not None and model in SOLID and abs(d) < 26:
            a, b, h = SOLID[model]
            self.solid.append((s, d, a * sc[0], b * sc[1], h * sc[2]))

    def side_put(self, model, side, s, x, face='road', scale=1., sink=.0, yaw=0., **k):
        p, n = self.ground(side, s, x)
        th = self.th(s)
        phi = {'road': th + (-pi / 2 if side else pi / 2), 'front': th, 'back': th + pi, 'arm': th if side else th + pi}.get(face, 0) + yaw
        self.put(model, p - (0, 0, sink), phi, scale, s, (1 if side else -1) * (EDGE + x), **k)
        return p

    def strew(self, models, per100, xr, sr, styles, nz=.8, p=1.4, clump=0., cf=.02, sink=.05, zmin=-1e9, zone=None, sq=0., keepr=1.):
        """Random planting.  per100 = plants per 100 m of road per side."""
        L = self.road.L
        a0, b0 = zone or (0, L)
        for side in (0, 1):
            n = int((b0 - a0) / 100 * per100)
            S = self.R.uniform(a0, min(b0, L - 5), n)
            U = self.R.random_sample(n)
            Q = self.R.random_sample((n, 5))
            cl = noise2(S * cf, U * 6 + side * 40, 77) if clump else None
            for i in range(n):
                if Q[i, 0] > self.weight(side, S[i], styles):
                    continue
                if clump and cl[i] < clump - .6 * Q[i, 4]:
                    continue
                x = xr[0] + (xr[1] - xr[0]) * U[i] ** p
                if not self.free(side, S[i], x, keepr):
                    continue
                g, nn = self.ground(side, S[i], x)
                if nn[2] < nz or g[2] < zmin:
                    continue
                m = models[int(Q[i, 1] * len(models)) % len(models)]
                if 'rock' in m or 'rred' in m:      # a ledge on a cliff is not a place for a boulder
                    lo, hi = self.ground(side, S[i], max(x - 1.8, 0))[0], self.ground(side, S[i], x + 1.8)[0]
                    if abs(hi[2] - lo[2]) > 1.7:
                        continue
                sc = sr[0] + (sr[1] - sr[0]) * Q[i, 2] ** 1.5
                self.put(m, g - (0, 0, sink * sc), Q[i, 3] * 2 * pi, (sc, sc, sc * (1 + sq * (Q[i, 4] - .5))), S[i], (1 if side else -1) * (EDGE + x))

    def forest(self, models, n, dr, sr, ok, nz=.75, cl=(.006, -.1), seed=5):
        """Planting out beyond the strips, uniformly by area."""
        L = self.road.L
        S = self.R.uniform(10, L - 10, n)
        D = (dr[0] + (dr[1] - dr[0]) * self.R.random_sample(n) ** 1.15) * np.where(self.R.random_sample(n) < .5, -1, 1)
        f = self.road.at(S)
        XY = f(self.road.P)[:, :2] + f(self.road.R) * D[:, None]
        z, s2, d2, end = self.height(XY)
        zx = self.height(XY + (4, 0))[0]
        zy = self.height(XY + (0, 4))[0]
        n_z = 1 / np.sqrt(1 + ((zx - z) / 4) ** 2 + ((zy - z) / 4) ** 2)
        c = fbm(XY[:, 0], XY[:, 1], cl[0], 3, seed)
        Q = self.R.random_sample((n, 3))
        for i in np.nonzero((np.abs(d2) > dr[0] - 6) & ~end & (n_z > nz) & (c > cl[1]) & ok(z, d2, s2))[0]:
            sc = sr[0] + (sr[1] - sr[0]) * Q[i, 1]
            self.put(models[int(Q[i, 0] * len(models)) % len(models)], (XY[i, 0], XY[i, 1], z[i] - .5 * sc), Q[i, 2] * 6.28, sc, s2[i], far=True)

    def lamp(self, s, d, z, power=1.):
        self.lamps.append((float(s), float(d), float(z), float(power)))


# ======================================================================================== shared roadside furniture
def furniture(sc, C, name, limit_kind, tun):
    road, rs, nr = sc.road, sc.rs, sc.nr
    L = road.L
    NM = sc.NAMES
    paved = ('street', 'dock', 'bridge', 'tunnel')
    for side in (0, 1):
        sg = 1 if side else -1
        for s in np.arange(40, L - 40, 40.):
            i = min(int(s / ROW), nr - 1)
            if limit_kind[side][i] or sc.weight(side, s, paved) > .1 or tun[i]:
                continue
            sc.side_put('snow_pole' if name == 'widow' else 'delin', side, s, .75, 'front' if side else 'back', solid=False)
    # chevrons round the outside of tight bends
    k = np.interp(rs, road.s, road.k)
    i = 0
    n_bend = 0
    while i < nr:
        if abs(k[i]) > 1 / 300:
            j = i
            while j < nr - 1 and abs(k[j]) > 1 / 300 and np.sign(k[j]) == np.sign(k[i]):
                j += 1
            left = k[i] > 0
            side = 1 if left else 0
            s0, s1 = rs[i], rs[j]
            if s1 - s0 > 50 and s0 > 250:
                n_bend += 1
                mid = (s0 + s1) / 2
                hard = np.abs(k[i:j]).max() > 1 / 215
                for s in np.arange(s0 + 10, s1 + 14, 17. if hard else 26.):
                    if s >= L - 10:
                        break
                    q = min(int(s / ROW), nr - 1)
                    if tun[q] or sc.weight(side, s, ('tunnel',)) > .05:
                        continue
                    lk = limit_kind[side][q]
                    x = 1.15 if lk == 2 else 1.6 if not lk else 1.35
                    p = road.point(np.array([s]), np.array([(1 if side else -1) * (EDGE + x)]))[0]
                    g, _ = sc.ground(side, s, x)
                    if lk == 1 and sc.weight(side, s, ('rise', 'canyon')) < .5 and name != 'mercy':
                        continue
                    z = p[2] - .05 if (name == 'mercy' or lk == 2) else g[2]
                    up = .55 if lk == 2 else 0
                    sc.put('chevron_l' if left else 'chevron', (p[0], p[1], z + up), sc.th(s) + (.45 if left else -.45), 1.15, s, (1 if side else -1) * (EDGE + x))
                sx = s0 - 75
                if sx > 60 and limit_kind[1][int(sx / ROW)] != 1 and sc.weight(1, sx, paved) < .1:
                    sc.side_put('sign_curve', 1, sx, 1.5, 'front')
            i = j
        i += 1
    # things you read at 200 km/h
    r = sc.R
    k2 = 0
    for s in np.arange(260, L - 300, 690.):
        s = s + r.uniform(-60, 60)
        for t in range(8):
            q = min(int(s / ROW), nr - 1)
            if limit_kind[1][q] != 1 and sc.weight(1, s, paved) < .05 and abs(k[q]) < 1 / 500:
                sc.side_put(('sign_shoulder', 'sign_speed')[k2 % 2], 1, s, 1.9, 'front')
                k2 += 1
                break
            s += 24
    # start and finish
    for m, s in (('arch_start', C['start']), ('arch_finish', C['finish'])):
        p = road.point(np.array([s]), np.array([0.]))[0]
        sc.put(m, p, sc.th(s))
        for d in (-11.1, 11.1):
            sc.solid.append((s, d, .6, .8, 9))
        for side in (0, 1):
            if sc.weight(side, s, ('dock', 'street')) > .5:
                bx, fx, fz = 1.7, 2.4, .14
            else:
                bx, fx, fz = 1.0, 1.9, 0
            for q in np.arange(s - 42 if m == 'arch_finish' else s - 34, s + 46, 2.35):
                g, _ = sc.ground(side, q, bx)
                sc.put('crowd_barrier', g, sc.th(q) + (-pi / 2 if side else pi / 2), 1., q)
                for rw in range(3):
                    if r.random_sample() < (.92, .75, .5)[rw]:
                        fxx = fx + rw * .75 + r.uniform(-.2, .2)
                        qq = q + r.uniform(-.8, .8)
                        g, _ = sc.ground(side, qq, fxx)
                        sc.put('fan_' + 'abcdef'[r.randint(6)], g, sc.th(qq) + (-pi / 2 if side else pi / 2) + r.uniform(-.5, .5) + pi * 0, r.uniform(.92, 1.08), qq)
            sc.reserve(side, s - 48, s + 50, 0, 7)
            sc.limit[side][int((s - 46) / ROW):int((s + 50) / ROW)] = np.minimum(sc.limit[side][int((s - 46) / ROW):int((s + 50) / ROW)], EDGE + bx - .55)
    # gantries
    g = {'saltback': 'gantry_coast', 'kiln': 'gantry_desert', 'mercy': 'gantry_city', 'widow': 'gantry_snow'}[name]
    for s in C.get('gantries', []):
        p = road.point(np.array([s]), np.array([0.]))[0]
        sc.put(g, p, sc.th(s))
        for d in (-11.6, 11.6):
            sc.solid.append((s, d, .5, .5, 9))
            sc.reserve(1 if d > 0 else 0, s - 3, s + 3, 0, 5)
    # hazards living on the hard shoulder: roadworks, breakdowns, dropped cones
    for s, side, kind in C.get('works', []):
        sg = 1 if side else -1
        for i in range(9):
            sc.loose.append(('cone', s + i * 5., sg * (9.3 - min(i, 5) * .5), 0.))
        for i in range(8):
            sc.loose.append(('cone' if i % 3 else 'barrel', s + 45 + i * 8., sg * 6.75, 0.))
        sc.parked.append((kind, s + 72, sg * 8.0, 1 if side else -1))


# ======================================================================================== the four levels
def saltback(sc, C):
    r = sc.R
    # the village in the middle of the run
    names = ['house_a', 'house_b', 'house_c']
    for side in (0, 1):
        s = 3900 + side * 9
        while s < 5270:
            m = names[r.randint(3)]
            half = {'house_a': 4.6, 'house_b': 4., 'house_c': 6.2}[m]
            dep = {'house_a': 4.2, 'house_b': 4.2, 'house_c': 3.9}[m]
            s += half
            x = 5.2 + dep + r.choice([0, 0, 1.5, 4.5])
            if m and r.random_sample() < .88:
                g, _ = sc.ground(side, s, x)
                g2 = min(sc.ground(side, s + a, x + b)[0][2] for a in (-half, half) for b in (-dep, dep))
                sc.put(m, (g[0], g[1], max(g2, g[2] - .7) + .1), sc.th(s) + (-pi / 2 if side else pi / 2) + r.uniform(-.05, .05), 1., s, (1 if side else -1) * (EDGE + x))
                sc.reserve(side, s - half - .6, s + half + .6, x - dep - 2.6, x + dep + 1)
            s += half + r.choice([1.2, 2.5, 5, 9])
        for i in range(70):         # houses climbing behind
            s = r.uniform(3920, 5250)
            x = r.uniform(24, 58)
            if sc.free(side, s, x, 7):
                sc.side_put(names[r.randint(3)], side, s, x, 'road', 1., -.0, r.uniform(-.4, .4), solid=False)
                sc.reserve(side, s - 6, s + 6, x - 5, x + 5)
    for s, x, m, side in ((640, 13, 'bb_burger', 0), (2000, 17, 'bb_tooth', 0), (3700, 0, None, 0), (5480, 9, 'bb_law', 0), (6100, 9, 'bb_burger', 0), (8120, 9, 'bb_tooth', 0)):
        if m and sc.weight(side, s, ('plain',)) > .4:
            sc.side_put(m, side, s, x, 'front', 1., 0., .28 if side == 0 else -.28)
            sc.solid.append((s, (1 if side else -1) * (EDGE + x), 1.2, 5, 9))
            sc.reserve(side, s - 5, s + 5, x - 7, x + 7)
    for s in (330, 1700, 5000):
        sc.side_put(('house_c', 'house_a', 'house_b')[int(s) % 3], 0, s, 30, 'road', solid=False)
        sc.reserve(0, s - 7, s + 7, 24, 36)
    for s in list(np.arange(5330, 6480, 52.)) + list(np.arange(110, 440, 52.)):
        sc.side_put('lamp_hwy', 1, s, 1.5, 'arm')
    # sea: stacks, boats, the lighthouse
    for s, d, m, q in ((560, 150, 'stack_b', 1.2), (820, 96, 'stack_a', 1.), (900, 170, 'stack_b', 1.), (1100, 130, 'stack_a', 1.3), (1780, 120, 'stack_b', 1.), (1900, 190, 'stack_a', 1.6), (2120, 105, 'stack_a', .9), (2360, 165, 'stack_b', 1.4), (2560, 110, 'stack_a', 1.1),
                       (2980, 190, 'stack_b', 1.3), (3260, 150, 'stack_a', 1.4), (3480, -170, 'stack_b', 1.2), (3640, 230, 'stack_b', 1.5), (6620, 150, 'stack_b', 1.), (6800, 100, 'stack_a', 1.), (7060, 180, 'stack_b', 1.5), (7300, 120, 'stack_a', 1.2), (7560, 160, 'stack_b', 1.1), (8080, 130, 'stack_a', 1.2), (8330, 180, 'stack_b', 1.4)):
        p = sc.road.point(np.array([s * 1.]), np.array([d * 1.]))[0]
        z, _, dd, _ = sc.height(p[None, :2])
        if z[0] < 2 and abs(dd[0]) > 74:
            sc.put(m, (p[0], p[1], -1.5), r.uniform(0, 6.28), q)
    for s, d in ((700, 260), (1500, 330), (1990, 280), (2300, 330), (2450, 250), (2750, 420), (3200, 300), (3300, -230), (3550, 340), (3700, -300), (5500, 210), (5650, 150), (5900, 240), (6050, 170), (6300, 260), (6900, 330), (7200, 290), (7600, 350), (8500, 200), (8700, 240), (8900, 180)):
        p = sc.road.point(np.array([s * 1.]), np.array([d * 1.]))[0]
        z, _, dd, _ = sc.height(p[None, :2])
        if z[0] < -2 and abs(dd[0]) > 74:
            sc.put('boat', (p[0], p[1], 0.), r.uniform(0, 6.28), r.uniform(1.0, 1.5))
    s, d, rad_, h_ = C['isles'][0]
    p = sc.road.point(np.array([s * 1.]), np.array([d * 1.]))[0]
    z = sc.height(p[None, :2])[0][0]
    sc.put('lighthouse', (p[0], p[1], z - .6), sc.th(s) + 1.2, 1.15)
    for i in range(16):
        a = r.uniform(0, 6.28)
        q = p[:2] + np.array([cos(a), sin(a)]) * r.uniform(24, 60)
        z = sc.height(q[None])[0][0]
        sc.put('rock_' + 'abc'[r.randint(3)], (q[0], q[1], z), a, r.uniform(2, 5))
    # planting
    land = ('plain', 'rise')
    sc.strew(['pine_a', 'pine_b'], 3.2, (5.5, 56), (.75, 1.25), ('plain',), .86, 1.1, .05, .012, .3, 2.5)
    sc.strew(['pine_a', 'pine_b'], 5.5, (13, 58), (.7, 1.15), ('rise',), .75, 1., .0, .012, .4, 2.5)
    sc.strew(['cypress_a', 'cypress_b'], 2.2, (4.5, 45), (.7, 1.2), ('plain',), .86, 1.5, .25, .02, .2, 2.5)
    sc.strew(['bush_a', 'bush_b'], 17, (2.6, 58), (.6, 1.5), land, .72, 1.6, .0, .02, .1, 2.5)
    sc.strew(['bush_a', 'bush_b'], 9, (2.2, 9), (.5, 1.1), ('drop',), .35, 1., .0, .03, .15, 3)
    sc.strew(['agave'], 2.4, (2.8, 26), (.7, 1.4), land, .75, 1.6, .1, .03, .05, 3)
    sc.strew(['rock_a', 'rock_b', 'rock_c'], 5, (3.0, 50), (.4, 1.7), land + ('beach',), .78, 1.6, .0, .02, .25)
    sc.strew(['rock_a', 'rock_b', 'rock_c'], 8, (22, 44), (.8, 3.2), ('drop', 'beach'), .7, 1., .1, .03, .5)
    sc.strew(['grass_a', 'grass_b', 'grass_a', 'grass_a', 'flower_a'], 430, (.7, 17), (.45, 1.15), ('plain', 'rise', 'beach'), .7, 1.7, -.3, .05, .03, 2.6)
    sc.strew(['grass_b', 'grass_a', 'flower_b'], 150, (.7, 3.4), (.5, 1.1), ('drop',), .5, 1., -.3, .05, .03, 3)
    sc.strew(['flower_a', 'flower_b'], 60, (1.0, 10), (.6, 1.1), ('plain', 'rise'), .75, 1.3, .22, .05, .03, 3)
    sc.strew(['grass_b', 'grass_a'], 45, (12, 40), (1.2, 2.3), ('plain', 'rise'), .75, 1.2, -.1, .04, .05, 3)
    ok = lambda z, d, s: z > 3.
    sc.forest(['pine_a', 'pine_b', 'cypress_a', 'bush_a'], 5200, (62, 330), (.8, 1.35), ok, .74, (.007, .0))


def kiln(sc, C):
    r = sc.R
    sc.put('arch_rock', sc.road.point(np.array([1905.]), np.array([0.]))[0] - (0, 0, .8), sc.th(1905))
    sc.put('arch_rock', sc.road.point(np.array([7320.]), np.array([0.]))[0] - (0, 0, .8), sc.th(7320) + pi, 1.1)
    for s, q in ((1905, 1.), (7320, 1.1)):
        for d in (-19, 19):
            sc.solid.append((s, d * q, 6, 5, 20))
            sc.reserve(1 if d > 0 else 0, s - 12, s + 12, 0, 20)
    for m, s, side, x, h, w in (('motel', 620, 1, 13, 17.5, 6), ('gas_station', 1010, 0, 13, 9, 8), ('water_tower', 1080, 0, 27, 4, 4), ('motel', 7700, 0, 13, 17.5, 6), ('gas_station', 7960, 1, 13, 9, 8), ('water_tower', 8040, 1, 26, 4, 4)):
        sc.side_put(m, side, s, x, 'road', 1., -.05)
        sc.reserve(side, s - h - 2, s + h + 2, x - w - 7, x + w + 3)
        if m != 'water_tower':
            sc.solid.append((s, (1 if side else -1) * (EDGE + x), h, w * .55, 5))
    for m, s, side, x in (('bb_burger', 420, 0, 11), ('bb_tooth', 1350, 1, 11), ('bb_law', 1720, 0, 11), ('bb_law', 6900, 1, 11), ('bb_burger', 7150, 0, 11), ('bb_tooth', 8250, 1, 11)):
        sc.side_put(m, side, s, x, 'front', 1., 0., .28 if side == 0 else -.28)
        sc.solid.append((s, (1 if side else -1) * (EDGE + x), 1.2, 5, 9))
        sc.reserve(side, s - 5, s + 5, x - 7, x + 7)
    for a, b in ((120, 560), (1150, 1850), (6760, 7280), (7400, 8500)):
        for i in range(int((b - a) / 70)):
            side = r.randint(2)
            s, x = r.uniform(a, b), r.uniform(30, 57)
            if sc.free(side, s, x, 4):
                sc.side_put('pumpjack', side, s, x, 'road', 1., 0., r.uniform(-1, 1))
    for s, side, x in ((260, 1, 24), (1500, 0, 30), (6820, 0, 26), (8380, 1, 22), (7600, 1, 34)):
        sc.side_put('windpump', side, s, x, 'road')
    for s, side, x in ((840, 1, 7), (1610, 0, 8), (2650, 1, 2.6), (4600, 0, 2.6), (6300, 1, 2.8), (7060, 1, 6), (8120, 0, 7)):
        sc.side_put('wreck', side, s, x, 'road', 1., .05, r.uniform(-1.2, 1.2))
        sc.reserve(side, s - 3, s + 3, x - 2, x + 2)
    pl = ('plain',)
    sc.strew(['saguaro_a', 'saguaro_b'], 6.5, (4.5, 58), (.75, 1.3), pl, .8, 1.3, .0, .02, .1)
    sc.strew(['joshua'], 5, (4.5, 58), (.8, 1.5), pl, .8, 1.3, .1, .02, .1)
    sc.strew(['hoodoo_a', 'hoodoo_b'], 1.1, (17, 56), (.7, 1.5), pl, .8, 1., .1, .01, .3)
    sc.strew(['rred_a', 'rred_b', 'rred_c'], 9, (3, 58), (.4, 2.4), pl, .78, 1.6, .0, .03, .25)
    sc.strew(['rred_a', 'rred_b', 'rred_c'], 9, (1.6, 5.2), (.4, 1.3), ('canyon', 'gorge'), .8, 1., .0, .03, .2)
    sc.strew(['sage', 'shrub_dry', 'shrub_dry'], 34, (2.4, 58), (.5, 1.3), pl, .7, 1.7, -.1, .03, .06)
    sc.strew(['sage', 'shrub_dry'], 12, (1.4, 5), (.4, .9), ('canyon',), .4, 1., .0, .03, .06)
    sc.strew(['shrub_dry', 'joshua', 'rred_b'], 9, (12, 56), (.6, 1.3), ('canyon',), .75, 1., .0, .03, .1)
    sc.strew(['grass_dry'], 300, (.7, 24), (.5, 1.3), pl, .7, 1.6, -.2, .05, .04)
    sc.strew(['grass_dry'], 120, (.7, 4.5), (.5, 1.1), ('canyon', 'gorge'), .4, 1., -.1, .05, .04)
    sc.forest(['saguaro_a', 'saguaro_b', 'joshua', 'shrub_dry', 'sage', 'sage', 'hoodoo_a', 'rred_b'], 5200, (62, 330), (.8, 1.7), lambda z, d, s: z > -5, .8, (.006, -.2))


def mercy(sc, C):
    r = sc.R
    B_ = dict(bld_a=(16, 14), bld_b=(20, 16), bld_c=(13, 13), bld_d=(18, 18), bld_e=(24, 14), bld_f=(15, 20), bld_g=(22, 22), bld_h=(12, 12))
    front, back = ['bld_c', 'bld_e', 'bld_h', 'bld_a', 'bld_f', 'bld_b'], ['bld_a', 'bld_b', 'bld_d', 'bld_g', 'bld_f']
    zs = [(a, b) for a, b, st in C['zones'] if st[0] == 'street']
    taken = np.zeros((0, 3))
    q = sc.road.P[::4, :2]

    def clear(p, rad_):
        """Buildings must stay off every part of the road, and off each other."""
        nonlocal taken
        if (((q - p[:2]) ** 2).sum(1).min()) < (rad_ * .72 + 12.5) ** 2:
            return False
        if len(taken) and (((taken[:, :2] - p[:2]) ** 2).sum(1) < ((taken[:, 2] + rad_) * .70) ** 2).any():
            return False
        taken = np.vstack([taken, [p[0], p[1], rad_]])
        return True
    for a, b in zs:
        for side in (0, 1):
            for row, (pool, x0, gap) in enumerate(((front, 7.5, 1.6), (back, 34, 5), (back, 66, 9))):
                s = a + 14 + r.uniform(0, 8)
                while s < b - 14:
                    m = pool[r.randint(len(pool))]
                    w, d = B_[m]
                    s += w / 2
                    x = x0 + d / 2 + (r.uniform(0, 3) if row == 0 else r.uniform(0, 12))
                    p = sc.road.point(np.array([s]), np.array([(1 if side else -1) * (EDGE + x)]))[0]
                    p[2] = 3.0
                    if clear(p, max(w, d) * .62):
                        sc.put(m, p, sc.th(s) + (-pi / 2 if side else pi / 2), 1., s)
                    s += w / 2 + gap + r.uniform(0, 4)
    # far skyline
    n = 0
    for i in range(3200):
        s = r.uniform(0, sc.road.L)
        d = r.uniform(110, 560) * r.choice([-1, 1])
        p = sc.road.point(np.array([s]), np.array([d]))[0]
        z, s2, d2, end = sc.height(p[None, :2])
        if z[0] > 2 and abs(d2[0]) > 95 and clear(p, 17):
            p[2] = 3.
            sc.put('tower_' + 'abcd'[r.randint(4)], p, sc.th(s) + r.choice([0, pi / 2, pi]), (r.uniform(.8, 1.15), r.uniform(.8, 1.15), r.uniform(.55, 1.25)), s2[0])
            n += 1
    print('towers', n)
    for a, b in zs:         # neon and lamps on the flyover parapet
        for i, s in enumerate(np.arange(a + 20, b - 10, 34.)):
            side = i % 2
            p = sc.road.point(np.array([s]), np.array([(1 if side else -1) * (EDGE + .33)]))[0]
            sc.put('lamp_city', p + (0, 0, .9), sc.th(s) + (0 if side else pi), 1.25, s)
            sc.lamp(s, (1 if side else -1) * (EDGE - 2.2), 10.3)
        for i, s in enumerate(np.arange(a + 60, b - 40, 78.)):
            side = (i + 1) % 2
            p = sc.road.point(np.array([s]), np.array([(1 if side else -1) * (EDGE + 2.6)]))[0]
            sc.put('neon_' + 'abc'[r.randint(3)], p - (0, 0, .6), sc.th(s), 1.1, s)
    dz = [(a, b) for a, b, st in C['zones'] if st[0] == 'dock']
    for a, b in dz:
        for i, s in enumerate(np.arange(a + 24, b - 10, 36.)):
            side = i % 2
            g, _ = sc.ground(side, s, 2.4)
            sc.put('lamp_city', g, sc.th(s) + (0 if side else pi), 1.35, s, (1 if side else -1) * (EDGE + 2.4))
            sc.lamp(s, (1 if side else -1) * (EDGE + 2.4 - 2.8), 10.3)
        for s in np.arange(a + 30, b - 30, 15.):
            for side in (0, 1):
                if not sc.free(side, s, 12, 6):
                    continue
                u = r.random_sample()
                x = r.uniform(12, 17)
                if u < .52:
                    sc.side_put('containers_' + 'ab'[r.randint(2)], side, s, x, 'front', 1., 0., r.choice([0, pi]))
                elif u < .62:
                    sc.side_put('citytree', side, s, 5.5, 'front', 1.6)
                if r.random_sample() < .6:
                    sc.side_put('containers_' + 'ab'[r.randint(2)], side, s + 3, x + 15, 'front', 1., 0., r.choice([0, pi]), solid=False)
            sc.side_put('bollard', 1, s, 2.0, 'front', 1., solid=False)
        for s in np.arange(a + 90, b - 60, 190.):
            sc.side_put('crane', 1, s, 36, 'front', 1., 0., pi if r.random_sample() < .5 else 0, solid=False)
    s = 7020.
    sc.side_put('ferris', 0, s, 50, 'front', 1.3, 0., .5, solid=False)
    for s in (2450., ):
        pass
    for a, b, *_ in C['bridges']:
        for i, s in enumerate(np.arange(a + 30, b - 10, 38.)):
            side = i % 2
            p = sc.road.point(np.array([s]), np.array([(1 if side else -1) * (EDGE + .6)]))[0]
            sc.put('lamp_city', p, sc.th(s) + (0 if side else pi), 1.35, s)
            sc.lamp(s, (1 if side else -1) * (EDGE - 2.2), 10.3)


def widow(sc, C):
    r = sc.R
    for m, s, side, x, yaw in (('inn', 250, 1, 14, 0), ('cabin', 180, 0, 13, .2), ('cabin', 330, 0, 16, -.2), ('cabin', 440, 1, 13, .1), ('cabin', 2750, 0, 26, 0), ('cabin', 3300, 0, 30, 0), ('cabin', 6680, 0, 14, .2), ('inn', 6800, 1, 14, 0), ('cabin', 6900, 0, 13, -.1), ('cabin', 7010, 1, 13, .1), ('cabin', 7080, 0, 15, 0),
                               ('cabin', 7500, 0, 14, .1), ('cabin', 7900, 0, 13, 0), ('inn', 8060, 0, 15, 0), ('cabin', 8200, 0, 13, 0)):
        if sc.weight(side, s, ('bank', 'rise')) < .5:
            continue
        sc.side_put(m, side, s, x, 'road', 1., .15, yaw)
        sc.reserve(side, s - 9, s + 9, x - 8, x + 8)
        sc.solid.append((s, (1 if side else -1) * (EDGE + x), 5.5, 4.5, 7))
    # ski lift marching up the hill and over the road
    s0 = 2560.
    f = sc.road.at(np.array([s0]))
    p0, R0 = f(sc.road.P)[0], f(sc.road.R)[0]
    tops = []
    for d in (-24, -70, -120, -175, -235, -300):
        xy = p0[:2] + R0 * d
        z = sc.height(xy[None])[0][0] if abs(d) > 66 else sc.ground(0, s0, -d - EDGE)[0][2]
        sc.put('lift_pylon', (xy[0], xy[1], z), sc.th(s0) + pi / 2, 1.2)
        tops.append((xy[0], xy[1], z + 14.6))
    C['_lift'] = tops
    for i in range(len(tops) - 1):
        a, b = np.array(tops[i]), np.array(tops[i + 1])
        for k in range(1, 4):
            t = k / 4
            c = a * (1 - t) + b * t
            sc.put('lift_chair', (c[0], c[1], c[2] - 4 * t * (1 - t) * 1.4 - 4.4), sc.th(s0) + pi / 2, 1.1)
    for m, s, side, x in (('bb_law', 6640, 1, 11), ('bb_burger', 7280, 0, 11), ('bb_tooth', 60, 1, 11)):
        sc.side_put(m, side, s, x, 'front', 1., 0., .28 if side == 0 else -.28)
        sc.solid.append((s, (1 if side else -1) * (EDGE + x), 1.2, 5, 9))
        sc.reserve(side, s - 5, s + 5, x - 7, x + 7)
    fir = ['fir_a', 'fir_b', 'fir_a', 'fir_d']
    sc.strew(fir, 26, (6, 60), (.7, 1.45), ('bank',), .8, 1.1, -.15, .012, .25)
    sc.strew(fir, 34, (12, 60), (.7, 1.45), ('rise', 'slope'), .55, 1., -.35, .012, .3)
    sc.strew(['fir_c'], 14, (4, 30), (.6, 1.2), ('bank', 'slope', 'rise'), .6, 1.3, -.1, .02, .2)
    sc.strew(['fir_c', 'fir_d'], 14, (14, 60), (.6, 1.2), ('drop',), .3, 1., -.2, .02, .3)
    sc.strew(['srock_a', 'srock_b', 'srock_c'], 10, (2.6, 50), (.4, 2.2), ('bank', 'slope', 'rise', 'drop'), .76, 1.6, .0, .03, .3)
    sc.forest(['fir_a', 'fir_b', 'fir_d'], 11500, (62, 360), (.85, 1.6), lambda z, d, s: z > -60, .62, (.005, -.12))


def run(name, C, road, rs, nr, nch, ST, TN, XX, WT, NAMES, INST, solids, height, limit, limit_kind, tun, tree, sun):
    sc = Scatter(road, rs, nr, nch, ST, TN, XX, WT, NAMES, height, tree, sun, C['seed'] + 5, limit)
    for m, L in INST.items():
        for base, th, scl, _ in L:
            for p, t in zip(base, th):
                sc.put(m, p, float(t))
    for s, d, rr in solids:
        sc.solid.append((s, d, rr, rr, 9))
        sc.reserve(1 if d > 0 else 0, s - 1, s + 1, abs(d) - EDGE - 1, abs(d) - EDGE + 1)
    furniture(sc, C, name, limit_kind, tun)
    globals()[name](sc, C)
    # tunnel lamps
    for a, b, _ in C['tunnels']:
        for s in np.arange(a + 6, b - 4, 18.):
            sc.lamp(s, 0., 7.4, 1.25)
    for a, b, o in C.get('galleries', []):
        for s in np.arange(a + 6, b, 14.):
            sc.lamp(s, -o * 4.5, 6.0, .8)
    sc.lamps.sort()
    return sc


def lamplight(sc, road, P, N, S):
    """Light arriving from the street lamps at points P (rows sorted by nothing; S = distance along the road)."""
    out = np.zeros(len(P))
    if not sc.lamps:
        return out
    o = np.argsort(S)
    So = S[o]
    for s, d, z, pw in sc.lamps:
        a, b = np.searchsorted(So, s - 34), np.searchsorted(So, s + 34)
        if a == b:
            continue
        ix = o[a:b]
        c = road.point(np.array([s]), np.array([d * 1.]), z)[0]
        v = c - P[ix]
        r2 = (v * v).sum(1)
        r = np.sqrt(r2)
        cosn = np.clip((v * N[ix]).sum(1) / r, 0, 1) * .85 + .15
        fall = np.minimum(z * z / (r2 + 4), 2.6) * np.where(v[:, 2] < -.15, .30, 1.)      # a lamp shines down, not at its own ceiling
        down = np.clip(v[:, 2] / r, 0, 1) * .7 + .3
        out[ix] += pw * cosn * fall * down * np.clip(1 - r / 34, 0, 1)
    return out


def save(name, C, road, rs, nr, nch, ST, XX, sc, limit, limit_kind, tun, sunroad, lamproad):
    import json
    blob = bytearray()
    arr = {}

    def push(k, a, t='f'):
        a = np.ascontiguousarray(a, np.float32 if t == 'f' else np.uint8)
        arr[k] = [len(blob), int(a.size)]
        blob.extend(a.tobytes())
        while len(blob) % 4:
            blob.append(0)
    g3 = lambda P: np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)
    push('pos', g3(road.P))
    push('th', road.th)
    push('bank', road.bank)
    push('curv', road.k)
    push('grade', road.grade)
    q = int(round(4. / ROW))        # the game needs these only every 4 m
    push('limit', limit.T[::q])     # row major: left, right
    push('kind', limit_kind.T[::q])
    push('tun', tun[::q])
    push('sunroad', sunroad[::q])
    push('lamproad', lamproad[::q])
    xs = np.arange(0, 18, 1.)       # ground beside the road, every metre out to 17 m
    G = np.zeros((nr, 2, len(xs)))
    for side in (0, 1):
        for i in range(nr):
            X = XX[side][i]
            G[i, side] = np.interp(xs, X, ST[side][i][:, 2])
    push('ground', np.round(G[::q] * 256) / 256 + 0.)
    lam = np.array(sc.lamps, float).reshape(-1, 4)
    push('lamps', lam)
    so = np.array(sorted(sc.solid), float).reshape(-1, 5)
    push('solids', so)
    # instances, grouped by model then chunk, already in MultiMesh buffer order
    q8 = road.P[::8, :2]
    groups = []
    total = 0
    for m, L in sorted(sc.inst.items()):
        A = np.array(L, float)
        s = A[:, 8].copy()
        un = s < 0
        if un.any():
            d2 = ((A[un][:, None, :2] - q8[None]) ** 2).sum(2)
            s[un] = d2.argmin(1) * 8 * DS
        ch = np.clip(s // (ROW * CH), 0, nch - 1).astype(int)
        sv = np.ones(len(A))
        for i in range(len(A)):
            h = 1.2 if A[i, 6] < 3 else 2.
            sv[i] = 0. if sc.tree.ray_cast(V((A[i, 0], A[i, 1], A[i, 2] + h)), sc.sun, 2500.)[0] is not None else 1.
        c, sn = np.cos(A[:, 3]), np.sin(A[:, 3])
        z = np.zeros(len(A))
        # Blender (sx, sy, sz) -> Godot (sx, sz, sy)
        B = np.stack([c * A[:, 4], z, sn * A[:, 5], A[:, 0], z, A[:, 6], z, A[:, 2], -sn * A[:, 4], z, c * A[:, 5], -A[:, 1], z + 1, z + 1, z + 1, z + 1, A[:, 7], sv, A[:, 3] % 6.28, z], 1)
        o = np.argsort(ch, kind='stable')
        B, ch = B[o], ch[o]
        for cid in np.unique(ch):
            k = B[ch == cid]
            mm = m.rstrip('@')
            groups.append(dict(m=f'{SETS[mm]}/{mm}', c=int(cid), o=len(blob) // 4, n=len(k), lo=2 if m != mm else int(mm in LOWS)))
            k = np.round(k * 1024) / 1024 + 0.
            blob.extend(np.ascontiguousarray(k, np.float32).tobytes())
        total += len(A)
    head = dict(name=name, title=C['title'], L=float(road.L), n=int(road.n), ds=DS, row=4., nr=int(len(tun[::q])), chunks=int(nch), chrows=int(CH // q), start=C['start'], finish=C['finish'], sun=[sc.sun.x, sc.sun.z, -sc.sun.y],
                tunnels=[[a, b] for a, b, *_ in C['tunnels']], bridges=[[a, b] for a, b, *_ in C['bridges']], zones=[[a, b, st[0], st[1]] for a, b, st in C['zones']], sea=bool(C['sea']),
                loose=sc.loose, parked=sc.parked, groups=groups, arr=arr, nsolid=len(so), nlamp=len(lam), xs=len(xs))
    js = json.dumps(head, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    os.makedirs(os.path.join(ROOT, 'godot', 'tracks'), exist_ok=True)
    with open(os.path.join(ROOT, 'godot', 'tracks', name + '.bin'), 'wb') as f:
        f.write(struct_pack(len(js)))
        f.write(js)
        f.write(bytes(blob))
    print(f'LEVEL {name}: {total} props in {len(groups)} groups, {len(so)} solids, {len(lam)} lamps, {(len(blob) + len(js)) / 1024:.0f} KB')


def struct_pack(n):
    import struct
    return struct.pack('<I', n)
