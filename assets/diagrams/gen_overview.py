"""Overview of both scenarios: every part placed in the room or site where it runs, with the calls between them.

Run from this folder: python3 gen_overview.py (rewrites the <svg id="ctx"> of index.html and <svg id="phys2"> of scenario2.html).
"""
from svgkit import Svg, put

SCENARIO_1 = 1
SCENARIO_2 = 2


def build(scenario):
    two = scenario == SCENARIO_2
    width = 1920 if two else 1600
    right = 1630 if two else 1290
    if two:
        s = Svg("phys2", width, 920, "Overview of scenario 2: where every part runs and how a study flows",
                "Rooms where people work on the left, the main-site server room A in the middle, site 2 with the GPU servers, and the cloud "
                "and server room B on the right. The AI Gateway sends one encrypted, de-identified tensor per study to the inference server "
                "at site 2 over the N8 link and returns the SEG and SR to the PACS. The PACS keeps the clinical copy for reading; the research store "
                "keeps the de-identified copy for training, which the training server at site 2 reads over N8.", "p2a")
        s.heading("Overview (scenario 2): where every part runs and how a study flows",
                  "Grouped by room and site · thick arrows cross the N8 link to site 2 · numbers give the call order")
    else:
        s = Svg("ctx", width, 920, "Overview of scenario 1: where every part runs and how a study flows",
                "Rooms where people work on the left, every server in server room A in the middle, and the cloud and server room B on the right. "
                "The CT scanner sends each study to the PACS; the PACS exports it to the AI Gateway, which converts it, calls the inference server and "
                "returns a SEG and SR to the PACS and the result to the reading workstation. The PACS keeps the clinical copy for reading; the research "
                "store keeps the de-identified copy for training.", "ctx-a")
        s.heading("Overview (scenario 1): where every part runs and how a study flows",
                  "Grouped by room · numbers give the call order")

    rooms = [(100, 140, "CT room", "CT scanner", ["sends each study to the PACS"], "blue", "Radiographer", 64, False),
             (260, 200, "Reading room", "Reading Workstation", ["3D Slicer + ICH Triage"], "blue", "Radiologist", 124, True),
             (480, 140, "Research room", "Annotation Workstation", ["3D Slicer + MONAILabel"], "pink", "Annotators", 64, False)]
    for y, h, room, title, sub, color, person, box_h, own in rooms:
        s.room(30, y, 330, h, room)
        s.box(50, y + 40, 200, box_h, title, sub, color, own=own)
        s.actor(62, y + h - 27, person)

    s.room(400, 100, 850, 800, "Main site · server room A" if two else "Server room A")
    s.box(430, 150, 360, 96, "Picture Archiving and Communication System",
          ["dcm4chee · clinical copy, identified"],
          "blue")
    gateway = (["Orthanc + plugin + Triage API", "de-identifies, encrypts, maps the mask"] if two else
               ["Orthanc + plugin + Triage API", "converts, maps the mask, de-identifies"])
    s.box(430, 320, 360, 100, "AI Gateway", gateway, "violet", own=True)
    s.box(430, 530, 360, 80, "Research Store",
          ["Orthanc · training copy, de-identified"], "pink")
    s.add('<rect class="room" x="415" y="684" width="520" height="114" rx="8"/>')
    s.text(430, 700, "Data: files and indexes of the PACS, AI Gateway and Research Store", "bs")
    s.box(430, 720, 220, 64, "Database", ["PostgreSQL"], "emerald")
    s.box(680, 720, 240, 64, "Object Storage", ["SeaweedFS"], "emerald")

    gpu_x = 1310 if two else 980
    if two:
        s.room(1290, 270, 290, 360, "Site 2 · second campus", "GPUs and de-identified data only")
        s.box(980, 320, 240, 80, "Fallback Inference", ["MONAI Label Server · optional"], "violet", own=True)
    s.box(gpu_x, 330 if two else 320, 250 if two else 240, 80, "Inference Server",
          ["MONAI Label Server · GPU"], "violet", "site 2" if two else None, own=True)
    s.box(gpu_x, 434, 250 if two else 240, 64, "Model Registry", ["approved bundles"], "pink", "site 2" if two else None, own="bottom")
    s.box(gpu_x, 530, 250 if two else 240, 80, "Training Server",
          ["MONAI Label Server · GPU"], "pink", "site 2" if two else None, own=True)

    s.room(right - 20, 100, 290, 180, "Cloud · domestic provider", "in another region than the hospital")
    s.box(right, 160, 250, 80, "Encrypted Archive", ["archive and backups"], "cyan", "cloud")
    s.room(right - 20, 310, 290, 150, "Server room B (proposed)", "second building, same campus")
    s.box(right, 370, 250, 64, "Standby Copies", ["take over if room A fails"], "slate")

    # required arrows share one colour; the optional correction path (a radiologist fixes the AI mask) has its own
    s.conn("M250 172 L426 172", "tri", step=(300, 172, "1"), label="DICOM C-STORE", lx=262, ly=154)
    s.conn("M426 200 L372 200 L372 306 L254 306", "tri", step=(372, 250, "2"), label="QIDO / WADO-RS", lx=262, ly=292)
    s.conn("M520 246 L520 316", "tri", step=(520, 280, "3"), label="export: CT", lx=504, ly=280, anchor="end")
    if two:
        s.conn("M794 335 L950 335 L950 300 L1265 300 L1265 360 L1306 360", "tri n8", both=True, step=(1265, 330, "4"),
               label="N8, mTLS: one encrypted tensor out, mask back", lx=1100, ly=286, anchor="middle")
        s.conn("M794 380 L976 380", "tri", both=True, label="if N8 is down", lx=885, ly=396, anchor="middle")
    else:
        s.conn("M794 345 L976 345", "tri", label="NIfTI volume", lx=885, ly=331, anchor="middle")
        s.conn("M976 377 L794 377", "tri", step=(885, 361, "4"), label="mask", lx=885, ly=393, anchor="middle")
    s.conn("M740 316 L740 250", "tri", step=(740, 280, "5"), label="SEG and SR", lx=756, ly=280)
    s.conn("M426 396 L254 396", "tri", step=(300, 396, "6"), label="result notice (SSE)", lx=262, ly=412)
    s.conn("M470 420 L470 526", "tri", step=(470, 452, "7"), label="de-identified", lx=486, ly=452)
    s.text(486, 470, "CT, AI draft", "cl cl-tri")
    s.conn("M250 362 L426 362", "tri", step=(300, 362, "8"), label="review (REST)", lx=262, ly=378)
    s.conn("M590 420 L590 526", "tri", step=(590, 452, "9"), label="review", lx=606, ly=452)
    s.text(606, 470, "decision", "cl cl-tri")
    # optional: a radiologist's correction
    s.conn("M250 330 L388 330 L388 222 L426 222", "opt", step=(388, 276, "10"), label="corrected SEG (STOW-RS)", lx=262, ly=345)
    s.conn("M620 246 L620 316", "opt", step=(620, 280, "11"), label="export: fix", lx=636, ly=280)
    s.conn("M710 420 L710 526", "opt", step=(710, 452, "12"), label="de-identified", lx=726, ly=452)
    s.text(726, 470, "fix, a new label version", "cl cl-opt")
    # annotation and training
    gpu_mid = gpu_x + (125 if two else 120)
    s.conn(f"M250 552 L330 552 L330 650 L{gpu_mid} 650 L{gpu_mid} 614", "tri n8" if two else "tri", both=True,
           step=(700, 650, "13"), label="MONAI Label API" + (" over N8" if two else ""), lx=720, ly=666, pop="pop-annotation")
    link_mid = 1050 if two else 885
    s.conn(f"M794 556 L{gpu_x - 4} 556", "tri n8" if two else "tri", step=(link_mid, 556, "14"),
           label="read cases (WADO-RS)" + (" over N8" if two else ""), lx=link_mid, ly=540, anchor="middle")
    s.conn(f"M{gpu_x} 592 L798 592", "tri n8" if two else "tri", step=(link_mid, 592, "15"),
           label="new label (STOW-RS)" + (" over N8" if two else ""), lx=link_mid, ly=608, anchor="middle")
    s.conn(f"M{gpu_mid} 530 L{gpu_mid} 502", "tri", step=(gpu_mid, 516, "16"))
    inference_bottom = 410 if two else 400
    s.conn(f"M{gpu_mid} 434 L{gpu_mid} {inference_bottom + 4}", "tri", step=(gpu_mid, (434 + inference_bottom) // 2, "17"),
           label="approved only", lx=gpu_mid - 16, ly=(434 + inference_bottom) // 2, anchor="end")
    # backup and replication
    s.conn(f"M939 752 L{right - 35} 752 L{right - 35} 200 L{right - 4} 200", "tri", step=(right - 35, 560, "18"),
           label="encrypted backups of both stores", lx=1095, ly=738, anchor="middle")
    s.conn(f"M675 798 L675 830 L{right + 125} 830 L{right + 125} 438", "tri", step=(675, 814, "19"),
           label="replication of both stores to room B", lx=980, ly=846, anchor="middle")

    legend = [("tri", "required path"), ("opt", "optional: a radiologist corrects the AI mask")]
    if two:
        legend.append(("tri n8", "crosses the N8 link"))
    s.legend(40, 720, legend, cols=1)
    key_y = 720 + 26 * len(legend)
    s.add(f'<rect class="own" x="40" y="{key_y - 9}" width="34" height="18" rx="6"/>')
    s.text(82, key_y, "runs code written by the team", "bs")
    return s.render()


put("index.html", build(SCENARIO_1))
put("scenario2.html", build(SCENARIO_2))
