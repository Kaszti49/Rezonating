"""Adds Hungarian labels, leader lines, dimensions, legend and a title block to the blueprint renders.
Input: docs/img/_raw_<view>.png and docs/img/views.json (from blueprint.py). Output: docs/img/<view>.png.
Run with the system Python (needs Pillow): python -I annotate.py
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'docs', 'img')
F = 'C:/Windows/Fonts/'
def font(n, s):
    return ImageFont.truetype(F + n, s)
BG, LINE, TXT, DIM = (18, 49, 88), (232, 241, 255), (232, 241, 255), (255, 214, 102)
LEG = [('#2a9d8f', 'X: oszlop'), ('#d9a43b', 'Z: kocsi'), ('#e07a5f', 'θ: fej'), ('#8f7fd8', 'Y 1. fokozat'), ('#b79cf2', 'Y 2. fokozat (ujj)'),
       ('#ff4d6d', 'csapok'), ('#f4a261', 'ellensúly'), ('#7fc97f', 'ablak redőny'), ('#9fd8f0', 'mozgatott fiók'), ('#1d4270', 'álló szerkezet')]
TITLES = {
 'A_felulnezet': 'A · Felülnézet (tető és felső keret nélkül) · az ujj a +Y fal egyik fiókjánál',
 'B_oldalnezet': 'B · Oldalnézet a −Y oldal felől (a közeli fal levéve) · fiók az ablakban',
 'C_vegnezet': 'C · Végnézet a +X vég felől (ablak és végkeret levéve)',
 'D_gep_izometria': 'D · A gép mozgó részei (falak, panelek nélkül)',
 'E_fej_fiokkal': 'E · A fej fiókkal',
 'F_fej_fiok_nelkul': 'F · A fej fiók nélkül: Y fokozatok és csapok',
 'G_x_hajtas': 'G · X hajtás, alsó rész',
 'H_ellensuly': 'H · Ellensúly és kötélcsigák (az oszlop teteje)',
}
ORTHO = {'A_felulnezet', 'B_oldalnezet', 'C_vegnezet'}
# Hand fixes after looking at the renders: labels whose target is hidden behind something, dimension lines to move (px).
SKIP = {'A_felulnezet': {'Megfogott fiók', 'Kihúzott fiók'}}
DIM_SHIFT = {'A_felulnezet': {1: (70, 0)}}

def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def place(items, lo, hi, gap):
    """Spread label y positions so they keep 'gap' apart, inside lo..hi, staying near their anchors."""
    items.sort(key=lambda d: d['y'])
    for i, d in enumerate(items):
        d['ty'] = max(d['y'], lo if i == 0 else items[i - 1]['ty'] + gap)
    over = items[-1]['ty'] - hi if items else 0
    if over > 0:
        for d in reversed(items):
            d['ty'] -= over
            nxt = d['ty']
            over = max(0, lo - nxt) if d is items[0] else over
        for i in range(1, len(items)):
            items[i]['ty'] = max(items[i]['ty'], items[i - 1]['ty'] + gap)

def draw_view(name, v):
    raw = Image.open(os.path.join(IMG, '_raw_' + name + '.png')).convert('RGB')
    W, H = raw.size
    s = W / 2000 if W >= H else H / 2000
    s = max(s, 0.6)
    fl, ft, fs_ = font('arial.ttf', int(26 * s)), font('arialbd.ttf', int(30 * s)), font('arial.ttf', int(20 * s))
    ML = MR = int(400 * s); MT = int(80 * s); MB = int(150 * s)
    cv = Image.new('RGB', (W + ML + MR, H + MT + MB), BG)
    cv.paste(raw, (ML, MT))
    d = ImageDraw.Draw(cv)
    # frame
    d.rectangle([8, 8, cv.width - 9, cv.height - 9], outline=LINE, width=max(2, int(2 * s)))
    d.text((int(24 * s), int(22 * s)), TITLES.get(name, name), font=ft, fill=TXT)
    # labels
    labs = [l for l in v['labels'] if l['text'] not in SKIP.get(name, ())]
    left = [dict(t=l['text'], x=l['at'][0] + ML, y=l['at'][1] + MT) for l in labs if l['at'][0] < W / 2]
    right = [dict(t=l['text'], x=l['at'][0] + ML, y=l['at'][1] + MT) for l in labs if l['at'][0] >= W / 2]
    gap = int(44 * s)
    for side, items in (('L', left), ('R', right)):
        if not items: continue
        place(items, MT + int(20 * s), MT + H - int(20 * s), gap)
        for it in items:
            tw = d.textlength(it['t'], font=fl)
            if side == 'L':
                tx = ML - int(24 * s) - tw; ex = ML - int(14 * s)
            else:
                tx = ML + W + int(24 * s); ex = ML + W + int(14 * s)
            ty = it['ty']
            d.line([(it['x'], it['y']), (ex, ty), (tx + (tw if side == 'L' else 0) + (6 if side == 'L' else -6), ty)], fill=DIM, width=max(2, int(2 * s)))
            r = int(6 * s)
            d.ellipse([it['x'] - r, it['y'] - r, it['x'] + r, it['y'] + r], fill=DIM)
            d.text((tx, ty - int(15 * s)), it['t'], font=fl, fill=TXT)
    # dimensions (orthographic views only)
    for i, dm in enumerate(v.get('dims', [])):
        sx, sy = [k * W / 2000 for k in DIM_SHIFT.get(name, {}).get(i, (0, 0))]
        ax, ay = dm['a'][0] + ML + sx, dm['a'][1] + MT + sy
        bx, by = dm['b'][0] + ML + sx, dm['b'][1] + MT + sy
        d.line([(ax, ay), (bx, by)], fill=DIM, width=max(2, int(2 * s)))
        hor = abs(bx - ax) > abs(by - ay)
        t = int(12 * s)
        for (x, y) in ((ax, ay), (bx, by)):
            d.line([(x, y - t), (x, y + t)] if hor else [(x - t, y), (x + t, y)], fill=DIM, width=max(2, int(2 * s)))
        txt = dm['text'] + ' mm'
        tw = d.textlength(txt, font=fl)
        mx, my = (ax + bx) / 2, (ay + by) / 2
        if hor:
            d.rectangle([mx - tw / 2 - 6, my - int(30 * s), mx + tw / 2 + 6, my - 4], fill=BG)
            d.text((mx - tw / 2, my - int(30 * s)), txt, font=fl, fill=DIM)
        else:
            img = Image.new('RGBA', (int(tw) + 12, int(34 * s)), BG + (255,))
            ImageDraw.Draw(img).text((6, 0), txt, font=fl, fill=DIM)
            img = img.rotate(90, expand=True)
            cv.paste(img, (int(mx - img.width - 4), int(my - img.height / 2)))
    # legend
    lx, ly = int(24 * s), MT + H + int(30 * s)
    sq = int(26 * s)
    for h, t in LEG:
        tw = d.textlength(t, font=fs_)
        if lx + sq + 10 + tw > cv.width - int(560 * s):
            lx = int(24 * s); ly += int(40 * s)
        d.rectangle([lx, ly, lx + sq, ly + sq], fill=hexc(h), outline=LINE)
        d.text((lx + sq + 8, ly + 2), t, font=fs_, fill=TXT)
        lx += sq + 8 + int(tw) + int(28 * s)
    # title block
    tb = [cv.width - int(540 * s), MT + H + int(20 * s), cv.width - int(20 * s), cv.height - int(20 * s)]
    d.rectangle(tb, outline=LINE, width=max(2, int(2 * s)))
    lines = ['Stacker v2 · automata alkatrésztár', 'Ortografikus nézet, méretarányos' if name in ORTHO else 'Axonometrikus nézet, nem méretezett',
             'Blender modell, %d. képkocka · 2026-12-08' % v.get('frame', 0)]
    for i, t in enumerate(lines):
        d.text((tb[0] + int(14 * s), tb[1] + int(10 * s) + i * int(34 * s)), t, font=fs_ if i else fl, fill=TXT)
    cv.save(os.path.join(IMG, name + '.png'), optimize=True)
    return cv.size

if __name__ == '__main__':
    V = json.load(open(os.path.join(IMG, 'views.json'), encoding='utf-8'))
    for n, v in V.items():
        if os.path.exists(os.path.join(IMG, '_raw_' + n + '.png')):
            print('ANN', n, draw_view(n, v))
