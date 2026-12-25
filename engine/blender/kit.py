"""Procedural geometry kit. Everything is built from soft, bevelled primitives so
characters, props and stages share one 'handmade miniature' look."""
import math, bpy, numpy as np
from mathutils import Matrix, Euler, Vector

_MATS = {}

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]

def mat(color, rough=.55, metal=0., emit=0., alpha=1., coat=0.):
    """Shared, deduplicated material. Name encodes its recipe."""
    key = f"m_{color.lstrip('#').lower()}_{int(rough*100)}_{int(metal*100)}_{int(emit*10)}_{int(alpha*100)}"
    m = bpy.data.materials.get(key)
    if m: return m
    m = bpy.data.materials.new(key); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = srgb(color)
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    m.diffuse_color = (*c, 1)
    return m

def grid_faces(nu, nv, wrap_u=True):
    f = []; r = nu if wrap_u else nu-1
    for j in range(nv-1):
        for i in range(r):
            a, b = j*nu+i, j*nu+(i+1) % nu
            f.append((a, b, b+nu, a+nu))
    return f

def lathe(profile, n=28, power=2.0, depth=1.0):
    """profile: [(r,z)...] bottom to top. power>2 squares the cross-section."""
    v = []
    for r, z in profile:
        for i in range(n):
            a = 2*math.pi*i/n; c, s = math.cos(a), math.sin(a)
            k = (abs(c)**power+abs(s)**power)**(-1/power)
            v.append((r*k*c, r*k*s*depth, z))
    f = grid_faces(n, len(profile)); m = len(v)
    v += [(0, 0, profile[0][1]), (0, 0, profile[-1][1])]
    t = (len(profile)-1)*n
    for i in range(n):
        f.append((m, (i+1) % n, i)); f.append((m+1, t+i, t+(i+1) % n))
    return np.array(v, float), f

def sphere(r=1, n=24, m=14):
    return lathe([(r*math.sin(math.pi*(j+.0001)/m) if 0 < j < m else r*.02, -r*math.cos(math.pi*j/m)) for j in range(m+1)], n)

def cyl(r, h, b=.02, r2=None, n=24):
    r2 = r if r2 is None else r2; b = min(b, h/2.01, r*.95, max(r2, .001)*.95 if r2 > .001 else b)
    p = [(r-b, 0), (r-b*.3, b*.12), (r, b)]
    q = [(r2, h-b), (r2-b*.3, h-b*.12), (max(r2-b, .001), h)]
    return lathe([(max(.001, r-b)*.98, 0)]+p[1:]+[(r+(r2-r)*k/3, b+(h-2*b)*k/3) for k in (1, 2)]+q, n)

def box(x, y, z, b=.03, k=2):
    """Rounded box centred in x,y with its base at z=0."""
    h = np.array([x, y, z])/2; b = min(b, *(h*.98)); V = []; F = []
    t = [math.tan((i/k)*math.pi/4) for i in range(k+1)]
    ax = [-1]+[None]; seg = [-(1-0)]
    def coords(H):
        inner = H-b; out = [(-inner, -1+0*i) for i in range(0)]
        s = [(-inner, -(tt)) for tt in reversed(t)]+[(inner, tt) for tt in t]
        return s  # (inner position, corner offset in units of b)
    for a in range(3):
        u, w = (a+1) % 3, (a+2) % 3; cu, cw = coords(h[u]), coords(h[w])
        for sg in (-1, 1):
            base = len(V)
            for iw, ow in cw:
                for iu, ou in cu:
                    d = np.zeros(3); d[a] = sg; d[u] = ou; d[w] = ow; d /= np.linalg.norm(d)
                    c = np.zeros(3); c[a] = sg*(h[a]-b); c[u] = iu; c[w] = iw
                    V.append(c+d*b)
            N = len(cu)
            for j in range(len(cw)-1):
                for i in range(N-1):
                    q = (base+j*N+i, base+j*N+i+1, base+(j+1)*N+i+1, base+(j+1)*N+i)
                    F.append(q if sg > 0 else q[::-1])
    V = np.array(V); V[:, 2] += h[2]
    return V, F

def tube(path, r, n=12, closed=False, taper=None):
    P = [np.array(p, float) for p in path]; V = []; N = len(P)
    up = np.array([0, 1., 0])
    for i, p in enumerate(P):
        a = P[(i-1) % N] if closed else P[max(i-1, 0)]; b = P[(i+1) % N] if closed else P[min(i+1, N-1)]
        t = b-a; t /= np.linalg.norm(t)+1e-9
        s = np.cross(t, up); 
        if np.linalg.norm(s) < 1e-3: s = np.cross(t, [1., 0, 0])
        s /= np.linalg.norm(s); w = np.cross(s, t); up = w
        rr = r*(taper(i/(N-1)) if taper else 1)
        V += [p+rr*(math.cos(2*math.pi*j/n)*s+math.sin(2*math.pi*j/n)*w) for j in range(n)]
    F = [tuple(reversed(q)) for q in grid_faces(n, N)]
    if closed:
        for i in range(n): F.append(((N-1)*n+(i+1) % n, (N-1)*n+i, i, (i+1) % n))
    else:
        m = len(V); V += [P[0], P[-1]]
        for i in range(n): F.append((m, i, (i+1) % n)); F.append((m+1, (N-1)*n+(i+1) % n, (N-1)*n+i))
    return np.array(V), F

def torus(R, r, n=28, m=10):
    return tube([(R*math.cos(2*math.pi*i/n), R*math.sin(2*math.pi*i/n), 0) for i in range(n)], r, m, closed=True)

def capsule(r, h, n=16):
    """Length h (including caps), base at z=0."""
    k = 5; p = [(max(r*math.sin(a), .001), r-r*math.cos(a)) for a in [math.pi/2*i/k for i in range(k+1)]]
    q = [(x, h-z) for x, z in reversed(p)]
    return lathe(p+q, n)

def extrude(pts, d, b=.0):
    """Extrude a 2D outline (x,z) by depth d along y (convex or star-shaped)."""
    n = len(pts); V = []; c = np.mean(pts, axis=0); F = []
    rings = [(-d/2, 1-b), (-d/2+b*.6, 1), (d/2-b*.6, 1), (d/2, 1-b)] if b else [(-d/2, 1), (d/2, 1)]
    for y, s in rings: V += [(c[0]+(x-c[0])*s, y, c[1]+(z-c[1])*s) for x, z in pts]
    for j in range(len(rings)-1):
        for i in range(n): F.append((j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i))
    m = len(V); V += [(c[0], -d/2, c[1]), (c[0], d/2, c[1])]; t = (len(rings)-1)*n
    for i in range(n): F.append((m, (i+1) % n, i)); F.append((m+1, t+i, t+(i+1) % n))
    return np.array(V), F

def star_pts(R, r, n=5): return [((R if i % 2 == 0 else r)*math.sin(math.pi*i/n), (R if i % 2 == 0 else r)*math.cos(math.pi*i/n)) for i in range(2*n)]
def heart_pts(s, n=28): return [(s*16*math.sin(a)**3/17, s*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))/17) for a in [2*math.pi*i/n for i in range(n)]]

class Mesh:
    """Accumulates primitives into one multi-material (optionally skinned) mesh."""
    def __init__(s, name): s.name, s.V, s.F, s.M, s.mats, s.W = name, [], [], [], [], []
    def add(s, prim, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, w=None, fn=None):
        v, f = prim; v = np.array(v, float)
        if fn: v = np.array([fn(p) for p in v])
        sc = np.array(scale if hasattr(scale, '__len__') else (scale,)*3, float); v = v*sc
        R = np.array(Euler([math.radians(a) for a in rot]).to_matrix()); v = v@R.T+np.array(loc)
        flip = np.prod(sc) < 0; o = sum(len(x) for x in s.V)
        if isinstance(m, str): m = mat(m)
        if m not in s.mats: s.mats.append(m)
        k = s.mats.index(m)
        s.V.append(v); s.F += [tuple(i+o for i in (reversed(q) if flip else q)) for q in f]; s.M += [k]*len(f)
        s.W += [w(p) if callable(w) else {w: 1.} if w else {} for p in v]
        return s
    def verts(s): return np.concatenate(s.V) if s.V else np.zeros((0, 3))
    def build(s, parent=None):
        me = bpy.data.meshes.new(s.name); me.from_pydata(s.verts().tolist(), [], s.F); me.validate(clean_customdata=False)
        for m in s.mats: me.materials.append(m)
        if len(me.polygons) == len(s.M): me.polygons.foreach_set('material_index', s.M)
        me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.update()
        ob = bpy.data.objects.new(s.name, me); bpy.context.collection.objects.link(ob)
        if any(s.W):
            g = {}
            for i, w in enumerate(s.W):
                for b, x in w.items():
                    if x > .001: g.setdefault(b, []).append((i, x))
            for b, L in g.items():
                vg = ob.vertex_groups.new(name=b)
                for i, x in L: vg.add([i], x, 'REPLACE')
        if parent: ob.parent = parent
        return ob

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import addon_utils
    for a in ('cycles', 'io_scene_gltf2'): addon_utils.enable(a)

def export_glb(path, objs):
    for o in bpy.context.scene.objects: o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=False,
        export_animations=False, export_morph=True, export_morph_normal=False, export_skins=True, export_apply=False, export_def_bones=False)
