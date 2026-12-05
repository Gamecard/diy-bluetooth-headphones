# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Abstand der naechsten GND-Fuellung auf derselben Lage neben USB_DP/DN (senkrecht zur Leiterbahn gemessen) -> Histogramm."""
import os, pcbnew, json, math, collections
b=pcbnew.LoadBoard(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","pcb","kopfhoerer_R.kicad_pcb")); mm=pcbnew.ToMM
Z=[z for z in b.Zones() if z.GetNetname()=="GND"]
def gnd(layer,x,y):
    p=pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))
    return any(layer in z.GetLayerSet().Seq() and z.HitTestFilledArea(layer,p) for z in Z)
segs=[t for t in b.GetTracks() if type(t).__name__!="PCB_VIA" and t.GetNetname() in("USB_DP","USB_DN")]
H=collections.Counter(); tot=collections.Counter()
for t in segs:
    a=(mm(t.GetStart().x),mm(t.GetStart().y)); c=(mm(t.GetEnd().x),mm(t.GetEnd().y)); L=math.hypot(c[0]-a[0],c[1]-a[1])
    if L<0.01: continue
    ux,uy=(c[0]-a[0])/L,(c[1]-a[1])/L; nx,ny=-uy,ux; w=mm(t.GetWidth()); lay=t.GetLayer()
    k=max(1,int(L/0.5))
    for i in range(k):
        f=(i+.5)/k; m=(a[0]+(c[0]-a[0])*f,a[1]+(c[1]-a[1])*f)
        res=[]
        for sg in (1,-1):
            dd=None
            for d in [x*0.05 for x in range(1,41)]:  # bis 2 mm
                if gnd(lay,m[0]+sg*nx*(w/2+d),m[1]+sg*ny*(w/2+d)): dd=round(d,2); break
            res.append(dd)
        key=tuple(("kein" if r is None else (round(r,1) if r<0.8 else (">0,8"))) for r in res)
        H[(b.GetLayerName(lay),)+tuple(sorted(key,key=str))]+=L/k
        tot[b.GetLayerName(lay)]+=L/k
for k,v in sorted(H.items(),key=lambda kv:-kv[1])[:14]: print(k,round(v,1))
print(dict(tot))
