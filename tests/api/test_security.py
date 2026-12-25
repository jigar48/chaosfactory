"""Regression tests for the findings in SECURITY_REPORT.md."""
import pytest
def test_chunked_bodies_are_limited(client):
    def big():
        for _ in range(40): yield b'x'*50_000
    assert client().post('/api/generate', content=big(), headers={'content-type': 'application/json'}).status_code == 413
def test_bad_length_header_is_refused(client): assert client().get('/api/health', headers={'content-length': 'abc'}).status_code == 400
def test_engine_processes_are_bounded(client, monkeypatch):
    from chaosfactory import core as K
    class Full: acquire = staticmethod(lambda timeout=0: False)
    monkeypatch.setattr(K, '_slots', Full); r = client().post('/api/generate', json=dict(prompt='tea')); assert r.status_code == 503 and r.headers['retry-after']
def test_server_secrets_stay_out_of_the_engine(monkeypatch):
    from chaosfactory.core import provider_env
    for k in ('CF_SECRET', 'CF_DATABASE_URL', 'CF_OPENAI_MODEL'): monkeypatch.setenv(k, 'v')
    e = provider_env(); assert 'CF_OPENAI_MODEL' in e and not {'CF_SECRET', 'CF_DATABASE_URL'} & set(e)
def test_password_guessing_is_limited_per_account():
    from fastapi import HTTPException; from chaosfactory import auth
    for _ in range(20): auth.hit('t', 'a@example.com', 20, 900)
    with pytest.raises(HTTPException) as e: auth.hit('t', 'a@example.com', 20, 900)
    assert e.value.status_code == 429; auth.hit('t', 'b@example.com', 20, 900)
def test_full_limiter_keeps_recent_entries():
    from chaosfactory import auth
    for i in range(20050): auth.hit('f', i, 5, 900)
    assert len(auth._L) <= 20000 and ('f', 20049) in auth._L; auth._L.clear()
