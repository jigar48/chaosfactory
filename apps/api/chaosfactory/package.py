"""Upload-ready folders. Nothing here posts anywhere."""
import json, re, zipfile
from .media import PRESETS
TAG = {'Silent visual comedy': 'silentcomedy', 'Relatable everyday comedy': 'relatable', 'Office comedy': 'officelife', 'Workplace comedy': 'worklife', 'Indian family comedy': 'indianfamily', 'Food comedy': 'foodcomedy', 'Travel comedy': 'travellife', 'Loop-based comedy': 'perfectloop', 'Technology comedy': 'techhumor', 'Science comedy': 'sciencehumor'}
def copy(m):
    names = ' and '.join(x.replace('_', ' ').title() for x in m['cast'][:2]); t = m['title']; tags = ['chaosfactory', '3danimation', 'comedy', TAG.get(m['category'], 'funnyanimation'), 'shorts']
    return dict(title=t, description=f"{m['premise']}\n\nChaosFactory by Krisvik. Normal situations. Ridiculously unexpected endings.", hashtags=tags, altText=f"3D animated comedy with {names} in {m['environment'].replace('_', ' ')}. {m['premise']}")
def package(d, preset, m):
    c = copy(m); w, h = PRESETS[preset]; x = d/'exports'/preset; x.mkdir(parents=True, exist_ok=True); (x/'post.txt').write_text(f"{c['title']}\n\n{c['description']}\n\n{' '.join('#'+t for t in c['hashtags'])}\n"); (x/'metadata.json').write_text(json.dumps(c | dict(platform=preset, width=w, height=h, duration=m['duration'], ai_disclosure='Computer-generated 3D animation'), indent=1, ensure_ascii=False))
    (x/'checklist.md').write_text(f"# Before you post to {preset.replace('_', ' ')}\n\n- [ ] Watch the whole video once with sound and once without\n- [ ] The title still makes sense without context\n- [ ] Cover frame is not the punchline\n- [ ] Captions attached if there is dialogue\n- [ ] Platform's own rules on synthetic media checked\n- [ ] A person has approved this post\n")
    z = d/'exports'/f'{preset}.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as f:
        f.write(d/'exports'/f'{preset}.mp4', f'{m["id"]}-{preset}.mp4'); f.write(d/'poster.jpg', 'cover.jpg'); [f.write(p, p.name) for p in sorted(x.iterdir())]
        if (d/'subtitles.srt').exists(): f.write(d/'subtitles.srt', 'subtitles.srt')
    return z.name
