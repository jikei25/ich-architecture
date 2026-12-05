from svgkit import Svg, put

s = Svg("phys2", 1600, 900, "Physical placement and the calls between components (scenario 2)",
        "Rooms where people work at the main site on the left, every main-site server in server room A grouped by layer, and site 2 and the cloud on the right. "
        "The gateway sends one encrypted, de-identified tensor per study to the GPU inference server at site 2 over the N8 link and gets a mask back. "
        "The research server and the model registry at site 2 serve annotators and read cases and labels from the research Orthanc over N8; only approved bundles reach inference. "
        "Numbered arrows are steps of Flows 1 to 4.", "p2a")
s.heading("Where things sit and who calls whom (scenario 2)",
          "Tag = VLAN · thick arrows cross the N8 link to site 2 · numbered arrows are steps in the architecture diagram")

rooms = [(100, "CT room", "CT scanner and console", ["sends each study", "to the PACS"], "blue", "VLAN 10", "Radiographer"),
         (260, "Reading room", "Reading PC", ["runs 3D Slicer with", "the ICH Triage module"], "blue", "VLAN 15", "Radiologist"),
         (420, "Research room", "Annotation PC", ["runs 3D Slicer with", "the MONAILabel extension"], "pink", "VLAN 45", "Annotators"),
         (580, "Wards and ED", "Ward PCs", ["open the HIS client"], "slate", "hospital", "Clinicians")]
for y, room, title, sub, color, tag, person in rooms:
    s.room(30, y, 330, 140, room)
    s.box(50, y + 40, 200, 64, title, sub, color, tag)
    s.actor(62, y + 113, person)

s.room(420, 100, 840, 790, "Main site · server room A")
s.rack(435, 130, 810, 100, "Clinical", "blue")
s.box(460, 160, 280, 64, "PACS · dcm4chee", ["archives studies behind a proxy", "and signs users in with Keycloak"], "blue", "VLAN 20")
s.rack(435, 266, 810, 100, "AI inference", "violet")
s.box(460, 296, 300, 64, "Gateway + AI worker", ["de-identifies, crops and encrypts;", "stores and forwards one tensor"], "violet", "VLAN 30")
s.box(960, 296, 270, 64, "Fallback inference server", ["runs hemorrhage_approved", "when N8 is down (optional)"], "violet", "VLAN 30")
s.rack(435, 402, 810, 100, "AI research", "pink")
s.box(660, 432, 240, 64, "Research Orthanc", ["stores de-identified CT", "and every label version"], "pink", "VLAN 40")
s.rack(435, 538, 810, 100, "Hospital IT (existing)", "slate")
s.box(460, 568, 280, 64, "HIS / RIS", ["sends orders, receives reports", "and the AI priority flag"], "slate", "hospital")
s.rack(435, 674, 810, 110, "Data", "emerald")
s.box(460, 704, 280, 64, "PostgreSQL, SeaweedFS", ["hold the indexes", "and the image files"], "emerald", "VLAN 50/80")
s.box(960, 704, 270, 64, "Backup gateway", ["sends encrypted backups", "to the cloud"], "amber", "VLAN 50")
s.actor(450, 836, "IT administrator")
s.actor(760, 836, "Data steward", "holds the de-identification key")

s.room(1300, 100, 280, 380, "Site 2 · second campus", "GPUs only, de-identified data only")
s.box(1320, 150, 240, 64, "Research server · GPU", ["MONAI Label with hemorrhage_dev:", "drafts and training"], "pink", "site 2")
s.box(1320, 250, 240, 64, "GPU inference server", ["MONAI Label with", "hemorrhage_approved"], "violet", "site 2")
s.box(1320, 350, 240, 64, "Model registry", ["stores MONAI bundles", "and their approval status"], "pink", "site 2")
s.actor(1332, 432, "AI engineer")
s.room(1300, 500, 280, 120, "Cloud", "backups only")
s.box(1320, 545, 240, 56, "Encrypted buckets", ["hold the archive and backups"], "cyan", "cloud")

s.conn("M250 172 L460 172", "clin", step=(290, 172, "1.1"), label="DICOM C-STORE", lx=262, ly=154)
s.conn("M250 332 L385 332 L385 212 L460 212", "clin", both=True, step=(385, 280, "1.3"), label="DICOMweb", lx=262, ly=318)
s.conn("M460 584 L408 584 L408 182 L460 182", "clin", step=(408, 470, "1.4"), label="HL7 orders", lx=416, ly=530)
s.conn("M560 224 L560 296", "tri", step=(560, 248, "2.1"), label="C-STORE export", lx=544, ly=248, anchor="end")
s.conn("M660 296 L660 224", "tri", step=(660, 248, "2.6"), label="SEG and SR", lx=676, ly=248)
s.conn("M760 310 L780 310 L780 88 L1594 88 L1594 282 L1564 282", "tri n8", both=True, step=(780, 200, "2.4"),
       label="N8, mTLS: one encrypted tensor out, mask back", lx=1180, ly=74, anchor="middle")
s.conn("M760 336 L956 336", "tri", both=True, label="if N8 is down", lx=858, ly=322, anchor="middle")
s.conn("M600 360 L600 564", "tri", step=(600, 384, "2.6"), label="priority flag", lx=616, ly=384)
s.conn("M720 360 L720 428", "ai", step=(720, 384, "3.1"), label="de-identified copies", lx=736, ly=384)
s.conn("M250 512 L1285 512 L1285 206 L1316 206", "ai n8", both=True, step=(300, 512, "3.2"),
       label="MONAI Label API over N8", lx=1100, ly=526, anchor="middle")
s.conn("M790 432 L790 398 L1275 398 L1275 190 L1316 190", "ai n8", both=True, step=(1060, 398, "3.3"),
       label="cases and labels", lx=1160, ly=386, anchor="middle")
s.conn("M1560 182 L1572 182 L1572 382 L1564 382", "ai", step=(1572, 282, "3.4"))
s.conn("M1440 350 L1440 318", "ai", step=(1470, 334, "3.6"), label="approved only", lx=1486, ly=334)
s.conn("M250 652 L400 652 L400 616 L460 616", "slate", label="reports and flag", lx=262, ly=638)
s.conn("M1230 736 L1252 736 L1252 573 L1316 573", "bak", step=(1252, 650, "4.4"), label="encrypted backups", lx=1238, ly=656, anchor="end")

s.legend(40, 760, [("clin", "clinical path"), ("tri", "AI triage"), ("ai", "annotation, training"),
                   ("bak", "backup"), ("slate", "reports to the HIS"), ("tri n8", "crosses the N8 link")], cols=1)
put("scenario2.html", s.render())
