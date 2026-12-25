import copy, json, re
from chaosfactory import db, jobs, config as C
from chaosfactory.schemas import Storyboard
def ep(eid='ep', uid=None, vis='private', mf=None):
    with db.tx() as s: s.add(db.Episode(id=eid, user_id=uid, title='T', category='Food comedy', manifest=dict(premise='p', structure='rule_of_three', loop=False, duration=5, aspect='4:5', cast=['bobo'], environment='kitchen'), fingerprint=None, visual=None, visibility=vis))
    d = C.STORE/eid; d.mkdir(parents=True, exist_ok=True); (d/'video.mp4').write_bytes(b'0'*50); (C.VAR/'secret.txt').write_text('x')
def test_health_and_registry(client):
    c = client(); assert c.get('/api/health').json()['ok']; r = c.get('/api/registry').json(); assert len(r['characters']) == 10 and len(r['actions']) >= 100; q = c.get('/api/ready'); assert q.json()['database'] and q.json()['core']
def test_headers(client): h = client().get('/api/health').headers; assert h['x-content-type-options'] == 'nosniff' and h['x-frame-options'] == 'DENY' and h['x-request-id']
def test_accounts(client, user):
    c = user(); assert c.get('/api/me').json()['tier'] == 'free'; assert client().get('/api/me').status_code == 401; assert client().post('/api/auth/login', json=dict(email=c.mail, password='wrong wrong')).status_code == 401; d = client(); assert d.post('/api/auth/login', json=dict(email=c.mail.upper(), password='correct horse')).status_code == 200; d.post('/api/auth/logout'); assert d.get('/api/me').status_code == 401; assert client().post('/api/auth/register', json=dict(email=c.mail, password='correct horse')).status_code == 409; assert client().post('/api/auth/register', json=dict(email='a@example.com', password='short')).status_code == 422
    with db.tx() as s: u = s.query(db.User).first(); assert 'horse' not in u.password; assert all(len(x.token) == 64 for x in s.query(db.Session))
def test_login_is_rate_limited(client): c = client(); r = [c.post('/api/auth/login', json=dict(email='x@example.com', password='nope')).status_code for _ in range(12)]; assert r[0] == 401 and r[-1] == 429
def test_generate_is_labelled_and_screened(client):
    c = client(); r = c.post('/api/generate', json=dict(prompt='Bobo and a letter', count=3, seed=3)).json(); assert r['mode'] == 'deterministic' and len(r['candidates']) == 3; assert c.post('/api/generate', json=dict(prompt='murder scene')).status_code == 422; assert c.post('/api/generate', json=dict(prompt='pikachu goes shopping')).status_code == 422; assert c.post('/api/generate', json=dict(provider='openai')).status_code == 403
def test_unconfigured_provider_is_honest(user): assert user(tier='creator').post('/api/generate', json=dict(provider='openai', prompt='tea')).status_code == 503
def test_projects_are_private_and_versioned(user, story):
    a, b = user(), user(); r = a.post('/api/projects', json=dict(title='P', storyboard=story)); assert r.status_code == 201, r.text; i = r.json()['id']; assert b.get(f'/api/projects/{i}').status_code == 404 and b.put(f'/api/projects/{i}', json=dict(title='x', storyboard=story)).status_code == 404 and b.delete(f'/api/projects/{i}').status_code == 404
    assert a.put(f'/api/projects/{i}', json=dict(title='Q', storyboard=story, version=1)).json()['version'] == 2; assert a.put(f'/api/projects/{i}', json=dict(title='Z', storyboard=story, version=1)).status_code == 409; assert a.post(f'/api/projects/{i}/duplicate').status_code == 201; assert len(a.get('/api/projects').json()) == 2; assert a.get(f'/api/projects/{i}').json()['storyboard'] == story
def test_render_requests(client, user, story):
    a, b = user(), user(); assert client().post('/api/jobs', json=dict(storyboard=story)).status_code == 401; r = a.post('/api/jobs', json=dict(storyboard=story, quality='draft')); assert r.status_code == 202, r.text; j = r.json(); assert j['state'] == 'QUEUED'; assert a.post('/api/jobs', json=dict(storyboard=story, quality='draft')).json()['id'] == j['id'], 'idempotent'; assert b.get(f"/api/jobs/{j['id']}").status_code == 404 and b.post(f"/api/jobs/{j['id']}/cancel").status_code == 404
    assert [x['state'] for x in a.get(f"/api/jobs/{j['id']}").json()['history']] == ['CREATED', 'VALIDATING', 'QUEUED']; assert a.post(f"/api/jobs/{j['id']}/cancel").json()['state'] == 'CANCELLED'; assert a.post(f"/api/jobs/{j['id']}/cancel").status_code == 409; assert a.post(f"/api/jobs/{j['id']}/retry").json()['state'] == 'QUEUED'; assert a.post('/api/jobs', json=dict(storyboard=story, quality='4k')).status_code == 403
def test_quota(user, story):
    a = user(); codes = []
    for i in range(4): s = copy.deepcopy(story); s['seed'] = i; codes.append(a.post('/api/jobs', json=dict(storyboard=s, quality='draft')).status_code)
    assert codes == [202, 202, 429, 429]
def test_hostile_storyboards(user, story):
    a = user()
    for f in (lambda s: s.update(id='../../x'), lambda s: s.update(code='import os'), lambda s: s['events'].append(dict(t=1, kind='python', code='x')), lambda s: s['cast'][0].update(character='__proto__'), lambda s: s['format'].update(duration=9999), lambda s: s['scenes'][0].update(environment='/etc/passwd')):
        s = copy.deepcopy(story); f(s); assert a.post('/api/jobs', json=dict(storyboard=s)).status_code == 422
    assert a.post('/api/generate', content=b'x'*1_100_000, headers={'content-type': 'application/json'}).status_code == 413
def test_media_access_and_traversal(client, user):
    a, b = user(), user(); ep('mine', a.uid); ep('pub', a.uid, 'public'); assert a.get('/api/media/mine/video.mp4').status_code == 200; assert b.get('/api/media/mine/video.mp4').status_code == 404 and client().get('/api/media/mine/video.mp4').status_code == 404; assert client().get('/api/media/pub/video.mp4').status_code == 200; assert client().get('/api/media/pub/video.mp4', headers={'range': 'bytes=0-9'}).status_code == 206
    for u in ('/api/media/pub/..%2F..%2Fsecret.txt', '/api/media/..%2Fx/video.mp4', '/api/media/pub/manifest.json', '/api/media/pub/%2e%2e/secret.txt', '/api/media/pub/youtube_shorts.mp4'): assert client().get(u).status_code == 404, u
def test_publishing_needs_review(client, user):
    a, ad = user(), user('admin'); ep('mine', a.uid); assert client().get('/api/episodes').json()['total'] == 0; assert a.post('/api/episodes/mine/submit').json()['visibility'] == 'review'; assert client().get('/api/episodes').json()['total'] == 0; assert a.patch('/api/admin/episodes/mine', json=dict(visibility='public')).status_code == 403; assert ad.patch('/api/admin/episodes/mine', json=dict(visibility='public')).status_code == 200; assert client().get('/api/episodes?q=bobo').json()['total'] == 1 and client().get('/api/episodes?character=boo').json()['total'] == 0
def test_feedback_is_separate_from_model_scores(client):
    ep('pub', None, 'public'); c = client(); assert c.get('/api/episodes/pub').json()['feedback'] == dict(votes=0, meanLaugh=None); c.post('/api/episodes/pub/feedback', json=dict(laugh=1)); assert c.post('/api/episodes/pub/feedback', json=dict(laugh=3)).json() == dict(votes=1, meanLaugh=3); assert c.post('/api/episodes/pub/feedback', json=dict(laugh=9)).status_code == 422; assert c.post('/api/episodes/pub/report', json=dict(reason='too loud')).status_code == 202
    with db.tx() as s: assert s.get(db.Episode, 'pub').score == 0
def test_admin_only(client, user):
    a, ad = user(), user('admin')
    for m, u in (('GET', '/api/admin/overview'), ('POST', '/api/admin/production/run'), ('PATCH', '/api/admin/production')): assert a.request(m, u, json={}).status_code == 403 and client().request(m, u, json={}).status_code == 401
    assert ad.get('/api/admin/overview').status_code == 200; assert ad.patch('/api/admin/production', json=dict(target=5)).json()['target'] == 5; assert ad.patch('/api/admin/production', json=dict(target=500)).status_code == 422
def test_cross_origin_writes_are_refused(user): assert user().post('/api/projects', json={}, headers={'origin': 'https://evil.example'}).status_code == 403
def test_export_and_delete_account(client, user, story):
    a = user(); a.post('/api/projects', json=dict(title='P', storyboard=story)); ep('mine', a.uid); d = a.get('/api/me/export').json(); assert len(d['projects']) == 1 and len(d['episodes']) == 1; assert 'scrypt' not in json.dumps(d); assert a.request('DELETE', '/api/me', json=dict(email=a.mail, password='nope nope no')).status_code == 403; assert a.request('DELETE', '/api/me', json=dict(email=a.mail, password='correct horse')).status_code == 204; assert not (C.STORE/'mine').exists()
    with db.tx() as s: assert s.query(db.User).count() == s.query(db.Project).count() == s.query(db.Episode).count() == 0
def test_analytics_store_counts_only(client):
    c = client(); [c.post('/api/analytics', json=dict(name='view')) for _ in range(3)]
    with db.tx() as s: m = s.query(db.Metric).one(); assert m.n == 3 and set(db.Metric.__table__.columns.keys()) == {'day', 'name', 'episode_id', 'n'}
def test_contract_matches_the_core():
    """Every launch storyboard and generated draft must survive the Python contract unchanged."""
    from chaosfactory.core import core
    L = [x['storyboard'] for x in core('launch')]+[x['storyboard'] for x in core('direct', dict(seed=77, count=20))['candidates']]; assert len(L) >= 40
    for s in L: assert Storyboard.model_validate(s).plain() == s, s['id']
def test_schema_has_no_drift(): 
    from alembic.autogenerate import compare_metadata; from alembic.migration import MigrationContext
    with db.engine.connect() as c: assert compare_metadata(MigrationContext.configure(c), db.Base.metadata) == []
def test_logs_are_redacted():
    import logging, runpy, sys, pytest; src = (C.ROOT/'apps/api/chaosfactory/__main__.py').read_text(); ns = {}; exec(src.split('def main')[0].replace('from . import config as C', ''), ns); r = logging.LogRecord('x', 20, '', 0, 'key sk-abcdef1234567 Bearer abc.def postgres://u:pw@h/db', (), None); ns['Redact']().filter(r); assert not re.search('abcdef|abc.def|:pw', r.msg)
