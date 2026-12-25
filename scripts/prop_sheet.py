import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine', 'blender'))
from kit import *; import props as R
reset(); out, k0, k1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ids = list(R.REG)[k0:k1]; n = 14
for i, k in enumerate(ids):
    o, m = R.build(k); s = .85/max(max(m['size']), .01); o[0].scale = (s,)*3; c = [(a+b)/2 for a, b in zip(m['min'], m['max'])]; o[0].rotation_euler.z = math.radians(-20)
    o[0].location = ((i % n)-n/2+.5, -5, -(i//n)*1.05-c[2]*s)
S = bpy.context.scene; f = Mesh('f'); f.add(box(60, .1, 60, .01), '#8FC7C0', (0, 0, -30)); f.build()
d = bpy.data.lights.new('l', 'SUN'); d.energy = 3; o = bpy.data.objects.new('l', d); o.rotation_euler = (math.radians(50), 0, math.radians(-30)); S.collection.objects.link(o)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.; w.node_tree.nodes['Background'].inputs[0].default_value = (.8, .85, 1, 1)
rows = (len(ids)+n-1)//n; c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = max(n, rows)+.2; o = bpy.data.objects.new('c', c); o.location = (0, -20, -(rows-1)*1.05/2+2.2); o.rotation_euler = (math.radians(82), 0, 0); S.collection.objects.link(o); S.camera = o
S.render.engine = 'CYCLES'; S.cycles.samples = 6; S.cycles.use_denoising = True; S.render.resolution_x = 1540; S.render.resolution_y = 115*rows; S.view_settings.view_transform = 'Standard'; S.render.filepath = out; bpy.ops.render.render(write_still=True)
print('COUNT', len(R.REG), 'nonfx', sum(1 for r in R.REG.values() if r['cat'] != 'fx'))
