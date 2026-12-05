# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Zusatzfaelle: Empfindlichkeit gegen Plattenabstand / Luecke ohne koplanare Masse -> kurve2.json"""
import json
from feld import Z
F=[("Paar 0,16 mm, nur Platte, h 1,51 (Wiederholung)",0.15,0.16,{}),
   ("Paar 0,16 mm, nur Platte, h 1,00 (Probe der Empfindlichkeit)",0.15,0.16,dict(h=1.0)),
   ("Paar 0,16 mm, OHNE Platte (Luecke, Platte 3 mm tiefer), ohne koplanar",0.15,0.16,dict(ext=3.0)),
   ("Einzelleiter, OHNE Platte (3 mm tiefer), ohne koplanar",0.15,None,dict(ext=3.0)),
   ("Paar 0,16 mm, Luecke 3 mm tiefer, koplanar 0,2",0.15,0.16,dict(cg=0.2,ext=3.0))]
out=[]
for n,w,s,o in F:
    z,e=Z(w,s,**o); out.append((n,round(float(z),1),round(float(e),2))); print("%-72s %6.1f Ohm eeff %.2f"%(n,z,e),flush=True)
json.dump(out,open("kurve2.json","w"),ensure_ascii=False,indent=1)
