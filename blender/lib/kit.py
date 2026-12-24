"""HARD SHOULDER modelling kit.

Everything in the game is real geometry. There are no image textures anywhere, so colour,
roughness, metalness, ambient occlusion and edge wear are all stored on the vertices:

    COLOR  rgb = base colour (sRGB encoded), a = baked ambient occlusion
    UV0    x = roughness, y = metallic (0..1) or 2+strength when the surface glows
    UV1    x = paint channel (0 fixed, 1 paint_a, 2 paint_b, 3 paint_c), y = edge wear

World axes in Blender: X right, Y forward, Z up.  glTF turns that into Godot's X, -Z, Y.
"""
import bpy, bmesh, math, random, os, sys, json
import numpy as np
from math import pi, sin, cos, tan, sqrt, atan2, radians as rad
from mathutils import Vector as V, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
MODELS = os.path.join(ROOT, 'godot', 'models')
OUT = os.path.join(ROOT, 'blender', 'out')
FONTS = os.path.join(ROOT, 'godot', 'fonts')

# name: (hex, metallic, roughness, emission, paint channel)
PAL = {
    'paint_a':   ('#C4231A', .30, .26, 0, 1),
    'paint_b':   ('#16181B', .25, .30, 0, 2),
    'paint_c':   ('#EDE7DA', .05, .34, 0, 3),
    'gloss':     ('#0E0F11', .15, .16, 0, 0),
    'satin':     ('#1A1B1E', .35, .48, 0, 0),
    'plastic':   ('#1D1E20', .00, .72, 0, 0),
    'plastic_lt':('#3A3C40', .00, .66, 0, 0),
    'carbon':    ('#141517', .30, .32, 0, 0),
    'rubber':    ('#121213', .00, .88, 0, 0),
    'tread':     ('#070708', .00, .98, 0, 0),
    'leather':   ('#1E1A18', .00, .58, 0, 0),
    'tan':       ('#7A4A28', .00, .55, 0, 0),
    'stitch':    ('#B9A88C', .00, .80, 0, 0),
    'steel':     ('#8D9298', 1.0, .34, 0, 0),
    'alu':       ('#B4B7BB', 1.0, .40, 0, 0),
    'chrome':    ('#E8EAEE', 1.0, .07, 0, 0),
    'cast':      ('#54585E', .90, .52, 0, 0),
    'cast_dk':   ('#2A2C30', .85, .50, 0, 0),
    'gold':      ('#C99A3E', 1.0, .30, 0, 0),
    'copper':    ('#A8643C', 1.0, .34, 0, 0),
    'heat':      ('#8C6E78', 1.0, .26, 0, 0),
    'heat2':     ('#6E6A8C', 1.0, .24, 0, 0),
    'disc':      ('#A7AAAE', 1.0, .26, 0, 0),
    'red_ano':   ('#B5201A', .90, .32, 0, 0),
    'blue_ano':  ('#1F55A8', .90, .32, 0, 0),
    'glass':     ('#0B0F14', .00, .05, 0, 0),
    'lens':      ('#C9D3DA', .10, .08, 0, 0),
    'lamp_white':('#FFF4DC', .00, .30, 6.0, 0),
    'lamp_red':  ('#FF1E10', .00, .30, 4.5, 0),
    'lamp_amber':('#FF9A1C', .00, .30, 2.6, 0),
    'lamp_blue': ('#2A66FF', .00, .30, 5.0, 0),
    'lamp_cyan': ('#58E6FF', .00, .30, 3.0, 0),
    'screen':    ('#7FE0FF', .00, .30, 1.2, 0),
    'screen_bg': ('#05070A', .00, .12, 0, 0),
    'plate':     ('#E8E2CF', .00, .45, 0, 0),
    'ink':       ('#101214', .00, .60, 0, 0),
    'white':     ('#ECEAE4', .00, .40, 0, 0),
}
_mats = {}


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def srgb2lin(c):
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c)


def lin2srgb(c):
    return tuple(1.055 * max(x, 0) ** (1 / 2.4) - .055 if x > .0031308 else 12.92 * x for x in c)


def define(name, hexcol, metallic=0., rough=.6, emit=0., channel=0):
    """Register an extra colour for one model."""
    PAL[name] = (hexcol, metallic, rough, emit, channel)
    return name


def M(name):
    if name in _mats:
        try:
            _mats[name].name
            return _mats[name]
        except ReferenceError:
            pass
    hx, met, rough, emit, ch = PAL[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = srgb2lin(hexrgb(hx)) + (1,)
    b.inputs['Base Color'].default_value = c
    b.inputs['Metallic'].default_value = met
    b.inputs['Roughness'].default_value = rough
    if ch:
        b.inputs['Coat Weight'].default_value = .8
        b.inputs['Coat Roughness'].default_value = .06
    if emit:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = c
    _mats[name] = m
    return m


def reset(seed=7):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    random.seed(seed)
    np.random.seed(seed)


# ------------------------------------------------------------------ basic objects
def link(me, name, mat):
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None and len(me.materials) == 0:
        me.materials.append(M(mat))
    return ob


def raw(verts, faces, mat='plastic', smooth=True, name='raw'):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    return link(me, name, mat)


def from_bm(bm, mat='plastic', smooth=True, name='bm'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return link(me, name, mat)


def xf(ob, m):
    ob.data.transform(m)
    ob.data.update()
    return ob


def TR(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """rot in degrees"""
    if not hasattr(scale, '__len__'):
        scale = (scale,) * 3
    return Matrix.LocRotScale(V(loc), Euler([rad(a) for a in rot]), V(scale))


def align(z, x=None):
    """Rotation that takes +Z onto z."""
    z = V(z).normalized()
    if x is None:
        return z.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    x = V(x)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_4x4()


# ------------------------------------------------------------------ modifiers
def bevel(ob, w=.003, segs=2, angle=32):
    m = ob.modifiers.new('bevel', 'BEVEL')
    m.width = w
    m.segments = segs
    m.limit_method = 'ANGLE'
    m.angle_limit = rad(angle)
    m.use_clamp_overlap = True
    return ob


SUB_CAP = 2


def subsurf(ob, lv=2):
    lv = min(lv, SUB_CAP)
    m = ob.modifiers.new('sub', 'SUBSURF')
    m.levels = m.render_levels = lv
    return ob


def solid(ob, t, offset=-1., even=True):
    m = ob.modifiers.new('solid', 'SOLIDIFY')
    m.thickness = t
    m.offset = offset
    m.use_even_offset = even
    return ob


def mirror(ob, axis=0, merge=.0004):
    m = ob.modifiers.new('mir', 'MIRROR')
    m.use_axis = [axis == i for i in range(3)]
    m.use_clip = True
    m.merge_threshold = merge
    return ob


def cut(ob, cutter, op='DIFFERENCE', keep=False):
    apply(cutter)
    apply(ob)
    m = ob.modifiers.new('bool', 'BOOLEAN')
    m.object = cutter
    m.operation = op
    m.solver = 'EXACT'
    apply(ob)
    if not keep:
        bpy.data.objects.remove(cutter)
    return ob


def apply(ob):
    if ob.modifiers:
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        old = ob.data
        ob.modifiers.clear()
        ob.data = me
        if old.users == 0:
            bpy.data.meshes.remove(old)
    return ob


def dup(ob, m=None):
    apply(ob)
    o = ob.copy()
    o.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(o)
    if m is not None:
        xf(o, m)
        if m.determinant() < 0:
            o.data.flip_normals()
    return o


def flip(ob):
    """A mirrored copy across X=0."""
    return dup(ob, Matrix.Diagonal((-1, 1, 1, 1)))


# ------------------------------------------------------------------ primitives
def cap_segs(r, segs):
    """Small round things do not need many sides."""
    for lim, n in ((.004, 5), (.007, 6), (.013, 8), (.020, 10), (.034, 14), (.060, 20), (.100, 28)):
        if r <= lim:
            return min(segs, n)
    return segs


def box(size, loc=(0, 0, 0), rot=(0, 0, 0), mat='plastic', bv=.003, segs=1, taper=None, name='box'):
    sx, sy, sz = [s / 2 for s in size]
    v = [V((x * sx, y * sy, z * sz)) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    if taper:  # (tx, ty) scale of the top face
        for i in range(4, 8):
            v[i].x *= taper[0]
            v[i].y *= taper[1]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    ob = raw(v, f, mat, True, name)
    xf(ob, TR(loc, rot))
    if bv:
        bevel(ob, min(bv, min(size) * .45), segs)
    return ob


def lathe(profile, segs=32, mat='steel', loc=(0, 0, 0), axis=(1, 0, 0), arc=2 * pi, start=0., name='lathe', smooth=True):
    """profile: [(axial, radius)] revolved round axis."""
    full = abs(arc - 2 * pi) < 1e-5
    if full and smooth:
        segs = cap_segs(max(r for _, r in profile), segs)
    n = segs if full else segs + 1
    v, rings = [], []
    for a, r in profile:
        if r < 1e-6:
            rings.append([len(v)])
            v.append(V((0, 0, a)))
        else:
            rings.append(list(range(len(v), len(v) + n)))
            for i in range(n):
                t = start + arc * i / segs
                v.append(V((r * cos(t), r * sin(t), a)))
    f = []
    for A, B in zip(rings, rings[1:]):
        m = segs
        if len(A) == 1 and len(B) == 1:
            continue
        for i in range(m):
            j = (i + 1) % n
            if len(A) == 1:
                f.append((A[0], B[j], B[i]))
            elif len(B) == 1:
                f.append((A[i], A[j], B[0]))
            else:
                f.append((A[i], A[j], B[j], B[i]))
    ob = raw(v, f, mat, smooth, name)
    xf(ob, Matrix.Translation(V(loc)) @ align(axis))
    return ob


def cyl(r, h, loc=(0, 0, 0), axis=(0, 0, 1), mat='steel', segs=20, bv=.0015, r2=None, name='cyl'):
    r2 = r if r2 is None else r2
    b = min(bv, r * .4, h * .4, max(r2, .0002) * .4)
    if b > 0:
        p = [(-h / 2, 0), (-h / 2, r - b), (-h / 2 + b, r), (h / 2 - b, r2), (h / 2, r2 - b), (h / 2, 0)]
    else:
        p = [(-h / 2, 0), (-h / 2, r), (h / 2, r2), (h / 2, 0)]
    return lathe(p, segs, mat, loc, axis, name=name)


def rod(a, b, r, mat='steel', segs=12, r2=None, bv=.001):
    a, b = V(a), V(b)
    return cyl(r, (b - a).length, (a + b) / 2, b - a, mat, segs, bv, r2)


def sphere(r, loc=(0, 0, 0), mat='steel', segs=20, rings=12, scale=(1, 1, 1)):
    p = [(-r * cos(pi * i / rings), r * sin(pi * i / rings)) for i in range(rings + 1)]
    ob = lathe(p, segs, mat, (0, 0, 0), (0, 0, 1))
    return xf(ob, TR(loc, (0, 0, 0), scale))


def catmull(pts, n=8, closed=False):
    P = [V(p) for p in pts]
    if len(P) < 3 and not closed:
        return [P[0].lerp(P[-1], i / n) for i in range(n + 1)]
    out = []
    m = len(P)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p1, p2 = P[i], P[(i + 1) % m]
        p0 = P[i - 1] if (i > 0 or closed) else p1 * 2 - p2
        p3 = P[(i + 2) % m] if (i + 2 < m or closed) else p2 * 2 - p1
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                             + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1])
    return out


def lerp_list(vals, t):
    if not hasattr(vals, '__len__'):
        return vals
    x = t * (len(vals) - 1)
    i = min(int(x), len(vals) - 2)
    u = x - i
    u = u * u * (3 - 2 * u)
    return vals[i] * (1 - u) + vals[i + 1] * u


def sweep(pts, r=.01, mat='steel', segs=12, n=8, closed=False, caps=True, flat=None, twist=0., name='sweep'):
    """Tube along a smooth curve.  r may be a list; flat=(sx, sy) squashes the section."""
    n = max(3, int(round(n * .7))) if n else 0
    segs = cap_segs(max(r) if hasattr(r, '__len__') else r, segs)
    P = catmull(pts, n, closed) if n else [V(p) for p in pts]
    m = len(P)
    T = []
    for i in range(m):
        a = P[i - 1] if (i > 0 or closed) else P[i]
        b = P[(i + 1) % m] if (i < m - 1 or closed) else P[i]
        T.append((b - a).normalized())
    up = V((0, 0, 1)) if abs(T[0].z) < .9 else V((0, 1, 0))
    N = (up - T[0] * up.dot(T[0])).normalized()
    v, f = [], []
    for i in range(m):
        if i:
            ax = T[i - 1].cross(T[i])
            if ax.length > 1e-7:
                N = Quaternion(ax.normalized(), T[i - 1].angle(T[i])) @ N
            N = (N - T[i] * N.dot(T[i])).normalized()
        B = T[i].cross(N)
        rr = lerp_list(r, i / max(m - 1, 1))
        sx, sy = flat or (1, 1)
        for k in range(segs):
            a = 2 * pi * k / segs + twist * i / m
            v.append(P[i] + (N * cos(a) * sy + B * sin(a) * sx) * rr)
    for i in range(m if closed else m - 1):
        for k in range(segs):
            a, b = i * segs + k, i * segs + (k + 1) % segs
            c, d = ((i + 1) % m) * segs + (k + 1) % segs, ((i + 1) % m) * segs + k
            f.append((a, b, c, d))
    if caps and not closed:
        f.append(tuple(reversed(range(segs))))
        f.append(tuple(range((m - 1) * segs, m * segs)))
    return raw(v, f, mat, True, name)


def loft(rings, mat='paint_a', caps=True, closed=True, mats=None, name='loft', smooth=True):
    """Skin a list of equal length rings.  mats: function (station, strip) -> material name."""
    n = len(rings[0])
    v = [p for r in rings for p in r]
    f = []
    fm = []
    names = [mat]
    for i in range(len(rings) - 1):
        for k in range(n if closed else n - 1):
            a, b = i * n + k, i * n + (k + 1) % n
            f.append((a, b, b + n, a + n))
            nm = (mats(i, k) if mats else mat) or mat
            if nm not in names:
                names.append(nm)
            fm.append(names.index(nm))
    if caps and closed:
        f.append(tuple(reversed(range(n))))
        f.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
        fm += [0, 0]
    ob = raw(v, f, mat, smooth, name)
    for nm in names[1:]:
        ob.data.materials.append(M(nm))
    if len(ob.data.polygons) == len(fm):
        ob.data.polygons.foreach_set('material_index', fm)
    fix_normals(ob)
    return ob


def fix_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def round_poly(pts, r=.01, n=4):
    """Round every corner of a 2D polygon.  A point may carry its own radius: (x, y, r)."""
    out = []
    m = len(pts)
    for i in range(m):
        p = V(pts[i][:2])
        rr = pts[i][2] if len(pts[i]) > 2 else r
        a, b = V(pts[i - 1][:2]), V(pts[(i + 1) % m][:2])
        d1, d2 = a - p, b - p
        l1, l2 = d1.length, d2.length
        if rr <= 0 or l1 < 1e-9 or l2 < 1e-9:
            out.append(p)
            continue
        d1 /= l1
        d2 /= l2
        ang = max(min(d1.dot(d2), 1), -1)
        half = math.acos(ang) / 2
        if half > pi / 2 - .02:
            out.append(p)
            continue
        t = min(rr / tan(half), l1 * .48, l2 * .48)
        A, B = p + d1 * t, p + d2 * t
        for k in range(n + 1):
            u = k / n
            out.append(A * (1 - u) ** 2 + p * 2 * u * (1 - u) + B * u * u)
    return out


def circle2(cx, cy, r, n=12, start=0.):
    return [V((cx + r * cos(start + 2 * pi * i / n), cy + r * sin(start + 2 * pi * i / n))) for i in range(n)]


PLANES = {
    'YZ': Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))),
    'XZ': Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))),
    'XY': Matrix.Identity(4),
}


def plate(outline, t=.004, at=0., plane='YZ', mat='steel', bv=.0008, holes=(), rnd=0., m=None, res=0, name='plate'):
    """2D outline (with holes) extruded to thickness t, centred on `at` along the plane normal."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    bv = min(bv, t * .45)
    cu.extrude = t / 2 - bv
    cu.bevel_depth = bv
    cu.bevel_resolution = max(0, res - 1) if bv else 0
    if rnd:
        outline = round_poly(outline, rnd)
    for loop in [outline] + [list(h) for h in holes]:
        s = cu.splines.new('POLY')
        s.points.add(len(loop) - 1)
        for i, p in enumerate(loop):
            s.points[i].co = (p[0], p[1], 0, 1)
        s.use_cyclic_u = True
    tmp = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    me.materials.clear()
    ob = link(me, name, mat)
    ob.data.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if m is not None:
        xf(ob, m)
    else:
        T = PLANES[plane]
        nrm = T.to_3x3() @ V((0, 0, 1))
        s = 1 if plane != 'XZ' else -1
        xf(ob, Matrix.Translation(nrm * at * s) @ T)
    fix_normals(ob)
    return ob


_fonts = {}


def text(s, size=.05, depth=.003, mat='white', m=None, font='CooperHewitt-HeavyItalic', align_x='CENTER', bv=0., res=3, spacing=1.):
    """Extruded lettering lying in XY, facing +Z, before m is applied."""
    cu = bpy.data.curves.new('text', 'FONT')
    p = os.path.join(FONTS, font + '.otf')
    if p not in _fonts or _fonts[p] not in list(bpy.data.fonts):
        _fonts[p] = bpy.data.fonts.load(p)
    cu.font = _fonts[p]
    cu.body = s
    cu.size = size
    cu.extrude = depth / 2
    cu.bevel_depth = bv
    cu.resolution_u = res
    cu.align_x = align_x
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    tmp = bpy.data.objects.new('text', cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    me.materials.clear()
    ob = link(me, 'text', mat)
    if m is not None:
        xf(ob, m)
    return ob


def bolt(p, nrm, r=.005, h=.004, mat='steel', washer=True):
    p, nrm = V(p), V(nrm).normalized()
    a = lathe([(0, r * 1.55), (h * .3, r * 1.45), (h * .3, r), (h, r * .92), (h, 0)] if washer
              else [(0, r), (h, r * .92), (h, 0)], 6, mat, p, nrm, smooth=False, name='bolt')
    return a


def coil(a, b, r, wire, turns, mat='red_ano', segs=7, per=14):
    a, b = V(a), V(b)
    R = align(b - a)
    L = (b - a).length
    pts = []
    n = int(turns * per)
    for i in range(n + 1):
        t = 2 * pi * i / per
        pts.append(a + R.to_3x3() @ V((r * cos(t), r * sin(t), L * i / n)))
    return sweep(pts, wire, mat, segs, n=0)


def superring(cx, cz, hw, hh, e=2.4, n=16, y=0., top=None, bot=None, start=pi / 2):
    """Closed superellipse in the XZ plane at a given Y.  top / bot override the exponent."""
    out = []
    for i in range(n):
        a = start + 2 * pi * i / n
        c, s = cos(a), sin(a)
        ee = (top if s >= 0 else bot) or e
        out.append(V((cx + hw * math.copysign(abs(c) ** (2 / ee), c), y, cz + hh * math.copysign(abs(s) ** (2 / ee), s))))
    return out


# ------------------------------------------------------------------ projecting detail onto finished surfaces
class Surf:
    """Ray target made from whatever is already in the scene."""

    def __init__(self, obs=None):
        dg = bpy.context.evaluated_depsgraph_get()
        verts, polys = [], []
        for o in obs or [o for o in bpy.context.scene.objects if o.type == 'MESH']:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            b = len(verts)
            verts += [o.matrix_world @ v.co for v in me.vertices]
            polys += [tuple(b + i for i in p.vertices) for p in me.polygons]
            e.to_mesh_clear()
        self.t = BVHTree.FromPolygons(verts, polys)

    def hit(self, p, d, off=.0012, far=60.):
        d = V(d).normalized()
        h = self.t.ray_cast(V(p) - d * 3, d, far)
        if h[0] is None:
            return None
        n = h[1] if h[1].dot(d) < 0 else -h[1]
        return h[0] + n * off


def _wrap(ob, surf, d, off):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    dead, last = [], None
    for v in bm.verts:
        q = surf.hit(v.co, d, off)
        if q is None:
            dead.append(v)
        else:
            v.co = q
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='VERTS')
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(V(d)) > 0:
            f.normal_flip()
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _grid(ob, cell, axes):
    """Slice flat artwork so it can bend over a curved panel."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for ax in axes:
        lo = min(v.co[ax] for v in bm.verts)
        hi = max(v.co[ax] for v in bm.verts)
        k = int((hi - lo) / cell)
        nrm = V((0, 0, 0))
        nrm[ax] = 1
        for i in range(1, k + 1):
            c = V((0, 0, 0))
            c[ax] = lo + (hi - lo) * i / (k + 1)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=c, plane_no=nrm)
    bm.to_mesh(ob.data)
    bm.free()


def wrap_text(surf, s, size, c, side, mat='paint_c', lean=0., slope=0., off=.0012, font='CooperHewitt-HeavyItalic', cell=.03, spacing=1.):
    """Lettering that hugs a flank.  c = (y, z), side = +1 right / -1 left, slope in degrees."""
    ob = text(s, size, 0, mat, None, font, res=2, spacing=spacing)
    m = Matrix.Translation((side * 1.0, c[0], c[1])) @ Matrix((V((0, side, 0)), V((0, 0, 1)), V((side, 0, 0)))).transposed().to_4x4() @ Matrix.Rotation(rad(slope), 4, 'Z')
    xf(ob, m)
    _grid(ob, cell, (1, 2))
    return _wrap(ob, surf, (-side, 0, 0), off)


def wrap_back(surf, s, size, c, mat, off=.0016, font='CooperHewitt-Heavy', cell=.022, spacing=1., slant=0.):
    """Lettering across a rider's back.  c = (x, z)."""
    ob = text(s, size, 0, mat, None, font, res=2, spacing=spacing)
    if slant:
        for v in ob.data.vertices:
            v.co.x += v.co.y * slant
    xf(ob, Matrix.Translation((c[0], -1.0, c[1])) @ Matrix.Rotation(rad(90), 4, 'X'))
    _grid(ob, cell, (0, 2))
    return _wrap(ob, surf, (0, 1, 0), off)


def wrap_poly(surf, outline, d, mat, cell=.025, off=.0010, plane='YZ', at=1.0):
    """Flat artwork projected along d onto the bodywork."""
    ob = plate(outline, .0, 0, 'XY', mat, 0)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    seen, extra = set(), []
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen:
            extra.append(f)
        seen.add(key)
    bmesh.ops.delete(bm, geom=extra, context='FACES')
    bm.to_mesh(ob.data)
    bm.free()
    xf(ob, Matrix.Translation(-V(d).normalized() * at) @ PLANES[plane])
    _grid(ob, cell, {'YZ': (1, 2), 'XZ': (0, 2), 'XY': (0, 1)}[plane])
    return _wrap(ob, surf, d, off)


def surf_beam(surf, pts, d, r, mat, flat=None, off=.001, n=6, segs=8):
    """A bead (light blade, trim line) lying on the surface."""
    P = [surf.hit(p, d, off) for p in catmull(pts, n)]
    P = [p for p in P if p is not None]
    return sweep(P, r, mat, segs, 0, flat=flat)


# ------------------------------------------------------------------ assembly
def new_objects(before):
    return [o for o in bpy.context.scene.objects if o not in before]


class Part:
    """with Part('Body') as p: ...  collects everything built inside the block."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.before = set(bpy.context.scene.objects)
        return self

    def __exit__(self, *a):
        self.obs = [o for o in bpy.context.scene.objects if o not in self.before and o.type == 'MESH']


def join(obs, name, smooth_angle=32, weighted=True):
    for o in obs:
        apply(o)
    obs = [o for o in obs if len(o.data.polygons)]
    names = []
    for o in obs:
        for m in o.data.materials:
            if m and m.name not in names:
                names.append(m.name)
    bm = bmesh.new()
    for o in obs:
        start = len(bm.faces)
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        remap = [names.index(m.name) if m else 0 for m in o.data.materials] or [0]
        for f in bm.faces[start:]:
            f.material_index = remap[min(f.material_index, len(remap) - 1)]
        me = o.data
        bpy.data.objects.remove(o)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for n in names:
        me.materials.append(M(n))
    ob = link(me, name, None)
    ob.name = name
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if smooth_angle:
        me.set_sharp_from_angle(angle=rad(smooth_angle))
    if weighted:
        m = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
        m.keep_sharp = True
        m.weight = 60
        apply(ob)
    return ob


_dirs = None


def hemi(n=28):
    global _dirs
    if _dirs is None or len(_dirs) != n:
        d = []
        g = pi * (3 - sqrt(5))
        for i in range(n):
            u = (i + .5) / n
            r = sqrt(u)
            d.append((r * cos(g * i), r * sin(g * i), sqrt(1 - u)))
        _dirs = d
    return _dirs


def bake(obs, dist=.22, rays=28, strength=1.15, ground=None, floor_ao=0., tint=None):
    """Write colour, material parameters, ambient occlusion and edge wear onto the vertices."""
    verts, polys = [], []
    for o in obs:
        b = len(verts)
        mw = o.matrix_world
        verts += [mw @ v.co for v in o.data.vertices]
        polys += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    if ground is not None:
        b = len(verts)
        verts += [V((-20, -20, ground)), V((20, -20, ground)), V((20, 20, ground)), V((-20, 20, ground))]
        polys.append((b, b + 1, b + 2, b + 3))
    tree = BVHTree.FromPolygons(verts, polys)
    D = hemi(rays)
    for o in obs:
        me = o.data
        mw = o.matrix_world
        rot = mw.to_3x3()
        ao = np.ones(len(me.vertices))
        for i, v in enumerate(me.vertices):
            n = (rot @ v.normal).normalized()
            p = mw @ v.co + n * .0012
            z = n
            x = z.orthogonal().normalized()
            y = z.cross(x)
            occ = 0.
            for dx, dy, dz in D:
                h = tree.ray_cast(p, x * dx + y * dy + z * dz, dist)
                if h[0] is not None:
                    occ += (1 - h[3] / dist) ** .7
            ao[i] = max(0., 1 - strength * occ / len(D))
        # edge wear: how convex the surface is around each vertex
        bm = bmesh.new()
        bm.from_mesh(me)
        wear = np.zeros(len(me.vertices))
        for v in bm.verts:
            s, c = 0., 0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    a = e.calc_face_angle_signed(0)
                    s += a
                    c += 1
            if c:
                wear[v.index] = max(0, min(1, s / c * 1.6))
        bm.free()
        write_attrs(o, ao, wear, tint)


def write_attrs(o, ao=None, wear=None, tint=None):
    me = o.data
    nl = len(me.loops)
    lv = np.zeros(nl, dtype=np.int32)
    me.loops.foreach_get('vertex_index', lv)
    ao = np.ones(len(me.vertices)) if ao is None else ao
    wear = np.zeros(len(me.vertices)) if wear is None else wear
    lm = np.zeros(nl, dtype=np.int32)
    for p in me.polygons:
        lm[p.loop_start:p.loop_start + p.loop_total] = p.material_index
    info = []
    for m in me.materials:
        hx, met, rough, emit, ch = PAL[m.name.split('.')[0]]
        info.append((*hexrgb(hx), rough, met if not emit else 2 + emit, ch))
    info = np.array(info or [(1, 1, 1, .5, 0, 0)])
    L = info[lm]
    col = np.ones((nl, 4), dtype=np.float32)
    col[:, :3] = L[:, :3]
    if tint is not None:
        col[:, :3] = np.clip(col[:, :3] * tint(o, lv)[:, None], 0, 1)
    col[:, 3] = ao[lv]
    for n in list(me.color_attributes):
        me.color_attributes.remove(n)
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    ca.data.foreach_set('color', col.ravel())
    me.color_attributes.active_color = ca
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    a = me.uv_layers.new(name='surface')
    uv = np.stack([L[:, 3], 1 - L[:, 4]], 1).astype(np.float32)   # glTF flips V, so store 1-v
    a.data.foreach_set('uv', uv.ravel())
    b = me.uv_layers.new(name='paint')
    uv = np.stack([L[:, 5], 1 - wear[lv]], 1).astype(np.float32)
    rm = me.attributes.get('room')
    if rm:       # window panes say where they are in the room behind them instead, see props.py
        R = np.empty(len(me.vertices) * 3, dtype=np.float32)
        rm.data.foreach_get('vector', R)
        R = R.reshape(-1, 3)[lv]
        uv = np.where(R[:, 2:] > .5, np.stack([R[:, 0], 1 - R[:, 1]], 1), uv).astype(np.float32)
        me.attributes.remove(rm)
    b.data.foreach_set('uv', uv.ravel())
    me.update()


def empty(name, loc=(0, 0, 0), parent=None, m=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .05
    bpy.context.scene.collection.objects.link(e)
    e.matrix_world = m if m is not None else Matrix.Translation(V(loc))
    if parent:
        e.parent = parent
        e.matrix_parent_inverse = parent.matrix_world.inverted()
    return e


def pivot(ob, m):
    """Move an object's origin to frame m without moving the geometry."""
    ob.data.transform(m.inverted())
    ob.matrix_world = m
    return ob


def tris(obs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs if o.type == 'MESH')


def export(name, obs=None, single_mat=True, skins=False):
    os.makedirs(MODELS, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0      # no .blend1 copies
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + '.blend'), compress=True)
    obs = obs or list(bpy.context.scene.objects)
    if single_mat:   # the game reads everything off the vertices, so one surface per mesh is enough
        one = bpy.data.materials.get('vcol') or bpy.data.materials.new('vcol')
        glass = bpy.data.materials.get('clear') or bpy.data.materials.new('clear')
        leafm = bpy.data.materials.get('leaf') or bpy.data.materials.new('leaf')
        for o in obs:
            if o.type != 'MESH':
                continue
            nm = [m.name if m else '' for m in o.data.materials]
            idx = np.zeros(len(o.data.polygons), dtype=np.int32)
            o.data.polygons.foreach_get('material_index', idx)
            kind = np.array([1 if n.startswith('clear_') else 2 if n.startswith('leaf_') else 0 for n in nm] or [0])[idx]
            used = sorted(set(kind.tolist()))
            o.data.materials.clear()
            for u in used:
                o.data.materials.append((one, glass, leafm)[u])
            o.data.polygons.foreach_set('material_index', np.array([used.index(k) for k in kind], dtype=np.int32))
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, name + '.glb'), export_format='GLB', use_selection=True,
        export_yup=True, export_apply=not skins, export_materials='EXPORT', export_vertex_color='ACTIVE',
        export_all_vertex_colors=True, export_normals=True, export_tangents=False, export_texcoords=True,
        export_animations=False, export_skins=skins, export_morph=False, export_lights=False, export_cameras=False)
    tidy(os.path.join(MODELS, name + '.glb'))
    kb = os.path.getsize(os.path.join(MODELS, name + '.glb')) / 1024
    print(f'EXPORT {name}: {tris(obs)} tris, {kb:.0f} KB')


def tidy(path):
    """Rounds off what nobody can see, so the game downloads in half the size: places to 1 mm on roads and 0.12 mm on
    models, surface numbers to 1/256, normals to about a tenth of a degree.  Neighbouring chunks still meet exactly."""
    import struct
    d = open(path, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + n])
    b = bytearray(d[28 + n:])
    road = os.path.basename(path).startswith('t_')
    seen = set()
    for m in j['meshes']:
        for p in m['primitives']:
            for k, a in p['attributes'].items():
                A = j['accessors'][a]
                if a in seen or A['componentType'] != 5126 or k.split('_')[0] not in ('POSITION', 'NORMAL', 'TEXCOORD'):
                    continue
                seen.add(a)
                c = int(A['type'][3])
                o = j['bufferViews'][A['bufferView']].get('byteOffset', 0) + A.get('byteOffset', 0)
                v = np.frombuffer(bytes(b[o:o + A['count'] * c * 4]), np.float32).reshape(-1, c).astype(np.float64)
                if k == 'NORMAL':
                    q = 1023. if road else 2047.
                    v = v / np.maximum(np.abs(v).sum(1, keepdims=True), 1e-9)
                    e = np.where(v[:, 2:] >= 0, v[:, :2], (1 - np.abs(v[:, 1::-1])) * np.where(v[:, :2] >= 0, 1, -1))
                    e = (np.round((e * .5 + .5) * q) / q + .5 / 65535).clip(0, 1) * 2 - 1
                    z = 1 - np.abs(e).sum(1)
                    t = np.maximum(-z, 0)[:, None]
                    v = np.column_stack([e - np.where(e >= 0, t, -t), z])
                    v /= np.linalg.norm(v, axis=1, keepdims=True)
                else:
                    g = (1024. if road else 8192.) if k == 'POSITION' else (1024. if m['name'].startswith('R_') else 256.)
                    v = np.round(v * g) / g + 0.
                    if k == 'POSITION':
                        A['min'], A['max'] = v.min(0).tolist(), v.max(0).tolist()
                b[o:o + A['count'] * c * 4] = v.astype(np.float32).tobytes()
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(js) + len(b), len(js), 0x4E4F534A) + js + struct.pack('<II', len(b), 0x004E4942) + bytes(b))


# ------------------------------------------------------------------ preview renders
def studio(ground=True, col=(.32, .33, .35), sky=.55):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    mp = nt.nodes.new('ShaderNodeMapRange')
    mp.inputs[1].default_value = -1
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs[2], mp.inputs[0])
    nt.links.new(mp.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].color = (.05, .05, .055, 1)
    e[1].color = (.55, .66, .85, 1)
    for pos, c in ((.49, (.10, .09, .085, 1)), (.51, (.95, .72, .50, 1)), (.62, (.50, .55, .66, 1))):
        k = e.new(pos)
        k.color = c
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = sky
    for loc, en, size, c in (((3.2, -2.6, 3.4), 320, 1.6, (1, .86, .70)), ((-3.4, 1.8, 2.6), 170, 2.4, (.62, .76, 1)),
                             ((.4, 4, 2.2), 150, 1.2, (1, .95, .9)), ((0, -.2, 4.5), 120, 3.5, (1, 1, 1))):
        l = bpy.data.lights.new('a', 'AREA')
        l.energy = en
        l.size = size
        l.color = c
        o = bpy.data.objects.new('a', l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (V((0, 0, .5)) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ground:
        g = raw([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], None, name='ground')
        m = bpy.data.materials.new('ground')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Roughness'].default_value = .55
        g.data.materials.append(m)


def shot(path, eye, target=(0, 0, .55), lens=50, res=(1100, 720), samples=24):
    sc = bpy.context.scene
    cam = bpy.data.objects.get('cam')
    if not cam:
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = lens
    cam.data.clip_end = 3000
    cam.location = eye
    cam.rotation_euler = (V(target) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_raytracing = True
    sc.eevee.use_shadows = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    bpy.ops.render.render(write_still=True)
