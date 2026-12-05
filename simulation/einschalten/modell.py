# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Stromversorgung Kopfhoerer-Platinen L+R (Entwurf 6) -> ngspice-Netzliste + Lauf.
Verhaltensmodelle (gemittelt).
Alles, was nicht aus Schaltplan/Doku stammt, steht in P als ANNAHME (Kommentar 'A:').
Knoten: R-Platine: vr (J9 VBUS_R), vchg (BT_VCHG), vamp (VAMP), vsys, vbat; Kabel; L-Platine: u1 (U8 VIN1), vl (VBUS_L),
lv (LADER_VIN), co (U5 OUT), gl (GND L). GND R = 0."""
import subprocess, os, numpy as np
P0 = dict(
 # --- Quellen (A: USB-Port + Kabel) ---
 vhr=5.0, vhl=5.0,          # A: Quellspannung am Stecker-Ende; USB-Mindestwert am Geraet 4,75 V
 rq=0.20, lq=1.0e-6,        # A: Kabel+Port 0,2 Ohm, 1 uH (1-m-Kabel)
 tr=1e-3, tf=1e-3,          # Flankenzeit beim Einstecken (USB-C-Quelle schaltet VBUS sanft; Hotplug-Fall: 20 us)
 # --- Buegelkabel 7 Adern (aus kabel_belegung.md: AWG 30, ca. 40 cm = ANNAHME dort) ---
 rw=0.135+0.04, lw=0.35e-6, # AWG30 0,338 Ohm/m x 0,4 m = 0,135 Ohm + 2 JST-SH-Kontakte A: 20 mOhm; 0,35 uH A
 # --- Leiterbahnen (aus spannungsabfall/, grob aus Bahnlaenge/Breite; siehe ERGEBNISSE) ---
 r_trk_r=0.113, r_trk_l=0.102, r_bl=0.109, r_br=0.110,   # Entwurf 7 (Entwurf 6: 0.161 / 0.184 / 0.151 / 0.150)
 r_g=0.002,  # aus spannungsabfall/run.py (Netzrechnung, Einzelpfade bei 80 mA)
 # --- Bauteile ---
 u8_ron=0.037, vref=1.0, vhys=0.05, tbbm=8e-6,   # DB: 37 mOhm typ, VREF 0,92/1,0/1,08; A: Hysterese 50 mV, Umschaltpause (break-before-make): Entwurf 7 nach DB tSW 8 us (Entwurf 6: A 25 us)
 ichg=0.080, iq_ch=1.0e-3,            # R3 3k74 -> 300/3,74k = 80 mA (Code); A: Iq 1 mA
 v_wake=0.175, v_sleep=0.100,         # Doku: VIN >= VBAT+0,1...0,175 V
 voc=3.6, rbat=0.25,                  # A: 3 NiMH-AAA, Innenwiderstand 3 x 70 mOhm + Halter; Voc je Szenario
 rq4=0.06,                            # AO3401A ca. 60 mOhm (Doku)
 i_ldo=0.002,                         # A: LDO+MCU+Teiler im Betrieb
 ron_u6=0.08, i_bm=0.015,             # A: TPS22917 Ron; BT-Modul aus VBAT_IN im Betrieb 15 mA (DB: Play <5 mA nur Line-Out; Class-1-Funk mehr)
 i_vchg=0.030,                        # A: Modulstrom aus VCHG (USB-Audio, Modul + 3V3-Ausgang) 30 mA
 iamp=0.015,                          # A: Verstaerker 15 mA (TPA6130A2: 4 mA Ruhe, laut Musik mehr)
 vsys_off_t=1e9,                      # Zeit, ab der die MCU VSYS abschaltet (s)
 vsys_on_t=-1.0,                      # Zeit, ab der die MCU VSYS einschaltet (s); vor dieser Zeit aus, wenn >0
 tsw=20e-6,                          # Dauer des Steckkontakt-Schliessens (Hotplug: 0,2 us)
 ctr=8.0,                             # A: 1-uF-X5R-Kondensatoren verlieren bei 5 V etwa 20 % (vk = 8 V)
 tend=0.2, tmax=5e-6,
 # --- Entwurf 7: Daempfungsglied (C in Reihe mit R) hinter J9 bzw. J1; 0 = nicht vorhanden; R43 = PR1-Teiler oben
 cd_r=4.7e-6, rd_r=1.0, cd_l=4.7e-6, rd_l=1.0, r43=33e3, rlb=10.0, rd5=2.2,   # Entwurf 7 (Entwurf 6: 0 / 0 / 30k / 5m / 1m)
 zv_chg=0.0, zr_chg=3.0, zv_r=0.0, zr_r=3.0,
)
def pwl(v, t_on, t_off, tr, tf, tend):
    if t_on is None: return "0 0 %g 0"%tend
    p=[(0,0),(t_on,0),(t_on+tr,v)]
    if t_off is not None: p+=[(t_off,v),(t_off+tf,0)]
    p.append((tend,p[-1][1]))
    return " ".join("%.9g %.9g"%q for q in p)
def stk(ton,toff,tend,tsw=20e-6):
    # Steckkontakt: 1 = Stecker steckt (Quelle verbunden), 0 = gezogen (Quelle getrennt, Netz schwebt)
    if ton is None: return "0 0 %g 0"%tend
    p=[(0,0),(ton,0),(ton+tsw,1)]
    if toff is not None: p+=[(toff,1),(toff+tsw,0)]
    p.append((tend,p[-1][1])); return " ".join("%.9g %.9g"%q for q in p)
def netz(name, ton_r=None, toff_r=None, ton_l=None, toff_l=None, **kw):
    P=dict(P0); P.update(kw); g=lambda k:P[k]
    sw=f"((time>={g('vsys_on_t')} && time<{g('vsys_off_t')})?1:0)"
    return f"""* {name}
.options method=gear reltol=2e-3 abstol=1e-9 vntol=1e-5 itl4=300 gmin=1e-11
* Kondensator mit DC-Bias-Abschlag
.subckt cb n m C0=1u vk=8
C1 n m q = '{{C0}}*{{vk}}*atan(v(n,m)/{{vk}})'
.ends
.model SWM SW(Vt=0.5 Vh=0.1 Ron=1m Roff=100Meg)
.model DSCH D(Is=2.7e-6 N=1.1 Rs=0.1 Cjo=60p)
* ---------- Quellen ----------
Vhr hr0 0 PWL({pwl(g('vhr'),ton_r,None,g('tr'),g('tf'),g('tend'))})
Vsr sr 0 PWL({stk(ton_r,toff_r,g('tend'),g('tsw'))})
Shr hr0 hr sr 0 SWM
Rhr hr h1r {g('rq')}
Lhr h1r h2r {g('lq')}
Vimr h2r vr 0
Vhl hl0 gl PWL({pwl(g('vhl'),ton_l,None,g('tr'),g('tf'),g('tend'))})
Vsl sl gl PWL({stk(ton_l,toff_l,g('tend'),g('tsw'))})
Shl hl0 hl sl gl SWM
Rhl hl h1l {g('rq')}
Lhl h1l h2l {g('lq')}
Viml h2l vl 0
* ---------- Platine R: J9 VBUS_R ----------
Btvs3 vr 0 I = (v(vr)>6.7 ? (v(vr)-6.7)/0.12 : 0) + (v(vr)<-0.8 ? (v(vr)+0.8)/0.1 : 0)
R42 vr 0 10k
Cp1 vr 0 100p
{('Xcdr vr dr cb C0=%g vk=%g\nRdr dr 0 %g\n'%(g('cd_r'),g('ctr'),g('rd_r'))) if g('cd_r')>0 else ''}Cp2 vl gl 100p
{('Xcdl vl dl cb C0=%g vk=%g\nRdl dl gl %g\n'%(g('cd_l'),g('ctr'),g('rd_l'))) if g('cd_l')>0 else ''}Xc25 vchg 0 cb C0=1u vk={g('ctr')}
Rlb1 vr vchg {g('rlb')}
{('Bzc vchg 0 I = (v(vchg)>%g ? (v(vchg)-%g)/%g : 0)\n'%(g('zv_chg'),g('zv_chg'),g('zr_chg'))) if g('zv_chg')>0 else ''}{('Bzr vr 0 I = (v(vr)>%g ? (v(vr)-%g)/%g : 0)\n'%(g('zv_r'),g('zv_r'),g('zr_r'))) if g('zv_r')>0 else ''}
R36 vchg 0 100k
Bmod vchg 0 I = {g('i_vchg')}*min(1,max(0,(v(vchg)-3.0)/0.5))
Rd5 vr vr5 {g('rd5')}
Dd5 vr5 vamp DSCH
Rl5 vamp vr 400k
Dd4 vsys vamp DSCH
Rl4 vsys vamp 400k
Xc19 vamp 0 cb C0=1u vk={g('ctr')}
Xc20 vamp 0 cb C0=1u vk={g('ctr')}
Bamp vamp 0 I = {g('iamp')}*min(1,max(0,(v(vamp)-1.5)/0.5))
* Akku, Verpolschutz Q4, Last
Vb vb0 0 {g('voc')}
Rbat vb0 cellp {g('rbat')}
Rq4 cellp vbat {g('rq4')}
Cbat vbat 0 10u
Bldo vbat 0 I = {g('i_ldo')}
Bsw vbat vsys I = {sw}*(v(vbat)-v(vsys))/{g('ron_u6')}
Cvsys vsys 0 12u
Bqod vsys 0 I = (1-{sw})*v(vsys)/250
Bbm vsys 0 I = {g('i_bm')}*(v(vchg)<3.0?1:0)*min(1,max(0,(v(vsys)-2.3)/0.3))
* Leiterbahn VBUS_R J9 -> J7, Kabelader 7
Rtrr vr vr7 {g('r_trk_r')}
Rw7 vr7 w7 {g('rw')}
Lw7 w7 cl7 {g('lw')}
* ---------- Platine L ----------
Rtrl cl7 u1 {g('r_trk_l')}
Xc26 u1 gl cb C0=1u vk={g('ctr')}
R43 u1 pr1 {g('r43')}
R44 pr1 gl 10k
Btvs1 vl gl I = (v(vl,gl)>6.7 ? (v(vl,gl)-6.7)/0.12 : 0) + (v(vl,gl)<-0.8 ? (v(vl,gl)+0.8)/0.1 : 0)
R40 vl gl 10k
Xc27 vl gl cb C0=1u vk={g('ctr')}
* U8 TPS2116 (gemittelt): PR1-Komparator mit Hysterese, break-before-make, Ron
BS  ls1 0 I = -1n*1e5*( (((v(pr1,gl)>{g('vref')}) || (v(ls1)>0.01 && v(pr1,gl)>={g('vref')-g('vhys')}))?1:0)*(1-v(ls1)) - ((v(pr1,gl)<{g('vref')-g('vhys')})?1:0)*v(ls1) )
Cls1 ls1 0 1n
Bd1 d1 0 V = (v(ls1)>0.5 || v(vl,gl)<1.6) ? 1 : 0
Bd2 d2 0 V = (v(ls1)<0.5 && v(vl,gl)>=1.6) ? 1 : 0
Rf1 d1 f1 {g('tbbm')/0.84/1e-9:.6g}
Cf1 f1 0 1n
Rf2 d2 f2 {g('tbbm')/0.84/1e-9:.6g}
Cf2 f2 0 1n
Bc1 u1 lv I = (v(f1)>0.7?1:0)*max(0,v(u1,gl)-v(lv,gl))/{g('u8_ron')}
Bc2 vl lv I = (v(f2)>0.7?1:0)*max(0,v(vl,gl)-v(lv,gl))/{g('u8_ron')}
Rlv lv gl 1Meg
Xc1 lv gl cb C0=1u vk={g('ctr')}
* U5 BQ25172 (gemittelt): Schlafschwelle VIN-VOUT, Konstantstrom ISET
BA  act 0 I = -1n*1e5*( (((v(lv,gl)-v(co,gl)>{g('v_wake')} || (v(act)>0.01 && v(lv,gl)-v(co,gl)>={g('v_sleep')})) && v(lv,gl)>3.5)?1:0)*(1-v(act)) - ((v(lv,gl)-v(co,gl)<{g('v_sleep')} || v(lv,gl)<3.3)?1:0)*v(act) )
Cact act 0 1n
Bichg ic 0 V = v(act)*{g('ichg')}
Bchg lv co I = v(ic)
Bqch lv gl I = v(act)*{g('iq_ch')}
Xc2 co gl cb C0=1u vk={g('ctr')}
Rco co gl 1Meg
* VBAT_LADE: Bahn L, Kabelader 3, Bahn R -> VBAT hinter Q4
Rbl co b3l {g('r_bl')}
Rw3 b3l w3 {g('rw')}
Lw3 w3 b3r {g('lw')}
Rbr b3r vbat {g('r_br')}
* GND-Ader 4 (L-GND <-> R-GND)
Rw4 gl 0 {g('rw')+g('r_g')}
Rlk1 vr 0 100Meg
Rlk2 vl gl 100Meg
Rlk3 vamp 0 100Meg
Rlk4 vsys 0 100Meg
Rlk5 u1 gl 100Meg
Rlk6 cl7 gl 100Meg
Rlk7 b3l gl 100Meg
Rlk8 b3r 0 100Meg
Rlk9 ls1 0 100Meg
.ic v(vbat)={g('voc')} v(cellp)={g('voc')} v(vsys)={g('voc') if g('vsys_on_t')<=0 else 0} v(vamp)={max(g('voc')-0.3,0) if g('vsys_on_t')<=0 else 0}
.tran {min(g('tmax'),g('tend')/2000):.3g} {g('tend')} 0 {g('tmax'):.3g} uic
.control
run
set wr_vecnames
wrdata {name}.dat v(vr) v(vl,gl) v(u1,gl) v(pr1,gl) v(lv,gl) v(co,gl) v(vbat) v(vamp) v(vsys) v(vchg) v(ic) i(Vimr) i(Viml) v(act) v(ls1) v(gl) v(b3r)
.endc
.end
"""
SP="vr vl u1 pr1 lv co vbat vamp vsys vchg ic ihr ihl act ls1 gl b3r".split()
def lauf(name, **kw):
    d=os.path.dirname(os.path.abspath(__file__)); os.chdir(d)
    open(f"{name}.cir","w").write(netz(name, **kw))
    r=subprocess.run(["ngspice","-b",f"{name}.cir"],capture_output=True,text=True)
    open(f"{name}.log","w").write(r.stdout+r.stderr)
    err=[l for l in r.stdout.splitlines()+r.stderr.splitlines() if "rror" in l][:3]
    return r.returncode, err
def lade(name):
    d=np.loadtxt(f"{name}.dat",skiprows=1); t=d[:,0]
    return t,{k:d[:,2*i+1] for i,k in enumerate(SP)}
