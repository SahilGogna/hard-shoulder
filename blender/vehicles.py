"""Traffic.  blender -b -P vehicles.py -- <name> [preview_dir|-]"""
import sys, os
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, 'lib'), _d]
from kit import *
import kit
from bikelib import shell, beam, license_plate

for n in range(1, 6):     # wheels carry their axle number in the paint channel so the shader can roll them
    define(f'ax{n}_tyre', '#121213', 0, .90, 0, 10 * n)
    define(f'ax{n}_rim', '#A9ADB2', 1., .34, 0, 10 * n)
    define(f'ax{n}_dark', '#15161A', .3, .55, 0, 10 * n)
    define(f'ax{n}_steel', '#D9D9D4', .2, .42, 0, 10 * n)
define('trim', '#101113', 0, .55)
define('white_g', '#EDEBE5', .05, .32)
define('cargo', '#D8D5CC', .1, .5)
define('wood_bed', '#6E5238', 0, .8)
define('hazard', '#E2A21B', 0, .5)
define('skin', '#B97F5E', 0, .55)
define('seat', '#3A332D', 0, .8)

AX = []


def wheel(x, y, r, w, ax, style='alloy', dual=False):
    s = 1 if x > 0 else -1
    T, R, D, S = (f'ax{ax}_{k}' for k in ('tyre', 'rim', 'dark', 'steel'))
    h = w / 2
    lathe([(-h, r * .60), (-h, r * .88), (-h * .80, r * .975), (-h * .3, r), (h * .3, r), (h * .80, r * .975), (h, r * .88), (h, r * .60)], 30, T, (x, y, r), (1, 0, 0))
    if style == 'alloy':
        lathe([(-h * .9, r * .62), (h * .92, r * .63), (h * .80, r * .56), (h * .1, r * .53), (0, 0)], 26, D, (x, y, r), (s, 0, 0))
        for k in range(5):
            a = 2 * pi * k / 5
            for q in (-.13, .13):
                m = Matrix.Translation((x + s * h * .62, y, r)) @ Matrix.Rotation(a + q, 4, 'X') @ Matrix.Translation((0, 0, r * .33))
                b = box((w * .16, r * .10, r * .52), (0, 0, 0), (0, s * 6, 0), R, .006)
                xf(apply(b), m)
        lathe([(0, r * .16), (h * .22, r * .15), (h * .30, r * .08), (h * .30, 0)], 14, R, (x + s * h * .55, y, r), (s, 0, 0))
        lathe([(h * .84, r * .555), (h * .98, r * .60), (h * .98, r * .635), (h * .84, r * .65)], 26, R, (x, y, r), (s, 0, 0))
    else:
        off = -.55 if dual else .35
        lathe([(-h * .9, r * .61), (h * .95, r * .62), (h * .95, r * .57), (h * off, r * .50), (h * off, r * .22), (h * (off + .5), r * .20), (h * (off + .55), 0)], 24, S, (x, y, r), (s, 0, 0))
        for k in range(8):
            a = 2 * pi * k / 8
            cyl(r * .035, .03, (x + s * h * (off + .06), y + r * .30 * cos(a), r + r * .30 * sin(a)), (1, 0, 0), D, 6, 0)
            cyl(r * .062, .012, (x + s * h * (off + .01), y + r * .405 * cos(a + .39), r + r * .405 * sin(a + .39)), (1, 0, 0), D, 8, 0)
    if dual:
        lathe([(-h, r * .60), (-h, r * .88), (-h * .8, r * .975), (h * .8, r * .975), (h, r * .88), (h, r * .60)], 26, T, (x - s * (w + .03), y, r), (1, 0, 0))


def axle(n, y, r, w, track, style='alloy', dual=False):
    AX.append((n, y, r))
    for s in (-1, 1):
        wheel(s * track / 2, y, r, w, n, style, dual)
    rod((-track / 2, y, r), (track / 2, y, r), .05, 'cast_dk', 8)


def arches(body, ys, r, track, w, mat='plastic', lip=True):
    for y in ys:
        for s in (-1, 1):
            c = cyl(r * 1.17, w + .30, (s * (track / 2 + .10), y, r * 1.02), (1, 0, 0), mat, 26, 0)
            cut(body, c)
    return body


def P(surf, outline, face, mat, off=.004, cell=.05, both=True):
    """Shape laid onto the body.  face: 'F' front, 'R' rear, 'S' sides."""
    out = []
    for s in ((-1, 1) if both else (1,)):
        o = [(p[0] * (s if face in 'FRT' else 1), p[1]) for p in outline]
        if face == 'S':
            out.append(wrap_poly(surf, o, (-s, 0, 0), mat, cell, off, 'YZ', 3.0))
        elif face == 'T':
            out.append(wrap_poly(surf, o, (0, 0, -1), mat, cell, off, 'XY', 5.0))
        else:
            out.append(wrap_poly(surf, o, (0, -1 if face == 'F' else 1, 0), mat, cell, off, 'XZ', 14.0))
    return out


def rr(x0, x1, z0, z1, r=.03, n=3):
    return round_poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], r, n)


def lines(surf, pts, r=.0045, mat='trim', side=True):
    for s in (-1, 1):
        if side:
            surf_beam(surf, [(s * 3, y, z) for y, z in pts], (-s, 0, 0), r, mat, off=-.002, n=3, segs=4)


def ring(y, zt, wt, dr, wb, zb, wm, zc, zs):
    f = lambda t: zc + (zs - zc) * t
    return (y, [(0, zt), (wt * .62, zt - dr * .22), (wt, zt - dr), (wb, zb), (wm, zc), (wm * 1.004, f(.35)), (wm * .985, f(.75)), (wm * .93, zs), (wm * .5, zs - .02), (0, zs - .02)])


def cabin(st, ws, ro, rw, bp=(), quarter=None):
    """ws: windscreen interval, ro: (first, last) roof intervals, rw: rear screen interval, bp: pillar intervals."""
    def mats(i, k):
        if i == ws and k in (0, 1, 2):
            return 'glass'
        if i == rw and k in (0, 1):
            return 'glass'
        if ro[0] <= i <= ro[1] and k == 2:
            return 'gloss' if i in bp else 'glass'
        if k >= 7:
            return 'plastic'
        return 'paint_a'
    ob = shell([ring(*s) for s in st], 'paint_a', 2, crease=((2, .55), (3, .75), (4, .55), (7, .5)), mats=mats)
    apply(ob)
    return ob


def mirrors_(y, z, x, mat='paint_a'):
    for s in (-1, 1):
        o = sphere(.10, (0, 0, 0), mat, 14, 8, (1.0, .62, .66))
        xf(o, TR((s * (x + .09), y, z), (0, 0, s * 8)))
        rod((s * (x - .06), y - .01, z - .05), (s * (x + .05), y, z - .02), .018, 'trim', 6)
        box((.13, .008, .085), (s * (x + .09), y - .063, z), (0, 0, s * 8), 'chrome', .01)


def handles(surf, ys, z):
    for y in ys:
        for s in (-1, 1):
            p = surf.hit((s * 3, y, z), (-s, 0, 0), .012)
            if p:
                box((.018, .16, .026), p, (0, 0, 0), 'chrome', .006)


def under(L, W, y=0, z=.22):
    box((W * .8, L * .86, .14), (0, y, z), mat='plastic', bv=.02)


def exhaust(x, y, z=.24, r=.030):
    lathe([(0, r * .75), (-.03, r * .8), (0, r), (.14, r), (.14, 0)], 12, 'chrome', (x, y, z), (0, 1, 0))


def wipers(p0, p1, tilt):
    for x in (-.30, .28):
        rod((x, p0[0], p0[1]), (x + .34, p1[0], p1[1]), .006, 'trim', 4)


def front_kit(surf, lamps, grille, L, plate_z=.40, bars=5, chrome=True):
    P(surf, lamps, 'F', 'trim', .003)
    c = V((sum(p[0] for p in lamps) / len(lamps), sum(p[1] for p in lamps) / len(lamps)))
    P(surf, [tuple(c + (V(p[:2]) - c) * .80) for p in lamps], 'F', 'lamp_white', .010)
    x, z0, z1 = grille
    P(surf, rr(-x, x, z0, z1, .03), 'F', 'trim', .004, both=False)
    for k in range(bars):
        z = z0 + (z1 - z0) * (k + 1) / (bars + 1)
        q = [surf.hit((t * x * .94, 9, z), (0, -1, 0), .012) for t in (-1, -.5, 0, .5, 1)]
        if all(q):
            sweep(q, .007, 'chrome' if chrome else 'satin', 5, 0)


def tail_kit(surf, lamps, plate=(-2.4, .62), label='MRC 118'):
    P(surf, lamps, 'R', 'trim', .003)
    c = V((sum(p[0] for p in lamps) / len(lamps), sum(p[1] for p in lamps) / len(lamps)))
    P(surf, [tuple(c + (V(p[:2]) - c) * .84) for p in lamps], 'R', 'lamp_red', .010)
    p = surf.hit((0, -9, plate[1]), (0, 1, 0), .012)
    y = p.y if p else plate[0]
    box((.34, .012, .17), (0, y, plate[1]), mat='plate', bv=.004)
    text(label, .115, .004, 'ink', Matrix.Translation((0, y - .009, plate[1])) @ Matrix.Rotation(pi / 2, 4, 'X'), 'CooperHewitt-Bold', res=1)


# ------------------------------------------------------------------------------------------------ cars
def sedan(police=False):
    st = [(2.36, .60, .46, .05, .58, .53, .62, .49, .32), (2.30, .69, .62, .05, .74, .63, .80, .55, .21), (2.05, .765, .70, .05, .82, .71, .88, .62, .19), (1.45, .855, .72, .045, .84, .79, .91, .70, .19),
          (.98, .925, .72, .04, .85, .87, .915, .74, .19), (.90, .95, .71, .04, .85, .89, .915, .745, .19), (.16, 1.39, .555, .045, .85, .925, .915, .75, .19), (-.12, 1.435, .575, .045, .85, .93, .915, .755, .19),
          (-.24, 1.437, .576, .045, .85, .932, .915, .755, .19), (-.95, 1.405, .565, .05, .85, .945, .915, .76, .19), (-1.55, 1.055, .62, .04, .845, .965, .912, .77, .19), (-1.63, 1.04, .63, .04, .84, .965, .91, .77, .19),
          (-2.12, 1.00, .64, .05, .82, .93, .885, .76, .21), (-2.32, .93, .60, .06, .76, .85, .84, .72, .25), (-2.39, .80, .50, .05, .64, .71, .70, .66, .36)]
    b = cabin(st, 5, (6, 8), 9, bp=(7,))
    arches(b, (1.42, -1.42), .335, 1.56, .22)
    s = Surf([b])
    front_kit(s, [(.50, .56), (.78, .60), (.80, .70), (.52, .67)], (.42, .46, .64), 2.36)
    P(s, rr(-.62, .62, .27, .37, .03), 'F', 'trim', .004, both=False)
    tail_kit(s, [(.46, .72), (.80, .74), (.78, .88), (.46, .87)], label='HLT 402' if not police else 'CRP 07')
    P(s, rr(-.60, .60, .32, .44, .03), 'R', 'trim', .004, both=False)
    lines(s, [(.86, .88), (.90, .60), (.80, .28)])
    lines(s, [(-.18, .92), (-.18, .30)])
    lines(s, [(-1.0, .93), (-1.06, .70), (-1.02, .62)])
    lines(s, [(.80, .275), (-.95, .275)])
    lines(s, [(2.0, .55), (1.0, .60), (-1.0, .62), (-2.0, .60)], .008, 'trim')
    handles(s, (-.02, -.86), .80)
    mirrors_(.74, .96, .87, 'paint_a')
    axle(1, 1.42, .335, .22, 1.56)
    axle(2, -1.42, .335, .22, 1.56)
    under(4.4, 1.6)
    exhaust(-.52, -2.42)
    wipers((.97, .955), (.80, 1.04), 0)
    if police:
        box((1.12, .30, .035), (0, -.30, 1.462), mat='satin', bv=.012)
        for x, m in ((-.36, 'lamp_red'), (.36, 'lamp_blue'), (0, 'lamp_white')):
            box((.40 if x else .16, .24, .10), (x, -.30, 1.525), mat=m, bv=.03, segs=2)
        P(s, [(.84, .30), (-1.0, .30), (-1.0, .885), (.84, .855)], 'S', 'paint_b', .0035)
        for sd in (-1, 1):
            wrap_text(s, 'PATROL', .25, (-.08, .60), sd, 'paint_c', off=.007, font='CooperHewitt-Heavy')
        beam([(-.62, 2.44, .42), (0, 2.50, .42), (.62, 2.44, .42)], .06, .05, up=(0, 0, 1), mat='satin')
        for x in (-.30, .30):
            beam([(x, 2.43, .28), (x, 2.49, .44), (x, 2.42, .74)], .05, .04, up=(1, 0, 0), mat='satin')
        beam([(-.34, 2.42, .74), (.34, 2.42, .74)], .045, .045, up=(0, 0, 1), mat='satin')
        rod((.45, -1.8, 1.0), (.45, -1.95, 1.75), .006, 'trim', 5)


def hatch():
    st = [(1.94, .60, .44, .05, .56, .53, .60, .49, .32), (1.89, .72, .58, .05, .70, .65, .76, .57, .21), (1.66, .81, .66, .05, .78, .74, .84, .66, .19), (1.12, .92, .69, .045, .80, .85, .87, .74, .19),
          (.86, .97, .69, .04, .81, .90, .87, .77, .19), (.80, .99, .68, .04, .81, .915, .87, .775, .19), (.14, 1.42, .55, .045, .81, .945, .87, .78, .19), (-.20, 1.475, .575, .045, .81, .95, .87, .785, .19),
          (-.32, 1.478, .576, .045, .81, .952, .87, .785, .19), (-1.30, 1.42, .555, .06, .81, .985, .87, .80, .19), (-1.72, 1.06, .58, .05, .77, .985, .84, .80, .21), (-1.80, 1.0, .58, .05, .75, .95, .82, .78, .22), (-1.90, .80, .50, .05, .66, .72, .72, .66, .34)]
    b = cabin(st, 5, (6, 8), 9, bp=(7,))
    arches(b, (1.20, -1.18), .315, 1.48, .20)
    s = Surf([b])
    front_kit(s, circle2(.56, .66, .115, 16), (.36, .42, .56), 1.94, bars=3)
    P(s, rr(-.50, .50, .27, .36, .03), 'F', 'trim', .004, both=False)
    tail_kit(s, [(.56, .70), (.72, .72), (.72, .98), (.60, .98)], label='TTY 061')
    lines(s, [(.78, .90), (.82, .62), (.72, .28)])
    lines(s, [(-.26, .94), (-.30, .30)])
    lines(s, [(.72, .275), (-.80, .275)])
    handles(s, (-.12,), .82)
    mirrors_(.66, .99, .83)
    for sd in (-1, 1):
        rod((sd * .53, .10, 1.45), (sd * .53, -1.15, 1.47), .014, 'satin', 6)
    for y in (-.15, -.95):
        rod((-.55, y, 1.50), (.55, y, 1.50), .015, 'satin', 6)
    axle(1, 1.20, .315, .20, 1.48)
    axle(2, -1.18, .315, .20, 1.48)
    under(3.6, 1.5)
    exhaust(.46, -1.93, r=.026)


def muscle():
    st = [(2.38, .62, .60, .04, .70, .56, .74, .50, .32), (2.33, .70, .72, .04, .80, .64, .86, .56, .20), (2.05, .76, .74, .04, .84, .70, .92, .62, .18), (1.20, .845, .74, .04, .86, .78, .945, .68, .18),
          (.50, .90, .74, .04, .87, .84, .95, .72, .18), (.42, .92, .73, .04, .87, .855, .95, .725, .18), (-.28, 1.26, .53, .045, .86, .885, .95, .735, .18), (-.52, 1.295, .54, .045, .86, .89, .95, .74, .18),
          (-.92, 1.28, .535, .05, .86, .90, .955, .75, .18), (-1.72, .985, .62, .045, .85, .94, .955, .77, .18), (-1.80, .975, .63, .045, .85, .935, .95, .77, .18), (-2.18, .96, .66, .05, .82, .90, .91, .75, .20), (-2.33, .86, .62, .05, .74, .78, .84, .70, .27), (-2.38, .74, .56, .05, .66, .66, .72, .60, .36)]
    b = cabin(st, 5, (6, 7), 8)
    arches(b, (1.46, -1.32), .345, 1.60, .27)
    s = Surf([b])
    P(s, rr(-.78, .78, .50, .68, .03), 'F', 'trim', .003, both=False)
    P(s, circle2(.60, .59, .075, 14), 'F', 'lamp_white', .012)
    for k in range(5):
        q = [s.hit((t * .46, 9, .535 + k * .026), (0, -1, 0), .014) for t in (-1, -.5, 0, .5, 1)]
        if all(q):
            sweep(q, .006, 'satin', 5, 0)
    tail_kit(s, [(.20, .72), (.80, .73), (.78, .83), (.20, .82)], plate=(-2.4, .48), label='V8 4EVA')
    for x in (-.24, .24):
        P(s, [(x - .11, 2.30), (x + .11, 2.30), (x + .11, .52), (x - .11, .52)], 'T', 'paint_c', .003, .07, both=False)
        P(s, [(x - .11, -.30), (x + .11, -.30), (x + .11, -.92), (x - .11, -.92)], 'T', 'paint_c', .003, .07, both=False)
        P(s, [(x - .11, -1.82), (x + .11, -1.82), (x + .11, -2.24), (x - .11, -2.24)], 'T', 'paint_c', .003, .07, both=False)
    box((.42, .50, .09), (0, 1.15, .885), (-4, 0, 0), 'paint_a', .03, 2)
    box((.34, .02, .05), (0, 1.41, .885), mat='trim', bv=0)
    lines(s, [(.40, .85), (.44, .60), (.36, .26)])
    lines(s, [(-.86, .90), (-.94, .66), (-.86, .26)])
    handles(s, (-.70,), .78)
    mirrors_(.32, .93, .87)
    beam([(-.80, -2.16, 1.04), (0, -2.20, 1.055), (.80, -2.16, 1.04)], .16, .022, up=(0, 0, 1), mat='paint_a')
    for x in (-.62, .62):
        box((.03, .12, .10), (x, -2.14, .99), mat='paint_a', bv=.008)
    axle(1, 1.46, .345, .25, 1.60)
    axle(2, -1.32, .345, .30, 1.60)
    under(4.4, 1.6, 0, .21)
    for x in (-.55, -.45, .45, .55):
        exhaust(x, -2.40)


def pickup():
    st = [(2.68, .72, .66, .05, .76, .64, .80, .56, .42), (2.62, .92, .80, .05, .88, .85, .92, .70, .34), (2.35, 1.02, .84, .05, .92, .94, .97, .80, .32), (1.55, 1.10, .84, .045, .93, 1.02, .985, .86, .32),
          (1.18, 1.13, .84, .04, .93, 1.05, .985, .88, .32), (1.12, 1.15, .83, .04, .93, 1.065, .985, .885, .32), (.58, 1.70, .64, .05, .93, 1.10, .985, .89, .32), (.30, 1.745, .66, .05, .93, 1.105, .985, .895, .32),
          (-.10, 1.75, .66, .05, .93, 1.11, .985, .895, .32), (-.22, 1.73, .655, .05, .93, 1.11, .985, .895, .32), (-.36, 1.14, .80, .03, .93, 1.11, .985, .895, .32), (-.40, 1.12, .80, .03, .92, 1.10, .98, .89, .32)]

    def mats(i, k):
        if i == 5 and k in (0, 1, 2):
            return 'glass'
        if i in (6, 7) and k == 2:
            return 'glass'
        if i == 9 and k in (0, 1):
            return 'glass'
        return 'plastic' if k >= 7 else 'paint_a'
    b = apply(shell([ring(*q) for q in st], 'paint_a', 2, crease=((2, .6), (3, .75), (4, .5), (7, .5)), mats=mats))
    bed = box((1.97, 2.30, .80), (0, -1.58, .72), mat='paint_a', bv=.05, segs=2)
    cut(bed, box((1.62, 2.12, .60), (0, -1.58, .96), mat='wood_bed', bv=0))
    for ob, ys in ((b, (1.82,)), (bed, (-1.62,))):
        arches(ob, ys, .40, 1.66, .27)
    s = Surf([b, bed])
    front_kit(s, rr(.58, .84, .74, .90, .03), (.52, .66, .90), 2.68, bars=4)
    beam([(-.98, 2.66, .52), (0, 2.76, .52), (.98, 2.66, .52)], .20, .09, up=(0, 0, 1), mat='chrome', e=5)
    beam([(-.98, -2.78, .50), (.98, -2.78, .50)], .18, .09, up=(0, 0, 1), mat='chrome', e=5)
    tail_kit(s, rr(.86, .965, .66, .98, .02), plate=(-2.75, .52), label='DUG 3EP')
    text('GRAFT', .26, .012, 'paint_c', Matrix.Translation((0, -2.742, .84)) @ Matrix.Rotation(pi / 2, 4, 'X'), 'CooperHewitt-Heavy', res=2)
    lines(s, [(1.06, 1.05), (1.10, .70), (1.02, .40)])
    lines(s, [(-.12, 1.09), (-.14, .40)])
    lines(s, [(1.02, .38), (-.14, .38)])
    lines(s, [(-.44, 1.10), (-.44, .36)], .010)
    handles(s, (.02,), .96)
    mirrors_(.98, 1.16, .95, 'trim')
    # load: crates, tyres and a toolbox
    box((1.5, .40, .32), (0, -.66, 1.06), mat='satin', bv=.02)
    box((.62, .62, .50), (-.42, -1.40, .92), (0, 0, 12), 'wood_bed', .008)
    for k in range(3):
        lathe([(-.10, .22), (-.10, .33), (-.06, .37), (.06, .37), (.10, .33), (.10, .22)], 18, 'rubber', (.40, -1.62, .78 + k * .205), (0, 0, 1))
    for sd in (-1, 1):
        rod((sd * .86, -.55, 1.12), (sd * .74, -.52, 1.86), .03, 'satin', 8)
        for x in (.18, .5):
            lathe([(0, .07), (.03, .085), (.06, .075), (.065, 0)], 12, 'lamp_amber', (sd * x, -.47, 1.88), (0, 1, 0))
    rod((-.74, -.52, 1.86), (.74, -.52, 1.86), .03, 'satin', 8)
    axle(1, 1.82, .40, .27, 1.66)
    axle(2, -1.62, .40, .27, 1.66)
    under(5.0, 1.5, 0, .38)
    exhaust(.70, -2.70, .36)


# ------------------------------------------------------------------------------------------------ boxy things
def hull(outline, w, mat='paint_a', bv=.06, res=3, at=0.):
    return plate(outline, w, at, 'YZ', mat, bv, res=res)


def pane(y0, y1, z0, z1, x, r=.06, mat='glass', frame=.025):
    for s in (-1, 1):
        plate(rr(y0 - frame, y1 + frame, z0 - frame, z1 + frame, r), .012, s * (x + .001), 'YZ', 'trim', .003)
        plate(rr(y0, y1, z0, z1, r * .8), .012, s * (x + .007), 'YZ', mat, .003)


def screen(outline, y, tilt=0, mat='glass', depth=.014, frame=.03):
    """Upright panel on the front (y>0) or rear face."""
    c = V((sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)))
    big = [c + (V(p) - c) * (1 + frame / max((V(p) - c).length, .01)) for p in outline]
    m = Matrix.Translation((0, y, c.y)) @ Matrix.Rotation(rad(tilt), 4, 'X') @ Matrix.Translation((0, 0, -c.y)) @ PLANES['XZ']
    plate(big, depth, 0, 'XZ', 'trim', .003, m=m)
    plate(outline, depth, 0, 'XZ', mat, .003, m=Matrix.Translation((0, .006 * (1 if y > 0 else -1), 0)) @ m)


def lampbox(x, y, z, w, h, mat, d=1):
    for s in (-1, 1):
        box((w + .03, .05, h + .03), (s * x, y, z), mat='trim', bv=.012)
        box((w, .05, h), (s * x, y + .012 * d, z), mat=mat, bv=.014)


def markers(y, z, xs, mat='lamp_amber', d=1):
    for x in xs:
        box((.09, .03, .035), (x, y, z), mat=mat, bv=.01)


def van():
    o = round_poly([(2.42, .34), (2.50, .60), (2.44, .98), (1.90, 1.22), (1.22, 1.98, .20), (.9, 2.16, .3), (-2.52, 2.16, .10), (-2.60, 1.9, .1), (-2.60, .36)], .06, 4)
    b = hull(o, 1.92, 'paint_a', .09, 3)
    arches(apply(b), (1.62, -1.55), .345, 1.66, .24)
    s = Surf([b])
    P(s, [(-.80, 1.27), (.80, 1.27), (.72, 1.90), (-.72, 1.90)], 'F', 'glass', .010, .08, both=False)
    P(s, [(1.62, 1.22), (.72, 1.22), (.72, 1.82), (1.22, 1.82)], 'S', 'glass', .008, .08)
    P(s, rr(.60, .86, .80, .98, .04), 'F', 'lamp_white', .012)
    P(s, rr(-.46, .46, .74, .94, .03), 'F', 'trim', .006, both=False)
    P(s, rr(-.92, .92, .38, .60, .04), 'F', 'trim', .010, both=False)
    P(s, rr(.80, .90, .80, 1.40, .02), 'R', 'lamp_red', .010)
    P(s, rr(.08, .76, 1.30, 1.86, .06), 'R', 'glass', .010)
    P(s, [(-2.58, .78), (2.40, .78), (2.40, .90), (-2.58, .90)], 'S', 'paint_c', .005, .10)
    for sd in (-1, 1):
        wrap_text(s, 'PRONTO', .52, (-1.02, 1.46), sd, 'paint_c', off=.006, font='CooperHewitt-HeavyItalic', cell=.10)
        wrap_text(s, 'PARCELS, MOSTLY', .150, (-1.02, 1.12), sd, 'paint_c', off=.006, font='CooperHewitt-Bold', cell=.10)
    lines(s, [(1.70, 1.16), (1.72, .42)])
    lines(s, [(.62, 1.90), (.62, .42)])
    lines(s, [(-.62, 1.98), (-.62, .42)])
    lines(s, [(-2.4, 1.98), (.6, 1.98)], .007)
    handles(s, (.76, .46), 1.02)
    mirrors_(1.62, 1.36, .98, 'trim')
    box((.34, .012, .17), (.0, -2.622, .62), mat='plate', bv=.004)
    axle(1, 1.62, .345, .23, 1.66, 'steel')
    axle(2, -1.55, .345, .23, 1.66, 'steel')
    under(4.8, 1.6, 0, .30)


def cab(y0, w=2.10, h=2.35, floor=.55):
    """Short cab for a box truck; front face at y0."""
    o = round_poly([(y0, floor), (y0 + .02, 1.25), (y0 - .28, h - .12, .12), (y0 - .55, h, .12), (y0 - 1.55, h, .08), (y0 - 1.60, floor)], .08, 4)
    b = hull(o, w, 'paint_a', .08, 3)
    s = Surf([b])
    P(s, [(-w * .43, 1.38), (w * .43, 1.38), (w * .39, h - .22), (-w * .39, h - .22)], 'F', 'glass', .010, .08, both=False)
    P(s, [(y0 - .22, 1.36), (y0 - 1.25, 1.36), (y0 - 1.25, h - .22), (y0 - .46, h - .22)], 'S', 'glass', .008, .08)
    P(s, rr(-.62, .62, .82, 1.14, .04), 'F', 'trim', .006, both=False)
    for k in range(4):
        rod((-.58, y0 + .035, .88 + k * .065), (.58, y0 + .035, .88 + k * .065), .012, 'satin', 6)
    P(s, rr(.72, .96, .86, 1.08, .04), 'F', 'lamp_white', .014)
    box((w + .04, .18, .26), (0, y0 + .05, .60), mat='plastic', bv=.04, segs=2)
    lines(s, [(y0 - .18, 1.30), (y0 - .16, .62)])
    lines(s, [(y0 - 1.34, h - .15), (y0 - 1.34, .62)])
    for sd in (-1, 1):
        box((.06, .16, .40), (sd * (w / 2 + .24), y0 - .10, 1.68), (0, 0, sd * 6), 'trim', .02, 2)
        box((.05, .012, .34), (sd * (w / 2 + .24), y0 - .185, 1.68), (0, 0, sd * 6), 'chrome', .005)
        rod((sd * (w / 2 - .02), y0 - .22, 1.92), (sd * (w / 2 + .24), y0 - .10, 1.92), .014, 'trim', 6)
        rod((sd * (w / 2 - .02), y0 - .22, 1.44), (sd * (w / 2 + .24), y0 - .10, 1.46), .014, 'trim', 6)
        for k in range(2):
            box((.10, .40, .035), (sd * (w / 2 - .02), y0 - .75, .44 + k * .0), mat='satin', bv=.006)
    markers(y0 - .42, h + .012, (-.6, -.3, 0, .3, .6))
    return b


def boxtruck():
    c = cab(3.70)
    arches(apply(c), (2.86,), .43, 1.80, .30)
    b = box((2.36, 5.10, 2.36), (0, -1.05, 2.12), mat='cargo', bv=.03, segs=1)
    for sd in (-1, 1):
        for k in range(13):
            box((.02, .035, 2.24), (sd * 1.19, 1.28 - k * .39, 2.12), mat='cargo', bv=.006)
        x = sd * 1.206
        m = Matrix.Translation((x, -1.05, 2.42)) @ (Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) if sd > 0 else Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        text('BIG LOU', .92, .02, 'paint_a', m, 'CooperHewitt-HeavyItalic', res=2)
        text('REMOVALS & REGRETS', .30, .02, 'ink', Matrix.Translation((0, 0, -.72)) @ m, 'CooperHewitt-Bold', res=1)
        box((.05, 5.1, .10), (sd * 1.17, -1.05, .92), mat='satin', bv=.01)
        for y in (1.2, -1.0, -3.4):
            box((.02, .12, .05), (sd * 1.20, y, .92), mat='lamp_amber', bv=.006)
    for k in range(9):
        box((2.16, .03, .22), (0, -3.61, 1.12 + k * .245), mat='white_g', bv=.02)
    box((2.36, .05, .14), (0, -3.61, 3.24), mat='satin', bv=.01)
    lampbox(.94, -3.63, .84, .26, .14, 'lamp_red', -1)
    markers(-3.64, 3.24, (-.9, -.3, 0, .3, .9), 'lamp_red')
    beam([(-1.15, -3.72, .58), (1.15, -3.72, .58)], .14, .06, up=(0, 0, 1), mat='satin', e=6)
    box((.34, .012, .17), (0, -3.66, .74), mat='plate', bv=.004)
    for sd in (-1, 1):
        beam([(sd * .42, 3.4, .72), (sd * .42, -3.6, .72)], .10, .20, up=(1, 0, 0), mat='cast_dk', e=8)
        box((.50, .80, .42), (sd * .88, .72, .66), mat='satin', bv=.05, segs=2)
        plate(rr(-.24, .24, .20, .72, .02), .015, 0, 'XZ', 'rubber', .002, m=Matrix.Translation((sd * .92, -3.08, 0)) @ PLANES['XZ'])
    axle(1, 2.86, .43, .28, 1.80, 'steel')
    axle(2, -2.30, .43, .26, 1.96, 'steel', True)


def bus():
    o = round_poly([(5.60, .42), (5.72, .9, .1), (5.66, 1.45), (5.30, 3.02, .25), (4.9, 3.16, .3), (-5.50, 3.16, .22), (-5.66, 2.7, .1), (-5.70, .42)], .08, 4)
    b = hull(o, 2.50, 'paint_a', .11, 3)
    arches(apply(b), (3.55, -3.05), .50, 2.12, .32)
    s = Surf([b])
    P(s, [(-1.10, 1.32), (1.10, 1.32), (1.08, 2.62), (-1.08, 2.62)], 'F', 'glass', .012, .12, both=False)
    P(s, rr(-.86, .86, 2.70, 2.94, .03), 'F', 'trim', .010, both=False)
    text('NOT IN SERVICE', .20, .01, 'lamp_amber', Matrix.Translation((0, 5.42, 2.82)) @ Matrix.Rotation(rad(-12), 4, 'X') @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X'), 'CooperHewitt-Bold', res=1)
    P(s, [(-5.45, 1.52), (4.72, 1.52), (4.72, 2.54), (-5.45, 2.54)], 'S', 'glass', .008, .20)
    for k in range(9):
        for sd in (-1, 1):
            box((.03, .07, 1.06), (sd * 1.256, 4.02 - k * 1.14, 2.03), mat='trim', bv=.01)
    P(s, [(-5.6, .92), (5.5, .92), (5.5, 1.06), (-5.6, 1.06)], 'S', 'paint_c', .006, .25)
    P(s, [(-5.6, .74), (5.5, .74), (5.5, .84), (-5.6, .84)], 'S', 'paint_b', .006, .25)
    for sd in (-1, 1):
        wrap_text(s, 'CALDER REACH LINES', .30, (-.4, 1.28), sd, 'paint_c', off=.008, font='CooperHewitt-HeavyItalic', cell=.2)
    P(s, rr(.72, 1.08, .78, .98, .05), 'F', 'lamp_white', .012)
    P(s, rr(-1.16, 1.16, .44, .66, .04), 'F', 'trim', .010, both=False)
    P(s, rr(.90, 1.10, .85, 1.45, .03), 'R', 'lamp_red', .012)
    P(s, rr(-.95, .95, 1.75, 2.55, .08), 'R', 'glass', .010, .12, both=False)
    P(s, rr(-.80, .80, .66, 1.30, .04), 'R', 'trim', .008, both=False)
    for k in range(6):
        rod((-.76, -5.72, .74 + k * .09), (.76, -5.72, .74 + k * .09), .014, 'satin', 5)
    for y in (3.2, -.6, -3.8):
        box((1.5, 1.2, .16), (0, y, 3.22), mat='paint_a', bv=.06, segs=2)
    for sd in (-1, 1):
        rod((sd * 1.15, 5.45, 2.9), (sd * 1.46, 5.80, 2.55), .022, 'trim', 6)
        box((.16, .10, .42), (sd * 1.46, 5.80, 2.30), mat='trim', bv=.03, segs=2)
    axle(1, 3.55, .50, .30, 2.12, 'steel')
    axle(2, -3.05, .50, .28, 2.06, 'steel', True)
    under(10.6, 2.2, 0, .46)


def semi():
    # tractor
    o = round_poly([(8.05, .72), (8.08, 1.55, .10), (7.86, 1.78, .10), (6.55, 1.98), (6.35, 2.05), (5.98, 2.92, .10), (5.70, 3.06, .15), (3.75, 3.30, .15), (3.55, 3.2, .1), (3.55, .72)], .08, 4)
    b = hull(o, 2.10, 'paint_a', .10, 3)
    arches(apply(b), (7.05,), .52, 2.10, .34)
    s = Surf([b])
    P(s, [(-.88, 2.12), (.88, 2.12), (.82, 2.82), (-.82, 2.82)], 'F', 'glass', .012, .10, both=False)
    P(s, [(6.18, 2.10), (5.20, 2.10), (5.20, 2.80), (5.92, 2.80)], 'S', 'glass', .008, .10)
    P(s, rr(3.9, 4.6, 2.15, 2.60, .06), 'S', 'glass', .008, .10)
    P(s, rr(-.56, .56, .92, 1.66, .05), 'F', 'chrome', .008, .10, both=False)
    for k in range(9):
        rod((-.50 + k * .125, 8.12, .98), (-.50 + k * .125, 8.10, 1.60), .016, 'satin', 6)
    lampbox(.80, 8.08, 1.20, .24, .22, 'lamp_white', 1)
    beam([(-1.18, 8.02, .66), (0, 8.24, .66), (1.18, 8.02, .66)], .34, .10, up=(0, 0, 1), mat='chrome', e=6)
    markers(5.86, 3.05, (-.7, -.35, 0, .35, .7))
    P(s, [(7.7, 1.30), (3.7, 1.42), (3.7, 1.62), (7.6, 1.50)], 'S', 'paint_c', .006, .16)
    lines(s, [(6.40, 2.0), (6.36, .84)])
    lines(s, [(5.08, 2.95), (5.08, .84)])
    for sd in (-1, 1):
        lathe([(0, .085), (2.2, .085), (2.2, .10), (3.1, .10), (3.12, .075), (3.05, .07), (3.0, 0)], 14, 'chrome', (sd * 1.20, 3.72, .9), (0, .02, 1))
        lathe([(0, .30), (.02, .33), (1.30, .33), (1.32, .30), (1.32, 0)], 18, 'chrome', (sd * .98, 4.05, .72), (0, 1, 0))
        lathe([(0, 0), (0, .30)], 18, 'chrome', (sd * .98, 4.05, .72), (0, -1, 0))
        box((.08, .20, .62), (sd * 1.36, 6.42, 2.40), mat='chrome', bv=.03, segs=2)
        rod((sd * 1.04, 6.22, 2.68), (sd * 1.36, 6.42, 2.66), .018, 'chrome', 6)
        rod((sd * 1.04, 6.22, 2.16), (sd * 1.36, 6.42, 2.16), .018, 'chrome', 6)
        beam([(sd * .42, 7.8, .86), (sd * .42, .9, .86)], .10, .24, up=(1, 0, 0), mat='cast_dk', e=8)
        box((.62, .05, .56), (sd * .98, .95, .60), mat='rubber', bv=.01)
    # trailer
    T = box((2.50, 12.4, 2.72), (0, -3.10, 2.56), mat='white_g', bv=.04)
    for sd in (-1, 1):
        for k in range(26):
            box((.016, .05, 2.58), (sd * 1.255, 2.85 - k * .476, 2.56), mat='white_g', bv=.005)
        m = Matrix.Translation((sd * 1.268, -3.1, 2.82)) @ (Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) if sd > 0 else Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        text('SALTBACK', 1.55, .02, 'paint_a', m, 'CooperHewitt-HeavyItalic', res=2)
        text('COLD STORAGE  /  KEEP BACK', .42, .02, 'ink', Matrix.Translation((0, 0, -1.02)) @ m, 'CooperHewitt-Bold', res=1)
        for y in (2.8, -.2, -3.2, -6.2, -9.0):
            box((.02, .14, .06), (sd * 1.27, y, 1.26), mat='lamp_amber', bv=.006)
        beam([(sd * .50, 2.4, 1.06), (sd * .50, -9.2, 1.06)], .12, .22, up=(1, 0, 0), mat='cast_dk', e=8)
        box((.06, 4.8, .70), (sd * 1.18, -2.4, .82), mat='white_g', bv=.02)
        rod((sd * .7, 1.0, 1.1), (sd * .7, 1.0, .40), .06, 'cast_dk', 8)
    for sd in (-1, 1):
        box((1.20, .03, 2.52), (sd * .615, -9.315, 2.56), mat='white_g', bv=.01)
        for x in (.18, .42):
            rod((sd * x, -9.35, 1.30), (sd * x, -9.35, 3.82), .018, 'steel', 6)
        plate(rr(-.28, .28, .26, .98, .02), .02, 0, 'XZ', 'rubber', .003, m=Matrix.Translation((sd * .92, -9.05, 0)) @ PLANES['XZ'])
    lampbox(.98, -9.34, 1.12, .34, .14, 'lamp_red', -1)
    markers(-9.33, 3.86, (-1.1, -.35, 0, .35, 1.1), 'lamp_red')
    beam([(-1.1, -9.30, .52), (1.1, -9.30, .52)], .12, .10, up=(0, 0, 1), mat='hazard', e=6)
    for x in (-.8, .8):
        rod((x, -9.28, .55), (x, -9.1, 1.1), .04, 'cast_dk', 6)
    axle(1, 7.05, .52, .30, 2.10, 'steel')
    axle(2, 2.35, .52, .27, 2.04, 'steel', True)
    axle(3, 1.15, .52, .27, 2.04, 'steel', True)
    axle(4, -6.90, .52, .27, 2.04, 'steel', True)
    axle(5, -8.15, .52, .27, 2.04, 'steel', True)


def camper():
    c = cab(3.35, 2.0, 2.10, .42)
    arches(apply(c), (2.55,), .37, 1.72, .26)
    o = round_poly([(3.05, 2.02, .2), (3.10, 2.70, .25), (2.6, 3.06, .2), (-3.35, 3.06, .16), (-3.42, .50, .08), (1.62, .50, .05), (1.62, 2.02, .1)], .08, 4)
    b = hull(o, 2.24, 'white_g', .08, 3)
    arches(apply(b), (-1.75,), .37, 1.84, .30)
    s = Surf([b])
    for y0, y1, z0, z1 in ((1.30, .25, 1.55, 2.25), (-.55, -1.60, 1.55, 2.25), (-2.2, -3.05, 1.55, 2.25), (2.85, 1.9, 2.32, 2.72)):
        P(s, rr(y1, y0, z0, z1, .06), 'S', 'trim', .006, .15)
        P(s, rr(y1 + .04, y0 - .04, z0 + .04, z1 - .04, .05), 'S', 'glass', .012, .15)
    P(s, [(-3.38, 1.02), (1.6, 1.02), (1.6, 1.22), (-3.38, 1.22)], 'S', 'paint_a', .006, .2)
    P(s, [(-3.38, 1.26), (1.6, 1.26), (1.6, 1.34), (-3.38, 1.34)], 'S', 'paint_b', .006, .2)
    for sd in (-1, 1):
        wrap_text(s, 'WANDERLOU', .34, (-1.0, 2.62), sd, 'paint_a', off=.008, font='CooperHewitt-HeavyItalic', cell=.12)
    P(s, rr(.88, 1.02, .85, 1.35, .03), 'R', 'lamp_red', .012)
    P(s, rr(-.70, .70, 1.70, 2.35, .08), 'R', 'glass', .010, .12, both=False)
    lathe([(-.09, .28), (-.09, .33), (-.05, .37), (.05, .37), (.09, .33), (.09, .28)], 18, 'rubber', (0, -3.52, 1.12), (0, 1, 0))
    lathe([(0, .28), (.05, .26), (.05, 0)], 18, 'white_g', (0, -3.52, 1.12), (0, -1, 0))
    for sd in (-1, 1):
        rod((.62 + sd * .16, -3.47, .7), (.62 + sd * .16, -3.47, 3.10), .016, 'chrome', 6)
    for k in range(8):
        rod((.46, -3.47, .85 + k * .28), (.78, -3.47, .85 + k * .28), .012, 'chrome', 6)
    box((.80, .80, .24), (0, .3, 3.16), mat='white_g', bv=.07, segs=2)
    box((1.3, 1.5, .10), (0, -1.8, 3.12), mat='satin', bv=.03)
    box((1.5, .5, .36), (-.1, 1.7, 3.22), mat='tan', bv=.08, segs=2)
    beam([(-1.05, -3.52, .52), (1.05, -3.52, .52)], .14, .06, up=(0, 0, 1), mat='chrome', e=6)
    box((.34, .012, .17), (-.6, -3.46, .74), mat='plate', bv=.004)
    axle(1, 2.55, .37, .24, 1.72, 'steel')
    axle(2, -1.75, .37, .24, 1.84, 'steel', True)
    under(6.0, 1.8, 0, .40)


VEH = dict(sedan=sedan, hatch=hatch, muscle=muscle, pickup=pickup, van=van, boxtruck=boxtruck, bus=bus, semi=semi, camper=camper, patrolcar=lambda: sedan(True))
COL = dict(sedan='#3C6E8F', hatch='#D9A21B', muscle='#1E4D3A', pickup='#A5472B', van='#E9E4D6', boxtruck='#C23B22', bus='#2F6F73', semi='#A81F1F', camper='#C9632B', patrolcar='#ECEAE2')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    name = a[0]
    prev = a[1] if len(a) > 1 and a[1] != '-' else None
    reset()
    PAL['paint_a'] = (COL[name],) + PAL['paint_a'][1:]
    if name == 'van':
        PAL['paint_c'] = ('#1C5FA8',) + PAL['paint_c'][1:]
    VEH[name]()
    ob = join([o for o in bpy.context.scene.objects if o.type == 'MESH'], name, 30)
    if prev:
        ob.data.materials
        L = max(v.co.y for v in ob.data.vertices) - min(v.co.y for v in ob.data.vertices)
        studio()
        d = max(L, 4.4) * 1.25
        shot(f'{prev}/v_{name}_a.png', (d * .75, d * .95, 2.4), (0, 0, .9 if L < 6 else 1.4), 42, (900, 560))
        shot(f'{prev}/v_{name}_b.png', (-d * .75, -d * .95, 2.4), (0, 0, .9 if L < 6 else 1.4), 42, (900, 560))
        print('VEH', name, tris([ob]))
    else:
        bake([ob], .55, 18, 1.1, ground=0)
        es = [empty(f'Axle{n}', (0, y, r)) for n, y, r in AX]
        export('v_' + name, [ob] + es)
