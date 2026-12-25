"""Real Blender and FFmpeg. Slow by nature; skipped only when assets have not been built."""
import json, os, pathlib, pytest, subprocess, sys
from chaosfactory import config as C, db, jobs, media, worker
from chaosfactory.pipeline import Cancelled, produce
need = pytest.mark.skipif(not (C.ROOT/'assets/build/characters.blend').exists(), reason='run engine/blender/build_assets.py first')
def tiny(sid='tiny'): return json.loads(json.dumps(dict(schemaVersion='1.1.0', id=sid, title='Tiny', premise='Bobo waves.', category='Silent visual comedy', structure='rule_of_three', audience='everyone', format=dict(aspect='4:5', fps=24, step=2, duration=3), seed=1, loop=False, scenes=[dict(start=0, environment='living_room')], cast=[dict(id='bobo', character='bobo', at=[0, 0], facing=0)], props=[], shots=[dict(start=0, dur=3, camera='static', focus=['bobo'])], events=[dict(t=.3, kind='act', who='bobo', action='wave'), dict(t=1, kind='sfx', sound='ding')], beats=[dict(t=0, name='hook')])))
@need
def test_render_worker_end_to_end(app):
    with db.tx() as s: j, _ = jobs.submit(s, 'tiny', dict(storyboard=tiny(), quality='draft', review=False)); jid = j.id
    assert worker.main(idle_exit=True) == 1
    with db.tx() as s: j = s.get(db.Job, jid); states = [e.state for e in s.query(db.JobEvent).order_by(db.JobEvent.id)]; assert j.state == 'COMPLETED', j.error; assert s.get(db.Episode, 'tiny').visibility == 'private'
    assert states == ['CREATED', 'VALIDATING', 'QUEUED', 'PREPARING', 'ANIMATING', 'RENDERING', 'ENCODING', 'VERIFYING', 'COMPLETED']; d = C.STORE/'tiny'; p = media.probe(d/'video.mp4'); v = next(x for x in p['streams'] if x['codec_type'] == 'video'); a = next(x for x in p['streams'] if x['codec_type'] == 'audio'); assert v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p' and a['codec_name'] == 'aac' and abs(float(p['format']['duration'])-3) < .15
    with db.tx() as s: jobs.submit(s, 'tiny', dict(preset='youtube_shorts'), kind='export')
    assert worker.main(idle_exit=True) == 1; q = media.probe(d/'exports/youtube_shorts.mp4')['streams'][0]; assert (q['width'], q['height']) == media.PRESETS['youtube_shorts']
    import zipfile; n = zipfile.ZipFile(d/'exports/youtube_shorts.zip').namelist(); assert {'post.txt', 'metadata.json', 'checklist.md', 'cover.jpg'} <= set(n)
@need
def test_interrupted_render_resumes(app):
    n = [0]; w = C.WORK/'resume'
    def st(s, p=None): n[0] = max(n[0], p or 0)
    with pytest.raises(Cancelled): produce(tiny('resume'), C.STORE/'resume', 'draft', w, st, lambda: n[0] > .15)
    had = {p.name: p.stat().st_mtime_ns for p in (w/'frames').glob('[0-9]*.png')}; assert 2 <= len(had) < 36; assert not (C.STORE/'resume/video.mp4').exists(); produce(tiny('resume'), C.STORE/'resume', 'draft', w); assert (C.STORE/'resume/video.mp4').exists()
def test_renderer_rejects_a_tampered_plan(tmp_path):
    p = dict(planVersion=1, frames=10, aspect='4:5', scenes=[dict(environment='../../x')], characters=[], props=[], stats=dict(tris=1)); (tmp_path/'p.json').write_text(json.dumps(p)); r = subprocess.run([sys.executable, str(C.ROOT/'engine/blender/render.py'), str(tmp_path/'p.json'), str(tmp_path/'o')], capture_output=True, timeout=60); assert r.returncode != 0 and b'AssertionError' in r.stderr
def test_perceptual_hash_separates_pictures():
    from PIL import Image, ImageDraw
    def im(x): i = Image.new('RGB', (200, 250), 'white'); ImageDraw.Draw(i).ellipse((x, 40, x+90, 130), fill='red'); return media.dhash(i)
    assert media.hamming([im(10)], [im(10)]) == 0 and media.hamming([im(10)], [im(100)]) > .05
