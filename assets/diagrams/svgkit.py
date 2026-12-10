"""Small SVG writer that emits the site's diagram classes (see assets/site.css)."""


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, sid, w, h, title, desc, marker):
        self.sid, self.w, self.h, self.m = sid, w, h, marker
        self.out = [
            f'<svg id="{sid}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{sid}-t {sid}-d">',
            f'<title id="{sid}-t">{esc(title)}</title><desc id="{sid}-d">{esc(desc)}</desc>',
            f'<defs><marker id="{marker}" viewBox="0 0 10 10" refX="8" refY="5" markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="10" orient="auto-start-reverse">'
            '<path d="M1.5 1L8.5 5L1.5 9" fill="none" stroke="context-stroke" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></marker></defs>',
            f'<rect class="bg" x="0" y="0" width="{w}" height="{h}"/>',
        ]

    def add(self, s):
        self.out.append(s)

    def heading(self, title, sub):
        self.add(f'<text class="h1" x="20" y="34" dominant-baseline="central">{esc(title)}</text>')
        self.add(f'<text class="h2" x="20" y="58" dominant-baseline="central">{esc(sub)}</text>')

    def text(self, x, y, t, cls="bs", anchor=None):
        a = f' text-anchor="{anchor}"' if anchor else ""
        self.add(f'<text class="{cls}" x="{x}" y="{y}"{a} dominant-baseline="central">{esc(t)}</text>')

    def room(self, x, y, w, h, title, sub=None, cls="room"):
        self.add(f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>')
        self.text(x + 14, y + 18, title, "rt")
        if sub:
            self.text(x + 14, y + 36, sub, "bs")

    def rack(self, x, y, w, h, title, color):
        self.add(f'<rect class="rack s-{color}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>')
        self.text(x + 10, y + 13, title, f"rkt t-{color}")

    def box(self, x, y, w, h, title, sub=None, color="blue", tag=None, dashed=False, own=False):
        extra = " abs" if dashed else ""
        if own:
            self.add(f'<rect class="own" x="{x - 5}" y="{y - 5}" width="{w + 10}" height="{h + 10}" rx="10"/>')
        self.add(f'<rect class="bx s-{color}{extra}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>')
        if own:
            self.own_tag(x + 8, y + h if own == "bottom" else y)
        if tag:
            tw = 7 * len(tag) + 12
            self.add(f'<rect class="tagbg h-{color}" x="{x + w - tw - 8}" y="{y - 9}" width="{tw}" height="18" rx="4"/>')
            self.text(x + w - 8 - tw / 2, y, tag, f"tagt t-{color}", "middle")
        cx = x + w / 2
        subs = [sub] if isinstance(sub, str) else (sub or [])
        ty = y + h / 2 - (18 + 16 * (len(subs) - 1)) / 2 if subs else y + h / 2
        self.text(cx, ty, title, "bt", "middle")
        for i, line in enumerate(subs):
            self.text(cx, ty + 18 + 16 * i, line, "bs", "middle")

    def own_tag(self, x, y):
        """Pill on the top-left edge of a part that runs code written by the team."""
        tw = 7 * len("team code") + 12
        self.add(f'<rect class="owntag" x="{x}" y="{y - 9}" width="{tw}" height="18" rx="4"/>')
        self.text(x + tw / 2, y, "team code", "owntt", "middle")

    def diamond(self, cx, cy, w, h, title, sub, color="amber"):
        self.add(f'<path class="bx s-{color}" d="M{cx - w/2} {cy} L{cx} {cy - h/2} L{cx + w/2} {cy} L{cx} {cy + h/2} Z"/>')
        self.text(cx, cy - 8, title, "bt", "middle")
        self.text(cx, cy + 10, sub, "bs", "middle")

    def actor(self, x, y, name, sub=None):
        self.add(f'<g class="act"><circle cx="{x}" cy="{y}" r="6"/><path d="M{x-11} {y+21} Q{x-11} {y+8} {x} {y+8} Q{x+11} {y+8} {x+11} {y+21} Z"/></g>')
        self.text(x + 18, y + 11 if not sub else y + 7, name, "at")
        if sub:
            self.text(x + 18, y + 23, sub, "bs")

    def conn(self, d, cls, both=False, step=None, label=None, lx=None, ly=None, anchor=None, g=None, pop=None):
        ms = f' marker-start="url(#{self.m})"' if both else ""
        dg = f' data-g="{g}"' if g else ""
        self.add(f'<path class="c {cls}"{dg} d="{d}" marker-end="url(#{self.m})"{ms}/>')
        kind = cls.split()[0]
        if step:
            sx, sy, st = step
            hint = (f' data-pop="{pop}" tabindex="0" role="button" aria-label="Step {st}: show the detailed calls"'
                    if pop else "")
            self.add(f'<g class="stepb sb-{kind}"{hint}><circle cx="{sx}" cy="{sy}" r="11"/><text x="{sx}" y="{sy}" text-anchor="middle" dominant-baseline="central">{st}</text></g>')
        if label:
            self.text(lx, ly, label, f"cl cl-{kind}", anchor)

    def legend(self, x, y, items, cols=2, colw=220):
        for i, (cls, t) in enumerate(items):
            lx, ly = x + (i % cols) * colw, y + (i // cols) * 26
            self.add(f'<path class="c {cls}" d="M{lx} {ly} L{lx + 34} {ly}" marker-end="url(#{self.m})"/>')
            self.text(lx + 42, ly, t, "bs")

    def render(self):
        return "\n".join(self.out + ["</svg>"])


def put(page, svg):
    """Replaces the inline <svg id=...> of the same id in a page of the site (index.html, scenario2.html)."""
    import io
    import os
    sid = svg.split('id="', 1)[1].split('"', 1)[0]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", page)
    s = io.open(path, encoding="utf-8", newline="").read()
    a = s.index(f'<svg id="{sid}"')
    b = s.index("</svg>", a) + 6
    io.open(path, "w", encoding="utf-8", newline="").write(s[:a] + svg + s[b:])
