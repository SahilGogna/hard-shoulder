"""Builds the motorcycles.   blender -b -P bikes.py -- vandal [preview_dir]"""
import sys, os
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, 'lib'), _d]
from bikelib import *

SPEC = {}


def collect(parts, S, wheel_f, wheel_r, anchors, name, ao=True):
    """Join each moving group, bake it, set pivots and export."""
    obs = {}
    for k, p in parts.items():
        obs[k] = join(p, k)
    if ao:
        bake(list(obs.values()), .24, 26, 1.25, ground=0.0)
    piv = {
        'Body': Matrix.Identity(4),
        'Steer': S.m,
        'WheelF': Matrix.Translation(wheel_f),
        'WheelR': Matrix.Translation(wheel_r),
        'Swing': Matrix.Translation(anchors['swing']),
    }
    for k, o in obs.items():
        pivot(o, piv[k])
    root = empty(name)
    for k in obs:
        obs[k].parent = root
    st, wf = obs['Steer'], obs['WheelF']
    wf.parent = st
    wf.matrix_parent_inverse = st.matrix_world.inverted()
    if 'Swing' in obs:
        wr, sw = obs['WheelR'], obs['Swing']
        wr.parent = sw
        wr.matrix_parent_inverse = sw.matrix_world.inverted()
    for k, p in anchors.items():
        if k == 'swing':
            continue
        par = st if k.startswith('grip') or k.startswith('lampf') else root
        empty('A_' + k, p, par)
    print(name, 'tris', {k: tris([o]) for k, o in obs.items()}, 'total', tris(obs.values()))
    return obs


def wheels_std(pf, pr, Rf, Wf, Rr, Wr, style, rim_mat, lip, tread='sport', accent=None, front_disc=2, chain_r=.100, rear_disc=.110, carrier='gold', solid_rear=False, rim=.218, rim_r=.218):
    out = {}
    with Part('WheelF') as p:
        tyre(Rf, Wf, rim, tread)
        rim_barrel(Wf, rim, rim_mat, lip)
        spokes(style, Wf, rim, rim_mat, accent)
        hub(.115, .034, rim_mat)
        if front_disc >= 1:
            disc_rotor(.066, .156, .112, True, carrier, 1)
        if front_disc == 2:
            disc_rotor(-.066, .156, .112, True, carrier, -1)
        rod((0, .018, .182), (0, .024, .196), .0035, 'steel', 6)
    for o in p.obs:
        xf(o, Matrix.Translation(pf))
    out['WheelF'] = p.obs
    with Part('WheelR') as p:
        tyre(Rr, Wr, rim_r, tread)
        rim_barrel(Wr, rim_r, rim_mat, lip)
        spokes('solid' if solid_rear else style, Wr, rim_r, rim_mat, accent)
        hub(.16, .040, rim_mat)
        disc_rotor(.098, rear_disc, rear_disc * .70, True, carrier, 1, holes=1, arms=5)
        if chain_r:
            sprocket(-.106, chain_r, 42, 'gold')
        cyl(.055, .03, (-.088, 0, 0), (1, 0, 0), 'satin', 24, .004)
    for o in p.obs:
        xf(o, Matrix.Translation(pr))
    out['WheelR'] = p.obs
    return out


def swingarm(piv, axle, x=.132, mat='alu', brace=True, w=(.066, .060, .044), t=.034, axle_y=.0):
    y0, z0 = piv
    y1, z1 = axle
    for s in (-1, 1):
        beam([(s * .110, y0, z0), (s * (x - .006), y0 - .12, z0 - .012), (s * x, y1 + .12, z1 + .006), (s * x, y1 - .045, z1)], w, t, mat=mat, e=5, sub=5)
        if brace:
            beam([(s * (x - .012), y0 - .10, z0 + .015), (s * (x - .006), (y0 + y1) / 2 - .02, (z0 + z1) / 2 + .085), (s * x, y1 + .055, z1 + .024)], [.024, .020, .018], .020, mat=mat, e=4, sub=5)
        plate(round_poly([(y1 - .070, z1 - .024), (y1 + .030, z1 - .028), (y1 + .035, z1 + .026), (y1 - .066, z1 + .022)], .008), .012, s * (x + .014), 'YZ', 'satin', .002)
        cyl(.017, .012, (s * (x + .026), y1, z1), (1, 0, 0), 'steel', 6, .0015)
        bolt((s * (x + .0), y1 - .085, z1), (0, -1, 0), .005, .016)
        cyl(.022, .012, (s * .132, y0, z0), (1, 0, 0), 'steel', 8, .002)
    beam([(-.112, y0 - .105, z0 + .0), (0, y0 - .110, z0 + .008), (.112, y0 - .105, z0 + .0)], .070, .050, up=(0, 0, 1), mat=mat, e=4)
    rod((-x - .03, y1, z1), (x + .03, y1, z1), .0095, 'steel', 12)


# =====================================================================================================
def vandal():
    """VANDAL 700 - the street-naked hooligan."""
    Rf, Rr, Wf, Wr = .300, .316, .120, .186
    PF, PR = V((0, .715, Rf)), V((0, -.705, Rr))
    S = Steer(PF.y, PF.z, 25, .040, .68)
    parts = wheels_std(PF, PR, Rf, Wf, Rr, Wr, 'y5', 'gloss', 'paint_a')

    with Part('Steer') as p:
        forks(S, .104, 'usd', 'gold', 'satin')
        for s in (-1, 1):
            caliper(S, s * .070, s, 'red_ano')
        risers(.088, .150, 0, 'satin')
        hand_controls(S, [(0, 0, .152), (.075, 0, .152), (.165, -.012, .196), (.255, -.052, .206), (.395, -.112, .196)], .395, 1, 'stalk')
        # instrument pod
        m = TR((0, .086, .176), (-52, 0, 0))
        b = set(bpy.context.scene.objects)
        box((.150, .092, .018), mat='satin', bv=.007, segs=3)
        box((.136, .078, .003), (0, 0, .0095), mat='screen_bg', bv=.001)
        for k in range(16):
            a = rad(200 - k * 14)
            c = 'lamp_red' if k > 12 else 'screen'
            xf(box((.0042, .0105, .0012), (0, .034, .0118), mat=c, bv=0), TR((-.022, -.010, 0)) @ Matrix.Rotation(a - pi / 2, 4, 'Z'))
        text('4', .034, .001, 'screen', TR((-.022, -.010, .0118)), 'CooperHewitt-HeavyItalic')
        for k in range(4):
            box((.030 - k * .004, .0045, .0012), (.044 - k * .002, .018 - k * .012, .0118), mat='screen' if k else 'lamp_amber', bv=0)
        for ob in new_objects(b):
            xf(ob, m)
        # mask headlight
        hl = V((0, .158, -.020))
        ring = lambda y, w, zt, zb, zm: [(0, zt), (w * .55, zt - .004), (w, zt - .032), (w * .96, zm), (w * .52, zb + .010), (0, zb)]
        shell([(hl.y - .075, ring(0, .090, .078, -.075, -.010)), (hl.y - .030, ring(0, .112, .092, -.088, -.012)), (hl.y + .018, ring(0, .104, .086, -.092, -.014)), (hl.y + .046, ring(0, .076, .058, -.080, -.020))],
              'paint_b', 2, crease=((2, .7), (1, .4)))
        # brow
        shell([(hl.y - .095, [(0, .108), (.050, .106), (.112, .070), (.112, .062), (.050, .096), (0, .098)]), (hl.y - .02, [(0, .112), (.056, .108), (.126, .060), (.125, .052), (.056, .098), (0, .102)]),
               (hl.y + .058, [(0, .080), (.040, .076), (.088, .038), (.087, .031), (.040, .067), (0, .071)])], 'paint_a', 2, crease=((2, .8), (3, .8)))
        for s in (-1, 1):   # stacked LED blades
            for k, (z, w) in enumerate(((.028, .058), (.000, .050), (-.028, .040))):
                beam([(s * .012, hl.y + .053 - k * .004, z - .010), (s * (.012 + w), hl.y + .036 - k * .004, z + .012 - .010)], [.010, .008], .017, up=(0, 0, 1), mat='lamp_white' if k == 1 else 'lens', e=4, n=10, sub=3)
            beam([(s * .086, hl.y + .026, .046), (s * .100, hl.y + .006, .006), (s * .078, hl.y + .020, -.052)], .007, .006, up=(0, 1, 0), mat='lamp_white', n=8, sub=6)
            rod((s * .080, hl.y - .06, .030), (s * .090, .060, .034), .008, 'satin', 10)
            indicator(S.m.inverted() @ S.w(s * .118, .100, -.030), (s, .10, 0))
        # front mudguard, in the steering frame the axle sits at (off, -len)
        k = (S.off, -S.len)
        sec = [(-.074, -.030), (-.071, .004), (-.050, .016), (0, .021), (.050, .016), (.071, .004), (.074, -.030)]
        arc_shell(k, Rf + .006, 18, 152, sec, 'paint_a', 12, .0032, 1, taper=lambda t: 1 - .30 * abs(2 * t - 1) ** 3)
        for s in (-1, 1):
            plate(round_poly([(S.off - .045, -S.len + .245), (S.off + .060, -S.len + .275), (S.off + .030, -S.len + .06), (S.off - .010, -S.len + .06)], .012), .006, s * .078, 'YZ', 'satin', .0015,
                  [round_poly([(S.off - .014, -S.len + .225), (S.off + .036, -S.len + .240), (S.off + .016, -S.len + .115)], .008)])
    for o in p.obs:
        xf(o, S.m)
    parts['Steer'] = p.obs

    piv = V((0, -.235, .435))
    with Part('Swing') as p:
        swingarm((piv.y, piv.z), (PR.y, PR.z))
        chain(-.106, (-.190, .432, .034), (PR.y, PR.z, .100))
        # rear caliper and hanger
        box((.040, .085, .050), (.102, PR.y + .070, PR.z + .100), (28, 0, 0), 'red_ano', .009, 3)
        beam([(.108, PR.y + .012, PR.z), (.108, PR.y + .075, PR.z + .065)], .030, .010, mat='satin', e=4)
        # hugger
        sec = [(-.108, -.034), (-.104, .010), (-.070, .022), (0, .026), (.070, .022), (.104, .010), (.108, -.034)]
        arc_shell((PR.y, PR.z), Rr + .004, 28, 118, sec, 'satin', 9, .003, 1, taper=lambda t: 1 - .12 * t)
        for s in (-1, 1):
            rod((s * .104, PR.y + .10, PR.z + .295), (s * .122, PR.y + .14, PR.z + .075), .005, 'satin', 8)
    parts['Swing'] = p.obs

    with Part('Body') as p:
        em = engine_i4(.02, .405, 22, 'gold')
        radiator(.330, .600, .33, .22, -16)
        # headers and exhaust
        for k in range(4):
            x = -.1125 + k * .075
            a, d = ports_i4(em, x)
            pipe([a, a + d * .030, V((x * 1.02, .285, .575)), V((x * .98, .268, .440)), V((x * .80, .205, .290)), V((x * .52 + .01, .085, .212)), V((x * .30 + .03, -.060, .205))], .0185)
        beam([(.030, -.050, .206), (.040, -.130, .208), (.075, -.200, .226)], [.150, .110, .062], [.050, .056, .056], up=(0, 0, 1), mat='steel', e=3, n=16)
        pipe([(.070, -.190, .224), (.125, -.260, .250), (.172, -.330, .318), (.190, -.400, .385)], .025, False)
        muffler((.190, -.385, .372), (.205, -.800, .560), .098, .122, 'satin', 'carbon', twin=True)
        plate(round_poly([(-.560, .500), (-.530, .505), (-.500, .690), (-.535, .690)], .010), .006, .166, 'YZ', 'satin', .0015)
        # trellis frame
        fr = 'paint_a'
        rod(S.w(0, 0, -.098), S.w(0, 0, .062), .033, fr, 24)
        for s in (-1, 1):
            U = [S.w(s * .030, 0, .040), V((s * .128, .235, .872)), V((s * .165, .070, .770)), V((s * .150, -.225, .655))]
            Lw = [S.w(s * .030, 0, -.075), V((s * .150, .255, .690)), V((s * .182, .090, .600)), V((s * .150, -.225, .520))]
            sweep(U, .0165, fr, 14, 8)
            sweep(Lw, .0165, fr, 14, 8)
            for a, b in ((V((s * .092, .315, .900)), V((s * .150, .255, .692))), (V((s * .150, .255, .692)), V((s * .160, .100, .790))), (V((s * .160, .100, .790)), V((s * .178, .000, .572))), (V((s * .178, .000, .572)), V((s * .157, -.120, .698)))):
                rod(a, b, .0120, fr, 12)
            plate(round_poly([(-.180, .690), (-.265, .665), (-.300, .470), (-.280, .350), (-.215, .335), (-.200, .500)], .022), .022, s * .142, 'YZ', 'satin', .005, [circle2(-.240, .560, .020, 14), circle2(-.248, .395, .012, 12)], res=2)
            sweep([(s * .120, -.215, .690), (s * .105, -.420, .775), (s * .070, -.700, .880)], .0125, fr, 12, 7)
            sweep([(s * .128, -.250, .560), (s * .105, -.430, .690), (s * .072, -.640, .850)], .0115, fr, 12, 7)
            footrest(s * .150, -.215, .372, s)
            # knee panels
            shell_r = [V((s * .172, .285, .800)), V((s * .196, .200, .760)), V((s * .182, .060, .742))]
            beam(shell_r, [.120, .150, .060], [.010, .014, .008], up=(1, 0, 0), mat='paint_b', e=3.2, n=16, sub=5)
            beam([p + V((s * .009, .010, .010)) for p in shell_r], [.030, .040, .014], [.006, .009, .006], up=(1, 0, 0), mat='paint_a', e=3, n=12, sub=5)
        # shock
        a, b = V((.052, -.330, .470)), V((.052, -.215, .735))
        d = (b - a).normalized()
        rod(a, b, .013, 'chrome', 14)
        rod(a + d * .012, a + d * .105, .024, 'gold', 20, bv=.003)
        coil(a + d * .058, b - d * .030, .034, .0066, 6.5, 'red_ano')
        for q in (.052, .262):
            rod(a + d * q, a + d * (q + .010), .038, 'satin', 22, bv=.002)
        rod(a + V((.050, .010, .050)), a + V((.050, .055, .150)), .016, 'gold', 16, bv=.004)
        # tank: angular with a hard shoulder line
        T = lambda y, w, zt, zs, zw, zb, tw=.52: (y, [(0, zt), (w * tw, zt - .010), (w, zs), (w * .90, zw), (w * .62, zb), (0, zb - .004)])
        shell([T(.345, .062, .930, .905, .880, .858), T(.315, .112, .985, .940, .880, .828), T(.215, .172, 1.028, .962, .872, .788), T(.080, .176, 1.018, .945, .862, .778), T(-.030, .138, .965, .905, .852, .782), T(-.110, .106, .892, .862, .834, .790), T(-.150, .092, .850, .834, .818, .796)],
              'paint_a', 2, crease=((2, .75), (1, .25)), mats=lambda i, k: 'paint_b' if (k >= 3) or (k == 0 and i in (0, 1, 2, 3, 4, 5)) else 'paint_a')
        # filler cap
        mm = TR((0, .165, 1.0215), (-2, 0, 0))
        b0 = set(bpy.context.scene.objects)
        cyl(.040, .010, (0, 0, 0), (0, 0, 1), 'satin', 28, .003)
        cyl(.030, .010, (0, 0, .004), (0, 0, 1), 'alu', 28, .002)
        for k in range(6):
            bolt((.035 * cos(k * pi / 3), .035 * sin(k * pi / 3), .005), (0, 0, 1), .0030, .003)
        for o in new_objects(b0):
            xf(o, mm)
        sf = Surf()
        for s in (-1, 1):  # tank graphic
            wrap_poly(sf, [(.296, .950), (.215, .982), (-.060, .926), (-.108, .884), (-.030, .896), (.180, .944)], (-s, 0, 0), 'paint_c')
            wrap_text(sf, 'VANDAL', .042, (.130, .886), s, 'paint_c')
        # seat
        Q = lambda y, w, zt, zb, d=.0: (y, [(0, zt - d), (w * .62, zt), (w, zt - .022), (w * .94, zb + .006), (w * .60, zb), (0, zb)])
        shell([Q(-.100, .082, .872, .800), Q(-.160, .112, .850, .790, .003), Q(-.280, .146, .838, .786, .006), Q(-.390, .150, .846, .794, .004), Q(-.440, .128, .866, .806, .002)], 'leather', 2, crease=((3, .4),))
        shell([Q(-.436, .108, .900, .830, .002), Q(-.500, .112, .914, .846, .004), Q(-.610, .092, .936, .876, .003), Q(-.668, .066, .944, .902)], 'leather', 2, crease=((3, .4),))
        for y, w, z in ((-.215, .118, .846), (-.262, .126, .842), (-.310, .130, .841), (-.358, .128, .844)):
            sweep([(-w * .92, y, z - .008), (-w * .5, y, z), (0, y, z - .004), (w * .5, y, z), (w * .92, y, z - .008)], .0022, 'stitch', 6, 6)
        # tail
        TL = lambda y, w, zt, zs, zb: (y, [(0, zt), (w * .55, zt - .004), (w, zs), (w * .82, zb + .010), (w * .45, zb), (0, zb)])
        shell([TL(-.330, .150, .800, .790, .735), TL(-.450, .142, .850, .826, .748), TL(-.600, .112, .905, .886, .812), TL(-.740, .072, .952, .928, .876), TL(-.850, .040, .974, .952, .928)],
              'paint_a', 2, crease=((2, .8),), mats=lambda i, k: 'paint_b' if k >= 2 else 'paint_a')
        shell([TL(-.400, .096, .770, .760, .720), TL(-.620, .076, .850, .840, .800), TL(-.780, .048, .900, .892, .868)], 'plastic', 1)
        for s in (-1, 1):
            beam([(s * .010, -.862, .944), (s * .036, -.852, .948), (s * .058, -.800, .946)], [.012, .013, .006], [.016, .015, .008], up=(0, 0, 1), mat='lamp_red', n=10, sub=5)
        # plate hanger
        beam([(0, -.700, .850), (0, -.800, .810), (0, -.880, .700)], [.060, .040, .060], [.012, .010, .010], up=(0, 1, 0), mat='satin', sub=6)
        license_plate(-.897, .690, 22, 'VX 4471')
        for s in (-1, 1):
            indicator((s * .012, -.852, .772), (s, -.10, 0))
        box((.050, .016, .014), (0, -.886, .757), (22, 0, 0), 'lamp_red', .004)
        # air intakes, coolant pipe, wiring
        for s in (-1, 1):
            sweep([(s * .150, .315, .690), (s * .172, .250, .640), (s * .165, .180, .560), (s * .150, .130, .500)], .0125, 'rubber', 12, 7)
            for t in (.12, .86):
                pass
        box((.24, .20, .10), (0, -.085, .690), mat='satin', bv=.02, segs=3)
        box((.18, .16, .10), (0, -.330, .690), mat='plastic', bv=.02, segs=3)
        sweep([(-.165, .02, .56), (-.172, -.08, .62), (-.150, -.18, .66)], .0052, 'plastic', 7, 6)
        sweep([(-.160, .04, .54), (-.176, -.06, .59), (-.150, -.18, .63)], .0042, 'red_ano', 7, 6)
        # side stand
        beam([(-.150, -.150, .330), (-.185, -.260, .270), (-.196, -.360, .235)], [.018, .015, .022], .014, up=(1, 0, 0), mat='satin', sub=5)
    parts['Body'] = p.obs
    anchors = dict(swing=piv, seat=(0, -.285, .835), gripr=S.w(.330, -.082, .200), gripl=S.w(-.330, -.082, .200), pegr=(.200, -.215, .380), pegl=(-.200, -.215, .380), exhaust=(.207, -.850, .580), tail=(0, -.870, .945),
                   lampf=S.w(0, .22, -.02), front=PF, rear=PR)
    return parts, S, PF, PR, anchors


BIKES = {'vandal': vandal}
SCHEME = dict(vandal=('#C4231A', '#16181B', '#EDE7DA'), stray=('#1F6F6A', '#1A1C1E', '#E9DFC8'), kestrel=('#1D3FA8', '#0F1114', '#F0EEE8'),
              ironmonger=('#5B0F12', '#121315', '#D9B36A'), wraith=('#19C8C0', '#101215', '#DDE6E8'), warden=('#ECEAE2', '#14161A', '#D9B36A'))

if __name__ == '__main__':
    from bikes2 import BIKES2
    BIKES.update(BIKES2)
    args = sys.argv[sys.argv.index('--') + 1:]
    name = args[0]
    reset()
    for k, h in zip(('paint_a', 'paint_b', 'paint_c'), SCHEME[name]):
        PAL[k] = (h, *PAL[k][1:])
    parts, S, pf, pr, anchors = BIKES[name]()
    quick = len(args) > 1 and args[1] != '-'
    obs = collect(parts, S, pf, pr, anchors, name, ao='noao' not in args)
    if quick:
        d = args[1]
        studio()
        shot(f'{d}/{name}_a.png', (2.3, 1.75, 1.05), (0, 0, .55), 52)
        shot(f'{d}/{name}_b.png', (1.75, -2.3, 1.25), (0, -.05, .55), 52)
        if 'more' in args:
            shot(f'{d}/{name}_c.png', (3.2, 0, .75), (0, 0, .56), 55)
            shot(f'{d}/{name}_d.png', (0, -3.0, 1.5), (0, 0, .6), 55)
    else:
        export(name)
