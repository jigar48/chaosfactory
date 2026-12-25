import datetime as dt, json, threading
from chaosfactory import db, jobs, producer, config as C
def add(eid='e', **k):
    with db.tx() as s: j, _ = jobs.submit(s, eid, dict(storyboard={'id': eid}), **k); return j.id
def get(i):
    with db.tx() as s: return s.get(db.Job, i)
def test_two_workers_never_share_a_job(app):
    ids = {add(f'e{i}') for i in range(12)}; got = []; L = threading.Lock()
    def w(n):
        while (j := jobs.claim(n)):
            with L: got.append(j.id)
    T = [threading.Thread(target=w, args=(f'w{i}',)) for i in range(4)]; [t.start() for t in T]; [t.join() for t in T]; assert sorted(got) == sorted(ids)
def test_priority(app): a = add('slow', priority=9); b = add('fast', priority=1); assert jobs.claim('w').id == b and jobs.claim('w').id == a
def test_crash_recovery_then_giving_up(app):
    i = add()
    for n in range(C.MAX_ATTEMPTS):
        assert jobs.claim('w').id == i
        with db.tx() as s: s.get(db.Job, i).lease = db.now()-dt.timedelta(seconds=1)
        jobs.recover()
    assert get(i).state == 'FAILED' and get(i).attempts == C.MAX_ATTEMPTS
def test_late_worker_cannot_overwrite(app):
    i = add(); jobs.claim('old')
    with db.tx() as s: s.get(db.Job, i).lease = db.now()-dt.timedelta(seconds=1)
    assert jobs.claim('new').id == i; assert jobs.beat('old', i) is True; assert jobs.finish('old', i) is False; jobs.stage('old', i, 'ENCODING'); assert get(i).state == 'PREPARING'; assert jobs.finish('new', i) and get(i).state == 'COMPLETED'
def test_retry_waits_and_stops(app):
    i = add(); jobs.claim('w'); jobs.fail('w', i, 'boom'); j = get(i); assert j.state == 'QUEUED' and j.run_after > db.now() and jobs.claim('w') is None; add('perm'); p = jobs.claim('w'); jobs.fail('w', p.id, 'bad input', retry=False); assert get(p.id).state == 'FAILED'
def test_cancel_running(app):
    i = add(); jobs.claim('w')
    with db.tx() as s: assert jobs.cancel(s, s.get(db.Job, i))
    assert jobs.beat('w', i) is True; assert get(i).state in db.RUNNING; assert jobs.finish('w', i, 'CANCELLED')
def test_same_request_is_one_job(app): assert add('x') == add('x')
def done(rid, state='WAITING_FOR_REVIEW'):
    n = 0
    while (j := jobs.claim('w')):
        with db.tx() as s: s.add(db.Episode(id=j.episode_id, title=j.payload['storyboard']['title'], category='c', manifest={}, fingerprint=next((i.fingerprint for i in s.query(db.Idea) if i.storyboard['id'] == j.episode_id), None), visual=None))
        jobs.finish('w', j.id, state, dict(seconds=60)); n += 1
    return n
def test_daily_production_reaches_its_target_and_reports(app):
    with db.tx() as s: producer.configure(s, target=3, enabled=True)
    for _ in range(8):
        r = producer.tick(day='2031-05-04', force=True)
        if r['state'] == 'closed': break
        done(r)
    assert r['state'] == 'closed' and r['produced'] == 3; assert producer.tick(day='2031-05-04', force=True)['state'] == 'closed'
    with db.tx() as s: assert s.query(db.Run).count() == 1 and s.query(db.Job).count() == 3; I = s.query(db.Idea).all(); assert len(I) >= 20 and all(i.reason for i in I if i.decision == 'rejected'); picks = [i.fingerprint['blueprint'] for i in I if i.decision == 'selected']; assert len(set(picks)) == 3
    d = json.loads((C.VAR/'reports/daily-2031-05-04.json').read_text()); assert d['produced'] == 3 and d['feedback'] == dict(votes=0, meanLaugh=None); assert producer.report('2031-05-04', 7)['produced'] == 3
def test_pause_and_budget(app):
    assert producer.tick()['state'] == 'disabled'
    with db.tx() as s: producer.configure(s, enabled=True, paused=True)
    assert producer.tick()['state'] == 'paused'
    with db.tx() as s: producer.configure(s, paused=False, target=6, max_active=1, max_render_minutes=1)
    producer.tick(day='2031-01-02', force=True); done(1); r = producer.tick(day='2031-01-02', force=True); assert r['state'] == 'closed' and r['stoppedBy'] == 'budget' and r['produced'] == 1
def test_failures_do_not_loop_forever(app):
    with db.tx() as s: producer.configure(s, target=1)
    for _ in range(12):
        r = producer.tick(day='2031-02-02', force=True)
        if r['state'] == 'closed': break
        while (j := jobs.claim('w')): jobs.fail('w', j.id, 'broken', retry=False)
    assert r['stoppedBy'] == 'failures' and r['produced'] == 0
