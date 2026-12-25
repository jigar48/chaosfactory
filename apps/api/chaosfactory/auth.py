"""Passwords (scrypt), opaque sessions, tiers, rate limits. Tokens are stored hashed."""
import datetime as dt, hashlib, hmac, os, re, secrets, threading, time
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, func
from .db import tx, now, User, Session, Job, JobEvent, Project
COOKIE = 'cf_session'; EMAIL = re.compile(r'^[^@\s]{1,64}@[^@\s]{1,180}\.[^@\s.]{2,}$')
# Entitlements only. There is no billing integration and no price attached to any tier.
TIERS = {'free': dict(projects=20, renders_per_day=5, active_jobs=2, max_seconds=20, qualities=['draft', '480p', '720p'], live=False), 'creator': dict(projects=200, renders_per_day=30, active_jobs=4, max_seconds=60, qualities=['draft', '480p', '720p', '1080p'], live=True), 'studio': dict(projects=2000, renders_per_day=200, active_jobs=10, max_seconds=60, qualities=['draft', '480p', '720p', '1080p', '4k'], live=True)}
def _h(t): return hashlib.sha256(t.encode()).hexdigest()
def hash_pw(p): s = os.urandom(16); return f"scrypt${s.hex()}${hashlib.scrypt(p.encode(), salt=s, n=2**14, r=8, p=1).hex()}"
def check_pw(p, h):
    try: _, s, d = h.split('$'); return hmac.compare_digest(hashlib.scrypt(p.encode(), salt=bytes.fromhex(s), n=2**14, r=8, p=1).hex(), d)
    except ValueError: return False
DUMMY = hash_pw(secrets.token_hex(8))
def create_user(s, email, password, name='', role='user', tier='free'):
    email = email.strip().lower()
    if not EMAIL.match(email): raise HTTPException(422, 'Enter a valid email address.')
    if not 10 <= len(password) <= 200: raise HTTPException(422, 'Use a password of at least 10 characters.')
    if s.scalar(select(User).where(User.email == email)): raise HTTPException(409, 'That email cannot be registered. Try signing in.')
    u = User(email=email, password=hash_pw(password), name=re.sub(r'[<>\x00-\x1f]', '', name)[:60], role=role, tier=tier); s.add(u); s.flush(); return u
def open_session(s, u): t = secrets.token_urlsafe(32); s.add(Session(token=_h(t), user_id=u.id, expires=now()+dt.timedelta(days=30))); return t
def token_of(r: Request):
    a = r.headers.get('authorization', ''); return a[7:] if a.lower().startswith('bearer ') else r.cookies.get(COOKIE)
def current(r: Request):
    t = token_of(r)
    if not t: return None
    with tx() as s:
        x = s.get(Session, _h(t))
        if not x or x.expires < now(): return None
        u = s.get(User, x.user_id); return None if not u or u.disabled else u
def user(u=Depends(current)):
    if not u: raise HTTPException(401, 'Sign in first.')
    return u
def admin(u=Depends(user)):
    if u.role != 'admin': raise HTTPException(403, 'This needs an administrator account.')
    return u
def close_session(s, r):
    t = token_of(r); x = t and s.get(Session, _h(t))
    if x: s.delete(x)
_L, _lk = {}, threading.Lock()
def hit(name, who, n, per):
    """Sliding window. Process-local: put a shared limiter in front when running several API processes."""
    k = (name, who); t = time.time()
    with _lk:
        q = [x for x in _L.get(k, []) if x > t-per]
        if len(q) >= n: raise HTTPException(429, 'Too many requests. Wait a moment and try again.', {'Retry-After': str(int(per-(t-q[0]))+1)})
        q.append(t); _L.pop(k, None); _L[k] = q
        while len(_L) > 20000: _L.pop(next(iter(_L)))  # drop the least recently used, never everyone
def limit(name, n, per): 
    def d(r: Request): hit(name, r.client.host if r.client else '?', n, per)
    return d
BUSY = Job.state.notin_(('COMPLETED', 'FAILED', 'CANCELLED', 'WAITING_FOR_REVIEW'))
def quota(s, u, quality, seconds, kind='render'):
    T = TIERS.get(u.tier, TIERS['free'])
    if u.role == 'admin': return
    day = now()-dt.timedelta(days=1); mine = lambda *w: s.scalar(select(func.count(Job.id)).where(Job.user_id == u.id, Job.kind == kind, *w)); again = s.scalar(select(func.count(JobEvent.id)).join(Job, JobEvent.job_id == Job.id).where(Job.user_id == u.id, Job.kind == kind, JobEvent.note == 'submitted again', JobEvent.at > day))
    if kind == 'export':
        if mine(BUSY) >= 9: raise HTTPException(429, 'Wait for one of your exports to finish first.')
        if mine(Job.created > day)+again >= 40: raise HTTPException(429, 'You have used all of today\'s exports.')
        return
    if quality not in T['qualities']: raise HTTPException(403, f'{quality} is not included in the {u.tier} tier.')
    if seconds > T['max_seconds']: raise HTTPException(403, f"Your tier renders scenes of up to {T['max_seconds']} seconds.")
    if mine(BUSY) >= T['active_jobs']: raise HTTPException(429, 'Wait for one of your renders to finish first.')
    if mine(Job.created > day)+again >= T['renders_per_day']: raise HTTPException(429, 'You have used all of today\'s renders.')
