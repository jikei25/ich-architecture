from svgkit import Svg, put

s = Svg("phys", 1600, 900, "Physical placement and the calls between components (scenario 1)",
        "Rooms where people work on the left (CT room, reading room, research room, wards), every server in server room A grouped by layer, "
        "including the research server, and the cloud and server room B on the right. Numbered arrows are steps of Flows 1 to 4.", "pa")
s.heading("Where things sit and who calls whom (scenario 1)",
          "Tag = VLAN · numbered arrows are steps of Flows 1 to 4 in the architecture diagram")

rooms = [(100, "CT room", "CT scanner and console", ["sends each study", "to the PACS"], "blue", "VLAN 10", "Radiographer"),
         (260, "Reading room", "Reading PC", ["runs 3D Slicer with", "the ICH Triage module"], "blue", "VLAN 15", "Radiologist"),
         (420, "Research room", "Annotation PC", ["runs 3D Slicer with", "the MONAILabel extension"], "pink", "VLAN 45", "Annotators"),
         (580, "Wards and ED", "Ward PCs", ["open the HIS client"], "slate", "hospital", "Clinicians")]
for y, room, title, sub, color, tag, person in rooms:
    s.room(30, y, 330, 140, room)
    s.box(50, y + 40, 200, 64, title, sub, color, tag)
    s.actor(62, y + 113, person)

s.room(420, 100, 840, 790, "Server room A")
s.rack(435, 130, 810, 100, "Clinical", "blue")
s.box(460, 160, 280, 64, "PACS · dcm4chee", ["archives studies behind a proxy", "and signs users in with Keycloak"], "blue", "VLAN 20")
s.rack(435, 266, 810, 100, "AI inference", "violet")
s.box(460, 296, 300, 64, "Gateway + AI worker", ["Orthanc receives the PACS export;", "the plugin runs the AI steps"], "violet", "VLAN 30")
s.box(960, 296, 270, 64, "GPU inference server", ["runs MONAI Label with", "hemorrhage_approved"], "violet", "VLAN 30")
s.rack(435, 402, 810, 100, "AI research", "pink")
s.box(495, 432, 180, 64, "Research server · GPU", ["runs MONAI Label with", "hemorrhage_dev"], "pink", "VLAN 40")
s.box(725, 432, 180, 64, "Research Orthanc", ["stores de-identified CT", "and every label version"], "pink", "VLAN 40")
s.box(960, 432, 270, 64, "Model registry", ["stores MONAI bundles", "and their approval status"], "pink", "VLAN 40")
s.rack(435, 538, 810, 100, "Hospital IT (existing)", "slate")
s.box(460, 568, 280, 64, "HIS / RIS", ["sends orders, receives reports", "and the AI priority flag"], "slate", "hospital")
s.rack(435, 674, 810, 110, "Data", "emerald")
s.box(460, 704, 280, 64, "PostgreSQL, SeaweedFS", ["hold the indexes", "and the image files"], "emerald", "VLAN 50/80")
s.box(960, 704, 270, 64, "Backup gateway", ["sends encrypted backups", "to the cloud"], "amber", "VLAN 50")
s.actor(450, 836, "IT administrator")
s.actor(760, 836, "Data steward", "holds the de-identification key")
s.actor(1060, 836, "AI engineer")

s.room(1300, 100, 280, 130, "Cloud", "backups only")
s.box(1320, 150, 240, 56, "Encrypted buckets", ["hold the archive and backups"], "cyan", "cloud")
s.room(1300, 260, 280, 160, "Server room B (proposed)", "second building")
s.box(1320, 320, 240, 64, "Copies of every server", ["take over if server room A", "is lost"], "slate")

s.conn("M250 172 L460 172", "clin", step=(290, 172, "1.1"), label="DICOM C-STORE", lx=262, ly=154)
s.conn("M250 332 L385 332 L385 212 L460 212", "clin", both=True, step=(385, 280, "1.3"), label="DICOMweb", lx=262, ly=318)
s.conn("M460 584 L408 584 L408 182 L460 182", "clin", step=(408, 530, "1.4"), label="HL7 orders", lx=424, ly=530)
s.conn("M560 224 L560 296", "tri", step=(560, 248, "2.1"), label="C-STORE export", lx=544, ly=248, anchor="end")
s.conn("M660 296 L660 224", "tri", step=(660, 248, "2.4"), label="SEG and SR", lx=676, ly=248)
s.conn("M760 316 L956 316", "tri", label="NIfTI volume", lx=858, ly=304, anchor="middle")
s.conn("M956 348 L764 348", "tri", step=(858, 332, "2.3"), label="mask", lx=858, ly=356, anchor="middle")
s.conn("M755 360 L755 392 L932 392 L932 600 L744 600", "tri", step=(932, 560, "2.4"), label="priority flag", lx=948, ly=560)
s.conn("M735 360 L735 428", "ai", step=(735, 384, "3.1"), label="de-identified copies", lx=720, ly=384, anchor="end")
s.conn("M250 476 L491 476", "ai", both=True, step=(300, 476, "3.2"), label="MONAI Label API", lx=262, ly=460)
s.conn("M675 464 L721 464", "ai", both=True, label="DICOMweb", lx=695, ly=418, anchor="middle")
s.conn("M585 496 L585 524 L1060 524 L1060 500", "ai", step=(800, 524, "3.4"))
s.conn("M1095 432 L1095 364", "ai", step=(1095, 384, "3.6"), label="approved only", lx=1111, ly=384)
s.conn("M250 652 L400 652 L400 616 L460 616", "slate", label="reports and flag", lx=262, ly=638)
s.conn("M600 768 L600 800 L1440 800 L1440 388", "bak", label="replication", lx=900, ly=816, anchor="middle")
s.conn("M1230 736 L1270 736 L1270 178 L1316 178", "bak", step=(1270, 450, "4.4"), label="encrypted backups", lx=1286, ly=450)

s.legend(40, 760, [("clin", "clinical path"), ("tri", "AI triage"), ("ai", "annotation, training"),
                   ("bak", "replication, backup"), ("slate", "reports to the HIS")], cols=1)
put("index.html", s.render())
