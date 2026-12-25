"""FFmpeg packaging, verification and social exports. Text is rasterised with Pillow, never put in filter strings."""
import json, subprocess, re, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from . import config as C
class MediaError(RuntimeError): pass
def run(a, timeout=900):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=timeout)
    if r.returncode: raise MediaError(r.stderr.strip()[-500:])
    return r
FF = [C.FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-nostdin']
def encoder():  # VideoToolbox only when explicitly requested (macOS)
    import os
    return ['-c:v', 'h264_videotoolbox', '-b:v', '9M'] if os.environ.get('CF_H264') == 'videotoolbox' else ['-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-profile:v', 'high']
def loudness(p): return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', run([C.FFMPEG, '-hide_banner', '-nostdin', '-i', p, '-vn', '-af', 'ebur128', '-f', 'null', '-']).stderr)[-1])
def mix(wav, target=-16):
    """One fixed gain for the whole file, so loops stay seamless and comic pauses stay quiet. The limiter leaves room for AAC overshoot."""
    return f'volume={max(-20, min(20, target-loudness(wav))):.2f}dB,alimiter=limit=0.7:level=false:latency=true:attack=2:release=60'
def encode(frames, wav, out, rate, fps):
    norm = mix(wav)
    run([*FF, '-framerate', rate, '-i', Path(frames)/'%05d.png', '-i', wav, '-map', '0:v', '-map', '1:a', *encoder(), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-r', fps, '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-af', norm, '-movflags', '+faststart', '-shortest', out])
def remix(video, wav, out): run([*FF, '-i', video, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-af', mix(wav), '-movflags', '+faststart', '-shortest', out])
def webm(src, out): run([*FF, '-i', src, '-c:v', 'libvpx-vp9', '-crf', '33', '-b:v', '0', '-row-mt', '1', '-cpu-used', '4', '-c:a', 'libopus', '-b:a', '96k', out])
def gif(src, out, w=360): run([*FF, '-t', '6', '-i', src, '-vf', f'fps=12,scale={int(w)}:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer', out])
def probe(p): return json.loads(run([C.FFPROBE, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', p]).stdout)
def verify(p, duration, size=None, audio=True):
    """Independent check of a finished file. Raises MediaError with the reason."""
    j = probe(p); v = next((s for s in j['streams'] if s['codec_type'] == 'video'), None); a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    if not v: raise MediaError('no video stream')
    if audio and not a: raise MediaError('no audio stream')
    d = float(j['format']['duration'])
    if abs(d-duration) > .35: raise MediaError(f'duration {d:.2f}s, expected {duration:.2f}s')
    if size and (v['width'], v['height']) != tuple(size): raise MediaError(f"size {v['width']}x{v['height']}, expected {size}")
    err = run([C.FFMPEG, '-hide_banner', '-nostdin', '-i', p, '-vf', 'blackdetect=d=0.4:pix_th=0.05', '-af', 'volumedetect', '-f', 'null', '-']).stderr
    if 'black_start' in err: raise MediaError('black section detected')
    m = re.search(r'max_volume: (-?[\d.]+) dB', err); mv = re.search(r'mean_volume: (-?[\d.]+) dB', err)
    if audio and (not m or float(m[1]) < -40): raise MediaError('audio is silent')
    return dict(codec=v['codec_name'], width=v['width'], height=v['height'], fps=v['r_frame_rate'], duration=round(d, 3), audio=a and a['codec_name'], bytes=int(j['format']['size']), peakDb=m and float(m[1]), meanDb=mv and float(mv[1]), pixFmt=v.get('pix_fmt'))
def dhash(im, n=8):
    g = im.convert('L').resize((n+1, n), Image.LANCZOS); p = list(g.getdata()); return ''.join(f'{sum((p[r*(n+1)+c] > p[r*(n+1)+c+1]) << c for c in range(n)):02x}' for r in range(n))
def visual_print(frames, n=8):
    f = sorted(Path(frames).glob('[0-9]*.png')); return [dhash(Image.open(f[int((i+.5)*len(f)/n)])) for i in range(n)]
def hamming(a, b): return sum(bin(int(x, 16) ^ int(y, 16)).count('1') for x, y in zip(a, b))/(64*max(1, len(a)))
def thumbs(frames, t, rate, out_dir):
    f = sorted(Path(frames).glob('[0-9]*.png')); im = Image.open(f[min(len(f)-1, int(t*rate))]).convert('RGB'); im.save(out_dir/'poster.jpg', quality=88, optimize=True); s = im.copy(); s.thumbnail((480, 600)); s.save(out_dir/'thumb.jpg', quality=82, optimize=True)
    n = 10; k = [Image.open(f[int((i+.5)*len(f)/n)]).convert('RGB') for i in range(n)]; w, h = 240, round(240*k[0].height/k[0].width); S = Image.new('RGB', (w*5, h*2)); [S.paste(x.resize((w, h)), (i % 5*w, i//5*h)) for i, x in enumerate(k)]; S.save(out_dir/'contact.jpg', quality=82)
def loop_report(frames):
    """Mean absolute pixel difference across the seam, compared with ordinary neighbouring frames."""
    import statistics as st
    f = sorted(Path(frames).glob('[0-9]*.png')); g = lambda p: list(Image.open(p).convert('L').resize((96, 120)).getdata()); d = lambda a, b: sum(abs(x-y) for x, y in zip(a, b))/len(a)
    seam = d(g(f[-1]), g(f[0])); k = range(0, len(f)-1, max(1, len(f)//30)); near = [d(g(f[i]), g(f[i+1])) for i in k]; return dict(seam=round(seam, 3), typical=round(st.median(near), 3), max=round(max(near), 3), seamless=seam <= max(1.5, max(near)))
FONT = C.ROOT/'assets/fonts'
def font(sz, bold=True):
    for p in (FONT/('Baloo2-ExtraBold.ttf' if bold else 'Baloo2-SemiBold.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'):
        if Path(p).exists(): return ImageFont.truetype(str(p), sz)
    return ImageFont.load_default(sz)
PRESETS = {  # platform: (aspect size, note)
    'youtube_shorts': (1080, 1920), 'facebook_reels': (1080, 1920), 'instagram_reels': (1080, 1920), 'tiktok': (1080, 1920), 'instagram_feed': (1080, 1350), 'square': (1080, 1080), 'youtube': (1920, 1080), 'linkedin': (1080, 1350), 'x': (1080, 1350)}
INK, CREAM, HOT, SUN, TEAL = '#1B1430', '#FFF4DF', '#FF4F3A', '#FFC93C', '#12B5A6'
def card(size, box, title):
    W, H = size; im = Image.new('RGBA', size, INK); d = ImageDraw.Draw(im); x, y, w, h = box
    if H > W*1.3:
        for i, c in enumerate((HOT, SUN, TEAL)): d.rectangle((0, y-10-14*(3-i), W, y-10-14*(2-i)-1), fill=c)
        sz = 104; lines = textwrap.wrap(title, 16) or ['']
        while sz > 48 and (max(d.textlength(l, font=font(sz)) for l in lines) > W-120 or len(lines)*sz*.95 > y-90): sz -= 4
        ty = max(40, (y-52-len(lines)*sz*.95)/2)
        for l in lines: d.text((W/2, ty), l, font=font(sz), fill=CREAM, anchor='ma'); ty += sz*.95
        d.text((W/2, y+h+58), 'CHAOSFACTORY', font=font(58), fill=SUN, anchor='ma'); d.text((W/2, y+h+128), 'by Krisvik', font=font(34, False), fill=CREAM, anchor='ma')
    elif W > H*1.3:
        lines = textwrap.wrap(title, 11); d.text((W-(W-x-w)/2, H*.86), 'CHAOSFACTORY', font=font(40), fill=SUN, anchor='mm'); sz = 78; ty = H/2-len(lines)*sz/2
        for l in lines: d.text((x/2, ty), l, font=font(sz), fill=CREAM, anchor='ma'); ty += sz
    d.rectangle((x, y, x+w-1, y+h-1), fill=(0, 0, 0, 0)); return im
def social(src, preset, title, out, size):
    """Recompose the 4:5 master. No cropping of the action, no stretched pixels."""
    W, H = PRESETS[preset]; w0, h0 = size; k = min(W/w0, H/h0); w, h = round(w0*k)//2*2, round(h0*k)//2*2; x, y = (W-w)//2, (H-h)//2 if H <= W*1.3 else round((H-h)*.52)
    p = Path(out).with_suffix('.card.png'); card((W, H), (x, y, w, h), title).save(p)
    run([*FF, '-i', src, '-loop', '1', '-i', p, '-filter_complex', f'[0:v]scale={w}:{h}:flags=lanczos,pad={W}:{H}:{x}:{y}[v];[v][1:v]overlay=0:0:shortest=1,format=yuv420p[o]', '-map', '[o]', '-map', '0:a', *encoder(), '-c:a', 'copy', '-movflags', '+faststart', out]); p.unlink(); return out
def srt(subs):
    def ts(t): ms = round(t*1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    return ''.join(f"{i+1}\n{ts(s['t'])} --> {ts(s['t']+s['dur'])}\n{s['text']}\n\n" for i, s in enumerate(subs))
