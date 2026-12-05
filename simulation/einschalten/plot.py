# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, json
from modell import lade, SP
def bild(n,titel,fenster,datei=None):
    t,v=lade(n)
    fig,ax=plt.subplots(3,len(fenster),figsize=(7*len(fenster),9),squeeze=False)
    for j,(a,b) in enumerate(fenster):
        m=(t>=a)&(t<=b); x=t[m]*1e3
        A=ax[0][j]; A.plot(x,v["vr"][m],label="VBUS_R an J9"); A.plot(x,v["vl"][m],label="VBUS_L an J1"); A.plot(x,v["u1"][m],":",label="U8 VIN1 (L)")
        A.plot(x,v["lv"][m],"--",label="LADER_VIN"); A.set_ylabel("Spannung [V]"); A.legend(fontsize=8)
        A=ax[1][j]; A.plot(x,v["vbat"][m],label="VBAT"); A.plot(x,v["co"][m],":",label="Lader OUT"); A.plot(x,v["vamp"][m],label="VAMP"); A.plot(x,v["vsys"][m],label="VSYS"); A.plot(x,v["vchg"][m],"--",label="BT_VCHG")
        A.set_ylabel("Spannung [V]"); A.legend(fontsize=8)
        A=ax[2][j]; A.plot(x,v["ic"][m]*1e3,label="Ladestrom [mA]"); A.plot(x,v["ihr"][m]*1e3,label="Strom USB rechts [mA]"); A.plot(x,v["ihl"][m]*1e3,label="Strom USB links [mA]")
        A.set_ylabel("Strom [mA]"); A.set_xlabel("Zeit [ms]"); A.legend(fontsize=8)
        for r in ax[:,j]: r.grid(alpha=.3)
        ax[0][j].set_title(f"{titel} ({a*1e3:.2f}-{b*1e3:.2f} ms)")
    fig.tight_layout(); fig.savefig((datei or n)+".png",dpi=100); plt.close(fig)
bild("s1_R_leer","S1 USB rechts einstecken, Akku leer",[(0,0.06),(0.004,0.0075)])
bild("s1_R_voll","S1 USB rechts einstecken, Akku voll (4,4 V)",[(0,0.06)])
bild("s3_L_nur","S3 nur USB links",[(0,0.06)])
bild("s4_beide","S4 L steckt, R kommt (40 ms) und geht (120 ms)",[(0,0.2),(0.0395,0.0425),(0.1195,0.1225)])
bild("s5_R_ziehen","S5 USB rechts gezogen (60 ms), VSYS erst 160 ms",[(0,0.3),(0.0595,0.0625)])
bild("s7_hotplug","S7 Hotplug 5,25 V in 20 us (1 uH, 0,2 Ohm)",[(0.0998,0.1198)] if False else [(0,0.0015)]) if __import__("os").path.exists("s7_hotplug.dat") else None
