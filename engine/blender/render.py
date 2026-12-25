"""Headless production renderer. Consumes a RenderPlan (data only) and writes frames.
usage: render.py <plan.json> <frames_dir> [--width W] [--samples N] [--frames 0,5,9] [--blend out.blend] [--shard i/n]
Emits one JSON object per line on stdout. Valid finished frames are never re-rendered."""
import sys, os, json, math, time, hashlib, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion
from kit import srgb
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); LIB = os.path.join(ROOT, 'assets', 'build')
MORPHS = ['smile', 'frown', 'open', 'wide', 'narrow', 'smirk']
def emit(**k): print(json.dumps(k), flush=True)
def meta(k): return json.load(open(f'{ROOT}/engine/data/{k}.json'))

def check(p, props, rigs, envs):
    """Second trust boundary: the worker re-validates the plan before touching Blender."""
    assert p['planVersion'] == 1 and 1 <= p['frames'] <= 3600 and p['aspect'] in ('9:16', '16:9', '1:1', '4:5')
    assert all(s['environment'] in envs for s in p['scenes']) and all(c['character'] in rigs for c in p['characters']) and all(o['asset'] in props for o in p['props'])
    assert len(p['characters']) <= 5 and len(p['props']) <= 900 and p['stats']['tris'] < 3_000_000

def load(kind, names):
    with bpy.data.libraries.load(f'{LIB}/{kind}.blend') as (src, dst): dst.objects = [n for n in names if n in src.objects]
    return {o.name.split('.0')[0] if o.name[-4:-3] == '.' and o.name[-3:].isdigit() else o.name: o for o in dst.objects if o}

def instance(ob, name, col):
    o = ob.copy(); o.name = name; col.objects.link(o); return o

class Stage:
    def __init__(s, plan, width, samples, dof=True):
        s.p = p = plan; bpy.ops.wm.read_factory_settings(use_empty=True)
        import addon_utils; addon_utils.enable('cycles')
        s.sc = sc = bpy.context.scene; s.col = sc.collection; s.rigs, s.pm, s.em = meta('rigs'), meta('props'), meta('environments'); check(p, s.pm, s.rigs, s.em)
        # characters
        s.chars = []
        for c in p['characters']:
            k = c['character']; L = load('characters', [k, k+'_skin', k+'_mouth'])
            for o in L.values(): s.col.objects.link(o)
            arm = L[k]; s.chars.append((c, arm, [arm.pose.bones[b] for b in c['bones']], L[k+'_mouth'].data.shape_keys.key_blocks, [L[k+'_skin'], L[k+'_mouth']]))
        # props: one data block per asset, cheap object instances
        assets = {o['asset'] for o in p['props']}; names = [a for a in assets]+[f'{a}.{j}' for a in assets for j in s.pm[a]['joints']]; PL = load('props', names); s.props = []
        for o in p['props']:
            r = instance(PL[o['asset']], o['id'], s.col); r.rotation_mode = 'QUATERNION'; r.parent = None; parts = []
            for j, m in s.pm[o['asset']]['joints'].items(): q = instance(PL[f"{o['asset']}.{j}"], f"{o['id']}.{j}", s.col); q.parent = r; q.matrix_parent_inverse = Matrix(); q.location = m['pivot']; parts.append((j, m, q))
            s.props.append((o, r, parts))
        # environments
        s.envs = {}; EL = load('environments', ['env_'+x['environment'] for x in p['scenes']])
        for n, o in EL.items(): s.col.objects.link(o); s.envs[n[4:]] = o
        # lights + world
        s.lights = []
        for i in range(3):
            d = bpy.data.lights.new(f'L{i}', 'AREA'); d.shape = 'DISK'; o = bpy.data.objects.new(f'L{i}', d); s.col.objects.link(o); s.lights.append(o)
        w = bpy.data.worlds.new('W'); sc.world = w
        if not w.node_tree: w.use_nodes = True
        nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); s.bg = bg
        cam = bpy.data.cameras.new('C'); s.cam = bpy.data.objects.new('C', cam); s.col.objects.link(s.cam); sc.camera = s.cam; cam.dof.use_dof = dof; cam.sensor_fit = 'VERTICAL'
        # render settings
        ar = {'9:16': 9/16, '16:9': 16/9, '1:1': 1, '4:5': .8}[p['aspect']]; W = width; H = round(W/ar); r = sc.render
        r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = W+W % 2, H+H % 2, 100; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 15; r.threads_mode = 'AUTO'
        c = sc.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = samples > 8; c.max_bounces = 2; c.diffuse_bounces = 1; c.glossy_bounces = 1; c.transmission_bounces = 1; c.transparent_max_bounces = 6; c.caustics_reflective = c.caustics_refractive = False
        c.sample_clamp_indirect = 2; c.blur_glossy = 1; c.use_denoising = True; c.denoising_quality = 'BALANCED' if samples > 6 else 'FAST'; c.denoising_prefilter = 'FAST' if samples > 6 else 'NONE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.seed = plan['seed'] % 9999
        if os.environ.get('CF_DEVICE') in ('METAL', 'CUDA', 'OPTIX'):
            pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = os.environ['CF_DEVICE']; pr.get_devices()
            for d in pr.devices: d.use = True
            c.device = 'GPU'
        v = sc.view_settings; v.view_transform = 'Standard'; v.look = 'None'; v.exposure = -.38; v.gamma = 1.0; s.scene_i = None
    def scene(s, f):
        i = next(i for i, x in enumerate(s.p['scenes']) if x['from'] <= f < x['to'])
        if i == s.scene_i: return
        s.scene_i = i; x = s.p['scenes'][i]
        for n, o in s.envs.items(): o.hide_render = n != x['environment']
        for m in s.envs[x['environment']].data.materials:
            h = m.name.split('_')[1]; m['base'] = m.get('base', h); b = m['base']; b = x['palette'].get(b, b); m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(b), 1)
        for o, k in zip(s.lights, ('key', 'fill', 'rim')):
            c, e, pos, size = x['light'][k]; o.data.color = srgb(c); o.data.energy = e; o.data.size = size; o.location = pos; o.rotation_euler = (Vector((0, 0, .6))-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        s.bg.inputs['Color'].default_value = (*srgb(x['sky']), 1); s.bg.inputs['Strength'].default_value = x['light']['sky']
    def pose(s, f):
        p = s.p; s.scene(f)
        for c, arm, bones, keys, meshes in s.chars:
            v = c['visible'][f]
            for m in meshes: m.hide_render = not v
            if not v: continue
            a = c['frames'][f]
            for i, b in enumerate(bones): k = i*10; b.location = a[k:k+3]; b.rotation_quaternion = a[k+3:k+7]; b.scale = a[k+7:k+10]
            for n, w in zip(MORPHS, c['morphs'][f]): kb = keys[n]; kb.slider_min, kb.slider_max = -2, 2; kb.value = w
        for o, r, parts in s.props:
            i = f-o['first']; t = o['frames'][i] if 0 <= i < len(o['frames']) else None; h = t is None; r.hide_render = h
            for _, _, q in parts: q.hide_render = h
            if h: continue
            r.location = t[:3]; r.rotation_quaternion = t[3:7]; r.scale = t[7:]
            for j, m, q in parts:
                x = o['joints'][j][i]*m['amt'] if j in o['joints'] else 0; ax = 'xyz'.index(m['axis'])
                if m['kind'] == 'rot': e = [0, 0, 0]; e[ax] = math.radians(x); q.rotation_euler = e
                else: l = list(m['pivot']); l[ax] += x; q.location = l
        c = p['camera'][f]; d = Vector(c['target'])-Vector(c['pos']); s.cam.location = c['pos']; s.cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); C = s.cam.data; C.lens_unit = 'FOV'; C.angle_y = math.radians(c['fov']); C.dof.focus_distance = max(.3, c['focus']-.25); C.dof.aperture_fstop = 1.1/max(.05, c['dof'])*(28/c['fov'])
        s.sc.frame_set(f)
    def key(s, f, extra):
        h = hashlib.sha1(repr(extra).encode()); p = s.p
        for c in p['characters']: h.update(json.dumps([c['visible'][f], c['frames'][f], c['morphs'][f]]).encode())
        for o in p['props']: i = f-o['first']; h.update(json.dumps([o['asset'], o['frames'][i] if 0 <= i < len(o['frames']) else None, [j[i] if 0 <= i < len(j) else 0 for j in o['joints'].values()]]).encode())
        c = p['camera'][f]; h.update(json.dumps([c[k] for k in ('pos', 'target', 'fov', 'focus', 'dof')]).encode()); x = next(x for x in p['scenes'] if x['from'] <= f < x['to']); h.update(json.dumps([x[k] for k in ('environment', 'light', 'sky', 'palette')], sort_keys=True).encode()); return h.hexdigest()[:20]

def valid(path):
    try:
        if os.path.getsize(path) < 2000: return False
        with open(path, 'rb') as f: a = f.read(8); f.seek(-12, 2); return a == b'\x89PNG\r\n\x1a\n' and f.read(8)[4:] == b'IEND'
    except OSError: return False

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('plan'); ap.add_argument('out'); ap.add_argument('--width', type=int, default=720); ap.add_argument('--samples', type=int, default=6); ap.add_argument('--frames'); ap.add_argument('--blend'); ap.add_argument('--shard', default='0/1'); a = ap.parse_args()
    assert 64 <= a.width <= 3840 and 1 <= a.samples <= 512; plan = json.load(open(a.plan)); os.makedirs(a.out, exist_ok=True); t0 = time.time(); st = Stage(plan, a.width, a.samples); emit(event='ready', seconds=round(time.time()-t0, 2), blender=bpy.app.version_string)
    if a.blend: st.pose(plan['frames']//2); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend), compress=True)
    i, n = map(int, a.shard.split('/')); want = [int(x) for x in a.frames.split(',')] if a.frames else range(plan['frames']); lib = [os.path.getmtime(f'{LIB}/{k}.blend') for k in ('characters', 'props', 'environments')]; done = {}; T = []
    for f in want:
        if f % n != i or not 0 <= f < plan['frames']: continue
        path = f'{a.out}/{f:05d}.png'; k = st.key(f, (a.width, a.samples, lib)); kp = f'{a.out}/{f:05d}.key'
        if valid(path) and os.path.exists(kp) and open(kp).read() == k: emit(event='frame', frame=f, cached=True); done[k] = path; continue
        if k in done: import shutil; shutil.copyfile(done[k], path); open(kp, 'w').write(k); emit(event='frame', frame=f, reused=True); continue
        t = time.time(); st.pose(f); tmp = f'{a.out}/.{f:05d}.tmp.png'; st.sc.render.filepath = tmp; bpy.ops.render.render(write_still=True)
        if not valid(tmp): emit(event='error', frame=f, message='invalid frame'); sys.exit(3)
        os.replace(tmp, path); open(kp, 'w').write(k); done[k] = path; T.append(time.time()-t); emit(event='frame', frame=f, seconds=round(T[-1], 2))
    import resource; emit(event='done', rendered=len(T), mean=round(sum(T)/max(1, len(T)), 3), rssMB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
if __name__ == '__main__': main()
