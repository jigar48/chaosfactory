"""Durable job queue on the relational database. One UPDATE claims a job, so workers cannot double-run it."""
import datetime as dt, hashlib, json
from sqlalchemy import select, update, func
from . import config as C
from .db import tx, now, Job, JobEvent, Worker, RUNNING, FINAL
def key(payload, *extra): return hashlib.sha256(json.dumps([payload, *extra], sort_keys=True).encode()).hexdigest()[:40]
def log(s, job, state, note=None): job.state = state; s.add(JobEvent(job_id=job.id, state=state, note=note))
def submit(s, episode_id, payload, user_id=None, priority=5, run_id=None, kind='render', idem=None):
    """Idempotent: the same key returns the existing job unless it was cancelled or failed for good."""
    k = idem or key(payload, user_id, episode_id); j = s.scalar(select(Job).where(Job.key == k))
    if j:
        if j.state in ('FAILED', 'CANCELLED'): j.attempts = 0; j.cancel = False; j.error = None; j.progress = 0; j.finished = None; j.run_after = now(); log(s, j, 'QUEUED', 'submitted again')
        return j, False
    j = Job(episode_id=episode_id, payload=payload, user_id=user_id, priority=priority, run_id=run_id, kind=kind, key=k); s.add(j); s.flush(); [log(s, j, x) for x in ('CREATED', 'VALIDATING', 'QUEUED')]; return j, True
def recover():
    """Return jobs whose worker stopped renewing its lease."""
    n = 0
    with tx() as s:
        for j in s.scalars(select(Job).where(Job.state.in_(RUNNING), Job.lease < now())).all():
            n += 1; j.worker_id = None; j.lease = None
            if j.cancel: log(s, j, 'CANCELLED', 'cancelled while its worker was away'); j.finished = now()
            elif j.attempts >= j.max_attempts: log(s, j, 'FAILED', 'worker lost'); j.error = 'The render worker stopped repeatedly.'; j.finished = now()
            else: log(s, j, 'RETRYING', 'worker lost; finished frames will be reused'); log(s, j, 'QUEUED')
    return n
def claim(worker):
    recover()
    with tx() as s:
        for jid in s.scalars(select(Job.id).where(Job.state == 'QUEUED', Job.run_after <= now(), Job.cancel.is_(False)).order_by(Job.priority, Job.created).limit(5)).all():
            r = s.execute(update(Job).where(Job.id == jid, Job.state == 'QUEUED').values(state='PREPARING', worker_id=worker, attempts=Job.attempts+1, started=func.coalesce(Job.started, now()), lease=now()+dt.timedelta(seconds=C.LEASE)))
            if r.rowcount == 1: s.add(JobEvent(job_id=jid, state='PREPARING', note=worker)); s.flush(); return s.get(Job, jid, populate_existing=True)
    return None
def owned(j, worker): return j and j.worker_id == worker and j.state in RUNNING
def beat(worker, job_id=None, info=None):
    """Heartbeat. Returns True when the running job should stop (cancelled, or lost to another worker)."""
    with tx() as s:
        w = s.get(Worker, worker)
        if not w: w = Worker(id=worker, info=info or {}); s.add(w)
        w.seen = now(); w.job_id = job_id
        if job_id:
            j = s.get(Job, job_id)
            if not owned(j, worker): return True
            j.lease = now()+dt.timedelta(seconds=C.LEASE); return j.cancel
    return False
def stage(worker, job_id, state, progress=None):
    with tx() as s:
        j = s.get(Job, job_id)
        if not owned(j, worker): return
        if j.state != state: log(s, j, state)
        if progress is not None: j.progress = round(progress, 4)
def fail(worker, job_id, error, retry=True):
    with tx() as s:
        j = s.get(Job, job_id)
        if not owned(j, worker): return
        j.error = str(error)[:500]; j.worker_id = None; j.lease = None
        if j.cancel: log(s, j, 'CANCELLED'); j.finished = now()
        elif retry and j.attempts < j.max_attempts: j.run_after = now()+dt.timedelta(seconds=min(300, 5*2**j.attempts)); log(s, j, 'RETRYING', j.error); log(s, j, 'QUEUED')
        else: log(s, j, 'FAILED', j.error); j.finished = now()
def release(worker, job_id):
    """Planned shutdown: hand the job back without using up an attempt. Finished frames are kept."""
    with tx() as s:
        j = s.get(Job, job_id)
        if not owned(j, worker): return
        j.worker_id = None; j.lease = None
        if j.cancel: log(s, j, 'CANCELLED'); j.finished = now()
        else: j.attempts = max(0, j.attempts-1); j.run_after = now(); log(s, j, 'RETRYING', 'worker is shutting down'); log(s, j, 'QUEUED')
def forget(s, episode_id):
    """The episode was deleted: stop its open jobs and free the keys of finished ones, so the same scene can be made again."""
    for j in s.scalars(select(Job).where(Job.episode_id == episode_id)).all(): cancel(s, j); j.key = f'{j.key[:40]}:{j.id}'
def finish(worker, job_id, state='COMPLETED', result=None):
    with tx() as s:
        j = s.get(Job, job_id)
        if not owned(j, worker): return False
        j.worker_id = None; j.lease = None; j.result = result; j.finished = now()
        if state == 'COMPLETED': j.progress = 1; j.error = None
        log(s, j, state); return True
def cancel(s, j):
    if j.state in FINAL or j.state == 'WAITING_FOR_REVIEW': return False
    j.cancel = True
    if j.state in ('QUEUED', 'CREATED', 'VALIDATING', 'RETRYING'): log(s, j, 'CANCELLED'); j.finished = now()
    return True
