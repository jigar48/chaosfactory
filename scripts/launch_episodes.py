"""Render the launch catalogue. launch_episodes.py [--quality 720p] [--ids a,b] [--out dir]. Resumable."""
import sys, json, argparse, time, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'apps/api'))
from chaosfactory import config as C; from chaosfactory.core import core; from chaosfactory.pipeline import produce, clean
a = argparse.ArgumentParser(); a.add_argument('--quality', default='720p'); a.add_argument('--ids'); a.add_argument('--out', default=str(C.STORE)); a.add_argument('--force', action='store_true'); a.add_argument('--keep', action='store_true'); a = a.parse_args()
for x in core('launch'):
    sb = x['storyboard']; d = Path(a.out)/sb['id']
    if a.ids and sb['id'] not in a.ids.split(',') and x['blueprint'] not in a.ids.split(','): continue
    if not x['ok']: print('INVALID', sb['id'], x['issues']); continue
    if (d/'manifest.json').exists() and not a.force and json.loads((d/'storyboard.json').read_text())['events'] == x['storyboard']['events']: print('have', sb['id']); continue
    t = time.time(); m = produce(sb, d, a.quality); (d/'manifest.json').write_text(json.dumps(m | {'group': x['group']}, ensure_ascii=False, indent=1)); print(sb['id'], m['media']['width'], f"{time.time()-t:.0f}s", m['render']['meanFrameSeconds'], flush=True)
    if not a.keep: clean(C.WORK/sb['id'])
