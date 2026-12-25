"""Character art from the production rigs. cast_art.py <plans_dir> <out_dir> hero|turn|faces|spin [ids]"""
import sys, os, json, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine', 'blender')); plans, out, what, *ids = sys.argv[1:]; sys.argv = sys.argv[:1]
import render as R, bpy; from mathutils import Vector
ids = ids[0].split(',') if ids else list(R.meta('rigs')); os.makedirs(out, exist_ok=True); from PIL import Image
for k in ids:
    p = json.load(open(f"{plans}/{k}.{'hero' if what == 'hero' else 'faces' if what == 'faces' else 'turn'}.json")); st = R.Stage(p, dict(hero=560, turn=360, faces=200, spin=360)[what], 16 if what == 'hero' else 6, dof=False); st.scene(0); [setattr(o, 'hide_render', True) for o in st.envs.values()]; sc = st.sc; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    c, arm, bones, *_ = st.chars[0]; cam = st.cam; H = json.load(open(f'{R.ROOT}/engine/data/characters.json'))[k]['height']
    def shot(f, path, yaw=0, face=False):
        st.pose(f); [setattr(o, 'hide_render', True) for o in st.envs.values()]; arm.rotation_mode = 'XYZ'; arm.rotation_euler.z = math.radians(yaw); z, d = (H*.55+.06, 5.6) if not face else (H*.68, 3.4); cam.location = (0, -d, z+.35); cam.rotation_euler = (Vector((0, 0, z))-cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle_y = math.radians(23 if k != 'noodle' else 25); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    if what == 'hero':
        t = f'{out}/{k}.png'; shot(int(open(f'{plans}/{k}.frame').read()), t); im = Image.open(t); a = im.getchannel('A').point(lambda v: 255 if v > 24 else 0); im.crop(a.getbbox()).save(t); im.crop(a.getbbox()).save(f'{out}/{k}.webp', quality=88); os.remove(t)
    else:
        n = dict(turn=[0, 35, 90, 180], faces=range(24), spin=range(0, 360, 10))[what]; T = []
        for i, x in enumerate(n): t = f'{out}/.{k}.{i:02d}.png'; shot(x*12+9 if what == 'faces' else 4, t, 0 if what == 'faces' else x, what == 'faces'); T.append(t)
        ims = [Image.open(t).convert('RGBA') for t in T]; w, h = ims[0].size
        if what == 'spin': fr = [Image.alpha_composite(Image.new('RGBA', (w, h), '#ffd23f'), i).convert('RGB') for i in ims]; fr[0].save(f'{out}/{k}-turntable.webp', save_all=True, append_images=fr[1:], duration=70, loop=0, quality=80)
        else:
            cols = 4 if what == 'turn' else 8; S = Image.new('RGBA', (w*cols, h*math.ceil(len(ims)/cols)), '#fff4d6')
            for i, im in enumerate(ims): S.alpha_composite(im, (i % cols*w, i//cols*h))
            S.convert('RGB').save(f"{out}/{k}-{'reference' if what == 'turn' else 'expressions'}.jpg", quality=88)
        [os.remove(t) for t in T]
    print(k, flush=True)
