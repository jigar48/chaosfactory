"""Storyboard -> verified episode package. Used by the worker, the daily producer and the CLI."""
import json, os, resource, shutil, signal, subprocess, sys, tempfile, threading, time, select
from pathlib import Path
from . import config as C, media
from .core import core
class Cancelled(Exception): pass
class RenderError(RuntimeError): pass
def python_with_bpy(): return C.BLENDER_PY or sys.executable
def _limits():
    os.setsid(); resource.setrlimit(resource.RLIMIT_CORE, (0, 0)); resource.setrlimit(resource.RLIMIT_CPU, (C.RENDER_TIMEOUT*(os.cpu_count() or 4),)*2); resource.setrlimit(resource.RLIMIT_FSIZE, (2 << 30, 2 << 30))
    if sys.platform == 'linux': resource.setrlimit(resource.RLIMIT_DATA, (C.MEM_MB << 20, C.MEM_MB << 20))
    try: os.nice(5)
    except OSError: pass
def _no_net():  # network namespace on Linux when permitted; documented fallback elsewhere
    if sys.platform != 'linux' or not shutil.which('unshare'): return []
    try: return ['unshare', '-rn'] if subprocess.run(['unshare', '-rn', 'true'], capture_output=True).returncode == 0 else []
    except OSError: return []
_NN = None
def render(plan, frames, width, samples, on=lambda e: None, cancelled=lambda: False, only=None):
    global _NN
    if _NN is None: _NN = _no_net()
    if shutil.disk_usage(C.VAR).free < C.MIN_FREE_MB << 20: raise RenderError('not enough free disk space')
    script = str(C.ROOT/'engine/blender/render.py'); tail = [str(plan), str(frames), '--width', str(width), '--samples', str(samples)]+(['--frames', ','.join(map(str, only))] if only else [])
    cmd = [*_NN, *([C.BLENDER, '-b', '--python-exit-code', '1', '-P', script, '--'] if C.BLENDER else [python_with_bpy(), script]), *tail]
    env = {k: os.environ[k] for k in ('PATH', 'LANG', 'CF_DEVICE') if k in os.environ} | {'HOME': str(frames), 'PYTHONNOUSERSITE': '1'}
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, preexec_fn=_limits, cwd=C.ROOT); t0 = last = time.time(); buf = b''; info = {}
    def kill(): 
        try: os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        p.wait()
    try:
        while True:
            r, _, _ = select.select([p.stdout], [], [], 1)
            if r:
                d = os.read(p.stdout.fileno(), 65536)
                if not d: break
                buf += d; *lines, buf = buf.split(b'\n')
                for l in lines:
                    if l.startswith(b'{'):
                        e = json.loads(l); last = time.time(); on(e)
                        if e['event'] == 'done': info = e
                        if e['event'] == 'error': raise RenderError(e['message'])
            if cancelled(): raise Cancelled()
            if time.time()-t0 > C.RENDER_TIMEOUT: raise RenderError('render exceeded its time limit')
            if time.time()-last > C.FRAME_STALL: raise RenderError('render stalled')
        if p.wait(): raise RenderError(f'renderer exited with code {p.returncode}')
    except BaseException: kill(); raise
    return info
def produce(sb, out, quality='720p', work=None, stage=lambda s, p=None: None, cancelled=lambda: False, voices=None):
    """Returns the manifest. Safe to call again after a crash: finished frames are reused."""
    out, work = Path(out), Path(work or C.WORK/sb['id']); work.mkdir(parents=True, exist_ok=True); t0 = time.time()
    stage('PREPARING'); v = core('validate', sb)
    if not v['ok']: raise ValueError('; '.join(f"{i['path']}: {i['message']}" for i in v['issues'] if i['level'] == 'error')[:600])
    sb = v['storyboard']; stage('ANIMATING'); (work/'storyboard.json').write_text(json.dumps(sb, ensure_ascii=False, indent=1))
    if voices is None and any(e['kind'] == 'say' for e in sb['events']):
        from .voice import synth; voices = synth(sb, work/'voices')
    c = core('compile', sb, work/'plan.json', work/'audio.wav', *([voices] if voices else [])); n = c['frames']; seen = set()
    if not c.get('ok'): raise ValueError('storyboard failed to compile')
    if cancelled(): raise Cancelled()
    stage('RENDERING', 0); W = C.frame_width(quality, sb['format']['aspect']); H = round(W/C.ASPECT[sb['format']['aspect']]); H += H % 2; t1 = time.time(); fr = work/'frames'
    def on(e):
        if e['event'] == 'frame': seen.add(e['frame']); stage('RENDERING', len(seen)/n)
    info = render(work/'plan.json', fr, W, C.QUALITY[quality][1], on, cancelled); t2 = time.time()
    if len(list(fr.glob('[0-9]*.png'))) < n: raise RenderError('missing frames')
    for x in fr.glob('[0-9]*.png'):
        if int(x.stem) >= n: x.unlink()
    stage('ENCODING'); tmp = Path(tempfile.mkdtemp(prefix='.pack', dir=C.VAR)); f = sb['format']; rate = f"{f['fps']}/{f['step']}"
    try:
        media.encode(fr, work/'audio.wav', tmp/'video.mp4', rate, f['fps']); punch = next((b['t'] for b in sb['beats'] if b['name'] == 'punchline'), f['duration']*.8)
        media.thumbs(fr, min(f['duration']-.1, punch+.7), f['fps']/f['step'], tmp); stage('VERIFYING'); q = media.verify(tmp/'video.mp4', f['duration'], (W, H)); crit = core('critique', sb)
        if c['subtitles']: (tmp/'subtitles.srt').write_text(media.srt(c['subtitles']))
        m = dict(id=sb['id'], title=sb['title'], premise=sb['premise'], category=sb['category'], structure=sb['structure'], loop=sb['loop'], aspect=f['aspect'], duration=f['duration'], cast=[x['character'] for x in sb['cast']], environment=sb['scenes'][0]['environment'], props=sorted({p['asset'] for p in sb['props']}), blueprint=(sb.get('meta') or {}).get('blueprint'), mode=(sb.get('meta') or {}).get('mode'), quality=quality, media=q, critique=crit.get('critique'), fingerprint=crit.get('fingerprint'), visual=media.visual_print(fr), loopCheck=media.loop_report(fr) if sb['loop'] else None, issues=c['issues'], render=dict(frames=n, rendered=info.get('rendered'), meanFrameSeconds=info.get('mean'), renderSeconds=round(t2-t1, 1), totalSeconds=round(time.time()-t0, 1), peakRssMB=info.get('rssMB'), compileMs=c['compileMs']), createdAt=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
        (tmp/'storyboard.json').write_text(json.dumps(sb, ensure_ascii=False, indent=1)); (tmp/'manifest.json').write_text(json.dumps(m, ensure_ascii=False, indent=1))
        out.parent.mkdir(parents=True, exist_ok=True); old = out.with_name(out.name+'.old')
        if out.exists(): shutil.rmtree(old, ignore_errors=True); out.rename(old)
        tmp.rename(out); shutil.rmtree(old, ignore_errors=True)
    except BaseException: shutil.rmtree(tmp, ignore_errors=True); raise
    return m
def clean(work): shutil.rmtree(work, ignore_errors=True)
