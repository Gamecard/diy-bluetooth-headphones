# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Impedanz USB_DP/DN (Platine R): Faelle rechnen, Ergebnis -> kurve.json. Ein Prozess, nacheinander (Speicher schonen)."""
import json, sys
from feld import Z
W=0.15   # Leiterbreite laut .kicad_pcb (alle Segmente 0,15 mm)
F=[ # Name, Breite, Abstand (None=Einzel), Optionen
 ("Paar 0,16 mm Abstand, nur Platte darunter",      W,0.16,{}),
 ("Paar 0,16 mm, GND-Flaeche koplanar 0,2 mm",       W,0.16,dict(cg=0.2)),
 ("Paar 0,93 mm, nur Platte darunter",               W,0.93,{}),
 ("Paar 0,93 mm, GND koplanar 0,2 mm",               W,0.93,dict(cg=0.2)),
 ("Einzelleiter (Partner weit), nur Platte",         W,None,{}),
 ("Einzelleiter, GND koplanar 0,2 mm",               W,None,dict(cg=0.2)),
 ("Einzelleiter, GND koplanar 0,6 mm",               W,None,dict(cg=0.6)),
 ("Paar 0,16 mm, koplanar 0,2, Luecke in Platte (Platte 1,5 mm tiefer)", W,0.16,dict(cg=0.2,ext=1.5)),
 ("Einzelleiter, koplanar 0,2, Luecke in Platte (1,5 mm tiefer)",        W,None,dict(cg=0.2,ext=1.5)),
 ("Paar 0,16 mm, koplanar 0,2, er 4,2",              W,0.16,dict(cg=0.2,er=4.2)),
 ("Paar 0,16 mm, koplanar 0,2, er 4,8",              W,0.16,dict(cg=0.2,er=4.8)),
 ("Paar 0,16 mm, koplanar 0,2, Breite 0,13 (Aetzung)",0.13,0.16+0.02,dict(cg=0.2+0.01)),
 ("Paar 0,16 mm, koplanar 0,2, Dielektrikum 1,45",   W,0.16,dict(cg=0.2,h=1.45)),
]
if __name__=="__main__":
    out=[]
    for n,w,s,o in F:
        z,e=Z(w,s,**o); out.append((n,round(float(z),1),round(float(e),2)))
        print("%-75s %6.1f Ohm  eeff %.2f"%(n,z,e),flush=True)
        json.dump(out,open("kurve.json","w"),ensure_ascii=False,indent=1)
