from svgkit import Svg, put

s = Svg("ctx", 1080, 810, "Simplified architecture: from the scanner to the AI result, with the research server",
        "Clinical layer: the CT scanner sends each study to the dcm4chee PACS, and the radiologist reads it in 3D Slicer over DICOMweb and may save a corrected SEG back to the PACS, which exports it to the gateway with the series. "
        "AI inference layer: the PACS exports selected series to the Orthanc gateway; the AI worker, an Orthanc plugin, sends a NIfTI volume "
        "to the MONAI Label inference server and turns the mask into a SEG and SR, which the gateway returns to the PACS. "
        "Data layer: SeaweedFS stores the image files and PostgreSQL holds the indexes of the PACS, the gateway and the research Orthanc. "
        "AI research layer: the gateway stores a de-identified copy on the research Orthanc; annotators label in 3D Slicer with the MONAILabel extension, "
        "served by the MONAI Label research server, which also trains models. Only approved bundles reach the inference server.", "ctx-a")
s.heading("Simplified architecture (scenario 1)",
          "From the scanner to the doctor and the AI result, plus annotation and training. "
          "Numbers give the call order.")


def pill(cx, cy, t, w):
    s.add(f'<rect class="pill" x="{cx - w / 2}" y="{cy - 10}" width="{w}" height="20" rx="6"/>')
    s.text(cx, cy, t, "lb", "middle")


s.rack(20, 90, 1040, 120, "Clinical · VLAN 10 · 15 · 20", "blue")
s.rack(20, 240, 1040, 160, "AI inference · VLAN 30", "violet")
s.rack(20, 430, 1040, 140, "AI research · VLAN 40 · 45", "pink")
s.rack(20, 600, 1040, 110, "Data · VLAN 50", "emerald")
s.add('<rect class="room" x="425" y="268" width="425" height="118" rx="8"/>')
s.text(838, 286, "each Orthanc node", "rt", "end")

s.box(45, 125, 165, 64, "CT scanner", ["sends each study", "to the PACS"], "blue")
s.box(270, 125, 250, 64, "PACS · dcm4chee", ["archives studies and", "serves them over DICOMweb"], "blue")
s.box(820, 125, 210, 64, "3D Slicer", ["the radiologist reads", "and confirms the result"], "blue")
s.box(440, 306, 180, 64, "Orthanc gateway", ["receives the PACS export", "and returns the results"], "violet")
s.box(665, 306, 155, 64, "AI worker", ["runs as an Orthanc plugin"], "violet")
s.box(875, 306, 160, 64, "MONAI Label", ["inference server, runs", "hemorrhage_approved"], "violet")
s.box(445, 466, 140, 64, "Research Orthanc", ["stores de-identified", "CT and labels"], "pink")
s.box(610, 466, 150, 64, "Annotation PC", ["annotators label in", "3D Slicer + MONAILabel"], "pink")
s.box(875, 466, 165, 64, "MONAI Label", ["research server, runs", "hemorrhage_dev"], "pink")
s.box(190, 630, 150, 60, "SeaweedFS", ["stores the image files"], "emerald")
s.box(370, 630, 170, 60, "PostgreSQL", ["holds the indexes"], "emerald")

s.conn("M210 157 L266 157", "clin", step=(238, 157, "1"), label="C-STORE", lx=238, ly=138, anchor="middle")
s.conn("M520 151 L816 151", "clin", step=(560, 151, "2"), label="QIDO / WADO-RS", lx=668, ly=137, anchor="middle")
s.conn("M816 177 L524 177", "clin", step=(560, 177, "8"), label="optional: corrected SEG (STOW-RS)", lx=690, ly=199, anchor="middle")
s.conn("M500 189 L500 302", "tri", step=(500, 225, "3"), label="export: series, corrected SEGs", lx=508, ly=258)
s.conn("M455 302 L455 193", "tri", step=(455, 225, "7"), label="SEG + SR", lx=447, ly=258, anchor="end")
s.conn("M620 338 L661 338", "tri", step=(641, 338, "4"), label="stable-series event", lx=641, ly=294, anchor="middle")
s.conn("M820 322 L871 322", "tri", step=(847, 322, "5"), label="NIfTI", lx=847, ly=306, anchor="middle")
s.conn("M871 354 L824 354", "tri", step=(847, 354, "6"), label="mask", lx=847, ly=370, anchor="middle")
s.conn("M290 189 L290 626", "slate", label="files", lx=282, ly=330, anchor="end")
s.conn("M385 189 L385 626", "slate", label="index", lx=377, ly=520, anchor="end")
s.conn("M440 345 L415 345 L415 626", "slate", label="index", lx=423, ly=585)
s.conn("M515 370 L515 462", "ai", step=(515, 416, "9"), label="de-identified copy: CT, AI SEG, corrected SEGs", lx=531, ly=416)
s.conn("M760 490 L871 490", "ai", both=True, step=(815, 490, "10"), label="MONAI Label API", lx=815, ly=513, anchor="middle")
s.conn("M560 462 L560 446 L930 446 L930 462", "ai", both=True, step=(640, 446, "11"))
pill(745, 446, "cases, labels", 86)
s.conn("M470 530 L470 626", "slate", label="index", lx=478, ly=585)
s.conn("M560 530 L560 724 L265 724 L265 694", "slate", label="files", lx=412, ly=738, anchor="middle")
s.conn("M955 462 L955 374", "ai", step=(955, 388, "12"))
pill(955, 416, "approved bundles only", 136)

s.legend(20, 775, [("clin", "clinical path"), ("tri", "AI triage"), ("slate", "storage"), ("ai", "research data")],
         cols=4, colw=250)
put("index.html", s.render())
