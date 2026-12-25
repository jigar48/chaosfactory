"""HTTP API. Everything that reaches the renderer has passed schemas.py, the core validator and a quota check."""
import asyncio, datetime as dt, hashlib, json, logging, re, secrets, shutil, time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, func, text, update
from . import auth, config as C, jobs, producer
from .core import core, registry, provider_env, CoreError, CoreBusy
from .db import *
from .db import Report as ReportRow
from .media import PRESETS
from .moderation import screen
from .schemas import Storyboard
log = logging.getLogger('cf.api'); SLUG = re.compile(r'^[a-z0-9][a-z0-9_-]{0,88}$'); FILES = {'video.mp4': 'video/mp4', 'poster.jpg': 'image/jpeg', 'thumb.jpg': 'image/jpeg', 'contact.jpg': 'image/jpeg', 'subtitles.srt': 'application/x-subrip', 'storyboard.json': 'application/json'}
@asynccontextmanager
async def life(app):
    if C.ENV == 'production' and len(C.SECRET) < 32: raise RuntimeError('CF_SECRET must be at least 32 characters in production')
    migrate(); yield
class BodyLimit:
    """Counts bytes as they arrive, so chunked requests without a length header are limited too."""
    def __init__(self, app, size=1_000_000): self.app, self.size = app, size
    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http': return await self.app(scope, receive, send)
        h = dict(scope['headers']).get(b'content-length', b'0'); body, n, more = [], 0, True
        async def no(code, m): await JSONResponse({'detail': m}, code)(scope, receive, send)
        if not h.isdigit(): return await no(400, 'The request length is not valid.')
        if int(h) > self.size: return await no(413, 'That request is too large.')
        if scope['method'] in ('GET', 'HEAD', 'OPTIONS'): return await self.app(scope, receive, send)
        while more:
            m = await receive()
            if m['type'] == 'http.disconnect': return
            n += len(m.get('body', b'')); body.append(m.get('body', b'')); more = m.get('more_body', False)
            if n > self.size: return await no(413, 'That request is too large.')
        sent = False
        async def replay():
            nonlocal sent
            if sent: return await receive()
            sent = True; return {'type': 'http.request', 'body': b''.join(body), 'more_body': False}
        await self.app(scope, replay, send)
app = FastAPI(title='ChaosFactory', version='1.0.0', lifespan=life, docs_url='/api/docs', openapi_url='/api/openapi.json', redoc_url=None)
app.add_middleware(CORSMiddleware, allow_origins=C.CORS, allow_credentials=True, allow_methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'], allow_headers=['content-type', 'authorization'])
@app.middleware('http')
async def guard(r: Request, nxt):
    rid = secrets.token_hex(6); t = time.time()
    o = r.headers.get('origin')  # cookie sessions only accept writes from known origins
    if r.method not in ('GET', 'HEAD', 'OPTIONS') and o and o not in C.CORS and o != f'{r.url.scheme}://{r.headers.get("host")}': return JSONResponse({'detail': 'This origin is not allowed.'}, 403)
    x = await nxt(r); x.headers.update({'X-Request-Id': rid, 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'same-origin', 'X-Frame-Options': 'DENY', 'Cross-Origin-Resource-Policy': 'cross-origin' if r.url.path.startswith('/api/media/') else 'same-site'})
    log.info(json.dumps(dict(rid=rid, m=r.method, p=r.url.path, s=x.status_code, ms=round((time.time()-t)*1000)))); return x
app.add_middleware(BodyLimit)
@app.exception_handler(RequestValidationError)
async def bad(r, e): return JSONResponse({'detail': 'Some fields are not valid.', 'issues': [{'path': '.'.join(map(str, i['loc'][1:])), 'message': i['msg'], 'level': 'error'} for i in e.errors()[:20]]}, 422)
@app.exception_handler(CoreError)
async def broken(r, e):
    if isinstance(e, CoreBusy): return JSONResponse({'detail': 'The writers are busy. Try again in a moment.'}, 503, {'Retry-After': '5'})
    log.error('core: %s', e); return JSONResponse({'detail': 'The comedy engine could not finish that request.'}, 502)
class B(BaseModel): model_config = ConfigDict(extra='forbid')
class Login(B): email: str = Field(max_length=254); password: str = Field(max_length=200)
class Register(Login): name: str = Field('', max_length=60)
class Gen(B): prompt: str = Field('', max_length=600); provider: Literal['deterministic', 'anthropic', 'openai', 'ollama', 'mlx'] = 'deterministic'; character: Optional[str] = Field(None, max_length=40); environment: Optional[str] = Field(None, max_length=40); category: Optional[str] = Field(None, max_length=60); loop: Optional[bool] = None; aspect: Literal['9:16', '16:9', '1:1', '4:5'] = '4:5'; count: int = Field(8, ge=1, le=20); seed: Optional[int] = Field(None, ge=0, le=2**31-1)
class ProjectIn(B): title: str = Field(min_length=1, max_length=200); storyboard: Storyboard; version: Optional[int] = None
class RenderIn(B): storyboard: Storyboard; quality: Literal['draft', '480p', '720p', '1080p', '4k'] = 'draft'
class Vote(B): laugh: int = Field(ge=0, le=4); note: Optional[str] = Field(None, max_length=500)
class Ping(B): name: Literal['view', 'complete', 'share', 'create']; episode: str = Field('', max_length=90)
class Why(B): reason: str = Field(min_length=3, max_length=500)
class Patch(B): visibility: Literal['private', 'review', 'public']
class Prod(B): enabled: Optional[bool] = None; paused: Optional[bool] = None; target: Optional[int] = None; candidates: Optional[int] = None; quality: Optional[str] = None; animatic: Optional[bool] = None; review: Optional[bool] = None; max_render_minutes: Optional[int] = None; max_active: Optional[int] = None; similarity: Optional[float] = None; provider: Optional[Literal['deterministic', 'anthropic', 'openai', 'ollama', 'mlx']] = None; live_token_budget: Optional[int] = Field(None, ge=0, le=2_000_000); hour: Optional[int] = None
def me(u): return dict(id=u.id, email=u.email, name=u.name, role=u.role, tier=u.tier, limits=auth.TIERS.get(u.tier))
def jview(j): return dict(id=j.id, kind=j.kind, episode=j.episode_id, state=j.state, progress=j.progress, attempts=j.attempts, error=j.error, quality=j.payload.get('quality'), preset=j.payload.get('preset'), title=(j.payload.get('storyboard') or {}).get('title'), created=j.created, finished=j.finished, result=j.result)
def eview(e, full=False, owner=True):
    m = e.manifest; b = f'/api/media/{e.id}'; d = dict(id=e.id, title=e.title, premise=m['premise'], category=e.category, structure=m['structure'], loop=m['loop'], duration=m['duration'], aspect=m['aspect'], cast=m['cast'], environment=m['environment'], visibility=e.visibility, source=e.source, video=f'{b}/video.mp4', poster=f'{b}/poster.jpg', thumb=f'{b}/thumb.jpg', created=e.created); return d | (dict(manifest=m if owner else {k: v for k, v in m.items() if k != 'visualNearest'}, exports=e.exports) if full else {})
def can(e, u): return e and (e.visibility == 'public' or u and (u.role == 'admin' or e.user_id == u.id))
def ensure_episode(s, eid, u):
    e = s.get(Episode, eid) if SLUG.match(eid) else None
    if not can(e, u): raise HTTPException(404, 'That episode does not exist.')
    return e
# ---- system
@app.get('/api/health')
def health(): return dict(ok=True, version=app.version)
@app.get('/api/ready')
def ready():
    out = {}
    try:
        with tx() as s: s.execute(text('select 1')); alive = s.scalar(select(func.count(Worker.id)).where(Worker.seen > now()-dt.timedelta(seconds=60))); out['database'] = True; out['workers'] = alive
    except Exception: out['database'] = False
    try: registry(); out['core'] = True
    except Exception: out['core'] = False
    out['assets'] = all((C.ROOT/f'assets/build/{k}.blend').exists() for k in ('characters', 'props', 'environments')); out['ffmpeg'] = shutil.which(C.FFMPEG) is not None; out['diskFreeMB'] = shutil.disk_usage(C.VAR).free >> 20; ok = out['database'] and out['core'] and out['assets'] and out['ffmpeg']; return JSONResponse(dict(ready=ok, **out), 200 if ok else 503)
@app.get('/api/registry')
def reg(): return registry()
@app.get('/api/providers')
def providers(u=Depends(auth.user)):
    return core('providers', env=provider_env())
# ---- accounts
@app.post('/api/auth/register', status_code=201, dependencies=[Depends(auth.limit('register', 5, 3600))])
def reg_user(b: Register, r: Request, x: Response):
    with tx() as s: u = auth.create_user(s, b.email, b.password, b.name); t = auth.open_session(s, u); audit(s, u.id, 'register')
    _cookie(x, t, r); return me(u) | {'token': t}
def _cookie(x, t, r): x.set_cookie(auth.COOKIE, t, max_age=30*86400, httponly=True, samesite='lax', secure=r.url.scheme == 'https' or C.ENV == 'production', path='/')
@app.post('/api/auth/login', dependencies=[Depends(auth.limit('login', 10, 300))])
def login(b: Login, r: Request, x: Response):
    auth.hit('login-account', b.email.strip().lower(), 20, 900)
    with tx() as s:
        u = s.scalar(select(User).where(User.email == b.email.strip().lower())); ok = auth.check_pw(b.password, u.password if u else auth.DUMMY)
        if not u or not ok or u.disabled: raise HTTPException(401, 'The email or password is not right.')
        t = auth.open_session(s, u)
    _cookie(x, t, r); return me(u) | {'token': t}
@app.post('/api/auth/logout', status_code=204)
def logout(r: Request, x: Response):
    with tx() as s: auth.close_session(s, r)
    x.delete_cookie(auth.COOKIE, path='/')
@app.get('/api/me')
def whoami(u=Depends(auth.user)): return me(u)
@app.get('/api/me/export')
def export_me(u=Depends(auth.user)):
    with tx() as s: return dict(account=me(u) | dict(created=u.created), projects=[dict(id=p.id, title=p.title, storyboard=p.storyboard, updated=p.updated) for p in s.scalars(select(Project).where(Project.user_id == u.id))], episodes=[eview(e, True) for e in s.scalars(select(Episode).where(Episode.user_id == u.id))], renders=[jview(j) for j in s.scalars(select(Job).where(Job.user_id == u.id))])
@app.delete('/api/me', status_code=204)
def delete_me(b: Login, x: Response, u=Depends(auth.user)):
    if b.email.strip().lower() != u.email or not auth.check_pw(b.password, u.password): raise HTTPException(403, 'Confirm with your email and password.')
    with tx() as s:
        ids = list(s.scalars(select(Episode.id).where(Episode.user_id == u.id))); s.execute(update(Job).where(Job.user_id == u.id).values(cancel=True)); s.delete(s.get(User, u.id)); audit(s, 'user', 'account_deleted')
    for i in ids: shutil.rmtree(C.STORE/i, ignore_errors=True)
    x.delete_cookie(auth.COOKIE, path='/')
# ---- creation
def _screen(*t):
    f = screen(*t)
    if f: raise HTTPException(422, f"This idea was not accepted ({', '.join(f)}). Try a situation with the ChaosFactory cast.")
def _history(s, u): return [f for f in s.scalars(select(Episode.fingerprint).where((Episode.visibility == 'public') | (Episode.user_id == (u.id if u else '-'))).order_by(Episode.created.desc()).limit(400)) if f][::-1]
@app.post('/api/generate', dependencies=[Depends(auth.limit('generate', 20, 60))])
def generate(b: Gen, u=Depends(auth.current)):
    _screen(b.prompt); seed = b.seed if b.seed is not None else secrets.randbelow(2**31-1)
    with tx() as s: hist = _history(s, u)
    if b.provider == 'deterministic':
        r = core('direct', b.model_dump(exclude={'provider'}, exclude_none=True) | dict(seed=seed, history=hist))
        if not r['candidates']: raise HTTPException(422, 'Nothing in the comedy library fits that combination. Remove one filter.')
    else:
        if not u or not (auth.TIERS[u.tier]['live'] or u.role == 'admin'): raise HTTPException(403, 'AI writing is not included in your tier.')
        try: r = core('live', dict(provider=b.provider, prompt=b.prompt or 'surprise me', seed=seed, count=min(3, b.count), aspect=b.aspect, history=hist), timeout=400, env=provider_env())
        except CoreBusy: raise
        except CoreError as e: raise HTTPException(503, f'{b.provider} is not available on this server.') from e
        for c in r['candidates']: _screen(c['storyboard']['title'], c['storyboard']['premise'], *[e.get('text', '') for e in c['storyboard']['events']])
    if u: 
        with tx() as s: bump(s, 'create')
    return r | dict(seed=seed)
@app.post('/api/storyboards/validate', dependencies=[Depends(auth.limit('validate', 60, 60))])
def validate(b: Storyboard): v = core('critique', b.plain()); return v
@app.get('/api/projects')
def projects(u=Depends(auth.user)):
    with tx() as s: return [dict(id=p.id, title=p.title, version=p.version, updated=p.updated) for p in s.scalars(select(Project).where(Project.user_id == u.id).order_by(Project.updated.desc()))]
def _own(s, pid, u):
    p = s.get(Project, pid)
    if not p or p.user_id != u.id: raise HTTPException(404, 'That project does not exist.')
    return p
@app.post('/api/projects', status_code=201)
def new_project(b: ProjectIn, u=Depends(auth.user)):
    with tx() as s:
        if s.scalar(select(func.count(Project.id)).where(Project.user_id == u.id)) >= auth.TIERS[u.tier]['projects']: raise HTTPException(403, 'You have reached the project limit for your tier.')
        p = Project(user_id=u.id, title=b.title, storyboard=b.storyboard.plain()); s.add(p); s.flush(); return dict(id=p.id, version=p.version)
@app.get('/api/projects/{pid}')
def project(pid: str, u=Depends(auth.user)):
    with tx() as s: p = _own(s, pid, u); return dict(id=p.id, title=p.title, version=p.version, storyboard=p.storyboard, updated=p.updated)
@app.put('/api/projects/{pid}')
def save(pid: str, b: ProjectIn, u=Depends(auth.user)):
    with tx() as s:
        p = _own(s, pid, u)
        if b.version is not None and b.version != p.version: raise HTTPException(409, 'This project was changed in another window. Reload it before saving.')
        p.title, p.storyboard, p.version = b.title, b.storyboard.plain(), p.version+1; return dict(id=p.id, version=p.version)
@app.post('/api/projects/{pid}/duplicate', status_code=201)
def dup(pid: str, u=Depends(auth.user)):
    with tx() as s: p = _own(s, pid, u); q = Project(user_id=u.id, title=f'{p.title} copy'[:200], storyboard=p.storyboard); s.add(q); s.flush(); return dict(id=q.id, version=1)
@app.delete('/api/projects/{pid}', status_code=204)
def drop(pid: str, u=Depends(auth.user)):
    with tx() as s: s.delete(_own(s, pid, u))
# ---- jobs
@app.post('/api/jobs', status_code=202, dependencies=[Depends(auth.limit('render', 12, 60))])
def render(b: RenderIn, r: Request, u=Depends(auth.user)):
    sb = b.storyboard.plain(); _screen(sb['title'], sb['premise'], *[e.get('text', '') for e in sb['events']]); v = core('validate', sb)
    if not v['ok']: raise HTTPException(422, {'message': 'The storyboard has problems.', 'issues': v['issues']})
    h = jobs.key(sb, u.id, b.quality); eid = f"{sb['id'][:60]}-{h[:16]}"
    with tx() as s:
        old = s.scalar(select(Job).where(Job.key == h))
        if not old or old.state in ('FAILED', 'CANCELLED'): auth.quota(s, u, b.quality, sb['format']['duration'])
        j, new = jobs.submit(s, eid, dict(storyboard=v['storyboard'] | {'id': eid}, quality=b.quality), u.id, 3 if b.quality == 'draft' else 5, idem=h); return jview(j) | dict(created_new=new)
@app.get('/api/jobs')
def myjobs(u=Depends(auth.user), limit: int = Query(30, ge=1, le=100)):
    with tx() as s: return [jview(j) for j in s.scalars(select(Job).where(Job.user_id == u.id).order_by(Job.created.desc()).limit(limit))]
def _job(s, jid, u):
    j = s.get(Job, jid)
    if not j or not (u.role == 'admin' or j.user_id == u.id): raise HTTPException(404, 'That render does not exist.')
    return j
@app.get('/api/jobs/{jid}')
def job(jid: str, u=Depends(auth.user)):
    with tx() as s: j = _job(s, jid, u); return jview(j) | dict(history=[dict(state=e.state, note=e.note, at=e.at) for e in s.scalars(select(JobEvent).where(JobEvent.job_id == jid).order_by(JobEvent.id))])
@app.post('/api/jobs/{jid}/cancel')
def stop(jid: str, u=Depends(auth.user)):
    with tx() as s:
        j = _job(s, jid, u)
        if not jobs.cancel(s, j): raise HTTPException(409, 'That render has already finished.')
        return jview(j)
@app.post('/api/jobs/{jid}/retry')
def again(jid: str, u=Depends(auth.user)):
    with tx() as s:
        j = _job(s, jid, u)
        if j.state not in ('FAILED', 'CANCELLED'): raise HTTPException(409, 'Only failed or cancelled renders can be retried.')
        auth.quota(s, u, j.payload.get('quality', 'draft'), 1, j.kind); jobs.submit(s, j.episode_id, j.payload, idem=j.key); return jview(j)
@app.get('/api/jobs/{jid}/events')
async def events(jid: str, r: Request, u=Depends(auth.user)):
    with tx() as s: _job(s, jid, u)
    async def go():
        last = None; t = time.time()
        while time.time()-t < 1800 and not await r.is_disconnected():
            with tx() as s: j = s.get(Job, jid); d = jview(j) if j else None
            x = json.dumps(d, default=str)
            if x != last: yield f'data: {x}\n\n'; last = x
            else: yield ': keep-alive\n\n'
            if not d or d['state'] in (*FINAL, 'WAITING_FOR_REVIEW'): return
            await asyncio.sleep(1)
    return StreamingResponse(go(), media_type='text/event-stream', headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'})
# ---- library
@app.get('/api/episodes')
def episodes(q: str = Query('', max_length=80), character: Optional[str] = None, category: Optional[str] = None, environment: Optional[str] = None, mine: bool = False, offset: int = Query(0, ge=0), limit: int = Query(24, ge=1, le=60), u=Depends(auth.current)):
    with tx() as s:
        w = select(Episode).order_by(Episode.created.desc()); w = w.where(Episode.user_id == (u.id if u else '-')) if mine else w.where(Episode.visibility == 'public')
        if category: w = w.where(Episode.category == category)
        L = [e for e in s.scalars(w) if (not character or character in e.manifest['cast']) and (not environment or environment == e.manifest['environment']) and (not q or q.lower() in f"{e.title} {e.manifest['premise']} {' '.join(e.manifest['cast'])}".lower())]; return dict(total=len(L), items=[eview(e) for e in L[offset:offset+limit]])
@app.get('/api/episodes/{eid}')
def episode(eid: str, u=Depends(auth.current)):
    with tx() as s:
        e = ensure_episode(s, eid, u); n, a = s.execute(select(func.count(Feedback.id), func.avg(Feedback.laugh)).where(Feedback.episode_id == eid)).one(); return eview(e, True, bool(u and (u.role == 'admin' or e.user_id == u.id))) | dict(feedback=dict(votes=n, meanLaugh=round(a, 2) if n else None))
@app.get('/api/media/{eid}/{name}')
def media(eid: str, name: str, u=Depends(auth.current)):
    with tx() as s: e = ensure_episode(s, eid, u); ex = e.exports or {}
    if name in FILES: p, t = C.STORE/eid/name, FILES[name]
    elif re.fullmatch(r'[a-z_]+\.(mp4|zip)', name) and name.rsplit('.', 1)[0] in PRESETS and name.rsplit('.', 1)[0] in ex: p, t = C.STORE/eid/'exports'/name, 'video/mp4' if name.endswith('mp4') else 'application/zip'
    else: raise HTTPException(404, 'That file does not exist.')
    if not p.resolve().is_relative_to(C.STORE) or not p.is_file(): raise HTTPException(404, 'That file does not exist.')
    return FileResponse(p, media_type=t, headers={'Cache-Control': 'private, max-age=600' if e.visibility != 'public' else 'public, max-age=3600'})
@app.post('/api/episodes/{eid}/submit')
def submit(eid: str, u=Depends(auth.user)):
    with tx() as s:
        e = ensure_episode(s, eid, u)
        if e.user_id != u.id: raise HTTPException(404, 'That episode does not exist.')
        if e.visibility == 'private': e.visibility = 'review'; audit(s, u.id, 'submitted', eid)
        return eview(e)
@app.delete('/api/episodes/{eid}', status_code=204)
def remove(eid: str, u=Depends(auth.user)):
    with tx() as s:
        e = ensure_episode(s, eid, u)
        if not (e.user_id == u.id or u.role == 'admin'): raise HTTPException(404, 'That episode does not exist.')
        jobs.forget(s, eid); s.delete(e); audit(s, u.id, 'episode_deleted', eid)
    shutil.rmtree(C.STORE/eid, ignore_errors=True)
@app.post('/api/episodes/{eid}/export/{preset}', status_code=202, dependencies=[Depends(auth.limit('export', 20, 60))])
def export(eid: str, preset: str, u=Depends(auth.user)):
    if preset not in PRESETS: raise HTTPException(404, 'Unknown platform preset.')
    with tx() as s:
        e = ensure_episode(s, eid, u)
        if not (e.user_id == u.id or u.role == 'admin'): raise HTTPException(403, 'You can only export your own episodes.')
        old = s.scalar(select(Job).where(Job.key == jobs.key(dict(preset=preset), u.id, eid)))
        if not old or old.state in ('FAILED', 'CANCELLED'): auth.quota(s, u, '', 0, 'export')
        j, _ = jobs.submit(s, eid, dict(preset=preset), u.id, 4, kind='export'); return jview(j)
def voter(r, u): return u.id if u else hashlib.sha256(f"{C.SECRET}|{now().date()}|{r.client.host if r.client else ''}|{r.headers.get('user-agent', '')[:120]}".encode()).hexdigest()[:40]
@app.post('/api/episodes/{eid}/feedback', dependencies=[Depends(auth.limit('feedback', 30, 60))])
def feedback(eid: str, b: Vote, r: Request, u=Depends(auth.current)):
    with tx() as s:
        ensure_episode(s, eid, u); v = voter(r, u); f = s.scalar(select(Feedback).where(Feedback.episode_id == eid, Feedback.voter == v))
        if f: f.laugh, f.note = b.laugh, b.note
        else: s.add(Feedback(episode_id=eid, voter=v, laugh=b.laugh, note=b.note, reviewer=bool(u and u.role == 'admin')))
        s.flush(); n, a = s.execute(select(func.count(Feedback.id), func.avg(Feedback.laugh)).where(Feedback.episode_id == eid)).one(); return dict(votes=n, meanLaugh=round(a, 2))
@app.post('/api/episodes/{eid}/report', status_code=202, dependencies=[Depends(auth.limit('report', 5, 600))])
def report(eid: str, b: Why, u=Depends(auth.current)):
    with tx() as s: ensure_episode(s, eid, u); s.add(ReportRow(episode_id=eid, reason=b.reason)); return dict(ok=True)
def bump(s, name, ep=''):
    k = (now().date().isoformat(), name, ep)
    if s.execute(update(Metric).where(Metric.day == k[0], Metric.name == name, Metric.episode_id == ep).values(n=Metric.n+1)).rowcount == 0: s.add(Metric(day=k[0], name=name, episode_id=ep, n=1))
@app.post('/api/analytics', status_code=204, dependencies=[Depends(auth.limit('analytics', 120, 60))])
def analytics(b: Ping):
    """Counts only: no identifiers, no cookies, no profiles."""
    with tx() as s:
        if b.episode and not (SLUG.match(b.episode) and s.get(Episode, b.episode)): return
        bump(s, b.name, b.episode)
# ---- administration
@app.get('/api/admin/overview')
def overview(u=Depends(auth.admin)):
    with tx() as s:
        st = dict(s.execute(select(Job.state, func.count(Job.id)).group_by(Job.state)).all()); run = s.scalar(select(Run).order_by(Run.day.desc())); w = [dict(id=x.id, info=x.info, seen=x.seen, job=x.job_id, alive=x.seen > now()-dt.timedelta(seconds=60)) for x in s.scalars(select(Worker).order_by(Worker.seen.desc()).limit(20))]
        d = [j.result.get('seconds') for j in s.scalars(select(Job).where(Job.state.in_(('COMPLETED', 'WAITING_FOR_REVIEW')), Job.kind == 'render').order_by(Job.finished.desc()).limit(20)) if j.result and j.result.get('seconds')]; oldest = s.scalar(select(func.min(Job.created)).where(Job.state == 'QUEUED'))
        return dict(jobs=st, workers=w, production=producer.cfg(s), today=run and dict(day=run.day, target=run.target, state=run.state, stats=run.stats, jobs=[dict(id=j.id, episode=j.episode_id, state=j.state, progress=j.progress, error=j.error) for j in s.scalars(select(Job).where(Job.run_id == run.id))]), review=[eview(e) for e in s.scalars(select(Episode).where(Episode.visibility == 'review').limit(50))], reports=[dict(id=r.id, episode=r.episode_id, reason=r.reason, at=r.at) for r in s.scalars(select(ReportRow).where(ReportRow.state == 'open').limit(50))], meanSeconds=round(sum(d)/len(d), 1) if d else None, oldestQueued=oldest, diskFreeMB=shutil.disk_usage(C.VAR).free >> 20, metrics=[dict(day=m[0], name=m[1], n=m[2]) for m in s.execute(select(Metric.day, Metric.name, func.sum(Metric.n)).group_by(Metric.day, Metric.name).order_by(Metric.day.desc()).limit(60))])
@app.patch('/api/admin/production')
def production(b: Prod, u=Depends(auth.admin)):
    with tx() as s:
        try: c = producer.configure(s, **b.model_dump(exclude_none=True))
        except (ValueError, TypeError) as e: raise HTTPException(422, str(e))
        audit(s, u.id, 'production_settings', settings=b.model_dump(exclude_none=True)); return c
@app.post('/api/admin/production/run')
def run_now(u=Depends(auth.admin)): return producer.tick(force=True)
@app.get('/api/admin/production/report/{day}')
def rep(day: dt.date, days: Literal[1, 7] = 1, u=Depends(auth.admin)): return producer.report(day.isoformat(), days)
@app.patch('/api/admin/episodes/{eid}')
def moderate(eid: str, b: Patch, u=Depends(auth.admin)):
    with tx() as s:
        e = ensure_episode(s, eid, u); e.visibility = b.visibility; e.published = now() if b.visibility == 'public' else None; audit(s, u.id, f'set_{b.visibility}', eid)
        for j in s.scalars(select(Job).where(Job.episode_id == eid, Job.state == 'WAITING_FOR_REVIEW')): jobs.log(s, j, 'COMPLETED', f'reviewed: {b.visibility}')
        return eview(e)
@app.post('/api/admin/reports/{rid}/close', status_code=204)
def close(rid: int, u=Depends(auth.admin)):
    with tx() as s:
        r = s.get(ReportRow, rid)
        if not r: raise HTTPException(404, 'That report does not exist.')
        r.state = 'closed'; audit(s, u.id, 'report_closed', str(rid))
