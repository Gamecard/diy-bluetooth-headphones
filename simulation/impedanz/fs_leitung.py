# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Full-Speed-USB (12 Mbit/s): Leitung J9 -> Modul als verlustfreie Leitungsstuecke in ngspice (D+ allein, gegen GND).
Stueckelung aus samples.json (geo.py): Abschnitte mit Abstand zum Partner <= 0,2 mm (Odd-Mode-Z) und der Rest (Einzelleiter-Z).
Treiber = Host (A: 36 Ohm, 0..3,3 V, Flanke 4 ns = schnellster erlaubter FS-Wert / 20 ns), Kabel 90 Ohm 1 m (A: 5 ns), Empfaenger = Modul (A: 10 pF)."""
import json, subprocess, numpy as np, collections, os
S=json.load(open("samples.json"))
L=collections.defaultdict(float)
for n,lay,x,y,w,g,unt in S:
    if n=="USB_DP": L["eng" if (g is not None and g<=0.2) else "frei"]+=0.25
print("Laenge D+ eng/frei [mm]:",dict(L))
C0=3e8
DL=abs(129.0-111.4)   # Entwurf 7 (Entwurf 6: 6,9 mm); Laengen aus geo.py
def td(mm,ee=3.0): return mm*1e-3*np.sqrt(ee)/C0
def netz(zeng,zfrei,tr,name,lf=1.0,ref=False):
    return f"""* FS-Leitung
Vq q 0 PWL(0 0 5n 0 {5e-9+tr:.3g} 3.3 200n 3.3)
Rd q a 36
T1 a 0 b 0 Z0=90 TD=5n
{'Rcon b d 1m' if ref else (f"T2 b 0 c 0 Z0={zeng} TD={td(L['eng']):.4g}\nT3 c 0 d 0 Z0={zfrei} TD={td(L['frei']):.4g}" if L['eng']>0.01 else f"T3 b 0 d 0 Z0={zfrei} TD={td(L['frei']):.4g}")}
Cin d 0 10p
Rpu d vdd 1.5k
Vdd vdd 0 3.3
.tran 20p 150n
.control
run
wrdata {name}.dat v(d) v(b)
.endc
.end
"""
res=[]
for tag,ze,zf in (("Referenz: Modul direkt am Kabel (keine Platinenbahn)",90,90),("mit Kupferguss neben der Bahn (59/88 Ohm)",59,88),("ohne Kupferguss (63/142 Ohm)",63,142)):
    for tr in (4e-9,20e-9):
        n="fs_x"; open(n+".cir","w").write(netz(ze,zf,tr,n,ref=tag.startswith('Referenz'))); subprocess.run(["ngspice","-b",n+".cir"],capture_output=True)
        d=np.loadtxt(n+".dat",skiprows=1); t=d[:,0]; v=d[:,1]
        m=t>5e-9; vmax=v[m].max(); vend=v[t>140e-9].mean(); vmin_after=v[(t>5e-9+tr+5e-9)].min()
        res.append((tag,tr*1e9,float(vmax),float(vend),float(vmin_after)))
        print("%-45s Flanke %2.0f ns: Empfaenger max %.2f V (Endwert %.2f V, Ueberschwingen %+.0f %%), min nach Flanke %.2f V"%(tag,tr*1e9,vmax,vend,(vmax/vend-1)*100,vmin_after),flush=True)
for e in ("dat","cir"): os.remove("fs_x."+e)
json.dump(res,open("fs_leitung.json","w"),ensure_ascii=False)
dly=td(L['eng']+L['frei'])
print("Laufzeit D+ ca. %.2f ns, Flanke min. 4 ns -> Laufzeit/Flanke = %.2f; Laengenunterschied DP/DN %.1f mm = %.0f ps (Bitzeit 83,3 ns)"%(dly*1e9,dly/4e-9,DL,td(DL)*1e12))
