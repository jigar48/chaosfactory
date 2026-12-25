"""Optional dialogue through espeak-ng (offline, no cloned voices)."""
import shutil, subprocess
from urllib.parse import quote
from . import config as C
from .core import core, registry
VOICE = {'en': 'en-gb', 'hi': 'hi', 'gu': 'gu'}
def available(): return shutil.which('espeak-ng') is not None
def synth(sb, out):
    """One 44.1 kHz float file per line, pitched to the character. Returns None when no engine is installed (characters then babble)."""
    if not available(): return None
    out.mkdir(parents=True, exist_ok=True); cast = {c['id']: c['character'] for c in sb['cast']}; R = registry()['characters']
    for e in (x for x in sb['events'] if x['kind'] == 'say'):
        v = R[cast[e['who']]]['voice']; t = e['t']; t = int(t) if t == int(t) else round(t, 4); k = quote(f"{t}:{cast[e['who']]}", safe='')
        raw = subprocess.run(['espeak-ng', '-v', VOICE[e.get('lang', 'en')], '-s', str(int(v['rate'])), '-p', str(max(0, min(99, int(v['pitch'])))), '--stdout', '--stdin'], input=e['text'].encode(), capture_output=True, timeout=30, check=True).stdout
        pcm = subprocess.run([C.FFMPEG, '-loglevel', 'error', '-i', 'pipe:0', '-f', 'f32le', '-ac', '1', '-ar', '44100', 'pipe:1'], input=raw, capture_output=True, timeout=30, check=True).stdout; (out/f'{k}.f32').write_bytes(pcm)
    return out
