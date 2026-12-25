"""Contact sheet of the whole cast for visual inspection."""
import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'engine', 'blender'))
from kit import *; import characters as C
reset(); out = sys.argv[1]; ids = sys.argv[2].split(',') if len(sys.argv) > 2 else list(C.BUILD); yaw = float(sys.argv[3]) if len(sys.argv) > 3 else 0
for i, k in enumerate(ids):
    a, _ = C.build(k); n = min(5, len(ids)); a.location = ((i % n-(n-1)/2)*1.15, (i//n)*2.0, (i//n)*1.45); a.rotation_euler.z = math.radians(yaw)
S = bpy.context.scene; f = Mesh('f'); f.add(box(200, 200, .1, .01), '#F3D9B8', (0, 0, -.1)); f.build()
for l, e, s, r in (((-3, -4, 5), 380, 3, (45, 0, -35)), ((4, -4, 3), 120, 4, (60, 0, 45))):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = e; d.size = s; o = bpy.data.objects.new('l', d); o.location = l; o.rotation_euler = [math.radians(x) for x in r]; S.collection.objects.link(o)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .8, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5
c = bpy.data.cameras.new('c'); c.lens = 60; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); S.camera = o
n = min(5, len(ids)); rows = (len(ids)+4)//5; o.location = (0, -2.0*n-1.2, 1.5+.4*rows); o.rotation_euler = (math.radians(90-(2 if rows < 2 else 1)-5), 0, 0)
S.render.engine = 'CYCLES'; S.cycles.samples = 12; S.cycles.use_denoising = True; S.render.resolution_x = 1400; S.render.resolution_y = 420*rows+80; S.view_settings.view_transform = 'Standard'; S.render.filepath = out; bpy.ops.render.render(write_still=True)
