"""Bridge to the TypeScript core over a JSON process boundary (argument arrays, no shell)."""
import json, subprocess
from . import config as C
class CoreError(RuntimeError): pass
def core(cmd, payload=None, *args, timeout=120, env=None):
    import os
    base = {k: os.environ[k] for k in ('PATH', 'HOME', 'LANG', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS') if k in os.environ}
    a = [C.NODE, '--disable-warning=ExperimentalWarning', '--max-old-space-size=2048', str(C.ROOT/'engine/core/cli.ts'), cmd] + (['-'] if payload is not None else []) + [str(x) for x in args]
    r = subprocess.run(a, input=None if payload is None else json.dumps(payload), capture_output=True, text=True, timeout=timeout, cwd=C.ROOT, env=base | (env or {}))
    if r.returncode not in (0, 2): raise CoreError(r.stderr.strip()[-600:] or 'core failed')
    return json.loads(r.stdout)
_reg = None
def registry():
    global _reg
    if _reg is None: _reg = core('registry')
    return _reg
