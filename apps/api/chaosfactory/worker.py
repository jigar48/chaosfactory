"""Isolated render worker. Run as many as the machine can take: python -m chaosfactory worker"""
import datetime as dt, json, logging, os, platform, shutil, signal, socket, threading, time
from . import config as C, jobs, media
from .core import core, CoreError
from .db import tx, Episode, Job, now, FINAL
from .pipeline import Cancelled, RenderError, produce, render, clean
log = logging.getLogger('cf.worker'); stop = threading.Event()
def animatic(sb, work, cancelled):
    """Cheap look before the expensive render: samples the scene and rejects blank or badly framed shots."""
    from PIL import Image, ImageStat
    c = core('compile', sb, work/'animatic.json'); n = c['frames']; f = json.loads((work/'animatic.json').read_text()); pick = sorted({int((i+.5)*n/16) for i in range(16)}); out = work/'animatic'
    render(work/'animatic.json', out, 240, 2, cancelled=cancelled, only=pick)
    fr = sorted(out.glob('[0-9]*.png')); dull = [x.name for x in fr if ImageStat.Stat(Image.open(x).convert('L')).stddev[0] < 9]; warn = [i['message'] for i in c['issues'] if i['level'] == 'warning']
    if cancelled(): raise Cancelled()
    return dict(frames=len(fr), blank=dull, warnings=warn, accepted=not dull and len(warn) < 6)
def execute(j, wid):
    flag = threading.Event(); done = threading.Event()
    def hb():
        while not done.wait(max(3, C.LEASE/6)):
            try:
                if jobs.beat(wid, j.id): flag.set()
            except Exception: log.exception('heartbeat failed')
    threading.Thread(target=hb, daemon=True).start(); last = [0.]
    def st(state, p=None):
        if p is None or p in (0, 1) or time.time()-last[0] > 1: last[0] = time.time(); jobs.stage(wid, j.id, state, p)
    stopping = lambda: flag.is_set() or stop.is_set(); work = C.WORK/j.id; work.mkdir(parents=True, exist_ok=True); sb = j.payload.get('storyboard'); q = j.payload.get('quality', '720p')
    try:
        if j.kind == 'export': res = export(j)
        else:
            look = None
            if j.payload.get('animatic'):
                st('ANIMATING'); look = animatic(sb, work, stopping)
                if not look['accepted']: raise ValueError(f"animatic rejected: {', '.join(look['blank'] or look['warnings'])[:300]}")
            taken(j); m = produce(sb, C.STORE/j.episode_id, q, work, st, stopping); m['animatic'] = look; res = register(m, j)
        review = j.payload.get('review'); jobs.finish(wid, j.id, 'WAITING_FOR_REVIEW' if review else 'COMPLETED', res); clean(work); log.info('finished %s', j.episode_id)
    except Cancelled:
        if flag.is_set():
            with tx() as s: x = s.get(Job, j.id); want = not x or x.cancel
            if want: jobs.finish(wid, j.id, 'CANCELLED'); clean(work)
        else: jobs.release(wid, j.id)  # finished frames stay on disk for the next attempt
    except (ValueError, CoreError) as e: jobs.fail(wid, j.id, e, retry=False); clean(work)
    except (RenderError, media.MediaError, OSError, TimeoutError) as e: log.warning('%s failed: %s', j.episode_id, e); jobs.fail(wid, j.id, e)
    except Exception as e: log.exception('unexpected error'); jobs.fail(wid, j.id, f'{type(e).__name__}')
    finally: done.set(); orphan(j)
def taken(j):
    with tx() as s: e = s.get(Episode, j.episode_id)
    if e and e.user_id != j.user_id: raise ValueError('this episode id is already taken')
def orphan(j):
    """The account was deleted while its video was being made: keep nothing."""
    with tx() as s: gone = not s.get(Job, j.id) and not s.get(Episode, j.episode_id)
    if gone: clean(C.WORK/j.id); shutil.rmtree(C.STORE/j.episode_id, ignore_errors=True)
def sweep(days=1):
    """Free the working frames of jobs that ended a while ago. Finished episodes are never touched."""
    if not C.WORK.exists(): return 0
    n = 0
    with tx() as s:
        for d in C.WORK.iterdir():
            j = s.get(Job, d.name)
            if j and j.state in FINAL and j.finished and j.finished < now()-dt.timedelta(days=days): clean(d); n += 1
    return n
def register(m, j=None, visibility=None, source=None):
    with tx() as s:
        if j and not s.get(Job, j.id): raise Cancelled()  # the account is gone
        uid = j.user_id if j else None; own = s.get(Episode, j.episode_id if j else m['id'])
        if j and own and own.user_id != uid: raise ValueError('this episode id is already taken')
        near = [(e.id, media.hamming(m['visual'], e.visual)) for e in s.query(Episode).filter((Episode.visibility == 'public') | (Episode.user_id == uid if uid else Episode.user_id.is_(None))) if e.visual and e.id != m['id']]; near.sort(key=lambda x: x[1])
        m['visualNearest'] = dict(id=near[0][0], distance=round(near[0][1], 3), duplicate=near[0][1] < .06) if near else None
        eid = j.episode_id if j else m['id']; e = own or Episode(id=eid, user_id=uid); s.add(e)
        e.title, e.category, e.manifest, e.fingerprint, e.visual = m['title'], m['category'], m, m['fingerprint'], m['visual']; e.score = (m.get('critique') or {}).get('score', 0); e.source = source or (j.payload.get('source', 'user') if j else 'launch')
        if visibility: e.visibility = visibility; e.published = now() if visibility == 'public' else None
        elif j and j.payload.get('source') == 'daily': e.visibility = 'review'
    return dict(episode=m['id'], seconds=m['render']['totalSeconds'])
def export(j):
    p = j.payload['preset']; d = C.STORE/j.episode_id; m = json.loads((d/'manifest.json').read_text()); (d/'exports').mkdir(exist_ok=True); out = d/'exports'/f'{p}.mp4'
    media.social(d/'video.mp4', p, m['title'], out, (m['media']['width'], m['media']['height'])); v = media.verify(out, m['duration'], media.PRESETS[p]); from .package import package; pk = package(d, p, m)
    with tx() as s: e = s.get(Episode, j.episode_id); e.exports = {**(e.exports or {}), p: v}
    return dict(preset=p, media=v, package=pk)
def main(once=False, idle_exit=False):
    wid = f'{socket.gethostname()}-{os.getpid()}'[:60]; jobs.beat(wid, info=dict(platform=platform.platform(), cpus=os.cpu_count(), device=os.environ.get('CF_DEVICE', 'CPU'), pid=os.getpid()))
    if threading.current_thread() is threading.main_thread(): [signal.signal(x, lambda *_: stop.set()) for x in (signal.SIGTERM, signal.SIGINT)]
    log.info('worker %s ready', wid); n = 0; seen = swept = 0.
    while not stop.is_set():
        try:
            if time.time()-swept > 3600: swept = time.time(); sweep()
            j = jobs.claim(wid)
            if j: jobs.beat(wid, j.id); execute(j, wid); jobs.beat(wid); n += 1
        except Exception:  # a database hiccup must not end the worker; the lease returns the job to the queue
            log.exception('worker step failed')
            if stop.wait(5): break
            continue
        if j: pass
        elif idle_exit: break
        elif stop.wait(1.5): break
        elif time.time()-seen > 10: jobs.beat(wid); seen = time.time()
        if once and n: break
    return n
