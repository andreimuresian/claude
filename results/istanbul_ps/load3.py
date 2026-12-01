import numpy as np, openpyxl
ws=openpyxl.load_workbook("TER_MTX_v2.xlsx",data_only=True).active
W=np.array([11.8,12.36,12.8,13.3]); DL=np.array([161,179,197,217.0])
FIELDS=[int(ws.cell(2,c).value.split("_")[-1]) for c in range(2,15)]
WAF={"6IS0001":3,"6IS0002":15,"6IS0003":27}
D={(w,f):np.array([ws.cell(r0+i,2+j).value for i in range(8)],float) for w,r0 in WAF.items() for j,f in enumerate(FIELDS)}
POS={f:(2 if f<5 else 1 if f<10 else 0, f%5) for f in range(15)}
FAM={"width":slice(0,4),"dL":slice(4,8)}
