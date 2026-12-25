"""Regression tests for the independent release audit (docs/AUDIT.md)."""
import json, threading, types, pytest
from chaosfactory import config as C, core as K, db, jobs, pipeline, producer, worker
def fake(sb, out, q='720p', work=None, stage=None, cancelled=None, hook=None):
    if hook: hook()
    out.mkdir(parents=True, exist_ok=True); (out/'video.mp4').write_bytes(b'x'); return dict(id=sb['id'], title=sb['title'], premise=sb['premise'], category=sb['category'], structure='s', loop=False, duration=8, aspect='4:5', cast=['bobo'], environment='kitchen', fingerprint=None, visual=['0'*16]*8, render=dict(totalSeconds=1))
def send(c, story, **k): r = c.post('/api/jobs', json=dict(storyboard=story, quality='draft') | k); assert r.status_code == 202, r.text; return r.json()
def run(monkeypatch, hook=None): monkeypatch.setattr(worker, 'produce', lambda *a: fake(*a, hook=hook)); return worker.main(idle_exit=True)
def drop(c): return lambda: c.request('DELETE', '/api/me', json=dict(email=c.mail, password='correct horse'))
def test_account_deleted_during_a_render(user, story, monkeypatch):
    c = user(); j = send(c, story); d = user(); k = send(d, story); n = []
    assert run(monkeypatch, lambda: n or (n.append(1), drop(c)())) == 2  # the worker survives and serves the next person
    assert not (C.STORE/j['episode']).exists() and d.get(f"/api/jobs/{k['id']}").json()['state'] == 'COMPLETED'
def test_cancelled_render_that_fails_is_cancelled(app):
    with db.tx() as s: i = jobs.submit(s, 'e', dict(a=1))[0].id
    jobs.claim('w')
    with db.tx() as s: jobs.cancel(s, s.get(db.Job, i))
    jobs.fail('w', i, 'boom')
    with db.tx() as s: assert s.get(db.Job, i).state == 'CANCELLED'
def test_restarts_do_not_use_up_attempts(app):
    with db.tx() as s: i = jobs.submit(s, 'e', dict(a=1))[0].id
    for _ in range(6): assert jobs.claim('w').id == i; jobs.release('w', i)
    with db.tx() as s: j = s.get(db.Job, i); assert j.state == 'QUEUED' and j.attempts == 0
def test_private_ids_do_not_leak(user, client, story, monkeypatch):
    a, b = user(), user(); x, y = send(a, story)['episode'], send(b, story)['episode']; run(monkeypatch)
    with db.tx() as s: e = s.get(db.Episode, y); assert e.manifest['visualNearest'] is None; e.visibility = 'public'; e.manifest = {**e.manifest, 'visualNearest': dict(id=x)}
    r = client().get(f'/api/episodes/{y}'); assert r.status_code == 200 and x not in r.text
def test_deleted_episode_can_be_made_again(user, story, monkeypatch):
    c = user(); j = send(c, story); run(monkeypatch); assert c.delete(f"/api/episodes/{j['episode']}").status_code == 204
    k = send(c, story); assert k['state'] == 'QUEUED' and k['id'] != j['id']; run(monkeypatch); assert c.get(f"/api/episodes/{j['episode']}").status_code == 200
def test_an_episode_id_cannot_be_taken_over(user, story, monkeypatch):
    a, b = user(), user(); j = send(a, story); run(monkeypatch); m = dict(fake(story, C.STORE/'t'), title='mine now')
    with pytest.raises(ValueError): worker.register(m, types.SimpleNamespace(id=send(b, story)['id'], user_id=b.uid, episode_id=j['episode'], payload={}))
def test_exports_have_their_own_quota(user, story, monkeypatch):
    c = user(); j = send(c, story); run(monkeypatch)
    for p in ('square', 'x', 'tiktok', 'youtube', 'linkedin'): assert c.post(f"/api/episodes/{j['episode']}/export/{p}").status_code == 202
    send(c, story | dict(title='Another one'))
def test_resubmitting_counts_towards_the_day(user, story):
    from chaosfactory.auth import TIERS
    c = user(); codes = []
    for _ in range(TIERS['free']['renders_per_day']+1):
        r = c.post('/api/jobs', json=dict(storyboard=story, quality='draft')); codes.append(r.status_code)
        if r.status_code == 202: c.post(f"/api/jobs/{r.json()['id']}/cancel")
    assert codes[-1] == 429 and set(codes[:-1]) == {202}
def test_producer_hides_server_secrets(app, monkeypatch):
    seen = {}; real = producer.core
    def spy(cmd, *a, **k):
        if cmd == 'live': seen.update(k['env']); raise RuntimeError('no')
        return real(cmd, *a, **k)
    monkeypatch.setattr(producer, 'core', spy); monkeypatch.setenv('CF_SECRET', 'v'); monkeypatch.setenv('CF_DATABASE_URL', 'v'); monkeypatch.setenv('CF_OPENAI_MODEL', 'v')
    with db.tx() as s: producer.configure(s, provider='openai', live_token_budget=1000)
    producer.tick(day='2031-03-03', force=True); assert 'CF_OPENAI_MODEL' in seen and not {'CF_SECRET', 'CF_DATABASE_URL'} & set(seen)
def test_a_day_without_ideas_closes(app, monkeypatch):
    seeds = []; monkeypatch.setattr(producer, 'core', lambda c, p, **k: (seeds.append(p['seed']), dict(candidates=[]))[1])
    for _ in range(20):
        r = producer.tick(day='2031-03-04', force=True)
        if r['state'] == 'closed': break
    assert r['stoppedBy'] == 'ideas' and len(set(seeds)) == producer.DRY
def test_one_run_settings_are_not_saved(app):
    r = producer.tick(day='2031-03-05', force=True, target=1, quality='draft'); assert r['queued'] == 1
    with db.tx() as s: assert producer.cfg(s)['target'] == producer.DEFAULT['target'] and s.query(db.Job).one().payload['quality'] == 'draft'
def test_animatic_uses_the_isolated_renderer(story, monkeypatch, tmp_path):
    got = {}
    def r(*a, **k): got.update(k); raise pipeline.RenderError('stop')
    monkeypatch.setattr(worker, 'render', r)
    with pytest.raises(pipeline.RenderError): worker.animatic(story, tmp_path, lambda: False)
    assert len(got['only']) == 16 and callable(got['cancelled'])
