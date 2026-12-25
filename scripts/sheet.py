"""contact sheet: sheet.py out.png cols frame..."""
import sys; from PIL import Image
out, cols, fs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; im = [Image.open(f).convert('RGB') for f in fs]; w = min(im[0].width, int(1500/cols)); h = int(im[0].height*w/im[0].width)
S = Image.new('RGB', (w*cols, h*((len(im)+cols-1)//cols)))
for i, x in enumerate(im): S.paste(x.resize((w, h)), (i % cols*w, i//cols*h))
S.save(out)
