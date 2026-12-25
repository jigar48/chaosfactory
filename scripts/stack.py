"""stack.py out.png a.png b.png ... : stack contact sheets vertically with labels"""
import sys, os
from PIL import Image, ImageDraw
a = [(p, Image.open(p)) for p in sys.argv[2:] if os.path.exists(p)]; S = Image.new('RGB', (a[0][1].width, sum(i.height for _, i in a))); y = 0; d = ImageDraw.Draw(S)
for p, i in a: S.paste(i, (0, y)); d.text((4, y+2), os.path.basename(p), fill=(255, 0, 80)); y += i.height
S.save(sys.argv[1])
