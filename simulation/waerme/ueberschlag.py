# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Grobe Waermeueberschlaege (Verlustleistung x Waermewiderstand). Alle Rth-Werte = ANNAHMEN (Datenblatt nicht lokal geprueft).
Keine Finite-Differenzen-Rechnung noetig, wenn alle Bauteile < ~30 K ueber Umgebung bleiben (Kriterium unten)."""
T_UMG=40.0   # A: Luft in der geschlossenen Muschel nahe Kopf/Sonne, 40 Grad C
T_LIM=85.0   # A: gemeinsame Grenze (Modul -40..85 Grad C laut Datenblatt BT1058; Lader intern ca. 125 Grad C Abregelung)
F=[ # Name, Verlustleistung W (Rechnung), Rth K/W (A)
 ("U5 BQ25172, Akku leer (3,0 V), USB 5,25 V, 80 mA", (5.25-3.0)*0.080 + 5.25*0.001, 80, "WSON-8 2x2 auf Cu-Ring; A: 80 K/W"),
 ("U5 BQ25172, Akku mittel (3,9 V), USB 5,0 V",       (5.0-3.9)*0.080+5.0*0.001, 80, ""),
 ("U5 BQ25172, Akku voll (4,5 V), USB 5,0 V",         (5.0-4.5)*0.080+5.0*0.001, 80, ""),
 ("U4 LDO TPS7A0230 (4,5 V -> 3,0 V, 3 mA)",           (4.5-3.0)*0.003, 200, "SOT-23-5, A: 200 K/W"),
 ("U4 LDO, Ausreisser: 20 mA (Fehler-/Programmierfall)",(4.5-3.0)*0.020, 200, ""),
 ("U6 TPS22917 (225 mA x 80 mOhm)",                     0.225**2*0.08, 200, "SOT-23-6"),
 ("U2 TPA6130A2, Akku 3,6 V, 2 x 20 mW an 32 Ohm",     3.3*0.030-0.040, 40, "QFN-20 4x4 mit Pad; A: Aufnahme 30 mA, 40 mW abgegeben"),
 ("U2 TPA6130A2, USB-Versorgung 4,7 V, 2 x 50 mW",     4.7*0.080-0.100, 40, "A: Aufnahme 80 mA (Class-G-Vorteil gering), 100 mW abgegeben"),
 ("D5 B5819W aus USB (Verstaerker 80 mA)", 0.33*0.080, 150, "SOD-123, A: 150 K/W, Vf 0,33 V"),
 ("D4 B5819W aus Akku (40 mA)",                         0.27*0.040, 150, ""),
 ("U1 BT1058, Akku 3,6 V, 35 mA (RF-Spitzen nur kurz, thermisch ohne Belang)",       3.6*0.035, 60, "Modul 13x27 mm mit Massepads; A: 60 K/W, Datenblatt nennt keine"),
 ("Q4 AO3401A (80 mA / 225 mA x 60 mOhm)",              0.225**2*0.06, 100, ""),
]
print("%-62s %8s %6s %7s %8s"%("Bauteil","P [mW]","Rth","dT [K]","T [C]"))
rows=[]
for n,P,R,c in F:
    dT=P*R; rows.append((n,P*1e3,R,dT,T_UMG+dT)); print("%-62s %8.0f %6.0f %7.1f %8.1f"%(n,P*1e3,R,dT,T_UMG+dT))
# Platine gesamt: Konvektion nur aussen, geschlossene Kappe
A_pl=2*7200e-6   # m2 beide Seiten Ringplatine R (7200 mm2 je Seite laut LAYOUT-PLAN.md)
for h in (5,8,12):
    for P in (0.15,0.4):
        print("Platine R gesamt P=%.2f W, h=%d W/m2K, Flaeche %.4f m2: dT = %.1f K"%(P,h,A_pl,P/(h*A_pl)))
print("Kriterium FD-Rechnung: alle Bauteile < 30 K ueber Umgebung -> keine noetig. Maximum hier: %.1f K"%max(r[3] for r in rows))
