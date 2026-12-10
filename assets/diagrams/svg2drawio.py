#!/usr/bin/env python3
"""Convert the figure SVGs of the site pages into editable draw.io files, one page per figure.

Run from this folder: python3 svg2drawio.py [--site-colors]
(writes assets/drawio/scenario1.drawio from index.html and assets/drawio/scenario2.drawio from scenario2.html).

Each page is opened in headless Chrome through drawio_extract.html, which records every SVG element with its
computed colors. Boxes keep their text as labels and arrows are attached to the boxes, so the result stays editable
in draw.io and after importing into Lucidchart (File > Import > draw.io). Box outlines are colored by where a part
runs and arrows by flow, in two sets that share no hue, and each page gets a color key. --site-colors keeps the
site's own navy palette and adds no key. Needs Chrome; set CHROME if it is not in the default place.
"""
import html
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape as _esc

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1]
OUT = SITE / 'assets' / 'drawio'
PAGES = {'index.html': 'scenario1.drawio', 'scenario2.html': 'scenario2.drawio'}
CHROME = os.environ.get('CHROME', 'C:/Program Files/Google/Chrome/Application/chrome.exe')
FONT = 'Helvetica'


# ------------------------------------------------------------------ extraction

class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = path.split('?', 1)[0].split('#', 1)[0]
        if path.startswith('/site/'):
            return str(SITE / path[len('/site/'):])
        return str(HERE / path.lstrip('/'))

    def log_message(self, *a):
        pass


# ------------------------------------------------------------------ default palette
# Box outlines say where a part runs; arrows say which flow they belong to. The two sets share no hue, so an
# arrow never takes the color of the boxes it connects (the site reuses the lane color for the flow).
ZONE = {  # site token: (outline, lane fill, header fill, key label)
    'blue':    ('#1D64B0', '#EFF4FB', '#DAE6F4', 'Clinical · VLAN 10, 15, 20'),
    'violet':  ('#5B3FA0', '#F3F0FA', '#E2DBF2', 'AI inference · VLAN 30'),
    'pink':    ('#A8572A', '#FBF3EC', '#F2E0D1', 'AI research · VLAN 40, 45'),
    'emerald': ('#3F8C2E', '#F1F8EE', '#DCEDD5', 'Data · VLAN 50, 80'),
    'cyan':    ('#0E7C8C', '#ECF6F8', '#CFE8EC', 'Cloud'),
    'slate':   ('#4A5568', '#F5F6F8', '#E2E6EB', 'Infrastructure and existing systems'),
}
FLOW = {'crit': '#C0392B', 'tri': '#A62C77', 'res': '#B8900A', 'ops': '#2D3748', 'int': '#6B7280'}


def clear_css():
    z = ZONE
    v = ''.join(f'--{k}:{c};--{k}-s:{s};--{k}-h:{h};' for k, (c, s, h, _) in z.items())
    sl = z['slate']
    v += f'--amber:{sl[0]};--amber-s:{sl[1]};--amber-h:{sl[2]};'  # backup gateway and firewall are infrastructure
    f = FLOW
    return (f':root[data-theme="light"]{{{v}--rose:{f["crit"]};--muted:{f["int"]};--navy:#1F2A44;--card:#FFFFFF;}}'
            '.flowsvg .bxc,.flowsvg .bxa,.flowsvg .bxr,.flowsvg .bxk,.flowsvg .cyl,.flowsvg .cylk{fill:#FFFFFF}'
            f'.a.ai,.c.tri,.a.loop,.flowsvg .lv{{stroke:{f["tri"]}}}.sb-tri circle{{fill:{f["tri"]}}}'
            f'.cl-tri,.flowsvg .tsv{{fill:{f["tri"]}}}'
            f'.c.ai,.flowsvg .lr{{stroke:{f["res"]}}}.sb-ai circle{{fill:{f["res"]}}}.cl-ai,.flowsvg .tsr{{fill:{f["res"]}}}'
            f'.a.bak,.c.bak,.a.rest,.a.life{{stroke:{f["ops"]}}}'
            f'.sb-bak circle,.sb-rest circle{{fill:{f["ops"]}}}.cl-bak,.lbc{{fill:{f["ops"]}}}'
            f'.a.flow,.flowsvg .ln,.c.slate{{stroke:{f["int"]}}}.cl-slate{{fill:{f["int"]}}}'
            f'#worklist .c.clin{{stroke:{f["ops"]};stroke-width:2.4}}'
            '#readflow .bx.s-amber{stroke:#B7791F;fill:#FFF8E6}')


# per figure: which arrow colors its key explains (figures with their own arrow legend list none)
ARROW_KEY = {
    'flowsvg': [('tri', '', 'AI results: REST and event stream'), ('int', '', 'DICOMweb and sign-in')],
    'readflow': [('crit', '', "Radiologist's steps"), ('tri', '', 'Steps of the ICH Triage module'),
                 ('int', '', 'Loaded from the PACS')],
    'worklist': [('ops', '', 'Moved up by the AI flag'), ('int', '', 'Keeps its relative order')],
    'flowsvg wide': [('tri', '', 'Automatic for every study (1–3)'),
                     ('res', '', 'Research: labelling, review, training (4, 6)'),
                     ('crit', '6 4', 'Only when a radiologist fixes a mask (5)'), ('int', '', 'Clinical DICOM traffic')],
}
BOX_KEY = {'worklist': [('#1D64B0', 'Study without an AI flag'), ('#C0392B', 'AI: suspected bleed')]}
BOX_KEY_TITLE = {'worklist': 'Box outline: AI status'}
CLASS_ZONE = {'bxc': 'blue', 'bxa': 'violet', 'grpv': 'violet', 'bxr': 'pink', 'cyl': 'pink', 'grpr': 'pink',
              'bxk': 'slate', 'cylk': 'slate', 'wk': 'blue'}


def zones_in(fig):
    found = []
    for it in fig['items']:
        for c in it.get('cls', '').split():
            z = c[2:] if c.startswith(('s-', 'h-')) else CLASS_ZONE.get(c)
            z = 'slate' if z == 'amber' else z
            if z in ZONE and z not in found and it['tag'] in ('rect', 'path', 'ellipse'):
                found.append(z)
    return [z for z in ZONE if z in found]


def extract(page, palette):
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_port}/drawio_extract.html?page=/site/{page}'
    if palette == 'clear':
        url += f'&css={quote(clear_css())}'
    with tempfile.TemporaryDirectory() as prof:
        out = subprocess.run([CHROME, '--headless=new', '--disable-gpu', f'--user-data-dir={prof}',
                              '--virtual-time-budget=15000', '--dump-dom', url],
                             capture_output=True, text=True, encoding='utf-8', timeout=120).stdout
    srv.shutdown()
    m = re.search(r'<pre id="out">(.*?)</pre>', out, re.S)
    if not m or not m.group(1).strip():
        sys.exit('extract failed: no JSON in the dumped page')
    return json.loads(html.unescape(m.group(1)))


# ------------------------------------------------------------------ helpers

def esc(s):
    return _esc(s, {'"': '&quot;'})


def color(c, alpha=1.0):
    """Computed CSS color to opaque hex, blended on white; None for none/transparent."""
    if not c or c == 'none':
        return None
    m = re.match(r'rgba?\(([^)]+)\)', c)
    if not m:
        return None
    parts = [float(v) for v in re.split(r'[ ,/]+', m.group(1).strip()) if v]
    r, g, b = parts[:3]
    a = (parts[3] if len(parts) > 3 else 1.0) * alpha
    if a <= 0.01:
        return None
    r, g, b = (v * a + 255 * (1 - a) for v in (r, g, b))
    return '#%02X%02X%02X' % (round(r), round(g), round(b))


def dash(d):
    if not d or d == 'none':
        return ''
    vals = [float(v.replace('px', '')) for v in re.split(r'[ ,]+', d.strip()) if v]
    if not vals or all(v == 0 for v in vals):
        return ''
    return 'dashed=1;dashPattern=' + ' '.join(f'{v:g}' for v in vals) + ';fixDash=1;'


def path_points(d):
    """Absolute M/L/H/V path to a list of polylines; returns (polylines, closed, has_curves)."""
    toks = re.findall(r'[MLHVQCAZmlhvqcaz]|-?\d*\.?\d+(?:e-?\d+)?', d)
    polys, cur, cmd, i, closed = [], [], None, 0, False
    curves = any(t in 'QCAqca' for t in toks if t.isalpha())
    x = y = 0.0

    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t; i += 1
            if cmd in 'Zz':
                closed = True
                if cur:
                    polys.append(cur); cur = []
                continue
        rel = cmd.islower()
        c = cmd.upper()
        if c == 'M':
            if cur:
                polys.append(cur)
            x, y = num() + (x if rel else 0), num() + (y if rel else 0); cur = [(x, y)]; cmd = 'l' if rel else 'L'
        elif c == 'L':
            x, y = num() + (x if rel else 0), num() + (y if rel else 0); cur.append((x, y))
        elif c == 'H':
            x = num() + (x if rel else 0); cur.append((x, y))
        elif c == 'V':
            y = num() + (y if rel else 0); cur.append((x, y))
        elif c == 'Q':
            for _ in range(2):
                px, py = num(), num()
            x, y = px + (x if rel else 0), py + (y if rel else 0); cur.append((x, y))
        elif c == 'C':
            for _ in range(3):
                px, py = num(), num()
            x, y = px + (x if rel else 0), py + (y if rel else 0); cur.append((x, y))
        elif c == 'A':
            for _ in range(5):
                num()
            x, y = num() + (x if rel else 0), num() + (y if rel else 0); cur.append((x, y))
        else:
            i += 1
    if cur:
        polys.append(cur)
    return polys, closed, curves


def inside(b, outer, tol=3):
    return (b[0] >= outer[0] - tol and b[1] >= outer[1] - tol and b[0] + b[2] <= outer[0] + outer[2] + tol
            and b[1] + b[3] <= outer[1] + outer[3] + tol)


def area(b):
    return b[2] * b[3]


# ------------------------------------------------------------------ conversion

class Fig:
    def __init__(self, fig, idx):
        self.fig, self.pre, self.cells, self.n = fig, f'p{idx}-', [], 0
        self.bb = [math.inf, math.inf, -math.inf, -math.inf]

    def nid(self):
        self.n += 1
        return f'{self.pre}c{self.n}'

    def grow(self, x0, y0, x1, y1):
        self.bb = [min(self.bb[0], x0), min(self.bb[1], y0), max(self.bb[2], x1), max(self.bb[3], y1)]

    def vertex(self, value, style, b):
        self.grow(b[0], b[1], b[0] + b[2], b[1] + b[3])
        id = self.nid()
        self.cells.append(f'<mxCell id="{id}" value="{esc(value)}" style="{style}" vertex="1" parent="{self.pre}1">'
                          f'<mxGeometry x="{b[0]:.1f}" y="{b[1]:.1f}" width="{b[2]:.1f}" height="{b[3]:.1f}" '
                          f'as="geometry"/></mxCell>')
        return id

    def edge(self, pts, style, src=None, tgt=None):
        self.grow(min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts))
        id = self.nid()
        st = (f' source="{src}"' if src else '') + (f' target="{tgt}"' if tgt else '')
        mid = ''.join(f'<mxPoint x="{x:.1f}" y="{y:.1f}"/>' for x, y in pts[1:-1])
        self.cells.append(f'<mxCell id="{id}" value="" style="{style}" edge="1" parent="{self.pre}1"{st}>'
                          f'<mxGeometry relative="1" as="geometry">'
                          f'<mxPoint x="{pts[0][0]:.1f}" y="{pts[0][1]:.1f}" as="sourcePoint"/>'
                          f'<mxPoint x="{pts[-1][0]:.1f}" y="{pts[-1][1]:.1f}" as="targetPoint"/>'
                          + (f'<Array as="points">{mid}</Array>' if mid else '') + '</mxGeometry></mxCell>')

    def convert(self):
        items = self.fig['items']
        # 1. shapes: rects, circles, ellipses, cylinders, diamonds, actors (one entry each, in document order)
        shapes, skip = [], set()
        stack = []
        for k, it in enumerate(items):
            if it['tag'] == 'g':
                if it.get('open'):
                    stack.append((k, it))
                else:
                    stack.pop()
                continue
            in_act = any('act' in g['cls'].split() for _, g in stack)
            if in_act:
                skip.add(k)
                continue
            t, b = it['tag'], it.get('bbox')
            if not b:
                continue
            if t == 'rect' and 'bg' not in it['cls'].split():
                shapes.append({'k': k, 'kind': 'rect', 'b': b, 'it': it})
            elif t in ('circle', 'ellipse') and 'cyt' not in it['cls'].split():
                shapes.append({'k': k, 'kind': 'ellipse', 'b': b, 'it': it})
            elif t == 'path':
                polys, closed, curves = path_points(it['d'])
                if 'A' in it['d'] and closed:
                    shapes.append({'k': k, 'kind': 'cyl', 'b': b, 'it': it})
                elif closed and not curves and len(polys) == 1 and len(set(polys[0])) == 4 and self.is_diamond(polys[0]):
                    shapes.append({'k': k, 'kind': 'diamond', 'b': b, 'it': it})
        # a cylinder's top ellipse is drawn by the cylinder shape itself
        # and its box must include that ellipse, which the path's own bbox leaves out
        tops = set()
        for s in shapes:
            if s['kind'] != 'cyl':
                continue
            b = s['b']
            for k, it in enumerate(items):
                e = it.get('bbox')
                if it['tag'] == 'ellipse' and e and abs(e[0] - b[0]) < 3 and abs(e[2] - b[2]) < 3 \
                        and abs(e[1] + e[3] / 2 - b[1]) < 3:
                    top = min(b[1], e[1])
                    s['b'] = [b[0], top, b[2], b[1] + b[3] - top]
                    s['ry'] = e[3] / 2
                    tops.add(k)
        shapes = [s for s in shapes if s['k'] not in tops]
        skip |= tops
        # actor groups
        for k, it in enumerate(items):
            if it['tag'] == 'g' and it.get('open') and 'act' in it['cls'].split() and it.get('bbox'):
                kids = []
                depth, j = 0, k + 1
                while j < len(items) and not (items[j]['tag'] == 'g' and items[j].get('close') and depth == 0):
                    if items[j]['tag'] == 'g':
                        depth += 1 if items[j].get('open') else -1
                    else:
                        kids.append(items[j])
                    j += 1
                shapes.append({'k': k, 'kind': 'actor', 'b': it['bbox'], 'it': it, 'kids': kids})
        # containers hold other shapes; texts never merge into them
        for s in shapes:
            s['container'] = any(o is not s and area(o['b']) < area(s['b']) and inside(o['b'], s['b'], 0.5)
                                 for o in shapes)
        # 2. merge each text into the smallest non-container shape that holds it
        labels = {}
        for k, it in enumerate(items):
            if it['tag'] != 'text' or not it.get('bbox') or k in skip:
                continue
            cands = [s for s in shapes if not s['container'] and s['kind'] != 'actor' and inside(it['bbox'], s['b'])]
            if cands:
                s = min(cands, key=lambda s: area(s['b']))
                labels.setdefault(id(s), []).append(it)
                skip.add(k)
        # 3. emit in document order
        byk = {s['k']: s for s in shapes}
        ids = {}
        for k, it in enumerate(items):
            if k in skip:
                continue
            if k in byk:
                s = byk[k]
                ids[id(s)] = self.emit_shape(s, labels.get(id(s), []))
            elif it['tag'] == 'text':
                self.emit_text(it)
            elif it['tag'] in ('path', 'line', 'polyline'):
                self.emit_line(it, shapes, ids)
        self.ids = ids

    @staticmethod
    def is_diamond(p):
        xs, ys = sorted(set(x for x, _ in p)), sorted(set(y for _, y in p))
        return len(xs) == 3 and len(ys) == 3

    def label(self, texts, b, top=False):
        """HTML label and alignment style for texts that sit inside box b."""
        texts = sorted(texts, key=lambda t: (round(t['bbox'][1] / 3), t['bbox'][0]))
        lines = []
        for t in texts:
            if lines and abs(lines[-1][0]['bbox'][1] - t['bbox'][1]) < 3:
                lines[-1].append(t)
            else:
                lines.append([t])
        parts = []
        for ln in lines:
            segs = []
            for t in ln:
                s = t['text']
                if t.get('tt') == 'uppercase':
                    s = s.upper()
                c = color(t['fill'], t['fo'] * t['op']) or '#000000'
                w = 'bold' if (t['fw'].isdigit() and int(t['fw']) >= 600) or t['fw'] == 'bold' else 'normal'
                it_ = 'font-style:italic;' if t['fst'] == 'italic' else ''
                segs.append(f'<span style="font-size:{t["fs"]:g}px;color:{c};font-weight:{w};{it_}">'
                            f'{html.escape(s, quote=False)}</span>')
            parts.append(' '.join(segs))
        value = '<br>'.join(parts)
        x0 = min(t['bbox'][0] for t in texts)
        x1 = max(t['bbox'][0] + t['bbox'][2] for t in texts)
        y0 = min(t['bbox'][1] for t in texts)
        y1 = max(t['bbox'][1] + t['bbox'][3] for t in texts)
        anchor = texts[0]['anchor']
        st = 'spacing=0;'
        if anchor == 'start':
            st += f'align=left;spacingLeft={max(0, x0 - b[0]):.0f};'
        elif anchor == 'end':
            st += f'align=right;spacingRight={max(0, b[0] + b[2] - x1):.0f};'
        else:
            off = (x0 + x1) / 2 - (b[0] + b[2] / 2)
            st += 'align=center;' + (f'spacingLeft={2 * off:.0f};' if off > 3 else
                                     f'spacingRight={-2 * off:.0f};' if off < -3 else '')
        cy = (y0 + y1) / 2 - (b[1] + b[3] / 2)
        st += ('verticalAlign=middle;' if abs(cy) <= 4 and not top
               else f'verticalAlign=top;spacingTop={max(0, y0 - b[1] - 2):.0f};')
        fs = texts[0]['fs']
        return value, st + f'fontSize={fs:g};'

    def paint(self, it):
        f = color(it['fill'], it['fo'] * it['op'])
        s = color(it['stroke'], it['so'] * it['op'])
        sw = it['sw'] if s else 0
        return (f'fillColor={f or "none"};strokeColor={s or "none"};strokeWidth={sw:g};' + dash(it['dash']))

    def emit_shape(self, s, texts):
        it, b = s['it'], list(s['b'])
        base = f'html=1;whiteSpace=wrap;fontFamily={FONT};fontColor=#0F172A;'
        value, lst = self.label(texts, b, top=s['kind'] == 'cyl') if texts else ('', '')
        if s['kind'] == 'rect':
            rx = it.get('rx') or (it.get('rxc') or '0').replace('px', '')
            try:
                rx = float(rx)
            except ValueError:
                rx = 0.0
            shape = f'rounded=1;absoluteArcSize=1;arcSize={2 * rx:g};' if rx > 0 else 'rounded=0;'
        elif s['kind'] == 'ellipse':
            shape = 'ellipse;'
        elif s['kind'] == 'cyl':
            shape = f'shape=cylinder3;boundedLbl=0;backgroundOutline=1;size={s.get("ry", 10):g};'
        elif s['kind'] == 'diamond':
            shape = 'rhombus;'
        else:  # actor: head and body as two shapes
            head = next((c for c in s['kids'] if c['tag'] == 'circle'), None)
            body = next((c for c in s['kids'] if c['tag'] == 'path'), None)
            if head:
                self.vertex('', f'ellipse;html=1;{self.paint(head)}', head['bbox'])
            if body:
                return self.vertex('', f'shape=delay;direction=north;html=1;{self.paint(body)}', body['bbox'])
            return None
        return self.vertex(value, shape + base + self.paint(it) + lst, b)

    def emit_text(self, t):
        b = t['bbox']
        s = t['text'].upper() if t.get('tt') == 'uppercase' else t['text']
        c = color(t['fill'], t['fo'] * t['op']) or '#000000'
        bold = (t['fw'].isdigit() and int(t['fw']) >= 600) or t['fw'] == 'bold'
        fst = (1 if bold else 0) + (2 if t['fst'] == 'italic' else 0)
        align = {'start': 'left', 'end': 'right'}.get(t['anchor'], 'center')
        pad = 4
        box = (b[0] - pad, b[1] - 1, b[2] + 2 * pad, b[3] + 2)
        self.vertex(html.escape(s, quote=False), f'text;html=1;whiteSpace=nowrap;align={align};verticalAlign=middle;'
                    f'spacing=0;spacingLeft={pad};spacingRight={pad};fontFamily={FONT};fontSize={t["fs"]:g};'
                    f'fontColor={c};fontStyle={fst};labelBackgroundColor=none;', box)

    def attach(self, pt, shapes, ids):
        best = None
        for s in shapes:
            if id(s) not in ids or ids[id(s)] is None or s['kind'] == 'actor':
                continue
            b = s['b']
            if area(b) > 150000 or (s['kind'] == 'ellipse' and b[2] < 30):
                continue
            if 'tagbg' in s['it']['cls'].split() or 'pill' in s['it']['cls'].split():
                continue
            t = 8
            if b[0] - t <= pt[0] <= b[0] + b[2] + t and b[1] - t <= pt[1] <= b[1] + b[3] + t:
                key = (s['container'], area(b))
                if best is None or key < best[0]:
                    best = (key, s)
        if not best:
            return None, ''
        s = best[1]
        b = s['b']
        rx = min(1, max(0, (pt[0] - b[0]) / b[2]))
        ry = min(1, max(0, (pt[1] - b[1]) / b[3]))
        return ids[id(s)], (rx, ry)

    def emit_line(self, it, shapes, ids):
        if it['tag'] == 'line':
            polys = [[(float(it['x1']), float(it['y1'])), (float(it['x2']), float(it['y2']))]]
            closed = False
        elif it['tag'] == 'polyline':
            v = [float(n) for n in re.split(r'[ ,]+', it['points'].strip())]
            polys, closed = [list(zip(v[::2], v[1::2]))], False
        else:
            polys, closed, curves = path_points(it['d'])
            if curves:
                return
        stroke = color(it['stroke'], it['so'] * it['op'])
        if not stroke:
            return
        for k, pts in enumerate(polys):
            if closed:
                pts = pts + [pts[0]]
            if len(pts) < 2:
                continue
            style = (f'edgeStyle=none;rounded=0;html=1;strokeColor={stroke};strokeWidth={it["sw"]:g};'
                     + dash(it['dash']))
            end = 'url' in (it.get('me') or '') and k == len(polys) - 1
            start = 'url' in (it.get('ms') or '') and k == 0
            style += ('endArrow=open;endFill=0;endSize=8;' if end else 'endArrow=none;')
            style += ('startArrow=open;startFill=0;startSize=8;' if start else 'startArrow=none;')
            src = tgt = None
            if not closed:
                src, sr = self.attach(pts[0], shapes, ids)
                tgt, tr = self.attach(pts[-1], shapes, ids)
                if src == tgt:
                    src = tgt = None
                if src:
                    style += f'exitX={sr[0]:.4f};exitY={sr[1]:.4f};exitDx=0;exitDy=0;exitPerimeter=0;'
                if tgt:
                    style += f'entryX={tr[0]:.4f};entryY={tr[1]:.4f};entryDx=0;entryDy=0;entryPerimeter=0;'
            self.edge(pts, style, src, tgt)

    def add_key(self):
        """Color key under the drawing: box outline colors, then arrow colors where the figure has no legend."""
        fid = self.fig['id']
        boxes = BOX_KEY.get(fid) or [(ZONE[z][0], ZONE[z][3]) for z in zones_in(self.fig)]
        arrows = ARROW_KEY.get(fid, [])
        if not boxes and not arrows:
            return
        x0, y0 = self.bb[0], self.bb[3] + 28
        text = lambda x, y, s, fs=13, bold=False, col='#1F2937': self.vertex(
            html.escape(s, quote=False), f'text;html=1;whiteSpace=nowrap;align=left;verticalAlign=middle;spacing=0;'
            f'fontFamily={FONT};fontSize={fs};fontColor={col};fontStyle={1 if bold else 0};',
            (x, y - 10, len(s) * fs * 0.58 + 8, 20))
        box_title = BOX_KEY_TITLE.get(fid, 'Box outline: where it runs')
        rows = [r for r in ((box_title, boxes), ('Arrow: which flow', arrows)) if r[1]]
        head_w = 210
        right = x0 + max(self.bb[2] - self.bb[0], 900)
        cells_before = len(self.cells)
        frame = self.nid()  # placeholder, replaced once the width is known
        self.cells.append(None)
        width = 0
        y = y0 + 52
        text(x0 + 18, y0 + 22, 'Color key', 15, True)
        for title, items in rows:
            text(x0 + 18, y, title, 13, True, '#4A5568')
            x = x0 + 18 + head_w
            for it in items:
                item_w = 46 + len(it[-1]) * 13 * 0.58 + 28
                if x + item_w > right and x > x0 + 18 + head_w:
                    width = max(width, x - x0)
                    x, y = x0 + 18 + head_w, y + 30
                if title.startswith('Box'):
                    col, lab = it
                    self.vertex('', f'rounded=1;absoluteArcSize=1;arcSize=10;html=1;fillColor=#FFFFFF;strokeColor={col};'
                                f'strokeWidth=1.8;', (x, y - 10, 34, 20))
                else:
                    k, d, lab = it
                    st = (f'edgeStyle=none;html=1;strokeColor={FLOW[k]};strokeWidth={2.4 if k == "ops" else 1.8};'
                          f'endArrow=open;endFill=0;endSize=8;startArrow=none;' + (dash(d) if d else ''))
                    self.edge([(x, y), (x + 40, y)], st)
                text(x + 46, y, lab)
                x += item_w
            width = max(width, x - x0)
            y += 34
        h = y - y0 - 6
        self.cells[cells_before] = (
            f'<mxCell id="{frame}" value="" style="rounded=1;absoluteArcSize=1;arcSize=24;html=1;fillColor=#FFFFFF;'
            f'strokeColor=#D5DAE1;strokeWidth=1;" vertex="1" parent="{self.pre}1"><mxGeometry x="{x0:.1f}" '
            f'y="{y0:.1f}" width="{width:.1f}" height="{h:.1f}" as="geometry"/></mxCell>')

    def xml(self, idx, name):
        return (f'<diagram id="d{idx}" name="{esc(name)}"><mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" '
                f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" math="0" shadow="0">'
                f'<root><mxCell id="{self.pre}0"/><mxCell id="{self.pre}1" parent="{self.pre}0"/>'
                + ''.join(self.cells) + '</root></mxGraphModel></diagram>')


def recolor_notes(figs, palette):
    """Legends that name the site's navy colors, reworded for the palette in use."""
    words = {'clear': {'Navy:': 'Magenta:', 'Steel blue:': 'Gold:'}}.get(palette, {})
    for f in figs:
        if palette == 'clear':  # the color key on the page replaces the site's own color note
            f['items'] = [it for it in f['items'] if not (it.get('text') or '').startswith('Navy:')]
        for it in f['items']:
            if it.get('text'):
                for a, b in words.items():
                    it['text'] = it['text'].replace(a, b)


def page_name(i, fig):
    t = re.split(r'[:,]', fig['title'] or fig['id'])[0].strip()
    if len(t) > 45:
        t = t[:45].rsplit(' ', 1)[0]
    return f'{i:02d} {t}'


def build(page, out, palette):
    figs = extract(page, palette)
    recolor_notes(figs, palette)
    body = []
    for i, fig in enumerate(figs, 1):
        f = Fig(fig, i)
        f.convert()
        if palette == 'clear':
            f.add_key()
        name = page_name(i, fig)
        body.append(f.xml(i, name))
        print(' ', name, len(f.cells), 'cells')
    out.write_text(f'<mxfile host="svg2drawio" version="24.0.0" type="device">{"".join(body)}</mxfile>',
                   encoding='utf-8')
    print(out.relative_to(SITE))


def main():
    palette = 'site' if '--site-colors' in sys.argv else 'clear'
    OUT.mkdir(parents=True, exist_ok=True)
    for page, name in PAGES.items():
        build(page, OUT / name, palette)


if __name__ == '__main__':
    main()
