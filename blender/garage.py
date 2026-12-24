"""The lock-up: turntable, brick, roller door, tools, stolen signs.  blender -b -P garage.py -- [preview_dir]"""
import sys, os
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, 'lib'), _d]
from props import *
from bikelib import engine_vtwin

for n, c, m, r, e in (('br1', '#6E3B30', 0, .9, 0), ('br2', '#7C463A', 0, .9, 0), ('br3', '#5C322A', 0, .92, 0), ('br4', '#87564A', 0, .9, 0), ('mortar', '#4B4642', 0, .95, 0),
                      ('floor', '#5D5B58', 0, .62, 0), ('floor2', '#545250', 0, .58, 0), ('shut', '#4D5A60', .55, .5, 0), ('shut2', '#435056', .55, .52, 0), ('chest', '#A8241A', .1, .34, 0),
                      ('peg', '#B99B6B', 0, .85, 0), ('tube', '#EAF4FF', 0, .4, 7.), ('warm', '#FFC98A', 0, .4, 7.), ('oilstain', '#2B2A29', 0, .25, 0), ('girder', '#3A3F43', .4, .6, 0), ('tyre', '#17181A', 0, .82, 0),
                      ('drum', '#2C5E7A', .2, .5, 0), ('bench', '#7A5A3A', 0, .75, 0), ('sheet', '#5A6266', .5, .55, 0), ('sheet2', '#4F575B', .5, .58, 0)):
    define(n, c, m, r, e)

W, BACK, FRONT, H = 5.6, 4.6, -5.4, 4.1


def bricks(x0, x1, z0, z1, y, holes=()):
    bw, bh, g = .232, .078, .010
    V_, F_ = {k: [] for k in ('br1', 'br2', 'br3', 'br4')}, {k: [] for k in ('br1', 'br2', 'br3', 'br4')}
    slab(x0, x1, y + .02, y + .10, z0, z1, 'mortar', 0)
    row = 0
    z = z0
    while z < z1 - .02:
        x = x0 - (bw / 2 if row % 2 else 0)
        while x < x1:
            a, b = max(x + g / 2, x0), min(x + bw - g / 2, x1)
            if b - a > .02 and not any(h[0] < (a + b) / 2 < h[1] and h[2] < z + .04 < h[3] for h in holes):
                k = random.choice(('br1', 'br1', 'br2', 'br2', 'br3', 'br4'))
                o = random.uniform(-.006, .006)
                f = y + o
                c0, c1 = z + g / 2, min(z + bh - g / 2, z1)
                s = .006
                vs, n = V_[k], len(V_[k])
                vs += [(a + s, f, c0 + s), (b - s, f, c0 + s), (b - s, f, c1 - s), (a + s, f, c1 - s), (a, y + .03, c0), (b, y + .03, c0), (b, y + .03, c1), (a, y + .03, c1)]
                F_[k] += [(n, n + 1, n + 2, n + 3), (n + 4, n + 5, n + 1, n), (n + 5, n + 6, n + 2, n + 1), (n + 6, n + 7, n + 3, n + 2), (n + 7, n + 4, n, n + 3)]
            x += bw
        z += bh
        row += 1
    for k in V_:
        raw(V_[k], F_[k], k, False)


def shutter(x0, x1, z0, z1, y):
    n = int((z1 - z0) / .105)
    for i in range(n):
        z = z0 + i * .105
        prof = [(0, 0), (.028, .012), (.036, .045), (.028, .080), (0, .092), (0, .105)]
        vs, fs = [], []
        for x in (x0, x1):
            vs += [(x, y - p, z + q) for p, q in prof]
        for k in range(len(prof) - 1):
            fs.append((k, k + 6, k + 7, k + 1))
        raw(vs, fs, 'shut' if i % 7 else 'shut2', True)
    slab(x0 - .10, x0, y - .07, y + .02, z0, z1 + .1, 'girder', .008)
    slab(x1, x1 + .10, y - .07, y + .02, z0, z1 + .1, 'girder', .008)
    slab(x0 - .16, x1 + .16, y - .34, y + .02, z1, z1 + .36, 'girder', .02)
    for x in (x0 + .5, x1 - .5):
        slab(x - .10, x + .10, y - .075, y - .03, z0 + .16, z0 + .20, 'satin', .006)


def spanner(x, y, z, l, mat='chrome'):
    r = l * .12
    lathe([(0, r), (.012, r), (.012, r * .55), (0, r * .55)], 6, mat, (x, y - .012, z), (0, 1, 0))
    plate([(x - r * .42, z - l + r), (x + r * .42, z - l + r), (x + r * .34, z - r * .7), (x - r * .34, z - r * .7)], .010, y - .010, 'XZ', mat, .002, m=PLANES['XZ'])
    plate([(x - r, z - l), (x - r * .35, z - l - r * .6), (x - r * .35, z - l + r * .3), (x + r * .35, z - l + r * .3), (x + r * .35, z - l - r * .6), (x + r, z - l), (x + r * .8, z - l + r * 1.1), (x - r * .8, z - l + r * 1.1)], .012, y - .012, 'XZ', mat, .002, m=PLANES['XZ'])


def tyres(x, y, n, r=.315, w=.17):
    for i in range(n):
        lathe([(-w * .5, r * .66), (-w * .5, r * .93), (-w * .32, r), (w * .32, r), (w * .5, r * .93), (w * .5, r * .66)], 34, 'tyre', (x + random.uniform(-.03, .03), y + random.uniform(-.03, .03), w * .5 + i * (w + .006)), (0, 0, 1))
        if i == n - 1:
            for k in range(26):
                a = 2 * pi * k / 26
                box((.050, .012, .10), (x + cos(a) * r * .985, y + sin(a) * r * .985, w * .5 + i * (w + .006)), (0, 0, a + pi / 2 + .5), 'tyre', 0)


def garage():
    random.seed(11)
    # floor: slabs with gaps, bay paint, an old stain
    for ix in range(-3, 3):
        for iy in range(-3, 3):
            x0, y0 = ix * 1.95, iy * 1.95 - .4
            slab(x0 + .008, x0 + 1.942, y0 + .008, y0 + 1.942, -.12, 0 + random.uniform(-.003, .002), 'floor' if (ix + iy) % 3 else 'floor2', .008)
    slab(-6.2, 6.2, -6.6, 5.6, -.16, -.03, 'oilstain', 0)
    for x in (-2.25, -2.05, 2.05, 2.25):
        slab(x - .045, x + .045, -5.4, 3.6, -.01, .0045, 'sig_yel', 0)
    # turntable
    lathe([(0, 1.62), (.03, 1.62), (.03, 1.50)], 72, 'girder', (0, 0, 0), (0, 0, 1))
    lathe([(0, 1.49), (.052, 1.49), (.060, 1.475), (.060, 0)], 72, 'satin', (0, 0, 0), (0, 0, 1))
    lathe([(.0605, 1.46), (.0625, 1.46), (.0625, 1.36), (.0605, 1.36)], 72, 'paint_a', (0, 0, 0), (0, 0, 1))
    for i in range(-14, 15):
        for j in range(-14, 15):
            x, y = i * .092, j * .092
            if x * x + y * y < 1.27 ** 2:
                a = pi / 4 if (i + j) % 2 else -pi / 4
                box((.052, .013, .004), (x, y, .062), (0, 0, a), 'satin', 0)
    for k in range(16):
        a = 2 * pi * k / 16
        bolt((cos(a) * 1.56, sin(a) * 1.56, .03), (0, 0, 1), .016, .010, 'steel', False)
    # back wall
    dx0, dx1, dz = -1.75, 1.75, 2.33
    bricks(-W, W, 0, H + .28, BACK, [(dx0 - .1, dx1 + .1, 0, dz + .36)])
    shutter(dx0, dx1, 0, dz, BACK - .02)
    # neon over the door
    for s, z, sz, m in (('LAST CHANCE', 3.10, .42, 'neon_red'), ('MOTORS', 2.80, .25, 'neon_wht')):
        text(s, sz, .035, m, face_y(0, BACK - .16, z), 'CooperHewitt-HeavyItalic', res=3, spacing=1.05)
    for x in (-1.2, -.4, .4, 1.2):
        rod((x, BACK, 3.24), (x, BACK - .15, 3.24), .008, 'satin', 6)
    slab(-1.45, 1.45, BACK - .125, BACK - .105, 3.22, 3.26, 'girder', .003)
    # side walls: ribbed sheet on girts
    for sx in (-1, 1):
        x = sx * W
        vs, fs = [], []
        n = 60
        for i in range(n + 1):
            y = FRONT + (BACK - FRONT) * i / n
            o = .045 if (i // 2) % 2 else 0
            vs += [(x - sx * o, y, 0), (x - sx * o, y, H + .29)]
        for i in range(n):
            q = (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
            fs.append(q if sx < 0 else q[::-1])
        ob = raw(vs, fs, 'sheet', False)
        for z in (1.25, 2.6):
            slab(min(x, x - sx * .14), max(x, x - sx * .14), FRONT, BACK, z - .06, z + .06, 'girder', .008)
        for y in (-3.4, 0., 3.4):
            slab(min(x, x - sx * .24), max(x, x - sx * .24), y - .10, y + .10, 0, H, 'girder', .01)
    # roof: trusses, sheet, strip lights
    slab(-W, W, FRONT, BACK, H + .28, H + .34, 'sheet2', 0)
    for y in (-3.4, 0., 3.4):
        slab(-W, W, y - .09, y + .09, H - .02, H + .02, 'girder', .006)
        slab(-W, W, y - .03, y + .03, H + .02, H + .24, 'girder', 0)
        slab(-W, W, y - .09, y + .09, H + .24, H + .28, 'girder', .006)
    for x, y, m in ((-2.3, 1.2, 'tube'), (2.3, 1.2, 'tube'), (-2.3, -2.2, 'tube'), (2.3, -2.2, 'tube')):
        slab(x - .11, x + .11, y - .80, y + .80, 3.34, 3.40, 'white', .012)
        for q in (-.05, .05):
            rod((x + q, y - .74, 3.315), (x + q, y + .74, 3.315), .017, m, 8)
        for q in (-.6, .6):
            rod((x, y + q, 3.40), (x, y + q, H), .006, 'satin', 5)
    # left: bench, pegboard, tools
    slab(-5.35, -2.65, BACK - .78, BACK - .06, .86, .93, 'bench', .012)
    for x in (-5.25, -2.80):
        for y in (BACK - .70, BACK - .14):
            slab(x - .04, x + .04, y - .04, y + .04, 0, .86, 'bench', .006)
    slab(-5.25, -2.75, BACK - .72, BACK - .12, .22, .26, 'bench', .008)
    slab(-5.3, -2.7, BACK - .055, BACK - .02, 1.25, 2.45, 'peg', .006)
    y = BACK - .06
    for i, l in enumerate((.42, .38, .34, .30, .27, .24, .21, .19)):
        spanner(-5.10 + i * .135, y, 2.32, l)
    for i, (h, c) in enumerate((('timber', 'steel'), ('sig_red', 'steel'), ('timber', 'cast_dk'))):
        x = -3.88 + i * .22
        rod((x, y - .02, 1.78), (x, y - .02, 2.20), .013, h, 8)
        box((.15, .045, .05), (x, y - .02, 2.22), mat=c, bv=.008)
    for i in range(6):
        x = -3.22 + i * .085
        rod((x, y - .015, 2.02), (x, y - .015, 2.22), .004, 'chrome', 6)
        rod((x, y - .015, 2.20), (x, y - .015, 2.31), .013, ('sig_yel', 'sig_red', 'sig_blue')[i % 3], 8)
    for i in range(3):
        sweep([(-5.0 + i * .30, y - .02, 1.72), (-4.93 + i * .30, y - .03, 1.44), (-4.86 + i * .30, y - .02, 1.72)], .008, ('rubber', 'sig_red', 'sig_yel')[i], 6, 6)
    # vice, cans, a helmet that lost an argument
    box((.16, .24, .06), (-4.95, BACK - .60, .96), mat='drum', bv=.01)
    box((.13, .07, .13), (-4.95, BACK - .66, 1.04), mat='drum', bv=.012)
    box((.13, .07, .13), (-4.95, BACK - .52, 1.04), mat='drum', bv=.012)
    rod((-4.95, BACK - .86, 1.02), (-4.95, BACK - .50, 1.02), .014, 'chrome', 8)
    rod((-5.05, BACK - .85, 1.02), (-4.85, BACK - .85, 1.02), .007, 'chrome', 6)
    for i, (m, r, h) in enumerate((('sig_red', .05, .19), ('sig_yel', .05, .19), ('white', .042, .16), ('satin', .06, .22))):
        cyl(r, h, (-3.35 + i * .15, BACK - .28, .93 + h / 2), mat=m, segs=16, bv=.006)
        cyl(r * .35, .05, (-3.35 + i * .15, BACK - .28, .93 + h + .02), mat='ink', segs=10, bv=.003)
    # tool chest
    slab(-2.50, -1.98 - .0, BACK - .72, BACK - .14, .12, 1.02, 'chest', .014) if False else None
    for bx in (3.0,):
        slab(bx, bx + 1.05, BACK - .72, BACK - .12, .14, 1.05, 'chest', .016)
        for k in range(6):
            z = .20 + k * .138
            slab(bx + .04, bx + 1.01, BACK - .738, BACK - .715, z, z + .122, 'chest', .006)
            slab(bx + .10, bx + .95, BACK - .758, BACK - .738, z + .090, z + .104, 'chrome', .004)
        slab(bx + .02, bx + 1.03, BACK - .70, BACK - .14, 1.05, 1.07, 'rubber', .004)
        for qx in (bx + .12, bx + .93):
            for qy in (BACK - .62, BACK - .22):
                lathe([(-.02, .062), (.02, .062)], 14, 'rubber', (qx, qy, .062), (1, 0, 0))
    lathe([(0, .10), (.02, .13), (.24, .13), (.26, .05), (.30, .05), (.30, 0)], 18, 'sig_yel', (3.35, BACK - .42, 1.07), (0, 0, 1))
    # tyres, a drum, a stand of forks
    tyres(4.95, 3.55, 4)
    tyres(4.35, 3.25, 2, .30, .15)
    lathe([(0, .29), (.02, .30), (.28, .30), (.30, .315), (.32, .30), (.58, .30), (.60, .315), (.62, .30), (.88, .30), (.90, .29), (.885, .27), (.885, 0)], 32, 'drum', (4.9, 2.35, 0), (0, 0, 1))
    text('OIL', .20, .006, 'white', Matrix.Translation((4.598, 2.35, .45)) @ Matrix.Rotation(-pi / 2, 4, 'Z') @ RX, 'CooperHewitt-Heavy', res=2)
    # an engine on a pallet
    before = set(bpy.context.scene.objects)
    engine_vtwin(0, .36)
    for ob in new_objects(before):
        xf(ob, Matrix.Translation((-4.7, 2.3, .06)) @ Matrix.Rotation(rad(35), 4, 'Z') @ Matrix.Scale(1.15, 4))
    for i in range(5):
        slab(-5.15 + i * .20, -5.0 + i * .20, 1.85, 2.75, .10, .125, 'timber', .003)
    for q in (1.92, 2.30, 2.68):
        slab(-5.15, -4.20, q - .05, q + .05, 0, .10, 'timber', .003)
    # borrowed road signs
    for fn, loc, tilt, sc in ((sign_shoulder, (4.15, BACK - .10, 1.30), -4, .62), (sign_speed, (-2.35, BACK - .10, 1.55), 6, .0)):
        if sc <= 0:
            continue
        before = set(bpy.context.scene.objects)
        fn()
        obs = [o for o in new_objects(before) if o.type == 'MESH']
        zs = [v.co.z for o in obs for v in o.data.vertices]
        for o in obs:
            o['zmax'] = max(v.co.z for v in o.data.vertices)
        top = max(zs)
        for o in obs:
            if min(v.co.z for v in o.data.vertices) < .4:       # leave the posts behind
                bpy.data.objects.remove(o)
                continue
            xf(o, Matrix.Translation(loc) @ Matrix.Rotation(rad(tilt), 4, 'Y') @ Matrix.Scale(sc, 4) @ Matrix.Translation((0, 0, -top + 1.4)))
    # trolley jack
    slab(2.75, 2.95, 1.7, 2.35, .06, .16, 'chest', .02)
    rod((2.85, 2.3, .16), (2.85, 3.0, .85), .014, 'satin', 8)
    for qx in (2.74, 2.96):
        for qy in (1.78, 2.25):
            lathe([(-.018, .055), (.018, .055)], 12, 'cast_dk', (qx, qy, .055), (1, 0, 0))
    # hung-up jacket hooks and a clock that stopped
    lathe([(0, .19), (.04, .19), (.05, .17), (.03, .165), (.03, 0)], 32, 'ink', (-1.98 - .45, BACK - .01, 3.05), (0, -1, 0))
    lathe([(.031, .160), (.032, 0)], 32, 'white', (-2.43, BACK - .01, 3.05), (0, -1, 0))
    for a, l, w in ((rad(20), .10, .012), (rad(-75), .135, .008)):
        rod((-2.43, BACK - .045, 3.05), (-2.43 + sin(a) * l, BACK - .045, 3.05 + cos(a) * l), w * .5, 'ink', 6)
    for k in range(12):
        a = 2 * pi * k / 12
        box((.010, .006, .026), (-2.43 + sin(a) * .138, BACK - .044, 3.05 + cos(a) * .138), (0, a, 0), 'ink', 0)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    reset()
    before = set(bpy.context.scene.objects)
    garage()
    obs = [o for o in new_objects(before) if o.type == 'MESH']
    ob = join(obs, 'garage', 34)
    print('GARAGE', tris([ob]), [round(x, 2) for x in ob.dimensions])
    bake([ob], .9, 12, 1.15, ground=None)
    export('p_garage', [ob])
    if a:
        studio(False)
        shot(a[0] + '/garage.png', V((1.6, -5.0, 1.5)), V((0, 1.2, 1.35)), 26, (1100, 640), 10)
