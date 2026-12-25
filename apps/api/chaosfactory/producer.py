"""Daily production without any chat assistant or human in the loop until review.
Persistent and restart-safe: each day has one Run row, and every episode is an idempotent job."""
import datetime as dt, json, logging, threading, time, zlib
from sqlalchemy import select, func
from . import config as C, jobs
from .core import core, provider_env
from .db import tx, now, setting, put_setting, Run, Idea, Job, Episode, Feedback, FINAL
log = logging.getLogger('cf.producer')
DEFAULT = dict(enabled=False, paused=False, target=3, candidates=20, quality='720p', animatic=True, review=True, max_render_minutes=240, max_active=3, similarity=.8, provider='deterministic', live_token_budget=0, hour=6)
DRY = 6  # rounds without a usable idea before the day is closed
def cfg(s): return setting(s, 'production', DEFAULT)
def configure(s, **k):
    c = cfg(s)
    for a, v in k.items():
        if a not in DEFAULT: raise ValueError(f'unknown setting {a}')
        c[a] = type(DEFAULT[a])(v)
    if not 1 <= c['target'] <= 24 or not 5 <= c['candidates'] <= 40 or c['quality'] not in C.QUALITY or not .3 <= c['similarity'] <= 1 or not 0 <= c['hour'] <= 23: raise ValueError('setting out of range')
    put_setting(s, 'production', c); return c
def history(s):
    """Oldest first, one entry per episode: the originality check only measures closeness to recent work."""
    L = {}
    for q in (select(Episode.fingerprint).order_by(Episode.created), select(Idea.fingerprint).join(Run, Idea.run_id == Run.id).where(Idea.decision == 'selected').order_by(Run.created)):
        for f in s.scalars(q):
            if f: L.setdefault(f['id'], f)
    return list(L.values())
def spent_minutes(s, run): return sum((j.result or {}).get('seconds', 0) for j in s.scalars(select(Job).where(Job.run_id == run.id)))/60
def tick(day=None, force=False, **over_settings):
    """Advance today's run by one step. Safe to call as often as you like, from any number of processes."""
    with tx() as s:
        c = cfg(s) | {k: v for k, v in over_settings.items() if v}
        if not force and (not c['enabled'] or c['paused']): return dict(state='paused' if c['paused'] else 'disabled')
        t = dt.datetime.now()
        if not force and day is None and t.hour < c['hour']: return dict(state='waiting', until=f"{c['hour']:02}:00")
        day = day or t.date().isoformat(); run = s.scalar(select(Run).where(Run.day == day))
        if not run:
            run = Run(day=day, target=c['target']); s.add(run); s.flush()
        if run.state == 'CLOSED': return dict(state='closed', day=day, **run.stats)
        js = s.scalars(select(Job).where(Job.run_id == run.id)).all(); good = [j for j in js if j.state in ('COMPLETED', 'WAITING_FOR_REVIEW')]; live = [j for j in js if j.state not in FINAL and j.state != 'WAITING_FOR_REVIEW']; bad = [j for j in js if j.state in ('FAILED', 'CANCELLED')]; mins = spent_minutes(s, run); hist = history(s); rid = run.id; run.target = c['target']; st = dict(run.stats or {}); dry = st.get('dry', 0); rounds = st.get('rounds', 0); live_left = c['live_token_budget']-st.get('liveTokens', 0)
        need = run.target-len(good)-len(live); over = mins >= c['max_render_minutes']; giving_up = len(bad) >= run.target*3; no_ideas = dry >= DRY
        if (len(good) >= run.target or over or giving_up or no_ideas) and not live:
            run.state = 'CLOSED'; run.closed = now(); run.stats = dict(produced=len(good), failed=len(bad), renderMinutes=round(mins, 1), stoppedBy='target' if len(good) >= run.target else 'budget' if over else 'failures' if giving_up else 'ideas'); out = dict(state='closed', day=day, **run.stats)
        else: out = None
    if out: report(day); return out
    slots = min(need, c['max_active']-len(live))
    if slots <= 0 or over or no_ideas or giving_up: return dict(state='working', day=day, done=len(good), active=len(live))
    seed = zlib.crc32(f'{day}:{len(js)}:{rounds}:{len(hist)}'.encode()); req = dict(seed=seed, count=c['candidates'], history=hist, threshold=c['similarity']); r = core('direct', req, timeout=300); mode = 'deterministic'; tokens = 0
    if c['provider'] != 'deterministic' and live_left > 0:
        try:
            l = core('live', dict(provider=c['provider'], prompt='A fresh everyday situation that goes wrong in a way nobody expects.', seed=seed, count=2, tokenBudget=live_left, history=hist), timeout=400, env=provider_env()); tokens = sum(l['usage'][k] for k in ('input', 'output'))
            if l.get('winner'): r['candidates'] = l['candidates']+r['candidates']; mode = 'live'
        except Exception as e: log.warning('live provider unavailable, using the built-in engine: %s', e)
    picked = 0; used = []
    with tx() as s:
        for x in r['candidates']:
            sb = x['storyboard']; fp = x['fingerprint']; why = ''
            if not x['critique']['pass']: why = f"critic score {x['critique']['score']}"
            elif not x['originality']['accepted']: why = x['originality']['reason']
            elif any(u['blueprint'] and u['blueprint'] == fp['blueprint'] for u in used+hist[-run.target*2:]): why = 'same situation used recently'
            elif picked >= slots: why = 'held in reserve'
            ok = not why; s.add(Idea(run_id=rid, storyboard=sb, critique=x['critique'], fingerprint=fp, originality=x['originality'], score=x['total'], decision='selected' if ok else 'rejected', reason=why))
            if ok: picked += 1; used.append(fp); jobs.submit(s, sb['id'], dict(storyboard=sb, quality=c['quality'], animatic=c['animatic'], review=c['review'], source='daily'), priority=7, run_id=rid)
        if not picked and not live:  # nothing original enough: relax repetition, never quality
            x = next((x for x in r['candidates'] if x['critique']['pass'] and x['originality']['accepted']), None)
            if x: jobs.submit(s, x['storyboard']['id'], dict(storyboard=x['storyboard'], quality=c['quality'], animatic=c['animatic'], review=c['review'], source='daily'), priority=7, run_id=rid); picked = 1
        run = s.get(Run, rid); run.stats = dict(rounds=rounds+1, dry=0 if picked else dry+1, liveTokens=st.get('liveTokens', 0)+tokens)
    return dict(state='queued' if picked else 'searching', day=day, queued=picked, considered=len(r['candidates']), mode=mode)
def report(day, days=1):
    """Daily (days=1) or weekly (days=7) report. Uses real rows only; missing data is reported as missing."""
    end = dt.date.fromisoformat(day); span = [(end-dt.timedelta(d)).isoformat() for d in range(days)]
    with tx() as s:
        runs = s.scalars(select(Run).where(Run.day.in_(span)).order_by(Run.day)).all(); ids = [r.id for r in runs]; js = s.scalars(select(Job).where(Job.run_id.in_(ids))).all(); ideas = s.scalars(select(Idea).where(Idea.run_id.in_(ids))).all(); eps = [e for e in (s.get(Episode, j.episode_id) for j in js if j.state in ('COMPLETED', 'WAITING_FOR_REVIEW')) if e]; votes = s.execute(select(func.count(Feedback.id), func.avg(Feedback.laugh)).where(Feedback.episode_id.in_([e.id for e in eps]))).one()
        d = dict(day=day, days=days, target=sum(r.target for r in runs), produced=len(eps), failed=sum(j.state == 'FAILED' for j in js), candidates=len(ideas), selected=sum(i.decision == 'selected' for i in ideas), rejections={}, renderMinutes=round(sum((j.result or {}).get('seconds', 0) for j in js)/60, 1), episodes=[dict(id=e.id, title=e.title, criticScore=e.score, visibility=e.visibility) for e in eps], errors=[j.error for j in js if j.error], feedback=dict(votes=votes[0], meanLaugh=round(votes[1], 2) if votes[0] else None))
        for i in ideas:
            if i.decision != 'selected': k = i.reason.split(' to ')[0].split(' score')[0]; d['rejections'][k] = d['rejections'].get(k, 0)+1
    p = C.VAR/'reports'; p.mkdir(exist_ok=True); n = f"{'weekly' if days == 7 else 'daily'}-{day}"; (p/f'{n}.json').write_text(json.dumps(d, indent=1)); L = [f"# {'Weekly' if days == 7 else 'Daily'} production, {day}", '', f"{d['produced']} of {d['target']} episodes finished in {d['renderMinutes']} render minutes. {d['candidates']} ideas considered, {d['failed']} failures.", '', *[f"- {e['title']} ({e['id']}), critic {e['criticScore']}, {e['visibility']}" for e in d['episodes']], '', f"Audience feedback: {d['feedback']['votes']} votes." if d['feedback']['votes'] else 'No audience feedback has been recorded yet.', 'Critic scores are craft heuristics, not a measure of laughter.']
    (p/f'{n}.md').write_text('\n'.join(L)+'\n'); return d
def main(stop=None, every=20):
    stop = stop or threading.Event(); log.info('producer started'); last = None
    while not stop.is_set():
        try:
            r = tick(); 
            if r != last: log.info('%s', r); last = r
            if r.get('state') == 'closed' and dt.date.fromisoformat(r['day']).weekday() == 6 and not (C.VAR/'reports'/f"weekly-{r['day']}.md").exists(): report(r['day'], 7)
        except Exception: log.exception('production tick failed')
        stop.wait(every)
