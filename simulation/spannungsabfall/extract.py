# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Liest Kupfer der Leistungsnetze aus kopfhoerer_{L,R}.kicad_pcb (nur lesen) -> data_{L,R}.pkl."""
import os, pcbnew, pickle, sys
mm=1e-6
NETS={"R":["VBUS_R","VBAT","VSYS","VAMP","BT_VCHG","GND"],"L":["VBUS_R","VBUS_L","LADER_VIN","VBAT_LADE","GND"]}
for B in "RL":
    b=pcbnew.LoadBoard(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","pcb",f"kopfhoerer_{B}.kicad_pcb"))
    LI={pcbnew.F_Cu:0,pcbnew.B_Cu:1}
    bb=b.GetBoardEdgesBoundingBox()
    D={n:{"tracks":[],"vias":[],"pads":[],"zones":[]} for n in NETS[B]}
    D["_bbox"]=(bb.GetX()*mm,bb.GetY()*mm,bb.GetRight()*mm,bb.GetBottom()*mm)
    for t in b.GetTracks():
        n=t.GetNetname()
        if n not in D: continue
        if type(t).__name__=="PCB_VIA":
            p=t.GetPosition(); D[n]["vias"].append((p.x*mm,p.y*mm,t.GetDrillValue()*mm,t.GetWidth(0)*mm))
        else:
            s,e=t.GetStart(),t.GetEnd(); D[n]["tracks"].append((LI[t.GetLayer()],s.x*mm,s.y*mm,e.x*mm,e.y*mm,t.GetWidth()*mm))
    for p in b.GetPads():
        n=p.GetNetname()
        if n not in D: continue
        bx=p.GetBoundingBox(); pos=p.GetPosition()
        ls=[LI[l] for l in p.GetLayerSet().Seq() if l in LI]
        D[n]["pads"].append(dict(ref=p.GetParentFootprint().GetReference(),num=p.GetNumber(),x=pos.x*mm,y=pos.y*mm,
            bb=(bx.GetX()*mm,bx.GetY()*mm,bx.GetRight()*mm,bx.GetBottom()*mm),layers=ls,attr=int(p.GetAttribute()),drill=p.GetDrillSize().x*mm))
    for z in b.Zones():
        n=z.GetNetname()
        if n not in D: continue
        for l in z.GetLayerSet().Seq():
            if l not in LI: continue
            ps=z.GetFilledPolysList(l); polys=[]
            for i in range(ps.OutlineCount()):
                o=ps.Outline(i); out=[(o.CPoint(k).x*mm,o.CPoint(k).y*mm) for k in range(o.PointCount())]
                holes=[]
                for h in range(ps.HoleCount(i)):
                    hh=ps.Hole(i,h); holes.append([(hh.CPoint(k).x*mm,hh.CPoint(k).y*mm) for k in range(hh.PointCount())])
                polys.append((out,holes))
            D[n]["zones"].append((LI[l],polys,z.GetPadConnection()))
    pickle.dump(D,open(f"data_{B}.pkl","wb"))
    print(B,"bbox",[round(v,1) for v in D["_bbox"]])
    for n in NETS[B]: print("  ",n,"Bahnen",len(D[n]["tracks"]),"Vias",len(D[n]["vias"]),"Pads",len(D[n]["pads"]),"Zonen",[(z[0],len(z[1])) for z in D[n]["zones"]])
