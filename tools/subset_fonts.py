#!/usr/bin/env python3
"""Subset the self-hosted fonts to the characters the page uses.
Needs: pip install fonttools brotli.
Sources: @fontsource-variable/newsreader (variable opsz+wght, latin and latin-ext files),
@ibm/plex-sans (complete woff2) and @fontsource/ibm-plex-mono. (The Arabic word in the title is drawn from Amiri's outlines by tools/arabic_path.py.)
Unpack the npm packages into one folder:
  npm pack @fontsource-variable/newsreader @ibm/plex-sans @fontsource/ibm-plex-mono  (then untar each)
Usage: python3 tools/subset_fonts.py <folder with the unpacked packages>
Newsreader is cut into two static optical sizes (text 16, display 72) with weight 400 to 500 kept variable."""
import sys, os, re, html, glob
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib import instancer
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1]
OUT = os.path.join(ROOT, 'assets', 'fonts')
raw = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
raw = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', raw, flags=re.S)
body = html.unescape(re.sub(r'<[^>]+>', ' ', raw))
js = open(os.path.join(ROOT, 'main.js'), encoding='utf-8').read()
chars = set(body) | set(''.join(re.findall(r"'([^'\n]*)'", js)))
chars |= {chr(c) for c in range(0x20, 0x7F)} | set('‘’“”–…·×−↑↓≤≥√ρλκ→')
def is_ext(c): return (0x100 <= ord(c) <= 0x24F and ord(c) != 0x131) or 0x1E00 <= ord(c) <= 0x1EFF
lat = ''.join(sorted(c for c in chars if not is_ext(c)))
ext = ''.join(sorted(c for c in chars if is_ext(c)))
print('chars', len(chars), 'ext:', ext)
def find(pat):
    hits = glob.glob(os.path.join(SRC, '**', pat), recursive=True)
    assert hits, pat
    return hits[0]
def save(f, chs, name, instance=None):
    opt = subset.Options(); opt.flavor = 'woff2'; opt.layout_features = ['*']; opt.name_IDs = ['*']
    opt.notdef_outline = True; opt.ignore_missing_unicodes = True
    sub = subset.Subsetter(opt); sub.populate(text=chs); sub.subset(f)
    if instance:
        f = instancer.instantiateVariableFont(f, instance)
    f.flavor = 'woff2'; path = os.path.join(OUT, name); f.save(path)
    print(f'{name:34s} {os.path.getsize(path):7d}')
for old in glob.glob(os.path.join(OUT, '*.woff2')):
    os.remove(old)
for style in ('normal', 'italic'):
    tag = 'roman' if style == 'normal' else 'italic'
    for cut, opsz in (('text', 16), ('display', 72)):
        for part, chs, suffix in (('latin', lat, ''), ('latin-ext', ext, '-ext')):
            f = TTFont(find(f'newsreader-{part}-opsz-{style}.woff2'))
            save(f, chs, f'newsreader-{cut}-{tag}{suffix}.woff2', instance={'opsz': opsz, 'wght': (400, 500)})
for w, n in (('Regular', 400), ('Medium', 500)):
    save(TTFont(find(f'complete/woff2/IBMPlexSans-{w}.woff2')), ''.join(sorted(chars)), f'plex-sans-{n}.woff2')
save(TTFont(find('ibm-plex-mono-latin-400-normal.woff2')), ''.join(chr(c) for c in range(0x20, 0x7F)), 'plex-mono-400.woff2')
