# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""USB_DP/USB_DN auf Platine R: Segmente, Lagen, Breiten, Abstand Paar, Bezugsflaeche darunter (nur lesen)."""
import os, pcbnew, collections, math, json, sys
PCB=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","pcb","kopfhoerer_R.kicad_pcb")
b=pcbnew.LoadBoard(PCB); mm=pcbnew.ToMM
segs=collections.defaultdict(list); vias=collections.defaultdict(list)
for t in b.GetTracks():
    n=t.GetNetname()
    if n not in ("USB_DP","USB_DN"): continue
    if type(t).__name__=="PCB_VIA": vias[n].append((mm(t.GetPosition().x),mm(t.GetPosition().y),mm(t.GetDrillValue()),mm(t.GetWidth(0)))); continue
    segs[n].append(t)
def dps(p,a,c):
    ax,ay=a;cx,cy=c;px,py=p;dx,dy=cx-ax,cy-ay;L=dx*dx+dy*dy
    u=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L));return math.hypot(px-ax-u*dx,py-ay-u*dy)
def xy(p): return (mm(p.x),mm(p.y))
# Zonen mit Fuellung
zones=[z for z in b.Zones() if z.GetNetname()=="GND"]
def unter(layer,x,y):
    """True, wenn auf der Gegenlage (andere Kupferlage) an (x,y) GND-Kupfer gefuellt ist."""
    other=pcbnew.B_Cu if layer==pcbnew.F_Cu else pcbnew.F_Cu
    for z in zones:
        if other in z.GetLayerSet().Seq() and z.HitTestFilledArea(other,pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))): return True
    return False
def gleich(layer,x,y):
    for z in zones:
        if layer in z.GetLayerSet().Seq() and z.HitTestFilledArea(layer,pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y))): return True
    return False
res=collections.defaultdict(float); gaps=collections.defaultdict(float); ref=collections.defaultdict(float); lagen=collections.defaultdict(float)
laenge=collections.defaultdict(float); samples=[]
for n,ts in segs.items():
    p="USB_DN" if n=="USB_DP" else "USB_DP"
    for t in ts:
        a,c=xy(t.GetStart()),xy(t.GetEnd()); L=math.hypot(c[0]-a[0],c[1]-a[1])
        if L<0.01: continue
        laenge[n]+=L; lay=t.GetLayer(); lagen[(n,b.GetLayerName(lay))]+=L
        # entlang des Segments in 0,25-mm-Schritten abtasten
        k=max(1,int(L/0.25))
        for i in range(k):
            f=(i+0.5)/k; m=(a[0]+(c[0]-a[0])*f,a[1]+(c[1]-a[1])*f); d=L/k
            dm=min([dps(m,xy(u.GetStart()),xy(u.GetEnd()))-mm(u.GetWidth())/2 for u in segs[p] if u.GetLayer()==lay]+[99])-mm(t.GetWidth())/2
            g=round(dm,2) if dm<3 else None
            gaps[(n,g)]+=d
            ref[(n,"unten GND" if unter(lay,*m) else "unten KEINE")]+=d
            ref[(n,"seitlich GND-Fuellung am Leiter" if gleich(lay,m[0]+0.0,m[1]+0.0) else "Leiter nicht in Fuellung")]+=0  # Platzhalter
            samples.append((n,b.GetLayerName(lay),m[0],m[1],mm(t.GetWidth()),g,unter(lay,*m)))
print("Laenge je Netz (mm, nur Leiterbahnstuecke):",{k:round(v,1) for k,v in laenge.items()})
print("Lagen:",{k:round(v,1) for k,v in lagen.items()})
print("Vias:",{k:len(v) for k,v in vias.items()}, dict(vias))
print("Abstand zum Partner (Kante-Kante, mm; None = >3 mm / kein Partner auf der Lage):")
for k in sorted(gaps,key=str): print("  ",k,round(gaps[k],1))
print("Bezugsflaeche auf der Gegenlage:")
for k in sorted(ref,key=str):
    if ref[k]>0: print("  ",k,round(ref[k],1))
bw=collections.Counter(); 
for s in samples: bw[(s[0],s[1],s[4])]+=0.25
print("Breiten:",dict(bw))
json.dump(samples,open("samples.json","w"))
# Pads/Anschluesse
for p in b.GetPads():
    if p.GetNetname() in ("USB_DP","USB_DN"): print("Pad",p.GetNetname(),p.GetParentFootprint().GetReference(),p.GetNumber(),[round(mm(v),2) for v in (p.GetPosition().x,p.GetPosition().y)],b.GetLayerName(p.GetLayer()))
