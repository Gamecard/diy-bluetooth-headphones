# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
import json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
k=json.load(open("kurve.json"))+json.load(open("kurve2.json"))[2:]
k=[x for x in k if not x[0].startswith("Paar 0,16 mm, koplanar 0,2, Dielektrikum") and "Wiederholung" not in x[0]]
fig,ax=plt.subplots(figsize=(10,6.5))
n=[x[0] for x in k][::-1]; z=[x[1] for x in k][::-1]
col=["#1f77b4" if "Paar" in a else "#ff7f0e" for a in n]
ax.barh(n,z,color=col); ax.axvspan(76.5,103.5,color="g",alpha=.15,label="USB 90 Ohm +-15 %")
for i,v in enumerate(z): ax.text(v+1,i,f"{v:.0f}",va="center",fontsize=8)
ax.set_xlabel("Impedanz [Ohm]  (Paar: differenziell; Einzelleiter: gegen Masse, nicht mit 90 Ohm vergleichbar)"); ax.tick_params(axis="y",labelsize=7)
ax.set_title("USB_DP/DN Platine R: 0,15 mm Leiterbahn, 1,6-mm-2-Lagen-Platine (h 1,51 mm, er 4,5), Loetstopplack"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig("impedanz.png",dpi=120)
