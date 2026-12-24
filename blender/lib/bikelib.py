"""Motorcycle components.  Everything is parametric so each bike can be tuned like a real spec sheet."""
from kit import *


def beam(path, w, t, up=(1, 0, 0), mat='alu', e=4., n=10, sub=4, mats=None, caps=True):
    """Rounded-rectangle bar along a path.  t is measured along `up`, w across it."""
    P = catmull(path, sub) if sub else [V(p) for p in path]
    U = V(up)
    rings = []
    m = len(P)
    for i, p in enumerate(P):
        T = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized()
        Z = (U - T * U.dot(T)).normalized()
        X = T.cross(Z)
        k = i / (m - 1)
        ww, tt = lerp_list(w, k) / 2, lerp_list(t, k) / 2
        r = []
        for j in range(n):
            a = 2 * pi * (j + .5) / n
            c, s = cos(a), sin(a)
            r.append(p + X * ww * math.copysign(abs(c) ** (2 / e), c) + Z * tt * math.copysign(abs(s) ** (2 / e), s))
        rings.append(r)
    return loft(rings, mat, caps, mats=mats)


def shell(stations, mat='paint_a', sub=2, crease=(), mats=None, caps=True, th=None):
    """Symmetric body panel.  stations: [(y, [(x, z) from top centre round to bottom centre])]"""
    rings = []
    for y, half in stations:
        yy = [y] * len(half) if not hasattr(y, '__len__') else y
        R = [V((x, yv, z)) for (x, z), yv in zip(half, yy)]
        L = [V((-x, yv, z)) for (x, z), yv in list(zip(half, yy))[1:-1]]
        rings.append(R + L[::-1])
    m = len(stations[0][1])
    n = len(rings[0])

    def mm(i, k):
        kk = k if k < m - 1 else n - 1 - k
        return mats(i, kk) if mats else mat
    ob = loft(rings, mat, caps, mats=mm)
    if crease:
        me = ob.data
        at = me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
        want = {}
        for row, amount in crease:
            for k in {row, (n - row) % n}:
                want[k] = amount
        for e in me.edges:
            a, b = e.vertices
            if a % n == b % n and a % n in want and abs(a - b) == n:
                at.data[e.index].value = want[a % n]
    if th:
        solid(ob, th)
    if sub:
        subsurf(ob, sub)
    return ob


def arc_shell(center, R, a0, a1, section, mat='paint_a', n=14, th=.003, sub=1, taper=None):
    """Fender: an open section [(x, dr)] swept round an axle.  Angles in degrees, 90 = straight up, 0 = forward."""
    cy, cz = center
    rings = []
    for i in range(n + 1):
        t = i / n
        a = rad(a0 + (a1 - a0) * t)
        k = taper(t) if taper else 1.
        rings.append([V((x * k, cy + (R + d) * cos(a), cz + (R + d) * sin(a))) for x, d in section])
    ob = loft(rings, mat, False, closed=False)
    solid(ob, th, 0)
    if sub:
        subsurf(ob, sub)
    return ob


# ------------------------------------------------------------------ wheels
def tyre_profile(R, W, rim=.218):
    bw = W * .39
    H = R - rim
    p = [(-bw, rim), (-bw * 1.13, rim + H * .14), (-W * .498, rim + H * .42), (-W * .478, rim + H * .62),
         (-W * .405, rim + H * .80), (-W * .29, rim + H * .925), (-W * .15, rim + H * .985), (0, R)]
    return p + [(-a, r) for a, r in reversed(p[:-1])]


def on_tyre(prof, a):
    for (a0, r0), (a1, r1) in zip(prof, prof[1:]):
        if a0 <= a <= a1 and a1 > a0:
            return r0 + (r1 - r0) * (a - a0) / (a1 - a0)
    return prof[len(prof) // 2][1]


def tyre(R, W, rim=.218, tread='sport', segs=72):
    prof = tyre_profile(R, W, rim)
    lathe(prof, segs, 'rubber')
    v, f = [], []
    if tread == 'sport':
        N = 17
        for k in range(N):
            for side in (-1, 1):
                for a0, a1, sw, w in ((.03, .30, .16, .0034), (.17, .425, -.10, .0028)):
                    base = 2 * pi * (k + (.5 if side > 0 else 0) + (.42 if sw < 0 else 0)) / N
                    st = len(v)
                    m = 7
                    for i in range(m + 1):
                        t = i / m
                        a = W * (a0 + (a1 - a0) * t)
                        r = on_tyre(prof, a) + .0009
                        th = base + sw * (t ** 1.4)
                        hw = w * (1 - .55 * abs(2 * t - 1) ** 3) / R
                        for q in (-hw, hw):
                            v.append((side * a, r * cos(th + q), r * sin(th + q)))
                    for i in range(m):
                        q = st + i * 2
                        f.append((q, q + 1, q + 3, q + 2) if side > 0 else (q, q + 2, q + 3, q + 1))
        raw(v, f, 'tread')
    elif tread == 'knob':
        N = 34
        for k in range(N):
            for a, off, ww, ll in ((0, 0, .030, .034), (.034, .5, .022, .030), (-.034, .5, .022, .030), (.057, 0, .016, .030), (-.057, 0, .016, .030)):
                a *= W / .14
                th = 2 * pi * (k + off) / N
                r = on_tyre(prof, a)
                tilt = math.degrees(atan2(on_tyre(prof, a - .004) - on_tyre(prof, a + .004), .008))
                m = Matrix.Rotation(th, 4, 'X') @ TR((a, 0, r + .004), (0, tilt, 0))
                xf(box((ww, ll, .020), mat='rubber', bv=0, taper=(.8, .82)), m)
    elif tread == 'classic':
        N = 40
        for k in range(N):
            for side in (-1, 1):
                th = 2 * pi * (k + (.5 if side > 0 else 0)) / N
                for a0, a1, sw in ((.05, .20, .05), (.24, .41, -.04)):
                    st = len(v)
                    for i in range(4):
                        t = i / 3
                        a = W * (a0 + (a1 - a0) * t)
                        r = on_tyre(prof, a) + .0009
                        for q in (-.0032 / R, .0032 / R):
                            v.append((side * a, r * cos(th + sw * t + q), r * sin(th + sw * t + q)))
                    for i in range(3):
                        q = st + i * 2
                        f.append((q, q + 1, q + 3, q + 2) if side > 0 else (q, q + 2, q + 3, q + 1))
        raw(v, f, 'tread')
    for s in (-1, 1):  # moulded ring on the sidewall
        rr = R - (R - rim) * .60
        lathe([(s * (W * .497), rr - .004), (s * (W * .508), rr - .002), (s * (W * .508), rr + .002), (s * (W * .495), rr + .004)], segs, 'rubber')


def rim_barrel(W, rim=.218, mat='gloss', lip='paint_a', segs=56):
    bw = W * .39
    lathe([(-bw - .004, rim + .003), (-bw - .007, rim - .003), (-bw - .003, rim - .010), (-bw + .010, rim - .016), (-bw * .45, rim - .030),
           (bw * .45, rim - .030), (bw - .010, rim - .016), (bw + .003, rim - .010), (bw + .007, rim - .003), (bw + .004, rim + .003)], segs, mat)
    if lip:
        for s in (-1, 1):
            lathe([(s * (bw + .0045), rim - .0085), (s * (bw + .0085), rim - .004), (s * (bw + .0078), rim - .0005)], segs, lip)


def spokes(style, W, rim=.218, mat='gloss', accent=None):
    r1 = rim - .026
    if style == 'y5':
        for k in range(5):
            m = Matrix.Rotation(2 * pi * k / 5, 4, 'X')
            xf(beam([(0, 0, .034), (0, 0, .075), (0, 0, .112)], [.040, .030, .034], [W * .30, .034, .026], mat=mat), m)
            for s in (-1, 1):
                a = s * rad(15)
                xf(beam([(0, s * .006, .104), (0, s * .020, .142), (0, r1 * sin(a), r1 * cos(a))], [.022, .016, .022], [.026, .022, W * .28], mat=mat), m)
    elif style == 'blade10':
        for k in range(10):
            m = Matrix.Rotation(2 * pi * k / 10, 4, 'X')
            s = 1 if k % 2 else -1
            xf(beam([(s * W * .10, 0, .036), (s * W * .16, .010, .11), (s * W * .30, -.004, r1)], [.020, .011, .016], [.030, .018, .024], mat=mat), m)
    elif style == 'tri3':
        for k in range(3):
            m = Matrix.Rotation(2 * pi * k / 3, 4, 'X')
            for s in (-1, 1):
                a0, a1 = s * rad(26), s * rad(9)
                xf(beam([(0, .04 * sin(a0), .04 * cos(a0)), (0, .11 * sin(a1 * 1.5), .11 * cos(a1 * 1.5)), (0, r1 * sin(s * rad(24)), r1 * cos(s * rad(24)))],
                        [.026, .018, .026], [.036, .028, W * .30], mat=mat), m)
            xf(beam([(0, -.055, .165), (0, 0, .172), (0, .055, .165)], [.012, .016, .012], .018, mat=mat), m)
    elif style == 'slab5':
        for k in range(5):
            m = Matrix.Rotation(2 * pi * k / 5, 4, 'X')
            xf(beam([(0, .008, .034), (0, .016, .11), (0, -.012, r1)], [.052, .034, .058], [W * .34, .030, W * .30], mat=mat, e=5), m)
            xf(beam([(W * .11, .011, .050), (W * .09, .016, .11), (W * .12, -.006, r1 - .016)], [.016, .010, .016], .008, mat=accent or 'alu', e=5), m)
    elif style == 'wire':
        for k in range(36):
            a = 2 * pi * k / 36
            s = 1 if k % 2 else -1
            b = a + (rad(26) if (k // 2) % 2 else rad(-26))
            rod((s * .032, .036 * sin(b), .036 * cos(b)), (s * .006, r1 * sin(a), r1 * cos(a)), .0019, 'chrome', 5, bv=0)
            m = Matrix.Rotation(-a, 4, 'X')
            xf(cyl(.0034, .014, (s * .006, 0, r1 - .004), (0, 0, 1), 'steel', 6, 0), m)
    elif style == 'solid':
        for s in (-1, 1):
            lathe([(s * W * .20, .040), (s * W * .30, .060), (s * W * .32, .12), (s * W * .30, r1 + .004)], 48, mat)
            for k in range(9):
                m = Matrix.Rotation(2 * pi * k / 9, 4, 'X')
                xf(beam([(s * W * .315, .010, .072), (s * W * .325, .020, .13), (s * W * .312, .012, r1 - .012)], [.006, .012, .018], .004, mat=accent or 'satin'), m)


def disc_rotor(x, r_out=.155, r_in=.112, wave=True, carrier='gold', side=1, holes=2, arms=6):
    n = 60
    if wave:
        out = [V(((r_out + .0035 * cos(10 * 2 * pi * i / n)) * cos(2 * pi * i / n), (r_out + .0035 * cos(10 * 2 * pi * i / n)) * sin(2 * pi * i / n))) for i in range(n)]
    else:
        out = circle2(0, 0, r_out, 56)
    hs = [circle2(0, 0, r_in, 40)]
    for q in range(holes):
        rr = r_in + (r_out - r_in) * ((q + 1) / (holes + 1))
        for k in range(16):
            a = 2 * pi * (k + .5 * q) / 16
            hs.append(circle2(rr * cos(a), rr * sin(a), .0042, 5))
    plate(out, .0045, x, 'YZ', 'disc', 0, hs)
    for k in range(arms):
        m = Matrix.Rotation(2 * pi * k / arms, 4, 'X')
        xf(beam([(x - side * .012, .012, .040), (x - side * .004, .004, .075), (x, 0, r_in + .006)], [.024, .012, .016], .006, mat=carrier, sub=3), m)
        xf(cyl(.0065, .009, (x, 0, r_in + .004), (1, 0, 0), 'steel', 10, .001), m)


def hub(w=.10, r=.034, mat='satin', bore='steel'):
    lathe([(-w / 2, 0), (-w / 2, r * .62), (-w / 2 + .006, r * .80), (-w / 2 + .012, r * 1.05), (-w * .2, r * 1.22), (w * .2, r * 1.22),
           (w / 2 - .012, r * 1.05), (w / 2 - .006, r * .80), (w / 2, r * .62), (w / 2, 0)], 28, mat)
    cyl(r * .42, w + .012, (0, 0, 0), (1, 0, 0), bore, 14)


def sprocket(x, r, teeth=40, mat='gold', holes=5):
    o = []
    for i in range(teeth):
        a = 2 * pi * i / teeth
        s = 2 * pi / teeth
        o += [V(((r - .004) * cos(a - s * .30), (r - .004) * sin(a - s * .30))), V((r * 1.035 * cos(a - s * .08), r * 1.035 * sin(a - s * .08))),
              V((r * 1.035 * cos(a + s * .08), r * 1.035 * sin(a + s * .08))), V(((r - .004) * cos(a + s * .30), (r - .004) * sin(a + s * .30)))]
    hs = [circle2(0, 0, r * .36, 20)]
    for k in range(holes):
        a0 = 2 * pi * k / holes
        hw = pi / holes * .62
        hs.append([V((q * cos(a), q * sin(a))) for q, a in ((r * .52, a0 - hw * .8), (r * .52, a0), (r * .52, a0 + hw * .8), (r * .80, a0 + hw), (r * .82, a0), (r * .80, a0 - hw))])
    plate(o, .005, x, 'YZ', mat, .0006, hs)


def chain(x, front, rear, mat='steel', pitch=.0159):
    """front / rear: (y, z, r).  Walks the belt line and drops real link plates on it."""
    (y0, z0, r0), (y1, z1, r1) = front, rear
    d = V((y1 - y0, z1 - z0))
    L = d.length
    base = atan2(d.y, d.x)
    off = math.asin((r1 - r0) / L)
    pts = []
    # outer tangents of two circles
    a_up = base - pi / 2 - off
    a_dn = base + pi / 2 + off
    f = lambda c, r, a: V((c[0] + r * cos(a), c[1] + r * sin(a)))
    A, B = f((y0, z0), r0, a_up), f((y1, z1), r1, a_up)
    C, D = f((y1, z1), r1, a_dn), f((y0, z0), r0, a_dn)
    pts += [A.lerp(B, i / 40) for i in range(40)]
    span = (a_dn - a_up)
    pts += [f((y1, z1), r1, a_up + span * i / 30) for i in range(30)]
    pts += [C.lerp(D, i / 40) - V((0, .006 * sin(pi * i / 40))) for i in range(40)]
    span2 = 2 * pi - span
    pts += [f((y0, z0), r0, a_dn + span2 * i / 12) for i in range(12)]
    pts.append(pts[0])
    acc, out = 0., []
    for a, b in zip(pts, pts[1:]):
        l = (b - a).length
        while acc < l and l > 1e-9:
            p = a.lerp(b, acc / l)
            out.append((p, (b - a).normalized()))
            acc += pitch
        acc -= l
    v, fa = [], []
    for i, (p, t) in enumerate(out):
        nrm = V((-t.y, t.x))
        w = .0052 if i % 2 else .0038
        for s in (-1, 1):
            b = len(v)
            for q, (u, h) in ((0, (-.0074, -.0034)), (0, (.0074, -.0034)), (0, (.0074, .0034)), (0, (-.0074, .0034))):
                pp = p + t * u + nrm * h
                v.append((x + s * w, pp.x, pp.y))
            for q, (u, h) in ((0, (-.0074, -.0034)), (0, (.0074, -.0034)), (0, (.0074, .0034)), (0, (-.0074, .0034))):
                pp = p + t * u + nrm * h
                v.append((x + s * (w + .0016), pp.x, pp.y))
            fa += [(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4), (b + 2, b + 3, b + 7, b + 6)][1:]
        b = len(v)
        for k in range(4):
            a = 2 * pi * k / 4
            for s in (-1, 1):
                v.append((x + s * .0045, p.x + .0034 * cos(a), p.y + .0034 * sin(a)))
        for k in range(4):
            k2 = (k + 1) % 4
            fa.append((b + k * 2, b + k * 2 + 1, b + k2 * 2 + 1, b + k2 * 2))
    ob = raw(v, fa, mat, False, 'chain')


# ------------------------------------------------------------------ front end
class Steer:
    """Steering geometry.  Local frame: X right, Y forward (square to the forks), Z up the steering axis."""

    def __init__(self, yf, zf, rake, offset=.040, length=.68):
        r = rad(rake)
        self.u = V((0, -sin(r), cos(r)))
        self.p = V((0, cos(r), sin(r)))
        axle = V((0, yf, zf))
        self.origin = axle - self.p * offset + self.u * length
        self.off, self.len = offset, length
        self.m = Matrix.Translation(self.origin) @ Matrix((V((1, 0, 0)), self.p, self.u)).transposed().to_4x4()

    def w(self, x, y, z):
        return self.m @ V((x, y, z))


def forks(S, x=.104, style='usd', outer='gold', clamp='satin', top=.10):
    o, L = S.off, S.len
    for s in (-1, 1):
        X = s * x
        if style == 'usd':
            lathe([(-.315, 0), (-.315, .0245), (-.310, .0285), (-.255, .0285), (-.245, .0265), (.02, .0265), (.03, .0272), (top - .004, .0272), (top, .0245), (top, 0)], 24, outer, (X, o, 0), (0, 0, 1))
            cyl(.0305, .016, (X, o, -.308), (0, 0, 1), 'satin', 24, .002)
            cyl(.0205, .30, (X, o, -.45), (0, 0, 1), 'chrome', 20, .001)
            box((.050, .066, .105), (X, o, -L + .012), mat=clamp, bv=.010, segs=3)
            box((.030, .040, .070), (X + s * .004, o - .040, -L + .065), (18, 0, 0), clamp, .008)
        else:
            cyl(.0205, .36, (X, o, -.10), (0, 0, 1), 'chrome', 20, .001)
            lathe([(-L - .030, 0), (-L - .030, .020), (-L - .022, .0275), (-.33, .0275), (-.318, .031), (-.285, .031), (-.278, .026), (-.272, .0215)], 24, outer, (X, o, 0), (0, 0, 1))
            for k in range(9):  # gaiter
                z = -.268 + k * .012
                lathe([(z, .0225), (z + .006, .0335), (z + .012, .0225)], 18, 'rubber', (X, o, 0), (0, 0, 1))
        cyl(.0185, .012, (X, o, top + .006), (0, 0, 1), 'red_ano', 6, .001)
        cyl(.0225, .007, (X, o, top + .002), (0, 0, 1), 'steel', 20, .001)
        cyl(.014, .014, (X + s * .030, o, -L), (1, 0, 0), 'steel', 6, .001)
    rod((-x - .034, o, -L), (x + .034, o, -L), .0105, 'steel', 14)

    def yoke(z, t, deep):
        o2 = [(-x - .036, o - .034, .012), (-x + .034, o - .038, .02), (-.040, -.052, .02), (.040, -.052, .02), (x - .034, o - .038, .02), (x + .036, o - .034, .012),
              (x + .038, o + .036, .016), (x - .030, o + .040, .02), (.045, o + deep, .02), (-.045, o + deep, .02), (-x + .030, o + .040, .02), (-x - .038, o + .036, .016)]
        plate(round_poly(o2), t, z, 'XY', clamp, .0035, res=2)
    yoke(.076, .024, .006)
    yoke(-.112, .034, -.004)
    cyl(.018, .010, (0, 0, .093), (0, 0, 1), 'steel', 6, .001)
    for s in (-1, 1):
        for z in (.076, -.112):
            bolt((s * (x + .036), o - .012, z), (s, 0, 0), .0042, .005)


def caliper(S, x, side, col='red_ano', zc=.115, yc=-.060):
    o, L = S.off, S.len
    m = TR((x, o + yc, -L + zc), (24, 0, 0))
    before = set(bpy.context.scene.objects)
    box((.052, .044, .118), mat=col, bv=.010, segs=3)
    box((.058, .018, .080), (0, .012, 0), mat=col, bv=.006)
    for z in (-.028, .028):
        cyl(.0165, .060, (0, .0, z), (1, 0, 0), 'steel', 16, .003)
        cyl(.0135, .064, (0, .0, z), (1, 0, 0), col, 16, .003)
    for z in (-.050, .050):
        cyl(.0055, .058, (0, -.016, z), (0, 1, 0), 'steel', 6, .001)
    box((.010, .030, .070), (0, .010, 0), mat='satin', bv=.002)
    for ob in new_objects(before):
        xf(ob, m)


def hand_controls(S, bar, grip_end, rise_dir, mirrors='stalk', lever='satin', hoses=True, grip='rubber', bar_mat='satin', reservoir=True):
    """bar: list of points (right side, centre outwards) in the steering frame."""
    pts = [V((-p[0], p[1], p[2])) for p in reversed(bar)] + [V(p) for p in bar[1:]]
    sweep(pts, [.0112, .0112, .0142, .0142, .0112, .0112] if len(bar) > 3 else .0112, bar_mat, 14, 8)
    A, B = V(bar[-2]), V(bar[-1])
    d = (B - A).normalized()
    for s in (-1, 1):
        mir = Matrix.Diagonal((s, 1, 1, 1))
        before = set(bpy.context.scene.objects)
        R = align(d)
        prof = [(0, .012), (0, .0195), (.006, .0205), (.010, .0168)]
        for k in range(9):
            z = .014 + k * .0115
            prof += [(z, .0158), (z + .003, .0172), (z + .0075, .0172)]
        prof += [(.120, .0165), (.124, .0190), (.129, .0185), (.129, 0)]
        lathe(prof, 18, grip, B - d * .134, d)
        lathe([(0, 0), (0, .0165), (.004, .0178), (.022, .0168), (.028, .0125), (.028, 0)], 18, 'steel', B - d * .004, d)
        c = B - d * .165
        xf(box((.034, .040, .046), mat='satin', bv=.008, segs=3), Matrix.Translation(c) @ R @ TR((0, 0, 0), (0, 0, 0)))
        xf(box((.030, .010, .012), (0, -.021, .008), mat='red_ano' if s > 0 else 'lamp_amber', bv=.003), Matrix.Translation(c) @ R)
        # lever perch and lever
        q = B - d * .205
        cyl(.0185, .026, q, d, 'satin', 16, .003)
        box((.030, .050, .020), q + V((0, .034, -.002)), mat='satin', bv=.006)
        lv = [q + V((.006, .052, -.004)), q + V((.045, .060, -.006)), q + V((.105, .048, -.010)), q + V((.160, .040, -.010)), q + V((.182, .046, -.010))]
        beam(lv, [.020, .013, .011, .012, .010], [.012, .008, .008, .009, .009], up=(0, 0, 1), mat=lever, sub=5, e=3)
        sphere(.0068, lv[-1], lever, 10, 8)
        cyl(.0052, .026, q + V((.006, .050, -.003)), (0, 0, 1), 'steel', 8, .001)
        if s > 0:  # master cylinder and reservoir on the brake side
            rod(q + V((-.010, .040, .004)), q + V((-.060, .046, .004)), .0115, 'satin', 14, bv=.003)
        if reservoir and s > 0:
            cyl(.0185, .040, q + V((-.036, .046, .048)), (0, .08, 1), 'plastic_lt', 18, .003)
            cyl(.0200, .010, q + V((-.036, .049, .072)), (0, .08, 1), 'satin', 18, .002)
            sweep([q + V((-.036, .045, .030)), q + V((-.036, .046, .016)), q + V((-.036, .046, .010))], .0045, 'plastic', 8, 4)
        if mirrors == 'stalk':
            base = B - d * .215 + V((0, .010, .012))
            tip = base + V((.105, .030, .135))
            sweep([base, base + V((.020, .018, .055)), base + V((.070, .030, .110)), tip], [.0062, .0048, .0045], 'satin', 10, 6)
            mm = Matrix.Translation(tip + V((.018, .004, .010))) @ Euler((rad(-12), rad(10), rad(-14))).to_matrix().to_4x4()
            mo = round_poly([(-.082, -.022), (-.055, .034), (.060, .040), (.086, .012), (.060, -.034), (-.050, -.040)], .016, 4)
            xf(plate(mo, .020, 0, 'XZ', 'satin', .008, res=3), mm @ TR((0, .008, 0)))
            xf(plate([p * .88 for p in mo], .003, 0, 'XZ', 'chrome', .0006), mm @ TR((0, -.0030, 0)))
        elif mirrors == 'barend':
            tip = B + d * .026
            sweep([tip, tip + V((.016, 0, .006)), tip + V((.024, -.004, -.030))], .0055, 'satin', 8, 5)
            mm = Matrix.Translation(tip + V((.026, -.008, -.050))) @ Euler((rad(-10), 0, rad(-10))).to_matrix().to_4x4()
            xf(cyl(.040, .014, (0, .006, 0), (0, 1, 0), 'satin', 28, .005), mm)
            xf(cyl(.036, .003, (0, -.0022, 0), (0, 1, 0), 'chrome', 28, .0006), mm)
        elif mirrors == 'round':
            base = B - d * .215 + V((0, .006, .012))
            tip = base + V((.090, .006, .165))
            sweep([base, base + V((.030, .008, .085)), tip], .0050, 'chrome', 10, 6)
            mm = Matrix.Translation(tip + V((.012, 0, .020))) @ Euler((rad(-8), 0, rad(-12))).to_matrix().to_4x4()
            xf(lathe([(-.022, 0), (-.020, .022), (-.010, .044), (.004, .050), (.006, .047)], 28, 'chrome', (0, 0, 0), (0, -1, 0)), mm)
            xf(cyl(.047, .002, (0, -.0065, 0), (0, 1, 0), 'chrome', 28, .0005), mm)
        if s < 0:
            for ob in new_objects(before):
                xf(ob, mir)
                ob.data.flip_normals()
    if hoses:
        o, L = S.off, S.len
        q = B - d * .205
        for s in (-1, 1):
            sweep([q + V((-.060, .046, .004)), V((s * .05, .115, .03)), V((s * .085, .110, -.16)), V((s * .118, .058, -.34)), V((s * .110, o - .02, -L + .20)), V((s * .080, o - .055, -L + .165))],
                  .0040, 'plastic', 7, 7)
        sweep([V((-q.x, q.y + .040, q.z)), V((-.13, .11, .06)), V((-.075, .045, -.10)), V((-.05, -.10, -.20))], .0040, 'plastic', 7, 7)


def risers(z0, z1, y=0., mat='satin', x=.036):
    for s in (-1, 1):
        lathe([(z0, 0), (z0, .019), (z1 - .016, .016), (z1 - .008, .016)], 18, mat, (s * x, y, 0), (0, 0, 1))
    box((.110, .040, .034), (0, y, z1), mat=mat, bv=.007, segs=3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bolt((sx * x, y + sy * .013, z1 + .017), (0, 0, 1), .0036, .004, washer=False)


# ------------------------------------------------------------------ engines
def bolt_ring(c, r, n, x, side, size=.0042, start=0., mat='steel'):
    for k in range(n):
        a = start + 2 * pi * k / n
        bolt((x, c[0] + r * cos(a), c[1] + r * sin(a)), (side, 0, 0), size, size * .9, mat)


def round_cover(side, c, r, x0, x1, mat='cast_dk', ring=None, n=8, cap='alu'):
    s = side
    lathe([(s * x0, r * 1.10), (s * (x0 + .006), r * 1.12), (s * (x0 + .010), r * 1.04), (s * (x1 - .010), r * .98), (s * (x1 - .003), r * .90), (s * x1, r * .80), (s * x1, r * .52),
           (s * (x1 - .004), r * .50), (s * (x1 - .004), 0)], 40, mat, (0, c[0], c[1]), (1, 0, 0))
    if ring:
        lathe([(s * (x1 - .001), r * .80), (s * (x1 + .002), r * .77), (s * (x1 + .002), r * .73), (s * (x1 - .001), r * .70)], 40, ring, (0, c[0], c[1]), (1, 0, 0))
    lathe([(s * (x1 - .004), r * .34), (s * (x1 + .003), r * .33), (s * (x1 + .003), 0)], 6, cap, (0, c[0], c[1]), (1, 0, 0), smooth=False)
    bolt_ring(c, r * 1.06, n, s * (x0 + .008), s)


def engine_i4(cy=.02, cz=.40, tilt=22, accent='gold', fins=True):
    out = [(cy + .19, cz - .11, .03), (cy + .215, cz + .02, .04), (cy + .16, cz + .125, .02), (cy + .02, cz + .17, .02), (cy - .17, cz + .135, .03), (cy - .245, cz + .04, .04),
           (cy - .225, cz - .085, .04), (cy - .10, cz - .15, .03), (cy + .11, cz - .155, .03)]
    plate(round_poly(out), .290, 0, 'YZ', 'cast', .010, res=2)
    plate([p * .86 + V((cy, cz)) * .14 for p in round_poly(out)], .326, 0, 'YZ', 'cast_dk', .012, res=2)
    box((.24, .24, .06), (0, cy, cz - .165), mat='cast', bv=.014, segs=3)
    for k in range(6):
        box((.20, .006, .012), (0, cy - .08 + k * .032, cz - .198), mat='cast', bv=.001)
    m = Matrix.Translation((0, cy + .055, cz + .145)) @ Matrix.Rotation(rad(-tilt), 4, 'X')
    b = set(bpy.context.scene.objects)
    box((.330, .150, .16), (0, 0, .07), mat='cast', bv=.008)
    if fins:
        for k in range(7):
            box((.356, .178, .0045), (0, 0, .012 + k * .019), mat='cast_dk', bv=.0012, segs=1)
    box((.345, .185, .075), (0, 0, .180), mat='cast', bv=.010, segs=3)
    box((.330, .150, .050), (0, 0, .236), mat='cast_dk', bv=.018, segs=4)
    for s in (-1, 1):
        for k in range(4):
            bolt((s * .150, -.055 + k * .037, .255), (0, 0, 1), .0040, .005)
        lathe([(s * .172, .030), (s * .180, .028), (s * .180, 0)], 20, 'alu', (0, .035, .190), (1, 0, 0))
        lathe([(s * .172, .030), (s * .180, .028), (s * .180, 0)], 20, 'alu', (0, -.040, .190), (1, 0, 0))
    for k in range(4):
        x = -.1125 + k * .075
        cyl(.014, .040, (x, 0, .270), (0, 0, 1), 'plastic', 12, .003)
        sweep([(x, 0, .288), (x, -.03, .300), (x * .8, -.09, .285)], .0042, 'plastic', 7, 5)
        cyl(.027, .022, (x, .094, .178), (0, 1, 0), 'cast', 16, .003)     # exhaust ports
        for dx in (-.026, .026):
            bolt((x + dx, .096, .178), (0, 1, 0), .0036, .006)
        cyl(.025, .060, (x, -.115, .175), (0, 1, 0), 'rubber', 16, .004)  # intakes
        cyl(.027, .008, (x, -.100, .175), (0, 1, 0), 'steel', 16, .001)
        cyl(.031, .055, (x, -.160, .175), (0, 1, 0), 'cast', 16, .004)
    for ob in new_objects(b):
        xf(ob, m)
    round_cover(1, (cy - .095, cz + .015), .082, .160, .206, 'cast_dk', accent, 9)
    round_cover(-1, (cy + .050, cz - .010), .074, .160, .200, 'cast_dk', accent, 8)
    round_cover(1, (cy + .095, cz - .030), .042, .158, .186, 'cast', None, 5)
    plate(round_poly([(cy - .245, cz - .02), (cy - .235, cz + .085), (cy - .120, cz + .095), (cy - .105, cz - .01), (cy - .16, cz - .06)], .02), .030, -.172, 'YZ', 'cast', .006, res=2)
    for p in ((cy - .228, cz + .070), (cy - .130, cz + .078), (cy - .150, cz - .038)):
        bolt((-.187, *p), (-1, 0, 0), .0045)
    cyl(.036, .075, (.045, cy + .225, cz - .055), (0, 1, -.15), 'gloss', 24, .006)
    cyl(.010, .012, (.045, cy + .268, cz - .061), (0, 1, -.15), 'steel', 6, .001)
    lathe([(.158, 0), (.158, .013), (.166, .015), (.176, .013), (.176, 0)], 12, 'alu', (0, cy - .17, cz + .125), (1, 0, 0))
    return m


def ports_i4(m, x):
    return m @ V((x, .104, .178)), m.to_3x3() @ V((0, 1, 0))


def engine_vtwin(cy=.0, cz=.36, a_f=-28, a_r=26, bore=.062, accent='chrome', fin_mat='cast_dk', x0=.0):
    out = [(cy + .185, cz - .06, .05), (cy + .175, cz + .06, .05), (cy + .07, cz + .125, .03), (cy - .06, cz + .125, .03), (cy - .24, cz + .10, .04), (cy - .28, cz - .02, .05),
           (cy - .22, cz - .10, .04), (cy + .10, cz - .12, .05)]
    plate(round_poly(out), .200, 0, 'YZ', 'cast', .012, res=2)
    plate([p * .88 + V((cy - .03, cz)) * .12 for p in round_poly(out)], .245, 0, 'YZ', 'cast_dk', .016, res=2)
    round_cover(1, (cy + .02, cz), .088, .118, .172, accent, 'gold', 10, 'gold')
    round_cover(1, (cy - .165, cz + .01), .062, .118, .160, accent, None, 7)
    round_cover(-1, (cy + .02, cz), .092, .118, .176, accent, 'gold', 10, 'gold')
    plate(round_poly([(cy + .10, cz + .02), (cy + .02, cz + .10), (cy - .20, cz + .075), (cy - .26, cz), (cy - .20, cz - .07), (cy + .02, cz - .10)], .05), .040, -.135, 'YZ', accent, .010, res=3)
    heads = []
    for i, ang in enumerate((a_f, a_r)):
        m = Matrix.Translation((x0, cy + (.045 if i == 0 else -.045), cz + .06)) @ Matrix.Rotation(rad(ang), 4, 'X')
        b = set(bpy.context.scene.objects)
        cyl(bore * 1.02, .22, (0, 0, .11), (0, 0, 1), fin_mat, 24, .002)
        for k in range(11):
            z = .038 + k * .0165
            r = bore * (1.42 if k < 7 else 1.52)
            o2 = round_poly([(-r, -r, r * .5), (r, -r, r * .5), (r, r, r * .5), (-r, r, r * .5)], .03, 4)
            plate(o2, .0062, z, 'XY', fin_mat, .0012)
            if k % 2 == 0:
                plate([p * 1.006 for p in o2], .0014, z + .0024, 'XY', 'alu', .0003)
        box((bore * 2.5, bore * 2.7, .030), (0, 0, .226), mat=fin_mat, bv=.008)
        box((bore * 2.2, bore * 2.3, .052), (0, 0, .262), mat=accent, bv=.016, segs=4)
        for sx in (-1, 1):
            for sy in (-1, 1):
                bolt((sx * bore * .85, sy * bore * .9, .288), (0, 0, 1), .0045, .005, 'steel')
            rod((sx * bore * 0 + bore * 1.15, sx * .024, .0), (bore * 1.05, sx * .030, .235), .0085, 'chrome', 12)
        cyl(.012, .05, (-bore * 1.35, .02, .222), (-1, 0, .35), 'plastic', 10, .003)
        for ob in new_objects(b):
            xf(ob, m)
        heads.append(m)
    box((.17, .10, .10), (.0, cy, cz + .285), mat='satin', bv=.012)
    lathe([(.060, 0), (.060, .070), (.070, .078), (.112, .078), (.122, .070), (.126, .045), (.126, 0)], 36, accent, (.02, cy, cz + .290), (1, 0, 0))
    lathe([(.124, .046), (.130, .044), (.130, 0)], 36, 'gold', (.02, cy, cz + .290), (1, 0, 0))
    bolt_ring((cy, cz + .290), .060, 6, .145, 1, .0040)
    return heads


def engine_single(cy=.03, cz=.40, tilt=8, accent='alu'):
    out = [(cy + .16, cz - .09, .04), (cy + .165, cz + .04, .05), (cy + .07, cz + .13, .03), (cy - .09, cz + .13, .03), (cy - .22, cz + .06, .04), (cy - .23, cz - .06, .04), (cy - .10, cz - .13, .04), (cy + .08, cz - .13, .04)]
    plate(round_poly(out), .190, 0, 'YZ', 'cast', .012, res=2)
    plate([p * .85 + V((cy, cz)) * .15 for p in round_poly(out)], .232, 0, 'YZ', 'cast_dk', .014, res=2)
    round_cover(1, (cy - .06, cz + .005), .078, .112, .160, accent, None, 8)
    round_cover(-1, (cy + .04, cz + .0), .072, .112, .156, accent, None, 8)
    round_cover(1, (cy + .085, cz - .045), .036, .112, .142, 'cast', None, 5)
    m = Matrix.Translation((0, cy + .045, cz + .11)) @ Matrix.Rotation(rad(-tilt), 4, 'X')
    b = set(bpy.context.scene.objects)
    box((.15, .15, .20), (0, 0, .09), mat='cast_dk', bv=.02, segs=3)
    for k in range(10):
        r = .100 if k < 7 else .108
        o2 = round_poly([(-r, -r, .03), (r, -r, .03), (r, r, .03), (-r, r, .03)], .03, 4)
        plate(o2, .006, .020 + k * .0175, 'XY', 'cast_dk', .0012)
        plate([p * 1.005 for p in o2], .0014, .0225 + k * .0175, 'XY', 'alu', .0003)
    box((.170, .185, .050), (0, 0, .215), mat='cast', bv=.012, segs=3)
    box((.145, .155, .046), (0, 0, .256), mat=accent, bv=.018, segs=4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bolt((sx * .060, sy * .064, .279), (0, 0, 1), .0045, .005)
    cyl(.028, .024, (0, .100, .205), (0, 1, 0), 'cast', 16, .003)
    cyl(.024, .07, (0, -.125, .205), (0, 1, 0), 'rubber', 16, .004)
    box((.070, .080, .095), (0, -.195, .200), mat='cast', bv=.012)
    cyl(.024, .030, (0, -.195, .262), (0, 0, 1), 'cast', 16, .003)
    cyl(.010, .045, (.098, .02, .20), (1, 0, .3), 'plastic', 10, .003)
    for ob in new_objects(b):
        xf(ob, m)
    return m


def radiator(y, z, w=.34, h=.22, tilt=-14, shroud='satin'):
    m = TR((0, y, z), (tilt, 0, 0))
    b = set(bpy.context.scene.objects)
    box((w, .022, h), mat='plastic', bv=.003)
    v, f = [], []
    n = 26
    for k in range(n):
        zz = -h / 2 + .010 + (h - .02) * k / (n - 1)
        i = len(v)
        v += [(-w / 2 + .012, .0125, zz - .0016), (w / 2 - .012, .0125, zz - .0016), (w / 2 - .012, .0165, zz + .0022), (-w / 2 + .012, .0165, zz + .0022)]
        f.append((i, i + 3, i + 2, i + 1))
    raw(v, f, 'cast', False)
    for k in range(9):
        box((.004, .010, h - .012), (-w / 2 + .035 + k * (w - .07) / 8, .014, 0), mat='alu', bv=0)
    for s in (-1, 1):
        box((.026, .034, h + .012), (s * (w / 2 + .004), 0, 0), mat=shroud, bv=.007)
    cyl(.016, .016, (w / 2 + .002, 0, h / 2 + .012), (0, 0, 1), 'alu', 14, .002)
    for ob in new_objects(b):
        xf(ob, m)
    return m


HEAT = [('steel', .10), ('heat2', .22), ('heat', .36), ('copper', .50), ('steel', 1.01)]


def pipe(pts, r=.019, heat=True, mat='steel', n=9, segs=14):
    if not heat:
        return sweep(pts, r, mat, segs, n)
    ob = sweep(pts, r, 'steel', segs, n)
    me = ob.data
    names = ['steel']
    m = max(1, (len(me.vertices) // segs) - 1)
    for nm, _ in HEAT[1:4]:
        me.materials.append(M(nm))
        names.append(nm)
    for p in me.polygons:
        if len(p.vertices) != 4:
            continue
        t = (p.index // segs) / m
        for nm, lim in HEAT:
            if t < lim:
                p.material_index = names.index(nm)
                break
    return ob


def muffler(a, b, w, h, mat='satin', tip='carbon', e=3.2, up=(0, 0, 1), twin=False):
    a, b = V(a), V(b)
    d = (b - a).normalized()
    L = (b - a).length
    beam([a, a + d * L * .10, a + d * L * .22, a + d * L * .92, b], [w * .45, w * .72, w, w, w * .93], [h * .45, h * .72, h, h, h * .93], up=up, mat=mat, e=e, n=20, sub=3)
    for t in (.24, .88):
        beam([a + d * (L * t - .006), a + d * (L * t + .006)], w * 1.03, h * 1.03, up=up, mat='alu', e=e, n=20, sub=2)
    beam([b - d * .004, b + d * .022, b + d * .040], [w * .96, w * .94, w * .80], [h * .96, h * .94, h * .80], up=up, mat=tip, e=e, n=20, sub=2)
    offs = (-.24, .24) if twin else (0,)
    U = V(up)
    for o in offs:
        c = b + U * h * o
        rr = min(w, h) * (.20 if twin else .30)
        lathe([(0, rr * 1.18), (.046, rr * 1.18), (.050, rr * 1.08), (.048, rr), (.004, rr * .96), (.002, 0)], 22, 'steel', c, d)
        lathe([(.012, rr * .98), (.012, 0)], 22, 'tread', c, d)


def footrest(x, y, z, side, mat='satin', rear=True):
    s = side
    o = round_poly([(y - .055, z + .115), (y - .015, z + .125), (y + .030, z + .030), (y + .035, z - .020), (y - .010, z - .030), (y - .040, z + .020)], .012)
    hole = round_poly([(y - .036, z + .092), (y - .018, z + .096), (y + .008, z + .036), (y - .012, z + .034)], .006, 3)
    plate(o, .008, x, 'YZ', mat, .002, [hole])
    for q in ((y - .032, z + .108), (y + .018, z - .006)):
        bolt((x + s * .005, *q), (s, 0, 0), .0055)
    prof = [(0, .012), (.004, .0125)]
    for k in range(8):
        a = .010 + k * .0095
        prof += [(a, .0098), (a + .002, .0122), (a + .0065, .0122)]
    prof += [(.086, .0098), (.088, .015), (.094, .015), (.095, 0)]
    lathe(prof, 14, 'alu', (x, y, z), (s, 0, .06))
    # shifter or brake pedal
    tip = (x + s * .050, y + .165, z - .010)
    beam([(x + s * .010, y + .012, z - .016), (x + s * .016, y + .085, z - .022), (x + s * .022, y + .162, z - .012)], [.016, .011, .014], .007, mat='alu', e=3)
    cyl(.0075, .046, (x + s * .040, y + .165, z - .010), (1, 0, 0), 'rubber', 10, .002)
    rod((x + s * .006, y - .010, z + .02), (x + s * .004, y + .060, z + .110), .0036, 'steel', 8)
    return tip


def license_plate(y, z, tilt, label, w=.180, h=.105):
    m = TR((0, y, z), (tilt, 0, 0))
    b = set(bpy.context.scene.objects)
    plate(round_poly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .010), .003, 0, 'XZ', 'plate', .0008)
    fr = round_poly([(-w / 2 - .004, -h / 2 - .004), (w / 2 + .004, -h / 2 - .004), (w / 2 + .004, h / 2 + .004), (-w / 2 - .004, h / 2 + .004)], .012)
    plate(fr, .006, .003, 'XZ', 'satin', .001)
    # seen from behind, so lettering faces -Y
    face = Matrix.Translation((0, -.0022, 0)) @ Matrix.Rotation(rad(90), 4, 'X')
    text(label, .0500, .0016, 'ink', face @ TR((0, -.012, 0)), 'CooperHewitt-Bold', res=2)
    text('CALDER REACH', .0155, .0012, 'red_ano', face @ TR((0, .038, 0)), 'CooperHewitt-Heavy', res=1, spacing=1.1)
    for s in (-1, 1):
        bolt((s * .072, -.003, .038), (0, -1, 0), .0034, .003)
    for ob in new_objects(b):
        xf(ob, m)


def indicator(p, d, mat='satin'):
    p, d = V(p), V(d).normalized()
    rod(p, p + d * .055, .0052, 'rubber', 8)
    e = p + d * .055
    beam([e, e + d * .020, e + d * .062], [.016, .024, .010], [.014, .020, .010], up=(0, 0, 1), mat=mat, e=3, n=10, sub=3)
    beam([e + d * .006 + V((0, -.010, 0)), e + d * .050 + V((0, -.006, 0))], [.010, .006], [.013, .008], up=(0, 0, 1), mat='lamp_amber', e=3, n=8, sub=2)


# ------------------------------------------------------------------ shared body pieces
def cowl(stations, mat='paint_a', sub=2, crease=(), mats=None, th=.004, both=True):
    """Open sheet running down from the top centre line on both sides.  stations: [(y | [y..], [(x, z)..])]"""
    rings = []
    for y, half in stations:
        yy = y if hasattr(y, '__len__') else [y] * len(half)
        R = [V((x, yv, z)) for (x, z), yv in zip(half, yy)]
        L = [V((-x, yv, z)) for (x, z), yv in list(zip(half, yy))[1:]] if both else []
        rings.append(L[::-1] + R)
    n, m = len(rings[0]), len(stations[0][1])
    fold = (lambda k: k - (m - 1) if k >= m - 1 else (m - 2) - k) if both else (lambda k: k)
    ob = loft(rings, mat, False, closed=False, mats=(lambda i, k: mats(i, fold(k))) if mats else None)
    if crease:
        me = ob.data
        at = me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
        want = {}
        for row, amount in crease:
            if both:
                want[m - 1 + row] = want[m - 1 - row] = amount
            else:
                want[row] = amount
        for e in me.edges:
            a, b = e.vertices
            if a % n == b % n and a % n in want and abs(a - b) == n:
                at.data[e.index].value = want[a % n]
    if th:
        solid(ob, th, -1)
    if sub:
        subsurf(ob, sub)
    return ob


def side_panel(stations, mat='paint_a', sub=2, crease=(), mats=None, th=.004):
    for s in (-1, 1):
        ob = cowl([(y, [(x * s, z) for x, z in pts]) for y, pts in stations], mat, sub, crease, mats, th, both=False)
        apply(ob)
        # solidify can leave the outside facing in on one side
        c = sum((v.co.x for v in ob.data.vertices), 0) / len(ob.data.vertices)
        fix_normals(ob)


def round_lamp(p, d, r=.085, shellmat='gloss', ring='chrome', grill=False, depth=.10):
    p, d = V(p), V(d).normalized()
    lathe([(-depth, 0), (-depth * .95, r * .40), (-depth * .55, r * .82), (-.012, r * 1.0), (.004, r * 1.02)], 36, shellmat, p, d)
    lathe([(-.004, r * 1.06), (.012, r * 1.07), (.016, r * 1.02), (.010, r * .94)], 36, ring, p, d)
    lathe([(.009, r * .95), (.004, r * .80), (-.010, r * .55)], 36, 'lens', p, d)
    lathe([(-.008, r * .58), (.004, r * .50), (.010, r * .25), (.011, 0)], 28, 'lamp_white', p, d)
    if grill:
        m = Matrix.Translation(p + d * .024) @ align(d, (1, 0, 0))
        for k in range(-2, 3):
            h = sqrt(max(.01, 1 - (k * .36) ** 2)) * r
            xf(rod((-h, k * r * .36, 0), (h, k * r * .36, 0), .0032, 'satin', 6, bv=0), m)
        xf(rod((0, -r, .002), (0, r, .002), .0032, 'satin', 6, bv=0), m)
        lathe([(.016, r * 1.0), (.026, r * 1.02), (.026, r * .97), (.016, r * .95)], 36, 'satin', p, d)


def twin_shock(a, b, spring='red_ano', body='satin', r=.030):
    a, b = V(a), V(b)
    d = (b - a).normalized()
    L = (b - a).length
    rod(a, b, .0085, 'chrome', 12)
    rod(a + d * .02, a + d * L * .52, .019, body, 16, bv=.003)
    coil(a + d * L * .16, b - d * .040, r, .0052, 8, spring, 6, 12)
    rod(b - d * .044, b - d * .030, r * 1.12, body, 18, bv=.002)
    rod(a + d * L * .13, a + d * L * .17, r * 1.12, body, 18, bv=.002)
    for q in (a, b):
        cyl(.015, .030, q, (1, 0, 0), 'steel', 12, .002)


def fuel_cap(p, tilt, r=.036, mat='alu', ring='satin', bolts=6):
    b0 = set(bpy.context.scene.objects)
    cyl(r * 1.12, .010, (0, 0, 0), (0, 0, 1), ring, 26, .003)
    cyl(r * .84, .010, (0, 0, .004), (0, 0, 1), mat, 26, .002)
    for k in range(bolts):
        a = 2 * pi * k / bolts
        bolt((r * .98 * cos(a), r * .98 * sin(a), .005), (0, 0, 1), .0030, .003, washer=False)
    for o in new_objects(b0):
        xf(o, TR(p, (tilt, 0, 0)))


def badge(s, p, size, lean=.16, mat='paint_c', depth=.004, side=None, slope=0):
    """Lettering wrapped onto both flanks; p = (ignored x, y, z)."""
    surf = Surf()
    for sd in (-1, 1):
        wrap_text(surf, s, size, (p[1], p[2]), sd, mat, slope=math.degrees(slope) * sd if slope else 0)


def gauge(p, tilt, r=.045, needle=40):
    b0 = set(bpy.context.scene.objects)
    lathe([(-.030, 0), (-.030, r * .7), (-.010, r * 1.02), (.004, r * 1.06), (.007, r * 1.0), (.003, r * .94)], 28, 'chrome')
    for o in new_objects(b0):
        xf(o, align((0, 0, 1)) @ align((1, 0, 0)).inverted() if False else Matrix.Identity(4))
    for o in new_objects(b0):
        bpy.data.objects.remove(o)
    lathe([(-.030, 0), (-.030, r * .7), (-.010, r * 1.02), (.004, r * 1.06), (.007, r * 1.0), (.003, r * .94)], 28, 'chrome', (0, 0, 0), (0, 0, 1))
    cyl(r * .95, .002, (0, 0, .001), (0, 0, 1), 'screen_bg', 28, 0)
    for k in range(11):
        a = rad(225 - k * 27)
        xf(box((.0022, r * .20, .001), (0, r * .76, .0026), mat='white' if k < 8 else 'lamp_red', bv=0), Matrix.Rotation(a - pi / 2, 4, 'Z'))
    xf(box((.0026, r * .72, .001), (0, r * .30, .0040), mat='lamp_amber', bv=0), Matrix.Rotation(rad(needle), 4, 'Z'))
    cyl(r * .10, .006, (0, 0, .004), (0, 0, 1), 'satin', 12, .001)
    for o in new_objects(b0):
        xf(o, TR(p, (tilt, 0, 0)))
