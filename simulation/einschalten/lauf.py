# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Szenarien nacheinander rechnen (kein Parallelbetrieb), Kennzahlen -> ergebnis.json und ergebnis.txt"""
import json, sys, itertools
from modell import *
R={}
def first(t,x,th,after=0.0,rising=True):
    m=(t>=after)&((x>=th) if rising else (x<=th)); return float(t[m][0]) if m.any() else float('nan')
def run(n,**kw):
    rc,err=lauf(n,**kw)
    if rc or err: print("FEHLER",n,rc,err); 
    return lade(n)
out=[]
def p(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); out.append(s)

# ---- S1: nur R einstecken, Akku leer / mittel / voll, VSYS wird von der MCU nach 20 ms abgeschaltet
for tag,voc in (("leer",3.0),("mitte",3.9),("voll",4.4)):
    n=f"s1_R_{tag}"; t,v=run(n,ton_r=5e-3,voc=voc,tend=0.06,vsys_off_t=0.02)
    m=(t>0.03); d=v["lv"]-v["co"]
    p(f"S1 R {tag} (Voc {voc} V): VBUS_R nach 5 ms {v['vr'][np.searchsorted(t,0.0065)]:.3f} V | Lader aktiv ab {1e3*(first(t,v['act'],0.5)-5e-3):.2f} ms nach Einstecken | "
      f"stationaer: J9 {v['vr'][m].mean():.3f} V, U8-Ausgang {v['lv'][m].mean():.3f} V, OUT {v['co'][m].mean():.3f} V, VIN-VOUT {d[m].mean()*1e3:.0f} mV, I_ch {v['ic'][m].mean()*1e3:.1f} mA, "
      f"I_USB {v['ihr'][m].mean()*1e3:.0f} mA, VAMP {v['vamp'][m].mean():.3f} V, VCHG {v['vchg'][m].mean():.3f} V, Pverlust Lader {(d[m]*v['ic'][m]).mean()*1e3:.0f} mW, Ladestrom-Max {v['ic'].max()*1e3:.0f} mA")
    # VAMP-Verlauf beim Wechsel von Akku auf USB: kleinster Wert im Fenster 4..12 ms
    w=(t>0.0045)&(t<0.012); p(f"   VAMP min im Einsteckfenster {v['vamp'][w].min():.3f} V (vor Einstecken {v['vamp'][np.searchsorted(t,0.004)]:.3f} V)")
# ---- S2: Ladereserve (Rechenraster): Quelle x Akkuspannung, nur R bzw. nur L
tab=[]
for pfad in ("R","L"):
    for vh in (4.75,5.0,5.25):
        for voc in (3.0,3.6,4.2,4.4,4.5,4.6):
            kw=dict(tend=0.04,voc=voc,vhr=vh,vhl=vh,vsys_off_t=0.0,vsys_on_t=0.0)
            if pfad=="R": kw["ton_r"]=1e-3
            else: kw["ton_l"]=1e-3
            n=f"s2_{pfad}_{vh}_{voc}"; t,v=run(n,**kw); m=t>0.03; d=(v["lv"]-v["co"])[m].mean()
            tab.append((pfad,vh,voc,float(d),float(v["ic"][m].mean()),float(v["act"][m].mean()),float(v["lv"][m].mean()),float(v["co"][m].mean()),float(v["vbat"][m].mean())))
            os.remove(f"{n}.dat"); os.remove(f"{n}.cir"); os.remove(f"{n}.log")
json.dump(tab,open("s2_reserve.json","w"))
p("S2 Ladereserve (Pfad, Quelle[V], Akku Voc[V] -> VIN-VOUT [mV], Ladestrom [mA], Lader aktiv, Zellenklemme Q4-Seite VBAT [V]); Annahme: gleichzeitig Modul aus VCHG (R) 40 mA + Verstaerker 15 mA")
for r in tab: p("   %s %.2f %.1f -> %4.0f mV  %5.1f mA  aktiv %.0f  VBAT %.3f"%(r[0],r[1],r[2],r[3]*1e3,r[4]*1e3,r[5],r[8]))
# ---- S3: nur links einstecken (VBUS_R-Netz muss tot bleiben), VSYS an -> aus nach 20 ms
t,v=run("s3_L_nur",ton_l=5e-3,voc=3.9,tend=0.06,vsys_off_t=0.02)
p(f"S3 nur L: VBUS_L {v['vl'][-1]:.3f} V, LADER_VIN {v['lv'][-1]:.3f} V, VBUS_R-Netz (U8-VIN1) {v['u1'][-1]*1e3:.0f} mV, VBUS_R an J9 {v['vr'][-1]*1e3:.1f} mV, PR1 {v['pr1'][-1]*1e3:.0f} mV, "
  f"Lader {v['ic'][-1]*1e3:.0f} mA, GND-Anhebung L {v['gl'][-1]*1e3:.1f} mV")
# ---- S4: L steckt (lade), R kommt dazu (40 ms), R wird gezogen (120 ms), dann L gezogen (180 ms); Umschaltpause tbbm variiert
p("S4 Umschalten U8 (L steckt, R kommt/geht): tBBM [us] -> LADER_VIN-Minimum beim Zuschalten R | Ladestrom-Minimum | Lader-Unterbrechung [us] | LADER_VIN-Min beim Ziehen R | Unterbrechung [us]")
s4=[]
for tb in (2e-6,5e-6,8e-6,10e-6,25e-6,50e-6):
    n="s4x"; t,v=run(n,ton_l=5e-3,toff_l=0.18,ton_r=0.04,toff_r=0.12,voc=3.9,tend=0.2,vsys_off_t=0.0,vsys_on_t=0.0,tmax=1e-6,tbbm=tb)
    def unt(a,b):
        m=(t>=a)&(t<=b); z=(v["act"][m]<0.5); return float(np.sum(np.diff(t[m],prepend=t[m][0])[z]))*1e6
    w1=(t>=0.039)&(t<=0.045); w2=(t>=0.119)&(t<=0.16)
    s4.append((tb*1e6,float(v["lv"][w1].min()),float(v["ic"][w1].min()),unt(0.039,0.045),float(v["lv"][w2].min()),unt(0.119,0.16)))
    p("   tBBM %4.0f us -> %.3f V | %3.0f mA | %6.0f us | %.3f V | %6.0f us"%(tb*1e6,s4[-1][1],s4[-1][2]*1e3,s4[-1][3],s4[-1][4],s4[-1][5]))
    if tb==8e-6: os.replace("s4x.dat","s4_beide.dat"); os.replace("s4x.cir","s4_beide.cir")
    else: os.remove("s4x.dat"); os.remove("s4x.cir")
    os.remove("s4x.log")
json.dump(s4,open("s4_bbm.json","w"))
t,v=lade("s4_beide")
p(f"S4 (8 us = TPS2116-Datenblatt tSW bei 5 V): R kommt dazu: U8 waehlt VIN1 ab {1e3*first(t,v['ls1'],0.5,after=0.039):.2f} ms (VBUS_R erreicht bei 1-ms-Rampe die Schwelle = PR1-Schwelle, Entwurf 7: ca. 4,3 V); R gezogen: VBUS_R-Netz an U8 faellt unter {1.0-0.05:.2f} V PR1 nach {1e3*(first(t,v['ls1'],0.5,after=0.12,rising=False)-0.12):.2f} ms")
# ---- S5: nur R steckt, wird gezogen (60 ms); MCU schaltet VSYS erst 100 ms nach dem Ziehen ein
t,v=run("s5_R_ziehen",ton_r=5e-3,toff_r=0.06,voc=3.6,tend=0.3,vsys_off_t=1e9,vsys_on_t=0.16)
t0=0.06; p(f"S5 R gezogen (VSYS aus bis 160 ms, danach MCU schaltet ein): VAMP < 2,5 V nach {1e3*(first(t,v['vamp'],2.5,after=t0,rising=False)-t0):.2f} ms, VCHG < 3,0 V (Modul) nach {1e3*(first(t,v['vchg'],3.0,after=t0,rising=False)-t0):.2f} ms; "
  f"ab VSYS-Einschalten steigt VAMP wieder bis {v['vamp'][t>0.2].min():.3f} V (Mindestwert danach)")
# ---- S6: Akkubetrieb ohne USB: VAMP, VBAT, 3V0 gegen Akkuspannung und Verstaerkerstrom
p("S6 Akkubetrieb, kein USB (VSYS an): Voc | Iamp | VBAT | VSYS | VAMP | VAMP-Rest ueber 2,5 V (Verstaerker-Minimum) | LDO-Dropout-Abschaetzung (205 mV bei 200 mA, linear)")
s6=[]
for voc in (3.0,3.15,3.6,4.3,4.5):
    for ia in (0.004,0.015,0.040,0.080):
        n="s6x"; t,v=run(n,voc=voc,iamp=ia,tend=0.02,vsys_on_t=-1,vsys_off_t=1e9)
        va=float(v["vamp"][-1]); vb=float(v["vbat"][-1]); vs=float(v["vsys"][-1])
        s6.append((voc,ia,vb,vs,va)); p("   Voc %.2f  Iamp %2.0f mA  VBAT %.3f  VSYS %.3f  VAMP %.3f  Reserve %.0f mV  V3V0 %.3f"%(voc,ia*1e3,vb,vs,va,(va-2.5)*1e3,min(3.0,vb-0.205*0.003/0.2)))
        for e in ("dat","cir","log"): os.remove(f"{n}.{e}")
json.dump(s6,open("s6_vamp.json","w"))
# Modul-Spitze 150 mA (A: RF-Burst) bei leerem Akku
t,v=run("s6_peak",voc=3.0,iamp=0.04,i_bm=0.185,tend=0.02,vsys_on_t=-1,vsys_off_t=1e9)
p(f"S6b Leer (Voc 3,0), Modulspitze 150 mA + Verstaerker 40 mA + Rest: VBAT {v['vbat'][-1]:.3f} V, VSYS {v['vsys'][-1]:.3f} V (Modul-Pin 33), VAMP {v['vamp'][-1]:.3f} V")
for e in ("dat","cir","log"): os.remove(f"s6x.{e}") if os.path.exists(f"s6x.{e}") else None
# ---- S9: Ruhestand: kein USB, VSYS an/aus -> was steht auf VBUS_R (Leckstrom D5)?
for vs_on in (True,False):
    t,v=run("s9",voc=4.3,tend=1.0,tmax=1e-4,vsys_on_t=-1 if vs_on else 0.0,vsys_off_t=1e9 if vs_on else 0.0)
    p(f"S9 kein USB, VSYS {'an' if vs_on else 'aus'}: VAMP {v['vamp'][-1]:.3f} V, Leck auf VBUS_R an J9 {v['vr'][-1]*1e3:.1f} mV, VCHG {v['vchg'][-1]*1e3:.1f} mV, Akkustrom ohne Last-Anteile (Leck D5 {(v['vamp'][-1]-v['vr'][-1])/400e3*1e6:.1f} uA)")
# ---- S7: Hotplug: Kontakt schliesst in 0,2 us auf 5,25 V; Entwurf 7 (Daempfung C28/R46, R47 vor VCHG, R48 vor D5, C29/R49 links)
OLD=dict(cd_r=0.0,cd_l=0.0,rlb=5e-3,rd5=1e-3)     # Entwurf 6 zum Vergleich
p("S7 Hotplug: Kontakt schliesst in 0,2 us auf 5,25 V (schlimmster Fall), TVS SMF5.0A als VBR 6,7 V / 0,12 Ohm. Spalten: Kabel L [uH], R [Ohm] -> Spitze J9 | VCHG (Modul: Standard-Max 5,75 V) | VAMP (TPA6130A2 abs. max 6,0 V) | U8-VIN1 (TPS2116 abs. max 6,0 V) | LADER_VIN")
s7=[]; s7o=[]
for tag,kw0,lst in (("Entwurf 7",{},s7),("Entwurf 6 (ohne Daempfung)",OLD,s7o)):
    p("  "+tag+" (Stecker rechts):")
    for lq in (0.3e-6,1e-6,2e-6):
        for rq in (0.1,0.2,0.4):
            n="s7x"; t,v=run(n,ton_r=0.1e-3,tr=1e-9,tsw=0.2e-6,vhr=5.25,voc=3.6,lq=lq,rq=rq,tend=1.5e-3,tmax=0.2e-6,vsys_off_t=0.0,vsys_on_t=0.0,**kw0)
            lst.append((lq,rq,float(v["vr"].max()),float(v["vchg"].max()),float(v["vamp"].max()),float(v["u1"].max()),float(v["lv"].max())))
            p("   L %.1f  R %.1f -> %.2f | %.2f | %.2f | %.2f | %.2f V"%(lq*1e6,rq,*lst[-1][2:]))
            if tag=="Entwurf 7" and (lq,rq)==(1e-6,0.2): os.replace("s7x.dat","s7_hotplug.dat"); os.replace("s7x.cir","s7_hotplug.cir")
            else:
                for e in ("dat","cir"): os.remove(f"{n}.{e}")
            os.path.exists(f"{n}.log") and os.remove(f"{n}.log")
    p("  %s Maximum ueber alle 9 Faelle: J9 %.2f | VCHG %.2f | VAMP %.2f | U8-VIN1 %.2f | LADER_VIN %.2f V"%((tag,)+tuple(max(r[i] for r in lst) for i in range(2,7))))
p("  Stecker links (VBUS_L-Netz | LADER_VIN | U8-VIN2), Maximum ueber 9 Faelle:")
for tag,kw0 in (("Entwurf 7",{}),("Entwurf 6 (ohne Daempfung)",OLD)):
    mx=[0,0]
    for lq in (0.3e-6,1e-6,2e-6):
        for rq in (0.1,0.2,0.4):
            n="s7y"; t,v=run(n,ton_l=0.1e-3,tr=1e-9,tsw=0.2e-6,vhl=5.25,voc=3.6,lq=lq,rq=rq,tend=1.5e-3,tmax=0.2e-6,vsys_off_t=0.0,vsys_on_t=0.0,**kw0)
            mx=[max(mx[0],float(v["vl"].max())),max(mx[1],float(v["lv"].max()))]
            for e in ("dat","cir","log"): os.path.exists(f"{n}.{e}") and os.remove(f"{n}.{e}")
    p("   %s: VBUS_L %.2f V | LADER_VIN %.2f V"%(tag,*mx))
json.dump(dict(neu=s7,alt=s7o),open("s7_hotplug.json","w"))
open("ergebnis.txt","w").write("\n".join(out)+"\n")
