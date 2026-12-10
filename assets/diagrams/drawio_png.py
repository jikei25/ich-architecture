#!/usr/bin/env python3
"""Export every page of the draw.io files in assets/drawio to PNG at 2x, trimmed to the drawing.

Run from this folder: python3 drawio_png.py (writes assets/drawio/png/<file>/<page>.png).
Needs Chrome, Pillow, and network access to viewer.diagrams.net, which serves the draw.io viewer script.
"""
import os
import re
import subprocess
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
DRAWIO = HERE.parents[1] / 'assets' / 'drawio'
CHROME = os.environ.get('CHROME', 'C:/Program Files/Google/Chrome/Application/chrome.exe')


def main():
    for src in sorted(DRAWIO.glob('*.drawio')):
        export(src, DRAWIO / 'png' / src.stem)


def export(src, out):
    out.mkdir(parents=True, exist_ok=True)
    xml = src.read_text(encoding='utf-8')
    names = re.findall(r'<diagram id="[^"]*" name="([^"]+)"', xml)

    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split('?', 1)[0]
            return str(src) if path == '/file.drawio' else str(HERE / path.lstrip('/'))

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as prof:
        for i, name in enumerate(names, 1):
            slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
            raw = out / f'_{slug}.png'
            url = f'http://127.0.0.1:{srv.server_port}/drawio_render.html?f=/file.drawio&p={i}'
            subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={prof}',
                            '--force-device-scale-factor=2', '--virtual-time-budget=10000', '--window-size=2100,1500',
                            f'--screenshot={raw}', url], capture_output=True, timeout=120)
            im = Image.open(raw).convert('RGB')
            box = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox()
            pad = 32
            if box:
                im = im.crop((max(0, box[0] - pad), max(0, box[1] - pad),
                              min(im.width, box[2] + pad), min(im.height, box[3] + pad)))
            im.save(out / f'{slug}.png', optimize=True)
            raw.unlink()
            print((out / f'{slug}.png').relative_to(DRAWIO.parents[1]), im.size)
    srv.shutdown()


if __name__ == '__main__':
    main()
