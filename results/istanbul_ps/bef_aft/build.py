import sys, os, shutil, numpy as np
os.makedirs("/tmp/claude-0/s/040674160421/scratchpad/deck", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/claude-0/s/040674160421/scratchpad/deck/meeting.pptx")
os.makedirs("/tmp/deck5", exist_ok=True); shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
# medians read from the BEF/AFT slides (R1..R8)
BEF={"6IS0001":[311.3,281.9,264.4,244.5,184.9,206.1,228.3,247.8],"6IS0002":[302.0,286.1,261.7,238.9,183.8,201.6,223.4,248.1],"6IS0003":[254.3,248.4,237.3,228.2,182.6,203.1,220.6,240.7]}
AFT={"6IS0001":[327.5,300.2,279.1,260.5,197.3,218.4,241.0,262.1],"6IS0002":[324.4,306.1,276.8,258.0,196.3,218.5,240.2,260.9],"6IS0003":[263.0,253.9,243.2,233.3,187.0,204.7,224.5,244.2]}
LS={"6LS0004":18.7,"6LS0005":19.1}
first=len(prs.slides)
s=new("Phase shifter resistance: after − before","Δ = R_after − R_before (Ω) · median per geometry · * 6LS R1: different structure from 6IS R1")
rows=[["Wafer"]+[f"R{i}" for i in range(1,9)]+["Δ wafer (Ω)","Δ wafer (%)"]]
wd,wp=[],[]
for w in BEF:
    d=np.subtract(AFT[w],BEF[w]); p=100*d/np.array(BEF[w]); wd.append(np.median(d)); wp.append(np.median(p))
    rows.append([w]+[f"{x:+.1f}" for x in d]+[f"{np.median(d):+.1f}",f"{np.median(p):+.1f} %"])
for w,v in LS.items(): wd.append(v); rows.append([w]+[f"{v:+.1f} *"]+["–"]*7+[f"{v:+.1f}","–"])
rows.append(["All wafers: median"]+[""]*8+[f"{np.median(wd):+.1f}",f"{np.median(wp):+.1f} %"])
rows.append(["All wafers: mean"]+[""]*8+[f"{np.mean(wd):+.1f}",f"{np.mean(wp):+.1f} %"])
table(s,rows,0.45,1.8,12.4,[2.0]+[0.92]*8+[1.5,1.5],size=13,row_h=0.42,highlight=(6,))
text(s,0.5,5.35,12.3,1.2,[("* 6LS0004 / 6LS0005: R1 of the 6LS layout, not the same structure as 6IS R1. Δ wafer = median of the geometry deltas. All-wafer rows combine the 5 wafer values (Ω) / 3 6IS wafers (%: no before value given for 6LS).",{"size":12,"color":MUT,"space":4}),
    ("Median used as the headline: 6IS0003 (+4.8 Ω, +2.2 %) is far from the others and would pull the mean down.",{"size":12,"color":MUT})])
ids=prs.slides._sldIdLst
for sid in list(ids)[:first]: prs.part.drop_rel(sid.rId); ids.remove(sid)
prs.save("delta_bef_aft.pptx"); print(rows[-2:],)
