# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Widerstandsnetz aus den Platinen (Bahnen, Vias, Flaechen, Pads) -> Spannungsabfall der Leistungsnetze bei den angenommenen Stroemen.
Ergebnis: ergebnis.txt, werte.json"""
import model, numpy as np, math, json
from model import Net
out=[]; W={}
def p(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); out.append(s)
def pn(net,ref,nums=None):
    r=[nd[0] for (rf,nm),nd in net.padnodes.items() if rf==ref and (nums is None or nm in nums)]
    assert r,(net.name,ref,nums); return r
def versorgung(B,name,srcs,loads,tag,Iquelle=None):
    """srcs [(label,nodes)], loads [(label,nodes,I)]; Quelle liefert die Summe. Abfall Quelle -> Last in mV, Pfadwiderstand in mOhm."""
    model.load(B); net=Net(name)
    srcs=[(l,pn(net,r,nums)) for l,r,nums in srcs]
    ld=[(l,pn(net,r,nums),I) for l,r,nums,I in loads]
    It=sum(I for _,_,I in ld)
    inj=[(n,It/len(srcs)) for _,n in srcs]+[(n,-I) for _,n,I in ld]
    net.solve(inj)
    vs=np.mean([np.mean([net.V(k) for k in n]) for _,n in srcs])
    p(f"{tag} [{B}:{name}] (Gleichungssystem {net.it} Schritte, Restfehler {net.res:.1e})")
    for l,nodes,I in ld:
        d=(vs-np.mean([net.V(k) for k in nodes]))*1e3
        p(f"   {l:<22} {I*1e3:6.0f} mA  Abfall {d:6.2f} mV" + (f"  = {d/I:4.0f} mOhm (Einzelpfad)" if len(ld)==1 and I>0 else ""))
        W[f"{tag}|{l}"]=(I,d)
    return net
def laenge(B,name):
    model.load(B); d=model.D[name]; import collections
    L=collections.Counter()
    for (lay,x1,y1,x2,y2,w) in d["tracks"]: L[round(w,3)]+=math.hypot(x2-x1,y2-y1)
    return dict(L)
# ---------------- R ----------------
p("== Platine R (Annahmen: Strom siehe ERGEBNISSE.md; 35-um-Kupfer, 18-um-Hülsen)")
versorgung("R","VBUS_R",[("J9 (4 VBUS-Pads)","J9",["A4","A9","B4","B9"])],[("J7.7 -> Kabel/Lader",'J7',['7'],0.080)],"Ladeweg J9 -> J7.7 allein")
versorgung("R","VBUS_R",[("J9 (4 VBUS-Pads)","J9",["A4","A9","B4","B9"])],
   [("J7.7 -> Kabel/Lader",'J7',['7'],0.080),("LB1.1 -> Modul VCHG",'LB1',['1'],0.030),("R48.1 -> Verstaerker (D5)",'R48',['1'],0.015)],"USB-rechts-Betrieb")
versorgung("R","BT_VCHG",[("R47.2","R47",["2"])],[("U1.39 VCHG","U1",["39"],0.030),("C25.1 (strom-los)","C25",["1"],1e-9)],"VCHG")
versorgung("R","VBAT",[("Q4.2 (hinter Q4)","Q4",["2"])],[("U6.1 Schalter","U6",["1"],0.225),("U4.1+3 LDO","U4",["1","3"],0.003)],"Akku-Spitze (Modul 185 mA + Verst. 40 mA)")
versorgung("R","VBAT",[("J7.3 Ladeader","J7",["3"])],[("Q4.2 Akkuseite","Q4",["2"],0.080)],"Ladestrom 80 mA")
versorgung("R","VSYS",[("U6.6","U6",["6"])],[("U1.33 Modul","U1",["33"],0.185),("D4.2 Verstaerker","D4",["2"],0.040)],"VSYS-Spitze")
versorgung("R","VAMP",[("D5.1 / D4.1","D5",["1"]),],[("U2.12","U2",["12"],0.040),("U2.20","U2",["20"],0.040)],"VAMP Verstaerker 80 mA")
# GND R
def gnd(B,srcs,loads,tag):
    model.load(B); g=Net("GND")
    ex=[]; inj=[]
    for l,r,nums,I in loads: inj.append((pn(g,r,nums),I))
    s=[(l,pn(g,r,nums)) for l,r,nums in srcs]
    It=sum(I for *_,I in loads)
    for l,nd in s: inj.append((nd,-It/len(s)))
    g.solve(inj); vs=np.mean([np.mean([g.V(k) for k in nd]) for _,nd in s])
    p(f"{tag} [{B}:GND] ({g.it} Schritte, Restfehler {g.res:.1e})")
    for l,r,nums,I in loads:
        d=(np.mean([g.V(k) for k in pn(g,r,nums)])-vs)*1e3
        p(f"   {l:<22} {I*1e3:6.0f} mA  Anhebung {d:6.2f} mV" + (f"  = {d/I:4.0f} mOhm (Einzelpfad)" if len(loads)==1 and I>0 else "")); W[f"{tag}|{l}"]=(I,d)
gnd("R",[("J2 Akku-Minus","J2",["2"])],[("U1 Modul","U1",None,0.185),("U2 Verstaerker","U2",None,0.040),("U4 LDO","U4",["2"],0.003)],"Akku-Spitze GND")
gnd("R",[("J9 GND","J9",None)],[("J2 Akku-Minus (Ladestrom)","J2",["2"],0.080),("U1 Modul","U1",None,0.030),("U2 Verstaerker","U2",None,0.015)],"USB rechts GND")
gnd("R",[("J7.4 Kabel","J7",None)],[("J2 Akku-Minus (Ladestrom)","J2",["2"],0.080)],"USB links GND (Rueckweg ueber Ader 4)")
# ---------------- L ----------------
p("== Platine L")
versorgung("L","VBUS_R",[("J6.7","J6",["7"])],[("U8.3+5 VIN1","U8",["3","5"],0.080)],"VBUS_R auf L")
versorgung("L","VBUS_L",[("J1 (4 VBUS-Pads)","J1",["A4","A9","B4","B9"])],[("U8.6 VIN2","U8",["6"],0.080)],"VBUS_L")
versorgung("L","LADER_VIN",[("U8.2+7","U8",["2","7"])],[("U5.1 VIN","U5",["1"],0.081)],"LADER_VIN")
versorgung("L","VBAT_LADE",[("U5.8 OUT","U5",["8"])],[("J6.3 Kabel","J6",["3"],0.080)],"VBAT_LADE")
gnd("L",[("J1 GND","J1",None)],[("J6.4 Kabel","J6",["4"],0.080)],"USB links GND L")
gnd("L",[("J6.4 Kabel","J6",["4"])],[("U5 GND","U5",None,0.001),("U8 GND","U8",None,0.0001)],"USB rechts GND L (nur Ruhestrom)")
# Summen
p("== Ladeweg gesamt bei 80 mA (Abfaelle aus den Netzen, ohne Kabel/U8/Q4)")
ein=[W["Ladeweg J9 -> J7.7 allein|J7.7 -> Kabel/Lader"][1],W["VBUS_R auf L|U8.3+5 VIN1"][1],W["LADER_VIN|U5.1 VIN"][1],W["VBAT_LADE|J6.3 Kabel"][1],W["Ladestrom 80 mA|Q4.2 Akkuseite"][1]]
p(f"   Einzelpfade: J9->J7 {ein[0]:.1f} + J6->U8 {ein[1]:.1f} + LADER_VIN {ein[2]:.1f} + VBAT_LADE {ein[3]:.1f} + J7->Q4 {ein[4]:.1f} = {sum(ein):.1f} mV bei 80 mA (Leiterbahnen, ohne Kabel/U8/Q4)")
json.dump({k:v for k,v in W.items()},open("werte.json","w"))
open("ergebnis.txt","w").write("\n".join(out)+"\n")
