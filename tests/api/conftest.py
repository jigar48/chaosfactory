import os, sys, tempfile, pathlib, pytest
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT/'apps/api')); os.environ['CF_VAR'] = tempfile.mkdtemp(prefix='cf-test-'); os.environ.pop('CF_DATABASE_URL', None)
if os.environ.get('CF_TEST_DATABASE_URL'): os.environ['CF_DATABASE_URL'] = os.environ['CF_TEST_DATABASE_URL']  # an empty throwaway database: every test clears all tables
@pytest.fixture(scope='session')
def app():
    from chaosfactory import db; db.migrate(); from chaosfactory.app import app; return app
@pytest.fixture(autouse=True)
def clean(app):
    from chaosfactory import auth, db; auth._L.clear()
    with db.tx() as s: [s.execute(t.delete()) for t in reversed(db.Base.metadata.sorted_tables)]
@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient
    return lambda: TestClient(app)
@pytest.fixture
def user(client):
    n = [0]
    def make(role='user', tier='free'):
        n[0] += 1; c = client(); e = f'u{n[0]}@example.com'; r = c.post('/api/auth/register', json=dict(email=e, password='correct horse', name='U')); assert r.status_code == 201, r.text
        if role != 'user' or tier != 'free':
            from chaosfactory import db
            with db.tx() as s: u = s.get(db.User, r.json()['id']); u.role, u.tier = role, tier
        c.uid = r.json()['id']; c.mail = e; return c
    return make
@pytest.fixture(scope='session')
def story():
    from chaosfactory.core import core
    r = core('direct', dict(seed=4, count=6)); return r['winner']['storyboard']
