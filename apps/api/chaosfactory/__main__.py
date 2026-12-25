"""python -m chaosfactory <api|worker|producer|all|migrate|import|admin|episode|produce-day|export|report|status>"""
import argparse, getpass, json, logging, os, sys, threading, time
from logging import StreamHandler
from . import config as C
import re
class Redact(logging.Filter):
    P = re.compile(r'(sk-[A-Za-z0-9_-]{8,}|Bearer\s+\S+|(?<=password=)\S+|(?<=://)[^/\s:@]+:[^/\s@]+(?=@))')
    def filter(s, r): r.msg = s.P.sub('[redacted]', r.getMessage()); r.args = (); return True
def main():
    h = StreamHandler(); h.addFilter(Redact()); logging.basicConfig(level=logging.INFO, handlers=[h], format='%(asctime)s %(name)s %(levelname)s %(message)s'); [logging.getLogger(x).setLevel(logging.WARNING) for x in ('alembic', 'uvicorn.access')]
    p = argparse.ArgumentParser(prog='chaosfactory', description=__doc__); s = p.add_subparsers(dest='c', required=True)
    a = s.add_parser('api'); a.add_argument('--host', default='127.0.0.1'); a.add_argument('--port', type=int, default=8000)
    a = s.add_parser('worker'); a.add_argument('--drain', action='store_true', help='exit when the queue is empty')
    s.add_parser('producer'); a = s.add_parser('all'); a.add_argument('--port', type=int, default=8000); s.add_parser('migrate'); s.add_parser('status')
    a = s.add_parser('import', help='add finished episode folders to the library'); a.add_argument('--public', action='store_true')
    a = s.add_parser('admin', help='create an administrator'); a.add_argument('email')
    a = s.add_parser('reset-password', help='set a new password and end every session'); a.add_argument('email')
    a = s.add_parser('episode', help='write and render one new episode'); a.add_argument('--prompt', default=''); a.add_argument('--seed', type=int); a.add_argument('--quality', default='720p', choices=C.QUALITY); a.add_argument('--character'); a.add_argument('--environment')
    a = s.add_parser('produce-day', help='run one production day to the end and exit'); a.add_argument('--target', type=int); a.add_argument('--quality', choices=C.QUALITY); a.add_argument('--day')
    a = s.add_parser('export'); a.add_argument('episode'); a.add_argument('presets', nargs='+'); a = s.add_parser('report'); a.add_argument('day'); a.add_argument('--weekly', action='store_true')
    a = p.parse_args(); from .db import migrate, tx; migrate()
    if a.c == 'api':
        import uvicorn; uvicorn.run('chaosfactory.app:app', host=a.host, port=a.port, server_header=False)
    elif a.c == 'worker': from . import worker; worker.main(idle_exit=a.drain)
    elif a.c == 'producer': from . import producer; producer.main()
    elif a.c == 'all':  # local single-machine profile
        import uvicorn; from . import producer, worker; [threading.Thread(target=t, daemon=True).start() for t in (producer.main, worker.main)]; uvicorn.run('chaosfactory.app:app', host='127.0.0.1', port=a.port, server_header=False)
    elif a.c == 'import':
        from .worker import register; n = 0
        for m in sorted(C.STORE.glob('*/manifest.json')): register(json.loads(m.read_text()), visibility='public' if a.public else 'private', source='launch'); n += 1
        print(f'{n} episodes in the library')
    elif a.c == 'admin':
        from .auth import create_user; pw = os.environ.get('CF_ADMIN_PASSWORD') or getpass.getpass('Password (10+ characters): ')
        with tx() as t: create_user(t, a.email, pw, 'Admin', 'admin', 'studio'); print('administrator created')
    elif a.c == 'reset-password':
        from sqlalchemy import select, delete; from .db import User, Session; from .auth import hash_pw; pw = os.environ.get('CF_NEW_PASSWORD') or getpass.getpass('New password (10+ characters): ')
        if len(pw) < 10: sys.exit('Use at least 10 characters.')
        with tx() as t:
            u = t.scalar(select(User).where(User.email == a.email.strip().lower())) or sys.exit('No such account.'); u.password = hash_pw(pw); t.execute(delete(Session).where(Session.user_id == u.id)); print('password changed')
    elif a.c == 'episode':
        import secrets; from .core import core; from .pipeline import produce; r = core('direct', {k: v for k, v in dict(prompt=a.prompt, seed=a.seed if a.seed is not None else secrets.randbelow(2**31), count=20, character=a.character, environment=a.environment).items() if v is not None}); w = r['winner'] or sys.exit('no idea passed the critic'); sb = w['storyboard']; print(f"{sb['title']}: {sb['premise']}"); m = produce(sb, C.STORE/sb['id'], a.quality, stage=lambda x, p=None: print(f'\r{x} {p*100:.0f}%   ' if p else f'\n{x}', end='', flush=True)); from .worker import register; register(m, source='cli'); print('\n', C.STORE/sb['id'])
    elif a.c == 'produce-day':
        from . import producer, worker
        if a.target is not None and not 1 <= a.target <= 24: sys.exit('--target must be between 1 and 24.')
        while True:  # --target and --quality apply to this run only; the saved daily settings stay as they are
            r = producer.tick(day=a.day, force=True, target=a.target, quality=a.quality); print(json.dumps(r))
            if r['state'] == 'closed': break
            if not worker.main(idle_exit=True) and r['state'] != 'searching': worker.stop.wait(5)  # a retry is waiting for its back-off
            if worker.stop.is_set(): print('stopped; run the same command to continue'); break
    elif a.c == 'export':
        from .worker import export; from types import SimpleNamespace as N
        for x in a.presets: print(json.dumps(export(N(payload=dict(preset=x), episode_id=a.episode))))
    elif a.c == 'report': from .producer import report; print(json.dumps(report(a.day, 7 if a.weekly else 1), indent=1))
    elif a.c == 'status':
        from sqlalchemy import select, func; from .db import Job, Worker
        with tx() as t: print(json.dumps(dict(jobs=dict(t.execute(select(Job.state, func.count(Job.id)).group_by(Job.state)).all()), workers=[(w.id, str(w.seen)) for w in t.scalars(select(Worker))]), indent=1))
main()
