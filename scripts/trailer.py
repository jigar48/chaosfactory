"""Launch trailer, cut only from finished episodes. trailer.py <out.mp4> [cuts.json]
cuts.json: [["episode-id", start, seconds, "caption"], ...]. Without it, cuts are taken around each episode's reveal."""
import json, subprocess, sys, tempfile, base64; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R/'apps/api')); from chaosfactory import config as C, media; from PIL import Image, ImageDraw, ImageFilter
out = Path(sys.argv[1]); W, H = 1920, 1080; VH = 960; VW = 768; T = Path(tempfile.mkdtemp()); SUN, INK, HOT, MINT = '#ffd23f', '#2b1140', '#e23b20', '#b9efd9'
if len(sys.argv) > 2: cuts = json.loads(Path(sys.argv[2]).read_text())
else:
    CAP = ['Ordinary places.', 'Good intentions.', 'Terrible plans.', 'Tiny emergencies.', 'Bold inventions.', 'Zero supervision.', 'Total confidence.', 'Entirely avoidable.', 'And yet.']; cuts = []
    for p in sorted(C.STORE.glob('*/storyboard.json'))[:9]:
        s = json.loads(p.read_text()); b = {x['name']: x['t'] for x in s['beats']}; t = b.get('reveal', b.get('punchline', s['format']['duration']/2)); cuts.append([p.parent.name, max(0, t-1.6), min(3.4, s['format']['duration']-max(0, t-1.6)), CAP[len(cuts) % 9]])
def cast(im, names, y, h, x0, x1):
    ims = [Image.open(R/f'apps/web/public/cast/{n}.webp').convert('RGBA') for n in names]; ims = [i.resize((round(i.width*h/i.height), h)) for i in ims]; gap = (x1-x0-sum(i.width for i in ims))/(len(ims)-1); x = x0
    for i in ims: im.alpha_composite(i, (round(x), y-h)); x += i.width+gap
def text(d, xy, s, sz, fill, width):
    f = media.font(sz); L = ['']
    for w in s.split(): L = L[:-1]+[f'{L[-1]} {w}'.strip()] if d.textlength(f'{L[-1]} {w}'.strip(), font=f) <= width else L+[w]
    for l in L: d.text(xy, l, font=f, fill=fill); xy = (xy[0], xy[1]+sz*.95)
def logo(im, x, y, sz, ink=INK): text(ImageDraw.Draw(im), (x, y), 'ChaosFactory', sz, ink, 9999); ImageDraw.Draw(im).text((x+4, y+sz*1.12), 'by Krisvik', font=media.font(round(sz*.36), False), fill=ink)
def enc(args, f): subprocess.run([C.FFMPEG, '-y', '-loglevel', 'error', *args, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', '24', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2', str(f)], check=True)
parts = []
def still(im, s, sting):
    n = len(parts); p = T/f's{n}.png'; im.convert('RGB').save(p); a = f"sine=f={sting}:d=0.5,volume=0.25,afade=t=out:st=0.05:d=0.45,apad" if sting else 'anullsrc=r=44100:cl=stereo'; enc(['-loop', '1', '-t', str(s), '-i', str(p), '-f', 'lavfi', '-i', a, '-t', str(s)], T/f'p{n}.mp4'); parts.append(T/f'p{n}.mp4')
im = Image.new('RGBA', (W, H), SUN); d = ImageDraw.Draw(im); text(d, (130, 330), 'Normal situations.', 170, INK, 1700); still(im, 1.6, 392)
for i, (e, t, s, cap) in enumerate(cuts):
    BG = (SUN, MINT, HOT)[i % 3]; bg = Image.new('RGBA', (W, H), BG); x = W-VW-110 if i % 2 == 0 else 110; y = (H-VH)//2; tx = 110 if i % 2 == 0 else 110+VW+90; d = ImageDraw.Draw(bg); d.rounded_rectangle((x-14, y-14, x+VW+14, y+VH+14), 34, fill=INK); text(d, (tx, 350), cap, 128, '#fff6dc' if BG == HOT else INK, W-VW-330); p = T/f'b{i}.png'; bg.convert('RGB').save(p); n = len(parts)
    enc(['-loop', '1', '-t', str(s), '-i', str(p), '-ss', f'{t:.3f}', '-t', str(s), '-i', str(C.STORE/e/'video.mp4'), '-filter_complex', f'[1:v]scale={VW}:{VH}:flags=lanczos[v];[0:v][v]overlay={x}:{y}[o];[1:a]afade=t=in:d=0.04,afade=t=out:st={s-.12:.2f}:d=0.12,apad=whole_dur={s}[a]', '-map', '[o]', '-map', '[a]', '-t', str(s)], T/f'p{n}.mp4'); parts.append(T/f'p{n}.mp4')
im = Image.new('RGBA', (W, H), SUN); d = ImageDraw.Draw(im); text(d, (130, 260), 'Ridiculously unexpected endings.', 170, INK, 1500); still(im, 2, 523)
im = Image.new('RGBA', (W, H), SUN); ImageDraw.Draw(im).rectangle((0, H-170, W, H), fill=HOT); logo(im, 110, 90, 190); text(ImageDraw.Draw(im), (116, 400), 'Watch one. Then make one.', 72, INK, 1600); cast(im, ['mr_waddle', 'bobo', 'zuzu', 'sir_meow', 'potato_pete', 'professor_puddle', 'boo'], H-50, 400, 90, W-90); still(im, 3.6, 659)
(T/'l').write_text(''.join(f"file '{p}'\n" for p in parts)); out.parent.mkdir(parents=True, exist_ok=True)
subprocess.run([C.FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(T/'l'), '-af', 'loudnorm=I=-16:TP=-1.5', '-c:v', 'copy', '-c:a', 'aac', '-ar', '44100', '-movflags', '+faststart', str(out)], check=True); enc_t = 1.6+cuts[0][2]*.6; subprocess.run([C.FFMPEG, '-y', '-loglevel', 'error', '-ss', str(enc_t), '-i', str(out), '-frames:v', '1', '-q:v', '3', str(out.with_suffix('.jpg'))], check=True); print(out, len(cuts), 'clips')
