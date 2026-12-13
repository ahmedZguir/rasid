#!/usr/bin/env python3
"""Turn the Arabic word in the title into SVG paths, shaped with HarfBuzz and the Amiri font,
so the page can trace its letters in. Writes tools/data/rasid-ar.json.
Needs: pip install fonttools brotli uharfbuzz, and the @fontsource/amiri package unpacked
(npm pack @fontsource/amiri). Usage: python3 tools/arabic_path.py <folder with the package>"""
import glob, json, os, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

WORD = 'راصد'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = glob.glob(os.path.join(sys.argv[1], '**', 'amiri-arabic-400-normal.woff2'), recursive=True)[0]
tt = TTFont(src)
tt.flavor = None
import io
buf = io.BytesIO(); tt.save(buf); data = buf.getvalue()
face = hb.Face(data); font = hb.Font(face)
upem = face.upem
b = hb.Buffer(); b.add_str(WORD); b.guess_segment_properties()
hb.shape(font, b, {})
glyphs = tt.getGlyphSet()
order = tt.getGlyphOrder()
x = 0
parts = []
for info, pos in zip(b.glyph_infos, b.glyph_positions):
    name = order[info.codepoint]
    pen = SVGPathPen(glyphs)
    # font units, y up -> SVG, y down
    tp = TransformPen(pen, (1, 0, 0, -1, x + pos.x_offset, -pos.y_offset))
    glyphs[name].draw(tp)
    bp = BoundsPen(glyphs); glyphs[name].draw(TransformPen(bp, (1, 0, 0, -1, x + pos.x_offset, -pos.y_offset)))
    d = pen.getCommands()
    if d:
        parts.append({'glyph': name, 'cluster': info.cluster, 'd': d, 'bounds': bp.bounds})
    x += pos.x_advance
# HarfBuzz gives visual order (left to right on screen); a reader writes right to left
parts.sort(key=lambda p: -p['bounds'][2])
xs = [p['bounds'][0] for p in parts] + [p['bounds'][2] for p in parts]
ys = [p['bounds'][1] for p in parts] + [p['bounds'][3] for p in parts]
pad = 30
box = [min(xs) - pad, min(ys) - pad, max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad]
out = {'word': WORD, 'upem': upem, 'viewBox': [round(v) for v in box], 'paths': [p['d'] for p in parts]}
json.dump(out, open(os.path.join(ROOT, 'tools', 'data', 'rasid-ar.json'), 'w'), ensure_ascii=False)
print(len(parts), 'paths, viewBox', out['viewBox'])
