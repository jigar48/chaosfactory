"""Rebuild the sound of finished episodes from their storyboards without rendering pictures again. remix.py [episode-id ...]"""
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'apps/api'))
from chaosfactory import config as C, media; from chaosfactory.core import core
for d in sorted(C.STORE.iterdir()):
    if not (d/'manifest.json').exists() or (sys.argv[1:] and d.name not in sys.argv[1:]): continue
    m = json.loads((d/'manifest.json').read_text())
    with tempfile.TemporaryDirectory(dir=C.WORK) as t:
        t = Path(t); core('compile', json.loads((d/'storyboard.json').read_text()), t/'plan.json', t/'a.wav'); media.remix(d/'video.mp4', t/'a.wav', t/'v.mp4')
        m['media'] = media.verify(t/'v.mp4', m['duration'], (m['media']['width'], m['media']['height'])); os.replace(t/'v.mp4', d/'video.mp4')
    (d/'manifest.json').write_text(json.dumps(m, ensure_ascii=False, indent=1)); print(d.name, media.loudness(d/'video.mp4'), m['media']['peakDb'], flush=True)
