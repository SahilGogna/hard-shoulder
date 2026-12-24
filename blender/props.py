"""Scenery sets.  blender -b -P props.py -- <set> [preview_dir|-] [only,names]"""
import sys, os
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, 'lib'), _d]
from green import *
from kit import *
from bikelib import beam, shell

for n, c, m, r, e in (
        ('stucco', '#E9DFCB', 0, .85, 0), ('stucco2', '#E2C3A0', 0, .85, 0), ('stucco3', '#CFDAD6', 0, .85, 0), ('terracotta', '#B5573A', 0, .78, 0), ('terracotta2', '#9C452E', 0, .78, 0),
        ('timber', '#7B5B40', 0, .85, 0), ('timber_dk', '#4C382A', 0, .85, 0), ('timber_gr', '#8A8078', 0, .88, 0), ('concrete', '#A5A198', 0, .85, 0), ('concrete_dk', '#6E6C68', 0, .85, 0),
        ('sig_blue', '#1F4E9E', 0, .45, 0), ('sig_green', '#1E5E43', 0, .45, 0), ('sig_yel', '#E8B526', 0, .45, 0), ('sig_red', '#B92A1E', 0, .45, 0), ('sig_org', '#E2701C', 0, .45, 0), ('galv', '#9EA4A8', .85, .48, 0),
        ('rock', '#A8927A', 0, .92, 0), ('rock_red', '#A5532F', 0, .92, 0), ('rock_red2', '#B96A3E', 0, .92, 0), ('rock_gr', '#6F7378', 0, .92, 0), ('snowtop', '#E9F0F6', 0, .55, 0), ('rust', '#7C4630', .3, .8, 0), ('rust2', '#94593A', .3, .8, 0),
        ('glow_win', '#FFC67A', 0, .4, 2.2), ('glow_win2', '#FFE3B0', 0, .4, 1.6), ('glow_cool', '#BFE0FF', 0, .4, 1.6), ('glow_dim', '#8A6A44', 0, .4, .5), ('win_dark', '#0C1118', 0, .10, 0),
        ('neon_pink', '#FF2E86', 0, .4, 5.5), ('neon_cyan', '#1FE3FF', 0, .4, 4.5), ('neon_red', '#FF3A1F', 0, .4, 5.5), ('neon_grn', '#39FF6A', 0, .4, 4.), ('neon_yel', '#FFC21F', 0, .4, 4.5), ('neon_vio', '#9A4DFF', 0, .4, 5.), ('neon_wht', '#FFF2E0', 0, .4, 4.5),
        ('bulb', '#FFE0A8', 0, .4, 6.), ('sodium', '#FFB25A', 0, .4, 7.), ('brick', '#6B3A30', 0, .88, 0), ('brick2', '#54423C', 0, .88, 0), ('facade', '#3C4149', 0, .7, 0), ('facade2', '#4A4038', 0, .75, 0), ('facade3', '#2C343D', .3, .4, 0),
        ('cont_r', '#A33426', .2, .6, 0), ('cont_b', '#23507C', .2, .6, 0), ('cont_g', '#2F6B55', .2, .6, 0), ('cont_y', '#C98F27', .2, .6, 0), ('cont_w', '#C9C6BC', .2, .6, 0), ('crane', '#C4482B', .2, .5, 0), ('crane2', '#D9D4C6', .2, .5, 0),
        ('bun', '#C98A45', 0, .5, 0), ('patty', '#4A2A1C', 0, .7, 0), ('cheese', '#F0B22E', 0, .45, 0), ('lettuce', '#6FA03C', 0, .6, 0), ('tomato', '#C23A2A', 0, .4, 0), ('enamel', '#F4F0E6', 0, .25, 0), ('gum', '#D9788A', 0, .5, 0),
        ('sail', '#F2EDE0', 0, .7, 0), ('teal', '#2D8C88', 0, .5, 0), ('sand', '#CBB083', 0, .9, 0), ('denim', '#2C3E5C', 0, .85, 0), ('skin_a', '#D9A47C', 0, .6, 0), ('skin_b', '#8A5A3C', 0, .6, 0), ('skin_c', '#EBC2A0', 0, .6, 0)):
    define(n, c, m, r, e)

RX = Matrix.Rotation(pi / 2, 4, 'X')
Q = True


def face_y(x, y, z, yaw=0):
    """Frame for lettering that faces -Y (towards traffic coming from -Y)."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rad(yaw), 4, 'Z') @ RX


def slab(x0, x1, y0, y1, z0, z1, mat, bv=.02):
    return box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat=mat, bv=bv)


BAYS = (1.7, 2.3, 3.0, 3.4, 4.4, 5.2, 6.2, 7.6)      # widths of room the shader knows, see godot/shaders/rooms.gdshaderinc
panes_made = [0]


def bay_of(w):
    return 8 + 16 * min(range(len(BAYS)), key=lambda i: abs(BAYS[i] - w))


def rooms(ob, at):
    """Tells the shader where every corner of a pane is in the room behind it: at = [(bay, floor)] per vertex."""
    a = ob.data.attributes.new('room', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.array([(x, y, 1) for x, y in at], dtype=np.float32).ravel())


def glaze(ob, x, y, z, w, d):
    """One window in a house: the middle of a room rather wider than it is."""
    W = next((b for b in BAYS if b >= w * 1.5), BAYS[-1])
    panes_made[0] += 1
    i = bay_of(W) + panes_made[0] % 16 + .5
    side = {'-y': lambda p: p.x - x, '+y': lambda p: x - p.x, '+x': lambda p: p.y - y, '-x': lambda p: y - p.y}[d]
    rooms(ob, [(i + side(v.co) / W, int(z / 3) + .26 + (v.co.z - z) / 3.3) for v in ob.data.vertices])


def window(x, y, z, w, h, d, mat='win_dark', frame='white', sill=True, bars=1):
    """d: outward normal, '+x','-x','+y','-y'."""
    s = 1 if d[0] == '+' else -1
    if d[1] == 'y':
        slab(x - w / 2 - .07, x + w / 2 + .07, y - .05, y + .05, z - .07, z + h + .07, frame, .01)
        glaze(slab(x - w / 2, x + w / 2, y + s * .02 - .04, y + s * .02 + .04, z, z + h, mat, 0), x, y, z, w, d)
        if bars:
            slab(x - .02, x + .02, y + s * .055 - .02, y + s * .055 + .02, z, z + h, frame, 0)
        if sill:
            slab(x - w / 2 - .14, x + w / 2 + .14, y - .02, y + s * .18, z - .13, z - .07, frame, .008) if s > 0 else slab(x - w / 2 - .14, x + w / 2 + .14, y - .18, y + .02, z - .13, z - .07, frame, .008)
    else:
        slab(x - .05, x + .05, y - w / 2 - .07, y + w / 2 + .07, z - .07, z + h + .07, frame, .01)
        glaze(slab(x + s * .02 - .04, x + s * .02 + .04, y - w / 2, y + w / 2, z, z + h, mat, 0), x, y, z, w, d)
        if bars:
            slab(x + s * .055 - .02, x + s * .055 + .02, y - .02, y + .02, z, z + h, frame, 0)


# ======================================================================================== common road furniture
def lamp_hwy():
    lathe([(0, .17), (.35, .16), (.38, .11), (9.2, .065), (9.2, 0)], 10, 'galv', (0, 0, 0), (0, 0, 1))
    sweep([(0, 0, 9.1), (-.5, 0, 9.75), (-1.7, 0, 9.95), (-2.6, 0, 9.95)], [.06, .055, .05, .045], 'galv', 8, 5)
    shell([(-.20, [(0, .07), (.10, .06), (.14, .0), (.10, -.03), (0, -.03)]), (.55, [(0, .05), (.07, .04), (.10, .0), (.07, -.02), (0, -.02)])], 'galv', 1)
    ob = bpy.context.scene.objects[-1]
    xf(ob, Matrix.Translation((-2.75, 0, 9.98)) @ Matrix.Rotation(-pi / 2, 4, 'Z'))
    box((.62, .22, .05), (-2.78, 0, 9.93), mat='sodium', bv=.015)
    box((.16, .14, .5), (0, -.14, 1.0), mat='galv', bv=.01)


def lamp_city():
    lathe([(0, .22), (.5, .20), (.55, .12), (7.4, .075), (7.4, 0)], 10, 'satin', (0, 0, 0), (0, 0, 1))
    beam([(.3, 0, 7.3), (-1.0, 0, 7.55), (-2.3, 0, 7.6)], .10, .09, up=(0, 1, 0), mat='satin')
    box((1.0, .26, .07), (-2.0, 0, 7.60), mat='satin', bv=.02)
    box((.90, .18, .04), (-2.0, 0, 7.55), mat='glow_cool', bv=.01)
    box((.05, .42, 1.3), (.0, -.30, 5.2), mat='teal', bv=.01)
    text('PORT', .30, .02, 'neon_wht', Matrix.Translation((-.03, -.30, 5.55)) @ Matrix.Rotation(-pi / 2, 4, 'Z') @ RX, 'CooperHewitt-Heavy', res=1)
    text('MERCY', .26, .02, 'neon_wht', Matrix.Translation((-.03, -.30, 5.20)) @ Matrix.Rotation(-pi / 2, 4, 'Z') @ RX, 'CooperHewitt-Heavy', res=1)


def pole_wood():
    lathe([(-.3, .17), (9.6, .11), (9.6, 0)], 10, 'timber', (0, 0, 0), (0, 0, 1))
    for z, w in ((9.1, 2.6), (8.2, 1.9)):
        box((w, .12, .14), (0, -.12, z), mat='timber_dk', bv=.01)
        for x in (-w * .45, -w * .2, w * .2, w * .45):
            lathe([(0, .02), (.05, .045), (.09, .03), (.13, .045), (.17, .03), (.20, .02), (.20, 0)], 8, 'teal', (x, -.12, z + .07), (0, 0, 1))
    for s in (-1, 1):
        rod((s * .9, -.12, 9.05), (0, -.12, 8.45), .018, 'galv', 5)
    lathe([(0, .20), (.05, .23), (.72, .23), (.78, .16), (.80, 0)], 12, 'galv', (.36, 0, 7.0), (0, 0, 1))


def delin():
    box((.11, .035, 1.05), (0, 0, .50), mat='white', bv=.012, taper=(.9, 1))
    box((.115, .04, .16), (0, 0, .82), mat='ink', bv=.004)
    box((.06, .05, .10), (0, 0, .82), mat='lamp_amber', bv=.004)


def cone():
    box((.38, .38, .035), (0, 0, .018), mat='ink', bv=.008)
    lathe([(.03, .15), (.72, .028), (.72, 0)], 14, 'sig_org', (0, 0, 0), (0, 0, 1))
    for a, b in ((.30, .42), (.50, .58)):
        r = lambda z: .15 - (z - .03) * .1768 + .003
        lathe([(a, r(a)), (b, r(b))], 14, 'white', (0, 0, 0), (0, 0, 1))


def barrel():
    lathe([(0, .30), (.05, .29), (.95, .25), (1.0, .22), (1.0, 0)], 16, 'sig_org', (0, 0, 0), (0, 0, 1))
    for a in (.22, .50, .78):
        r = lambda z: .29 - (z - .05) * .0444 + .004
        lathe([(a, r(a)), (a + .13, r(a + .13))], 16, 'white', (0, 0, 0), (0, 0, 1))
    lathe([(0, .30), (0, .36), (.06, .36), (.07, .30)], 16, 'ink', (0, 0, 0), (0, 0, 1))
    sphere(.07, (0, 0, 1.08), 'lamp_amber', 10, 6)


def chevron():
    """Curve marker: arrow points to +X (mirror in game for the other way)."""
    for x in (-.32, .32):
        rod((x, 0, -.2), (x, 0, 1.75), .035, 'galv', 8)
    slab(-.48, .48, -.05, -.02, .85, 1.75, 'sig_yel', .006)
    plate([(-.30, .95), (.02, .95), (.34, 1.30), (.02, 1.65), (-.30, 1.65), (.02, 1.30)], .012, 0, 'XZ', 'ink', 0, m=Matrix.Translation((0, -.056, 0)) @ PLANES['XZ'])


def chevron_l():
    for x in (-.32, .32):
        rod((x, 0, -.2), (x, 0, 1.75), .035, 'galv', 8)
    slab(-.48, .48, -.05, -.02, .85, 1.75, 'sig_yel', .006)
    plate([(.30, .95), (-.02, .95), (-.34, 1.30), (-.02, 1.65), (.30, 1.65), (-.02, 1.30)][::-1], .012, 0, 'XZ', 'ink', 0, m=Matrix.Translation((0, -.056, 0)) @ PLANES['XZ'])


def fan(seed):
    """A spectator: arms up, shouting."""
    rs = random.Random(seed)
    top, leg, skin = rs.choice(('sig_red', 'sig_yel', 'teal', 'sig_blue', 'white', 'sig_org')), rs.choice(('denim', 'ink', 'sand')), rs.choice(('skin_a', 'skin_b', 'skin_c'))
    for x in (-.10, .10):
        sweep([(x * 1.5, .02, 0), (x * 1.2, .0, .45), (x, 0, .88)], [.055, .065, .085], leg, 7, 3)
        box((.10, .26, .09), (x * 1.5, -.05, .045), mat='white', bv=.02)
    sweep([(0, 0, .84), (0, .01, 1.1), (0, 0, 1.36), (0, 0, 1.46)], [.15, .165, .17, .08], top, 10, 4)
    sphere(.115, (0, -.01, 1.62), skin, 10, 8, (.92, 1, 1.12))
    sphere(.125, (0, .02, 1.66), rs.choice(('ink', 'timber_dk', 'sig_red', 'sand')), 10, 6, (.95, 1, 1))
    up = seed % 4
    for sd in (-1, 1):
        if up == 0 or (up == 1 and sd > 0):
            q = [(sd * .17, 0, 1.38), (sd * .33, -.02, 1.62), (sd * .30, -.10, 1.92)]
        elif up == 2:
            q = [(sd * .17, 0, 1.38), (sd * .30, -.12, 1.20), (sd * .10, -.33, 1.34)]
        else:
            q = [(sd * .17, 0, 1.38), (sd * .29, .02, 1.12), (sd * .20, -.16, .98)]
        sweep(q, [.058, .048, .040], top if up != 3 else skin, 7, 3)
        sphere(.05, q[-1], skin, 7, 5)
    if up == 1:
        rod((.30, -.10, 1.70), (.30, -.10, 2.55), .014, 'timber', 5)
        slab(.30, .95, -.105, -.095, 2.12, 2.52, rs.choice(('sig_red', 'sig_yel')), 0)
    if up == 0 and seed % 8 == 0:
        slab(-.52, .52, -.14, -.12, 1.92, 2.42, 'white', 0)
        text(rs.choice(('CRASH!', 'FASTER', 'HIT HIM')), .24, .01, 'sig_red', face_y(0, -.145, 2.17), 'CooperHewitt-Heavy', res=1)


def tower(seed, w, d, H):
    """Distant night tower: setbacks and a scatter of lit rooms, very few triangles."""
    rs = random.Random(seed)
    V_, F_, MI = [], [], []
    mats = ['glow_win', 'glow_win2', 'glow_cool', 'glow_dim', 'win_dark']
    z = -2
    for lv in range(rs.choice((1, 2, 2, 3))):
        k = 1 - lv * .22
        h = H * (.55 if lv == 0 else .28)
        ww, dd = w * k, d * k
        box((ww, dd, h), (0, 0, z + h / 2), mat=rs.choice(('facade', 'facade2', 'facade3')), bv=0)
        for (o, u, n, L) in (((-ww / 2, -dd / 2), (1, 0), (0, -1), ww), ((ww / 2, -dd / 2), (0, 1), (1, 0), dd), ((ww / 2, dd / 2), (-1, 0), (0, 1), ww), ((-ww / 2, dd / 2), (0, -1), (-1, 0), dd)):
            for q in range(int(h * L / 85)):
                a = rs.uniform(.6, L - 3.2)
                zz = z + 3 + 3.4 * int(rs.uniform(0, max(1, (h - 6) / 3.4)))
                b = a + rs.choice((1.6, 2.4, 4.8, 8.0))
                b = min(b, L - .6)
                i = len(V_)
                for aa, z1 in ((a, zz), (b, zz), (b, zz + 1.9), (a, zz + 1.9)):
                    V_.append((o[0] + u[0] * aa + n[0] * .08, o[1] + u[1] * aa + n[1] * .08, z1))
                F_.append((i, i + 1, i + 2, i + 3))
                MI.append(rs.choices(range(4), (.5, .2, .2, .3))[0])
        z += h
    ob = raw(V_, F_, 'glow_win', False, 'panes')
    for m in mats[1:]:
        ob.data.materials.append(M(m))
    ob.data.polygons.foreach_set('material_index', MI)
    rod((0, 0, z), (0, 0, z + 9), .12, 'satin', 4)
    sphere(.45, (0, 0, z + 9), 'neon_red', 6, 4)


def post(h=2.6, x=0):
    rod((x, 0, -.2), (x, 0, h), .04, 'galv', 8)


def sign_speed():
    post(2.3)
    lathe([(0, .46), (.02, .46), (.02, 0)], 26, 'white', (0, -.04, 2.15), (0, -1, 0))
    lathe([(.021, .45), (.03, .44), (.03, .36), (.021, .35)], 26, 'sig_red', (0, -.04, 2.15), (0, -1, 0))
    text('80', .50, .012, 'ink', face_y(0, -.072, 2.15), 'CooperHewitt-Bold', res=2)
    slab(-.40, .40, -.055, -.035, 1.32, 1.60, 'white', .004)
    text('AS IF', .20, .012, 'ink', face_y(0, -.062, 1.46), 'CooperHewitt-Bold', res=1)


def sign_curve():
    post(2.4)
    o = [V((.62 * cos(rad(a)), 2.1 + .62 * sin(rad(a)))) for a in (0, 90, 180, 270)]
    plate(round_poly(o, .06), .02, 0, 'XZ', 'sig_yel', .003, m=Matrix.Translation((0, -.05, 0)) @ PLANES['XZ'])
    sweep([(-.10, -.07, 1.78), (-.10, -.07, 2.0), (.10, -.07, 2.12), (.10, -.07, 2.34)], .030, 'ink', 6, 5)
    plate([(-.02, 2.30), (.22, 2.30), (.10, 2.48)], .02, 0, 'XZ', 'ink', 0, m=Matrix.Translation((0, -.07, 0)) @ PLANES['XZ'])


def sign_shoulder():
    for x in (-.7, .7):
        post(2.7, x)
    slab(-1.15, 1.15, -.07, -.04, 1.35, 2.75, 'sig_blue', .01)
    for a in ((-1.10, 1.10, 1.39, 1.42), (-1.10, 1.10, 2.68, 2.71)):
        slab(a[0], a[1], -.078, -.06, a[2], a[3], 'white', 0)
    text('HARD SHOULDER', .27, .012, 'white', face_y(0, -.08, 2.40), 'CooperHewitt-Heavy', res=1)
    text('NO STOPPING', .24, .012, 'white', face_y(0, -.08, 2.05), 'CooperHewitt-Bold', res=1)
    text('NO CRYING', .24, .012, 'sig_yel', face_y(0, -.08, 1.70), 'CooperHewitt-Bold', res=1)


def truss(x0, x1, z0, h=1.0, d=.9, mat='galv', n=None):
    n = n or max(4, int(abs(x1 - x0) / 1.4))
    for y in (-d / 2, d / 2):
        for z in (z0, z0 + h):
            rod((x0, y, z), (x1, y, z), .055, mat, 6)
        for k in range(n):
            a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            rod((a, y, z0 if k % 2 else z0 + h), (b, y, z0 + h if k % 2 else z0), .032, mat, 5)
    for k in range(n + 1):
        a = x0 + (x1 - x0) * k / n
        for z in (z0, z0 + h):
            rod((a, -d / 2, z), (a, d / 2, z), .032, mat, 5)


def gantry(l1='SALTBACK', l2='KILN CANYON', col='sig_green'):
    for s in (-1, 1):
        for y in (-.45, .45):
            rod((s * 11.6, y, -.3), (s * 11.6, y, 7.6), .12, 'galv', 10)
        box((1.0, 1.7, .6), (s * 11.6, 0, .2), mat='concrete', bv=.05)
        for k in range(6):
            rod((s * 11.6, -.45 if k % 2 else .45, .6 + k * 1.1), (s * 11.6, .45 if k % 2 else -.45, 1.7 + k * 1.1), .035, 'galv', 5)
    truss(-11.6, 11.6, 6.5, 1.0, .9)
    for x, w, a, b in ((4.3, 7.4, l1, '14 mi'), (-4.6, 6.0, l2, '61 mi')):
        slab(x - w / 2, x + w / 2, -.62, -.56, 5.75, 8.05, col, .02)
        for z in (5.83, 7.94):
            slab(x - w / 2 + .08, x + w / 2 - .08, -.635, -.60, z, z + .035, 'white', 0)
        text(a, .82, .02, 'white', face_y(x, -.64, 7.32), 'CooperHewitt-Bold', res=1)
        text(b, .62, .02, 'white', face_y(x, -.64, 6.42), 'CooperHewitt-Semibold', res=1)


def arch_line(word='FINISH', col='sig_red'):
    """Scaffold arch thrown up across the road for the race."""
    for s in (-1, 1):
        for x in (10.4, 11.6):
            for y in (-.6, .6):
                rod((s * x, y, -.2), (s * x, y, 8.4), .06, 'galv', 8)
        for k in range(7):
            z = .6 + k * 1.15
            for y in (-.6, .6):
                rod((s * 10.4, y, z if k % 2 else z + 1.1), (s * 11.6, y, z + 1.1 if k % 2 else z), .03, 'galv', 5)
                rod((s * 10.4, y, z), (s * 11.6, y, z), .03, 'galv', 5)
        # tyre stacks and lights
        for k in range(5):
            lathe([(-.10, .22), (-.10, .35), (-.05, .39), (.05, .39), (.10, .35), (.10, .22)], 14, 'rubber', (s * 10.2, -1.2, .12 + k * .21), (0, 0, 1))
        for z in (3.0, 4.6, 6.2):
            box((.5, .16, .36), (s * 10.3, -.75, z), mat='satin', bv=.03)
            box((.42, .05, .28), (s * 10.3, -.85, z), mat='bulb', bv=.02)
    truss(-11.6, 11.6, 6.9, 1.5, 1.2)
    slab(-9.6, 9.6, -.80, -.72, 6.65, 8.75, col, .02)
    slab(-9.6, 9.6, .72, .80, 6.65, 8.75, col, .02)
    text(word, 2.25, .06, 'white', face_y(0, -.84, 7.62), 'CooperHewitt-HeavyItalic', res=2)
    for i in range(32):       # chequered band made of tiles
        for j in range(2):
            m = 'ink' if (i + j) % 2 else 'white'
            slab(-9.6 + i * .6, -9.0 + i * .6, -.83, -.78, 5.75 + j * .45, 6.20 + j * .45, m, 0)
    for k in range(17):
        sphere(.10, (-9.6 + k * 1.2, -.82, 8.92), 'bulb', 8, 5)


def billboard_frame(w=11, h=5.2, z=4.2):
    for x in (-w * .33, w * .33):
        beam([(x, .3, -.5), (x, .3, z + h)], .28, .28, up=(0, 1, 0), mat='galv', e=8)
        rod((x, .3, z), (x, 2.2, -.4), .08, 'galv', 6)
    slab(-w / 2, w / 2, -.12, .12, z, z + h, 'white', .04)
    slab(-w / 2 - .15, w / 2 + .15, -.18, .14, z - .15, z, 'satin', .02)
    slab(-w / 2 - .15, w / 2 + .15, -.18, .14, z + h, z + h + .15, 'satin', .02)
    slab(-w / 2, w / 2, -1.2, -.2, z - .55, z - .48, 'galv', .01)
    for k in range(4):
        x = -w * .38 + k * w * .76 / 3
        sweep([(x, -.2, z - .4), (x, -1.3, z - .5), (x, -1.5, z - .1)], .03, 'galv', 5, 4)
        box((.5, .2, .12), (x, -1.45, z + .0), (-35, 0, 0), 'satin', .02)


def bb_burger():
    billboard_frame()
    slab(-5.5, 5.5, -.16, -.10, 4.2, 9.4, 'sig_red', 0)
    text("NORM'S", 2.0, .10, 'white', face_y(-1.9, -.20, 7.9), 'CooperHewitt-HeavyItalic', res=2)
    text('PROBABLY BEEF', .78, .08, 'cheese', face_y(-1.9, -.20, 6.35), 'CooperHewitt-Heavy', res=1)
    text('NEXT EXIT, IF YOU MAKE IT', .46, .06, 'white', face_y(-1.9, -.20, 5.2), 'CooperHewitt-Bold', res=1)
    c = V((3.4, -.7, 6.9))
    f = Matrix.Diagonal((1, .62, 1, 1))
    for prof, m in (([(-1.35, 0), (-1.35, 1.2), (-1.15, 1.42), (-.85, 1.42), (-.80, 1.3)], 'bun'), ([(-.80, 1.46), (-.72, 1.52), (-.42, 1.52), (-.34, 1.44)], 'patty'), ([(-.05, 1.30), (.0, 1.36), (.12, 1.36), (.16, 1.28)], 'tomato'),
                    ([(.18, 1.36), (.35, 1.42), (.75, 1.25), (1.1, .85), (1.3, .35), (1.34, 0)], 'bun')):
        xf(lathe(prof, 26, m, (0, 0, 0), (0, 0, 1)), Matrix.Translation(c) @ f)
    ob = lathe([(-.34, 1.2), (-.30, 1.7), (-.26, 1.72), (-.24, 1.2)], 8, 'cheese', (0, 0, 0), (0, 0, 1))
    xf(ob, Matrix.Translation(c) @ f @ Matrix.Rotation(.4, 4, 'Z'))
    pts = [(1.52 * cos(t), 1.52 * sin(t) * .62, -.12 + .09 * sin(t * 9)) for t in [2 * pi * i / 54 for i in range(54)]]
    xf(sweep(pts, .11, 'lettuce', 6, 0, closed=True), Matrix.Translation(c))
    for k in range(26):
        a, r = k * 2.4, .25 + .032 * k
        z = 1.30 * sqrt(max(0, 1 - (r / 1.42) ** 2)) + .06
        xf(sphere(.05, (0, 0, 0), 'enamel', 6, 4, (1.5, .8, .6)), Matrix.Translation(c + V((r * cos(a), r * sin(a) * .62, z))) @ Matrix.Rotation(a, 4, 'Z'))


def bb_tooth():
    billboard_frame()
    slab(-5.5, 5.5, -.16, -.10, 4.2, 9.4, 'teal', 0)
    text('DR. PAYNE', 1.45, .10, 'white', face_y(1.6, -.20, 8.15), 'CooperHewitt-Heavy', res=2)
    text('EMERGENCY DENTIST', .66, .08, 'white', face_y(1.6, -.20, 6.85), 'CooperHewitt-Bold', res=1)
    text('"WE\'VE SEEN WORSE"', .60, .08, 'cheese', face_y(1.6, -.20, 5.5), 'CooperHewitt-SemiboldItalic', res=1)
    ob = shell([(-.55, [(0, .75), (.55, .92), (1.0, .60), (1.02, -.1), (.80, -.95), (.52, -1.6), (.30, -.7), (0, -.45)]), (.0, [(0, .95), (.68, 1.18), (1.25, .75), (1.25, -.1), (.98, -1.15), (.58, -2.0), (.28, -.8), (0, -.5)]),
                (.55, [(0, .75), (.55, .92), (1.0, .60), (1.02, -.1), (.80, -.95), (.52, -1.6), (.30, -.7), (0, -.45)])], 'enamel', 2)
    xf(ob, Matrix.Translation((-3.7, -.75, 7.35)) @ Matrix.Rotation(rad(10), 4, 'Y'))
    lathe([(0, .40), (.05, .42), (.10, .36), (.10, 0)], 16, 'gold', (-3.35, -1.45, 7.6), (0, -1, 0))


def bb_law():
    billboard_frame()
    slab(-5.5, 5.5, -.16, -.10, 4.2, 9.4, 'sig_yel', 0)
    text('HIT BY A BIKER?', 1.42, .10, 'ink', face_y(0, -.20, 8.35), 'CooperHewitt-Heavy', res=2)
    text('BRUNO & SONS INJURY LAW', .74, .08, 'sig_red', face_y(0, -.20, 6.95), 'CooperHewitt-Bold', res=1)
    text('CALL 555-OUCH', 1.15, .10, 'ink', face_y(0, -.20, 5.35), 'CooperHewitt-HeavyItalic', res=2)


def crowd_barrier():
    for x in (-1.1, 1.1):
        rod((x, 0, .1), (x, 0, 1.1), .025, 'galv', 6)
        box((.05, .6, .04), (x, 0, .03), mat='galv', bv=.01)
    rod((-1.1, 0, 1.1), (1.1, 0, 1.1), .025, 'galv', 6)
    rod((-1.1, 0, .25), (1.1, 0, .25), .02, 'galv', 6)
    for k in range(13):
        rod((-1.0 + k * .166, 0, .25), (-1.0 + k * .166, 0, 1.1), .010, 'galv', 5, bv=0)


# ======================================================================================== coast
def roof_gable(x0, x1, y0, y1, z, h, mat, over=.35, ridge='x'):
    if ridge == 'x':
        ym = (y0 + y1) / 2
        P = [(x0 - over, y0 - over, z - over * h / ((y1 - y0) / 2)), (x1 + over, y0 - over, z - over * h / ((y1 - y0) / 2)), (x1 + over, ym, z + h), (x0 - over, ym, z + h), (x1 + over, y1 + over, z - over * h / ((y1 - y0) / 2)), (x0 - over, y1 + over, z - over * h / ((y1 - y0) / 2))]
        ob = raw(P, [(0, 1, 2, 3), (3, 2, 4, 5)], mat, False)
        solid(ob, .16, 1)
        raw([(x0 + .01, y0, z), (x0 + .01, y1, z), (x0 + .01, ym, z + h)], [(0, 2, 1)], 'stucco', False)
        raw([(x1 - .01, y0, z), (x1 - .01, y1, z), (x1 - .01, ym, z + h)], [(0, 1, 2)], 'stucco', False)
        n = int((x1 - x0) / .42)      # tile ribs
        for s, yy in ((0, y0 - over), (1, y1 + over)):
            ze = z - over * h / ((y1 - y0) / 2)
            for k in range(n + 1):
                x = x0 - over + (x1 - x0 + 2 * over) * k / n
                rod((x, yy, ze + .17), (x, ym, z + h + .17), .055, mat, 5, bv=0)
        rod((x0 - over, ym, z + h + .2), (x1 + over, ym, z + h + .2), .11, mat, 7)


def house_a():
    slab(-4, 4, -3, 3, -1, 3.2, 'stucco', .04)
    roof_gable(-4, 4, -3, 3, 3.2, 1.7, 'terracotta')
    for x in (-2.4, 2.4):
        window(x, -3, 1.0, 1.1, 1.3, '-y', 'glow_win' if x > 0 else 'win_dark', 'teal')
        window(x, 3, 1.0, 1.1, 1.3, '+y', 'win_dark', 'teal')
    window(-4, 0, 1.0, 1.2, 1.3, '-x', 'win_dark', 'teal')
    window(4, 0, 1.0, 1.2, 1.3, '+x', 'win_dark', 'teal')
    slab(-.55, .55, -3.06, -2.95, 0, 2.15, 'teal', .02)
    slab(-1.4, 1.4, -4.4, -3.0, -.4, .02, 'concrete', .03)
    for x in (-1.3, 1.3):
        rod((x, -4.3, 0), (x, -4.3, 2.5), .07, 'timber', 7)
    slab(-1.6, 1.6, -4.6, -2.9, 2.5, 2.62, 'timber', .02)
    slab(1.6, 2.3, .6, 1.3, 3.5, 5.6, 'stucco', .03)
    slab(1.5, 2.4, .5, 1.4, 5.5, 5.7, 'terracotta2', .02)


def house_b():
    slab(-3.4, 3.4, -3, 3, -1, 3.0, 'stucco2', .04)
    slab(-3.4, 1.0, -3, 3, 3.0, 5.8, 'stucco', .04)
    slab(-3.7, 1.3, -3.3, 3.3, 5.8, 6.05, 'terracotta', .03)
    slab(1.0, 3.6, -3.2, 3.2, 3.0, 3.18, 'terracotta', .03)
    for y in (-3.1, 3.1):
        for k in range(9):
            rod((1.1 + k * .3, y, 3.18), (1.1 + k * .3, y, 4.0), .02, 'satin', 5, bv=0)
        rod((1.1, y, 4.0), (3.5, y, 4.0), .03, 'satin', 5)
    for k in range(20):
        rod((3.5, -3.1 + k * .326, 3.18), (3.5, -3.1 + k * .326, 4.0), .02, 'satin', 5, bv=0)
    rod((3.5, -3.1, 4.0), (3.5, 3.1, 4.0), .03, 'satin', 5)
    for x, z, m in ((-2.2, .9, 'win_dark'), (2.2, .9, 'glow_win'), (-2.4, 3.9, 'glow_win2'), (-.2, 3.9, 'win_dark')):
        window(x, -3, z, 1.0, 1.35, '-y', m, 'white')
        window(x, 3, z, 1.0, 1.35, '+y', 'win_dark', 'white')
    for y in (-1.5, 1.5):
        window(-3.4, y, .9, 1.0, 1.35, '-x', 'win_dark', 'white')
        window(3.4, y, .9, 1.0, 1.35, '+x', 'win_dark', 'white')
        window(1.0, y, 3.9, 1.0, 1.35, '+x', 'glow_win2', 'white')
    slab(-.4, .6, -3.06, -2.95, 0, 2.15, 'timber_dk', .02)
    beam([(.1, -3.0, 2.7), (.1, -4.4, 2.35)], 2.2, .05, up=(1, 0, 0), mat='sig_red', e=8)


def house_c():
    slab(-5.5, 5.5, -2.6, 2.6, -1, 2.8, 'stucco3', .04)
    slab(-5.9, 5.9, -4.2, 3.0, 2.8, 3.0, 'white', .03)
    for x in (-5.4, -1.8, 1.8, 5.4):
        rod((x, -4.0, -.3), (x, -4.0, 2.8), .08, 'white', 8)
    slab(-5.9, 5.9, -4.3, -2.6, -.6, .05, 'timber_gr', .02)
    text('BAIT  ICE  REGRET', .82, .06, 'sig_red', face_y(0, -4.24, 3.42), 'CooperHewitt-Heavy', res=2)
    slab(-4.6, 4.6, -4.2, -4.12, 3.02, 3.86, 'white', .02)
    for x in (-4.0, -1.9, 1.9, 4.0):
        window(x, -2.6, .85, 1.4, 1.35, '-y', 'glow_win' if x in (-1.9, 4.0) else 'win_dark', 'white')
    slab(-.55, .55, -2.66, -2.55, 0, 2.15, 'sig_red', .02)
    for s in (-1, 1):
        window(s * 5.5, 0, .85, 1.4, 1.35, ('+' if s > 0 else '-') + 'x', 'win_dark', 'white')
    lathe([(0, .30), (.6, .30), (.7, .2), (.7, 0)], 12, 'sig_blue', (3.0, -3.4, .05), (0, 0, 1))
    box((1.1, .7, .9), (-3.2, -3.2, .5), mat='white', bv=.03)


def lighthouse():
    p = [(-1.5, 3.9), (0, 3.7), (.6, 3.4), (.6, 3.05), (21, 1.95), (21.2, 2.6), (21.6, 2.7), (21.7, 2.0)]
    lathe(p, 28, 'white', (0, 0, 0), (0, 0, 1))
    r = lambda z: 3.05 - (z - .6) * .0539 + .02
    for a, b in ((4.5, 8.6), (12.7, 16.8)):
        lathe([(a, r(a)), (b, r(b))], 28, 'sig_red', (0, 0, 0), (0, 0, 1))
    lathe([(21.7, 1.35), (24.2, 1.35)], 12, 'glass', (0, 0, 0), (0, 0, 1), smooth=False)
    lathe([(22.0, .4), (22.3, .7), (23.4, .7), (23.7, .4), (23.7, 0)], 12, 'bulb', (0, 0, 0), (0, 0, 1))
    lathe([(24.2, 1.6), (24.4, 1.62), (25.6, .3), (26.0, .25), (26.1, 0)], 18, 'sig_red', (0, 0, 0), (0, 0, 1))
    for k in range(12):
        a = 2 * pi * k / 12
        rod((1.36 * cos(a), 1.36 * sin(a), 21.7), (1.36 * cos(a), 1.36 * sin(a), 24.3), .05, 'satin', 5, bv=0)
        rod((2.55 * cos(a), 2.55 * sin(a), 21.6), (2.55 * cos(a), 2.55 * sin(a), 22.6), .03, 'satin', 5, bv=0)
    for z in (22.1, 22.6):
        sweep([(2.55 * cos(t), 2.55 * sin(t), z) for t in [2 * pi * i / 24 for i in range(24)]], .035, 'satin', 5, 0, closed=True)
    for z, a in ((3, 0), (8, 1.2), (13, 2.4), (18, 3.6)):
        rr = r(z)
        ob = box((.12, .7, 1.1), (0, 0, 0), mat='win_dark', bv=.02)
        xf(apply(ob), Matrix.Rotation(a - pi / 2, 4, 'Z') @ Matrix.Translation((rr, 0, z)))
    slab(3, 9, -2.4, 2.4, -1, 2.8, 'white', .04)
    roof_gable(3, 9, -2.4, 2.4, 2.8, 1.6, 'terracotta2')
    for x in (4.6, 7.4):
        window(x, -2.4, .9, 1.0, 1.2, '-y', 'glow_win', 'white')


def boat():
    ob = shell([(-3.2, [(0, .55), (.6, .55), (.85, .50), (.55, .0), (0, -.2)]), (-1, [(0, .55), (.9, .55), (1.15, .52), (.8, -.1), (0, -.45)]), (1.4, [(0, .62), (.7, .62), (.9, .60), (.55, .0), (0, -.35)]), (3.6, [(0, .85), (.03, .85), (.05, .84), (.03, .6), (0, .4)])], 'white', 2)
    rod((0, .3, .5), (0, .3, 9.0), .06, 'timber', 7)
    rod((0, .3, 1.4), (0, -2.9, 1.5), .05, 'timber', 6)
    raw([(0, .2, 1.6), (.35, -1.3, 1.7), (0, -2.8, 1.7), (0, .25, 8.7), (.42, -.7, 4.4)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], 'sail', True)
    raw([(0, 3.4, 1.0), (.25, 2.0, 1.1), (0, .5, 1.1), (0, .4, 7.6), (.3, 1.4, 3.6)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], 'sail', True)
    slab(-.45, .45, -1.6, .1, .5, .95, 'timber', .08)


def stack(seed, s):
    """Sea stack: one eroded tower with ledges, plus fallen blocks round its feet."""
    rs = random.Random(seed)
    for k, (r, h, x, y) in enumerate(((1, 2.1, 0, 0), (.62, 1.15, .72, .25), (.5, .7, -.7, -.35), (.34, .4, .2, -.95))):
        o = rock(seed * 10 + k, (r * s, r * s * .86, h * s), 'rock', 4 if k < 2 else 3, 30, .07, .10)
        for v in o.data.vertices:
            t = max(0, min(1, (v.co.z / (h * s) + .2)))
            v.co.x *= 1.12 - .42 * t
            v.co.y *= 1.12 - .42 * t
        xf(o, TR((x * s, y * s, 0), (0, 0, rs.uniform(0, 360))))


# ======================================================================================== desert
def hoodoo(seed):
    rs = random.Random(seed)
    H = rs.uniform(8, 13)
    prof = []
    for i in range(26):
        t = i / 25
        w = 1.6 * (1 - .45 * t) * (1 + .22 * sin(t * 17 + seed) + .10 * sin(t * 41 + seed * 2))
        if t > .82:
            w = 2.0 * (1 - ((t - .90) / .13) ** 2 * .9)
        prof.append((t * H - .5, max(w, .2)))
    prof.append((H - .45, 0))
    ob = lathe(prof, 18, 'rock_red', (0, 0, 0), (0, 0, 1), smooth=False)
    sz = np.random.RandomState(seed)
    ph = sz.uniform(0, 6, 4)
    for v in ob.data.vertices:
        a = atan2(v.co.y, v.co.x)
        k = 1 + .16 * sin(2 * a + ph[0] + v.co.z * .2) + .10 * sin(5 * a + ph[1] + v.co.z * .5)
        v.co.x *= k
        v.co.y *= k
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    ob.data.materials.append(M('rock_red2'))
    for p in ob.data.polygons:
        if int((p.center.z + .3 * sin(p.center.x * 2)) * 1.1) % 3 == 0:
            p.material_index = 1


def arch_rock():
    """Natural arch across the road."""
    rs = np.random.RandomState(4)
    pts = [(-21, 0, -4), (-17.5, .5, 5), (-12, -.5, 13.5), (-3, .8, 17), (6, 0, 16), (13.5, -.6, 11), (18, .4, 3), (21, 0, -4)]
    P = catmull(pts, 9)
    v, f = [], []
    seg, m = 22, len(P)
    for i in range(m):
        T = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized()
        y = V((0, 1, 0))
        x = y.cross(T).normalized()
        t = i / (m - 1)
        r = 3.1 + 3.4 * abs(t - .5) ** 1.6 * 2.2
        for k in range(seg):
            a = 2 * pi * k / seg
            q = P[i] + (x * cos(a) * r + y * sin(a) * r * 1.15)
            z = q.z
            w = 1 + .13 * sin(z * 1.9 + .4 * sin(q.x)) + .10 * sin(3 * a + t * 13) + .07 * sin(7 * a + t * 29) + rs.uniform(-.025, .025)
            v.append(P[i] + (x * cos(a) * r + y * sin(a) * r * 1.15) * w)
    for i in range(m - 1):
        for k in range(seg):
            f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
    ob = raw(v, f, 'rock_red', True, 'arch')
    fix_normals(ob)
    ob.data.materials.append(M('rock_red2'))
    for p in ob.data.polygons:
        if int((p.center.z + .5 * sin(p.center.x * .8)) * .9) % 3 == 0:
            p.material_index = 1
    for k, (x, y, s) in enumerate(((-17, 4, 2.2), (17.5, -4.4, 2.6), (19, 4, 1.8), (-19, -5, 1.6))):
        xf(rock(60 + k, (s, s * .9, s * .8), 'rock_red', 3, 16, .06, .05), TR((x, y, .3)))


def motel():
    slab(-14, 6, -3, 3, -.8, 3.0, 'stucco2', .04)
    slab(-14.6, 6.6, -5.2, 3.4, 3.0, 3.25, 'white', .03)
    slab(-14.6, 6.6, -5.3, -5.15, 2.9, 3.45, 'teal', .02)
    for k in range(6):
        x = -12.6 + k * 3.35
        slab(x - .5, x + .5, -3.06, -2.95, 0, 2.1, 'sig_red' if k % 2 else 'teal', .02)
        window(x + 1.4, -3, .8, 1.2, 1.2, '-y', 'glow_win' if k in (1, 4) else 'win_dark', 'white')
        rod((x - .9, -5.0, -.4), (x - .9, -5.0, 3.0), .06, 'white', 7)
        box((.18, .10, .14), (x + .78, -3.05, 2.2), mat='bulb', bv=.02)
    slab(6, 12, -4, 3, -.8, 4.2, 'stucco', .04)
    slab(5.6, 12.4, -4.5, 3.4, 4.2, 4.5, 'terracotta', .03)
    window(9, -4, .6, 3.6, 2.2, '-y', 'glow_win2', 'white')
    # the sign
    for x in (15.2, 17.4):
        beam([(x, -5, -.5), (x, -5, 9.6)], .22, .22, up=(0, 1, 0), mat='white', e=8)
    slab(13.6, 19.0, -5.3, -4.7, 5.6, 9.8, 'teal', .08)
    text('KILN', 1.55, .12, 'neon_red', face_y(16.3, -5.38, 8.75), 'CooperHewitt-HeavyItalic', res=2)
    text('MOTEL', 1.15, .12, 'neon_wht', face_y(16.3, -5.38, 7.35), 'CooperHewitt-Heavy', res=2)
    text('VACANCY', .62, .10, 'neon_grn', face_y(16.3, -5.38, 6.2), 'CooperHewitt-Bold', res=1)
    slab(14.2, 18.4, -5.2, -4.8, 4.2, 5.2, 'white', .04)
    text('POOL (DRY)', .56, .06, 'ink', face_y(16.3, -5.24, 4.7), 'CooperHewitt-Bold', res=1)
    # arrow of bulbs
    pts = [(19.6, -5.2, 10.6), (13.2, -5.2, 10.9), (11.6, -5.2, 8.4), (11.9, -5.2, 5.6)]
    P = catmull(pts, 7)
    sweep(P, .18, 'neon_yel', 7, 0)
    plate([(11.0, 5.9), (12.8, 5.9), (11.9, 4.4)], .3, 0, 'XZ', 'neon_yel', .02, m=Matrix.Translation((0, -5.2, 0)) @ PLANES['XZ'])


def gas_station():
    slab(-6, 6, 2, 8, -.5, 3.4, 'stucco', .04)
    slab(-6.3, 6.3, 1.6, 8.3, 3.4, 4.3, 'sig_red', .04)
    text('GASP', .95, .10, 'white', face_y(0, 1.54, 3.86), 'CooperHewitt-HeavyItalic', res=2)
    window(-3, 2, .5, 4.2, 2.1, '-y', 'glow_win2', 'white')
    slab(.4, 1.6, 1.94, 2.05, 0, 2.2, 'win_dark', .02)
    window(3.9, 2, .9, 2.2, 1.4, '-y', 'win_dark', 'white')
    slab(-6.5, 6.5, -6.5, -.5, 4.6, 5.2, 'white', .05)
    slab(-6.55, 6.55, -6.55, -.45, 4.75, 4.98, 'sig_red', .02)
    for x in (-4, 4):
        rod((x, -3.5, 0), (x, -3.5, 4.6), .14, 'white', 10)
        box((1.4, .55, .16), (x * .5, -3.5, .08), mat='concrete', bv=.03)
        box((.70, .48, 1.55), (x * .5, -3.5, .9), mat='sig_red', bv=.06, segs=2)
        box((.50, .50, .40), (x * .5, -3.5, 1.30), mat='white', bv=.02)
        lathe([(0, .30), (.05, .34), (.12, .34), (.17, .30), (.17, 0)], 16, 'bulb', (x * .5, -3.42, 2.05), (0, -1, 0))
        sweep([(x * .5 + .36, -3.5, 1.3), (x * .5 + .62, -3.5, .7), (x * .5 + .42, -3.5, .5), (x * .5 + .38, -3.5, 1.0)], .025, 'rubber', 6, 5)
    for x in (-3, 0, 3):
        box((.9, .9, .05), (x, -3.5, 4.58), mat='glow_cool', bv=.01)
    lathe([(-.5, .16), (7.2, .12), (7.2, 0)], 10, 'galv', (8.6, -5, 0), (0, 0, 1))
    lathe([(-.22, 0), (-.22, 1.35), (-.15, 1.45), (.15, 1.45), (.22, 1.35), (.22, 0)], 24, 'sig_red', (8.6, -5, 8.4), (0, 1, 0))
    text('GASP', .92, .10, 'neon_wht', face_y(8.6, -5.27, 8.6), 'CooperHewitt-HeavyItalic', res=2)
    text('LAST AIR 61 mi', .30, .06, 'white', face_y(8.6, -5.27, 7.85), 'CooperHewitt-Bold', res=1)


def water_tower(name='KILN'):
    for k in range(4):
        a = pi / 4 + k * pi / 2
        x, y = cos(a), sin(a)
        beam([(3.3 * x, 3.3 * y, -.5), (2.3 * x, 2.3 * y, 11)], .22, .22, up=(-y, x, 0), mat='rust', e=8)
        b = a + pi / 2
        for z0, z1 in ((.5, 5.5), (5.5, 10.5)):
            r0, r1 = 3.3 - z0 * .087, 3.3 - z1 * .087
            rod((r0 * x, r0 * y, z0), (r1 * cos(b), r1 * sin(b), z1), .05, 'rust', 5)
            rod((r1 * x, r1 * y, z1), (r0 * cos(b), r0 * sin(b), z0), .05, 'rust', 5)
            rod((r1 * x, r1 * y, z1), (r1 * cos(b), r1 * sin(b), z1), .06, 'rust', 5)
    lathe([(10.6, 0), (10.6, 3.3), (10.9, 3.3), (10.9, 2.9), (15.4, 2.9), (15.5, 3.05), (17.6, .4), (17.9, .3), (17.9, 0)], 24, 'timber_gr', (0, 0, 0), (0, 0, 1))
    for z in (11.6, 12.9, 14.2, 15.2):
        lathe([(z - .06, 2.9), (z - .05, 2.96), (z + .05, 2.96), (z + .06, 2.9)], 24, 'rust', (0, 0, 0), (0, 0, 1))
    rod((0, 0, 0), (0, 0, 10.6), .18, 'rust', 8)
    ob = text(name, 1.7, 0, 'white', None, 'CooperHewitt-Heavy', res=2)
    _g = __import__('kit')._grid
    _g(ob, .3, (0,))
    for v in ob.data.vertices:
        a = v.co.x / 2.95
        v.co = V((2.96 * sin(a), -2.96 * cos(a), 13.55 + v.co.y))


def pumpjack():
    slab(-1.0, 1.0, -3.4, 3.6, 0, .35, 'concrete', .03)
    for x in (-.6, .6):
        beam([(x * 1.4, -.9, .35), (x * .5, 0, 4.2)], .16, .16, up=(1, 0, 0), mat='sig_yel', e=8)
        beam([(x * 1.4, .9, .35), (x * .5, 0, 4.2)], .16, .16, up=(1, 0, 0), mat='sig_yel', e=8)
    m = Matrix.Translation((0, 0, 4.3)) @ Matrix.Rotation(rad(14), 4, 'X')
    for o in (box((.34, 6.0, .5), (0, .2, 0), mat='sig_yel', bv=.03), plate(round_poly([(3.0, -.95), (3.55, -.6), (3.75, 0), (3.6, .65), (3.05, 1.05), (3.0, .3)], .1), .44, 0, 'YZ', 'sig_yel', .02), box((.7, .9, .9), (0, -2.9, -.3), mat='rust', bv=.05)):
        xf(apply(o), m)
    rod((0, 3.55, 5.0), (0, 3.55, .4), .03, 'steel', 6)
    lathe([(0, .28), (.6, .28), (.7, .16), (1.0, .16), (1.0, 0)], 12, 'rust', (0, 3.55, .35), (0, 0, 1))
    for x in (-.55, .55):
        lathe([(-.1, 0), (-.1, 1.1), (.1, 1.1), (.1, 0)], 18, 'rust2', (x, -2.2, 1.6), (1, 0, 0))
        beam([(x, -2.0, 1.4), (x * .8, -2.8, 3.7)], .10, .10, up=(1, 0, 0), mat='sig_yel', e=8)
    box((.9, 1.2, 1.0), (0, -2.3, .85), mat='rust', bv=.05)


def windpump():
    for k in range(4):
        a = pi / 4 + k * pi / 2
        beam([(1.6 * cos(a), 1.6 * sin(a), -.4), (.18 * cos(a), .18 * sin(a), 10)], .10, .10, up=(-sin(a), cos(a), 0), mat='rust2', e=8)
        b = a + pi / 2
        for z0, z1 in ((.4, 3), (3, 5.6), (5.6, 8)):
            r0, r1 = 1.6 - z0 * .137, 1.6 - z1 * .137
            rod((r0 * cos(a), r0 * sin(a), z0), (r1 * cos(b), r1 * sin(b), z1), .025, 'rust2', 4, bv=0)
            rod((r1 * cos(a), r1 * sin(a), z1), (r1 * cos(b), r1 * sin(b), z1), .03, 'rust2', 4, bv=0)
    for k in range(18):
        a = 2 * pi * k / 18
        ob = box((.30, .03, 1.15), (0, 0, 1.0), (0, 0, 28), 'galv', 0, taper=(1.5, 1))
        xf(apply(ob), Matrix.Translation((0, -.7, 10.3)) @ Matrix.Rotation(a, 4, 'Y'))
    lathe([(-.4, .16), (.5, .16), (.5, 0)], 10, 'rust2', (0, -.3, 10.3), (0, 1, 0))
    beam([(0, .1, 10.3), (0, 2.2, 10.3)], .06, .06, up=(1, 0, 0), mat='rust2')
    plate([(1.6, 9.8), (3.0, 9.4), (3.0, 11.2), (1.6, 10.8)], .03, 0, 'YZ', 'sig_red', 0)


def wreck():
    from vehicles import ring as vr
    st = [(2.3, .62, .5, .05, .7, .55, .75, .5, .25), (1.9, .80, .72, .05, .84, .72, .9, .62, .12), (.95, .92, .72, .04, .85, .86, .91, .74, .08), (.9, .94, .7, .04, .85, .88, .91, .74, .08), (.2, 1.34, .56, .045, .85, .92, .91, .75, .08), (-.9, 1.36, .56, .05, .85, .94, .91, .76, .08), (-1.5, 1.04, .62, .04, .84, .96, .91, .77, .08), (-2.2, .92, .60, .06, .78, .85, .85, .72, .2)]
    ob = shell([vr(*q) for q in st], 'rust', 1, mats=lambda i, k: 'win_dark' if (i == 3 and k < 3) or (i in (4,) and k == 2) or (i == 5 and k < 2) else 'rust')
    apply(ob)
    for v in ob.data.vertices:
        v.co += rdir() * .025
    xf(ob, Matrix.Translation((0, 0, -.12)) @ Matrix.Rotation(rad(6), 4, 'Y'))
    for x, y in ((.75, 1.4), (-.78, 1.4), (.78, -1.4)):
        lathe([(-.1, .16), (-.1, .30), (.1, .30), (.1, .16)], 14, 'rust2', (x, y, .16), (1, 0, .3))


# ======================================================================================== port city
def building(seed, w, d, floors, fmat, style, sign=None):
    """Night tower: every window is its own lit or dark pane set into a relief facade."""
    rs = random.Random(seed)
    fh = 3.3
    H = floors * fh + 1.2
    slab(-w / 2, w / 2, -d / 2, d / 2, -2, H, fmat, .05)
    V_, F_, MI, R_ = [], [], [], []
    mats = ['win_dark', 'glow_win', 'glow_win2', 'glow_cool', 'glow_dim', fmat]
    prob = (.52, .16, .08, .08, .16)

    def pane(o, u, n, a, b, z0, z1, m, wide, first, out=.06):
        k = len(V_)
        for aa, zz in ((a, z0), (b, z0), (b, z1), (a, z1)):
            V_.append(tuple(V(o) + V(u) * aa + V(n) * out + V((0, 0, zz))))
            R_.append((bay_of(wide) + (aa - first) / wide, zz / fh))
        F_.append((k, k + 1, k + 2, k + 3))
        MI.append(m)
    for o, u, n, L in (((-w / 2, -d / 2, 0), (1, 0, 0), (0, -1, 0), w), ((w / 2, -d / 2, 0), (0, 1, 0), (1, 0, 0), d), ((w / 2, d / 2, 0), (-1, 0, 0), (0, 1, 0), w), ((-w / 2, d / 2, 0), (0, -1, 0), (-1, 0, 0), d)):
        bay = {'grid': 2.3, 'band': 3.4, 'slot': 1.7, 'loft': 3.0}[style]
        nb = max(2, int((L - 1.0) / bay))
        off = (L - nb * bay) / 2
        for fl in range(1, floors):
            lit = rs.random() < .75
            for b in range(nb):
                a0, a1 = off + b * bay, off + (b + 1) * bay
                g = {'grid': .42, 'band': .10, 'slot': .40, 'loft': .30}[style]
                z0, z1 = fl * fh + {'grid': .8, 'band': 1.0, 'slot': .3, 'loft': .6}[style], fl * fh + {'grid': 2.7, 'band': 2.7, 'slot': 3.0, 'loft': 2.9}[style]
                m = rs.choices(range(5), prob)[0] if lit else 0
                pane(o, u, n, a0 + g, a1 - g, z0, z1, m, bay, off)
        U, N = V(u), V(n)
        for fl in range(1, floors + 1):       # ledges
            c = V(o) + U * L / 2 + N * .12 + V((0, 0, fl * fh + .12))
            sx, sy = (L + .3, .34) if abs(U.x) > .5 else (.34, L + .3)
            if style in ('band', 'loft') or fl in (1, floors):
                box((sx, sy, .24), c, mat='concrete_dk', bv=0)
        if style in ('grid', 'slot'):
            for b in range(nb + 1):
                c = V(o) + U * (off + b * bay) + N * .12 + V((0, 0, H / 2 + 1.2))
                sx, sy = (.30, .34) if abs(U.x) > .5 else (.34, .30)
                box((sx, sy, H - 3.0), c, mat='concrete_dk' if style == 'slot' else fmat, bv=0)
        nb2 = max(1, int(L / 5))              # shop fronts
        for b in range(nb2):
            a0 = L * b / nb2 + .4
            a1 = L * (b + 1) / nb2 - .4
            pane(o, u, n, a0, a1, .4, 2.7, rs.choice((1, 2, 3, 0)), L / nb2, 0, .10)
    ob = raw(V_, F_, 'win_dark', False, 'panes')
    rooms(ob, R_)
    for m in mats[1:]:
        ob.data.materials.append(M(m))
    ob.data.polygons.foreach_set('material_index', MI)
    slab(-w / 2 - .2, w / 2 + .2, -d / 2 - .2, d / 2 + .2, H, H + .7, 'concrete_dk', .04)
    for k in range(rs.randrange(2, 5)):       # roof plant
        x, y = rs.uniform(-w * .3, w * .3), rs.uniform(-d * .3, d * .3)
        s = rs.uniform(1.4, 3)
        box((s, s * .8, s * .7), (x, y, H + .7 + s * .35), mat=rs.choice(('galv', 'concrete', 'satin')), bv=.04)
    if rs.random() < .6:
        lathe([(0, 1.4), (2.4, 1.4), (3.0, .2), (3.0, 0)], 12, 'timber_dk', (w * .22, d * .2, H + 1.9), (0, 0, 1))
        for k in range(4):
            a = pi / 4 + k * pi / 2
            rod((w * .22 + 1.1 * cos(a), d * .2 + 1.1 * sin(a), H + .5), (w * .22 + 1.1 * cos(a), d * .2 + 1.1 * sin(a), H + 1.9), .07, 'satin', 5)
    rod((-w * .3, d * .2, H), (-w * .3, d * .2, H + 7), .06, 'satin', 5)
    sphere(.16, (-w * .3, d * .2, H + 7), 'neon_red', 8, 5)
    if sign:
        sign(w, d, H)


def vert_sign(word, col, box_mat='facade3', z0=5, size=2.0):
    def f(w, d, H):
        n = len(word)
        h = size * 1.05
        slab(-w / 2 - 2.2, -w / 2 - .2, -d / 2 - .35, -d / 2 + .15, z0, z0 + n * h + .6, box_mat, .06)
        for i, c in enumerate(word):
            text(c, size, .10, col, face_y(-w / 2 - 1.2, -d / 2 - .42, z0 + (n - i - .5) * h + .3), 'CooperHewitt-Heavy', res=2)
        e = .07
        x0, x1, zt = -w / 2 - 2.15, -w / 2 - .25, z0 + n * h + .5
        sweep([(x0, -d / 2 - .4, z0 + .1), (x1, -d / 2 - .4, z0 + .1), (x1, -d / 2 - .4, zt), (x0, -d / 2 - .4, zt)], e, 'neon_wht', 5, 0, closed=True)
        for z in (z0 + 1, z0 + n * h - .5):
            rod((-w / 2 - .3, -d / 2 - .1, z), (-w / 2 + .3, -d / 2 + .1, z), .08, 'satin', 6)
    return f


def roof_sign(word, col, size=3.6):
    def f(w, d, H):
        text(word, size, .25, col, face_y(0, -d / 2 + 1.0, H + 1.3 + size * .45), 'CooperHewitt-HeavyItalic', res=2)
        for k in range(5):
            x = -w * .36 + k * w * .18
            rod((x, -d / 2 + 1.3, H + .5), (x, -d / 2 + 1.3, H + 1.3 + size * .8), .07, 'satin', 5)
            rod((x, -d / 2 + 1.3, H + 1.3 + size * .6), (x, -d / 2 + 3.2, H + .5), .05, 'satin', 5)
        for z in (H + 1.1, H + 1.5 + size * .8):
            rod((-w * .42, -d / 2 + 1.25, z), (w * .42, -d / 2 + 1.25, z), .06, 'satin', 5)
    return f


def front_sign(word, col, sub, subcol, size=1.5):
    def f(w, d, H):
        slab(-w * .44, w * .44, -d / 2 - .55, -d / 2 - .1, 3.0, 5.0, 'facade3', .08)
        text(word, size, .12, col, face_y(0, -d / 2 - .62, 4.18), 'CooperHewitt-HeavyItalic', res=2)
        text(sub, .42, .06, subcol, face_y(0, -d / 2 - .62, 3.28), 'CooperHewitt-Bold', res=1)
        beam([(-w * .44, -d / 2 - 1.5, 2.7), (w * .44, -d / 2 - 1.5, 2.7)], .1, .1, up=(0, 0, 1), mat='satin')
        raw([(-w * .44, -d / 2 - .1, 3.0), (w * .44, -d / 2 - .1, 3.0), (w * .44, -d / 2 - 1.6, 2.65), (-w * .44, -d / 2 - 1.6, 2.65)], [(0, 1, 2, 3)], 'cont_r', False)
    return f


def neon_blade(word, col, col2):
    """Free standing roadside neon totem."""
    rod((0, 0, -.5), (0, 0, 8.6), .16, 'satin', 10)
    n = len(word)
    h = 1.25
    z0 = 8.6 - n * h
    slab(-.95, .95, -.28, .28, z0 - .2, 8.8, 'facade3', .10)
    for i, c in enumerate(word):
        for s in (1, -1):
            text(c, 1.25, .08, col, Matrix.Translation((0, 0, 0)) @ (face_y(0, -.32, z0 + (n - i - .5) * h) if s > 0 else Matrix.Rotation(pi, 4, 'Z') @ face_y(0, -.32, z0 + (n - i - .5) * h)), 'CooperHewitt-Heavy', res=2)
    for y in (-.31, .31):
        sweep([(-.88, y, z0 - .1), (.88, y, z0 - .1), (.88, y, 8.7), (-.88, y, 8.7)], .05, col2, 5, 0, closed=True)


def crane():
    """Ship to shore gantry crane."""
    m = 'crane'
    for x in (-9, 9):
        for y in (-7, 7):
            beam([(x, y, -.5), (x, y, 34)], 1.0, 1.0, up=(1, 0, 0), mat=m, e=8)
            box((1.6, 2.6, 1.2), (x, y, .6), mat='satin', bv=.1)
        for z in (12, 33):
            beam([(x, -7, z), (x, 7, z)], .9, .9, up=(1, 0, 0), mat=m, e=8)
        rod((x, -7, 12), (x, 7, 33), .30, m, 8)
        rod((x, 7, 12), (x, -7, 33), .30, m, 8)
    for y in (-7, 7):
        for z in (12.5, 33.5):
            beam([(-9, y, z), (9, y, z)], .9, .9, up=(0, 1, 0), mat=m, e=8)
    for y in (-2.4, 2.4):
        beam([(-26, y, 35), (52, y, 35)], 1.4, .8, up=(0, 0, 1), mat=m, e=8)
        rod((0, y, 52), (50, y, 35.8), .16, 'galv', 6)
        rod((0, y, 52), (28, y, 35.8), .16, 'galv', 6)
        rod((0, y, 52), (-25, y, 35.8), .16, 'galv', 6)
        beam([(-4, y, 35), (0, y, 52)], .7, .7, up=(0, 1, 0), mat=m, e=8)
        beam([(9, y, 35), (0, y, 52)], .7, .7, up=(0, 1, 0), mat=m, e=8)
        for k in range(12):
            box((.18, .18, .3), (-24 + k * 6.6, y, 36.0), mat='bulb', bv=0)
    for k in range(20):
        rod((-24 + k * 3.9, -2.4, 35), (-24 + k * 3.9, 2.4, 35), .14, m, 6)
    box((9, 5.4, 4.2), (-14, 0, 38.6), mat='crane2', bv=.15)
    box((3, 3, 2.8), (24, 0, 32.8), mat='crane2', bv=.12)
    box((2.6, .1, 1.4), (24, -1.52, 33), mat='glow_win2', bv=0)
    for s in (-1, 1):
        rod((30 + s * 2, s, 34.4), (30 + s * 2, s, 19), .05, 'satin', 4, bv=0)
        rod((30 - s * 2, s, 34.4), (30 - s * 2, s, 19), .05, 'satin', 4, bv=0)
    box((2.6, 12.2, .6), (30, 0, 18.8), mat='sig_yel', bv=.05)
    container((30, 0, 17.2), 'cont_b')
    sphere(.35, (0, 0, 52.4), 'neon_red', 8, 5)
    sphere(.35, (51.8, 0, 36.2), 'neon_red', 8, 5)


def container(c, mat, L=12.2):
    c = V(c)
    box((2.44, L, 2.59), c, mat=mat, bv=0)
    n = int(L / .9)
    for s in (-1, 1):
        for k in range(n):
            box((.06, .42, 2.3), c + V((s * 1.235, -L / 2 + .5 + k * (L - 1.0) / (n - 1), 0)), mat=mat, bv=0)
    for y in (-L / 2, L / 2):
        for x in (-1.2, 1.2):
            for z in (-1.25, 1.25):
                box((.2, .2, .2), c + V((x, y, z)), mat='satin', bv=0)
    for x in (-.55, -.15, .15, .55):
        rod(c + V((x, -L / 2 - .04, -1.2)), c + V((x, -L / 2 - .04, 1.2)), .025, 'galv', 4, bv=0)


def containers(seed):
    rs = random.Random(seed)
    cols = ['cont_r', 'cont_b', 'cont_g', 'cont_y', 'cont_w']
    for i in range(3):
        for k in range(rs.choice((2, 3, 4))):
            container(((i - 1) * 2.7, rs.uniform(-.2, .2), 1.3 + k * 2.62), rs.choice(cols))


def ferris():
    R = 17
    C = V((0, 0, 21))
    for y in (-1.6, 1.6):
        for r, m in ((R, 'neon_pink'), (R * .88, 'neon_cyan')):
            sweep([C + V((r * cos(t), y, r * sin(t))) for t in [2 * pi * i / 48 for i in range(48)]], .14, m, 6, 0, closed=True)
        for k in range(16):
            a = 2 * pi * k / 16
            rod(C + V((0, y, 0)), C + V((R * cos(a), y, R * sin(a))), .07, 'white' if k % 2 else 'neon_wht', 5, bv=0)
        for s in (-1, 1):
            beam([C + V((0, y * 1.5, 0)), (s * 9, y * 3.2, -.5)], .5, .5, up=(0, 1, 0), mat='white', e=8)
    for k in range(16):
        a = 2 * pi * k / 16
        p = C + V((R * cos(a), 0, R * sin(a)))
        rod(p + V((0, -1.6, 0)), p + V((0, 1.6, 0)), .07, 'white', 5)
        lathe([(-2.0, 0), (-2.0, .8), (-1.8, 1.0), (-1.2, 1.05), (-1.1, .9)], 12, ('cont_r', 'cont_y', 'teal', 'cont_b')[k % 4], p, (0, 0, 1))
        lathe([(-.45, 1.0), (-.1, .5), (0, .1), (0, 0)], 12, ('cont_r', 'cont_y', 'teal', 'cont_b')[k % 4], p, (0, 0, 1))
        lathe([(-1.1, .85), (-.45, .85)], 8, 'glow_win', p, (0, 0, 1))
    lathe([(-2.4, 0), (-2.4, 1.6), (2.4, 1.6), (2.4, 0)], 16, 'neon_yel', C, (0, 1, 0))
    slab(-7, 7, -5, 5, -1, 1.2, 'concrete_dk', .1)


def bollard():
    lathe([(0, .26), (.08, .24), (.6, .20), (.72, .28), (.84, .28), (.92, .16), (.92, 0)], 14, 'satin', (0, 0, 0), (0, 0, 1))


# ======================================================================================== mountain pass
def cabin_w(two=False):
    w, d, h = (4.6, 3.6, 2.7) if not two else (6, 4.4, 5.2)
    n = int(h / .32)
    for k in range(n):
        z = .16 + k * .32
        for y in (-d, d):
            rod((-w - .3, y, z), (w + .3, y, z), .17, 'timber' if k % 3 else 'timber_dk', 7)
        for x in (-w, w):
            rod((x, -d - .3, z + .02), (x, d + .3, z + .02), .17, 'timber' if k % 3 else 'timber_dk', 7)
    slab(-w, w, -d, d, -1, .1, 'rock_gr', .03)
    slab(-w + .05, w - .05, -d + .05, d - .05, 0, h, 'timber_dk', 0)
    rh = d * .95
    for s in (-1, 1):
        P = [(-w - .9, s * (d + .9), h - .85), (w + .9, s * (d + .9), h - .85), (w + .9, 0, h + rh), (-w - .9, 0, h + rh)]
        solid(raw(P, [(0, 1, 2, 3)], 'timber_dk', False), .15, 0)
        N = V((0, s * (rh + .85), d + .9)).normalized() * .24
        sn = raw([V(p) + N for p in P], [(0, 1, 2, 3)], 'snowtop', False)
        solid(sn, .34, 0)
        bevel(sn, .12, 3)
    for x, s in ((-w, -1), (w, 1)):
        raw([(x, -d, h), (x, d, h), (x, 0, h + rh - .1)], [(0, 1, 2)] if s > 0 else [(0, 2, 1)], 'timber', False)
    for x in (-w * .55, w * .55):
        for z in ((.9,) if not two else (.9, 3.4)):
            window(x, -d - .16, z, 1.2, 1.2, '-y', 'glow_win', 'timber_dk')
            window(x, d + .16, z, 1.2, 1.2, '+y', 'glow_win', 'timber_dk')
    window(w + .16, 0, .9 if not two else 3.2, 1.6, 1.3, '+x', 'glow_win', 'timber_dk')
    slab(-.5, .5, -d - .24, -d - .1, .1, 2.2, 'sig_red', .02)
    slab(w * .4, w * .4 + 1.0, .8, 1.8, h, h + rh + 1.2, 'rock_gr', .05)
    slab(w * .4 - .1, w * .4 + 1.1, .7, 1.9, h + rh + 1.2, h + rh + 1.45, 'snowtop', .08)


def lift_pylon():
    lathe([(-.5, .45), (12, .28), (12, 0)], 14, 'galv', (0, 0, 0), (0, 0, 1))
    beam([(-3.2, 0, 12), (3.2, 0, 12)], .34, .3, up=(0, 1, 0), mat='galv', e=8)
    for x in (-3, 3):
        box((.14, 2.2, .3), (x, 0, 12.3), mat='sig_red', bv=.03)
        for k in range(4):
            lathe([(-.06, .22), (.06, .22), (.06, 0)], 12, 'satin', (x, -.8 + k * .53, 12.5), (1, 0, 0))
    for k in range(26):
        rod((-.16, -.42, .6 + k * .42), (.16, -.42, .6 + k * .42), .02, 'galv', 4, bv=0)


def lift_chair():
    """Hangs from the cable at the origin."""
    rod((0, 0, .1), (0, 0, -2.6), .035, 'galv', 6)
    for x in (-.85, .85):
        sweep([(0, 0, -2.4), (x, 0, -2.6), (x, 0, -3.6), (x, -.5, -3.9)], .03, 'galv', 5, 4)
    box((1.8, .5, .07), (0, -.28, -3.9), mat='sig_red', bv=.03)
    box((1.8, .06, .62), (0, .02, -3.5), (-8, 0, 0), 'sig_red', .03)
    rod((-.85, -.6, -3.3), (.85, -.6, -3.3), .03, 'galv', 5)


def snow_pole():
    rod((0, 0, -.2), (0, 0, 2.6), .035, 'sig_org', 7)
    for z in (1.6, 2.2):
        rod((0, 0, z), (0, 0, z + .25), .038, 'ink', 7, bv=0)


def snow_rock(seed, s):
    o = rock(seed, s, 'rock_gr', 3, 16, .05)
    apply(o)
    o.data.materials.append(M('snowtop'))
    for p in o.data.polygons:
        if p.normal.z > .58:
            p.material_index = 1


def inn():
    cabin_w(True)
    slab(-3.4, 3.4, -4.85, -4.6, 2.6, 3.3, 'timber_dk', .03)
    text("WIDOW'S REST", .56, .06, 'glow_win2', face_y(0, -4.90, 2.95), 'CooperHewitt-Heavy', res=2)


# ======================================================================================== title lettering
def logo():
    """HARD SHOULDER, cut from plate with a chewed-up lower edge and a rider's stripe."""
    def word(s, size, x, z, mat, depth, sp=1.0):
        ob = text(s, size, depth, mat, None, 'CooperHewitt-HeavyItalic', 'LEFT', bv=.018, res=4, spacing=sp)
        xf(ob, Matrix.Translation((x, 0, z)) @ RX)
        return ob
    a = word('HARD', 2.30, 0, 1.55, 'paint_c', .34, .93)
    b = word('SHOULDER', 2.30, 0, -.42, 'paint_c', .34, .93)
    for ob in (a, b):
        W = max(v.co.x for v in ob.data.vertices)
        ob['w'] = W
    wA, wB = a['w'], b['w']
    # speed bars fill the space beside HARD, like lane paint
    for k in range(3):
        z = 2.18 - k * .52
        x0 = wA + .34 - (z - 1.55) * -.18
        x1 = wB - .10 + (z - .4) * .18 - k * .0
        plate([(x0 + .05, z - .17), (x1 - .09, z - .17), (x1, z + .17), (x0 + .13, z + .17)], .34 if k != 1 else .26, 0, 'XZ', 'paint_a' if k != 1 else 'sig_yel', .02, m=PLANES['XZ'])
    # backing slab offset behind the letters
    for s, x, z in (('HARD', 0, 1.55), ('SHOULDER', 0, -.42)):
        ob = text(s, 2.30, .18, 'ink', None, 'CooperHewitt-HeavyItalic', 'LEFT', bv=.085, res=3, spacing=.93)
        xf(ob, Matrix.Translation((x + .02, .22, z - .03)) @ RX)


SETS = dict(
    common=dict(lamp_hwy=lamp_hwy, pole_wood=pole_wood, delin=delin, cone=cone, barrel=barrel, chevron=chevron, chevron_l=chevron_l, fan_a=lambda: fan(8), fan_b=lambda: fan(1), fan_c=lambda: fan(2), fan_d=lambda: fan(4), fan_e=lambda: fan(5), fan_f=lambda: fan(7), sign_speed=sign_speed, sign_curve=sign_curve, sign_shoulder=sign_shoulder, arch_finish=lambda: arch_line('FINISH', 'sig_red'), arch_start=lambda: arch_line('START', 'sig_green'),
                bb_burger=bb_burger, bb_tooth=bb_tooth, bb_law=bb_law, crowd_barrier=crowd_barrier),
    coast=dict(pine_a=lambda: pine_umbrella(Q, 3), pine_b=lambda: pine_umbrella(Q, 11), cypress_a=lambda: cypress(Q, 5), cypress_b=lambda: cypress(Q, 8), bush_a=lambda: bush(Q, 2, ['leaf_bush1', 'leaf_bush2', 'leaf_bush3'], .95), bush_b=lambda: bush(Q, 6, ['leaf_olive', 'leaf_sage', 'leaf_bush2'], .7, .18, .9),
               grass_a=lambda: grass(Q, 1, ['leaf_gr1', 'leaf_gr2', 'leaf_gr3']), grass_b=lambda: grass(Q, 4, ['leaf_gr1', 'leaf_gr4', 'leaf_gr2'], .8, 34, .38), flower_a=lambda: grass(Q, 7, ['leaf_gr4', 'leaf_gr2'], .42, 22, .32, ['leaf_fl1', 'leaf_fl2']), flower_b=lambda: grass(Q, 9, ['leaf_gr4', 'leaf_gr2'], .36, 22, .32, ['leaf_fl3', 'leaf_fl4']),
               agave=lambda: agave(Q, 3), rock_a=lambda: rock(1, (1, .85, .7)), rock_b=lambda: rock(2, (.9, 1.1, .85)), rock_c=lambda: rock(5, (1.2, .8, .6)), stack_a=lambda: stack(3, 7), stack_b=lambda: stack(8, 10), house_a=house_a, house_b=house_b, house_c=house_c, lighthouse=lighthouse, boat=boat,
               gantry_coast=lambda: gantry('SALTBACK', 'KILN CANYON')),
    desert=dict(saguaro_a=lambda: saguaro(Q, 2), saguaro_b=lambda: saguaro(Q, 9), joshua=lambda: joshua(Q, 4), shrub_dry=lambda: bush(Q, 12, ['leaf_dry1', 'leaf_dry2', 'leaf_dry3'], .65, .17, .85), sage=lambda: bush(Q, 15, ['leaf_sage', 'leaf_olive', 'leaf_dry1'], .75, .15, .7), grass_dry=lambda: grass(Q, 21, ['leaf_dry1', 'leaf_dry3', 'leaf_dry2'], .5, 26, .28),
                rred_a=lambda: rock(21, (1, .9, .75), 'rock_red', strata=.05), rred_b=lambda: rock(22, (.9, 1.15, .95), 'rock_red2', strata=.06), rred_c=lambda: rock(25, (1.3, .9, .6), 'rock_red', strata=.05), hoodoo_a=lambda: hoodoo(3), hoodoo_b=lambda: hoodoo(7), arch_rock=arch_rock, motel=motel, gas_station=gas_station, water_tower=water_tower, pumpjack=pumpjack, windpump=windpump, wreck=wreck,
                gantry_desert=lambda: gantry('KILN CANYON', 'NOWHERE')),
    city=dict(bld_a=lambda: building(1, 16, 14, 9, 'facade', 'grid', vert_sign('HOTEL', 'neon_red')), bld_b=lambda: building(2, 20, 16, 15, 'facade3', 'band', roof_sign('MERCY', 'neon_cyan')), bld_c=lambda: building(3, 13, 13, 7, 'brick', 'loft', front_sign('NOODLES', 'neon_yel', 'OPEN LATE, JUDGE LESS', 'neon_wht')),
              bld_d=lambda: building(4, 18, 18, 22, 'facade2', 'slot'), bld_e=lambda: building(5, 24, 14, 6, 'brick2', 'loft', front_sign('THE BENT FORK', 'neon_pink', 'BAR  -  BILLIARDS  -  BAIL BONDS', 'neon_cyan', 1.9)), bld_f=lambda: building(6, 15, 20, 12, 'facade', 'grid', vert_sign('PAWN', 'neon_grn', size=1.8)),
              bld_g=lambda: building(7, 22, 22, 28, 'facade3', 'band', roof_sign('OKTANE', 'neon_vio', 4.4)), bld_h=lambda: building(8, 12, 12, 5, 'brick', 'loft', front_sign('24H TYRES', 'neon_cyan', 'NO QUESTIONS', 'neon_yel', 1.35)), neon_a=lambda: neon_blade('SAKE', 'neon_pink', 'neon_cyan'), neon_b=lambda: neon_blade('MOTO', 'neon_cyan', 'neon_yel'), neon_c=lambda: neon_blade('KARAOKE', 'neon_yel', 'neon_pink'),
              lamp_city=lamp_city, tower_a=lambda: tower(1, 24, 20, 90), tower_b=lambda: tower(2, 30, 22, 60), tower_c=lambda: tower(5, 20, 20, 130), tower_d=lambda: tower(9, 36, 24, 44), crane=crane, containers_a=lambda: containers(1), containers_b=lambda: containers(5), ferris=ferris, bollard=bollard, citytree=lambda: bush(Q, 31, ['leaf_city1', 'leaf_city2'], 1.6, .32, 1.2), gantry_city=lambda: gantry('PORT MERCY', 'REGRETS', 'sig_blue')),
    snow=dict(fir_a=lambda: fir(Q, 3), fir_b=lambda: fir(Q, 8), fir_c=lambda: fir(Q, 14, True, 6.5), fir_d=lambda: fir(Q, 21, False), srock_a=lambda: snow_rock(41, (1.1, .9, .7)), srock_b=lambda: snow_rock(44, (.9, 1.2, 1.0)), srock_c=lambda: snow_rock(47, (1.5, 1.1, .8)), cabin=cabin_w, inn=inn, lift_pylon=lift_pylon, lift_chair=lift_chair, snow_pole=snow_pole,
              gantry_snow=lambda: gantry("WIDOW'S PASS", 'HOSPITAL', 'sig_blue')),
    logo=dict(logo=logo),
)
LOWS = {'pine_a', 'pine_b', 'cypress_a', 'cypress_b', 'bush_a', 'bush_b', 'grass_a', 'grass_b', 'flower_a', 'flower_b', 'agave', 'saguaro_a', 'saguaro_b', 'joshua', 'shrub_dry', 'sage', 'grass_dry', 'fir_a', 'fir_b', 'fir_c', 'fir_d', 'citytree'}

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    st = a[0]
    prev = a[1] if len(a) > 1 and a[1] != '-' else None
    only = a[2].split(',') if len(a) > 2 else None
    reset()
    out = []
    for name, fn in SETS[st].items():
        if only and name not in only:
            continue
        for q in ((True, False) if name in LOWS else (True,)):
            Q = q
            random.seed(7)
            before = set(bpy.context.scene.objects)
            fn()
            obs = [o for o in new_objects(before) if o.type == 'MESH']
            ob = join_tree(obs, name + ('' if q else '_lo'), 34)
            big = max(ob.dimensions) if ob.dimensions.length else 5
            bpy.context.view_layer.update()
            big = max(ob.dimensions)
            if not prev:
                bake([ob], max(.25, min(3.0, big * .14)), 14 if len(ob.data.vertices) > 9000 else 20, 1.0, ground=0 if st not in ('logo',) and name not in ('lift_chair', 'boat') else None)
            print('PROP', ob.name, tris([ob]), 'size', [round(x, 1) for x in ob.dimensions])
            out.append(ob)
            ob.location.x = 400 + 100 * len(out)
            bpy.context.view_layer.update()
    for ob in out:
        ob.location.x = 0
    if prev:
        studio()
        hi = [o for o in out if not o.name.endswith('_lo')]
        n = len(hi)
        cols = max(1, int(round(sqrt(n * 1.9))))
        for o in out:
            o.hide_render = True
        i = 0
        for o in hi:
            o.hide_render = False
            c = o.dimensions
            bb = [V(v) for v in o.bound_box]
            mid = sum(bb, V()) / 8
            r = max(c) * .62
            d = r / tan(rad(18))
            shot(f'{prev}/p_{st}_{i:02d}.png', mid + V((.42, -.86, .24)).normalized() * d, mid, 50, (420, 420), 8)
            o.hide_render = True
            i += 1
        print('SHEET', n, cols)
    else:
        export('p_' + st, out)
