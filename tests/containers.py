"""Builds and starts the whole container stack, then renders a short clip through it. Needs Docker and network access.
Uses its own project name and removes only what it created."""
import json, os, pathlib, secrets, subprocess, tempfile, time, urllib.error, urllib.request
R = pathlib.Path(__file__).resolve().parents[1]; E = pathlib.Path(tempfile.mkdtemp())/'env'; E.write_text(f'CF_SECRET={secrets.token_hex(32)}\nPOSTGRES_PASSWORD={secrets.token_hex(12)}\nCF_CORS=http://localhost:3000\nCF_WORKER_CPUS={min(4, os.cpu_count())}\n')
DC = ['docker', 'compose', '-p', 'cfcheck', '-f', str(R/'infrastructure/docker-compose.yml'), '--env-file', str(E)]; U = 'http://127.0.0.1:8000'; tok = None
def call(path, body=None):
    q = urllib.request.Request(U+path, data=None if body is None else json.dumps(body).encode(), headers={'content-type': 'application/json'} | ({'authorization': f'Bearer {tok}'} if tok else {}))
    with urllib.request.urlopen(q, timeout=60) as r: b = r.read(); return b if r.headers['content-type'].startswith('video') else json.loads(b)
SB = dict(schemaVersion='1.1.0', id='check', title='Tiny wave', premise='Bobo waves.', category='Silent visual comedy', structure='rule_of_three', audience='everyone', format=dict(aspect='4:5', fps=24, step=2, duration=3), seed=1, loop=False, scenes=[dict(start=0, environment='living_room')], cast=[dict(id='bobo', character='bobo', at=[0, 0], facing=0)], props=[], shots=[dict(start=0, dur=3, camera='static', focus=['bobo'])], events=[dict(t=.3, kind='act', who='bobo', action='wave')], beats=[dict(t=0, name='hook')])
try:
    subprocess.run([*DC, 'up', '--build', '-d'], check=True)
    for _ in range(60):
        try: assert call('/api/health')['ok']; break
        except (OSError, urllib.error.URLError): time.sleep(2)
    else: raise SystemExit('the API did not start')
    subprocess.run([*DC, 'exec', '-T', '-e', 'CF_ADMIN_PASSWORD=container check 1', 'api', 'python', '-m', 'chaosfactory', 'admin', 'check@example.com'], check=True)
    tok = call('/api/auth/login', dict(email='check@example.com', password='container check 1'))['token']; j = call('/api/jobs', dict(storyboard=SB, quality='draft')); t = time.time()
    while (j := call(f"/api/jobs/{j['id']}"))['state'] not in ('COMPLETED', 'FAILED', 'CANCELLED'):
        if time.time()-t > 900: raise SystemExit(f"still {j['state']}")
        time.sleep(3)
    if j['state'] != 'COMPLETED': raise SystemExit(f"{j['state']}: {j['error']}")
    v = call(f"/api/media/{j['episode']}/video.mp4"); assert v[4:8] == b'ftyp' and len(v) > 10_000; print(f"rendered {len(v)} bytes in {time.time()-t:.0f} s through the containers")
except BaseException: subprocess.run([*DC, 'logs', '--tail', '60']); raise
finally: subprocess.run([*DC, 'down', '-v'])
