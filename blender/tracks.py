"""Levels.  blender -b -P tracks.py -- <saltback|kiln|mercy|widow>"""
import sys, os, time, struct
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, 'lib'), _d]
from land import *
import kit

for n, c, m, r, e in (('galv', '#B9BDBE', .45, .46, 0), ('concrete', '#A5A198', 0, .85, 0), ('concrete_dk', '#6E6C68', 0, .85, 0), ('stone', '#9A8C78', 0, .92, 0), ('tile', '#D8D2C2', 0, .35, 0), ('tile_band', '#2D8C88', 0, .35, 0), ('bridge_red', '#A83A26', .1, .55, 0),
                      ('bridge_wht', '#D9D4C6', .1, .5, 0), ('sodium', '#FFB25A', 0, .4, 7.), ('glow_cool', '#CFE6FF', 0, .4, 5.), ('timber', '#7B5B40', 0, .85, 0), ('wire', '#1A1A1C', 0, .7, 0), ('snowtop', '#E9F0F6', 0, .6, 0), ('rock_gr', '#6F7378', 0, .92, 0), ('neon_cyan', '#1FE3FF', 0, .4, 4.5), ('neon_pink', '#FF2E86', 0, .4, 5.),
                      ('rail_red', '#C4231A', 0, .5, 0), ('rail_wht', '#E9E4D8', 0, .5, 0), ('steel_dk', '#3B4046', .6, .5, 0)):
    define(n, c, m, r, e)

B, R_, L_ = 'bridge', 1, 0

CFG = {
    'saltback': dict(
        title='SALTBACK HIGHWAY', seed=11, z0=24, sea=True, scale=1.,
        segs=[(420, 0, 0), (260, -28, 6), (240, 35, 6), (300, -42, 8), (200, 0, 4), (320, 62, 4), (280, -55, 2), (180, 0, 0), (300, -38, -4), (260, 44, 0), (300, -30, 2), (760, 6, 0),
              (240, 40, -2), (300, -52, -4), (360, 10, -2), (280, 58, -8), (340, -64, -12), (300, 30, -10), (420, -20, -5), (300, 34, 0), (260, -46, 6), (300, 52, 12), (240, -60, 9), (260, 66, 6), (240, -58, 0), (300, 40, -6), (320, -30, -12), (260, 36, -10), (560, 0, -5)],
        bumps=[(4200, 95, 3.0), (4430, 95, 3.4), (4960, 105, 3.6), (6050, 100, 3.0)],
        zones=[(0, 470, ('plain', 'plain')), (470, 1300, ('rise', 'drop')), (1300, 1620, ('tunnel', 'tunnel')), (1620, 3060, ('rise', 'drop')), (3060, 3820, ('bridge', 'bridge')), (3820, 5300, ('plain', 'plain')), (5300, 6500, ('plain', 'beach')),
               (6500, 7700, ('rise', 'drop')), (7700, 7960, ('tunnel', 'tunnel')), (7960, 8420, ('rise', 'drop')), (8420, 9120, ('plain', 'beach'))],
        barriers=[(440, 1296, 1, 'rail'), (1624, 3040, 1, 'rail'), (6480, 7696, 1, 'rail'), (7964, 8440, 1, 'rail'), (3850, 4100, -1, 'stone'), (4500, 4900, 1, 'stone'), (5000, 5280, -1, 'stone')],
        bridges=[(3030, 3850, 'susp', 'bridge_red')], tunnels=[(1300, 1620, 'sodium'), (7700, 7960, 'sodium')], poles=[(20, 440, -1), (3880, 6460, -1), (8440, 9100, -1)], start=70, finish=8860, isles=[(2860, 330, 95, 15.)], gantries=[1000, 5180, 7850], works=[(5700, 1, 'van'), (300, 1, 'pickup'), (4380, 0, 'hatch'), (8620, 1, 'camper')]),
    'kiln': dict(
        title='KILN CANYON', seed=23, z0=30, sea=False, scale=1.,
        segs=[(600, 0, 0), (300, 24, 3), (320, -30, 2), (400, 8, 0), (280, 40, 4), (300, -52, 4), (240, 60, 6), (220, -70, 6), (220, 64, 6), (240, -66, 4), (220, 58, 4), (260, -48, 2), (700, 5, 0), (280, 50, -4), (300, -60, -6), (260, 44, -4), (300, -36, -6), (400, 10, -4),
              (300, -55, -4), (280, 62, -4), (260, -40, -2), (500, 22, 0), (420, -34, -3), (480, 28, 0), (760, 0, 0)],
        bumps=[(900, 115, 3.8), (1130, 95, 3.2), (1500, 105, 3.6), (1720, 95, 3.2), (7100, 115, 3.8), (7420, 100, 3.4), (7640, 95, 3.2)],
        zones=[(0, 2000, ('plain', 'plain')), (2000, 3560, ('canyon', 'canyon')), (3560, 4330, ('bridge', 'bridge')), (4330, 5420, ('canyon', 'gorge')), (5420, 5840, ('tunnel', 'tunnel')), (5840, 6680, ('canyon', 'canyon')), (6680, 8840, ('plain', 'plain'))],
        barriers=[(4350, 5416, 1, 'rail'), (2300, 2560, -1, 'rail'), (3000, 3240, 1, 'rail')], bridges=[(3530, 4360, 'arch', 'concrete')], tunnels=[(5420, 5840, 'sodium')], poles=[(20, 1960, 1), (6760, 8800, 1)], fences=[(40, 1900, -1), (6800, 8700, -1)], start=70, finish=8560, gantries=[1450, 6720], works=[(800, 1, 'pickup'), (1640, 1, 'van'), (6980, 0, 'boxtruck'), (7850, 1, 'camper')]),
    'mercy': dict(
        title='PORT MERCY', seed=37, z0=3.2, sea=True, scale=1.,
        segs=[(500, 0, 0), (260, 40, 2), (280, -46, 4), (300, 30, 3), (240, -58, 0), (260, 62, 0), (280, -40, 0), (560, 12, -7), (240, -44, 5), (260, 50, 9), (900, -8, 6), (240, 60, -4), (220, -70, -3), (220, 72, 0), (240, -64, 0), (260, 50, 0), (220, -60, 0), (300, 30, -4), (420, -20, -6), (300, 48, -4), (280, -56, 0), (320, 40, 0), (300, -30, 0), (860, 0, 0)],
        bumps=[(1700, 100, 3.0), (4900, 95, 3.0), (6900, 100, 3.2)], zmin=3.2,
        zones=[(0, 700, ('dock', 'dock')), (700, 2100, ('street', 'street')), (2100, 2700, ('tunnel', 'tunnel')), (2700, 3160, ('street', 'street')), (3160, 4100, ('bridge', 'bridge')), (4100, 5760, ('street', 'street')), (5760, 6220, ('tunnel', 'tunnel')), (6220, 8260, ('dock', 'dock'))],
        barriers=[(0, 700, -1, 'jersey'), (0, 700, 1, 'jersey'), (700, 2098, -1, 'via'), (700, 2098, 1, 'via'), (2702, 3140, -1, 'via'), (2702, 3140, 1, 'via'), (4120, 5758, -1, 'via'), (4120, 5758, 1, 'via'), (6222, 8260, -1, 'jersey'), (6222, 8260, 1, 'jersey')],
        bridges=[(3140, 4120, 'susp', 'bridge_wht')], viaducts=[(690, 2100), (2700, 3150), (4110, 5760)], tunnels=[(2100, 2700, 'glow_cool'), (5760, 6220, 'glow_cool')], poles=[], start=70, finish=7980, gantries=[420, 2720, 5300, 6700], works=[(1250, 1, 'van'), (4700, 1, 'boxtruck'), (6900, 0, 'van')]),
    'widow': dict(
        title="WIDOW'S PASS", seed=53, z0=60, sea=False, scale=1.,
        segs=[(500, 0, 4), (260, 50, 10), (240, -70, 11), (220, 76, 11), (240, -80, 11), (260, 70, 11), (240, -60, 10), (260, 40, 10), (300, -40, 8), (280, 52, 6), (300, -46, 4), (260, 34, 0), (420, -16, 0), (300, 30, -4), (700, -10, -6), (260, 56, -11), (240, -72, -11), (220, 74, -11), (240, -66, -11), (260, 60, -10), (240, -54, -8), (340, 20, -6),
              (300, -40, -6), (280, 48, -4), (300, -36, -3), (420, 10, 0), (760, 0, 0)],
        bumps=[(2320, 95, 3.0), (5560, 95, 3.4), (7000, 100, 3.4), (7260, 95, 3.2)],
        zones=[(0, 560, ('bank', 'bank')), (560, 2200, ('rise', 'slope')), (2200, 4050, ('rise', 'drop')), (4050, 4800, ('bridge', 'bridge')), (4800, 6220, ('slope', 'rise')), (6220, 6590, ('tunnel', 'tunnel')), (6590, 7100, ('bank', 'bank')), (7100, 8640, ('bank', 'lake'))],
        barriers=[(600, 1500, 1, 'rail'), (1800, 3336, 1, 'rail'), (3804, 4030, 1, 'rail'), (4830, 5600, -1, 'rail'), (5800, 6216, -1, 'rail')], bridges=[(4020, 4830, 'arch', 'stone')], tunnels=[(6220, 6590, 'sodium')], galleries=[(3340, 3800, 1)], poles=[(20, 540, -1), (6600, 8600, -1)], start=70, finish=8360, gantries=[1200, 4860, 6640], works=[(380, 1, 'van'), (6780, 1, 'pickup'), (7600, 0, 'camper')]),
}

NAMES = ['plain', 'rise', 'drop', 'beach', 'bridge', 'tunnel', 'street', 'dock', 'canyon', 'gorge', 'bank', 'slope', 'lake']


def styles(name, C, rs, zr, side, seed):
    """Every terrain profile for one side: {style: (X, Z)}, Z relative to the road edge."""
    n = len(rs)
    q = seed + (31 if side else 0)
    w = lambda f, k=0: noise2(rs * f, np.full(n, 7.3 + k * 3.1 + side * 11.7), q + k)
    o = np.zeros(n)
    amp = {'saltback': 1.6, 'kiln': 1.1, 'mercy': 0., 'widow': 1.8}[name]
    S = {}
    pl = [(0, 0), (.5, -.04), (1.6, -.22), (3.0, -.42), (5, -.15), (12, .3 + .8 * amp * w(.012, 1)), (25, .8 + 2.4 * amp * w(.008, 2)), (61, 1.2 + 4.2 * amp * w(.005, 3))]
    S['plain'] = curve(pl, (1, 1, 1, 1, 4, 6, 9))
    base = {'saltback': 15, 'kiln': 14, 'mercy': 8, 'widow': 13}[name]
    h = np.maximum(base + base * .75 * w(.007, 4) + base * .3 * w(.021, 5), 5)
    j = 1.1 + 1.0 * w(.03, 6)
    wd = 3.4 + 2.2 * w(.017, 7) + h * .10
    S['rise'] = curve([(0, 0), (.5, -.05), (1.5, -.30), (2.6, -.45), (3.4 + j, .0), (3.4 + j + wd, h), (10 + j + wd, h + 2.5), (61, h + 10 + 5 * w(.006, 8))], (1, 1, 1, 1, 11, 3, 5))
    hc = np.maximum(30 + 14 * w(.006, 4) + 7 * w(.019, 5), 14)
    S['canyon'] = curve([(0, 0), (.5, -.05), (1.5, -.30), (2.6, -.45), (3.6 + j * 1.5, .2), (6.5 + j * 2 + hc * .13, hc), (15 + hc * .13, hc + 2), (61, hc + 6 + 6 * w(.006, 8))], (1, 1, 1, 1, 13, 2, 4))
    Hd = np.maximum(zr - 1.6, 4)
    wd2 = 5 + 2.4 * w(.013, 9) + Hd * .22
    S['drop'] = curve([(0, 0), (.5, -.02), (1.4, -.06), (2.3, -.25), (3.2, -1.1), (3.2 + wd2, -Hd), (14 + wd2, -zr - .2), (61, -zr - 9)], (1, 1, 1, 1, 11, 3, 5))
    if name == 'widow':
        S['drop'] = curve([(0, 0), (.4, .25), (1.2, .55), (2.3, .3), (3.2, -1.1), (13, -26 + 5 * w(.01, 9)), (26, -36), (61, -58 + 8 * w(.006, 8))], (1, 1, 1, 1, 11, 3, 5))
    S['beach'] = curve([(0, 0), (.5, -.03), (1.6, -.10), (4, -.5), (15, -(zr - 3.6) * .8), (26, -(zr - 1.4)), (37, -zr), (61, -zr - 7)], (1, 1, 2, 6, 4, 4, 5))
    fl = {'saltback': -zr - 11, 'kiln': -46 + 0 * zr, 'mercy': -zr - 8, 'widow': -58 + 0 * zr}[name] + 3 * w(.01, 10)
    S['bridge'] = curve([(0, fl), (61, fl + 1)], (23,))
    zc = o.copy()
    for a, b, *_ in C['tunnels']:
        m = (rs > a - 60) & (rs < b + 60)
        t = np.minimum(rs[m] - a, b - rs[m])
        zc[m] = np.maximum(zc[m], 12.8 + 22 * smooth01(4, 70, t))
    zc = np.maximum(zc, 12.8)
    S['tunnel'] = curve([(0, zc), (20, zc + 2), (61, zc + 7 + 4 * w(.01, 11))], (12, 11)) if name != 'mercy' else curve([(0, o + 10.4), (34, o + 10.4), (36, o + 3.0 - zr), (61, 3.0 - zr)], (14, 2, 7))
    S['street'] = curve([(0, 3.0 - zr), (61, 3.0 - zr)], (23,))
    S['dock'] = curve([(0, 0), (.62, 0), (.8, .14), (3.4, .14), (3.5, 0), (46, 0), (47, -6), (61, -7)] if side else [(0, 0), (.62, 0), (.8, .14), (3.4, .14), (3.5, 0), (46, 0), (47, 0), (61, 0)], (1, 1, 3, 1, 12, 1, 4))
    S['gorge'] = curve([(0, 0), (.5, -.02), (1.4, -.06), (2.3, -.25), (3.2, -1.1), (12, -44 + 6 * w(.01, 9)), (26, -50), (61, -46)], (1, 1, 1, 1, 13, 2, 4))
    S['bank'] = curve([(0, 0), (.3, .10), (1.0, .62 + .2 * w(.05, 12)), (1.9, .70), (3.2, .22), (8, .3), (61, 2.0 + 5 * w(.005, 3))], (1, 2, 2, 2, 5, 11))
    S['slope'] = curve([(0, 0), (.3, .10), (1.0, .60 + .15 * w(.05, 12)), (2.0, .60), (3.4, -.2), (61, -21 + 6 * w(.006, 3))], (1, 2, 2, 2, 16))
    S['lake'] = curve([(0, 0), (.3, .10), (1.0, .62), (1.9, .6), (3.2, .0), (8, -1.5), (61, -1.6)], (1, 2, 2, 2, 5, 11))
    return S


# displacement strength per column for the two cliff families (columns 5..16 are the wall)
def wall_mask(X, Z):
    d = np.hypot(np.gradient(X, axis=1), np.gradient(Z, axis=1))
    steep = np.abs(np.gradient(Z, axis=1)) / (d + 1e-6)
    return smooth01(.45, .8, steep)


PAL_T = {
    'saltback': dict(g1=(.66, .57, .32), g2=(.45, .48, .25), dirt=(.62, .51, .38), rock=(.70, .59, .47), rock2=(.52, .43, .36), low=(.82, .72, .54), wet=(.40, .34, .27)),
    'kiln': dict(g1=(.80, .55, .36), g2=(.72, .47, .30), dirt=(.76, .54, .38), rock=(.72, .36, .22), rock2=(.52, .24, .16), low=(.84, .62, .42), wet=(.6, .4, .3)),
    'mercy': dict(g1=(.24, .24, .25), g2=(.20, .20, .22), dirt=(.30, .30, .30), rock=(.36, .36, .36), rock2=(.28, .28, .29), low=(.2, .2, .22), wet=(.12, .13, .15)),
    'widow': dict(g1=(.90, .93, .97), g2=(.84, .88, .95), dirt=(.62, .62, .64), rock=(.44, .44, .47), rock2=(.32, .32, .36), low=(.9, .93, .97), wet=(.6, .72, .8)),
}


def colour(name, P, N, x, extra):
    """Ground colour (sRGB), and (rock, grass) weights for the shader."""
    p = PAL_T[name]
    m = len(P)
    A = lambda k: np.asarray(p[k])[None]
    n1 = fbm(P[:, 0], P[:, 1], .013, 4, 3) * .5 + .5
    n2 = fbm(P[:, 0], P[:, 1], .06, 3, 8) * .5 + .5
    st = 1 - np.clip(N[:, 2], 0, 1)
    rock = smooth01(.30, .52, st + (n2 - .5) * .15)
    g = A('g1') * (1 - n1[:, None]) + A('g2') * n1[:, None]
    g = g * (.88 + .24 * n2[:, None])
    dirt = smooth01(4.5, 1.2, x + (n2 - .5) * 2.4) if name in ('saltback', 'kiln') else smooth01(1.0, .2, x) * .8
    patch = smooth01(.58, .74, n2) * .55 if name == 'saltback' else 0
    dirt = np.maximum(dirt, patch * smooth01(0, 8, x))
    c = g * (1 - dirt[:, None]) + A('dirt') * (.9 + .2 * n2[:, None]) * dirt[:, None]
    grass = (1 - dirt) * (1 - rock)
    if name in ('saltback', 'widow'):
        wood = smooth01(-.02, .22, fbm(P[:, 0], P[:, 1], .006, 4, 71)) * smooth01(30, 40, x) * smooth01(.62, .4, st)
        wc = np.array([(.24, .29, .17)]) if name == 'saltback' else np.array([(.20, .25, .25)])
        wood = wood * (.75 if name == 'saltback' else .85)
        c = c * (1 - wood[:, None]) + wc * (.8 + .4 * n2[:, None]) * wood[:, None]
        grass = grass * (1 - wood)
    if name in ('saltback',):
        sand = smooth01(4.6, 2.6, P[:, 2] + (n2 - .5) * 1.5)
        c = c * (1 - sand[:, None]) + A('low') * (.92 + .16 * n2[:, None]) * sand[:, None]
        grass *= 1 - sand
    if name == 'kiln':
        z = P[:, 2] + 2.2 * fbm(P[:, 0], P[:, 1], .01, 2, 5)
        bands = np.array([(.74, .37, .22), (.80, .47, .29), (.66, .30, .19), (.86, .60, .42), (.70, .34, .21), (.58, .25, .17), (.78, .43, .27)])
        t = z / 3.1
        i = np.floor(t).astype(int)
        f = smooth01(.72, 1., t - i)[:, None]
        rc = bands[i % 7] * (1 - f) + bands[(i + 1) % 7] * f
    else:
        rc = A('rock') * (1 - n1[:, None]) + A('rock2') * n1[:, None]
        rc = rc * (.85 + .3 * n2[:, None])
    c = c * (1 - rock[:, None]) + rc * rock[:, None]
    if name == 'saltback':
        wet = smooth01(1.6, .3, P[:, 2])
        c = c * (1 - wet[:, None]) + A('wet') * wet[:, None]
    if name == 'widow':
        ice = extra.get('ice')
        if ice is not None:
            c = c * (1 - ice[:, None]) + np.array([(.62, .76, .86)]) * ice[:, None]
            grass = grass * (1 - ice)
    return np.clip(c, 0, 1), rock, np.clip(grass, 0, 1)


def nearest(road, XY):
    """Nearest road sample for many points: (row s, signed distance right)."""
    q = road.P[::4, :2]
    out_i = np.empty(len(XY), int)
    for a in range(0, len(XY), 4000):
        p = XY[a:a + 4000]
        d = ((p[:, None] - q[None]) ** 2).sum(2)
        out_i[a:a + 4000] = d.argmin(1)
    i = np.clip(out_i * 4, 2, road.n - 3)
    best = np.full(len(XY), 1e18)
    bi = i.copy()
    for k in range(-4, 5):
        j = np.clip(i + k, 0, road.n - 1)
        d = ((XY - road.P[j, :2]) ** 2).sum(1)
        m = d < best
        best[m], bi[m] = d[m], j[m]
    v = XY - road.P[bi, :2]
    sgn = (v * road.R[bi]).sum(1)
    end = (bi <= 1) | (bi >= road.n - 2)
    return bi * DS, np.where(sgn >= 0, 1, -1) * np.sqrt(best), end


def main(name):
    t0 = time.time()
    C = CFG[name]
    reset()
    road = Road(C['segs'], C['bumps'], C['z0'], heading=0., zmin=C.get('zmin'))
    seed = C['seed']
    nr = int(road.L / ROW) + 1
    nr = (nr - 1) // CH * CH + 1
    rs = np.arange(nr) * ROW
    nch = (nr - 1) // CH
    print('road', round(road.L), 'rows', nr, 'chunks', nch, 'z', road.P[:, 2].min().round(1), road.P[:, 2].max().round(1), 'minR', round(1 / np.abs(road.k).max()))
    # ---------------------------------------------------------------- strips
    ST, WT, XX = [], [], []
    for side in (0, 1):
        sg = 1 if side else -1
        e = road.point(rs, sg * EDGE)
        W = style_weights(rs, C['zones'], side, NAMES)
        S = styles(name, C, rs, e[:, 2], side, seed)
        X = sum(W[NAMES.index(k)][:, None] * v[0] for k, v in S.items())
        Z = sum(W[NAMES.index(k)][:, None] * v[1] for k, v in S.items())
        # behind a portal the hill is already on top of the tube, not on its way up through it
        for a, b, *_ in C['tunnels']:
            ins = ((rs >= a - .01) & (rs <= b + .01))[:, None] * 1.
            Xt, Zt = S['tunnel']
            X = X + (Xt - X) * ins
            Z = Z + (Zt - Z) * ins * (1 - smooth01(12, 40, Xt))
        R2 = road.at(rs)(road.R)
        P = np.empty((nr, KC, 3))
        P[:, :, 0] = e[:, None, 0] + sg * R2[:, None, 0] * X
        P[:, :, 1] = e[:, None, 1] + sg * R2[:, None, 1] * X
        P[:, :, 2] = e[:, None, 2] + Z
        N = grid_normals(P) * (1 if side else -1)
        N[N[..., 2] < 0] *= -1
        arc = np.cumsum(np.hypot(np.gradient(X, axis=1), np.gradient(Z, axis=1)), 1)
        ss = np.broadcast_to(rs[:, None], X.shape)
        wm = wall_mask(X, Z) * smooth01(1.8, 4.5, X) * (smooth01(.3, 7., np.abs(Z)) * .85 + .15)
        if name != 'mercy':
            if name == 'kiln':
                za = P[:, :, 2]
                ter = np.abs(((za / 5.2 + .5 * noise2(ss * .02, za * .02, 3)) % 1) - .5) * 2
                dsp = 1.6 * (ter - .4) + 2.0 * fbm(ss, arc, .055, 5, seed + side, True) + 2.2 * noise2(ss * .018, arc * .02, 9)
            else:
                dsp = 2.5 * (fbm(ss, arc * 1.3, .055, 5, seed + side, True) - .25) + 2.0 * noise2(ss * .022, arc * .03, 9) + .8 * (np.abs(((arc / 2.6 + noise2(ss * .05, arc * .1, 4)) % 1) - .5) * 2 - .5)
            P += N * (dsp * wm)[..., None]
            gm = (1 - wm) * smooth01(4, 18, X) * {'saltback': .55, 'kiln': .45, 'widow': .5}[name]
            lk = W[NAMES.index('lake')][:, None] * smooth01(6, 9, X)
            P[:, :, 2] += gm * (1 - lk) * fbm(P[:, :, 0].ravel(), P[:, :, 1].ravel(), .05, 3, 21).reshape(X.shape) * 1.6
        N = grid_normals(P) * (1 if side else -1)
        ST.append(P)
        WT.append(W)
        XX.append(X)
    # ---------------------------------------------------------------- landscape beyond the strips
    sea = C['sea']
    edgeZ = [gauss(ST[k][:, -1, 2], 5) for k in (0, 1)]
    landR = 1 - WT[1][NAMES.index('drop')] - WT[1][NAMES.index('beach')] - WT[1][NAMES.index('bridge')] - WT[1][NAMES.index('dock')]
    landL = 1 - WT[0][NAMES.index('bridge')]
    landR, landL = gauss(np.clip(landR, 0, 1), 14), gauss(np.clip(landL, 0, 1), 10)

    def height(XY):
        s, d, end = nearest(road, XY)
        i = np.clip(s / ROW, 0, nr - 1)
        ii = np.minimum(i.astype(int), nr - 2)
        t = i - ii
        g = lambda a: a[ii] * (1 - t) + a[ii + 1] * t
        ad = np.abs(d)
        right = d > 0
        ez = np.where(right, g(edgeZ[1]), g(edgeZ[0]))
        x, y = XY[:, 0], XY[:, 1]
        if name == 'saltback':
            hill = 14 + .16 * np.minimum(ad, 900) + 46 * (fbm(x, y, .0016, 5, 40, True) + .15) * smooth01(60, 700, ad) + 10 * fbm(x, y, .008, 3, 41)
            wid = 190 * g(landR) + 60 * noise2(x * .004, y * .004, 44)
            rgt = np.where(ad < 71 + wid, ez + 0 * x, -12.) * 1.0
            k = smooth01(71 + wid * .6, 110 + wid, ad)
            rgt = ez * (1 - k) + (-12 + 5 * fbm(x, y, .01, 3, 45)) * k
            isl = 120 * np.maximum(fbm(x, y, .0011, 4, 47) - .30, 0) * smooth01(900, 1500, ad)
            rgt = np.where(isl > 6, isl * 1.6 - 10, rgt)
            for si, di, ra, hh in C['isles']:
                c0 = road.point(np.array([si * 1.]), np.array([di * 1.]))[0]
                rr_ = np.hypot(x - c0[0], y - c0[1]) + 14 * noise2(x * .02, y * .02, 48)
                rgt = np.maximum(rgt, -12 + (hh + 12) * smooth01(ra, ra * .55, rr_) + 2.5 * fbm(x, y, .03, 3, 49) * (rr_ < ra))
            lb = g(landL)
            m = np.where(right, rgt, hill * lb + (-12 + 26 * smooth01(180, 420, ad) + hill * smooth01(200, 700, ad)) * (1 - lb))
        elif name == 'kiln':
            f = fbm(x, y, .0011, 4, 40)
            q = fbm(x, y, .008, 3, 42)
            mesa = 62 * smooth01(.10, .17, f + q * .03) + 34 * smooth01(.24, .285, f + q * .03) + 26 * smooth01(.36, .39, f)
            m = 26 + 5 * fbm(x, y, .004, 3, 41) + mesa * smooth01(60, 260, ad)
            can = np.where(right, g(WT[1][NAMES.index('canyon')]), g(WT[0][NAMES.index('canyon')]))
            br = np.where(right, g(WT[1][NAMES.index('bridge')] + WT[1][NAMES.index('gorge')]), g(WT[0][NAMES.index('bridge')]))
            m = m + 34 * can * (1 - smooth01(200, 600, ad)) - 52 * gauss_like(br) * (1 - smooth01(180, 420, ad))
        elif name == 'mercy':
            wl = g(landR)
            m = np.where(right, np.where(ad > 72 + 260 * wl, -7., 3.0), np.where(ad > 95 + 420 * g(landL), np.where(g(landL) > .5, 3.0, -7.), np.where(g(landL) > .5, 3.0, -7.)))
        else:
            r = fbm(x, y, .0014, 5, 40, True)
            m = ez + (150 * (r + .12) + .10 * ad) * smooth01(90, 700, ad) + 12 * fbm(x, y, .007, 3, 41) * smooth01(70, 160, ad)
            lk = np.where(right, g(WT[1][NAMES.index('lake')]), 0)
            m = m * (1 - lk) + lk * np.where(ad < 380, ez, ez + (ad - 380) * .35 + 60 * (r + .3) * smooth01(380, 800, ad))
        k = smooth01(70, 190, ad)
        h = ez * (1 - k) + m * k
        if name == 'mercy':
            h = np.where(ad < 76, ez, m)
        h = np.where(ad < 70, ez - 1.2 - (70 - ad) * .22, h - .05)
        return h, s, d, end

    def gauss_like(v):
        return v
    cell = 18.
    lo, hi = road.P[:, :2].min(0) - 520, road.P[:, :2].max(0) + 520
    gx, gy = np.arange(lo[0], hi[0], cell), np.arange(lo[1], hi[1], cell)
    GX, GY = np.meshgrid(gx, gy, indexing='ij')
    XY = np.column_stack([GX.ravel(), GY.ravel()])
    H, gs, gd, gend = height(XY)
    nx, ny = len(gx), len(gy)
    Hs = H.reshape(nx, ny).copy()
    wb = (smooth01(85, 240, np.abs(gd))).reshape(nx, ny)
    for _ in range(26):
        P_ = np.pad(Hs, 1, mode='edge')
        Hs += wb * .8 * ((P_[2:, 1:-1] + P_[:-2, 1:-1] + P_[1:-1, 2:] + P_[1:-1, :-2]) / 4 - Hs)
    H = Hs.ravel()
    height0 = height

    def height(P2):
        h, s_, d_, e_ = height0(P2)
        u = np.clip((P2[:, 0] - gx[0]) / cell, 0, nx - 1.001)
        v = np.clip((P2[:, 1] - gy[0]) / cell, 0, ny - 1.001)
        a, b = u.astype(int), v.astype(int)
        fu, fv = u - a, v - b
        hb = (Hs[a, b] * (1 - fu) + Hs[a + 1, b] * fu) * (1 - fv) + (Hs[a, b + 1] * (1 - fu) + Hs[a + 1, b + 1] * fu) * fv
        k_ = smooth01(66, 84, np.abs(d_)) * (np.abs(d_) < 440)
        return h * (1 - k_) + hb * k_, s_, d_, e_
    FP = np.column_stack([XY, H])
    idx = np.arange(nx * ny).reshape(nx, ny)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    ad = np.abs(gd)
    keep = (ad[q].min(1) < 440) & (ad[q].max(1) > 60)
    if sea:
        keep &= H[q].max(1) > -9
    q = q[keep]
    # far horizon
    cell2 = 95.
    lo2, hi2 = road.P[:, :2].min(0) - 4600, road.P[:, :2].max(0) + 4600
    hx, hy = np.arange(lo2[0], hi2[0], cell2), np.arange(lo2[1], hi2[1], cell2)
    HX, HY = np.meshgrid(hx, hy, indexing='ij')
    XY2 = np.column_stack([HX.ravel(), HY.ravel()])
    H2, hs, hd, _ = height0(XY2)
    ad2 = np.abs(hd)
    B_ = H2.reshape(len(hx), len(hy)).copy()
    wb = smooth01(420, 1300, ad2).reshape(B_.shape)
    for _ in range(60):
        P_ = np.pad(B_, 1, mode='edge')
        B_ += wb * .8 * ((P_[2:, 1:-1] + P_[:-2, 1:-1] + P_[1:-1, 2:] + P_[1:-1, :-2]) / 4 - B_)
    H2 = B_.ravel()
    H2 = np.where(ad2 < 430, H2 - 16, H2 - 2)
    if name in ('saltback', 'widow'):
        big = fbm(XY2[:, 0], XY2[:, 1], .00042, 5, 60, True)
        H2 = np.where((hd < 0) | (name == 'widow'), H2 + 420 * np.maximum(big + .05, 0) * smooth01(900, 3400, ad2) * (1. if name == 'widow' else .55), H2)
    if name == 'kiln':
        big = fbm(XY2[:, 0], XY2[:, 1], .0005, 4, 60)
        H2 = H2 + 190 * smooth01(.02, .10, big) * smooth01(900, 1900, ad2) + 110 * smooth01(.2, .26, big) * smooth01(1200, 2600, ad2)
    if name == 'mercy':
        H2 = np.where(H2 < 0, -7, H2)
    HP = np.column_stack([XY2, H2])
    n2x, n2y = len(hx), len(hy)
    id2 = np.arange(n2x * n2y).reshape(n2x, n2y)
    q2 = np.stack([id2[:-1, :-1], id2[1:, :-1], id2[1:, 1:], id2[:-1, 1:]], -1).reshape(-1, 4)
    k2 = (ad2[q2].max(1) > 395) & (ad2[q2].min(1) < 4500)
    if sea:
        k2 &= H2[q2].max(1) > -4
    q2 = q2[k2]
    print('t strips+land %.1f' % (time.time() - t0), 'far quads', len(q), 'horizon', len(q2))
    # ---------------------------------------------------------------- road
    rc = np.array([-9., -7.9, -6.6, -3.3, 0, 3.3, 6.6, 7.9, 9.])
    RP = road.point(rs[:, None], rc[None])
    RN = grid_normals(RP)
    RN[RN[..., 2] < 0] *= -1
    # ---------------------------------------------------------------- structures
    st = Soup()
    solids = []

    def rows(a, b):
        return np.arange(max(0, a), min(road.L - 2, b) + .1, SROW)

    def line(s, d, dz):
        return road.point(s, d, dz)
    limit = np.full((2, nr), 23.)
    limit_kind = np.zeros((2, nr))
    for k, side in ((0, 0), (1, 1)):
        for nm, lim in (('rise', 12.4), ('canyon', 12.4), ('drop', 11.5), ('gorge', 11.5), ('beach', 21.), ('bridge', 9.3), ('tunnel', 9.3), ('street', 9.3), ('dock', 9.3), ('slope', 16.), ('lake', 23.)):
            limit[side] = np.where(WT[side][NAMES.index(nm)] > .35, np.minimum(limit[side], lim), limit[side])
            limit_kind[side] = np.where((WT[side][NAMES.index(nm)] > .35) & (lim < 13), 1, limit_kind[side])
    for a, b, sd, kind in C['barriers']:
        s = rows(a, b)
        side = 1 if sd > 0 else 0
        m = (rs >= a) & (rs <= b)
        limit[side][m] = 9.3
        limit_kind[side][m] = 2 if kind == 'rail' else 1
        T = np.gradient(line(s, sd * 9.4, 0), axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        up = np.tile([0, 0, 1.], (len(s), 1))
        rt = np.cross(T, up)
        if kind == 'rail':
            prof = [(.0, .40), (-.05, .455), (-.05, .52), (.0, .575), (.0, .625), (-.05, .68), (-.05, .745), (.0, .80)]
            Ls = [line(s, sd * (EDGE + .42 + x), z) for x, z in prof]
            st.profile(Ls, 'galv', [.75, .85, .9, .8, .8, .95, 1, 1], flipn=sd < 0)
            st.profile([line(s, sd * (EDGE + .44), .80), line(s, sd * (EDGE + .44), .40)], 'galv', [.8, .6], flipn=sd < 0)
            c = line(s, sd * (EDGE + .56), .35)
            st.box(c, rt, T, up, .05, .07, .48, 'galv', .8)
            r = s[::4]
            st.box(line(r, sd * (EDGE + .36), .60), rt[::4], T[::4], up[::4], .02, .05, .05, 'sodium')
        elif kind == 'jersey':
            prof = [(0, 0), (.03, .08), (.18, .33), (.25, .88), (.43, .88), (.50, .33), (.65, .0)]
            st.profile([line(s, sd * (EDGE + .08 + x), z) for x, z in prof], 'concrete', [.55, .6, .8, 1, 1, .8, .5], flipn=sd < 0)
            for t in range(0, len(s) - 1, 4):
                st.box(line(s[t:t + 1], sd * (EDGE + .20), .60), rt[t:t + 1], T[t:t + 1], up[t:t + 1], .05, .30, .10, 'rail_red' if (t // 4) % 2 else 'rail_wht')
        elif kind == 'via':
            prof = [(0, 0), (.03, .08), (.18, .33), (.25, .95), (.50, .95), (.55, -.2), (.95, -.4), (.95, -1.5), (-1.6, -2.1)]
            st.profile([line(s, sd * (EDGE + .08 + x), z) for x, z in prof], 'concrete', [.55, .6, .8, 1, 1, .9, .8, .7, .4], flipn=sd < 0)
            st.profile([line(s, sd * (EDGE + .30), .962), line(s, sd * (EDGE + .36), .962)], 'neon_cyan' if sd > 0 else 'neon_pink', flipn=sd < 0)
        elif kind == 'stone':
            ns = lambda q0: .05 * noise2(s * .7, np.full(len(s), q0), 5)
            prof = [(0, -.1), (.03, .45), (.06, .78), (.16, .86), (.44, .86), (.54, .78), (.58, .4), (.60, -.7)]
            st.profile([line(s, sd * (EDGE + .45 + x + ns(x * 9)), z + ns(x * 5 + 3)) for x, z in prof], 'stone', [.5, .75, .95, 1, 1, .95, .7, .5], flipn=sd < 0)
    # bridges
    for a, b, kind, mat in C['bridges'] + [(x, y, 'via', 'concrete') for x, y in C.get('viaducts', [])]:
        s = rows(a, b)
        T = np.gradient(line(s, 0, 0), axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        up = np.tile([0, 0, 1.], (len(s), 1))
        rt = np.cross(T, up)
        for sd in (-1, 1):
            m = (rs >= a) & (rs <= b)
            limit[1 if sd > 0 else 0][m] = 9.3
            limit_kind[1 if sd > 0 else 0][m] = 1
            if kind != 'via':
                prof = [(0, 0), (.03, .06), (.05, .24), (.75, .26), (.78, -.1), (.95, -.3), (.95, -1.7), (.6, -1.9)]
                st.profile([line(s, sd * (EDGE + x), z) for x, z in prof], mat if kind != 'susp' else 'concrete', [.6, .7, .9, 1, .9, .85, .7, .5], flipn=sd < 0)
                for z in (.55, .82, 1.08):
                    st.tube(line(s, sd * (EDGE + .5), z), .035 if z < 1 else .05, mat if kind == 'susp' else 'galv', 5)
                st.box(line(s, sd * (EDGE + .5), .64), rt, T, up, .05, .05, .46, mat if kind == 'susp' else 'galv')
        st.profile([line(s, d, -2.05) for d in (-9.7, -4, 4, 9.7)], 'concrete_dk', [.4, .3, .3, .4], flipn=True)
        # piers down to the ground
        step = 44. if kind != 'susp' else 120.
        ps = np.arange(a + 30, b - 26, step)
        if kind in ('arch', 'via'):
            for s1 in ps:
                i = int(s1 / ROW)
                gz = min(ST[0][i, 0, 2], ST[1][i, 0, 2]) - 1.5
                f = road.at(np.array([s1]))
                p = f(road.P)[0]
                tt, rr = np.append(f(road.T)[0], 0), np.append(f(road.R)[0], 0)
                top = p[2] - 2.0
                if top - gz < 2.5:
                    continue
                zc = np.array([p[0], p[1], (top + gz) / 2])
                if kind == 'arch':
                    for d in (-5.4, 5.4):
                        st.box([zc + rr * d], [rr], [tt], [(0, 0, 1)], 1.5, 1.3, (top - gz) / 2, mat, .85)
                    st.box([np.array([p[0], p[1], top - .5])], [rr], [tt], [(0, 0, 1)], 8.4, 1.7, .6, mat, .7)
                else:
                    st.box([zc], [rr], [tt], [(0, 0, 1)], 1.9, 1.2, (top - gz) / 2, 'concrete', .7)
                    st.box([np.array([p[0], p[1], top - .4])], [rr], [tt], [(0, 0, 1)], 7.6, 1.4, .55, 'concrete', .6)
        if kind == 'susp':
            span = b - a - 60
            tw = [a + 30 + span * .22, a + 30 + span * .78]
            Ht = 46.
            for s1 in tw:
                f = road.at(np.array([s1]))
                p = f(road.P)[0]
                tt, rr = np.append(f(road.T)[0], 0), np.append(f(road.R)[0], 0)
                for d in (-11.4, 11.4):
                    base, topz = -14. if sea else p[2] - 60, p[2] + Ht
                    st.box([np.array([p[0], p[1], (base + topz) / 2]) + rr * d], [rr], [tt], [(0, 0, 1)], 1.15, 1.6, (topz - base) / 2, mat, .95)
                    st.box([np.array([p[0], p[1], topz + .8]) + rr * d], [rr], [tt], [(0, 0, 1)], 1.5, 2.0, .9, mat)
                    st.box([np.array([p[0], p[1], topz + 2.4]) + rr * d], [rr], [tt], [(0, 0, 1)], .3, .3, .7, 'neon_pink' if name == 'mercy' else 'sodium')
                    st.box([np.array([p[0], p[1], 1.0]) + rr * d], [rr], [tt], [(0, 0, 1)], 3.2, 4.4, 2.4, 'concrete', .8)
                for z in (8.6, 22., 34., Ht - 1.5):
                    st.box([np.array([p[0], p[1], p[2] + z])], [rr], [tt], [(0, 0, 1)], 11.2, .9, 1.0, mat, .9)
                for z0, z1 in ((9.6, 21), (23, 33), (35, Ht - 2.5)):
                    for u in (1, -1):
                        A = np.array([p[0], p[1], p[2] + z0]) - rr * 10.4 * u
                        B2 = np.array([p[0], p[1], p[2] + z1]) + rr * 10.4 * u
                        st.tube(np.linspace(A, B2, 2), .38, mat, 6)
                st.box([np.array([p[0], p[1], p[2] - 3.2])], [rr], [tt], [(0, 0, 1)], 12, 1.8, 1.0, mat, .6)
            cs = np.arange(a + 4, b - 3, 8.)
            sag = np.empty(len(cs))
            for i, x in enumerate(cs):
                if x < tw[0]:
                    t = (tw[0] - x) / (tw[0] - a - 4)
                    sag[i] = Ht * (1 - t) ** 1.35 + .6
                elif x > tw[1]:
                    t = (x - tw[1]) / (b - 4 - tw[1])
                    sag[i] = Ht * (1 - np.clip(t, 0, 1)) ** 1.35 + .6
                else:
                    t = (x - (tw[0] + tw[1]) / 2) / ((tw[1] - tw[0]) / 2)
                    sag[i] = 3.2 + (Ht - 3.2) * t * t
            for d in (-11.4, 11.4):
                c = line(cs, d, 0)
                top = c.copy()
                top[:, 2] += sag
                st.tube(top, .30, mat, 6)
                for i in range(len(cs)):
                    if sag[i] > 1.4:
                        st.tube(np.stack([c[i] + (0, 0, -.6), top[i]]), .055, 'steel_dk', 4)
                if name == 'mercy':
                    st.box(top + (0, 0, .5), [(1, 0, 0)], [(0, 1, 0)], [(0, 0, 1)], .16, .16, .16, 'neon_cyan')
                st.profile([line(cs, np.sign(d) * (EDGE + 1), -.4), line(cs, np.sign(d) * 11.9, -.4)], mat, flipn=d < 0)
                st.profile([line(cs, np.sign(d) * 11.9, -.4), line(cs, np.sign(d) * 11.9, -2.0)], mat, flipn=d < 0)
    # tunnels
    port = []
    arch = [(9.9, -.15), (9.9, 1.2), (9.9, 3.4), (9.45, 5.0), (8.2, 6.4), (6.0, 7.45), (3.0, 8.0), (0, 8.15)]
    arch = arch + [(-x, z) for x, z in arch[-2::-1]]
    for a, b, lamp in C['tunnels']:
        s = rows(a, b)
        n = len(s)
        dep = np.minimum(s - s[0], s[-1] - s)
        ao = .20 + .75 * np.exp(-dep / 16.)
        Ls = [line(s, x, z) for x, z in arch]
        for j in range(len(arch) - 1):
            sec = Ls[j + 1] - Ls[j]
            T = np.gradient(Ls[j], axis=0)
            N = -np.cross(T, sec)
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            c = np.array([0, 0, 0])
            m = 'tile' if j in (1, 12) else 'tile_band' if j in (0, 13) else 'concrete_dk'
            inward = line(s, 0, 3.) - Ls[j]
            N = np.where(((N * inward).sum(1) < 0)[:, None], -N, N)
            st.strip(Ls[j], Ls[j + 1], N, m, ao)
        for sd in (-1, 1):
            up = np.tile([0, 0, 1.], (n, 1))
            st.strip(line(s, sd * EDGE, .0), line(s, sd * (EDGE + .02), .16), -sd * np.column_stack([road.at(s)(road.R), np.zeros(n)]), 'concrete', ao)
            st.strip(line(s, sd * (EDGE + .02), .16), line(s, sd * 9.9, .18), up, 'concrete', ao)
            ls = np.arange(a + 6, b - 4, 9.)
            f = road.at(ls)
            tt, rr = np.column_stack([f(road.T), np.zeros(len(ls))]), np.column_stack([f(road.R), np.zeros(len(ls))])
            st.box(line(ls, sd * 4.4, 7.45), rr, tt, [(0, 0, 1)], .22, 1.5, .07, lamp)
            st.box(line(ls, sd * 4.4, 7.58), rr, tt, [(0, 0, 1)], .30, 1.6, .10, 'steel_dk', .5)
            st.tube(line(s, sd * 9.7, 4.0), .07, 'steel_dk', 5)
            st.box(line(ls[::3], sd * 9.82, 2.3), rr[::3], tt[::3], [(0, 0, 1)], .06, .35, .22, 'neon_cyan' if name == 'mercy' else 'glow_cool')
        fs = np.arange(a + 60, b - 40, 84.)
        for s1 in fs:
            f = road.at(np.array([s1]))
            tt, rr = np.append(f(road.T)[0], 0), np.append(f(road.R)[0], 0)
            for d in (-1.3, 1.3):
                c = line(np.array([s1 - 1.8, s1 + 1.8]), d, 7.25)
                st.tube(c, .55, 'steel_dk', 10)
        for s1, face in ((a, -1), (b, 1)):
            port.append((s1, face))
    for a, b, openside in C.get('galleries', []):
        s = rows(a, b)
        n = len(s)
        f = road.at(s)
        rr, tt = np.column_stack([f(road.R), np.zeros(n)]), np.column_stack([f(road.T), np.zeros(n)])
        up = np.tile([0, 0, 1.], (n, 1))
        dep = np.minimum(s - s[0], s[-1] - s)
        ao = .45 + .5 * np.exp(-dep / 14.)
        o = openside
        st.strip(line(s, -o * 9.8, -.2), line(s, -o * 9.8, 6.6), o * rr, 'concrete', ao * .8)
        st.strip(line(s, -o * 9.8, 6.6), line(s, o * 10.6, 6.2), -up, 'concrete_dk', ao * .7)
        st.strip(line(s, -o * 10.6, 7.6), line(s, o * 10.9, 7.2), up, 'snowtop')
        st.strip(line(s, o * 10.9, 7.2), line(s, o * 10.9, 6.1), o * rr, 'concrete')
        st.strip(line(s, o * 10.9, 6.1), line(s, o * 10.6, 6.2), -up, 'concrete', .6)
        st.strip(line(s, -o * 10.6, 7.6), line(s, -o * 16, 9.5), up, 'snowtop')
        st.strip(line(s, o * EDGE, 0), line(s, o * 10.8, .05), up, 'concrete', .8)
        st.strip(line(s, o * 10.8, .05), line(s, o * 10.8, -4.), o * rr, 'concrete', .8)
        ps = np.arange(a + 1, b, 7.)
        f = road.at(ps)
        rr, tt = np.column_stack([f(road.R), np.zeros(len(ps))]), np.column_stack([f(road.T), np.zeros(len(ps))])
        st.box(line(ps, o * 10.3, 3.1), rr, tt, [(0, 0, 1)], .42, .34, 3.2, 'concrete', .8)
        st.box(line(ps, 0, 6.15), rr, tt, [(0, 0, 1)], 10.4, .28, .28, 'concrete', .55)
        ls = np.arange(a + 6, b, 14.)
        f = road.at(ls)
        rr, tt = np.column_stack([f(road.R), np.zeros(len(ls))]), np.column_stack([f(road.T), np.zeros(len(ls))])
        st.box(line(ls, -o * 4.5, 6.0), rr, tt, [(0, 0, 1)], .22, 1.2, .07, 'sodium')
        for side in (0, 1):
            m = (rs >= a) & (rs <= b)
            limit[side][m] = 9.3
            limit_kind[side][m] = 1
    inb = np.zeros(nr)
    for a, b, *_ in C['bridges']:
        inb = np.maximum(inb, ((rs >= a) & (rs <= b)) * 1.)
    tun = np.zeros(nr)
    for a, b, *_ in C['tunnels']:
        tun = np.maximum(tun, ((rs >= a) & (rs <= b)) * 1.)
    # power lines and fences
    wires = []
    INST = {}
    for a, b, sd in C['poles']:
        ps = np.arange(a, b, 46.)
        d = sd * (EDGE + 5.2)
        base = []
        for s1 in ps:
            i = min(int(round(s1 / ROW)), nr - 1)
            side = 1 if sd > 0 else 0
            c = np.searchsorted(XX[side][i], 5.2)
            base.append(ST[side][i, c] * 1.)
            solids.append((s1, d, .22))
        base = np.array(base)
        th = road.at(ps)(road.th)
        INST.setdefault('pole_wood', []).append((base, th, np.ones(len(ps)), None))
        rr = np.column_stack([np.cos(th), np.sin(th), np.zeros(len(ps))])
        for off, z in ((-1.17, 9.35), (1.17, 9.35), (-.85, 8.45), (.85, 8.45)):
            A = base + rr * off + (0, 0, z)
            for i in range(len(ps) - 1):
                t = np.linspace(0, 1, 7)[:, None]
                w = A[i] * (1 - t) + A[i + 1] * t
                w[:, 2] -= 1.1 * 4 * (t * (1 - t))[:, 0]
                st.tube(w, .018, 'wire', 3)
    for a, b, sd in C.get('fences', []):
        ps = np.arange(a, b, 5.)
        side = 1 if sd > 0 else 0
        base = []
        for s1 in ps:
            i = min(int(round(s1 / ROW)), nr - 1)
            c = np.searchsorted(XX[side][i], 14.)
            base.append(ST[side][i, c])
        base = np.array(base)
        st.box(base + (0, 0, .5), [(1, 0, 0)], [(0, 1, 0)], [(0, 0, 1)], .05, .05, .65, 'timber', .8)
        for z in (.45, .75, 1.05):
            st.tube(base + (0, 0, z), .012, 'wire', 3)
    print('t structures %.1f' % (time.time() - t0), 'soup verts', st.n)
    # ---------------------------------------------------------------- light baking
    V_, F_ = [], []
    off = 0

    def push(P, F):
        nonlocal off
        V_.append(P)
        F_.append(F + off)
        off += len(P)
    gi = np.arange(nr * KC).reshape(nr, KC)
    qs = np.stack([gi[:-1, :-1], gi[1:, :-1], gi[1:, 1:], gi[:-1, 1:]], -1).reshape(-1, 4)
    for k in (0, 1):
        push(ST[k].reshape(-1, 3), qs)
    # cover above tunnels and ground under bridges
    roof = np.zeros(nr, bool)
    for a, b, *_ in C['tunnels']:
        roof |= (rs >= a - .01) & (rs <= b + .01)
    fill = (roof & ((ST[0][:, 0, 2] - RP[:, 0, 2] > 5) | (ST[1][:, 0, 2] - RP[:, -1, 2] > 5))) | (np.minimum(ST[0][:, 0, 2] - RP[:, 0, 2], ST[1][:, 0, 2] - RP[:, -1, 2]) < -.5)
    KF = 5
    t = np.linspace(0, 1, KF)[None, :, None]
    FPs = ST[0][:, 0][:, None] * (1 - t) + ST[1][:, 0][:, None] * t
    fi = np.arange(nr * KF).reshape(nr, KF)
    fr = np.nonzero(fill[:-1] & fill[1:] & (roof[:-1] == roof[1:]))[0]      # never join the ground below to the roof above
    qf = np.stack([fi[fr][:, :-1], fi[fr][:, 1:], fi[fr + 1][:, 1:], fi[fr + 1][:, :-1]], -1).reshape(-1, 4)
    push(FPs.reshape(-1, 3), qf)
    ri = np.arange(nr * len(rc)).reshape(nr, len(rc))
    qr = np.stack([ri[:-1, :-1], ri[:-1, 1:], ri[1:, 1:], ri[1:, :-1]], -1).reshape(-1, 4)
    push(RP.reshape(-1, 3), qr)
    push(FP, q)
    push(HP, q2)
    if st.n:
        push(np.concatenate(st.P), np.concatenate(st.F))
    VV, FF = np.concatenate(V_), np.concatenate(F_)
    tree = BVHTree.FromPolygons(VV.tolist(), FF.tolist())
    sun = {'saltback': (.72, -.10, .30), 'kiln': (-.55, .35, .62), 'mercy': (.3, .3, .9), 'widow': (.62, .45, .34)}[name]
    sun = V(sun).normalized()
    print('t bvh %.1f' % (time.time() - t0), len(FF))
    rays = [V(d) for d in hemi(12)]

    TN = []
    for k in (0, 1):
        N = face_normals(ST[k]) * (1 if k else -1)
        if N[..., 2].sum() < 0:
            N = -N
        print('overhanging corners', int((N[..., 2] < -.15).sum()))
        TN.append(N)
    import scatter
    sc = scatter.run(name, C, road, rs, nr, nch, ST, TN, XX, WT, NAMES, INST, solids, height, limit, limit_kind, tun, tree, sun)
    print('t scatter %.1f' % (time.time() - t0))
    if C.get('_lift'):
        T_ = [V(q) for q in C['_lift']]
        for off in (-2.6, 2.6):
            for a, b in zip(T_, T_[1:]):
                e = (b - a).cross(V((0, 0, 1))).normalized() * off
                st.tube(np.array([list(a.lerp(b, i / 6) + e - V((0, 0, 1)) * 4 * (i / 6) * (1 - i / 6) * 1.4) for i in range(7)]), .03, 'wire', 3)

    def light(P, N, dist=55.):
        ao, sv = np.empty(len(P)), np.empty(len(P))
        rc_ = tree.ray_cast
        z = V((0, 0, 1))
        for i in range(len(P)):
            nn = V(N[i])
            p = V(P[i]) + nn * .12 + z * .05
            x = nn.orthogonal().normalized()
            y = nn.cross(x)
            o = 0.
            for d in rays:
                h = rc_(p, x * d.x + y * d.y + nn * d.z, dist)
                if h[0] is not None:
                    o += 1 - (h[3] / dist) * .8
            ao[i] = 1 - o / len(rays)
            sv[i] = 0. if rc_(p, sun, 2500.)[0] is not None else 1.
        return ao, sv

    def soften(v, a, b, used, n=3):
        """Coarse hills are lit once per corner, so a hard shadow edge would come out as saw teeth."""
        w = np.zeros(a * b)
        w[used] = 1.
        w, f = w.reshape(a, b), (v * w.ravel()).reshape(a, b)
        for _ in range(n):
            for ax in (0, 1):
                f = (np.roll(f, 1, ax) + 2 * f + np.roll(f, -1, ax)) / 4
                w = (np.roll(w, 1, ax) + 2 * w + np.roll(w, -1, ax)) / 4
        o = v.copy()
        o[used] = (f / np.maximum(w, 1e-6)).ravel()[used]
        return o
    # ---------------------------------------------------------------- write meshes
    if 'terrain' not in bpy.data.materials:
        for m in ('terrain', 'road'):
            bpy.data.materials.new(m)
    obs = []
    for k in (0, 1):
        P, N = ST[k], TN[k]
        ao, sv = light(P.reshape(-1, 3), N.reshape(-1, 3))
        extra = {}
        if name == 'widow':
            extra['ice'] = (WT[k][NAMES.index('lake')][:, None] * smooth01(7, 9, XX[k])).ravel()
        c, rk, gr = colour(name, P.reshape(-1, 3), N.reshape(-1, 3), XX[k].ravel(), extra)
        col = np.column_stack([c, ao])
        lam = scatter.lamplight(sc, road, P.reshape(-1, 3), N.reshape(-1, 3), np.repeat(rs, KC))
        uv, uv2 = np.column_stack([rk, gr]), np.column_stack([sv, lam])
        for ch in range(nch):
            a, b = ch * CH, (ch + 1) * CH + 1
            g2 = np.arange((b - a) * KC).reshape(b - a, KC)
            f = np.stack([g2[:-1, :-1], g2[1:, :-1], g2[1:, 1:], g2[:-1, 1:]], -1).reshape(-1, 4)
            if k == 0:
                f = f[:, ::-1]
            sl = slice(a * KC, b * KC)
            obs.append(mesh_np(f'T_{ch:03d}_{"LR"[k]}', P.reshape(-1, 3)[sl], f[:, ::-1], N.reshape(-1, 3)[sl], col[sl], uv[sl], uv2[sl], 'terrain'))
    print('t strips lit %.1f' % (time.time() - t0))
    if len(qf):
        N = np.tile([0, 0, 1.], (nr * KF, 1))
        P = FPs.reshape(-1, 3)
        c, rk, gr = colour(name, P, N, np.full(len(P), 20.), {})
        sv = np.ones(len(P))
        aof = np.where(P[:, 2] > np.repeat(RP[:, 4, 2], KF), .9, .45)
        for ch in range(nch):
            f = qf[np.isin(qf[:, 0] // KF, np.arange(ch * CH, (ch + 1) * CH))]
            if len(f):
                u, inv = np.unique(f, return_inverse=True)
                obs.append(mesh_np(f'U_{ch:03d}', P[u], inv.reshape(-1, 4), N[u], np.column_stack([c, aof])[u], np.column_stack([rk, gr])[u], np.column_stack([sv, sv * 0])[u], 'terrain'))
    P, N = RP.reshape(-1, 3), RN.reshape(-1, 3)
    ao, sv = light(P + (0, 0, .15), N)
    lam = scatter.lamplight(sc, road, P, N, np.repeat(rs, len(rc)))
    lamroad = lam.reshape(nr, -1)[:, 1:-1].mean(1)
    sunroad = sv.reshape(nr, -1)[:, 1:-1].mean(1)
    for ch in range(nch):
        a, b = ch * CH, (ch + 1) * CH + 1
        nc = len(rc)
        g2 = np.arange((b - a) * nc).reshape(b - a, nc)
        f = np.stack([g2[:-1, :-1], g2[:-1, 1:], g2[1:, 1:], g2[1:, :-1]], -1).reshape(-1, 4)
        sl = slice(a * nc, b * nc)
        sloc = np.repeat(rs[a:b] - rs[a], nc)
        d = np.tile(rc, b - a)
        col = np.column_stack([np.repeat(tun[a:b], nc), np.repeat(inb[a:b], nc), np.clip(lam[sl] / 2., 0, 1), ao[sl]])
        obs.append(mesh_np(f'R_{ch:03d}', P[sl], f, N[sl], col, np.column_stack([d, sloc]), np.column_stack([sv[sl], np.zeros(len(d))]), 'road'))
    print('t road lit %.1f' % (time.time() - t0))
    # far tiles
    vn = np.zeros((len(FP), 3))
    G = FP.reshape(nx, ny, 3)
    vn = grid_normals(G).reshape(-1, 3)
    vn[vn[:, 2] < 0] *= -1
    used = np.unique(q)
    ao, sv = np.ones(len(FP)), np.ones(len(FP))
    ao[used], sv[used] = light(FP[used], vn[used], 160.)
    ao, sv = soften(ao, nx, ny, used), soften(sv, nx, ny, used)
    c, rk, gr = colour(name, FP, vn, np.full(len(FP), 40.), {'ice': ((np.interp(gs, rs, WT[1][NAMES.index('lake')]) * (gd > 0) * (np.abs(gd) < 400)) if name == 'widow' else None)})
    tile = 26
    tid = (q[:, 0] // ny // tile) * 1000 + (q[:, 0] % ny) // tile
    for t_ in np.unique(tid):
        f = q[tid == t_]
        u, inv = np.unique(f, return_inverse=True)
        obs.append(mesh_np(f'F_{t_}', FP[u], inv.reshape(-1, 4), vn[u], np.column_stack([c, ao])[u], np.column_stack([rk, gr])[u], np.column_stack([sv, np.zeros(len(sv))])[u], 'terrain'))
    vn = grid_normals(HP.reshape(n2x, n2y, 3)).reshape(-1, 3)
    vn[vn[:, 2] < 0] *= -1
    c, rk, gr = colour(name, HP, vn, np.full(len(HP), 40.), {})
    used = np.unique(q2)
    ao, sv = np.ones(len(HP)), np.ones(len(HP))
    if len(used):
        ao[used], sv[used] = light(HP[used] + (0, 0, 2.), vn[used], 600.)
        ao, sv = soften(ao, n2x, n2y, used), soften(sv, n2x, n2y, used)
        tid = (q2[:, 0] // n2y // 30) * 1000 + (q2[:, 0] % n2y) // 30
        for t_ in np.unique(tid):
            f = q2[tid == t_]
            u, inv = np.unique(f, return_inverse=True)
            obs.append(mesh_np(f'H_{t_}', HP[u], inv.reshape(-1, 4), vn[u], np.column_stack([c, ao])[u], np.column_stack([rk, gr])[u], np.column_stack([sv, np.zeros(len(sv))])[u], 'terrain'))
    print('t land lit %.1f' % (time.time() - t0))
    q8 = road.P[::8, :2]

    def chunk_of(p):
        out = np.empty(len(p), int)
        for a in range(0, len(p), 5000):
            out[a:a + 5000] = ((p[a:a + 5000, None, :2] - q8[None]) ** 2).sum(2).argmin(1)
        return np.clip(out * 16 // int(ROW * CH), 0, nch - 1)
    SP, SN = np.concatenate(st.P), np.concatenate(st.N)
    ns = nearest(road, SP[:, :2])[0]
    slam = scatter.lamplight(sc, road, SP, SN, ns)
    ssv = np.array([0. if tree.ray_cast(V(SP[i]) + V(SN[i]) * .08, sun, 2500.)[0] is not None else 1. for i in range(len(SP))])
    i0 = 0
    for j in range(len(st.U2)):
        m_ = len(st.U2[j])
        st.U2[j][:, 0], st.U2[j][:, 1] = slam[i0:i0 + m_], 1 - ssv[i0:i0 + m_]
        i0 += m_
    obs += st.build('S', chunk_of)
    print('t structures lit %.1f' % (time.time() - t0))
    # portals: a cut slab with an arched mouth
    for i, (s1, face) in enumerate(port):
        w, h = (24., 17.5) if name != 'mercy' else (24., 12.5)
        out = [V((-w, -7)), V((w, -7)), V((w, h - 5)), V((w * .62, h)), V((-w * .62, h)), V((-w, h - 5))]
        hole = [V((x, z)) for x, z in arch]
        hole = [V((9.9, -6.9))] + hole + [V((-9.9, -6.9))]
        ob = plate(out, 2.6, 0, 'XZ', 'concrete' if name in ('mercy',) else 'stone', .12, holes=[hole], res=1)
        parts = [ob]
        ring = [V((x * 1.02, z * 1.01)) for x, z in arch]
        big = [V((x * 1.12, z * 1.10 + .05)) for x, z in arch]
        parts.append(plate(big + ring[::-1], 3.2, 0, 'XZ', 'concrete', .06))
        f = road.at(np.array([s1]))
        p, th = f(road.P)[0], f(road.th)[0]
        M4 = Matrix.Translation(V(p)) @ Matrix.Rotation(th, 4, 'Z')
        if name == 'mercy':
            label = 'MERCY TUNNEL' if i < 2 else 'DOCKSIDE'
            for z, m_, sz in ((10.4, 'neon_pink' if i < 2 else 'neon_cyan', 1.7),):
                parts.append(text(label, sz, .12, m_, Matrix.Translation((0, face * 1.75, z)) @ (Matrix.Rotation(pi, 4, 'Z') if face > 0 else Matrix.Identity(4)) @ Matrix.Rotation(pi / 2, 4, 'X'), 'CooperHewitt-Heavy', res=2))
        j = join(parts, f'P_{i:03d}', 30)
        xf(j, M4)
        j['chunk'] = 0
        bake([j], 2.2, 14, .9)
        o = V(p)
        xf(j, Matrix.Translation(-o))
        j.location = o
        cid = int(np.clip(s1 // (ROW * CH), 0, nch - 1))
        j.name = f'S_{cid:03d}_P{i}'
        j.data.materials.clear()
        j.data.materials.append(bpy.data.materials.get('struct') or bpy.data.materials.new('struct'))
        lv = np.zeros(len(j.data.loops), np.int32)
        j.data.loops.foreach_get('vertex_index', lv)
        jv = [o + v.co + v.normal * .1 for v in j.data.vertices]
        js = np.array([0. if tree.ray_cast(q_, sun, 2500.)[0] is not None else 1. for q_ in jv])
        u2 = np.column_stack([np.zeros(len(jv)), js])[lv].astype(np.float32)
        j.data.uv_layers['paint'].data.foreach_set('uv', u2.ravel())
        obs.append(j)
    print('meshes', len(obs), 'tris', tris(obs))
    scatter.save(name, C, road, rs, nr, nch, ST, XX, sc, limit, limit_kind, tun, sunroad, lamroad)
    export('t_' + name, obs, single_mat=False)
    print('t done %.1f' % (time.time() - t0))


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:][0])
