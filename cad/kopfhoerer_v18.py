# SPDX-License-Identifier: GPL-3.0-or-later
"""Grobmodell Kopfhörer v16 (29.10.2026) – Gerüst stabiler (User: Akkus bleiben alle rechts, dafür mehr Material am Gerüst):
Gabelring radial 7 statt 5 mm, 5,5 statt 5 mm dick, Lageraugen Ø12 statt Ø10, Hals 18 statt 14 mm breit. Basis v15: – Passung mit echten Platinen (Entwurf 4): Platinen sitzen 3,2 mm hinter dem
Steckrand der Schallwand (Rückseite X = 105,8), Öffnungen für USB-C, Tasten, LED auf die gemessenen Bauteilmitten
verschoben; Platzhalter für Platinen/Modul entfernt (echte STEPs per platinen_einsetzen.py). Basis v14: – Elektronik auf zwei Platinen (Entwurf 2): USB-C-Öffnung von der RECHTEN in die
LINKE Muschel verlegt (Platine L = Ladeteil), Platinen-Platzhalter L ergänzt. Basis v13: – Kopfpolster = Geekria Kühlgel-Kopfbandüberzug „Medium“ (Amazon B094Y67C21,
Reißverschluss-Überzug für Bügel 25–35 mm + Klett-Polster ~200 × 40 × 15 mm). Bügelhülle dafür 28 mm breit (statt 24),
Bügelhöhe wieder wie v11 (Polster ~4 mm gedrückt). v12 (David-Clark-Pad) verworfen. Basis v12: – Kopfpolster = Geekria Velours-Kopfbandpolster (für David Clark H10, Amazon
B0C717FWWT, 19,5 × 9,5 × 4,5 cm, Rinne für den Bügel oben). Bügel dafür ~35 mm höher (buegel_luft), Polster ~10 mm
gedrückt; Polsterträger entfällt (Pad umschließt den Bügel). Rinnenmaß/Verschluss nach Lieferung vermessen!
Basis v11: – Kopfpolster direkt unter dem Bügel wie beim DT 990 PRO (User): Polsterträger
(gedruckt, 1,5 mm, mit Klett/Schnappklammern an der Hülle) + Polster (Schaum + Velour, ca. 11,6 mm). Hängematte, Haken,
Stahlstifte und Knöpfe entfallen. Basis v10: – Druckbarkeit (Vorgabe): (1) Schallwand als eigenes Teil mit Steckrand
(Muschel und Schallwand ohne Stützmaterial druckbar, verkleben), (2) Spalte der Rastzunge 0,8 statt 0,6 mm,
(3) Kopfband-Haken = Stahlstift Ø3 × 24 (Kaufteil) in verstärkter Stütze, Knopf als eigenes Druckteil.
Basis v9: – Pair-Taste = zweite richtige Taste, eckig, bündig mit dem Gehäuse (User);
Akku jetzt 3× NiMH AAA in der Kappe RECHTS (kein LiPo, User), Loch für die
versenkte Pair-Taste SW2 (Y +24, unten rechts). Basis v8: – (1) Kopfband einhängbar: Langloch im Bandende über einen einseitig
offenen Haken-Steg Ø3 am Bügelende (TPU über den Endknopf schieben → abnehmbar zum Waschen),
(2) Bajonett für die runde Kappe: 3 Nocken im Kappenrand, L-Nuten durch das Kappenrohr, ~15° Drehweg,
(3) Kabelweg: Kanal 3,2 × 1,9 in der Unterseite der inneren Hülle, Kabelschlaufe außen (wie ATH-M20x) zur
Durchführung Ø4 in der Rückwand oben. Basis v7 – Bügel-System: Federstahlband in zweiteiliger Hülle,
Band in den Bügelenden geklemmt (Klemmplatte + 2× M2, kein Bohren im Federstahl), Längenverstellung über
gedruckte Schiebeschiene 10×3 mm mit Rastkerben (5 Stufen à 5 mm = ±10 mm je Seite)
und gedruckter Rastzunge im Bügelende. UMRÜSTBAR: Schiene wird nur von einer M3-Anschlagschraube im Langloch
gehalten → Schraube raus, Schiene raus; Führung passt auch für Flachstahl 10×3 (DIN 1017) mit gefeilten Kerben.
Basis v6:
User-Idee (in SolidCraft selbst skizziert: Kreis Ø76,8 auf dem Deckel, 10 mm extrudiert): Optik wie ATH-M20x
UND mehr Innenraum. Umsetzung: Muschel bekommt eine feste ovale Rückwand mit rundem Kappenrohr (Ø76,8, 12 mm),
die Gabel ist ein Ring um dieses Rohr und dort gelagert (M4 + Gewindeeinsatz). Das Oval der Muschel ist größer
als die Gabel und wirkt als Kragen: beim Sturz landet der Kopfhörer auf der Muschel. Wechselbar ist nur noch die
runde Kappe (geschlossen / Gitter) – so trägt kein Wechseldeckel die Gabelkräfte.
Weltsystem wie v2–v5: X links/rechts, Y vorne, Z oben, Ursprung Kopfmitte auf Ohrhöhe.
Aufruf: python3 -I -u kopfhoerer_v16.py → kopfhoerer_v16.sc, Bilder, STL in stl_v16/
"""
import sys, json, base64, os, math
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "werkzeug"))
import mcpclient
import json

M = dict(
    kopfbreite=float(os.environ["KOPFBREITE"]),   # eigener Messwert in mm (nicht Teil der Veröffentlichung)
    buegelweg=float(os.environ["BUEGELWEG"]),     # eigener Messwert in mm (nicht Teil der Veröffentlichung)
    ohr_h=float(os.environ["OHR_H"]),             # eigener Messwert in mm (nicht Teil der Veröffentlichung)
    pad_aussen_h=124.0, pad_aussen_b=107.0,   # geschätzt (HD800)
    pad_dicke_gedrueckt=20.0,                 # 25 mm Polster, ~20 % gedrückt
    wand=1.6, tiefe=21.0,
    treiber_d=50.2, treiber_h=8.6, halter_wand=2.0, halter_h=6.0, schall_d=44.0,
    zapfen_d=8.0, spalt=1.5, arm_dicke=4.0, arm_breite=11.0,
    gabel_luft_oben=6.0, steg_h=4.0, stiel_d=10.0, stiel_h=10.0,
    schieber_h=22.0, schieber_b=20.0, schieber_t=12.0,
    buegel_breite=28.0, buegel_dicke=3.5, buegel_luft=11.9,   # v13: Überzug für 25–35 mm breite Bügel; Polster 16 mm (inkl. Stoff), 4 mm gedrückt
    band_breite=32.0, band_dicke=1.6,
    deckel_t=1.2, deckel_lippe=4.0, deckel_spiel=0.3,
)

# Scheitelhöhe aus Bügelweg: halber Ellipsenumfang (Ramanujan) mit a = kopfbreite/2 → b lösen
def halbumfang(a, b):
    return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b))) / 2
a = M["kopfbreite"] / 2
lo, hi = 40.0, 250.0
for _ in range(80):
    mid = (lo + hi) / 2
    (lo, hi) = (mid, hi) if halbumfang(a, mid) < M["buegelweg"] else (lo, mid)
b = (lo + hi) / 2
z_ohr_oben = M["ohr_h"] / 2
z_scheitel = z_ohr_oben + b

R = M["pad_aussen_h"] / 2          # Ovalhalbachse Z
Q = M["pad_aussen_b"] / 2          # Ovalhalbachse Y
x0 = a + M["pad_dicke_gedrueckt"]  # Schallwand außen (Polsterauflage)
x1 = x0 + M["tiefe"]               # Rückkante Muschel
w = M["wand"]
xm = x0 + M["tiefe"] / 2           # Gabelachse X
y_arm = Q + M["spalt"] + M["arm_dicke"] / 2
z_steg = R + M["gabel_luft_oben"]
# --- v6: runde Kappe hinten (Ø76,8 wie vom User gezeichnet), Gabel sitzt auf der Kappe ---
RW = 1.6                     # Rückwand (oval, fest an der Muschel)
KAP_R, KAP_W = 44.0, 1.6     # Kappenrohr: Außenradius (v17, User: breiter → Ø88, mehr Innenraum), Wand
ROHR_H = 12.0                # Höhe des Kappenrohrs über der Rückwand (mehr Innenraum)
KAP_T, KAP_LIPPE = 1.2, 1.2  # Wechselkappe: Plattendicke, Steckrand
x_rw = x1 + RW               # Außenseite Rückwand
x_top = x_rw + ROHR_H        # Oberkante Kappenrohr
GB_IN, GB_W, GB_T = 1.5, 7.0, 5.5              # Gabelring: Luft zum Rohr, radiale Breite, Dicke in X
xg = x_top - 3.0 - GB_T / 2                    # Gabelmitte in X (3 mm unter Rohroberkante)
r_gi, r_ga = KAP_R + GB_IN, KAP_R + GB_IN + GB_W
z_hals = R + 3.0                               # Hals der Gabel reicht bis über die Muschel
z_stiel_top = z_hals + M["stiel_h"] - 2        # Oberkante Drehstiel
xm = xg                                        # Schieber/Bügel sitzen über der Gabel
# --- v7: Schiene + Bügelende ---
SCH_B, SCH_T, SCH_SP = 12.0, 4.5, 0.3       # Schiene Breite (Y), Dicke (X), Spiel in der Führung (v17: stabiler, vorher 10×3)
LASCHE_H = 4.0                               # Lasche unten an der Schiene (sitzt auf dem Drehstiel, M5)
SICHTBAR = 10.0                              # sichtbare Schiene in Mittelstellung
BE_H, BE_X = 34.0, 16.0                      # Bügelende: Höhe, Dicke in X (v17: 16 für die dickere Schiene)
RAST_N, RAST_P = 5, 5.0                      # Rastkerben: Anzahl, Abstand → ±10 mm je Seite
FS_B, FS_D = 20.0, 0.5                       # Federstahlband
z_bb = z_stiel_top + LASCHE_H + SICHTBAR     # Unterkante Bügelende
z_bt = z_bb + BE_H                           # Oberkante Bügelende
z_band = z_bt - 4.0                          # Hülle steckt 4 mm im Bügelende
x_sch = xm - 3.5                             # Schienenmitte (zur Kopfseite versetzt)
x_fs = xm + 0.5                              # Federstahl-Mitte an den Enden
z_band_top = z_scheitel + M["band_dicke"] + M["buegel_luft"] + M["buegel_dicke"]

def S(c, p): return {"command": c, "params": p}
def box(name, body, x, y, z, cx, cy, cz, op="new", targets=None):
    p = {"length": x, "width": y, "height": z, "center": [cx, cy, cz], "operation": op, "name": name}
    if body: p["body_name"] = body
    if targets: p["targets"] = targets
    return S("solid.box", p)
def ellipse_sketch(name, plane_off, rz, ry):
    # YZ-Ebene: Skizze x = Welt-Y, Skizze y = Welt-Z
    return [S("sketch.create", {"plane": "YZ", "offset": f"{plane_off} mm", "name": name}),
            S("sketch.ellipse", {"center": [0, 0], "major": [0, rz], "minor_radius": ry}),
            S("sketch.finish", {})]


schritte = []
# ---------- Muschel rechts (mit fester Rückwand + Kappenrohr) ----------
muschel = []
muschel += ellipse_sketch("Umriss_R", x0, R, Q)
# Schale inkl. Rückwand in einem Stück (Vereinigung einer bündigen Ovalplatte scheitert in SolidCraft)
muschel += [S("solid.extrude", {"distance": M["tiefe"] + RW, "name": "Schale_R", "body_name": "Muschel_R"})]
# v10: Schale vorne OFFEN (Innenraum von x0 bis zur Rückwand ausgeschnitten), Schallwand ist ein eigenes Teil
muschel += ellipse_sketch("Innen_R", x0 - 0.5, R - w, Q - w)
muschel += [S("solid.extrude", {"distance": M["tiefe"] + 0.5, "operation": "cut", "name": "Aushoehlen_R"})]
SW_LI = 0.2                                   # Spiel Steckrand ↔ Schale
muschel += ellipse_sketch("Schallwand_R_Skizze", x0, R, Q)
muschel += [S("solid.extrude", {"distance": w, "operation": "new", "name": "Schallwand_R", "body_name": "Schallwand_R"}),
            # Steckrand 3 mm in die Schale (Klebefläche), 1,2 mm dick
            S("sketch.create", {"plane": "YZ", "offset": f"{x0 + w} mm", "name": "Steckrand_R_Skizze"}),
            S("sketch.ellipse", {"center": [0, 0], "major": [0, R - w - SW_LI], "minor_radius": Q - w - SW_LI}),
            S("sketch.ellipse", {"center": [0, 0], "major": [0, R - w - SW_LI - 1.2], "minor_radius": Q - w - SW_LI - 1.2}),
            S("sketch.finish", {}),
            S("solid.extrude", {"distance": 3.0, "profiles": [{"point": [0, R - w - SW_LI - 0.6]}], "operation": "join", "name": "Steckrand_R"}),
            S("solid.cylinder", {"diameter": M["schall_d"], "height": w + 2, "base": [x0 - 1, 0, 0], "axis": "X",
                                 "operation": "cut", "targets": ["Schallwand_R"], "name": "Schalloeffnung_R"}),
            # Treiberhalter als Ring (Zylinder mit Ziel, sonst wächst er an die Schale)
            S("solid.cylinder", {"radius": M["treiber_d"] / 2 + M["halter_wand"], "height": M["halter_h"], "base": [x0 + w, 0, 0], "axis": "X",
                                 "operation": "join", "targets": ["Schallwand_R"], "name": "Treiberhalter_R"}),
            S("solid.cylinder", {"radius": M["treiber_d"] / 2, "height": M["halter_h"] + 0.1, "base": [x0 + w, 0, 0], "axis": "X",
                                 "operation": "cut", "targets": ["Schallwand_R"], "name": "Treibersitz_R"})]
# Rückwand: Oval mit runder Öffnung (0,2 mm kleiner als Rohr innen → keine deckungsgleichen Flächen)
muschel += [S("sketch.create", {"plane": "YZ", "offset": f"{x1 - 0.5} mm", "name": "Rueckwand_R_Skizze"}),
            S("sketch.circle.center", {"center": [0, 0], "radius": KAP_R - KAP_W - 0.2}),
            S("sketch.finish", {}),
            S("solid.extrude", {"distance": RW + 1.0, "operation": "cut", "name": "Rueckwand_Oeffnung_R"}),
            S("solid.fillet", {"edges": [[x_rw, Q * 0.5, R * 0.8660254]], "radius": 1.2, "name": "Rueckwandkante_R"}),
            # Kappenrohr (Optik + Innenraum): Ring Ø76,8 / Ø73,6, 12 mm hoch
            S("sketch.create", {"plane": "YZ", "offset": f"{x_rw - 0.3} mm", "name": "Kappenrohr_R_Skizze"}),
            S("sketch.circle.center", {"center": [0, 0], "radius": KAP_R}),
            S("sketch.circle.center", {"center": [0, 0], "radius": KAP_R - KAP_W}),
            S("sketch.finish", {}),
            S("solid.extrude", {"distance": ROHR_H + 0.3, "profiles": [{"point": [0, KAP_R - KAP_W / 2]}], "operation": "join", "name": "Kappenrohr_R"})]
# Lager am Kappenrohr: Nabe Ø8 innen+außen durch die Rohrwand, Bohrung Ø5,7 für M4-Gewindeeinsatz
for sy, tag in ((1, "vorn"), (-1, "hinten")):
    y_in, y_out = KAP_R - KAP_W - 5.0, r_gi - 0.5          # Nabe von innen bis kurz vor das Gabelauge
    base_y = y_in if sy > 0 else -y_out
    muschel += [S("solid.cylinder", {"diameter": 8, "height": y_out - y_in, "base": [xg, base_y, 0], "axis": "Y",
                                     "operation": "join", "targets": ["Muschel_R"], "name": f"Nabe_{tag}_R"}),
                S("solid.cylinder", {"diameter": 5.7, "height": 7, "base": [xg, (y_out - 7) if sy > 0 else -y_out, 0], "axis": "Y",
                                     "operation": "cut", "targets": ["Muschel_R"], "name": f"Einsatz_{tag}_R"})]
# Bajonett: L-Nut (Einführschlitz von oben + 15°-Querschlitz) bei 90°, dreifach im Kreis
r_n0, r_n1 = KAP_R - KAP_W - 0.5, KAP_R + 0.6
muschel += [box("Bajonett_Einfuehrung_R", None, 1.8, 3.4, r_n1 - r_n0, x_top - 0.8, 0, (r_n0 + r_n1) / 2, op="cut", targets=["Muschel_R"]),
            box("Bajonett_Quernut_R", None, 1.2, 11.6, r_n1 - r_n0, x_top - 1.1, 4.1, (r_n0 + r_n1) / 2, op="cut", targets=["Muschel_R"]),
            S("solid.pattern.circular", {"features": ["Bajonett_Einfuehrung_R", "Bajonett_Quernut_R"], "axis": {"origin": [0, 0, 0], "dir": [1, 0, 0]},
                                         "count": 3, "name": "Bajonett_Nuten_R"}),
            # Kabeldurchführung Ø4 in der Rückwand oben hinten (Kabelschlaufe vom Bügelende)
            S("solid.cylinder", {"diameter": 4.0, "height": RW + 2, "base": [x1 - 1, -14, 48], "axis": "X", "operation": "cut",
                                 "targets": ["Muschel_R"], "name": "Kabeldurchfuehrung_R"})]
muschel += [S("solid.cylinder", {"diameter": 50, "height": M["treiber_h"], "base": [x0 + w, 0, 0], "axis": "X",
                                 "body_name": "Treiber_R", "operation": "new", "name": "Treiber_R"})]
schritte.append(("Muschel rechts", muschel))

schritte.append(("Spiegeln", [
    S("solid.mirror", {"bodies": ["Muschel_R"], "plane": "YZ", "name": "Spiegel_Muschel"}),
    S("solid.mirror", {"bodies": ["Treiber_R"], "plane": "YZ", "name": "Spiegel_Treiber"}),
    S("solid.mirror", {"bodies": ["Schallwand_R"], "plane": "YZ", "name": "Spiegel_Schallwand"}),
    S("body.rename", {"body": "Schallwand_R (2)", "name": "Schallwand_L"}),
    S("body.rename", {"body": "Muschel_R (2)", "name": "Muschel_L"}),
    S("body.rename", {"body": "Treiber_R (2)", "name": "Treiber_L"}),
]))

# ---------- Elektronik rechts, Akku links (Akku kann jetzt auch in die Kappe) ----------
xe = x0 + w
PCB_X = x0 + w + 3.2            # v15: Platinenrückseite hinter dem 3-mm-Steckrand (+0,2 Luft)
X_TASTE, X_LED = PCB_X + 3.24, PCB_X + 2.3   # Bauteilmitten aus den Platinen-STEPs (SW1/USB-C 3,3 hoch, LED 1,5)
# v17: Mechanik-Schnittstelle der Ringplatinen (Entwurf 5) einlesen: Tasten, LED, USB-C, Bohrungen
MS = json.load(open(os.path.join(HIER, "..", "pcb", "ausgabe", "mechanik_schnittstelle.json")))
def z_innen(y): return -(R - w) * math.sqrt(1 - (y / (Q - w)) ** 2)   # Innenwand unten (rechte/linke Muschel gleich)
def z_aussen(y): return -R * math.sqrt(1 - (y / Q) ** 2)
el = [
]
# USB-C (Platine L): Mund 8,94 × 3,26 → Öffnung 9,6 × 3,9
u = MS["L"]["usb_c_J1"]
el += [S("sketch.create", {"plane": "XY", "offset": f"{-R - 4} mm", "name": "USB_C_Skizze"}),
       S("sketch.rectangle.center", {"center": [u["X_mitte"], u["mund_Y"]], "corner": [u["X_mitte"] - 1.95, u["mund_Y"] + 4.8]}),
       S("sketch.finish", {}),
       S("solid.extrude", {"distance": 4 + w + 1.5, "operation": "cut", "name": "USB_C_Oeffnung"})]
# LED D2 (seitlich abstrahlend): Loch Ø 2,2 an der Linsenmitte
d2 = MS["R"]["led_D2"]
el += [S("solid.cylinder", {"diameter": 2.2, "height": 16, "base": [d2["X_mitte"], d2["linse_Y"], -R - 4], "operation": "cut", "targets": ["Muschel_R"], "name": "LED_Loch"})]
# Tasten (v17): Kappe = Schaft durch die Wand (unterhalb der Platinenkante, damit er beim Drücken nicht an die Platine
# stößt) + schmaler Finger hoch zum Stößel + Fahne innen nach +X (liegt auf der Innenwand → Kappe fällt nicht heraus;
# dort ist die Wand in X gerade, über der Fahne ist bis X 116 nichts bestückt). Nase im Loch verhindert das Verdrehen.
def z_kante(y): return -59.9 * math.sqrt(1 - (y / 51.4) ** 2)   # Platinenkante unten (Ellipse 51,4/59,9)
SPIEL_ST, KANTE_LUFT = 0.05, 0.35            # Luft Kappe ↔ Stößel, Schaftoberkante unter der Platinenkante
X_ST = 109.8                                  # Schaftmitte X: Schaft 107,5…112,1 liegt ganz neben der Platine (Oberseite 107,3)
KAPPEN = {  # Ref: (Körper, Schaft X × Y, rund?, Überstand außen)
    "SW3": ("Taste_minus_R", (4.6, 4.6), True, 1.2), "SW1": ("Taste_play_R", (4.6, 4.6), True, 1.2),
    "SW4": ("Taste_plus_R", (4.6, 4.6), True, 1.2), "SW5": ("Taste_quelle_R", (4.6, 8.0), False, 1.2),
    "SW2": ("Pairtaste_R", (4.6, 4.6), False, 0.0)}
for ref, (kn, (sb, sl), rund, ueber) in KAPPEN.items():
    t = MS["R"]["tasten"][ref]
    y, zt, xs = t["stoessel_spitze_Y"], t["stoessel_spitze_Z"], t["X_mitte_ANNAHME"]
    ys = [y - sl / 2, y, y + sl / 2]
    zi_min, zi_max = min(z_innen(v) for v in ys), max(z_innen(v) for v in ys)
    za_min, za_max = min(z_aussen(v) for v in ys), max(z_aussen(v) for v in ys)
    z_top = min(zt - SPIEL_ST, min(z_kante(v) for v in (y - sl / 2 - 0.4, y, y + sl / 2 + 0.4)) - KANTE_LUFT)   # Kante ist gekrümmt
    z_bot = (za_min - ueber) if ueber > 0 else za_max + 0.1      # Pair: 0,1 mm versenkt an der höchsten Außenstelle
    # Loch (+0,3) und Nase (+0,2) in der Muschel
    if rund:
        el += [S("solid.cylinder", {"diameter": sb + 0.3, "height": 16, "base": [X_ST, y, -R - 6], "operation": "cut", "targets": ["Muschel_R"], "name": f"Loch_{ref}"})]
    else:
        el += [box(f"Loch_{ref}", None, sb + 0.3, sl + 0.3, 16, X_ST, y, -R + 2, op="cut", targets=["Muschel_R"])]
    el += [box(f"Nut_{ref}", None, 1.0, 1.2, 16, X_ST + sb / 2 + 0.3, y, -R + 2, op="cut", targets=["Muschel_R"])]
    # Schaft + Nase
    if rund:
        el += [S("solid.cylinder", {"diameter": sb, "height": z_top - z_bot, "base": [X_ST, y, z_bot], "operation": "new", "body_name": kn, "name": f"Schaft_{ref}"})]
    else:
        el += [box(f"Schaft_{ref}", kn, sb, sl, z_top - z_bot, X_ST, y, (z_top + z_bot) / 2)]
    el += [box(f"Nase_{ref}", None, 0.8, 0.8, zi_min - z_bot - 0.2, X_ST + sb / 2 + 0.2, y, (zi_min - 0.2 + z_bot) / 2, op="join", targets=[kn])]
    # Finger hoch zum Stößel (nur wenn der Stößel über der Schaftoberkante liegt)
    if zt - SPIEL_ST - z_top > 0.05:
        el += [box(f"Finger_{ref}", None, (xs + 1.0) - 107.6, 2.5, (zt - SPIEL_ST) - (z_top - 0.3), (107.6 + xs + 1.0) / 2, y,
                   ((zt - SPIEL_ST) + (z_top - 0.3)) / 2, op="join", targets=[kn])]
    # Fahne: eigener Körper, an die Innenwand angepasst (Muschel abziehen), dann an die Kappe angefügt
    fn = f"Fahne_{ref}"
    # (solid.combine Fahne − Muschel scheitert → Profil = Rechteck ∩ Innenoval − 0,1 mm, in X extrudiert)
    el += [S("sketch.create", {"plane": "YZ", "offset": "110.8 mm", "name": f"{fn}_Skizze"}),
           S("sketch.ellipse", {"center": [0, 0], "major": [0, R - w - 0.1], "minor_radius": Q - w - 0.1}),
           S("sketch.rectangle.two_point", {"p0": [y - sl / 2, zi_min - 1.0], "p1": [y + sl / 2, zi_max + 1.0]}),
           S("sketch.finish", {}),
           S("solid.extrude", {"distance": 116.0 - 110.8, "profiles": [{"point": [y, zi_max + 0.6]}], "operation": "join",
                               "targets": [kn], "name": fn})]
# Schraubdome M2 auf der Schallwand (Ø 6, bis Platinenunterseite, Kernloch Ø 1,7 für Blechschraube M2 × 6)
for seite, s_ in (("R", 1), ("L", -1)):
    for h, hd in MS[seite]["bohrungen_M2"].items():
        x_lo = min(s_ * (xe - 0.3), s_ * 105.8)
        el += [S("solid.cylinder", {"diameter": 6.0, "height": 105.8 - xe + 0.3, "base": [x_lo, hd["Y"], hd["Z"]], "axis": "X", "operation": "join",
                                    "targets": [f"Schallwand_{seite}"], "name": f"Dom_{h}_{seite}"}),
               S("solid.cylinder", {"diameter": 1.7, "height": 4.2, "base": [min(s_ * 106.0, s_ * 101.8), hd["Y"], hd["Z"]], "axis": "X", "operation": "cut",
                                    "targets": [f"Schallwand_{seite}"], "name": f"Kernloch_{h}_{seite}"})]
schritte.append(("Elektronik", el))

# ---------- v18: Akkuschacht rechts (User: Akkus brauchen einen eigenen Schacht) ----------
# Eigenes Druckteil: Wanne mit 3 Mulden (Ø 11) für NiMH AAA (Ø 10,5 × 44,5), in Reihe. Wanne ragt durch die Öffnung
# Ø 84,8 in die Muschel (frei ab X 112: Bauteile ≤ X 111,4, Treiberrückseite X 111,2). 2 Laschen auf Domen innen
# am Kappenrohr, je 1 Blechschraube M2 × 6 → Kappe ab, Akkus tauschen; Schacht bleibt drin.
AK_D, AK_L = 10.5, 44.5
AK_Y = (-11.5, 0.0, 11.5)
AK_FEDER = 4.0                         # Federweg + Kontaktplatten (Feder ~3 mm gedrückt, Platte ~1 mm)
SCH_X0, SCH_BODEN = 116.0, 1.2         # Wannenboden außen
ak_x = SCH_X0 + SCH_BODEN + AK_D / 2 + 0.25     # Akkumitte X
SCH_WAND, SCH_END = 1.2, 2.5
innen_z = AK_L + AK_FEDER              # Innenlänge (Z)
sy = (AK_Y[-1] - AK_Y[0]) / 2 + 5.5 + SCH_WAND  # halbe Breite
sz = innen_z / 2 + SCH_END             # halbe Länge
sx1 = ak_x + 2.0                       # Oberkante Wände (Akkus rasten 2 mm über der Mitte ein)
DOM_X0, DOM_X1, DOM_R = 119.5, x_rw + 0.6, KAP_R - KAP_W - 3.5   # Dome innen an Rückwandkante/Kappenrohr (Mitte r 39,8), reichen in die Muschel
DOM_W = (30.0, 150.0)                  # Winkel in der YZ-Ebene (0° = +Y); Naben bei 0°/180°, Bajonett bei 90/210/330°
ak = [box("Akkuschacht_Wanne", "Akkuschacht_R", sx1 - SCH_X0, 2 * sy, 2 * sz, (SCH_X0 + sx1) / 2, 0, 0)]
for i, y in enumerate(AK_Y):
    ak += [S("solid.cylinder", {"diameter": AK_D + 0.5, "height": innen_z, "base": [ak_x, y, -innen_z / 2], "operation": "cut",
                                "targets": ["Akkuschacht_R"], "name": f"Mulde_{i + 1}"}),
           # Schlitze für Federkontakte (Blech 0,5 mm) in beiden Stirnwänden, von oben eingesteckt
           box(f"Kontaktschlitz_oben_{i + 1}", None, sx1 - (SCH_X0 + SCH_BODEN) + 0.1, 9.0, 0.8, (SCH_X0 + SCH_BODEN + sx1 + 0.1) / 2, y, innen_z / 2 + 0.7, op="cut", targets=["Akkuschacht_R"]),
           box(f"Kontaktschlitz_unten_{i + 1}", None, sx1 - (SCH_X0 + SCH_BODEN) + 0.1, 9.0, 0.8, (SCH_X0 + SCH_BODEN + sx1 + 0.1) / 2, y, -innen_z / 2 - 0.7, op="cut", targets=["Akkuschacht_R"]),
           # Fingermulde zum Herausnehmen + Polaritäts-Rille im Boden (Plus oben bei 1 und 3, unten bei 2)
           box(f"Polrille_{i + 1}", None, 0.6, 1.2, 6.0, SCH_X0 + 0.3, y, (1 if i != 1 else -1) * (innen_z / 2 - 6), op="cut", targets=["Akkuschacht_R"])]
# Brücken zwischen den Mulden für die Doppelkontakte (oben 1+→2−, unten 2+→3−): Schlitz quer über zwei Mulden
ak += [box("Bruecke_oben_12", None, 3.0, 11.5 + 9.0, 0.8, sx1 - 1.5, (AK_Y[0] + AK_Y[1]) / 2, innen_z / 2 + 0.7, op="cut", targets=["Akkuschacht_R"]),
       box("Bruecke_unten_23", None, 3.0, 11.5 + 9.0, 0.8, sx1 - 1.5, (AK_Y[1] + AK_Y[2]) / 2, -innen_z / 2 - 0.7, op="cut", targets=["Akkuschacht_R"]),
       # Kabellöcher: + (Akku 3 oben) und − (Akku 1 unten) nach unten zur Platine (J2)
       S("solid.cylinder", {"diameter": 2.0, "height": SCH_BODEN + 2, "base": [SCH_X0 - 1, AK_Y[2] + 3.5, sz - 1.25], "axis": "X", "operation": "cut", "targets": ["Akkuschacht_R"], "name": "Kabel_plus"}),
       S("solid.cylinder", {"diameter": 2.0, "height": SCH_BODEN + 2, "base": [SCH_X0 - 1, AK_Y[0] - 3.5, -sz + 1.25], "axis": "X", "operation": "cut", "targets": ["Akkuschacht_R"], "name": "Kabel_minus"})]
for k, wg in enumerate(DOM_W):
    yd, zd = DOM_R * math.cos(math.radians(wg)), DOM_R * math.sin(math.radians(wg))
    # Dom an der Muschel (verbindet sich mit Kappenrohr-Wand und Rückwandkante)
    ak += [box(f"Akkudom_Steg_{k}", None, DOM_X1 - DOM_X0, 4.0, 4.0, (DOM_X0 + DOM_X1) / 2, (DOM_R + 2.8) * math.cos(math.radians(wg)),
               (DOM_R + 2.8) * math.sin(math.radians(wg)), op="join", targets=["Muschel_R"]),
           S("solid.cylinder", {"diameter": 6.0, "height": DOM_X1 - DOM_X0, "base": [DOM_X0, yd, zd], "axis": "X", "operation": "join",
                                "targets": ["Muschel_R"], "name": f"Akkudom_{k}"}),
           S("solid.cylinder", {"diameter": 1.7, "height": 4.5, "base": [DOM_X1 - 4.4, yd, zd], "axis": "X", "operation": "cut",
                                "targets": ["Muschel_R"], "name": f"Akkudom_Kernloch_{k}"}),
           # Lasche am Schacht: Auge Ø 6,5 auf dem Dom + Arm zur Wanne
           S("solid.cylinder", {"diameter": 6.0, "height": 1.8, "base": [DOM_X1 + 0.1, yd, zd], "axis": "X", "operation": "join",
                                "targets": ["Akkuschacht_R"], "name": f"Laschenauge_{k}"})]
    # Arm: von der Wannenecke (oben, Seite) zum Auge, 1,8 dick, 5 breit (als schräger Quader über Skizze)
    ye, ze = math.copysign(sy - 1.0, yd), sz - 1.0
    dy, dz = yd - ye, zd - ze
    L_ = math.hypot(dy, dz); ny, nz = -dz / L_ * 2.5, dy / L_ * 2.5
    ak += [S("sketch.create", {"plane": "YZ", "offset": f"{DOM_X1 + 0.1} mm", "name": f"Laschenarm_{k}_Skizze"}),
           S("sketch.line", {"points": [[ye + ny, ze + nz], [yd + ny, zd + nz], [yd - ny, zd - nz], [ye - ny, ze - nz]], "closed": True}),
           S("sketch.finish", {}),
           S("solid.extrude", {"distance": 1.8, "operation": "join", "targets": ["Akkuschacht_R"], "name": f"Laschenarm_{k}"}),
           S("solid.cylinder", {"diameter": 2.4, "height": 3.0, "base": [DOM_X1 - 0.2, yd, zd], "axis": "X", "operation": "cut",
                                "targets": ["Akkuschacht_R"], "name": f"Laschenloch_{k}"})]
# Akkus (Platzhalter) in den Mulden
for i, y in enumerate(AK_Y):
    ak += [S("solid.cylinder", {"diameter": AK_D, "height": AK_L, "base": [ak_x, y, -AK_L / 2], "operation": "new",
                                "body_name": f"AAA_{i + 1}_Platzhalter", "name": f"AAA_{i + 1}"})]
schritte.append(("Akkuschacht", ak))

# ---------- Wechselkappen: geschlossen rechts, Gitter links ----------
def kappe(seite, name):
    """Wechselkappe mit Bajonett: Platte Ø79,2, Schürze außen über das Rohr, 3 Nocken greifen in die L-Nuten."""
    s = 1 if seite == "R" else -1
    X = lambda x: s * x
    r_s0, r_s1 = KAP_R + 0.2, KAP_R + 1.2          # Schürze (0,2 mm Spiel zum Rohr)
    # Platte + Schürze als EIN Zylinder (neu), Innenraum der Schürze mit Ziel-Zylinder ausgeschnitten
    # (ein „join“-Extrude der Schürze würde die Kappe an die Muschel anwachsen lassen)
    x_unten = X(x_top - 1.8) if s > 0 else X(x_top + KAP_T)
    out = [S("solid.cylinder", {"radius": r_s1, "height": KAP_T + 1.8, "base": [x_unten, 0, 0], "axis": "X", "operation": "new",
                                "body_name": name, "name": f"Kappenkoerper_{seite}"}),
           S("solid.cylinder", {"radius": r_s0, "height": 1.8 + 0.01, "base": [X(x_top - 1.8) if s > 0 else X(x_top) , 0, 0], "axis": "X",
                                "operation": "cut", "targets": [name], "name": f"Schuerze_innen_{seite}"}),
           # Nocke in verriegelter Stellung (Ende der Quernut), 3-fach
           box(f"Nocke_{seite}", None, 0.9, 2.8, 1.6, X(x_top - 1.1), 8.4, KAP_R - 0.6, op="join", targets=[name]),
           S("solid.pattern.circular", {"features": [f"Nocke_{seite}"], "axis": {"origin": [0, 0, 0], "dir": [1, 0, 0]}, "count": 3, "name": f"Nocken_{seite}"})]
    return out
schritte.append(("Kappe geschlossen rechts", kappe("R", "Kappe_geschlossen_R")))
gitter = kappe("L", "Kappe_offen_L")
xgit = -x_top - KAP_T - 1  # Gitter in der Platte
gitter += [S("solid.cylinder", {"diameter": 6, "height": KAP_T + 2, "base": [xgit, 0, 0], "axis": "X",
                                "operation": "cut", "targets": ["Kappe_offen_L"], "name": "Gitter_Mitte"})]
for i, (r_, n_) in enumerate(((10, 8), (18.5, 14), (27, 20), (35.5, 26))):
    gitter += [S("solid.cylinder", {"diameter": 5, "height": KAP_T + 2, "base": [xgit, r_, 0], "axis": "X",
                                    "operation": "cut", "targets": ["Kappe_offen_L"], "name": f"Gitterloch_{i}"}),
               S("solid.pattern.circular", {"features": [f"Gitterloch_{i}"], "axis": {"origin": [xgit, 0, 0], "dir": [1, 0, 0]},
                                            "count": n_, "name": f"Gitterkranz_{i}"})]
schritte.append(("Kappe offen links", gitter))
# ---------- Polster (Platzhalter, gekauft) ----------
pol = []
for seite, s_ in (("R", 1), ("L", -1)):
    pol += [S("sketch.create", {"plane": "YZ", "offset": f"{s_ * a} mm", "name": f"Polster_{seite}_Skizze"}),
            S("sketch.ellipse", {"center": [0, 0], "major": [0, R], "minor_radius": Q}),
            S("sketch.ellipse", {"center": [0, 0], "major": [0, 38], "minor_radius": 31}),
            S("sketch.finish", {}),
            S("solid.extrude", {"distance": M["pad_dicke_gedrueckt"], "direction": "positive" if s_ > 0 else "negative",
                                "profiles": [{"point": [0, 50]}], "name": f"Polster_{seite}", "body_name": f"Polster_{seite}_Platzhalter"}),
            S("appearance.assign", {"bodies": [f"Polster_{seite}_Platzhalter"], "color": "#2b2b2b"})]
schritte.append(("Polster", pol))

# ---------- Gabeln: Ring um das Kappenrohr, Hals nach oben ----------
def gabel(seite):
    s = 1 if seite == "R" else -1
    nm = f"Gabel_{seite}"
    off = s * xg - GB_T / 2
    return [S("sketch.create", {"plane": "YZ", "offset": f"{off} mm", "name": f"Gabelring_{seite}_Skizze"}),
            S("sketch.circle.center", {"center": [0, 0], "radius": r_ga}),
            S("sketch.circle.center", {"center": [0, 0], "radius": r_gi}),
            S("sketch.line", {"points": [[-60, -7], [60, -7]]}),
            S("sketch.finish", {}),
            S("solid.extrude", {"distance": GB_T, "profiles": [{"point": [0, (r_gi + r_ga) / 2]}], "name": f"Gabelring_{seite}", "body_name": nm}),
            S("solid.cylinder", {"diameter": 12, "height": GB_W + 1.5, "base": [s * xg, r_gi - 0.5, 0], "axis": "Y", "operation": "join", "targets": [nm], "name": f"Auge_v_{seite}"}),
            S("solid.cylinder", {"diameter": 12, "height": GB_W + 1.5, "base": [s * xg, -r_gi - GB_W - 1, 0], "axis": "Y", "operation": "join", "targets": [nm], "name": f"Auge_h_{seite}"}),
            S("solid.cylinder", {"diameter": 4.3, "height": 2 * r_ga + 20, "base": [s * xg, -r_ga - 10, 0], "axis": "Y",
                                 "operation": "cut", "targets": [nm], "name": f"Lagerbohrung_M4_{seite}"}),
            box(f"Hals_{seite}", None, GB_T, 18, z_hals - (r_ga - 3), s * xg, 0, (z_hals + r_ga - 3) / 2, op="join", targets=[nm]),
            S("solid.cylinder", {"diameter": M["stiel_d"] - 1, "height": M["stiel_h"] - 2, "base": [s * xg, 0, z_hals], "operation": "join",
                                 "targets": [nm], "name": f"Drehstiel_{seite}"}),
            S("solid.cylinder", {"diameter": 5.2, "height": M["stiel_h"] + 6, "base": [s * xg, 0, z_hals - 6], "operation": "cut",
                                 "targets": [nm], "name": f"Achsbohrung_M5_{seite}"}),
            S("sketch.create", {"plane": "YZ", "offset": f"{s * (xg + GB_T / 2)} mm", "name": f"Drahtnut_{seite}_Skizze"}),
            S("sketch.circle.center", {"center": [0, 0], "radius": (r_gi + r_ga) / 2 + 1.1}),
            S("sketch.circle.center", {"center": [0, 0], "radius": (r_gi + r_ga) / 2 - 1.1}),
            S("sketch.line", {"points": [[-60, -3], [60, -3]]}),
            S("sketch.finish", {}),
            S("solid.extrude", {"distance": 2.2, "direction": "negative" if s > 0 else "positive",
                                "profiles": [{"point": [0, (r_gi + r_ga) / 2]}], "operation": "cut", "name": f"Drahtnut_{seite}"})]
schritte.append(("Gabeln", gabel("R") + gabel("L")))

# ---------- Schiene + Bügelende + Hülle + Federstahl ----------
bk = []
def be_teile(seite):
    s = 1 if seite == "R" else -1
    X = lambda x: s * x                       # Spiegeln in X
    be, sc = f"Buegelende_{seite}", f"Schiene_{seite}"
    ch_y = (SCH_B + SCH_SP) / 2
    out = [
        # Bügelende: oben breit (Federstahl 20 mm), unten schmal (Schiene)
        box(f"BE_oben_{seite}", be, BE_X, FS_B + 4, BE_H - 15, X(xm), 0, z_bb + 15 + (BE_H - 15) / 2),
        box(f"BE_unten_{seite}", None, BE_X, 19, 16, X(xm), 0.85, z_bb + 8, op="join", targets=[be]),
        # Führung für die Schiene (10,3 × 3,3), von unten offen
        box(f"Fuehrung_{seite}", None, SCH_T + SCH_SP, SCH_B + SCH_SP, 33, X(x_sch), 0, z_bb + 15.5, op="cut", targets=[be]),
        # Schlitz für das Federstahl-Ende + Tasche für die Klemmplatte
        box(f"FS_Schlitz_{seite}", None, FS_D + 0.2, FS_B + 0.4, z_bt - (z_bb + 16) + 0.5, X(x_fs), 0, (z_bb + 16 + z_bt + 0.5) / 2, op="cut", targets=[be]),
        box(f"Klemmtasche_{seite}", None, 2.2, FS_B + 0.4, 14, X(x_fs + 0.35 + 1.1), 0, z_bb + 25, op="cut", targets=[be]),
        # 2× M2 (Blechschraube) von außen auf die Klemmplatte
        S("solid.cylinder", {"diameter": 1.8, "height": 7, "base": [X(xm + 9) if s > 0 else X(xm + 9) - 0, 0, z_bb + 21], "axis": "X",
                             "operation": "cut", "targets": [be], "name": f"M2_oben_{seite}"}) if False else None,
    ]
    out = [o for o in out if o]
    for zz, tag in ((z_bb + 20, "a"), (z_bb + 29, "b")):
        bx = (xm + 2.8) if s > 0 else -(xm + 9.2)
        out.append(S("solid.cylinder", {"diameter": 1.8, "height": 6.4, "base": [bx, 0, zz], "axis": "X",
                                        "operation": "cut", "targets": [be], "name": f"M2_{tag}_{seite}"}))
    # M3-Anschlagschraube quer durch Bügelende und Schienen-Langloch (Schraube raus → Schiene raus)
    out.append(S("solid.cylinder", {"diameter": 3.2, "height": BE_X + 4, "base": [-(xm + 10) if s > 0 else (xm - 8) * -1 - BE_X - 4 + 0, 0, z_bb + 6], "axis": "X",
                                    "operation": "cut", "targets": [be], "name": f"M3_Anschlag_{seite}"}) if False else None)
    out = [o for o in out if o]
    xa0 = min(X(xm - 10), X(xm + 12))
    out.append(S("solid.cylinder", {"diameter": 3.2, "height": 22, "base": [xa0, 0, z_bb + 6], "axis": "X",
                                    "operation": "cut", "targets": [be], "name": f"M3_Anschlag_{seite}"}))
    # Rastzunge: Federzunge 1,6 mm in der +Y-Wand, unten frei, mit Nase
    t0, t1 = ch_y, ch_y + 1.6
    xa, xb = x_sch - (SCH_T + SCH_SP) / 2, x_sch + (SCH_T + SCH_SP) / 2
    SP = 0.8                                  # Spaltbreite um die Zunge (v10: 0,8 statt 0,6 – schmilzt bei 0,4-mm-Düse nicht zu)
    out += [box(f"Zunge_Rueckspalt_{seite}", None, (xb - xa) + 2 * SP, SP, 13, X((xa + xb) / 2), t1 + SP / 2, z_bb + 6.5, op="cut", targets=[be]),
            box(f"Zunge_Seite1_{seite}", None, SP, t1 + SP - t0, 14, X(xa - SP / 2), (t0 + t1 + SP) / 2, z_bb + 6, op="cut", targets=[be]),
            box(f"Zunge_Seite2_{seite}", None, SP, t1 + SP - t0, 14, X(xb + SP / 2), (t0 + t1 + SP) / 2, z_bb + 6, op="cut", targets=[be]),
            box(f"Rastnase_{seite}", None, 2.4, 1.0, 1.4, X(x_sch), t0 - 0.5, z_bb + 4, op="join", targets=[be]),
            # Klemmplatte (eigenes Teil) + Federstahl-Ende (Platzhalter)
            box(f"Klemmplatte_{seite}", f"Klemmplatte_{seite}", 2.0, FS_B, 11.4, X(x_fs + 0.35 + 1.1), 0, z_bb + 24),  # v17: endet unter der Hüllen-Aufnahme
            box(f"FS_Ende_{seite}", f"Federstahl_Ende_{seite}_Platzhalter", FS_D, FS_B, z_band - (z_bb + 16.5), X(x_fs), 0, (z_band + z_bb + 16.5) / 2),
            # Schiene: Lasche mit M5-Loch auf dem Drehstiel + Stab 10×3 mit Langloch und Rastkerben
            box(f"Lasche_{seite}", sc, 12, 14, LASCHE_H, X(xm), 0, z_stiel_top + LASCHE_H / 2),
            box(f"Stab_{seite}", None, SCH_T, SCH_B, (z_bb + 22) - (z_stiel_top + LASCHE_H - 1), X(x_sch), 0, (z_bb + 22 + z_stiel_top + LASCHE_H - 1) / 2, op="join", targets=[sc]),
            S("solid.cylinder", {"diameter": 5.3, "height": LASCHE_H + 2, "base": [X(xm), 0, z_stiel_top - 1], "operation": "cut", "targets": [sc], "name": f"M5_Loch_{seite}"}),
            box(f"Langloch_{seite}", None, SCH_T + 2, 3.4, 2 * RAST_P * (RAST_N - 1) / 2 + 3.4 + 0.1, X(x_sch), 0, z_bb + 6, op="cut", targets=[sc]),
            box(f"Rastkerbe_{seite}", None, SCH_T + 2, 1.2, 1.6, X(x_sch), SCH_B / 2 - 0.5, z_bb + 4 - RAST_P * (RAST_N - 1) / 2, op="cut", targets=[sc]),
            S("solid.pattern.rectangular", {"features": [f"Rastkerbe_{seite}"], "dir1": [0, 0, 1], "count1": RAST_N, "spacing1": RAST_P, "name": f"Rastkerben_{seite}"})]
    return out
bk += be_teile("R") + be_teile("L")
# Hülle in zwei Hälften (außen/innen), dazwischen Nut für das Federstahlband; Enden stecken im Bügelende
def bogen(name, body, d0, d1, breite, op="new"):
    xo_, xi_ = xm + 3 - d0, xm + 3 - d1
    zo_, zi_ = z_band_top - d0, z_band_top - d1
    p = {"distance": breite, "direction": "symmetric", "name": name, "operation": op}
    if body: p["body_name"] = body
    return [S("sketch.create", {"plane": "XZ", "name": f"{name}_Skizze"}),
            S("sketch.arc.three_point", {"start": [-xo_, -z_band], "end": [xo_, -z_band], "through": [0, -zo_]}),
            S("sketch.arc.three_point", {"start": [-xi_, -z_band], "end": [xi_, -z_band], "through": [0, -zi_]}),
            S("sketch.line", {"points": [[-xo_, -z_band], [-xi_, -z_band]]}),
            S("sketch.line", {"points": [[xi_, -z_band], [xo_, -z_band]]}),
            S("sketch.finish", {}),
            S("solid.extrude", p)]
bk += bogen("Huelle_aussen", "Huelle_aussen", 0.0, 2.5, M["buegel_breite"])
bk += bogen("Huelle_innen", "Huelle_innen", 2.5, 5.0, M["buegel_breite"])
bk += bogen("Federstahl_Nut", None, 2.5 - (FS_D + 0.2) / 2, 2.5 + (FS_D + 0.2) / 2, FS_B + 0.4, op="cut")
bk += bogen("Federstahl", "Federstahl_Platzhalter", 2.5 - FS_D / 2, 2.5 + FS_D / 2, FS_B)
# (3) Kabelkanal in der Unterseite der inneren Hülle (offen zum Kopfband hin, Kabel wird eingedrückt)
# Kanal endet 2 mm über den Bügelenden (Schnitt durch Hülle + Bügelenden zugleich scheitert beim Vernetzen)
def bogen_kurz(name, d0, d1, breite, z_end, op="cut", body=None):
    def pkt(d):
        x_, zb_, zt_ = xm + 3 - d, z_band, z_band_top - d
        zc = (x_**2 + zb_**2 - zt_**2) / (2 * (zb_ - zt_)); r_ = zt_ - zc
        return math.sqrt(r_**2 - (z_end - zc)**2), zt_
    (xo_, zo_), (xi_, zi_) = pkt(d0), pkt(d1)
    return [S("sketch.create", {"plane": "XZ", "name": f"{name}_Skizze"}),
            S("sketch.arc.three_point", {"start": [-xo_, -z_end], "end": [xo_, -z_end], "through": [0, -zo_]}),
            S("sketch.arc.three_point", {"start": [-xi_, -z_end], "end": [xi_, -z_end], "through": [0, -zi_]}),
            S("sketch.line", {"points": [[-xo_, -z_end], [-xi_, -z_end]]}),
            S("sketch.line", {"points": [[xi_, -z_end], [xo_, -z_end]]}),
            S("sketch.finish", {}),
            S("solid.extrude", dict({"distance": breite, "direction": "symmetric", "name": name, "operation": op}, **({"body_name": body} if body else {})))]
bk += bogen_kurz("Kabelkanal", 3.1, 5.2, 3.2, z_bt + 2.0)
# Kopfpolster Geekria Kühlgel-Überzug Medium: Polster ~200 × 40 × 15 mm + Stoff, am Überzug mit Klett, Überzug mit Reißverschluss um die Hülle.
PAD_L, PAD_B, PAD_D = 200.0, 40.0, 16.0
def z_fuer_bogenlaenge(d, halbe_laenge):
    x_, zb_, zt_ = xm + 3 - d, z_band, z_band_top - d
    zc = (x_**2 + zb_**2 - zt_**2) / (2 * (zb_ - zt_)); r_ = zt_ - zc
    return zc + r_ * math.cos(halbe_laenge / r_)
z_pad_ende = z_fuer_bogenlaenge(5.0 + PAD_D / 2, PAD_L / 2)
bk += bogen_kurz("Kopfpolster", 5.0, 5.0 + PAD_D, PAD_B, z_pad_ende, op="new", body="Kopfpolster_Kuehlgel_Platzhalter")
schritte.append(("Bügel", bk))
# v17: Aufnahme für die Hüllenenden (stecken 4 mm im Bügelende) – Hülle als Werkzeug aus Bügelende/Klemmplatte schneiden
# (solid.combine mit den Hüllen scheitert an deckungsgleichen Flächen → eigener Bogen, 0,2 mm Spiel rundum)
aufn = bogen("Huelle_Aufnahme", None, -0.2, 5.2, M["buegel_breite"] + 0.4, op="cut")
aufn[-1]["params"]["targets"] = ["Buegelende_R", "Buegelende_L"]
schritte.append(("Hüllen-Aufnahme", aufn))

# ---------- Feinschliff: Kanten runden (eigener Schritt, darf einzeln scheitern) ----------
fein = []
# Kappenkante: Rundung scheitert an der neuen Schürze – vorerst ohne
# Rohrkante nicht runden: Wand zu dünn („blend is taller than the walls“)
farben = [S("appearance.assign", {"bodies": ["Muschel_R", "Muschel_L", "Schallwand_R", "Schallwand_L", "Kappe_geschlossen_R", "Kappe_offen_L"], "color": "#3b4048"}),
          S("appearance.assign", {"bodies": ["Gabel_R", "Gabel_L"], "color": "#b87333"}),
          S("appearance.assign", {"bodies": ["Buegelende_R", "Buegelende_L", "Huelle_aussen", "Huelle_innen"], "color": "#6b7480"}),
          S("appearance.assign", {"bodies": ["Schiene_R", "Schiene_L"], "color": "#b87333"}),
          S("appearance.assign", {"bodies": ["Federstahl_Platzhalter", "Federstahl_Ende_R_Platzhalter", "Federstahl_Ende_L_Platzhalter", "Klemmplatte_R", "Klemmplatte_L"], "color": "#c9ced4"}),
          S("appearance.assign", {"bodies": ["Kopfpolster_Kuehlgel_Platzhalter"], "color": "#2b2b2b"}),
          S("appearance.assign", {"bodies": ["Akkuschacht_R"], "color": "#5a6470"}),
          S("appearance.assign", {"bodies": ["Taste_minus_R", "Taste_play_R", "Taste_plus_R", "Taste_quelle_R", "Pairtaste_R"], "color": "#b87333"})]

# ---------- Lauf ----------
m = mcpclient.MCP()
m.call("new_design", {"name": "Kopfhoerer_v18"})
print(f"Scheitel: b = {b:.1f} mm über Ohroberkante → z_scheitel = {z_scheitel:.1f}; Polsterauflage x0 = {x0:.1f}, Rückkante x1 = {x1:.1f}")
for titel, cmds in schritte + fein + [("Farben", farben)]:
    r = m.req("tools/call", {"name": "batch", "arguments": {"commands": cmds}})
    txt = "\n".join(c.get("text", "") for c in r.get("result", {}).get("content", []))
    try:
        j = json.loads(txt.split("\nNote:")[0])
    except Exception:
        print(titel, "?? Antwort:", txt[:400]); continue
    if j.get("ok"):
        print(f"OK   {titel}")
    else:
        print(f"FEHL {titel}: {j.get('failed')}")
meas = json.loads(m.call("measure", {}).split("\nNote:")[0])
dichte = 1.27e-3  # g/mm³ PETG
druck = 0.0
print("\nKörper:")
for bd in meas["bodies"]:
    v = bd["volume_mm3"]
    n = bd["name"]
    gedruckt = not any(k in n for k in ("Platzhalter", "Treiber", "Taste", "PCB"))
    d = 1.21e-3 if "TPU" in n else dichte
    if gedruckt: druck += v * d
    print(f"  {n:28s} {v/1000:7.1f} cm³  {'≈ %.0f g %s' % (v*d, 'TPU' if 'TPU' in n else 'PETG') if gedruckt else ''}")
kauf = {"Treiber 2× OWR-5088TA-32": 29, "Polster 2× (geschätzt)": 40, "Akku 3× NiMH AAA": 36, "Platine+Modul+Verstärker": 6, "Federstahlband 20×0,5": 20, "Kabel/Schrauben/Magnete": 8, "Kühlgel-Überzug + Polster (geschätzt)": 25}
print(f"Druckteile gesamt ≈ {druck:.0f} g (massiv gerechnet)")
for k, v in kauf.items(): print(f"  + {k}: {v} g")
print(f"GESAMT geschätzt ≈ {druck + sum(kauf.values()):.0f} g")
out = os.path.join(HIER, "kopfhoerer_v18")
m.call("save", {"path": out + ".sc"})
for view in ("front", "iso"):
    r = m.req("tools/call", {"name": "screenshot", "arguments": {"source": "model", "width": 1100, "height": 800, "view": view, "grid": False, "axes": False}})
    for c in r.get("result", {}).get("content", []):
        if c["type"] == "image":
            open(f"{out}_{view}.png", "wb").write(base64.b64decode(c["data"]))
os.makedirs(os.path.join(HIER, "stl_v18"), exist_ok=True)
os.chown(os.path.join(HIER, "stl_v18"), 1000, 1000)  # MCP-Server läuft als pro
for bd in meas["bodies"]:
    n = bd["name"]
    if not any(k in n for k in ("Platzhalter", "Treiber", "Taste")):
        m.call("export", {"bodies": [n], "path": os.path.join(HIER, "stl_v18", n + ".stl")})
print("gespeichert:", out + ".sc")
