"""Bridge to the TypeScript core over a JSON process boundary (argument arrays, no shell)."""
import json, os, subprocess, threading
from . import config as C
class CoreError(RuntimeError): pass
class CoreBusy(CoreError): pass
_slots = threading.BoundedSemaphore(C.CORE_SLOTS)
def provider_env():
    """Only the AI provider settings. The session secret and database address never leave this process."""
    return {k: v for k, v in os.environ.items() if k.startswith(('CF_ANTHROPIC_', 'CF_OPENAI_', 'CF_OLLAMA_', 'CF_MLX_'))}
def core(cmd, payload=None, *args, timeout=120, env=None):
    base = {k: os.environ[k] for k in ('PATH', 'HOME', 'LANG', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS') if k in os.environ}
    a = [C.NODE, '--disable-warning=ExperimentalWarning', '--max-old-space-size=2048', str(C.ROOT/'engine/core/cli.ts'), cmd] + (['-'] if payload is not None else []) + [str(x) for x in args]
    if not _slots.acquire(timeout=20): raise CoreBusy('all engine slots are in use')
    try: r = subprocess.run(a, input=None if payload is None else json.dumps(payload), capture_output=True, text=True, timeout=timeout, cwd=C.ROOT, env=base | (env or {}))
    finally: _slots.release()
    if r.returncode not in (0, 2): raise CoreError(r.stderr.strip()[-600:] or 'core failed')
    return json.loads(r.stdout)
_reg = None
def registry():
    global _reg
    if _reg is None: _reg = core('registry')
    return _reg
