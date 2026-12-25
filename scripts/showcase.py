"""Renders the 100-action showcase. showcase.py <plans_dir> <out.mp4>"""
import json, sys, subprocess, shutil; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'apps/api'))
from chaosfactory import media, config as C; from chaosfactory.pipeline import produce; from PIL import Image, ImageDraw
P, out = Path(sys.argv[1]), Path(sys.argv[2]); caps = json.loads((P/'caps.json').read_text()); parts = []; W, H = 720, 900
for i, (k, c) in enumerate(caps.items()):
    d = P/'done'/k
    if not (d/'video.mp4').exists(): produce(json.loads((P/f'{k}.json').read_text()), d, '480p', P/'work'/k); print(k, 'rendered', flush=True)
    m = json.loads((d/'manifest.json').read_text())['media']; ov = P/f'ov{i}'; ov.mkdir(exist_ok=True); inp, fl = [], [f'[0:v]scale={W}:{H}:flags=lanczos,pad={W}:{H+150}:0:0:color=0x1B1430[v0]']
    for n, x in enumerate(c['cap']):
        im = Image.new('RGBA', (W, 150), '#1B1430'); q = ImageDraw.Draw(im); q.text((30, 20), x['name'].capitalize(), font=media.font(62), fill='#FFC93C'); q.text((32, 100), f"{c['title'].capitalize()}, {i*10+n+1} of 100", font=media.font(28, False), fill='#FFF4DF'); f = ov/f'{n}.png'; im.save(f); inp += ['-i', str(f)]; fl.append(f"[v{n}][{n+1}:v]overlay=0:{H}:enable='between(t,{x['t']-.1:.2f},{x['t']+x['d']-.1:.2f})'[v{n+1}]")
    o = P/f'part{i}.mp4'; subprocess.run([C.FFMPEG, '-y', '-loglevel', 'error', '-i', str(d/'video.mp4'), *inp, '-filter_complex', ';'.join(fl), '-map', f"[v{len(c['cap'])}]", '-map', '0:a', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '24', '-c:a', 'aac', '-ar', '44100', str(o)], check=True); parts.append(o)
(P/'list.txt').write_text(''.join(f"file '{p}'\n" for p in parts)); out.parent.mkdir(parents=True, exist_ok=True); subprocess.run([C.FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(P/'list.txt'), '-c', 'copy', '-movflags', '+faststart', str(out)], check=True); print('done', out)
