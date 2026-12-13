#!/usr/bin/env python3
"""Assemble index.html from tools/index.template.html, generating the inline SVG charts and the
scroll-story scene. Optional: the site needs no build step. Run only to change a chart or the
story:  python3 tools/build.py   (run tools/diagram.py first if the diagram slide changed)."""
import json, math, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'tools', 'data')
ACC = '#951E31'


def esc(s):
    return html.escape(str(s), quote=True)


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    return '#' + ''.join(f'{round(a + (b - a) * t):02x}' for a, b in zip(c1, c2))


def lum(hexc):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hexrgb(hexc)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ------------------------------------------------------------------ story
# The deck's colours, toned to the page: neutral panels, ink titles, the page's sans.
DG_BG = {'enrich-panel': '#F6F3EE', 'enrich-geo-panel': '#ECE6DF', 'stores-panel': '#F1EEE8', 'filter-panel-rose': '#F6F3EE',
         'filter-panel-lavender': '#ECE8E1', 'analysis-panel': '#F1ECE4', 'analysis-disaster-box': '#E6E1D8',
         'analysis-chatbot-box': '#E6E1D8', 'analysis-hier-box': '#E6E1D8'}
DG_TITLES = ('enrich-title', 'stores-title', 'filter-title-situational', 'edges-citizens-label', 'edges-personnel-label')


def story():
    scene = open(os.path.join(DATA, 'diagram-scene.html'), encoding='utf-8').read()
    scene = scene.replace('<img decoding="async"', '<img loading="lazy" decoding="async"')
    scene = re.sub(r'<div data-k="diagram-card"[^>]*>\s*</div>\s*', '', scene, count=1)
    assert 'diagram-card' not in scene
    cfg = json.load(open(os.path.join(DATA, 'story.json'), encoding='utf-8'))
    cam = json.load(open(os.path.join(DATA, 'diagram-camera.json')))

    def retag(m):
        tag = m.group(0)
        k = re.search(r'data-k="([^"]+)"', tag).group(1)
        if k in cfg['remap']:
            tag = re.sub(r'data-b="\d+"', f'data-b="{cfg["remap"][k]}"', tag)
        if k in DG_BG:
            tag = re.sub(r'background:#[0-9a-fA-F]{6}', f'background:{DG_BG[k]}', tag)
        if k in DG_TITLES:
            tag = re.sub(r'(?<![-\w])color:#[0-9a-fA-F]{6}', 'color:#1C1A17', tag)
        return tag
    scene = re.sub(r'<(?:div|p|svg|img)[^>]*data-k="[^"]+"[^>]*>', retag, scene)
    scene = scene.replace('font-family:Arial, sans-serif', 'font-family:var(--sans)').replace('font-weight:700', 'font-weight:500')
    # arrows: blues, greens and purples to a warm grey, the deck's reds to the page accent
    for c in ('2C10C0', '121E6F', '568A26', '2E73B5', '8DB45F', '0046A0'):
        scene = scene.replace(f'"#{c}"', '"#57534C"')
    for c in ('5A0805', '8E0000', '6B150E'):
        scene = scene.replace(f'"#{c}"', '"#951E31"')
    steps = []
    for i, c in enumerate(cfg['steps']):
        mbox = f' data-mbox="{",".join(map(str, c["mbox"]))}"' if 'mbox' in c else ''
        steps.append(f'<li class="st-step" data-i="{i}" data-last="{c["last"]}" data-box="{",".join(map(str, c["box"]))}"{mbox}>'
                     f'<b class="st-tag">{esc(c["tag"])}</b> <span class="st-text">{esc(c["text"])}</span></li>')
    dots = ''.join(f'<span class="st-dot" data-i="{i}"></span>' for i in range(len(steps)))
    rail = '\n'.join(f'          <li data-i="{i}"><span>{esc(c["tag"])}</span></li>' for i, c in enumerate(cfg['steps']))
    return {
        'STORY_SCENE': scene,
        'STORY_STEPS': '\n'.join(steps),
        'STORY_DOTS': dots,
        'STORY_RAIL': rail,
        'STORY_FULL': ','.join(map(str, cam['full'])),
        'STORY_N': str(len(steps)),
        'STORY_IMG_W': str(cam['img'][0] // 2), 'STORY_IMG_H': str(cam['img'][1] // 2),
    }


# ------------------------------------------------------------------ map
NAMES_SHORT = {'Kahramanmaraş': 'Kahramanmaraş', 'Gaziantep': 'Gaziantep', 'Şanlıurfa': 'Şanlıurfa', 'Diyarbakır': 'Diyarbakır'}
LABELS = {  # name anchor (viewBox units), from the label positions in the paper's Figure 3
    'Malatya': (305.8, 86), 'Elazığ': (412.8, 76), 'Diyarbakır': (493, 136), 'Kahramanmaraş': (206.4, 160),
    'Adıyaman': (322, 172), 'Adana': (88, 210), 'Gaziantep': (262, 252), 'Şanlıurfa': (387.8, 228),
    'Hatay': (141.6, 330),
}
OUTSIDE = {'Osmaniye': ((140, 232), (60, 300), (2, 318), 'start'), 'Kilis': ((219.8, 279.2), (222, 332), (226, 350), 'start')}


def ranks(v):
    order = sorted(v.values(), reverse=True)
    return {k: 1 + order.index(x) for k, x in v.items()}


def damage_map():
    g = json.load(open(os.path.join(DATA, 'turkiye-provinces.json'), encoding='utf-8'))
    vals = json.load(open(os.path.join(DATA, 'damage-maps.json'), encoding='utf-8'))
    vb = g['viewBox']
    rep, off = vals['reports'], vals['official']
    rr, ro = ranks(rep), ranks(off)
    bg = hexrgb('#FBFBF9')
    def fill(v, key):
        lo, hi = min(v.values()), max(v.values())
        t = (v[key] - lo) / (hi - lo)
        return mix(hexrgb('#F3E4E3'), hexrgb(ACC), 0.08 + 0.92 * t)
    def fill_o(v, key):
        lo, hi = min(v.values()), max(v.values())
        t = (v[key] - lo) / (hi - lo)
        return mix(hexrgb('#E9E6E0'), hexrgb('#2F2C28'), 0.05 + 0.9 * t)
    o = [f'<svg class="dmap" viewBox="-10 -10 {vb[2] + 20} {vb[3] + 20}" role="group" aria-labelledby="dm-t dm-d">',
         '<title id="dm-t">Damage per province, from citizen reports and from official inspections</title>',
         '<desc id="dm-d">' + esc('Log10 counts. Citizen reports: ' + ', '.join(f'{k} {rep[k]:.1f}' for k in sorted(rep, key=lambda k: -rep[k])) +
                                  '. Official inspections: ' + ', '.join(f'{k} {off[k]:.1f}' for k in sorted(off, key=lambda k: -off[k])) + '.') + '</desc>',
         '<g class="dm-nb" aria-hidden="true">' + ''.join(f'<path d="{d}"/>' for d in g['neighbours']) + '</g>']
    for layer, f in (('reports', fill), ('official', fill_o)):
        v = rep if layer == 'reports' else off
        o.append(f'<g class="dm-layer dm-layer--{layer}" aria-hidden="true">')
        for n, p in g['provinces'].items():
            o.append(f'<path class="dm-prov" d="{p["d"]}" style="fill:{f(v, n)}"/>')
        o.append('</g>')
    # hit targets with data for the tooltip
    o.append('<g class="dm-hit">')  # focusable provinces, each with its own label
    for n, p in g['provinces'].items():
        lab = (f'{n}. Citizen reports: log10 {rep[n]:.1f}, rank {rr[n]} of 11. '
               f'Official inspections: log10 {off[n]:.1f}, rank {ro[n]} of 11.')
        o.append(f'<path d="{p["d"]}" tabindex="0" role="img" aria-label="{esc(lab)}" data-n="{esc(n)}" '
                 f'data-r="{rep[n]:.1f}" data-rr="{rr[n]}" data-o="{off[n]:.1f}" data-ro="{ro[n]}"/>')
    o.append('</g>')
    short = {'Kahramanmaraş': 'K.Maraş', 'Gaziantep': 'G.Antep', 'Şanlıurfa': 'Ş.Urfa'}
    o.append('<g class="dm-labels" aria-hidden="true">')
    for n, (x, y) in LABELS.items():
        if n in short:
            o.append(f'<text class="dm-lab" x="{x}" y="{y}" text-anchor="middle"><tspan class="t-full">{esc(n)}</tspan>'
                     f'<tspan class="t-short">{esc(short[n])}</tspan></text>')
        else:
            o.append(f'<text class="dm-lab" x="{x}" y="{y}" text-anchor="middle">{esc(n)}</text>')
    for n, (a, b, t, anc) in OUTSIDE.items():
        o.append(f'<path class="dm-leader" d="M{a[0]} {a[1]}L{b[0]} {b[1]}"/>')
        o.append(f'<text class="dm-lab dm-lab--out" x="{t[0]}" y="{t[1]}" text-anchor="{anc}">{esc(n)}</text>')
    o.append('</g></svg>')
    # legend ramps
    def ramp(cols):
        return ','.join(cols)
    lr = [fill({'a': 0, 'b': 1}, 'a'), fill({'a': 0, 'b': 1}, 'b')]
    lo_ = [fill_o({'a': 0, 'b': 1}, 'a'), fill_o({'a': 0, 'b': 1}, 'b')]
    def top5(v):
        names = sorted(v, key=lambda k: -v[k])[:5]
        out = []
        for k in names:  # join ties with "and"
            if out and v[k] == v[out[-1][0]]:
                out[-1].append(k)
            else:
                out.append([k])
        return ', '.join(' and '.join(g) for g in out)
    order = (f'Highest first. Citizen reports: {top5(rep)}. Official inspections: {top5(off)}.')
    return {'DAMAGE_MAP': '\n'.join(o), 'RAMP_R': ramp(lr), 'RAMP_O': ramp(lo_), 'MAP_ORDER': esc(order)}


# ------------------------------------------------------------------ scatter (economic loss)
def scatter(variant):
    pts = json.load(open(os.path.join(DATA, 'province-agreement.json'), encoding='utf-8'))['economic']
    wide = variant == 'wide'
    if wide:
        W, H, L, R, T, B = 720, 470, 70, 700, 26, 410
    else:
        W, H, L, R, T, B = 360, 400, 46, 346, 18, 336
    xmin, xmax, ymin, ymax = -0.7, 3.2, 2.0, 4.3
    X = lambda v: L + (v - xmin) / (xmax - xmin) * (R - L)
    Y = lambda v: B - (v - ymin) / (ymax - ymin) * (B - T)
    o = [f'<svg class="chart chart--{variant}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="sc-t-{variant} sc-d-{variant}">',
         f'<title id="sc-t-{variant}">RASID economic-loss estimate against World Bank GRADE direct damage, by province</title>',
         f'<desc id="sc-d-{variant}">Log-log scatter of 11 provinces, rising from Kilis to Hatay close to a fitted line with slope 0.61. Spearman rho 0.964, log-r 0.931.</desc>']
    xt = [(0, '$1M'), (1, '$10M'), (2, '$100M'), (3, '$1B')]
    yt = [(2, '$100M'), (3, '$1B'), (4, '$10B')]
    for v, lab in yt:
        o.append(f'<path class="c-grid" d="M{L} {Y(v):.1f}H{R}"/><text class="c-tick" x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{lab}</text>')
    for v, lab in xt:
        o.append(f'<path class="c-grid" d="M{X(v):.1f} {T}V{B}"/><text class="c-tick" x="{X(v):.1f}" y="{B + 20}" text-anchor="middle">{lab}</text>')
    o.append(f'<path class="c-axis" d="M{L} {B}H{R}"/>')
    o.append(f'<text class="c-axlab" x="{R}" y="{B + 44}" text-anchor="end">RASID estimate (log scale)</text>')
    o.append(f'<text class="c-axlab" x="{L + 8}" y="{T + 8}">World Bank GRADE</text>')
    xs = [p['log_x'] for p in pts]; ys = [p['log_y'] for p in pts]
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    fx0, fx1 = max(-0.55, (ymin + 0.01 - a) / b), 3.1
    o.append(f'<path class="c-fit" data-a="fade" style="--t:200" d="M{X(fx0):.1f} {Y(a + b * fx0):.1f}L{X(fx1):.1f} {Y(a + b * fx1):.1f}"/>')
    fl_y = 2.6; fl_x = (fl_y - a) / b
    o.append(f'<text class="c-note" x="{X(fl_x) + 12:.1f}" y="{Y(fl_y) + 5:.1f}">slope {b:.2f}</text>')
    off = {'Hatay': (-11, -4, 'end'), 'Kahramanmaraş': (-11, -6, 'end'), 'Gaziantep': (10, 14, 'start'),
           'Malatya': (-11, -5, 'end'), 'Adana': (-11, 4, 'end'), 'Osmaniye': (-11, -3, 'end'),
           'Şanlıurfa': (10, 12, 'start'), 'Elazığ': (10, 5, 'start'), 'Kilis': (0, -13, 'middle')}
    short = {'Kahramanmaraş': 'K.Maraş', 'Gaziantep': 'G.Antep', 'Şanlıurfa': 'Ş.Urfa'}
    order = sorted(pts, key=lambda p: p['log_x'])
    for k, p in enumerate(order):
        cx, cy = X(p['log_x']), Y(p['log_y'])
        o.append(f'<circle class="c-pt" data-a="pop" data-n="{esc(p["province"])}" style="--t:{300 + k * 60}" cx="{cx:.1f}" cy="{cy:.1f}" r="{6 if wide else 5}"/>')
        if p['province'] in off:
            dx, dy, anc = off[p['province']]
            nm = p['province'] if wide else short.get(p['province'], p['province'])
            o.append(f'<text class="c-lab" data-a="fade" style="--t:{400 + k * 60}" x="{cx + dx:.1f}" y="{cy + dy:.1f}" text-anchor="{anc}">{esc(nm)}</text>')
    pair = [p for p in pts if p['province'] in ('Adıyaman', 'Diyarbakır')]
    px = max(X(p['log_x']) for p in pair); py = sum(Y(p['log_y']) for p in pair) / 2
    if wide:
        o.append(f'<text class="c-lab" data-a="fade" style="--t:1100" x="{px + 12:.1f}" y="{py + 5:.1f}">Adıyaman, Diyarbakır</text>')
    else:
        o.append(f'<text class="c-lab" data-a="fade" style="--t:1100" x="{px + 8:.1f}" y="{py + 2:.1f}">Adıyaman,</text>'
                 f'<text class="c-lab" data-a="fade" style="--t:1100" x="{px + 8:.1f}" y="{py + 16:.1f}">Diyarbakır</text>')
    o.append('</svg>')
    return '\n'.join(o)


# ------------------------------------------------------------------ horizontal bars
def hbars(rows, uid, title, desc, vmax, fmt, delta_row=None, **_):
    """Horizontal bars as HTML, so the labels stay legible at any width. The bar grows with a transform."""
    o = [f'<div class="hb" role="img" aria-label="{esc(title)}. {esc(desc)}">']
    for i, (name, v, ours) in enumerate(rows):
        lab = fmt(v)
        delta = f' <span class="hb-d">+{v - delta_row:.3f}</span>' if ours and delta_row is not None else ''
        o.append(f'<div class="hb-row{" hb-row--ours" if ours else ""}" aria-hidden="true"><span class="hb-name">{esc(name)}</span>'
                 f'<span class="hb-track"><span class="hb-bar" data-a="grow" style="--w:{100 * v / vmax:.1f}%;--t:{i * 80}"></span></span>'
                 f'<span class="hb-val" data-a="fade" style="--t:{350 + i * 80}">{esc(lab)}{delta}</span></div>')
    o.append('</div>')
    return '\n'.join(o)


def geocode_bars():
    rows = [('GeoParsePy', 0.396, False), ('LLM, direct lat/lon', 0.460, False), ('TopoBERT + Nominatim', 0.539, False),
            ('spaCy NER + Nominatim', 0.558, False), ('RASID', 0.659, True)]
    return hbars(rows, 'geo', 'Geocoding F1 on IDRISI-DE', 'F1: GeoParsePy 0.396, LLM direct 0.460, TopoBERT 0.539, spaCy 0.558, RASID 0.659.',
                 0.75, lambda v: f'{v:.3f}', delta_row=0.558)


def vlm_bars():
    rows = [('Qwen3.5-9B (its base)', 23.13, False), ('Qwen3-32B', 27.21, False), ('GPT-5', 29.65, False), ('DisasterVLM-9B', 51.50, True)]
    return hbars(rows, 'vlm', 'Incident reasoning, ROUGE-L', 'ROUGE-L on incident reasoning: Qwen3.5-9B 23.13, Qwen3-32B 27.21, GPT-5 29.65, DisasterVLM-9B 51.50.',
                 60, lambda v: f'{v:.2f}', label_w=180, W=560, bh=22, gap=12)


def chat_bars():
    rows = [('RAG alone', 51, False), ('RASID assistant', 88, True)]
    return hbars(rows, 'chat', 'Assistant answers judged correct', 'RAG alone 51 percent, RASID assistant 88 percent, of 100 questions.',
                 100, lambda v: f'{v}%', label_w=150, W=520, bh=26, gap=12)


# ------------------------------------------------------------------ trade-off: recall vs standing flags (Table 6)
def tradeoff(variant):
    det = [('Local Moran’s I', 4, 0.06, False), ('Neighbours’ median', 73, 0.53, False), ('RASID', 184, 0.56, True),
           ('Map-wide rate', 467, 0.34, False), ('Kulldorff scan', 1176, 0.07, False), ('Naive-empty', 1267, 0.36, False)]
    wide = variant == 'wide'
    W, H = (640, 380) if wide else (360, 360)
    L, R, T, B = (64, 620, 20, 320) if wide else (44, 346, 16, 300)
    lx0, lx1 = math.log10(2), math.log10(3000)
    X = lambda f: L + (math.log10(f) - lx0) / (lx1 - lx0) * (R - L)
    Y = lambda v: B - v / 0.65 * (B - T)
    o = [f'<svg class="chart chart--{variant}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="to-t-{variant} to-d-{variant}">',
         f'<title id="to-t-{variant}">Blindspot recall against standing flags, Hurricane Harvey</title>',
         f'<desc id="to-d-{variant}">Recall over all induced gaps against the number of cells flagged on the untouched map. '
         'RASID 0.56 with 184 flags; neighbours median 0.53 with 73; naive-empty 0.36 with 1,267; map-wide rate 0.34 with 467; '
         'Kulldorff scan 0.07 with 1,176; Local Moran 0.06 with 4.</desc>']
    for v in (0, 0.2, 0.4, 0.6):
        o.append(f'<path class="c-grid" d="M{L} {Y(v):.1f}H{R}"/><text class="c-tick" x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{v:.1f}</text>')
    for f in (10, 100, 1000):
        o.append(f'<path class="c-grid" d="M{X(f):.1f} {T}V{B}"/><text class="c-tick" x="{X(f):.1f}" y="{B + 20}" text-anchor="middle">{f:,}</text>')
    o.append(f'<path class="c-axis" d="M{L} {B}H{R}"/>')
    o.append(f'<text class="c-axlab" x="{R}" y="{B + 44 if wide else B + 42}" text-anchor="end">cells flagged on the untouched map (log)</text>')
    o.append(f'<text class="c-axlab" x="{L + 8}" y="{T + 8}">recall of induced gaps</text>')
    offs = {'Local Moran’s I': (10, -8, 'start'), 'Neighbours’ median': (-10, -10, 'end'), 'RASID': (10, -10, 'start'),
            'Map-wide rate': (-10, 18, 'end'), 'Kulldorff scan': (-10, -10, 'end'), 'Naive-empty': (0, -13, 'middle')}
    if not wide:
        offs['Neighbours’ median'] = (-8, 16, 'end')
    for k, (n, f, r, ours) in enumerate(det):
        cx, cy = X(f), Y(r)
        o.append(f'<circle class="c-pt{" c-pt--ours" if ours else " c-pt--base"}" data-a="pop" data-n="{esc(n)}: recall {r:.2f}, {f:,} standing flags" style="--t:{200 + k * 80}" cx="{cx:.1f}" cy="{cy:.1f}" r="{7 if ours else 5.5}"/>')
        dx, dy, anc = offs[n]
        o.append(f'<text class="c-lab{" c-lab--ours" if ours else ""}" data-a="fade" style="--t:{300 + k * 80}" x="{cx + dx:.1f}" y="{cy + dy:.1f}" text-anchor="{anc}">{esc(n)}</text>')
    o.append('</svg>')
    return '\n'.join(o)


CHANNELS = ['Web', 'Android', 'iOS', 'WhatsApp', 'SMS', 'Voice']                      # the paper's six channels
ANALYSES = ['Damage', 'Loss', 'Displaced', 'Priority', 'Blindspots', 'Assistant']     # what RASID gives back


def rosette(side):
    """A twelve-pointed star rosette in the manner of Islamic star patterns, self-similar at four scales:
    a large star of three squares in double strapwork, a lapis star turned inside it, a rose star at the
    heart, small eight-pointed stars on alternate tips and tiny stars on their outer points.
    Left ('in'): the six labelled tips are RASID's reporting channels; blue signals run from each to the heart.
    Right ('out'): the tips are what RASID gives back; maroon signals run from the heart to each.
    Signals move by stroke-dashoffset, nodes light by opacity and scale; the lines draw themselves in once."""
    import math
    inward = side == 'l'
    labels = CHANNELS if inward else ANALYSES
    R = 92.0
    def P(r, deg, cx=0.0, cy=0.0):
        return (round(cx + r * math.sin(math.radians(deg)), 2), round(cy - r * math.cos(math.radians(deg)), 2))
    def squares(cx, cy, r, rot, n, cls, lv):
        out = []
        for j in range(n):
            pts = ' '.join('%s,%s' % P(r, rot + j * 90 / n + 90 * k, cx, cy) for k in range(4))
            out.append(f'<polygon class="{cls} ro-draw" style="--lv:{lv}" pathLength="1" points="{pts}"/>')
        return ''.join(out)
    def outline(r, rot, n):            # star of n squares as one closed shape, for its fill
        tips = 4 * n
        step = 360 / tips
        ri = r * math.cos(math.radians(45)) / math.cos(math.radians(45 - step / 2))
        pts = []
        for k in range(tips):
            pts.append('%s,%s' % P(r, rot + step * k))
            pts.append('%s,%s' % P(ri, rot + step * k + step / 2))
        return ' '.join(pts)
    ri = R * math.cos(math.radians(45)) / math.cos(math.radians(30))      # inner dodecagon of the big star
    rn, rc = R * 0.56, R * 0.24
    r2, r3 = 15.0, 5.2
    lab_t = [60 * k for k in range(6)]                 # labelled tips
    o = [f'<svg class="rosette rosette--{side}" viewBox="-165 -165 330 330" role="img" '
         f'aria-label="{"Six reporting channels flowing into RASID: " if inward else "What RASID gives back: "}{", ".join(labels)}.">']
    o.append(f'<polygon class="ro-f1" points="{outline(R, 0, 3)}"/>')
    o.append(f'<polygon class="ro-f2" points="{outline(rn, 15, 3)}"/>')
    o.append(f'<polygon class="ro-f3" points="{outline(rc, 0, 3)}"/>')
    # a soft glow behind each labelled point, shown while the pointer is near it
    o.append('<g class="ro-halos">' + ''.join('<circle class="ro-halo" data-k="%d" cx="%s" cy="%s" r="26"/>' % ((k,) + P(R, th)) for k, th in enumerate(range(0, 360, 60))) + '</g>')
    o.append(f'<circle class="ro-ring ro-draw" style="--lv:1" pathLength="1" r="{ri - 7:.1f}"/>')
    o.append('<g>' + ''.join('<line class="ro-spoke ro-draw" style="--lv:0" pathLength="1" x1="0" y1="0" x2="%s" y2="%s"/>' % P(ri, 15 + 30 * k) for k in range(12)) + '</g>')
    o.append('<g class="ro-strap">' + squares(0, 0, R, 0, 3, 'ro-s1', 1) + '</g>')
    o.append('<g class="ro-chan">' + squares(0, 0, R, 0, 3, 'ro-c1', 1) + '</g>')
    o.append('<g>' + squares(0, 0, rn, 15, 3, 'ro-l2', 0) + squares(0, 0, rc, 0, 3, 'ro-l2', 0) + '</g>')
    small, tiny, beads = [], [], []
    for th in lab_t:
        cx, cy = P(R, th)
        small.append(squares(cx, cy, r2, th, 2, 'ro-l3', 2))
        for dj in (-45, 0, 45):
            tx, ty = P(r2, th + dj, cx, cy)
            tiny.append(squares(tx, ty, r3, th + 22.5, 2, 'ro-l4', 3))
    for th in range(30, 360, 60):
        beads.append(P(R + 4, th))
    o.append('<g>' + ''.join(small) + ''.join(tiny) + '</g>')
    t0s = [(2.4 + 2.1 * k) if inward else (2.4 + 2.1 * ((k + 2) % 6) + 2.6) for k in range(6)]
    # labels, each with a coloured twin that lights while its signal runs (left: as it leaves; right: as it arrives)
    labs = []
    for k, (th, name) in enumerate(zip(lab_t, labels)):
        lt = t0s[k] if inward else t0s[k] + 1.8
        x, y = P(R + (47 if th in (0, 180) else 43), th)
        dy = {0: -2, 180: 9}.get(th, 4)
        labs.append(f'<text class="ro-lab" x="{x}" y="{round(y + dy, 1)}" text-anchor="middle">{esc(name.upper())}</text>')
        labs.append(f'<text class="ro-lab ro-lab--on" data-k="{k}" style="--t0:{lt:.2f}s" x="{x}" y="{round(y + dy, 1)}" text-anchor="middle">{esc(name.upper())}</text>')
        labs.append(f'<text class="ro-lab ro-lab--hov" data-k="{k}" x="{x}" y="{round(y + dy, 1)}" text-anchor="middle">{esc(name.upper())}</text>')
    o.append('<g class="ro-labs">' + ''.join(labs) + '</g>')
    # signal chains: outer point, tip, octagon vertex, lapis tip, heart (reversed on the right)
    cyc = 12.6
    sig, pulse = [], []
    for k, th in enumerate(lab_t):
        cx, cy = P(R, th)
        path = [P(r2, th, cx, cy), (cx, cy), P(ri, th + 15), P(rn, th + 15), (0.0, 0.0)]
        if not inward:
            path = path[::-1]
        t0 = t0s[k]
        o_ch = [f'<g class="ro-ch" data-k="{k}" style="--t0:{t0:.2f}s">']
        for h in range(4):
            (x1, y1), (x2, y2) = path[h], path[h + 1]
            end_heart = inward and h == 3
            o_ch.append(f'<line class="hn-s" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" pathLength="100" style="--h:{h}"/>')
            o_ch.append(f'<circle class="hn-p{" hn-p--c" if end_heart else ""}" cx="{x2}" cy="{y2}" r="{9 if end_heart else 5}" style="--h:{h}"/>')
        o_ch.append('</g>')
        sig.append(''.join(o_ch))
    o.append('<g class="hn-sigs">' + ''.join(sig) + '</g>')
    nodes = [P(R, th) for th in range(0, 360, 30)] + [P(ri, 15 + 30 * k) for k in range(12) if k % 2 == 0] + [P(rn, 15 + 30 * k) for k in range(12) if k % 2 == 0]
    o.append('<g class="hn-nodes">'
             + ''.join(f'<circle class="ro-bd" cx="{x}" cy="{y}" r="2.2"/>' for x, y in beads)
             + ''.join(f'<circle cx="{x}" cy="{y}" r="3.6"/>' for x, y in nodes)
             + '<circle class="ro-core" r="7"/></g>')
    o.append('<g class="ro-hits"><circle class="ro-hit" r="150"/></g>')   # one area: the nearest point to the pointer lights up
    o.append('</svg>')
    return '\n'.join(o)


def arabic_word():
    """The Arabic name as glyph outlines (tools/arabic_path.py made them from Amiri): a gold trace
    that writes itself right to left, under a maroon fill that fades in after it."""
    d = json.load(open(os.path.join(DATA, 'rasid-ar.json'), encoding='utf-8'))
    vb = ' '.join(map(str, d['viewBox']))
    fills = ''.join(f'<path d="{p}"/>' for p in d['paths'])
    traces = ''.join(f'<path pathLength="1" style="--i:{i}" d="{p}"/>' for i, p in enumerate(d['paths']))
    return (f'<span class="nd-ar"><svg class="ar-word" viewBox="{vb}" aria-hidden="true" focusable="false">'
            f'<g class="ar-fill">{fills}</g><g class="ar-trace">{traces}</g></svg>'
            f'<span class="sr-only" lang="ar" dir="rtl">{d["word"]}</span></span>')


def favicon():
    import math
    def sq(r, rot):
        return ' '.join(f'{16 + r * math.cos(math.radians(rot + 90 * k - 90)):.2f},{16 + r * math.sin(math.radians(rot + 90 * k - 90)):.2f}' for k in range(4))
    tips = ''.join(f'<circle cx="{16 + 12.5 * math.cos(math.radians(45 * k - 90)):.2f}" cy="{16 + 12.5 * math.sin(math.radians(45 * k - 90)):.2f}" r="1.7" fill="#951E31"/>' for k in range(8))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#FBFBF9"/>'
            f'<polygon points="{sq(12.5, 0)}" fill="none" stroke="#B9B2A6" stroke-width="1.3"/>'
            f'<polygon points="{sq(12.5, 45)}" fill="none" stroke="#B9B2A6" stroke-width="1.3"/>'
            f'{tips}<circle cx="16" cy="16" r="3" fill="#951E31"/></svg>')


def main():
    tpl = open(os.path.join(ROOT, 'tools', 'index.template.html'), encoding='utf-8').read()
    parts = {}
    parts.update(story())
    parts.update(damage_map())
    parts.update({
        'SCATTER_WIDE': scatter('wide'), 'SCATTER_NARROW': scatter('narrow'),
        'GEO_BARS': geocode_bars(), 'VLM_BARS': vlm_bars(), 'CHAT_BARS': chat_bars(),
        'TRADE_WIDE': tradeoff('wide'), 'TRADE_NARROW': tradeoff('narrow'),
        'ARABIC_WORD': arabic_word(),
        'HERO_NET': rosette('l') + '\n' + rosette('r'),
        'TABLES': open(os.path.join(ROOT, 'tools', 'data', 'tables.html'), encoding='utf-8').read(),
        'BIB': open(os.path.join(ROOT, 'tools', 'data', 'bib.html'), encoding='utf-8').read(),
    })
    for k, v in parts.items():
        tpl = tpl.replace('{{' + k + '}}', v)
    left = re.findall(r'\{\{[A-Z_]+\}\}', tpl)
    assert not left, left
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(tpl)
    open(os.path.join(ROOT, 'assets', 'favicon.svg'), 'w', encoding='utf-8').write(favicon())
    print('index.html bytes', len(tpl.encode()))


if __name__ == '__main__':
    main()
