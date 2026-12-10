# Editable diagrams (draw.io)

Every figure of the site as an editable draw.io file, one page per figure, plus PNG exports. Open the files in
draw.io (app.diagrams.net or the desktop app), or import them into Lucidchart with File > Import > draw.io.

| File | Figures |
|---|---|
| `scenario1.drawio` | the 7 figures of `index.html`: overview, architecture, VLAN connections, 3D Slicer workstation, reading flow, worklist order, 3D Slicer and MONAI |
| `scenario2.drawio` | the 2 figures of `scenario2.html`: architecture, overview |
| `png/scenario1/`, `png/scenario2/` | each page as a PNG at 2x |

The files are generated from the site's SVGs, so the site stays the source. After changing a figure on the site,
regenerate them from `assets/diagrams/`:

```
python3 svg2drawio.py     # site SVGs -> assets/drawio/*.drawio
python3 drawio_png.py     # *.drawio -> assets/drawio/png/
```

Both need Chrome (set `CHROME` if it is not in the default place); `drawio_png.py` also needs Pillow and network
access to viewer.diagrams.net.

## Colors

The site's light theme draws every color token in shades of navy. These files give box outlines and arrows two
separate color sets, so an arrow never takes the color of the boxes it connects, and each page carries a color key.

| Box outline: where a part runs | Arrow: which flow |
|---|---|
| Blue: clinical, VLAN 10, 15, 20 | Red: clinical path, a radiologist waits on it |
| Violet: AI inference, VLAN 30 | Magenta: AI triage |
| Brown: AI research, VLAN 40, 45 | Gold: research, labelling and training |
| Green: data, VLAN 50, 80 | Charcoal: backup (solid), restore (dashed), cloud tiering (dotted) |
| Teal: cloud | Grey: internal data flow |
| Grey: infrastructure and existing systems (backup gateway, egress firewall, HIS/RIS) | |

On the worklist figure the box outline is the AI status instead (red: suspected bleed), and the dark arrows are the
studies the flag moves up. `python3 svg2drawio.py --site-colors` keeps the site's own palette.
