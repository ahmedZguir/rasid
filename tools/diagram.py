#!/usr/bin/env python3
"""Turn the "System Overview" slide (RASID Combined Pitch deck) into the page's scroll story.

Inputs (not served): tools/src/rasid-diagram.html, the slide's HTML, and tools/src/blobs/<id>.png, its icons.
Outputs:
  tools/data/diagram-scene.html   the slide's drawing, with data-b="<build step>" on each element
  tools/data/diagram-camera.json  for each chapter, the box the camera frames (slide pixels)
  assets/diagram/<id>.webp        the icons
  assets/img/diagram-full-*.webp  the whole diagram, for the no-JS view and the lightbox
Needs Pillow and Playwright (with a Chrome binary). Run: python3 tools/diagram.py
"""
import json, os, re, asyncio, http.server, threading, functools
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', 'src')
DATA = os.path.join(ROOT, 'tools', 'data')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')

# chapter: (last build step shown, tagline, sentence). Wording follows the deck's speaker notes.
CHAPTERS = [
    (2,  'it starts on the ground',
         'People in the affected area report through six channels: web, iOS, Android, WhatsApp, SMS or a phone call. Every channel makes the same report.'),
    (6,  'a photo, read',
         'Each report can carry a photo, a voice note and text. Photos go to DisasterVLM, which writes a detailed caption and suggests a damage class.'),
    (9,  'a voice, any language',
         'Voice notes become text. Text is detected and translated, then split into what happened and where.'),
    (10, 'a place on the map',
         'LLMs pull out the region and place names, an OpenStreetMap gazetteer finds candidates, and an LLM picks the best one.'),
    (14, 'one enriched report',
         'Caption, damage class, description and coordinates join into one report, embedded for search.'),
    (17, 'stored beside the map',
         'Reports go to a database and a vector store, next to layers of population, asset value and buildings.'),
    (22, 'coordinators ask',
         'Emergency personnel work from the dashboard. Their questions flow into situational analysis.'),
    (28, 'the right reports',
         'A plain-language query and filters for place, damage and time meet in one funnel that returns the relevant reports.'),
    (36, 'making sense of them',
         'Hotspots, blindspots, loss and displacement, area priority, a chatbot grounded in the reports, and summaries by theme.'),
    (37, 'back to the responders',
         'Results return as the dashboard, the chatbot, and insights to export as PDF or CSV.'),
]


def scene_html():
    s = open(os.path.join(SRC, 'rasid-diagram.html'), encoding='utf-8').read()
    s = re.sub(r'<aside\b.*?</aside>', '', s, flags=re.S)
    # drop the slide header (first div: kicker + title)
    s = re.sub(r'^(<section[^>]*>)\s*<div style="display:flex; flex-direction:column; gap:12px">.*?</div>', r'\1', s, count=1, flags=re.S)
    s = re.sub(r'^<section[^>]*>', '', s.strip())
    s = re.sub(r'</section>\s*$', '', s)
    s = re.sub(r'data-build-in="[a-z]+ (\d+)(?: auto)?"', r'data-b="\1"', s)
    s = re.sub(r'src="/_blob/([0-9a-f]+)"', r'src="assets/diagram/\1.webp"', s)
    s = re.sub(r'\s(id)="([^"]+)"', r' data-k="\2"', s)  # keep page ids unique
    s = s.replace('<img ', '<img decoding="async" ')
    return s.strip()


def icons():
    out = os.path.join(ROOT, 'assets', 'diagram')
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(os.path.join(SRC, 'blobs')):
        im = Image.open(os.path.join(SRC, 'blobs', f)).convert('RGBA')
        im.save(os.path.join(out, f.replace('.png', '.webp')), 'WEBP', quality=88, method=6)


def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    h = type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}); h = functools.partial(h, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def measure(scene):
    from playwright.async_api import async_playwright
    page_html = ('<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#fff}'
                 '.dg-slide{position:relative;width:1920px;height:1080px;overflow:hidden;font-family:Arial,sans-serif}'
                 '.dg-slide p{margin:0}</style></head><body><div class="dg-slide">' + scene + '</div></body></html>')
    tmp = os.path.join(ROOT, '_measure.html')
    open(tmp, 'w', encoding='utf-8').write(page_html)
    srv = serve()
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
            pg = await b.new_page(viewport={'width': 1920, 'height': 1080}, device_scale_factor=2)
            await pg.goto(f'http://127.0.0.1:{srv.server_port}/_measure.html', wait_until='networkidle')
            await pg.wait_for_timeout(300)
            rects = await pg.evaluate('''() => [...document.querySelectorAll('.dg-slide > *')].map(e => {
                const r = e.getBoundingClientRect();
                return {b: +(e.dataset.b || 0), k: e.dataset.k || '', x: r.left, y: r.top, w: r.width, h: r.height};
            })''')
            card = next(r for r in rects if r['k'] == 'diagram-card')
            # the emergency-personnel icon sits above the card; include everything
            allx0 = min(r['x'] for r in rects); ally0 = min(r['y'] for r in rects)
            allx1 = max(r['x'] + r['w'] for r in rects); ally1 = max(r['y'] + r['h'] for r in rects)
            full = [allx0 - 6, ally0 - 6, allx1 - allx0 + 12, ally1 - ally0 + 12]
            await pg.screenshot(path=os.path.join(ROOT, 'tools', '_full.png'),
                                clip={'x': full[0], 'y': full[1], 'width': full[2], 'height': full[3]})
            await b.close()
    finally:
        srv.shutdown()
        os.remove(tmp)
    cams = []
    prev = 0
    for last, tag, text in CHAPTERS:
        rs = [r for r in rects if prev < r['b'] <= last and r['w'] > 0]
        x0 = min(r['x'] for r in rs); y0 = min(r['y'] for r in rs)
        x1 = max(r['x'] + r['w'] for r in rs); y1 = max(r['y'] + r['h'] for r in rs)
        cams.append({'last': last, 'tag': tag, 'text': text, 'box': [round(x0), round(y0), round(x1 - x0), round(y1 - y0)]})
        prev = last
    im = Image.open(os.path.join(ROOT, 'tools', '_full.png')).convert('RGB')
    for w in (1600, 3200):
        c = im if w >= im.width else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        c.save(os.path.join(ROOT, 'assets', 'img', f'diagram-full-{w}.webp'), 'WEBP', quality=86, method=6)
    os.remove(os.path.join(ROOT, 'tools', '_full.png'))
    return {'full': [round(v) for v in full], 'card': [round(card['x']), round(card['y']), round(card['w']), round(card['h'])],
            'img': [im.width, im.height], 'chapters': cams}


def main():
    icons()
    scene = scene_html()
    open(os.path.join(DATA, 'diagram-scene.html'), 'w', encoding='utf-8').write(scene)
    cam = asyncio.run(measure(scene))
    json.dump(cam, open(os.path.join(DATA, 'diagram-camera.json'), 'w'), indent=1)
    print('chapters', len(cam['chapters']), 'full', cam['full'], 'img', cam['img'])
    for c in cam['chapters']:
        print(c['last'], c['tag'], c['box'])


if __name__ == '__main__':
    main()
