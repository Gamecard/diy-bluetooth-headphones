# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Wo fehlt die GND-Bezugsflaeche unter USB_DP/DN? Gruppiert zusammenhaengende Stellen und nennt, was dort auf der Gegenlage liegt."""
import os, pcbnew, json, math, collections
b=pcbnew.LoadBoard(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","pcb","kopfhoerer_R.kicad_pcb")); mm=pcbnew.ToMM
S=[s for s in json.load(open("samples.json")) if not s[6]]
# Cluster
par=list(range(len(S)))
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
for i in range(len(S)):
    for j in range(i):
        if S[i][0]==S[j][0] and S[i][1]==S[j][1] and math.hypot(S[i][2]-S[j][2],S[i][3]-S[j][3])<0.6: par[f(i)]=f(j)
C=collections.defaultdict(list)
for i,s in enumerate(S): C[f(i)].append(s)
tracks=[t for t in b.GetTracks()]
for k,v in sorted(C.items(), key=lambda kv:-len(kv[1])):
    L=len(v)*0.25
    if L<1.0: continue
    xs=[s[2] for s in v]; ys=[s[3] for s in v]; lay=v[0][1]
    other=pcbnew.B_Cu if lay=="F.Cu" else pcbnew.F_Cu
    nets=collections.Counter()
    for s in v[::2]:
        for t in tracks:
            if t.GetLayer()!=other and type(t).__name__!="PCB_VIA": continue
            p=pcbnew.VECTOR2I(pcbnew.FromMM(s[2]),pcbnew.FromMM(s[3]))
            if type(t).__name__=="PCB_VIA":
                if math.hypot(mm(t.GetPosition().x)-s[2],mm(t.GetPosition().y)-s[3])<0.6: nets["Via "+t.GetNetname()]+=1
            elif t.HitTest(p, pcbnew.FromMM(0.3)): nets[t.GetNetname()]+=1
        for pd in b.GetPads():
            if pd.IsOnLayer(other) and pd.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(s[2]),pcbnew.FromMM(s[3])), pcbnew.FromMM(0.3)): nets["Pad "+pd.GetParentFootprint().GetReference()+" "+pd.GetNetname()]+=1
    print(f"{v[0][0]} {lay} {L:5.1f} mm  x {min(xs):.1f}..{max(xs):.1f}  y {min(ys):.1f}..{max(ys):.1f}  Gegenlage: {dict(nets.most_common(4)) or 'nur Luecke/Aussparung'}")
