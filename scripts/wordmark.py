"""Outlines the logo and wordmark, so the SVGs need no font. wordmark.py"""
from pathlib import Path; from fontTools.ttLib import TTFont; from fontTools.pens.svgPathPen import SVGPathPen; from fontTools.pens.transformPen import TransformPen
R = Path(__file__).resolve().parents[1]
def run(text, font, size, x, y, fill):
    f = TTFont(R/'assets/fonts'/font); g, m, k = f.getGlyphSet(), f.getBestCmap(), size/f['head'].unitsPerEm; p = SVGPathPen(g, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
    for c in text: g[m[ord(c)]].draw(TransformPen(p, (k, 0, 0, -k, x, y))); x += g[m[ord(c)]].width*k
    return f'<path d="{p.getCommands()}" fill="{fill}"/>', x
mark = (R/'apps/web/public/brand/mark.svg').read_text(); inner = mark[mark.index('>')+1:mark.rindex('</svg>')]
for name, ink in (('wordmark', '#2b1140'), ('wordmark-light', '#fff6dc')):
    a, w = run('ChaosFactory', 'Baloo2-ExtraBold.ttf', 74, 108, 66, ink); b, _ = run('by Krisvik', 'Baloo2-SemiBold.ttf', 24, 112, 90, ink); i = inner.replace('fill="#2b1140"/><path d="M66', f'fill="{ink}"/><path d="M66').replace('4-4 4z" fill="#2b1140"', f'4-4 4z" fill="{ink}"')
    if ink != '#2b1140': i = i.replace('fill="#fff"', 'fill="#ffd23f"')
    (R/f'apps/web/public/brand/{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w+8:.0f} 100" role="img" aria-label="ChaosFactory by Krisvik">{i}{a}{b}</svg>')
