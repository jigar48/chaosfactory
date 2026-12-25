"""All settings come from environment variables (see .env.example). Secrets are never logged."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
def _i(k, d): return int(os.environ.get(k, d))
VAR = Path(os.environ.get('CF_VAR', ROOT/'var')).resolve(); STORE = VAR/'episodes'; WORK = VAR/'work'
DB_URL = os.environ.get('CF_DATABASE_URL', f'sqlite:///{VAR}/chaosfactory.db')
SECRET = os.environ.get('CF_SECRET', ''); ENV = os.environ.get('CF_ENV', 'local')
NODE = os.environ.get('CF_NODE', 'node'); BLENDER_PY = os.environ.get('CF_BLENDER_PYTHON', ''); BLENDER = os.environ.get('CF_BLENDER', '')
FFMPEG = os.environ.get('CF_FFMPEG', 'ffmpeg'); FFPROBE = os.environ.get('CF_FFPROBE', 'ffprobe')
RENDER_TIMEOUT = _i('CF_RENDER_TIMEOUT', 5400); FRAME_STALL = _i('CF_FRAME_STALL', 180); MEM_MB = _i('CF_RENDER_MEM_MB', 6000); CORE_SLOTS = max(1, _i('CF_CORE_SLOTS', 4)); MIN_FREE_MB = _i('CF_MIN_FREE_MB', 2000)
CORS = [x for x in os.environ.get('CF_CORS', 'http://localhost:3000,http://127.0.0.1:3000').split(',') if x]
LEASE = _i('CF_LEASE_SECONDS', 90); MAX_ATTEMPTS = _i('CF_MAX_ATTEMPTS', 3)
# short side in pixels, samples. 'draft' is the animatic.
QUALITY = {'draft': (288, 2), '480p': (480, 4), '720p': (720, 4), '1080p': (1080, 8), '4k': (2160, 24)}
ASPECT = {'9:16': 9/16, '16:9': 16/9, '1:1': 1.0, '4:5': .8}
def frame_width(quality, aspect): s = QUALITY[quality][0]; r = ASPECT[aspect]; return round(s*max(1, r))//2*2
for d in (VAR, STORE, WORK): d.mkdir(parents=True, exist_ok=True)
