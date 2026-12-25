"""Ten original characters on one semantic skeleton. Every bone rests with identity
orientation, so baked transforms from the core apply 1:1 in Blender and glTF."""
import json, math, os, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from kit import *
DATA = os.path.join(os.path.dirname(__file__), '..', 'data')
SPEC = json.load(open(os.path.join(DATA, 'characters.json')))
DARK, WHITE = '#2A1B2E', '#FFFDF7'
MOUTH_KEYS = ['smile', 'frown', 'open', 'wide', 'narrow', 'smirk']

def ss(a, b, x): t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)
def smooth(p, n=3):
    """Catmull-Rom refine a lathe profile so silhouettes are soft."""
    out = []
    for i in range(len(p)-1):
        a, b, c, d = p[max(i-1, 0)], p[i], p[i+1], p[min(i+2, len(p)-1)]
        for k in range(n):
            t = k/n; out.append(tuple(max(.001 if j == 0 else -9, .5*((2*b[j])+(-a[j]+c[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(-a[j]+3*b[j]-3*c[j]+d[j])*t**3)) for j in (0, 1)))
    return out+[p[-1]]

class Rig:
    def __init__(s, cid):
        s.id, s.c = cid, SPEC[cid]; s.B = {}; s.m = Mesh(cid+'_skin'); c = s.c
        s.bone('root', None, (0, 0, 0)); s.bone('body', 'root', (0, 0, c['hipZ']))
        s.bone('spine', 'body', (0, 0, c['spineZ'])); s.bone('head', 'spine', (0, 0, c['headZ']))
    def bone(s, n, p, loc): s.B[n] = (p, tuple(float(x) for x in loc))
    def w(s, p):
        c = s.c; z = p[2]; d = (c['headZ']-c['spineZ'])*.6
        a = ss(c['spineZ']-d, c['spineZ']+d, z); b = ss(c['headZ']-d, c['headZ']+d, z)
        return {'body': 1-a, 'spine': a*(1-b), 'head': a*b}
    def freeze(s):
        """Raycast target for everything stuck onto the face."""
        s.bvh = BVHTree.FromPolygons([Vector(v) for v in s.m.verts()], s.m.F)
    def fy(s, x, z):
        h = s.bvh.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))
        return h[0].y if h[0] else 0.
    def limbs(s, arm, hand, leg=None, foot=None, ar=.048, lr=.055, hr=.075, fs=(.095, .15, .075), segs=False, fingers=True):
        c = s.c; X, Z = c['shoulder']; u, f = c['armU'], c['armF']
        for sg, S in ((1, 'L'), (-1, 'R')):
            x = sg*X; s.bone('arm'+S, 'spine', (x, 0, Z)); s.bone('fore'+S, 'arm'+S, (x, 0, Z-u)); s.bone('hand'+S, 'fore'+S, (x, 0, Z-u-f))
            def wa(p, u=u, f=f, Z=Z, S=S):
                k = ss(Z-u+.07, Z-u-.07, p[2]); h = ss(Z-u-f+.05, Z-u-f-.03, p[2]); return {'arm'+S: 1-k, 'fore'+S: k*(1-h), 'hand'+S: k*h}
            s.m.add(tube([(x, 0, Z+.045-(u+f+.045)*(i/20)**1.3) for i in range(21)], ar, 12, taper=lambda t: (1.1-.25*t)*min(1, math.sqrt((t+.004)/.12))), arm, w=wa)
            if segs:
                for i in range(1, 6): s.m.add(torus(ar*1.12, .012, 16, 6), segs, (x, 0, Z-(u+f)*i/6.2), w=wa)
            s.m.add(sphere(hr, 18, 12), hand, (x, 0, Z-u-f-hr*.7), scale=(.8, 1, 1), w='hand'+S)
            if fingers: s.m.add(sphere(hr*.42, 12, 8), hand, (x-sg*.01, -hr*.85, Z-u-f-hr*.35), scale=(.8, 1.2, 1), w='hand'+S)
        L = c['legs']
        if L:
            for sg, S in ((1, 'L'), (-1, 'R')):
                x = sg*L['x']; H = c['hipZ']; s.bone('leg'+S, 'body', (x, 0, H)); s.bone('shin'+S, 'leg'+S, (x, 0, H-L['u'])); s.bone('foot'+S, 'shin'+S, (x, 0, H-L['u']-L['l']))
                def wl(p, H=H, L=L, S=S): k = ss(H-L['u']+.04, H-L['u']-.04, p[2]); return {'leg'+S: 1-k, 'shin'+S: k}
                top = min(.06, H*.4); s.m.add(tube([(x, 0, H+top-(L['u']+L['l']+top)*i/9) for i in range(10)], lr, 12), leg, w=wl)
                fz = H-L['u']-L['l']; s.m.add(sphere(1, 20, 12), foot, (x, -fs[1]*.3, 0), scale=fs, w='foot'+S, fn=lambda p: (p[0], p[1], max(p[2], -.0)*1. if p[2] > 0 else 0))
    def face(s, lid, brow=DARK, iris='#3A2A4D', nose=None, blush=None, mouth_dark='#5A1530', embed=.35, glasses=None):
        c = s.c; e, r = c['eye'], c['eye']['r']; m = s.m
        for sg, S in ((1, 'L'), (-1, 'R')):
            x, z = sg*e['x'], e['z']; y = s.fy(x, z)+r*embed
            s.bone('eye'+S, 'head', (x, y, z)); s.bone('pupil'+S, 'eye'+S, (x, y-r*.93, z)); s.bone('lidU'+S, 'head', (x, y, z)); s.bone('lidD'+S, 'head', (x, y, z))
            m.add(sphere(r, 24, 16), mat(WHITE, .22), (x, y, z), w='eye'+S)
            def cap(ang, rr):  # spherical cap on front of eye
                v, f = lathe([(max(rr*math.sin(a), .0005), rr*math.cos(a)) for a in [ang*(1-i/6) for i in range(7)]], 22); return v, f
            m.add(cap(.74, r*1.012), mat(iris, .25), (x, y, z), (90, 0, 0), w='pupil'+S)
            m.add(cap(.47, r*1.03), mat('#120A18', .15), (x, y, z), (90, 0, 0), w='pupil'+S)
            m.add(sphere(r*.17, 12, 8), mat('#FFFFFF', .2, emit=.6), (x+r*.24, y-r*.945, z+r*.32), scale=(1, .32, 1), w='pupil'+S)
            shell = lathe([(max(r*1.07*math.cos(a), .001), r*1.07*math.sin(a)) for a in [math.pi/2*i/8 for i in range(9)]], 24)
            m.add(shell, lid, (x, y, z), (-64, 0, 0), w='lidU'+S); m.add(shell, lid, (x, y, z), (-135+90, 0, 0), scale=(1, 1, 1), w='lidD'+S, fn=lambda p: (p[0], p[1], p[2])) if False else None
            m.add(shell, lid, (x, y, z), (180+64, 0, 0), w='lidD'+S)
            b = c['brow']; bz = b['z']; by = min(s.fy(x, bz), y-r*.45)-.012; s.bone('brow'+S, 'head', (x, by, bz))
            m.add(tube([(x+sg*b['w']*(t-.0), by+abs(t)*.012, bz+.018*(1-t*t)) for t in (-1, -.6, -.2, .2, .6, 1)], .021, 10, taper=lambda t: .75+.5*math.sin(math.pi*t)), mat(brow, .7), w='brow'+S)
            if blush: 
                bx, bzz = sg*(e['x']+r*.75), c['mouth']['z']+.035; m.add(sphere(1, 16, 8), mat(blush, .8), (bx, s.fy(bx, bzz)+.004, bzz), scale=(.05, .012, .032), w='head')
            if glasses: m.add(torus(r*1.42, .017, 30, 8), glasses, (x, y-r*.55, z), (90, 0, 0), w='head')
        if glasses: m.add(tube([(-.045, y-r*.75, e['z']), (0, y-r*.95, e['z']+.02), (.045, y-r*.75, e['z'])], .015, 8), glasses, w='head')
        if nose: nose(s)
        s.mouth(mouth_dark)
    def mouth(s, dark):
        c = s.c; W, Z = c['mouth']['w'], c['mouth']['z']; DN = min(W*1.05, c['mouth'].get('drop', 9)); n = 21; U = [-1+2*i/(n-1) for i in range(n)]
        def shape(smile=0, frown=0, open=0, wide=0, narrow=0, smirk=0):
            out = []; k = W*(1+.3*wide-.5*narrow)
            def cen(u): return W*(.55*smile*(u*u-.35)-.5*frown*(u*u-.35)+.45*smirk*(max(u, 0)**1.5-.12))
            def put(u, z, off): x = k*u; zz = Z+z; out.append((x, s.fy(x*.98, zz)-off, zz))
            for row in range(5):       # lips + cavity
                for u in U:
                    q = math.sqrt(max(0, 1-u*u)); th = .014+.012*q; up = cen(u)+th+open*W*.28*q; lo = cen(u)-th-open*DN*q**.8
                    put(u, up+(lo-up)*row/4, .008+.004*math.sin(math.pi*row/4))
            for row in range(4):       # tongue
                for u in U:
                    q = math.sqrt(max(0, 1-u*u)); lo = cen(u*.6)-open*DN*.95; hgt = open*W*.5*q
                    out_z = lo+open*W*.05+hgt*row/3*1.0; x = k*u*.6; zz = Z+out_z; out.append((x, s.fy(x, zz)-(.016 if open else -.03), zz))
            for row in range(3):       # teeth
                for u in U:
                    q = math.sqrt(max(0, 1-u*u)); up = cen(u*.72)+open*W*.2*math.sqrt(max(0, 1-(u*.72)**2)); x = k*u*.72; zz = Z+up-open*W*.24*row/2*q**.35; out.append((x, s.fy(x, zz)-(.017 if open else -.03), zz))
            return out
        base = shape(); F = []; M = []; o = 0
        for rows, mi in ((5, 0), (4, 1), (3, 2)):
            for j in range(rows-1):
                for i in range(n-1): 
                    a = o+j*n+i; q = (a, a+n, a+n+1, a+1); F.append(q if mi != 1 else q[::-1]); M.append(mi)
            o += rows*n
        me = bpy.data.meshes.new(s.id+'_mouth'); me.from_pydata(base, [], F)
        for m in (mat(dark, .5), mat('#FF7A8A', .5), mat('#FFFFFF', .3)): me.materials.append(m)
        me.polygons.foreach_set('material_index', M); me.polygons.foreach_set('use_smooth', [True]*len(F)); me.update()
        ob = s.mouth_ob = bpy.data.objects.new(s.id+'_mouth', me); bpy.context.collection.objects.link(ob)
        ob.vertex_groups.new(name='head').add(range(len(base)), 1, 'REPLACE'); ob.shape_key_add(name='Basis')
        for k in MOUTH_KEYS:
            sk = ob.shape_key_add(name=k); sk.value = 0
            for i, v in enumerate(shape(**{k: 1.})): sk.data[i].co = v
    def finish(s):
        ad = bpy.data.armatures.new(s.id); arm = bpy.data.objects.new(s.id, ad); bpy.context.collection.objects.link(arm)
        bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
        for n, (p, l) in s.B.items():
            b = ad.edit_bones.new(n); b.head = l; b.tail = (l[0], l[1]+.05, l[2]); b.roll = 0
            if p: b.parent = ad.edit_bones[p]
        bpy.ops.object.mode_set(mode='OBJECT')
        sk = s.m.build(arm); s.mouth_ob.parent = arm
        for o in (sk, s.mouth_ob): md = o.modifiers.new('rig', 'ARMATURE'); md.object = arm
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        return arm, [arm, sk, s.mouth_ob]

def spl(P, k=5):  # Catmull-Rom through points
    Q = [P[0], *P, P[-1]]; out = []
    for i in range(1, len(Q)-2):
        for j in range(k):
            t = j/k; out.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for a, b, c, d in zip(*Q[i-1:i+3])))
    return out+[P[-1]]

def bobo():
    s = Rig('bobo'); m = s.m; O, T, C = mat('#FF6B1A', .38), mat('#1FA7A0', .4), mat('#FFE9CC', .45); G = mat('#4B5563', .4, .6)
    m.add(box(.5, .4, .36, .1, 3), O, (0, 0, .27), w='body'); m.add(box(.3, .03, .17, .014), C, (0, -.2, .36), w='body')
    for i, c in enumerate(('#E23E3E', '#FFD166', '#1FA7A0')): m.add(sphere(.024, 12, 8), mat(c, .3, emit=.5), (-.085+.085*i, -.225, .48), w='body')
    m.add(tube([(-.09, -.226, .41), (.09, -.226, .41)], .01, 8), G, w='body')
    m.add(cyl(.11, .1, .02), G, (0, 0, .61), w='spine'); m.add(box(.62, .46, .43, .13, 3), O, (0, 0, .68), w='head'); m.add(box(.5, .05, .32, .024, 3), C, (0, -.225, .73), w='head')
    for sg in (1, -1): m.add(cyl(.075, .06, .02), T, (sg*.3, 0, .9), (0, sg*90, 0), w='head'); m.add(cyl(.07, .05, .02), T, (sg*.235, 0, .6), (0, sg*90, 0), w='spine')
    s.bone('extra', 'head', (0, 0, 1.1)); m.add(tube([(0, 0, 1.09+.035*i) for i in range(6)], .013, 8), G, w='extra'); m.add(sphere(.055, 16, 10), mat('#FFD166', .3, emit=1.2), (0, 0, 1.3), w='extra')
    s.freeze(); s.limbs(G, T, G, T, ar=.036, lr=.045, segs=mat('#374151', .5)); s.face(O, brow='#B8430A', iris='#0F766E', embed=.3); return s

def egg(m, prof, mt, s, n=36, **k): m.add(lathe(smooth(prof), n, **k), mt, w=s.w)

def mr_waddle():
    s = Rig('mr_waddle'); m = s.m; N, W = mat('#27365E', .5), mat('#FBF6EA', .6); Or = mat('#FF9F1C', .5)
    egg(m, [(.02, .1), (.24, .115), (.36, .26), (.385, .42), (.34, .62), (.29, .76), (.285, .88), (.24, 1.01), (.12, 1.09), (.01, 1.11)], N, s, n=96)
    # belly + face mask: same profile pushed forward
    m.add(lathe(smooth([(.02, .12), (.2, .14), (.3, .27), (.325, .42), (.28, .6), (.235, .7), (.24, .82), (.215, .93), (.1, 1.0), (.01, 1.01)], 6), 96), W, (0, -.088, 0), w=s.w)
    s.freeze()
    def nose(s): y = s.fy(0, .78); s.m.add(sphere(1, 18, 10), Or, (0, y-.03, .775), scale=(.075, .1, .042), w='head')
    R = mat('#E23E3E', .55); y = s.fy(0, .58)
    m.add(box(.1, .06, .06, .022), R, (0, y-.012, .555), w='spine'); m.add(extrude([(-.03, 0), (.03, 0), (.062, -.2), (0, -.27), (-.062, -.2)], .035, .2), R, (0, y-.032, .56), (-6, 0, 0), w='spine')
    for i in range(3): m.add(tube([(.0, 0, 0), (.02*(i-1), .03, .06), (.05*(i-1), .02, .1)], .016, 8, taper=lambda t: 1-.7*t), N, (0, 0, 1.09), w='head')
    s.limbs(N, N, Or, Or, ar=.06, hr=.07, fs=(.105, .16, .05), lr=.045, fingers=False); s.face(W, brow='#1B2542', iris='#2B4C9B', nose=nose, blush='#F6B7A8'); return s

def potato_pete():
    s = Rig('potato_pete'); m = s.m; P = mat('#D9A05B', .75); D = mat('#A9743A', .8); L = mat('#7A4A21', .6)
    def lump(p): x, y, z = p; k = 1+.035*math.sin(7*x+3*z)+.03*math.sin(9*z+4*y)+.02*math.cos(8*y-5*x); return (x*k+.02*math.sin(5*z), y*k, z)
    m.add(lathe(smooth([(.02, .16), (.22, .17), (.35, .28), (.385, .42), (.37, .56), (.325, .7), (.29, .84), (.2, .96), (.02, 1.0)]), 40, 2, .88), P, w=s.w, fn=lump)
    s.freeze()
    for x, z, r in ((.24, .4, .026), (-.2, .33, .022), (-.27, .62, .02), (.1, .29, .018), (.29, .62, .016)): m.add(sphere(1, 12, 8), D, (x, s.fy(x, z)+.004, z), scale=(r, .012, r*.7), w=s.w)
    # goggles pushed up on forehead
    m.add(torus(.262, .024, 32, 8), L, (0, .02, .945), (-8, 0, 0), scale=(.93, .84, 1), w='head')
    for sg in (1, -1): m.add(cyl(.08, .06, .018), mat('#C9CED6', .25, .8), (sg*.09, -.185, .965), (72, 0, 0), w='head'); m.add(sphere(1, 16, 8), mat('#8EE3F5', .1), (sg*.09, -.245, .984), (72, 0, 0), scale=(.06, .06, .015), w='head')
    s.bone('extra', 'head', (0, 0, .98)); Gn = mat('#5DBB4A', .6)
    m.add(tube([(0, 0, .97), (.01, 0, 1.06), (0, 0, 1.12)], .014, 8), Gn, w='extra')
    for sg in (1, -1): m.add(sphere(1, 14, 8), Gn, (sg*.06, 0, 1.13), (0, -sg*28, 0), scale=(.07, .035, .018), w='extra')
    s.limbs(P, P, P, L, ar=.042, hr=.068, lr=.05); s.face(mat('#C68B47', .75), brow='#5B3716', iris='#5B3A1A'); return s

def zuzu():
    s = Rig('zuzu'); m = s.m; G, V = mat('#7BD15A', .5), mat('#8A5BD6', .5)
    m.add(lathe(smooth([(.02, .24), (.17, .25), (.215, .33), (.19, .44), (.14, .53), (.08, .58)]), 30), V, w=s.w)
    m.add(torus(.205, .02, 30, 8), mat('#FFD166', .4), (0, 0, .33), w='body'); m.add(torus(.12, .03, 26, 8), mat('#C7B2F2', .5), (0, 0, .54), w='spine')
    m.add(lathe(smooth([(.02, .56), (.17, .58), (.29, .68), (.36, .82), (.35, .95), (.27, 1.07), (.12, 1.135), (.01, 1.14)]), 38, 2, .84), G, w='head')
    s.freeze(); m.add(sphere(.045, 16, 10), mat('#FFD166', .3, emit=.5), (0, -.2, .43), w='spine')
    for sg in (1, -1): m.add(sphere(1, 16, 10), G, (sg*.36, .02, .84), (0, sg*25, 0), scale=(.1, .03, .055), w='head')
    s.bone('extra', 'head', (0, 0, 1.1))
    for sg in (1, -1): m.add(tube([(sg*.08, 0, 1.08), (sg*.12, 0, 1.2), (sg*.2, -.01, 1.28)], .015, 8), G, w='extra'); m.add(sphere(.045, 16, 10), mat('#FF7AC6', .3, emit=.6), (sg*.21, -.01, 1.3), w='extra')
    s.limbs(G, G, V, mat('#5B3A9E', .5), ar=.036, hr=.06, lr=.046, fs=(.08, .13, .07)); s.face(mat('#67BB49', .5), brow='#2F6B22', iris='#6A2FA8', blush='#A6E07E', embed=.45); return s

def sir_meow():
    s = Rig('sir_meow'); m = s.m; F, C, St = mat('#F0A23A', .85), mat('#FFF1DB', .85), mat('#C96F1C', .85); P = mat('#6A3FB5', .45)
    def fluff(p): a = math.atan2(p[1], p[0]); k = 1+.018*math.sin(16*a+22*p[2]); return (p[0]*k, p[1]*k, p[2])
    m.add(lathe(smooth([(.02, .1), (.23, .12), (.31, .25), (.29, .4), (.22, .55), (.12, .62)]), 48), F, w=s.w, fn=fluff)
    m.add(lathe(smooth([(.02, .56), (.22, .58), (.34, .69), (.37, .8), (.33, .93), (.22, 1.02), (.02, 1.04)]), 48, 2, .84), F, w='head', fn=fluff)
    m.add(sphere(1, 24, 14), C, (0, -.13, .32), scale=(.19, .2, .2), w=s.w)
    for sg in (1, -1): m.add(sphere(1, 18, 10), C, (sg*.06, -.27, .685), scale=(.095, .08, .062), w='head')
    s.freeze()
    for sg in (1, -1):
        m.add(lathe([(.105, 0), (.085, .07), (.045, .15), (.006, .2)], 18, 2, .55), F, (sg*.2, .0, .97), (0, sg*20, 0), w='head'); m.add(lathe([(.065, 0), (.05, .06), (.025, .11), (.004, .15)], 14, 2, .4), mat('#F7A8A0', .7), (sg*.2, -.035, .985), (0, sg*20, 0), w='head')
        for k in (-1, 0, 1): m.add(tube([(sg*.1, -.32, .69+.015*k), (sg*.25, -.34, .7+.04*k), (sg*.38, -.3, .69+.065*k)], .0055, 6), mat('#FFFFFF', .5), w='head')
    for x in (-.075, 0, .075): m.add(tube([(x*k, s.fy(x*k, z)-.002, z) for k, z in ((1, 1.005), (.95, .985), (.88, .96), (.8, .935), (.72, .91))], .016, 8, taper=lambda t: 1-.6*t), St, w='head')
    m.add(torus(.17, .036, 28, 8), P, (0, 0, .575), scale=(1.1, 1.1, 1), w='spine'); m.add(cyl(.055, .022, .008), mat('#FFD166', .25, .7), (0, -.215, .535), (90, 0, 0), w='spine')
    s.bone('extra', 'body', (0, .25, .2)); m.add(tube([(0, .24, .2), (.08, .38, .2), (.2, .44, .3), (.26, .42, .45), (.2, .4, .56)], .06, 14, taper=lambda t: 1+.25*math.sin(math.pi*t)), F, w='extra'); m.add(sphere(.07, 16, 10), C, (.2, .4, .57), w='extra')
    def nose(s): s.m.add(sphere(1, 14, 8), mat('#E8707A', .4), (0, s.fy(0, .74)-.012, .735), scale=(.034, .025, .024), w='head')
    s.limbs(F, C, F, C, ar=.056, hr=.075, lr=.07, fs=(.1, .15, .07)); s.face(mat('#DE8D28', .85), brow='#8A4510', iris='#3E9B4F', nose=nose, mouth_dark='#6B1D2A'); return s

def boo():
    s = Rig('boo'); m = s.m; W = mat('#D6CCFA', .45, emit=.06)
    def hem(p): 
        a = math.atan2(p[1], p[0]); k = 1-ss(.18, .42, p[2]); return (p[0]*(1+.07*k*math.cos(7*a)), p[1]*(1+.07*k*math.cos(7*a)), p[2]+.05*k*math.cos(7*a))
    m.add(lathe(smooth([(.05, .28), (.2, .22), (.33, .19), (.335, .27), (.315, .42), (.305, .6), (.295, .76), (.25, .9), (.14, .99), (.01, 1.01)]), 42), W, w=s.w, fn=hem)
    s.freeze(); s.bone('extra', 'head', (0, 0, .98)); Pk = mat('#F2A7C3', .5)
    for sg in (1, -1): m.add(sphere(1, 16, 10), Pk, (.16+sg*.065, -.09, .985), (0, sg*18+15, 0), scale=(.065, .035, .045), w='extra')
    m.add(sphere(.027, 12, 8), mat('#E27FA3', .5), (.16, -.1, .985), w='extra')
    s.limbs(W, W, ar=.05, hr=.06, fingers=False); s.face(mat('#BDB0EE', .45), brow='#5E4F9E', iris='#5B4B9A', blush='#F5BBD0'); return s

def captain_crumb():
    s = Rig('captain_crumb'); m = s.m; B = mat('#C98A45', .85); E = mat('#A8692B', .85); Ch = mat('#4A2716', .6); R = mat('#D7263D', .65)
    def crimp(p): a = math.atan2(p[1], p[0]); r = math.hypot(p[0], p[1]); k = 1+.035*ss(.3, .4, r)*math.cos(22*a); return (p[0]*k, p[1]*k, p[2])
    v, f = lathe(smooth([(.02, -.11), (.3, -.105), (.385, -.07), (.41, 0), (.385, .07), (.3, .105), (.02, .11)]), 88); v = np.array([crimp(p) for p in v]); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); v[:, 2] += .58
    m.add((v, f), B, w=s.w); m.add(torus(.33, .012, 44, 6), E, (0, -.107, .58), (90, 0, 0), w=s.w); s.freeze()
    for x, z, r in ((.22, .82, .035), (-.27, .77, .03), (-.24, .47, .036), (.27, .5, .03), (.03, .34, .034), (-.1, .9, .026)): m.add(sphere(1, 12, 8), Ch, (x, s.fy(x, z)-.004, z), scale=(r, .02, r*.9), w=s.w)
    s.bone('extra', 'spine', (0, .1, .85))
    def cape(p): return (p[0]*(1+.35*(1-p[2])), p[1]+.05*math.sin(p[0]*14)*(1-p[2])+.14*(1-p[2]), p[2]*.62+.22)
    N = 14; V = [((i/N-.5)*.62, .13, j/8) for j in range(9) for i in range(N+1)]; Fc = grid_faces(N+1, 9, False); m.add((V+[(a, b+.02, c) for a, b, c in V], Fc+[tuple(reversed([i+len(V) for i in q])) for q in Fc]), R, w='extra', fn=cape)
    for sg in (1, -1): m.add(sphere(.045, 14, 8), mat('#FFD166', .3, .6), (sg*.27, -.06, .83), w='spine')
    m.add(lathe(smooth([(.17, 0), (.175, .03), (.15, .09), (.08, .13), (.01, .14)]), 26), mat('#2C6E9E', .4), (0, 0, .95), (-4, 0, 0), w='head'); m.add(torus(.17, .018, 26, 8), mat('#FFD166', .3, .6), (0, 0, .96), w='head')
    m.add(extrude(star_pts(.05, .024), .02, .1), mat('#FFD166', .3, .6), (0, -.17, 1.01), (-20, 0, 0), w='head')
    s.limbs(B, B, B, R, ar=.042, hr=.066, lr=.05); s.face(mat('#B67A38', .85), brow='#4A2716', iris='#3B2413'); return s

def professor_puddle():
    s = Rig('professor_puddle'); m = s.m; W = mat('#3FA9F5', .16)
    m.add(lathe(smooth([(.02, .12), (.22, .13), (.35, .25), (.385, .4), (.36, .55), (.28, .72), (.17, .88), (.08, 1.0), (.03, 1.08), (.005, 1.11)]), 40), W, w=s.w, fn=lambda p: (p[0]+.05*ss(.85, 1.12, p[2]), p[1], p[2])); s.freeze()
    m.add(sphere(1, 16, 10), mat('#D8F0FF', .1, emit=.5), (-.2, s.fy(-.2, .77)+.005, .77), (0, -25, 0), scale=(.025, .015, .06), w='head')
    N = mat('#22314F', .5); y = s.fy(0, .27)
    for sg in (1, -1): m.add(extrude([(0, .02), (sg*.1, .055), (sg*.1, -.055), (0, -.02)][::sg], .035, .2), N, (0, y-.02, .285), w='body')
    m.add(sphere(.03, 12, 8), mat('#FFD166', .4), (0, y-.03, .285), w='body')
    s.limbs(W, mat('#FFFFFF', .5), W, N, ar=.045, hr=.07, lr=.048); s.face(mat('#2F8FD8', .2), brow='#16406B', iris='#1B3A66', glasses=mat('#22314F', .3)); return s

def noodle():
    s = Rig('noodle'); m = s.m; Y = mat('#F7D35C', .5); T, K = mat('#1FA7A0', .7), mat('#FF4F8B', .5)
    m.add(lathe(smooth([(.02, .3), (.12, .31), (.148, .4), (.14, .6), (.135, .85), (.145, 1.05), (.17, 1.22), (.175, 1.38), (.13, 1.52), (.01, 1.56)], 5), 30), Y, w=s.w); s.freeze()
    for z in (.42, .55): m.add(torus(.148, .012, 28, 6), mat('#E0B53A', .5), (0, 0, z), w=s.w)
    m.add(lathe([(.178, 0), (.19, .012), (.19, .05), (.178, .062)], 30), T, (0, 0, 1.475), scale=(.86, .86, 1), w='head')
    s.bone('extra', 'head', (0, 0, 1.52))
    for i, (x, h) in enumerate(((-.07, .12), (0, .2), (.07, .14))): m.add(tube(spl([(x*.7, 0, 1.5), (x, 0, 1.5+h*.6), (x+.05, -.02, 1.5+h), (x+.1, -.03, 1.5+h*.85), (x+.08, -.03, 1.5+h*.62)], 6), .024, 12), Y, w='extra')
    s.limbs(Y, Y, Y, K, ar=.034, hr=.058, lr=.042, fs=(.075, .15, .075)); s.face(mat('#E6BD45', .5), brow='#9A6B12', iris='#1E6E8C', blush='#FFB08A', embed=.45); return s

def madam_tick():
    s = Rig('madam_tick'); m = s.m; M, G, I = mat('#C2255C', .35), mat('#FFD166', .3, .7), mat('#FFF4DF', .6)
    v, f = lathe(smooth([(.02, -.17), (.27, -.165), (.375, -.13), (.4, 0), (.375, .12), (.25, .17), (.02, .18)]), 44); v = np.stack([v[:, 0], v[:, 2], v[:, 1]], 1); v[:, 2] += .6; m.add((v, [q[::-1] for q in f]), M, w=s.w)
    v, f = lathe([(.001, -.185), (.2, -.185), (.31, -.175), (.32, -.15)], 44); v = np.stack([v[:, 0], v[:, 2], v[:, 1]], 1); v[:, 2] += .6; m.add((v, [q[::-1] for q in f]), I, w=s.w)
    m.add(torus(.325, .024, 44, 8), G, (0, -.165, .6), (90, 0, 0), w=s.w); s.freeze()
    for i in range(12):
        a = math.pi*i/6; big = i % 3 == 0; x, z = .275*math.sin(a), .6+.275*math.cos(a); m.add(box(.014 if not big else .02, .012, .03 if not big else .045, .004, 1), mat('#5B1230', .6), (x, -.187, z), (0, math.degrees(a), 0), w=s.w)
    s.bone('extra', 'head', (0, 0, .98))
    for sg in (1, -1): m.add(cyl(.015, .09, .004), G, (sg*.17, 0, .93), (0, sg*25, 0), w='head'); m.add(lathe(smooth([(.125, 0), (.12, .05), (.08, .1), (.01, .12)]), 24), G, (sg*.2, 0, 1.0), (0, sg*25, 0), w='extra')
    m.add(cyl(.016, .13, .005), mat('#5B1230', .5), (0, 0, .97), w='extra'); m.add(sphere(.04, 14, 8), mat('#5B1230', .5), (0, 0, 1.11), w='extra')
    K = mat('#8E1843', .5); s.limbs(mat('#8E1843', .5), mat('#FFFFFF', .5), K, mat('#5B1230', .4), ar=.036, hr=.064, lr=.042); s.face(mat('#F2DDBC', .6), brow='#5B1230', iris='#8E1843', blush='#F7B5B5', embed=.5); return s

BUILD = dict(bobo=bobo, mr_waddle=mr_waddle, potato_pete=potato_pete, zuzu=zuzu, sir_meow=sir_meow, boo=boo, captain_crumb=captain_crumb, professor_puddle=professor_puddle, noodle=noodle, madam_tick=madam_tick)
def build(cid): return BUILD[cid]().finish()
