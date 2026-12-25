"""Regenerates every asset: per-asset GLB for the browser + one .blend library per kind
for the renderer + metadata consumed by the core. Usage: build_assets.py characters|props|environments"""
import sys, os, json, hashlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(ROOT, 'assets', 'build'); DATA = os.path.join(ROOT, 'engine', 'data')
kind = sys.argv[1]; os.makedirs(f'{OUT}/{kind}', exist_ok=True); reset(); meta = {}
def reg(k, objs, m):
    p = f'{OUT}/{kind}/{k}.glb'; export_glb(p, objs); m['glb'] = f'{kind}/{k}.glb'; m['bytes'] = os.path.getsize(p); meta[k] = m
if kind == 'characters':
    import characters as C
    for k in C.BUILD:
        s = C.BUILD[k](); arm, objs = s.finish()
        reg(k, objs, dict(id=k, bones={n: dict(parent=p, rest=[round(x, 4) for x in l]) for n, (p, l) in s.B.items()}, tris=int(sum(len(f)-2 for f in s.m.F)), morphs=C.MOUTH_KEYS))
elif kind == 'props':
    import props as R
    for k in R.REG: objs, m = R.build(k); reg(k, objs, m)
else:
    import environments as E
    for k in E.REG: ob, m = E.build(k); reg(k, [ob], m)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{kind}.blend', compress=True)
json.dump(meta, open(f"{DATA}/{dict(characters='rigs').get(kind, kind)}.json", 'w'), separators=(',', ':'), sort_keys=True)
print('BUILT', kind, len(meta), 'tris max', max(m['tris'] for m in meta.values()), 'MB', round(sum(m['bytes'] for m in meta.values())/1e6, 1))
