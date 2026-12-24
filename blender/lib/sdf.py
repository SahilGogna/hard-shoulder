"""Signed distance sculpting: numpy fields meshed with OpenVDB, then given exact normals from the field gradient."""
from kit import *
import openvdb as vdb


def _a(v):
    return np.array(v, dtype=np.float32)


def cone(a, b, r1, r2):
    a, b = _a(a), _a(b)
    ab = b - a
    L = float(ab @ ab)

    def f(p):
        t = np.clip(((p - a) @ ab) / L, 0, 1)
        return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (r1 + (r2 - r1) * t)
    return f


def path(pts, radii):
    """Union of cones along a polyline."""
    fs = [cone(pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)]
    return lambda p: np.min([f(p) for f in fs], axis=0)


def ell(c, r, R=None):
    c, r = _a(c), _a(r)
    M3 = None if R is None else np.array(R.to_3x3(), dtype=np.float32)

    def f(p):
        q = p - c
        if M3 is not None:
            q = q @ M3
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1) + 1e-6
        return k0 * (k0 - 1) / k1
    return f


def rbox(c, h, r=.01, R=None):
    c, h = _a(c), _a(h)
    M3 = None if R is None else np.array(R.to_3x3(), dtype=np.float32)

    def f(p):
        q = p - c
        if M3 is not None:
            q = q @ M3
        q = np.abs(q) - h + r
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - r
    return f


def plane(c, n):
    """Negative on the side opposite to n."""
    c, n = _a(c), _a(V(n).normalized())
    return lambda p: (p - c) @ n


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def blend(k, *fs):
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            if isinstance(g, tuple):
                d = smin(d, g[1](p), g[0])
            else:
                d = smin(d, g(p), k)
        return d
    return f


def both(f):
    """Evaluate a right-hand field on both sides."""
    def g(p):
        q = p.copy()
        q[:, 0] = np.abs(q[:, 0])
        return f(q)
    return g


def noise3(p, f, seed=0):
    rs = np.random.RandomState(seed)
    s = 0
    for k in range(4):
        d = rs.normal(size=3).astype(np.float32)
        d /= np.linalg.norm(d)
        s = s + np.sin((p @ d) * f * (1 + .37 * k) + rs.uniform(0, 6.28))
    return s / 4


def folds(c, axis, R, amp, lam, seed=0, inner=None):
    """Creases bunching round a joint: sharp valleys, soft ridges."""
    c, ax = _a(c), _a(V(axis).normalized())
    inn = None if inner is None else _a(V(inner).normalized())

    def f(p):
        q = p - c
        s = q @ ax
        r = np.linalg.norm(q, axis=1)
        e = np.exp(-(r / R) ** 2)
        if inn is not None:
            e = e * np.clip(.45 + .75 * (q @ inn) / (r + 1e-5), .08, 1.2)
        ph = pi * s / lam + 1.3 * noise3(p, 26, seed) + .8 * noise3(p, 11, seed + 5)
        return amp * e * (1 - 1.9 * np.abs(np.sin(ph)) ** .55)
    return f


def displaced(f, *ds):
    return lambda p: f(p) - sum(d(p) for d in ds)


def _grad(f, co, e):
    I = np.eye(3, dtype=np.float32) * e
    return np.stack([f(co + I[k]) - f(co - I[k]) for k in range(3)], 1) / (2 * e)


def sculpt(f, lo, hi, vox, mat, target=None, name='sdf', keep=None, edge=None):
    """Mesh the zero set of f.  keep(points, normals) -> bool mask removes hidden faces."""
    lo, hi = np.array(lo, dtype=np.float32), np.array(hi, dtype=np.float32)
    n = np.ceil((hi - lo) / vox).astype(int) + 1
    ax = [lo[i] + vox * np.arange(n[i], dtype=np.float32) for i in range(3)]
    out = np.empty(tuple(n), dtype=np.float32)
    YY, ZZ = np.meshgrid(ax[1], ax[2], indexing='ij')
    flat = np.stack([np.zeros(YY.size, np.float32), YY.ravel(), ZZ.ravel()], 1)
    step = max(1, int(400000 / flat.shape[0]))
    for i in range(0, n[0], step):
        xs = ax[0][i:i + step]
        P = np.repeat(flat[None], len(xs), 0).copy()
        P[:, :, 0] = xs[:, None]
        out[i:i + step] = f(P.reshape(-1, 3)).reshape(len(xs), n[1], n[2])
    g = vdb.FloatGrid(1.0)
    g.copyFromArray(np.clip(out / vox, -3, 3))
    pts, quads = g.convertToQuads(isovalue=0.)
    pts = pts * vox + lo
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts.tolist(), [], quads.tolist())
    me.update()
    ob = link(me, name, mat)
    fix_normals(ob)
    if keep is not None:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        C = np.array([fa.calc_center_median() for fa in bm.faces], dtype=np.float32)
        N = np.array([fa.normal for fa in bm.faces], dtype=np.float32)
        ok = keep(C, N)
        bmesh.ops.delete(bm, geom=[fa for fa, k in zip(bm.faces, ok) if not k], context='FACES')
        bm.to_mesh(ob.data)
        bm.free()
    if target:
        t = tris([ob])
        if t > target:
            m = ob.modifiers.new('dec', 'DECIMATE')
            m.ratio = target / t
            m.use_collapse_triangulate = True
            apply(ob)
    # exact normals from the field
    me = ob.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    if edge is not None:   # pull panel borders onto the exact seam line
        surf_f, reg_f = edge
        near = (np.abs(reg_f(co)) < vox * 1.15) & (surf_f(co) > -vox * 1.0)
        for _ in range(4):
            q = co[near]
            if not len(q):
                break
            for g in (reg_f, surf_f):
                G = _grad(g, q, vox * .3)
                q = q - G * (g(q) / ((G * G).sum(1) + 1e-6))[:, None] * .95
            mv = q - co[near]
            L = np.linalg.norm(mv, axis=1, keepdims=True)
            co[near] += mv * np.minimum(1, vox * 1.1 / (L + 1e-9))
        me.vertices.foreach_set('co', co.ravel())
        f_n = surf_f
    else:
        f_n = f
    e = vox * .55
    G = _grad(f_n, co, e)
    G /= np.linalg.norm(G, axis=1)[:, None] + 1e-9
    at = me.attributes.new('sdf_n', 'FLOAT_VECTOR', 'POINT')
    at.data.foreach_set('vector', G.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return ob


def tag(ob, piece):
    """Remember which group of bones may move this piece (survives joining)."""
    apply(ob)
    me = ob.data
    if 'piece' not in me.attributes:
        me.attributes.new('piece', 'INT', 'POINT')
    me.attributes['piece'].data.foreach_set('value', [piece] * len(me.vertices))
    return ob


def join_sculpt(obs, name, angle=40):
    """Join, then put the field normals back on every sculpted vertex."""
    for o in obs:
        apply(o)
        for nm, ty in (('sdf_n', 'FLOAT_VECTOR'), ('piece', 'INT')):
            if nm not in o.data.attributes:
                o.data.attributes.new(nm, ty, 'POINT')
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
    L = N[lv]
    has = np.linalg.norm(L, axis=1) > .5
    # faces that were flipped relative to the field keep their own normal
    has &= (L * cn).sum(1) > -.2
    cn[has] = L[has]
    me.normals_split_custom_set(cn.tolist())
    me.attributes.remove(me.attributes['sdf_n'])
    return ob
