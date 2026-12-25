"""Reproducible benchmark. Run it on an idle machine: python benchmarks/run.py [--frames 4]. Writes benchmarks/results/<system>.json"""
import argparse, json, os, platform, shutil, statistics as st, subprocess, sys, tempfile, time; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R/'apps/api')); from chaosfactory import config as C, pipeline; from chaosfactory.core import core
a = argparse.ArgumentParser(); a.add_argument('--frames', type=int, default=4); a = a.parse_args(); o = {}; LOAD = round(os.getloadavg()[0], 2)
def clock(f, n=3): L = []; r = None; [(lambda t: (globals().__setitem__('_r', f()), L.append(time.perf_counter()-t)))(time.perf_counter()) for _ in range(n)]; return round(st.median(L), 3), _r
o['generate_20_ideas_s'], d = clock(lambda: core('direct', dict(prompt='', seed=7, count=20)))
L = {x['blueprint']: x['storyboard'] for x in core('launch')}; CASES = dict(single_character='runaway_invention', two_characters='after_you', physics='one_trip', busy_place='gifts_for_everyone', seamless_loop='revolving_shortcut'); CASES = {k: v if v in L else list(L)[i] for i, (k, v) in enumerate(CASES.items())}; o['validate_s'], _ = clock(lambda: core('validate', L[CASES['single_character']])); T = Path(tempfile.mkdtemp()); o['scenes'] = {}
for k, b in CASES.items():
    p = T/f'{k}.json'; t = time.perf_counter(); core('compile', L[b], p, T/f'{k}.wav'); c = round(time.perf_counter()-t, 2); plan = json.loads(p.read_text()); n = plan['frames']; fr = ','.join(str(int((i+.5)*n/a.frames)) for i in range(a.frames)); r = dict(blueprint=b, frames=n, triangles=plan['stats']['tris'], compile_and_sound_s=c)
    for q in ('draft', '720p', '1080p'):
        w, s = C.frame_width(q, '4:5'), C.QUALITY[q][1]; times = []
        for m in (1, a.frames): f = T/f'{k}{q}{m}'; t = time.perf_counter(); subprocess.run([sys.executable, str(R/'engine/blender/render.py'), str(p), str(f), '--width', str(w), '--samples', str(s), '--frames', ','.join(fr.split(',')[:m])], check=True, capture_output=True); times.append(time.perf_counter()-t)
        r[q] = dict(seconds_per_frame=round((times[1]-times[0])/(a.frames-1), 2), scene_setup_s=round(times[0]-(times[1]-times[0])/(a.frames-1), 2))
    o['scenes'][k] = r; print(k, r, flush=True)
v = next(iter(sorted(C.STORE.glob('*/video.mp4'))), None)
if v:
    for e, x in dict(libx264=['-c:v', 'libx264', '-crf', '18'], libvpx_vp9=['-c:v', 'libvpx-vp9', '-crf', '32', '-b:v', '0', '-row-mt', '1', '-cpu-used', '4'], h264_videotoolbox=['-c:v', 'h264_videotoolbox', '-b:v', '8M']).items():
        t = time.perf_counter(); r = subprocess.run([C.FFMPEG, '-y', '-loglevel', 'error', '-i', str(v), *x, '-an', str(T/f'{e}.{"webm" if "vp9" in e else "mp4"}')], capture_output=True); o.setdefault('encode_s', {})[e] = round(time.perf_counter()-t, 2) if r.returncode == 0 else 'not available'
o['system'] = dict(os=platform.platform(), machine=platform.machine(), cpus=os.cpu_count(), device=os.environ.get('CF_DEVICE') or 'CPU', load_before=LOAD); shutil.rmtree(T); f = R/'benchmarks/results'/f'{platform.system().lower()}-{platform.machine()}.json'; f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(o, indent=1)); print(json.dumps(o['system']))
