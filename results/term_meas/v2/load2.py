import numpy as np, openpyxl
ws=openpyxl.load_workbook("RES_MTX_v2.xlsx",data_only=True).active
F=["0","2","5","7","8","10","14"]
D={}  # (wafer, field, current) -> 15 values
for w,r0 in (("6LS0005",3),("6LS0004",21),("6LS0001",39)):
    for j,f in enumerate(F): D[(w,f,"100" if w=="6LS0001" else "10")]=np.array([ws.cell(r0+i,3+j).value for i in range(15)],float)
for col,f in ((11,"7"),(12,"5")): D[("6LS0005",f,"100")]=np.array([ws.cell(3+i,col).value for i in range(15)],float)
g=openpyxl.load_workbook("../RES_MTX.xlsx",data_only=True).active
L,Ws,Wg=np.array([[g.cell(r,c).value for c in (2,3,4)] for r in range(62,77)]).T
