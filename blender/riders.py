"""Riders: sculpted bodies on a shared 17 bone rig, separate heads, back patches and weapons.
blender -b -P riders.py -- body:<kind>|heads|weapons [preview_dir]"""
import sys, os
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, 'lib'), _d]
from sdf import *
from sdf import _a
from bikelib import beam, shell

define('denim', '#2E3F57', 0, .82)
define('denim_dk', '#1C222B', 0, .84)
define('skin', '#B97F5E', 0, .55)
define('hide', '#1B1614', 0, .46)
define('boot', '#17130F', 0, .50)
define('glove', '#141314', 0, .55)
define('khaki', '#8D7C57', 0, .75)
define('navy', '#1C2536', 0, .70)
define('wood', '#8A5A30', 0, .50)
define('tape', '#D8D2C4', 0, .80)
define('hair', '#2A1C14', 0, .85)
define('suit_a', '#C4231A', 0, .44, 0, 1)
define('suit_b', '#1B1D21', 0, .50, 0, 2)
define('suit_c', '#EDE7DA', 0, .46, 0, 3)

# id: (body, name on the back, number)
CAST = dict(nobody=('race', 'NOBODY', '00'), missrule=('race_f', 'MISS RULE', '8'), dozer=('brute', 'DOZER', '77'), preacher=('biker', 'PREACHER', '3'), volt=('race', 'VOLT', '220'),
            magpie=('race_f', 'MAGPIE', '19'), taxman=('race', 'TAX MAN', '30'), salty=('biker', 'SALTY PETE', '51'), hex=('race', 'HEX', '6'), torque=('race_f', 'GRANDMA', '91'), warden=('cop', 'PATROL', '911'))


def two_bone(a, c, l1, l2, pole):
    a, c, pole = V(a), V(c), V(pole)
    d = c - a
    L = min(d.length, (l1 + l2) * .999)
    d.normalize()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = sqrt(max(0, l1 * l1 - x * x))
    p = (pole - a) - d * (pole - a).dot(d)
    return a + d * x + p.normalized() * h


GRIP = V((.330, .233, 1.046))
GRIP_AXIS = V((.918, -.362, -.160)).normalized()


def joints(w=1., up=.290, fo=.268):
    J = dict(hips=V((0, -.340, .935)), spine=V((0, -.312, 1.045)), chest=V((0, -.248, 1.190)), neck=V((0, -.122, 1.432)), head=V((0, -.076, 1.510)), headtop=V((0, -.02, 1.740)),
             shoulder=V((.183 * w, -.150, 1.392)), wrist=V((.336, .150, 1.080)), hand=GRIP.copy(),
             thigh=V((.095, -.322, .912)), ankle=V((.186, -.262, .468)), toe=V((.204, -.096, .396)))
    J['elbow'] = two_bone(J['shoulder'], J['wrist'], up, fo, (.70, -.25, .95))
    J['knee'] = two_bone(J['thigh'], J['ankle'], .430, .415, (.34, 1.0, 1.0))
    return J


BONES = [('hips', None, 'hips', 'spine'), ('spine', 'hips', 'spine', 'chest'), ('chest', 'spine', 'chest', 'neck'), ('neck', 'chest', 'neck', 'head'), ('head', 'neck', 'head', 'headtop')]
for s in 'RL':
    BONES += [('upperarm.' + s, 'chest', 'shoulder', 'elbow'), ('forearm.' + s, 'upperarm.' + s, 'elbow', 'wrist'), ('hand.' + s, 'forearm.' + s, 'wrist', 'hand'),
              ('thigh.' + s, 'hips', 'thigh', 'knee'), ('shin.' + s, 'thigh.' + s, 'knee', 'ankle'), ('foot.' + s, 'shin.' + s, 'ankle', 'toe')]
RAD = {'hips': .150, 'spine': .135, 'chest': .150, 'neck': .06, 'head': .13, 'upperarm': .062, 'forearm': .050, 'hand': .045, 'thigh': .086, 'shin': .060, 'foot': .05}
PIECES = {1: ('hips', 'spine', 'chest', 'neck', 'upperarm', 'forearm'), 2: ('hips', 'spine', 'thigh', 'shin'), 3: ('shin', 'foot'), 4: ('hand',), 5: ('chest', 'neck', 'head'), 6: ('chest',), 7: ('forearm', 'hand'), 8: ('hips', 'spine')}


def jpos(J, name, side):
    p = J[name].copy()
    if name in ('shoulder', 'elbow', 'wrist', 'hand', 'thigh', 'knee', 'ankle', 'toe') and side == 'L':
        p.x = -p.x
    return p


def rig(J):
    arm = bpy.data.armatures.new('rig')
    ob = bpy.data.objects.new('Rig', arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for name, par, a, b in BONES:
        eb = arm.edit_bones.new(name)
        s = name[-1] if '.' in name else 'R'
        eb.head, eb.tail = jpos(J, a, s), jpos(J, b, s)
        eb.roll = 0
        if par:
            eb.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob


def skin(ob, arm, J):
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    pc = np.empty(n, dtype=np.int32)
    me.attributes['piece'].data.foreach_get('value', pc)
    W = np.full((n, len(BONES)), 1e6, dtype=np.float32)
    for bi, (name, par, a, b) in enumerate(BONES):
        base = name.split('.')[0]
        s = name[-1] if '.' in name else None
        A, B = np.array(jpos(J, a, s or 'R')), np.array(jpos(J, b, s or 'R'))
        ab = B - A
        t = np.clip(((co - A) @ ab) / (ab @ ab), 0, 1)
        d = np.linalg.norm(co - A - t[:, None] * ab, axis=1) / RAD[base]
        ok = np.isin(pc, [k for k, v in PIECES.items() if base in v])
        if s:
            ok &= (co[:, 0] > -.004) if s == 'R' else (co[:, 0] < .004)
        W[ok, bi] = d[ok]
    m = W.min(1, keepdims=True)
    w = np.exp(-(W - m) / .20)
    w[W > 1e5] = 0
    # relax the weights over the surface so joints bend smoothly
    ed = np.empty(len(me.edges) * 2, dtype=np.int32)
    me.edges.foreach_get('vertices', ed)
    ed = ed.reshape(-1, 2)
    for _ in range(5):
        acc = w.copy()
        cnt = np.ones((n, 1))
        np.add.at(acc, ed[:, 0], w[ed[:, 1]])
        np.add.at(acc, ed[:, 1], w[ed[:, 0]])
        np.add.at(cnt, ed[:, 0], 1)
        np.add.at(cnt, ed[:, 1], 1)
        w = acc / cnt
    top = np.argsort(-w, axis=1)[:, :4]
    keep = np.zeros_like(w)
    np.put_along_axis(keep, top, np.take_along_axis(w, top, 1), 1)
    keep[keep < .02] = 0
    keep /= keep.sum(1, keepdims=True) + 1e-9
    for bi, (name, *_) in enumerate(BONES):
        vg = ob.vertex_groups.new(name=name)
        for i in np.nonzero(keep[:, bi])[0]:
            vg.add([int(i)], float(keep[i, bi]), 'REPLACE')
    me.attributes.remove(me.attributes['piece'])
    ob.parent = arm
    m = ob.modifiers.new('arm', 'ARMATURE')
    m.object = arm


def fist(J, mat, big=1.):
    """Gloved hand closed round a bar.  The grip axis runs through GRIP."""
    g, w = GRIP, J['wrist']
    ax = GRIP_AXIS
    back = (w - g)
    back = (back - ax * back.dot(ax)).normalized()   # from bar towards wrist
    up = ax.cross(back).normalized()
    if up.z < 0:
        up = -up
    fs = []
    R = .0275 * big
    P = lambda a, o, r=R: g + ax * o + (back * cos(a) + up * sin(a)) * r
    for k, o in enumerate((-.034, -.0115, .0115, .034)):
        o *= big
        rr = (.0118, .0128, .0125, .0112)[k] * big
        pts = [P(rad(a), o, R * m) for a, m in ((52, 1.5), (95, 1.22), (140, 1.12), (185, 1.10), (232, 1.05), (275, .98))]
        fs.append((.004, path(pts, [rr * 1.12, rr * 1.1, rr, rr, rr * .96, rr * .9])))
    palm = [w + back * -.012, g + back * .040 * big + up * .012, g + back * .030 * big + up * .004]
    thumb = [P(rad(-15), -.040 * big, R * 1.5), P(rad(-75), -.046 * big, R * 1.15), P(rad(-125), -.040 * big, R * 1.10), P(rad(-165), -.030 * big, R * 1.08)]
    f = blend(.014, cone(w, palm[1], .0290 * big, .0330 * big), cone(palm[1] - ax * .024 * big, palm[1] + ax * .024 * big, .0215 * big, .0205 * big),
              (.010, path(thumb, [.0165 * big, .0140 * big, .0125 * big, .0112 * big])), *fs)
    f = displaced(f, folds(palm[1], back, .05, .0012, .012, 3))
    ob = sculpt(f, g - V((.10, .10, .09)), g + V((.10, .13, .10)), .0036, mat, 1500, 'fist')
    out = [tag(ob, 4)]
    kn = []
    for k, o in enumerate((-.034, -.0115, .0115, .034)):   # knuckle armour
        p = P(rad(62), o * big, R * 1.72)
        s = sphere(.0115 * big, p, 'plastic', 8, 5, (1, 1, 1))
        kn.append(tag(s, 4))
    return out + kn


def build(kind):
    fem = kind.endswith('_f')
    base = kind.replace('_f', '')
    sh = dict(race=1., biker=1.02, brute=1.20, cop=1.0)[base] * (.88 if fem else 1)
    th = dict(race=1., biker=1.05, brute=1.30, cop=1.03)[base] * (.90 if fem else 1)
    belly = dict(race=0, biker=.012, brute=.060, cop=.020)[base]
    J = joints(sh, .290 * (1.02 if base == 'brute' else 1), .268)
    S, E, Wr, H, K, A, T = (J[k] for k in ('shoulder', 'elbow', 'wrist', 'thigh', 'knee', 'ankle', 'toe'))
    tilt = Matrix.Rotation(-atan2(J['neck'].y - J['hips'].y, J['neck'].z - J['hips'].z), 4, 'X')
    armdir, foredir = (E - S).normalized(), (Wr - E).normalized()
    inner = ((S + Wr) / 2 - E).normalized()
    cloth = {'race': 'suit_b', 'biker': 'hide', 'brute': 'hide', 'cop': 'navy'}[base]
    obs = []

    # ------------------------------------------------------------ jacket
    waist = J['hips'] + (J['spine'] - J['hips']) * .35
    spine_dir = (J['neck'] - J['hips']).normalized()
    chest = ell((0, -.198, 1.268), (.166 * sh, .116 * (1 + belly), .205), tilt)
    abd = ell((0, -.292 + belly * .6, 1.085), ((.128 if fem else .142) * (1 + belly * 2.2), .108 * (1 + belly * 4.2), .150), tilt)
    pelv = ell((0, -.335 + belly * .3, .965), ((.160 if fem else .150) * (1 + belly), .122 * (1 + belly * 2), .105), tilt)
    trap = both(cone(J['neck'] + V((.02, -.018, -.02)), S + V((-.02, 0, .008)), .058 * th, .054 * th))
    lat = both(cone(V((.115 * sh, -.225, 1.20)), V((.135 * sh, -.185, 1.33)), .066, .066))
    delt = both(ell(S + V((.006, 0, -.012)), (.068 * th, .070 * th, .078 * th)))
    uarm = both(cone(S, E, .062 * th, .050 * th))
    farm = both(path([E, E.lerp(Wr, .35), Wr], [.051 * th, .052 * th, .036 * (th * .5 + .5)]))
    parts = [chest, (.060, abd), (.050, pelv), (.050, trap), (.050, lat), (.045, delt), (.040, uarm), (.018, farm)]
    if fem:
        parts.append((.045, both(ell((.062, -.105, 1.285), (.060, .058, .058)))))
    if base == 'race':
        parts.append((.050, ell((0, -.292, 1.375), (.070, .062, .125), tilt)))   # aero hump
    body = blend(.05, *parts)
    fold = [both(folds(E, armdir + foredir, .105, .0052, .0200, 1, inner)), both(folds(S + V((-.02, -.02, -.055)), (1, .2, .55), .085, .0050, .0185, 2)),
            folds((0, -.300, 1.045), spine_dir, .150, .0040, .0260, 4), both(folds(E.lerp(Wr, .55), foredir, .07, .0025, .015, 6))]
    if base == 'brute':
        fold = fold[1:3]
    top = displaced(body, *fold)
    hem = plane(waist, -spine_dir)
    wcut = both(plane(Wr - foredir * .016, foredir))
    ncut = plane(J['neck'] + (J['head'] - J['neck']) * .30, (J['head'] - J['neck']))
    collar_ax = (J['head'] - J['neck']).normalized()
    col_out = cone(J['neck'] - collar_ax * .02, J['neck'] + collar_ax * .075, .080 * (.94 if fem else 1), .074 * (.94 if fem else 1))
    col_in = cone(J['neck'] - collar_ax * .02, J['neck'] + collar_ax * .20, .060, .058)

    def jacket(p):
        d = np.maximum(top(p), hem(p))
        d = np.maximum(d, wcut(p))
        c = np.maximum(np.maximum(col_out(p), -col_in(p)), plane(J['neck'] + collar_ax * (.064 if base == 'race' else .052), collar_ax)(p))
        d = np.maximum(smin(d, c, .014), -np.maximum(col_in(p), -plane(J['neck'] + collar_ax * -.005, collar_ax)(p)))
        belt = np.abs(hem(p) + .012) - .014
        d = np.minimum(d, np.maximum(top(p) - .007, belt))                       # waistband
        cuff = np.abs(wcut(p) + .010) - .012
        return np.minimum(d, np.maximum(both(cone(E, Wr, .060, .043))(p), cuff))  # cuffs
    if base == 'brute':   # cut-off vest, bare arms
        armhole = both(ell(S + V((.035, .0, -.030)), (.082 * th, .108, .110)))
        vest = lambda p: smax(jacket(p), -armhole(p), .008)
        skinf = displaced(blend(.045, chest, (.05, trap), (.045, delt), (.04, both(path([S, S.lerp(E, .45), E], [.066 * th, .070 * th, .050 * th]))), (.02, both(path([E, E.lerp(Wr, .3), Wr], [.050 * th, .056 * th, .034 * th])))))
        arms = lambda p: np.maximum(np.maximum(skinf(p) + .006, wcut(p) - .02), -both(lambda q: q[:, 0] - .10)(p))
        obs.append(tag(sculpt(arms, (-.55, -.42, .95), (.55, .22, 1.56), .0075, 'skin', 3200, 'arms', keep=lambda c, n: vest(c + n * .004) > -.004), 1))
        jk = vest
    else:
        jk = jacket
    # colour blocking: panels are slightly raised pieces of the same surface
    chev = lambda z0, k: (lambda p: (z0 + k * np.abs(p[:, 0])) - (p[:, 2] + .42 * (p[:, 1] + .20)))
    onarm = lambda f: both(lambda p: np.maximum(f(p), cone(S, E, .100 * th, .090 * th)(p)))
    lin = lambda a, w: onarm(lambda p: np.abs((p - _a(S)) @ _a(armdir) - a) - w)
    regions = []
    if base == 'race':
        yoke = lambda p: np.maximum(chev(1.262, -.22)(p), both(plane(S + armdir * .085, armdir))(p))
        band = lin(.118, .016)
        spinebar = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - .030, p[:, 1] + .22 - (p[:, 2] - 1.2) * .3), -(p[:, 2] - 1.06))
        side = both(lambda p: np.maximum(.108 - p[:, 0] + (p[:, 2] - 1.15) * .10, np.maximum(p[:, 2] - 1.245, p[:, 0] - .17)))
        cup = both(ell(S + V((.055, -.010, .030)), (.046, .050, .046)))
        elb = both(ell(E + V((.040, -.036, -.022)), (.040, .040, .050)))
        regions = [(yoke, 'suit_a', .0032, 2600), (band, 'suit_c', .0036, 700), (side, 'suit_a', .0024, 700), (cup, 'plastic', .0080, 500), (elb, 'plastic', .0070, 500)]
    elif base == 'biker':
        yoke = lambda p: np.maximum(chev(1.345, -.10)(p), both(plane(S + armdir * .055, armdir))(p))
        band = lin(.165, .011)
        band2 = lin(.200, .011)
        regions = [(yoke, 'suit_b', .0034, 2000), (band, 'suit_a', .0034, 600), (band2, 'suit_a', .0034, 600)]
    elif base == 'brute':
        yoke = chev(1.350, .05)
        regions = [(yoke, 'suit_a', .0030, 1500)]
    elif base == 'cop':
        yoke = lambda p: np.maximum(chev(1.300, .02)(p), both(plane(S + armdir * .02, armdir))(p))
        band = lin(.150, .018)
        regions = [(yoke, 'suit_b', .0028, 1800), (band, 'suit_c', .0030, 600)]
    lo, hi = (-.56, -.52, .90), (.56, .24, 1.56)
    covered = lambda c: np.any([r(c) < -.006 for r, *_ in regions], axis=0) if regions else np.zeros(len(c), bool)
    obs.append(tag(sculpt(jk, lo, hi, .0070, cloth, 5600, 'jacket', keep=lambda c, n: ~covered(c)), 1))
    for r, m, off, tgt in regions:
        f = (lambda r, off: lambda p: np.maximum(jk(p) - off, r(p)))(r, off)
        obs.append(tag(sculpt(f, lo, hi, .0064, m, tgt, 'panel', keep=lambda c, n: jk(c) > -.004, edge=(lambda p, off=off: jk(p) - off, r)), 1))

    # ------------------------------------------------------------ legs
    kdir, sdir = (K - H).normalized(), (A - K).normalized()
    kin = ((H + A) / 2 - K).normalized()
    legs = blend(.045, pelv, (.050, both(path([H + V((-.004, -.01, .0)), H.lerp(K, .35), K], [.090 * th, .086 * th, .062 * th]))), (.022, both(path([K, K.lerp(A, .35), A], [.061 * th, .062 * th, .044 * th]))))
    pants = displaced(legs, both(folds(K, kdir + sdir, .115, .0052, .0210, 11, kin)), both(folds(H + V((.02, .06, -.01)), (.3, 1, .4), .100, .0046, .0240, 12)), both(folds(A.lerp(K, .35), sdir, .10, .0030, .020, 13)))
    bt = K.lerp(A, .46)
    ptop = plane(waist + spine_dir * .012, spine_dir)
    pcut = both(plane(bt + sdir * .03, sdir))
    pf = lambda p: np.maximum(np.maximum(pants(p), ptop(p)), pcut(p))
    pm = {'race': 'suit_b', 'biker': 'denim', 'brute': 'denim_dk', 'cop': 'khaki'}[base]
    obs.append(tag(sculpt(pf, (-.42, -.52, .52), (.42, .34, 1.12), .0072, pm, 3800, 'pants', keep=lambda c, n: jacket(c + n * .003) > -.010), 2))
    if base in ('race', 'cop'):
        stripe = both(lambda p: np.maximum(np.abs((p - _a(H)) @ _a(V(kdir).cross(V((1, 0, 0))).normalized())) - .020, .10 - p[:, 0]))
        f = lambda p: np.maximum(np.maximum(pants(p) - .0030, stripe(p)), np.maximum(both(plane(K - kdir * .055, kdir))(p), both(plane(H + kdir * .03, -kdir))(p)))
        obs.append(tag(sculpt(f, (-.36, -.42, .70), (.36, .26, 1.02), .0060, 'suit_a' if base == 'race' else 'suit_c', 900, 'stripe', keep=lambda c, n: pants(c) > -.004, edge=(lambda p: pants(p) - .0030, lambda p: np.maximum(stripe(p), np.maximum(both(plane(K - kdir * .055, kdir))(p), both(plane(H + kdir * .03, -kdir))(p))))), 2))
    if base == 'race':   # knee armour
        kp = both(ell(K + V((.012, .030, .012)), (.058, .040, .078), align(sdir)))
        f = lambda p: np.maximum(np.maximum(blend(.02, pants, kp)(p) - .004, kp(p) - .010), -(pants(p) + .006))
        obs.append(tag(sculpt(f, (-.36, -.10, .62), (.36, .28, .98), .0060, 'plastic', 1000, 'knee'), 2))

    # ------------------------------------------------------------ boots
    heel = A + V((-.002, -.034, -.030))
    ball = T + V((-.004, -.040, .004))
    shaft = path([bt, bt.lerp(A, .5), A], [.066 * th, .061 * th, .050 * th])
    foot = blend(.030, cone(A, heel, .050, .038), cone(heel, ball, .040, .043), cone(ball, T, .042, .034), cone(A + V((0, .02, -.01)), ball, .046, .040))
    sole_n = (ball - heel).cross(V((1, 0, 0))).normalized()
    if sole_n.z > 0:
        sole_n = -sole_n
    sole = plane(heel + sole_n * .024, sole_n)
    raw_boot = blend(.028, shaft, foot)
    bfold = [folds(A, sdir, .075, .0050, .0145, 21), folds(ball + V((0, 0, .03)), (0, 1, 0), .05, .0022, .012, 22)]
    boot = lambda p: smax(np.maximum(displaced(raw_boot, *bfold)(p), plane(bt, -sdir)(p)), sole(p), .006)
    topband = lambda p: np.maximum(raw_boot(p) - .006, np.abs(plane(bt, -sdir)(p) + .012) - .012)
    bf = both(lambda p: np.minimum(boot(p), topband(p)))
    blo, bhi = (-.34, -.42, .30), (.34, .04, .78)
    obs.append(tag(sculpt(bf, blo, bhi, .0066, 'boot', 2200, 'boots'), 3))
    treadf = both(lambda p: np.maximum(foot(p) - .005, np.maximum(sole(p) - .012, -sole(p) - .003)))
    obs.append(tag(sculpt(treadf, blo, bhi, .0060, 'rubber', 900, 'soles'), 3))
    if base == 'race':
        shin = both(lambda p: np.maximum(np.maximum(raw_boot(p) - .010, -(raw_boot(p) - .001)), np.maximum(plane(A.lerp(bt, .5), (-.1, -1, .15))(p) + .012, np.maximum(plane(bt + sdir * .02, -sdir)(p), plane(A - sdir * .03, sdir)(p)))))
        obs.append(tag(sculpt(shin, blo, bhi, .0058, 'suit_a', 900, 'shin'), 3))
    else:
        for s in (-1, 1):
            for q in (.30, .78):
                c = bt.lerp(A, q)
                o = lathe([(-.008, .066 * th - q * .008), (-.006, .070 * th - q * .008), (.006, .070 * th - q * .008), (.008, .066 * th - q * .008)], 20, 'hide', (c.x * s, c.y, c.z), (sdir.x * s, sdir.y, sdir.z))
                obs.append(tag(o, 3))

    # ------------------------------------------------------------ hands
    hands = fist(J, 'glove' if base != 'brute' else 'hide', 1.0 if base != 'brute' else 1.12)
    cu = both(cone(Wr - foredir * .055, Wr + foredir * .006, .050 * (th * .4 + .6), .036))
    cf = lambda p: np.maximum(cu(p), both(lambda q: np.maximum(plane(Wr - foredir * .050, -foredir)(q), plane(Wr + foredir * .012, foredir)(q)))(p))
    obs.append(tag(sculpt(cf, (-.42, .02, 1.0), (.42, .22, 1.20), .0050, 'glove' if base != 'brute' else 'hide', 800, 'gauntlet'), 7))
    obs += hands + [flip(o) for o in hands]

    # ------------------------------------------------------------ neck, hardware
    nk = cone(J['neck'] - collar_ax * .04, J['head'] + collar_ax * .06, .056 * (1.15 if base == 'brute' else .92 if fem else 1), .054)
    obs.append(tag(sculpt(nk, (-.12, -.26, 1.34), (.12, .06, 1.64), .010, 'skin' if base != 'race' else 'plastic', 300, 'neck'), 5))
    before = set(bpy.context.scene.objects)
    surf = Surf([o for o in obs if o.name.startswith(('jacket', 'panel', 'arms'))])
    if base == 'race':      # ribbed spine protector
        for k in range(4):
            z = 1.062 + k * .029
            p = [surf.hit((x, 0, z + abs(x) * .5), (0, 1, 0), .003) for x in (-.030, -.015, 0, .015, .030)]
            if all(p):
                sweep(p, .0068, 'plastic', 6, 0, flat=(1, .75))
    if base in ('biker', 'brute'):
        for s in (-1, 1):   # studs along the yoke
            for k in range(6):
                x = s * (.030 + k * .026)
                p = surf.hit((x, 0, 1.352 - k * .004), (0, 1, 0), 0)
                if p:
                    sphere(.0052, p, 'chrome', 7, 5)
    if base in ('brute', 'cop'):
        bc = waist + spine_dir * .002
        for k in range(1):
            box((.056, .012, .040), surf.hit((0, 0, bc.z + .01), (0, -1, 0), .006) or (0, -.2, 1), (0, 0, 0), 'gold' if base == 'cop' else 'chrome', .004)
    if base == 'cop':
        for x, sz in ((.150, (.040, .050, .090)), (-.150, (.034, .046, .060)), (-.115, (.050, .034, .060))):
            yb = -.400 if abs(x) < .12 else -.345
            box(sz, (x, yb, .965), (12, 0, 0), 'hide', .010, 2)
        p = surf.hit((.075, 0, 1.31), (0, -1, 0), .003)
        if p:
            sphere(.020, p, 'gold', 10, 6, (1, .35, 1.2))
    for o in new_objects(before):
        z = np.mean([v.co.z for v in o.data.vertices])
        tag(o, 8 if z < 1.02 else 1)

    patches = []
    back = Surf([o for o in obs if o.name.startswith(('jacket', 'panel'))])
    for cid, (bd, nm, num) in CAST.items():
        if bd != kind:
            continue
        w = {'race': .232, 'biker': .285, 'brute': .300, 'cop': .235}[base] * (.86 if fem else 1)
        top_z = {'race': 1.418, 'biker': 1.300, 'brute': 1.310, 'cop': 1.262}[base]
        t = wrap_back(back, nm, .06, (0, 9), 'suit_c')
        bpy.data.objects.remove(t)
        probe = text(nm, 1.0, 0, 'suit_c', None, 'CooperHewitt-Heavy')
        wid = max(v.co.x for v in probe.data.vertices) - min(v.co.x for v in probe.data.vertices)
        bpy.data.objects.remove(probe)
        sz = min(w / wid, .072)
        if base == 'race':
            a = wrap_back(back, num, .148 if len(num) < 3 else .112, (0, 1.232), 'suit_c')
            c = wrap_back(back, nm, min(.225 / wid, .058), (0, 1.372), 'suit_c', off=.0024)
        else:
            a = wrap_back(back, num, .150 if len(num) < 3 else .120, (0, top_z - .108), 'suit_c')
            c = wrap_back(back, nm, sz, (0, top_z), 'suit_c' if base != 'biker' else 'suit_a')
        P = join_sculpt([tag(a, 1), tag(c, 1)], 'Patch_' + cid, 60)
        P.data.color_attributes
        write_attrs(P)
        patches.append(P)
    ob = join_sculpt(obs, 'Body')
    bake([ob], .16, 24, 1.15)
    arm = rig(J)
    for o in [ob] + patches:
        skin(o, arm, J)
    print('BODY', kind, 'tris', tris([ob]), 'verts', len(ob.data.vertices), 'patches', [(o.name, tris([o])) for o in patches])
    return ob, arm, J, patches


# =====================================================================================================  heads
HC = V((0, -.046, 1.618))


def helmet_base(r=(.127, .157, .143), chin=True, cut=1.515):
    f = ell(HC, r)
    if chin:
        f = blend(.055, f, ell(HC + V((0, .092, -.066)), (.088, .080, .062)), ell(HC + V((0, -.010, -.060)), (.112, .128, .085)))
    neck = plane((0, 0, cut), (0, .12, -1))
    return lambda p: smax(f(p), neck(p), .012)


HLO, HHI = (-.20, -.27, 1.42), (.20, .22, 1.84)


def visor_region(z0=-.030, z1=.052, x=.125, back=.010):
    c = HC
    return lambda p: np.maximum(np.maximum((c.z + z0 + .10 * np.abs(p[:, 0])) - p[:, 2], p[:, 2] - (c.z + z1 - .10 * np.abs(p[:, 0]))), np.maximum(np.abs(p[:, 0]) - x, (c.y + back) - p[:, 1]))


def eyeport_trim(f, reg, mat='satin'):
    band = lambda p: np.maximum(np.maximum(f(p) - .0045, reg(p) - .008), -reg(p) - .001)
    return sculpt(band, HLO, HHI, .0050, mat, 1000, 'trim', keep=lambda c, n: f(c) > -.003)


def h_full(spikes=False, fin=True):
    f = helmet_base()
    reg = visor_region()
    crest = lambda p: np.maximum(np.abs(p[:, 0]) - .026, (HC.z + .03) - p[:, 2])
    sweepb = both(lambda p: np.maximum(np.abs((p[:, 2] - HC.z + .030) - .45 * (HC.y - p[:, 1])) - .020, p[:, 1] - (HC.y + .040)))
    sculpt(f, HLO, HHI, .0056, 'paint_a', 2600, 'shell', keep=lambda c, n: (reg(c) > -.004) & (crest(c) > -.004) & (sweepb(c) > -.004))
    sculpt(lambda p: np.maximum(f(p) - .0016, crest(p)), HLO, HHI, .0050, 'paint_c', 700, 'crest', keep=lambda c, n: f(c) > -.003, edge=(lambda p: f(p) - .0016, crest))
    sculpt(lambda p: np.maximum(f(p) - .0018, sweepb(p)), HLO, HHI, .0050, 'paint_b', 900, 'sweepb', keep=lambda c, n: f(c) > -.003, edge=(lambda p: f(p) - .0018, sweepb))
    sculpt(lambda p: np.maximum(f(p) - .0030, reg(p)), HLO, HHI, .0050, 'glass', 900, 'visor', keep=lambda c, n: f(c) > -.003, edge=(lambda p: f(p) - .0030, reg))
    eyeport_trim(f, reg)
    s = Surf()
    for x in (-1, 1):
        cyl(.018, .010, (x * .1255, HC.y + .014, HC.z + .010), (1, 0, 0), 'satin', 14, .003)
        p = s.hit((x * .045, 0, HC.z - .080), (0, -1, 0), 0)
        if p:
            box((.034, .014, .010), p, (0, 0, -x * 18), 'tread', .003)
        p = s.hit((x * .040, HC.y + .055, 2), (0, 0, -1), 0)
        if p:
            box((.022, .040, .010), p, (-24, 0, 0), 'satin', .004)
    if fin:
        shell([(HC.y - .100, [(0, HC.z + .108), (.040, HC.z + .100), (.062, HC.z + .078), (.050, HC.z + .070), (0, HC.z + .080)]), (HC.y - .150, [(0, HC.z + .092), (.050, HC.z + .080), (.076, HC.z + .050), (.060, HC.z + .042), (0, HC.z + .062)]),
               (HC.y - .190, [(0, HC.z + .076), (.040, HC.z + .066), (.060, HC.z + .044), (.050, HC.z + .040), (0, HC.z + .062)])], 'paint_b', 1)
    if spikes:
        for k in range(9):
            a = rad(38 + k * 18)
            p = HC + V((0, .150 * cos(a), .140 * sin(a)))
            n = V((0, cos(a), sin(a)))
            lathe([(0, .013), (.006, .0125), (.052 - abs(k - 4) * .003, 0)], 7, 'paint_c', p - n * .004, n)


def face(f_in=.012, mat='skin'):
    hd = blend(.03, ell(HC + V((0, .002, .004)), (.092, .118, .125)), ell(HC + V((0, .052, -.070)), (.066, .062, .058)), cone(HC + V((0, .112, .002)), HC + V((0, .128, -.026)), .012, .017))
    return hd


def h_open(goggles=True, bandana=True, cop=False):
    f = helmet_base((.126, .152, .142), False, 1.535)
    ear = both(ell(HC + V((.098, .010, -.062)), (.034, .066, .058)))
    f0 = blend(.03, f, ear)
    opening = lambda p: np.maximum(np.maximum((HC.y + .052) - p[:, 1], p[:, 2] - (HC.z + .042)), np.abs(p[:, 0]) - .118)
    sh = lambda p: np.maximum(smax(f0(p), -opening(p), .010), -(f0(p) + .018))
    stripe = lambda p: np.abs(np.abs(p[:, 0]) - .024) - .011
    sculpt(sh, HLO, HHI, .0056, 'paint_a', 2600, 'shell', keep=lambda c, n: ~((stripe(c) < -.004) & (f0(c) > -.005) & (c[:, 2] > HC.z)))
    sculpt(lambda p: np.maximum(np.maximum(sh(p) - .0016, stripe(p)), (HC.z) - p[:, 2]), HLO, HHI, .0050, 'paint_c', 800, 'stripe', keep=lambda c, n: f0(c) > -.004, edge=(lambda p: sh(p) - .0016, stripe))
    hd = face()
    sculpt(hd, HLO, HHI, .0062, 'skin', 1300, 'face')
    if bandana:
        reg = lambda p: np.maximum(p[:, 2] - (HC.z - .030 + .10 * np.abs(p[:, 0])), HC.y - .02 - p[:, 1])
        b = displaced(hd, folds(HC + V((0, .08, -.07)), (0, .2, 1), .12, .0045, .017, 31), folds(HC + V((0, .10, -.06)), (1, 0, .4), .09, .003, .021, 32))
        tail = blend(.03, ell(HC + V((0, .048, -.098)), (.072, .062, .040)), cone(HC + V((0, .070, -.115)), HC + V((0, .055, -.170)), .046, .020))
        sculpt(lambda p: np.maximum(displaced(blend(.02, b, tail), folds(HC + V((0, .06, -.13)), (.3, 0, 1), .08, .004, .018, 35))(p) - .005, reg(p)), HLO, HHI, .0056, 'suit_a', 1500, 'bandana', keep=lambda c, n: hd(c) > -.002)
    goggle(hd, 'glass' if not cop else 'chrome')
    if cop:
        o = lathe([(-.004, 0), (-.002, .026), (.004, .024), (.007, 0)], 8, 'gold', HC + V((0, .124, .078)), (0, .86, .5))
        beam([HC + V((-.100, .108, .040)), HC + V((0, .185, .034)), HC + V((.100, .108, .040))], .050, .006, up=(0, .3, 1), mat='satin', n=8, sub=8)


def goggle(hd, lens='glass'):
    c = HC + V((0, .10, .006))
    reg = lambda p: np.maximum(np.maximum(np.abs(p[:, 2] - c.z + .10 * np.abs(p[:, 0])) - .030, np.abs(p[:, 0]) - .078), HC.y + .02 - p[:, 1])
    band = lambda p: np.maximum(np.abs(p[:, 2] - c.z) - .013, p[:, 1] - (HC.y + .07))
    fr = lambda p: np.maximum(np.maximum(hd(p) - .020, reg(p) - .008), -np.maximum(hd(p) - .030, reg(p) + .006))
    sculpt(fr, HLO, HHI, .0050, 'satin', 1000, 'gog')
    sculpt(lambda p: np.maximum(hd(p) - .016, reg(p) + .004), HLO, HHI, .0050, lens, 500, 'lens', keep=lambda c2, n: hd(c2) > .004)


def h_bowl():
    hd = face()
    sculpt(blend(.012, hd, both(ell(HC + V((.094, .0, -.018)), (.012, .020, .030)))), HLO, HHI, .0062, 'skin', 1500, 'face')
    f = ell(HC + V((0, -.004, .010)), (.116, .142, .134))
    brim = plane(HC + V((0, .10, .034)), (0, .20, -1))
    sculpt(lambda p: np.maximum(smax(f(p), brim(p), .006), -(f(p) + .014)), HLO, HHI, .0056, 'paint_a', 1500, 'bowl')
    pts = []
    for k in range(40):
        a = 2 * pi * k / 40
        x, y = .117 * cos(a), HC.y - .004 + .143 * sin(a)
        pts.append((x, y, HC.z + .034 + .20 * (y - HC.y - .10) + .001))
    sweep(pts, .0052, 'chrome', 6, 0, closed=True)
    s = Surf()
    for k in range(7):
        p = s.hit((0, HC.y + .10 - k * .034, 2), (0, 0, -1), 0)
        sphere(.0065, p, 'chrome', 7, 5)
    # beard, combed into strands
    bd = blend(.02, ell(HC + V((0, .070, -.092)), (.066, .058, .060)), cone(HC + V((0, .095, -.120)), HC + V((0, .100, -.215)), .046, .010))
    comb = lambda p: .0042 * np.sin(p[:, 0] * 420 + 2.2 * np.sin(p[:, 2] * 60)) * np.clip((HC.z - .06 - p[:, 2]) * 18, 0, 1)
    mouth = ell(HC + V((0, .128, -.058)), (.024, .020, .007))
    sculpt(lambda p: smax(bd(p) - comb(p), -mouth(p), .004), (-.12, -.04, 1.36), (.12, .16, 1.62), .0044, 'hair', 1800, 'beard', keep=lambda c, n: hd(c) > -.004)
    for x in (-1, 1):   # shades
        plate(round_poly([(-.030, -.016), (.028, -.020), (.034, .014), (-.032, .016)], .010, 4), .004, 0, 'XZ', 'glass', .001, m=Matrix.Translation(HC + V((x * .036, .124, .004))) @ Matrix.Rotation(rad(-x * 14), 4, 'Z') @ PLANES['XZ'])
        rod(HC + V((x * .066, .116, .012)), HC + V((x * .096, .0, .006)), .0028, 'chrome', 6)
    rod(HC + V((-.008, .128, .008)), HC + V((.008, .128, .008)), .0028, 'chrome', 6)


def h_moto():
    f = blend(.05, ell(HC, (.128, .156, .142)), cone(HC + V((0, .10, -.080)), HC + V((0, .175, -.070)), .062, .034), ell(HC + V((0, -.010, -.060)), (.112, .128, .085)))
    neck = plane((0, 0, 1.515), (0, .12, -1))
    f1 = lambda p: smax(f(p), neck(p), .012)
    port = lambda p: np.maximum(np.maximum(np.abs(p[:, 2] - (HC.z + .008)) - .046, np.abs(p[:, 0]) - .108), HC.y + .045 - p[:, 1])
    sh = lambda p: np.maximum(smax(f1(p), -port(p), .010), -(f1(p) + .020))
    sw = both(lambda p: np.abs((p[:, 2] - HC.z - .012) - .55 * (HC.y - p[:, 1])) - .022)
    sculpt(sh, HLO, (.20, .26, 1.84), .0058, 'paint_a', 2600, 'shell', keep=lambda c, n: ~((sw(c) < -.004) & (f1(c) > -.004)))
    sculpt(lambda p: np.maximum(sh(p) - .0018, sw(p)), HLO, (.20, .26, 1.84), .0052, 'paint_c', 900, 'sw', keep=lambda c, n: f1(c) > -.004, edge=(lambda p: sh(p) - .0018, sw))
    hd = face()
    sculpt(hd, HLO, HHI, .0070, 'plastic', 800, 'face')
    goggle(hd, 'lamp_amber' if False else 'glass')
    shell([(HC.y + .040, [(0, HC.z + .150), (.060, HC.z + .138), (.104, HC.z + .092), (.098, HC.z + .084), (.058, HC.z + .128), (0, HC.z + .140)]), (HC.y + .130, [(0, HC.z + .156), (.060, HC.z + .146), (.100, HC.z + .104), (.096, HC.z + .098), (.058, HC.z + .138), (0, HC.z + .148)]),
           (HC.y + .225, [(0, HC.z + .134), (.040, HC.z + .126), (.066, HC.z + .100), (.062, HC.z + .095), (.038, HC.z + .119), (0, HC.z + .127)])], 'paint_b', 2, crease=((2, .6),))
    for k in range(4):
        box((.040 - k * .004, .006, .006), HC + V((0, .206 - k * .002, -.055 - k * .012)), (0, 0, 0), 'tread', 0)


def h_pony():
    h_full(False, False)
    c = HC + V((0, -.128, -.066))
    pts = [c + V((0, 0, .01)), c + V((0, -.050, -.010)), c + V((.006, -.078, -.075)), c + V((-.004, -.082, -.165)), c + V((.004, -.070, -.250))]
    ob = sweep(pts, [.016, .026, .030, .024, .004], 'hair', 14, 8)
    for i, v in enumerate(ob.data.vertices):
        k = i % 10
        v.co += V((sin(k * 2.4) * .004, cos(k * 3.1) * .004, 0))
    cyl(.018, .016, c + V((0, -.016, .006)), (0, 1, .1), 'paint_c', 12, .003)


HEADS = dict(full=lambda: h_full(False, True), spike=lambda: h_full(True, False), open=lambda: h_open(), bowl=h_bowl, moto=h_moto, pony=h_pony, cop=lambda: h_open(True, False, True))


def heads():
    out = []
    J = joints()
    for name, fn in HEADS.items():
        before = set(bpy.context.scene.objects)
        fn()
        obs = [o for o in new_objects(before) if o.type == 'MESH']
        ob = join_sculpt(obs, 'Head_' + name, 38)
        if 'piece' in ob.data.attributes:
            ob.data.attributes.remove(ob.data.attributes['piece'])
        bake([ob], .10, 20, 1.0)
        out.append(ob)
        ob.hide_set(False)
        print('HEAD', name, tris([ob]))
        # park it so the next head bakes alone
        ob.location.x = 5 + len(out)
        bpy.context.view_layer.update()
    for ob in out:
        ob.location.x = 0
    bpy.context.view_layer.update()
    return out


# =====================================================================================================  weapons (grip at origin, business end along +Z)
def zlathe(prof, segs, mat, **k):
    return lathe(prof, segs, mat, (0, 0, 0), (0, 0, 1), **k)


def w_bat():
    zlathe([(-.13, 0), (-.128, .020), (-.118, .026), (-.108, .020), (-.095, .0145), (.10, .0150), (.26, .024), (.42, .033), (.56, .034), (.585, .028), (.592, 0)], 18, 'wood')
    for k in range(9):
        z = -.088 + k * .017
        zlathe([(z, .0155), (z + .003, .0178), (z + .013, .0178), (z + .016, .0155)], 12, 'tape')
    for k in range(10):
        a, z = k * 2.4, .37 + (k % 5) * .044
        d = V((cos(a), sin(a), 0))
        rod(d * .025 + V((0, 0, z)), d * .062 + V((0, 0, z + .006)), .0030, 'steel', 6, .0008)
        rod(d * .060 + V((0, 0, z + .006)), d * .063 + V((0, 0, z + .006)), .0062, 'steel', 8, .0008)
    for z in (.345, .575):
        zlathe([(z - .010, .031), (z - .006, .0355), (z + .006, .0355), (z + .010, .031)], 18, 'cast')


def w_wrench():
    beam([(0, 0, -.10), (0, 0, .30)], [.030, .024], .014, up=(0, 1, 0), mat='red_ano', e=4)
    for z in (-.06, .0, .06, .12):
        box((.034, .017, .010), (0, 0, z), mat='satin', bv=.002)
    plate(round_poly([(-.024, .28), (.024, .28), (.036, .38), (.052, .43), (.040, .455), (.004, .420), (-.012, .44), (.012, .475), (-.010, .49), (-.046, .45), (-.040, .37)], .006), .024, 0, 'XZ', 'steel', .003)
    cyl(.014, .034, (-.004, 0, .335), (0, 1, 0), 'cast', 14, .003)
    for k in range(5):
        box((.008, .025, .003), (.030 - k * .003, 0, .424 + k * .005), (0, 40, 0), 'cast_dk', 0)


def w_chain():
    zlathe([(-.09, 0), (-.09, .017), (-.02, .017), (.05, .016), (.052, 0)], 12, 'hide')
    for k in range(17):
        z = .066 + k * .031
        rx = pi / 2 if k % 2 else 0
        pts = [(.011 * cos(t), 0, .021 * sin(t)) for t in [2 * pi * i / 12 for i in range(12)]]
        ob = sweep(pts, .0046, 'chrome', 6, 0, closed=True)
        xf(ob, Matrix.Translation((.006 * sin(k * .5), 0, z)) @ Matrix.Rotation(rx, 4, 'Z'))
    xf(cyl(.030, .052, (0, 0, 0), (0, 0, 1), 'gold', 6, .006), Matrix.Translation((0, 0, .60)))


def w_baton():
    zlathe([(-.12, 0), (-.118, .018), (-.10, .016), (.02, .016), (.03, .019), (.04, .0155), (.52, .0165), (.54, .014), (.545, 0)], 16, 'gloss')
    rod((0, 0, .035), (.105, 0, .035), .0135, 'gloss', 12, bv=.003)
    for k in range(6):
        zlathe([(-.09 + k * .016, .016), (-.086 + k * .016, .0178), (-.080 + k * .016, .0178), (-.076 + k * .016, .016)], 12, 'rubber')


def w_sign():
    rod((0, 0, -.14), (0, 0, .50), .0145, 'steel', 12)
    o = [V((.185 * cos(rad(22.5 + 45 * k)), .56 + .185 * sin(rad(22.5 + 45 * k)))) for k in range(8)]
    plate(o, .006, 0, 'XZ', 'white', .001)
    c = V((0, .56))
    for s in (-1, 1):
        plate([c + (q - c) * .93 for q in o], .002, s * .0036, 'XZ', 'red_ano', 0)
        text('NOPE', .135, .002, 'white', Matrix.Translation((0, -s * .0056, .56)) @ (Matrix.Rotation(pi, 4, 'Z') if s < 0 else Matrix.Identity(4)) @ Matrix.Rotation(pi / 2, 4, 'X'), 'CooperHewitt-Heavy', res=2)
    zlathe([(-.15, 0), (-.145, .030), (-.13, .040), (-.12, .020)], 9, 'cast', smooth=False)


WEAPONS = dict(bat=w_bat, wrench=w_wrench, chain=w_chain, baton=w_baton, sign=w_sign)


def weapons():
    out = []
    for name, fn in WEAPONS.items():
        before = set(bpy.context.scene.objects)
        fn()
        ob = join([o for o in new_objects(before) if o.type == 'MESH'], 'W_' + name, 35)
        bake([ob], .08, 18, 1.0)
        ob.location.x = 5 + len(out)
        bpy.context.view_layer.update()
        out.append(ob)
        print('WEAPON', name, tris([ob]))
    for o in out:
        o.location.x = 0
    bpy.context.view_layer.update()
    return out


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    what = args[0]
    prev = args[1] if len(args) > 1 and args[1] != '-' else None
    reset()
    if what.startswith('body:'):
        kind = what.split(':')[1]
        ob, arm, J, patches = build(kind)
        if prev:
            for o in patches[1:]:
                bpy.data.objects.remove(o)
            hd = {'race': 'full', 'race_f': 'pony', 'biker': 'open', 'brute': 'bowl', 'cop': 'cop'}[kind]
            HEADS[hd]()
            studio()
            g = bpy.data.objects.get('ground')
            c = (0, -.10, 1.10)
            shot(f'{prev}/r_{kind}_a.png', (1.5, 1.75, 1.55), c, 62, (900, 900))
            shot(f'{prev}/r_{kind}_b.png', (.95, -2.15, 1.65), c, 62, (900, 900))
        else:
            export('body_' + kind, [ob, arm] + patches, skins=True)
    elif what == 'heads':
        obs = heads()
        if prev:
            studio()
            for i, o in enumerate(obs):
                o.location.x = (i - 3) * .36
            for t, e in (('a', (.9, 3.6, 1.75)), ('b', (-.9, -3.7, 1.8))):
                shot(f'{prev}/heads_{t}.png', e, (0, -.05, 1.60), 62, (1800, 620))
        else:
            export('heads', obs)
    elif what == 'weapons':
        obs = weapons()
        if prev:
            studio()
            for i, o in enumerate(obs):
                o.location = ((i - 2) * .40, 0, .5)
            shot(f'{prev}/weapons.png', (.3, -2.6, 1.2), (0, 0, .75), 50, (1300, 700))
        else:
            export('weapons', obs)
