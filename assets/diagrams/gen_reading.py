from svgkit import Svg, put

s = Svg("readflow", 1280, 560, "Reading a study that has an AI result",
        "The ICH Triage module opens the study from the worklist with the AI mask loaded but hidden. The radiologist reads first. "
        "When the radiologist chooses Show AI result, the module asks whether the study has already been read, logs the answer with the time, "
        "and only then shows the mask, marked unconfirmed with the model name and version. The radiologist confirms, corrects or rejects it. "
        "A correction is saved as a new SEG and the AI SEG stays unchanged. Only the radiologist's conclusion goes into the record.", "rf-a")
s.heading("Reading a study that has an AI result",
          "The AI mask is never drawn on open; before showing it, the module asks whether the radiologist has read the study.")

lanes = [(80, 150, "blue", "Radiologist"), (230, 170, "violet", "ICH Triage module"), (400, 130, "slate", "PACS, HIS/RIS")]
for y, h, c, name in lanes:
    s.add(f'<rect class="lane f-{c}" x="10" y="{y}" width="1260" height="{h}"/>')
    s.add(f'<rect class="lane h-{c}" x="10" y="{y}" width="160" height="{h}"/>')
    s.text(24, y + h / 2, name, f"lt t-{c}")

s.box(200, 127, 190, 56, "Read independently", "AI result not visible", "blue")
s.box(440, 127, 190, 56, "Choose Show AI result", None, "blue")
s.box(870, 127, 180, 56, "Confirm, correct", "or reject", "blue")
s.box(1080, 127, 160, 56, "Sign the report", "own conclusion only", "blue")

s.box(200, 287, 190, 56, "Open from worklist", "AI mask loaded, hidden", "violet")
s.diamond(535, 315, 180, 84, "Read it yourself?", "once per study", "amber")
s.box(660, 287, 170, 56, "Log the answer", "with the time", "violet")
s.box(870, 287, 180, 56, "Show the mask", "unconfirmed, model version", "violet")
s.box(1080, 287, 160, 56, "Save the correction", "new SEG, AI SEG kept", "violet")

s.box(200, 437, 190, 56, "PACS", "images, AI SEG and SR", "slate")
s.box(1080, 437, 160, 56, "PACS, HIS/RIS", "corrected SEG, report", "slate")

s.conn("M295 437 L295 347", "slate", label="images; SEG loaded, not drawn", lx=305, ly=392)
s.conn("M295 287 L295 187", "clin")
s.conn("M390 155 L436 155", "clin")
s.conn("M535 183 L535 269", "clin")
s.conn("M625 315 L656 315", "tri", label='"read" or "not yet, show anyway"', lx=560, ly=372)
s.conn("M830 315 L866 315", "tri")
s.conn("M960 287 L960 187", "clin")
s.conn("M1050 155 L1076 155", "clin")
s.conn("M1030 183 L1030 252 L1120 252 L1120 283", "tri", label="if corrected", lx=1040, ly=241)
s.conn("M1160 343 L1160 433", "tri")
s.conn("M1240 155 L1258 155 L1258 465 L1244 465", "clin")
s.text(20, 542, "The answer never blocks the mask. It is logged so that the share of studies in which the AI result was seen before an independent read can be monitored (automation bias).", "note")
put("index.html", s.render())

w = Svg("worklist", 1000, 470, "Worklist order with the AI priority flag",
        "Before: studies in order of request priority and scan time. After: studies flagged by the AI move up right after the urgent requests. "
        "Studies without a flag keep their priority and relative order; a negative, missing or failed AI result never lowers a study.", "wl-a")
w.heading("Worklist order with the AI flag", "The AI only raises suspected hemorrhage; every other study keeps its priority and relative order.")
w.text(40, 92, "Before: request priority, then scan time", "rt")
w.text(600, 92, "After: flagged studies raised", "rt")
before = [("A · 10:02", "urgent request", "slate"), ("B · 10:05", "AI: no finding", "slate"), ("C · 10:07", "AI: suspected bleed", "rose"),
          ("D · 10:10", "AI: no result yet", "slate"), ("E · 10:12", "AI: could not analyse", "slate"), ("F · 10:15", "AI: suspected bleed", "rose")]
after = [0, 2, 5, 1, 3, 4]
for i, (t, sub, c) in enumerate(before):
    w.box(40, 110 + i * 50, 360, 40, f"Study {t}  ·  {sub}", None, "blue" if c == "slate" else "rose")
for j, i in enumerate(after):
    t, sub, c = before[i]
    w.box(600, 110 + j * 50, 360, 40, f"Study {t}  ·  {sub}", None, "blue" if c == "slate" else "rose")
    cls = "clin" if c == "rose" else "slate"
    w.conn(f"M400 {130 + i * 50} L596 {130 + j * 50}", cls)
w.text(40, 428, "A stays first because of its urgent request; C and F follow. B, D and E keep their order and only move down because two studies moved up.", "note")
w.text(40, 450, "\"No finding\", \"no result yet\" and \"could not analyse\" never lower a study.", "note")
put("index.html", w.render())
