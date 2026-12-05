#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Kopfhörer-Elektronik auf zwei Platinen (L = linke Muschel, R = rechte Muschel) – Leiterplatten-Layout und
Fertigungsdaten (KiCad 10, Stand 01.12.2026, Layout-Entwurf 6: RINGPLATINEN über die ganze Schallwand-Rückseite,
2 Lagen, einseitig bestückt, L und R als getrennte Bestellungen ohne Nutzen).

Platine wählen mit KH_PLATINE=L|R (wie kopfhoerer_pcb.py), Lagenzahl mit KH_LAGEN=2|4 (Vorgabe 2). Ergänzt den
Schaltplan-Generator kopfhoerer_pcb.py (Bauteile, Netze, Footprints kommen von dort). Grundlage: ../LAYOUT-PLAN.md,
../LEHREN-AUS-K2.md, persönlicher JLC-Bestell-Leitfaden (nicht im Repo), FSC-BT1058-Datenblatt Kap. 8/9.

  regeln                -> Design-Regeln/Netzklassen in kopfhoerer_<P>.kicad_pro, Zusatzregeln .kicad_dru
  platine NETZ          -> Platine: Umriss, Platzierung (ALLE bestückten Teile oben = einseitig, unten nur Testpads
                           und Lötbrücken), Sperrflächen, Bohrungen, HF-Leitung (R), Siebdruck, 3D-Modelle, DSN
  freerouting JAR DSN SES UMG N  -> N Netzreihenfolgen routen, beste SES wählen
  fertigstellen SES     -> SES einlesen, GND-Flächen, Stitching-Vias
  drc-fehler J / bericht-drc J AUS -> DRC auswerten
  pruefe-einbau AUS     -> Ring/Loch, Steckrand-Band, Kantenteile (Tasten/LED/USB), Antenne (R), Bohrungen, Bauhöhe
  pruefe-siebdruck AUS [PCB] -> Siebdruck-Wächter (Testpads, Polung, Name/Datum, keine KI-/persönlichen Angaben)
  jlc-dateien POS AUS   -> jlcpcb_bom_<P>.csv / jlcpcb_cpl_<P>.csv (/ handloeten.csv auf R) für die Einzelplatine
  mechanik AUS          -> mechanik_schnittstelle.json (CAD-Weltkoordinaten beider Muscheln, liest beide Platinen)

Normalerweise nicht direkt aufrufen, sondern ../bauen.sh benutzen.
"""
import json
import math
import os
import re
import sys
import uuid
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import kopfhoerer_pcb as K       # noqa: E402

PROJ = K.PROJ
PLATINE = K.PLATINE
PROJEKT = K.PROJEKT
PCB = PROJ / f"{PROJEKT}.kicad_pcb"
PCB_JE = {p: PROJ / f"kopfhoerer_{p}.kicad_pcb" for p in ("L", "R")}
NUTZEN = PROJ / "nutzen" / "kopfhoerer_nutzen.kicad_pcb"
ZW = PROJ / "zwischen"
NS = uuid.UUID("9d2c6e1a-47b3-4c0f-8a55-31e7b0c4d2f6")
NAMEN = {"L": "Kopfhörer L · Entwurf 6", "R": "Kopfhörer R · Entwurf 6"}
PLATINEN_NAME = NAMEN[PLATINE]
LAGEN = int(os.environ.get("KH_LAGEN", "2"))   # Entwurf 5: Ringplatinen, 2 Lagen (Nutzer 29.10.2026)
if LAGEN not in (2, 4):
    raise SystemExit("KH_LAGEN muss 2 oder 4 sein")

# =============================================================================
#  KOORDINATEN  CAD <-> KiCad
# =============================================================================
# CAD-Weltsystem (cad/kopfhoerer_v*.py, rechte Muschel): Platinenebene = YZ-Ebene (Schallwand), Muschelmitte = (0, 0),
# Bestückungsseite (KiCad „oben“, F.Cu) zeigt zur Kappe (+X). Von +X aus gesehen zeigt +Y nach rechts und +Z nach
# oben (rechtshändig: Blickrichtung −X, oben +Z -> rechts = (−X) × (+Z) = +Y). Damit:
#     KiCad x = OX + Y          KiCad y = OY − Z          (KiCad y zeigt nach unten)
#     CAD   Y = x − OX          CAD   Z = OY − y
# Drehwinkel: KiCad dreht gegen den Uhrzeigersinn in der Draufsicht = gegen den Uhrzeigersinn in der YZ-Ansicht von +X.
# Platinen-Unterseite (B.Cu) liegt bei X = PCB_X = 105,8 auf dem Steckrand der Schallwand, Oberseite bei 107,4.
#
# LINKE MUSCHEL (Platine L): Spiegelbild der rechten an der Kopfmitte (X → −X): gleiche Y/Z-Lage aller Löcher
# (USB-C, Bohrungs-Dome, Kabeldurchführung), Bestückung zeigt zur Kappe −X. Blick von der Kappe (von −X, oben +Z):
# rechts = −Y. Damit für L:  KiCad x = OX − Y,  KiCad y = OY − Z  (CAD Y = OX − x, CAD Z = OY − y).
# Ring und Loch sind symmetrisch -> Umriss für L und R identisch; nur die Lage der Bauteile ist gespiegelt.
# STEP-Einbaumatrizen (unverändert seit Entwurf 4, weil OX/OY/PCB_X gleich bleiben), Zeilen = Welt-X/Y/Z:
#   R: [0,0,1,105.8 | 1,0,0,−100 | 0,1,0,69]     L: [0,0,−1,−105.8 | −1,0,0,100 | 0,1,0,69]
OX, OY = 100.0, 69.0
S = 1 if PLATINE == "R" else -1          # Vorzeichen der Y-Achse in KiCad-x
PCB_X = 105.8                            # Platinen-Unterseite (CAD X, rechte Muschel; links −105,8)
EINBAU_MATRIX = {"R": [0, 0, 1, PCB_X, 1, 0, 0, -OX, 0, 1, 0, OY], "L": [0, 0, -1, -PCB_X, -1, 0, 0, OX, 0, 1, 0, OY]}

# Entwurf 5 (Nutzer 29.10.2026): RINGPLATINE über die ganze Schallwand-Rückseite
ELL_A, ELL_B = 51.4, 59.9        # Außenkontur: Muschel-Innenwand 51,9 / 60,4 minus 0,5 mm Luft (Halbachsen Y / Z)
WAND_A, WAND_B = 51.9, 60.4      # Muschel-Innenwand
LOCH_R = 28.0                    # Innenloch: Treiberhalter-Ring r 27,1 ragt durch, Treiberrückseite atmet frei
TREIBER_RING_R = 27.1
STECKRAND_A, STECKRAND_B = 50.5, 59.0   # Steckrand der Schallwand (innen 50,5/59,0 … außen 51,7/60,2): Platine liegt auf
STECKRAND_BAND = 2.0             # Unterseite: in diesem Band ab Außenkante keine Testpads/Lötbrücken (liegt auf)
BAUHOEHE_MAX = 14.0              # über der Platinenoberseite bis zur Rückwand
DICKE = 1.6


def kicad(Y, Z):
    return (OX + S * Y, OY - Z)


def cad(x, y):
    return (S * (x - OX), OY - y)


def z_unten(Y):
    """Z der Ellipsen-Unterkante bei Y."""
    return -ELL_B * math.sqrt(max(0.0, 1 - (Y / ELL_A) ** 2))


def umriss_cad(n=240):
    """Außenkontur (CAD Y, Z), Ellipse, geschlossen (Punktliste ohne Wiederholung des ersten Punkts)."""
    return [(round(ELL_A * math.cos(2 * math.pi * i / n), 4), round(ELL_B * math.sin(2 * math.pi * i / n), 4))
            for i in range(n)]


def loch_cad(n=120):
    return [(round(LOCH_R * math.cos(2 * math.pi * i / n), 4), round(LOCH_R * math.sin(2 * math.pi * i / n), 4))
            for i in range(n)]


def umriss_kicad():
    return [kicad(Y, Z) for Y, Z in umriss_cad()]


def _seg_abst(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    u = 0 if ll == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy)


def _innen(p, poly):
    x, y = p
    c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


_UMRISS_K = None


def rand_abstand_aussen(p):
    """Vorzeichenbehafteter Abstand eines KiCad-Punkts zur Außenkontur (+ innen) [mm]."""
    global _UMRISS_K
    if _UMRISS_K is None:
        _UMRISS_K = umriss_kicad()
    poly = _UMRISS_K
    d = min(_seg_abst(p, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
    return d if _innen(p, poly) else -d


def rand_abstand_loch(p):
    return math.hypot(p[0] - OX, p[1] - OY) - LOCH_R


def rand_abstand(p, poly=None):
    """Vorzeichenbehafteter Abstand eines KiCad-Punkts zum Platinenrand (Außenkontur UND Innenloch; + = auf der
    Platine) [mm]. `poly` wird aus Kompatibilitätsgründen angenommen und ignoriert."""
    return min(rand_abstand_aussen(p), rand_abstand_loch(p))


def rand_abstand_cad(Y, Z):
    return rand_abstand(kicad(Y, Z))


def dreh_oeffnung(dY, dZ):
    """KiCad-Drehung eines Steckers (Öffnung = lokal +y bei Drehung 0), dessen Öffnung in CAD-Richtung (dY, dZ) zeigt."""
    w = round(math.degrees(math.atan2(S * dY, -dZ)), 4)
    return w if w > -180 else w + 360


def dreh_minus_y(dY, dZ):
    """KiCad-Drehung, bei der lokal −y in CAD-Richtung (dY, dZ) zeigt (BT1058: Antenne = lokal −y)."""
    return round(math.degrees(math.atan2(-S * dY, dZ)), 4)


def fp_lokal_cad(Yc, Zc, dreh, x, y):
    """Footprint-Punkt (lokal x, y in mm, KiCad-Achsen) -> CAD (Y, Z) bei Bauteilmitte (Yc, Zc) und KiCad-Drehung."""
    t = math.radians(dreh)
    xs = x * math.cos(t) + y * math.sin(t)
    ys = -x * math.sin(t) + y * math.cos(t)
    return (Yc + S * xs, Zc - ys)


def segment_rechteck(a, b, h):
    """Rechteck (CAD-Punkte) um die Strecke a–b mit halber Breite h und Überstand h an den Enden."""
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-9
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy, ux
    a2, b2 = (a[0] - ux * h, a[1] - uy * h), (b[0] + ux * h, b[1] + uy * h)
    return [(a2[0] + nx * h, a2[1] + ny * h), (b2[0] + nx * h, b2[1] + ny * h), (b2[0] - nx * h, b2[1] - ny * h),
            (a2[0] - nx * h, a2[1] - ny * h)]


# =============================================================================
#  MECHANIK: Antenne (BT1058), Bohrungen M2, keine Haltestege (Entwurf 5: Einzelplatinen ohne Nutzen)
# =============================================================================
# BT1058 (Datenblatt Kap. 9.2, Abb. 9-1): Antennenende max. 0,5 mm vor der Platinenkante, kein Kupfer/keine Bauteile
# im Antennenbereich, Massefläche drumherum, weg von Metall. Die Ringplatine hat keine Ecke (Abb. 9-1 zeigt das Modul
# in einer Ecke, Längsseite max. 1,0 mm von der zweiten Kante) -> KOMPROMISS: Modul RADIAL, Antenne zeigt nach außen
# auf die Außenkante, Längsachse unter BT_PHI (oben vorn, +Y/+Z), Modul so weit nach außen, dass die Antennen-Ecken
# gerade noch auf der Platine liegen (Antennenende Mitte ≈ 0,1–0,5 mm vor der Kante). Die innere Stirnseite (Pads
# 22–31) liegt dann ≥ 0,3 mm (Kupfer–Kante) vor dem Innenloch.
BT_PHI = 65.0                     # Richtung der Modulmitte (Grad, ab +Y gegen den Uhrzeigersinn, Blick von +X)
BT_KANTE_ECKE = 0.05              # Modulkörper-Ecken (Antennenseite) mindestens so weit innerhalb der Außenkante


def _bt_lage():
    """Modulmitte auf dem Strahl BT_PHI; Längsachse um bis zu ±20° gekippt, sodass das Antennenende möglichst parallel
    zur (gekrümmten) Außenkante liegt: für jede Kippung die äußerste Lage (Bisektion, beide Antennen-Ecken ≥
    BT_KANTE_ECKE), dann die Kippung mit dem kleinsten Kantenabstand der Antennenmitte, bei der alle Pads ≥ 0,3 mm vom
    Rand (auch vom Innenloch) bleiben. Rückgabe (s, Achswinkel psi, KiCad-Drehung, Kantenabstand Antennenmitte)."""
    pads = []
    for n in range(1, 53):
        x, y, sx, sy = K.bt1058_pad(n)
        pads += [(x - sx / 2, y - sy / 2), (x + sx / 2, y - sy / 2), (x + sx / 2, y + sy / 2), (x - sx / 2, y + sy / 2)]
    u = (math.cos(math.radians(BT_PHI)), math.sin(math.radians(BT_PHI)))
    best = None
    for k in range(-40, 41):
        psi = BT_PHI + 0.5 * k
        d = dreh_minus_y(math.cos(math.radians(psi)), math.sin(math.radians(psi)))

        def ecken_ok(s_):
            return all(rand_abstand_cad(*fp_lokal_cad(s_ * u[0], s_ * u[1], d, x, -K.BT_L / 2)) >= BT_KANTE_ECKE
                       for x in (-K.BT_B / 2, K.BT_B / 2))
        lo, hi = 30.0, 60.0
        if not ecken_ok(lo):
            continue
        for _ in range(30):
            mi = (lo + hi) / 2
            lo, hi = (mi, hi) if ecken_ok(mi) else (lo, mi)
        s_ = math.floor(lo * 100) / 100
        Yc, Zc = s_ * u[0], s_ * u[1]
        if min(rand_abstand_cad(*fp_lokal_cad(Yc, Zc, d, x, y)) for x, y in pads) < 0.3:
            continue
        spalt = rand_abstand_cad(*fp_lokal_cad(Yc, Zc, d, 0.0, -K.BT_L / 2))
        if best is None or spalt < best[3]:
            best = (s_, psi, d, spalt)
    if best is None:
        raise RuntimeError("BT1058: keine Lage im Ring")
    return best


BT_S, BT_PSI, BT_DREH, BT_SPALT = _bt_lage()
BT_X, BT_Z = BT_S * math.cos(math.radians(BT_PHI)), BT_S * math.sin(math.radians(BT_PHI))   # Modulmitte (CAD Y, Z)


def bt_lokal(x, y):
    return fp_lokal_cad(BT_X, BT_Z, BT_DREH, x, y)


def antennen_sperre_cad():
    """Sperrbereich vor/neben der Antenne bis über die Außenkante hinaus (Abb. 8-1/9-1): lokal x ±(B/2 + 5),
    y von der Antennenlinie (−L/2 + 5,1) bis 15 mm vor dem Modulende (weit außerhalb der Platine)."""
    xa = K.BT_B / 2 + K.BT_SPERR_SEITE
    ya = -K.BT_L / 2 + K.BT_ANTENNE
    yb = -K.BT_L / 2 - 15.0
    return [bt_lokal(-xa, ya), bt_lokal(xa, ya), bt_lokal(xa, yb), bt_lokal(-xa, yb)]


# Befestigung M2 (Schraubdome auf der Schallwand). Vorschlag Nutzer: H1 (−20, +46), H2 (−40, −22), H3 (+40, −22).
# H1 verschoben nach (−27, +43): bei (−20, +46) läge der Kopf 1,5 mm neben dem Kabelstecker J7 an der Kabeldurchführung
# (−14, +48). Abstand zur Außenkontur ≥ 6 mm (Prüfung pruefe_einbau), kupferfreier Kreis Ø 5 auf allen Lagen.
# Platine L: dieselben CAD-Lagen (Y, Z) – die linke Muschel ist das Spiegelbild der rechten, die Dome sitzen gleich.
BOHRUNGEN = {"H1": (-27.0, 43.0), "H2": (-40.0, -22.0), "H3": (40.0, -22.0)}
BOHRUNG_FREI = 5.0                 # kupferfreier Kreis Ø 5,0 mm (Kopf M2 Ø 3,8 + Luft)
BOHRUNG_RAND_MIN = 6.0
# Passermarken (Fiducials) auf der Platine selbst (keine Nutzenränder): 3 Stück asymmetrisch, nur oben
PASSER = [(-44.0, 5.0), (-22.0, -36.0), (0.0, 52.0)]

# Keine Haltestege mehr (Einzelplatinen ≥ 70 × 70 mm, kein Nutzen): Listen leer, Funktionen bleiben für die Prüfungen
STEGE = []
STEG_BREITE = 4.0


def steg_rechteck_cad(kante, s, tiefe_innen=1.0, tiefe_aussen=0.0):
    raise RuntimeError("Entwurf 5 hat keine Haltestege")


# =============================================================================
#  PLATZIERUNG (EINSEITIG – alle bestückten Teile oben, damit JLC „Economic PCBA“ möglich ist)
# =============================================================================
# Oberseite (F): alle bestückten Teile. Unterseite (B): nur Testpads und Lötbrücken (Kupfer, nicht bestückt), und nicht
# im 2-mm-Band an der Außenkante (dort liegt die Platine auf dem Steckrand der Schallwand).
#
# Kantenteile (Unterkante): Gehäuselöcher sind senkrechte Bohrungen (Achse −Z) -> Teile mit Drehung 0 bzw. 180
# (Betätigung/Licht/Mund nach −Z), Lage Y nach Nutzer-Vorgabe (Entwurf 5: 5 Tasten rechts unten).
#   art "mund": Vorderkante (lokal y = vorn) liegt `luft` mm UNTER der Ellipse; mit halber Breite hb > 0 wird die
#               Ecke mit dem kleinsten Kantenabstand bündig gesetzt (gekrümmte Kante: nichts ragt über die Kante).
#   art "kupfer": Kupfer der Pads hält `luft` mm Abstand zur Kante (Tasten) – Stößel ragt dann etwas über die Kante.
TASTER_KANTE = 0.2
STOESSEL = {"C110293": 2.0, "C2828254": 2.1}      # Stößelspitze lokal +y ab Footprint-Ursprung [mm] (Hersteller-DB)
KANTE_JE = {
    "R": {
        #  Ref: (Y, Drehung, Art, lokales y der Vorderkante, Luft, halbe Breite)
        "SW3": (-29.0, 0, "kupfer", 0.0, TASTER_KANTE, 0.0),   # „−“ leiser       ALPS SKRTLAE010, Stößel lokal +y
        "SW1": (-20.0, 0, "kupfer", 0.0, TASTER_KANTE, 0.0),   # „PLAY“
        "SW4": (-11.0, 0, "kupfer", 0.0, TASTER_KANTE, 0.0),   # „+“ lauter
        "J9": (0.0, 0, "mund", 5.09, 0.3, 0.0),                # USB-C rechts (Laden + USB-Audio), wie J1 auf L
        "SW5": (11.0, 0, "kupfer", 0.0, TASTER_KANTE, 0.0),    # „QUELLE“ PC <-> Handy
        "D2": (18.0, 180, "mund", 1.37, 0.0, 1.51),           # MHS110CRGBCT: Linse lokal −y -> Drehung 180°
        "SW2": (26.0, 0, "kupfer", 0.0, TASTER_KANTE, 0.0),    # „PAIR“ Panasonic EVQP7J01P (versenkt)
    },
    "L": {
        "J1": (0.0, 0, "mund", 5.09, 0.3, 0.0),     # HRO TYPE-C-31-M-12: Gehäusefront lokal y = 5,09 (EasyEDA-Umriss)
    },
}
KANTE = KANTE_JE[PLATINE]
TASTEN_TEXT = {"SW3": "−", "SW1": "PLAY", "SW4": "+", "SW5": "QUELLE", "SW2": "PAIR"}

# J8 (U.FL-Option): rechts neben dem Modul, Signalpad zeigt zum Modul-Pin 51 (lokal −x des Moduls)
J8_XC = 13.2                     # Modul-lokales x der J8-Mitte (Courtyard außerhalb der seitlichen Antennensperre ±11,5)
J8_SIGNAL = 0.7623               # Signalpad lokal +y des U.FL-Footprints


def _j8_lage():
    y51 = K.bt1058_pad(51)[1]
    Y, Z = bt_lokal(J8_XC, y51)
    return (round(Y, 4), round(Z, 4), round(BT_DREH - 90, 4))


# Oberseite, frei platziert: Ref -> (Y, Z, Drehung) in CAD-Koordinaten der jeweiligen Muschel.
# Stecker zum Innenloch: Öffnung zur Mitte, eingesteckter Gegenstecker (GASSE 3 mm) endet ≥ 0,5 mm vor dem Loch
# (Treiberhalter-Ring r 27,1 ragt durch die Platinenebene – ANNAHME: Höhe unbekannt, darum nicht über das Loch).
OBEN_JE = {
    "R": {
        "U1": (round(BT_X, 4), round(BT_Z, 4), BT_DREH),   # radial, Antenne nach außen (oben vorn)
        "J8": _j8_lage(),
        "J7": (-14.0, 47.0, dreh_oeffnung(0, 1)),          # Kabel zum Bügel: Durchführung (−14, +48) direkt darüber
        "J4": (34.1, 8.0, dreh_oeffnung(-1, 0)),           # Treiber R: Öffnung zur Mitte
        "J3": (34.8, -1.5, dreh_oeffnung(-1, 0)),          # NTC: Öffnung zur Mitte (Kabel in die Kappe)
        "J2": (34.8, -13.5, dreh_oeffnung(-1, 0)),         # Akku: Öffnung zur Mitte (Kabel in die Kappe)
        "Q4": (43.2, -12.0, 0),
        "U2": (37.0, 20.0, 0),                             # Verstärker rechts vom Modul (SPK-Pins 46–49 zeigen dorthin)
        "NT1": (37.0, 16.6, 0),                            # wird in platine() an U2-Pin 13 gesetzt
        "U6": (41.0, 12.0, 90),                            # Lastschalter unter dem Verstärker (VSYS kurz zu U2)
        "U3": (2.0, -40.0, 90),                            # MCU über den Tasten
        "U4": (-8.0, -38.0, 0),
        "Q1": (11.0, -46.5, 0),
        "Q2": (15.0, -46.5, 0),
        "Q3": (19.0, -46.5, 0),
    },
    "L": {
        "J6": (-14.0, 47.0, dreh_oeffnung(0, 1)),
        "J5": (-14.0, -34.5, dreh_oeffnung(0, 1)),         # Treiber L: Öffnung zur Mitte
        "U5": (-2.0, -45.0, 0),
        "U8": (1.0, -39.5, 0),                             # Umschalter TPS2116 (Entwurf 6, 01.12.2026) nahe Lader-Eingang U5 Pin 1
        "D1": (7.0, -49.0, 90),
    },
}
OBEN = OBEN_JE[PLATINE]
OEFFNUNG_JE = {"R": {"J7": (0, 1), "J4": (-1, 0), "J3": (-1, 0), "J2": (-1, 0), "J9": (0, -1)},
               "L": {"J6": (0, 1), "J5": (0, 1), "J1": (0, -1)}}
OEFFNUNG = OEFFNUNG_JE[PLATINE]
HF_ENG = 0.6


def HF_PFAD():
    """Segmente der HF-Leitung in CAD-Koordinaten: [((Y0, Z0), (Y1, Z1), Breite), …] (leer auf Platine L).
    Modul-Pin 51 (rechte Padreihe, 1 mm innerhalb der Antennenlinie) -> 0,6 mm zwischen den GND-Pads 50/52 hinaus ->
    50-Ω-Leitung parallel zur Antennenlinie -> Signalpad J8."""
    if PLATINE != "R":
        return []
    px, py, sx, _ = K.bt1058_pad(51)
    x_eng = px + sx / 2 + 0.2 + HF_BREITE / 2          # Ende des schmalen Stücks: Kappe der breiten Bahn 0,2 mm vor Pad
    x_sig = J8_XC - J8_SIGNAL
    return [(bt_lokal(px, py), bt_lokal(x_eng, py), HF_ENG), (bt_lokal(x_eng, py), bt_lokal(x_sig, py), HF_BREITE)]


PASSIV_PRAEFIX = ("R", "C")
# Schottky-Dioden (Entwurf 6) setzt der Platzierer wie R/C neben ihren Anker (D1 auf L und D2/D3… feste Plätze stehen in OBEN/KANTE)
DIODEN_AUTO = {"R": ("D3", "D4", "D5"), "L": ()}[PLATINE]
STECKER_OBEN = {"R": ("J2", "J3", "J4", "J7"), "L": ("J5", "J6")}[PLATINE]
# Gassentiefe vor der Öffnung: eingesteckter Gegenstecker JST SHR/PHR ragt ≈ 2,5 mm (SH) bzw. ≈ 3 mm (PH) aus der
# Buchse (ANNAHME nach Herstellerzeichnung, am Muster prüfen)
GASSE = 3.0
UNTEN_PRAEFIX = ("LB", "TP")

# 3D-Modelle: KiCad-Standardmodell, automatisch auf das EasyEDA-Lötbild ausgerichtet (Pad-Abgleich), sonst eigenes Modell aus
# bauteilmodelle.py (BAUTEILMODELLE, farbig, innerhalb der Quader-Hülle), sonst schlichter Quader
STD_MODELL = {
    "JLC_R0603": ("Resistor_SMD", "R_0603_1608Metric"), "JLC_C0603": ("Capacitor_SMD", "C_0603_1608Metric"),
    "JLC_D_SMF_SOD-123FL": ("Diode_SMD", "D_SOD-123F"), "JLC_SOT-23-6_USBLC6": ("Package_TO_SOT_SMD", "SOT-23-6"),
    "JLC_SOT-23-6_TPS22917": ("Package_TO_SOT_SMD", "SOT-23-6"), "JLC_SOT-23-5_TPS7A02": ("Package_TO_SOT_SMD", "SOT-23-5"),
    "JLC_SOT-23-3": ("Package_TO_SOT_SMD", "SOT-23"), "JLC_SOT-583-8_TPS2116DRL": ("Package_TO_SOT_SMD", "SOT-583-8"), "JLC_SOT-23-3_AO3401A": ("Package_TO_SOT_SMD", "SOT-23"),
    "JLC_WSON-8_2x2_BQ25172": ("Package_SON", "WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm"),
    "JLC_WQFN-20_4x4_TPA6130A2": ("Package_DFN_QFN", "WQFN-20-1EP_4x4mm_P0.5mm_EP2.7x2.7mm"),
    "JLC_TSSOP-20_CH32V003": ("Package_SO", "TSSOP-20_4.4x6.5mm_P0.65mm"),
    "JLC_JST_SH_SM02B-SRSS-TB": ("Connector_JST", "JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal"),
    "JLC_JST_SH_SM07B-SRSS-TB": ("Connector_JST", "JST_SH_SM07B-SRSS-TB_1x07-1MP_P1.00mm_Horizontal"),
    "JLC_D_SOD-123_B5819W": ("Diode_SMD", "D_SOD-123"),
    "JLC_UFL_Hirose_U.FL-R-SMT-1": ("Connector_Coaxial", "U.FL_Hirose_U.FL-R-SMT-1_Vertical"),
}
QUADER = {
    "Feasycom_FSC-BT1058": (0.0, 0.0, K.BT_B, K.BT_L, 2.2),
}
MODELL_DIR = "kopfhoerer.3dshapes"
# Sonderbauteile mit eigenem, detailliertem Modell (generator/bauteilmodelle.py, FreeCAD). Sie bleiben in der Hülle des
# früheren Quaders (quader_daten() liefert weiter Mitte/Maße für Versatz und Hüllenprüfung); Quader-Stand: pcb/archiv/3dshapes_quader/
BAUTEILMODELLE = {"JLC_USB-C_HRO_TYPE-C-31-M-12", "JLC_JST_PH_S2B-PH-SM4-TB", "JLC_SW_Alps_SKRTLAE010",
                  "SW_Panasonic_EVQP7J01P", "JLC_LED_RGB_MHS110CRGBCT_seitlich", "Feasycom_FSC-BT1058"}


def uid(*t):
    return str(uuid.uuid5(NS, "/".join(str(x) for x in t)))


# =============================================================================
#  REGELN (Projektdatei, DRU)
# =============================================================================
# -----------------------------------------------------------------------------
#  HF-Leitung Modul-Pin 51 -> J8 (U.FL, Option externe Antenne): koplanare Leitung mit Massefläche darunter (CPWG)
# -----------------------------------------------------------------------------
# Formel: konforme Abbildung nach Wadell, „Transmission Line Design Handbook“ (1991) Gl. 3.4.3.1:
#   k = w/(w+2g), k3 = tanh(πw/4h)/tanh(π(w+2g)/4h), q = K(k')/K(k) · K(k3)/K(k3'),
#   ε_eff = (1 + ε_r·q)/(1 + q), Z0 = 60π/√ε_eff · 1/(K(k)/K(k') + K(k3)/K(k3')); K über das arithm.-geom. Mittel.
# Lagenaufbau JLC: 2 Lagen 1,6 mm -> Dielektrikum h ≈ 1,53 mm (1,6 − 2 × 35 µm), ε_r 4,5 (JLC FR-4 Kern);
#   4 Lagen JLC04161H-7628 -> L1–L2 Prepreg 7628, h = 0,2104 mm, ε_r 4,4. Kupferdicke vernachlässigt (macht Z0 um
#   ≈ 1 Ω kleiner). Spalt g = 0,2 mm = Abstand, den die GND-Flächen ohnehin halten (Zone-Clearance 0,2 mm, siehe
#   fertigstellen), und die Breite, die 50 Ω am nächsten kommt:
#   2 Lagen: w = 1,24 mm -> Z0 ≈ 50 Ω, ε_eff 2,8; 4 Lagen: w = 0,38 mm -> Z0 ≈ 50 Ω (Gegenprobe am Bestelltag mit
#   dem JLC-Impedanzrechner, Modell „Coplanar Waveguide with ground, coated“). Leitung 11,1 mm ≈ 0,16 λ bei 2,4 GHz
#   (λ_eff = c/(f·√ε_eff) ≈ 70 mm bei 4 Lagen) – kurz, ein kleiner Fehlabgleich wirkt sich wenig aus.
def _K_verh(k):
    """K(k)/K(k') (vollständiges elliptisches Integral 1. Art, AGM)."""
    def agm(x, y):
        for _ in range(60):
            x, y = (x + y) / 2, math.sqrt(x * y)
        return x

    def K(m):
        return math.pi / (2 * agm(1.0, math.sqrt(1 - m * m)))
    return K(k) / K(math.sqrt(1 - k * k))


def cpwg_z0(w, g, h, er):
    k = w / (w + 2 * g)
    k3 = math.tanh(math.pi * w / (4 * h)) / math.tanh(math.pi * (w + 2 * g) / (4 * h))
    a, b = _K_verh(k), _K_verh(k3)
    q = b / a
    eeff = (1 + er * q) / (1 + q)
    return 60 * math.pi / math.sqrt(eeff) / (a + b), eeff


HF_H, HF_ER = (1.53, 4.5) if LAGEN == 2 else (0.2104, 4.4)
HF_SPALT = 0.2
HF_BREITE = min((round(0.02 * i, 2) for i in range(8, 120)), key=lambda w: abs(cpwg_z0(w, HF_SPALT, HF_H, HF_ER)[0] - 50))
LADEWEG_BREITE = float(os.environ.get("KH_LADEWEG_BREITE", "0.6"))   # Entwurf 7: Bahnbreite Ladeweg [mm]
HF_Z0, HF_EEFF = cpwg_z0(HF_BREITE, HF_SPALT, HF_H, HF_ER)

NETZKLASSEN = (   # Name, Bahn, Abstand, Muster
    ("Default", 0.15, 0.15, []),      # JLC 0,15/0,15 mm (Auftrag), Signale
    ("GND", 0.25, 0.15, ["GND"]),
    # Akku/USB-Leistung: breite Bahnen (Pads groß genug: J1, J2, Q4, U5, U6, D1)
    ("Leistung", 0.35, 0.15, ["VBAT", "BAT_RAW", "VBUS_L"]),
    # Entwurf 7: Ladeweg (Kabelstecker J9/J1 -> U8 -> Lader -> Akku): Freerouting 0,35 mm, danach in ladeweg_verbreitern() so breit wie frei (bis LADEWEG_BREITE)
    ("Ladeweg", 0.35, 0.15, ["VBUS_R", "LADER_VIN", "VBAT_LADE"]),
    # Verstärker-Versorgung und Kopfhörer-Ausgänge: 0,3 mm (QFN-Raster 0,5: 0,5 − 0,125 − 0,15 = 0,225 ≥ 0,15)
    ("Audio", 0.3, 0.15, ["VSYS", "VAMP", "HP_R", "HP_L", "HP_GND"]),
    # HF-Leitung zur U.FL-Option (Breite/Spalt siehe oben, Leitung wird im Generator fest gelegt, nicht geroutet)
    ("HF", HF_BREITE, HF_SPALT, ["RF_EXT"]),
)


def regeln():
    p = json.loads((PROJ / f"{PROJEKT}.kicad_pro").read_text(encoding="utf-8"))
    ds = p["board"]["design_settings"]
    # JLC (Fähigkeitsliste): 1–2 Lagen Bahn/Abstand ≥ 0,127 mm (5 mil), 4 Lagen ≥ 0,09 mm; Netzklassen 0,15/0,15
    # (Auftrag). Freerouting verengt Bahnen an Feinraster-Pads (WSON/WQFN 0,5 mm) trotz „automatic_neckdown=false“ auf
    # kurzen Stücken bis 0,09 mm (gemessen 29.10.2026, LADER_TMR an U5) -> Mindestbreite 0,127 (2 Lagen) bzw. 0,09 mm
    # (4 Lagen = JLC-Minimum 3,5 mil, ohne Aufpreis). Via 0,3 mm Bohrung / 0,6 mm Ring, Kupfer–Kante 0,3 mm, Loch–Loch 0,5 mm
    ds["rules"].update({
        "min_clearance": 0.15, "min_track_width": 0.127 if LAGEN == 2 else 0.09, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.2,
        "min_via_annular_width": 0.13, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25,
        "min_hole_to_hole": 0.25, "min_text_height": 0.8, "min_text_thickness": 0.12, "min_silk_clearance": 0.1,
        "min_connection": 0.09, "solder_mask_to_copper_clearance": 0.0,
    })
    ds["track_widths"] = [0.0, 0.2, 0.3, 0.4, 0.5, LADEWEG_BREITE]
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}]
    ds.setdefault("rule_severities", {}).update({
        "footprint_type_mismatch": "ignore",     # USB-C/Taster: SMD mit Halte-/Schirmbohrungen
        "lib_footprint_mismatch": "ignore",      # Footprints werden im Generator mit 3D-Modellen ergänzt
        "lib_footprint_issues": "ignore",
    })
    ds["defaults"]["silk_text_size_h"] = 0.8
    ds["defaults"]["silk_text_size_v"] = 0.8
    ds["defaults"]["silk_text_thickness"] = 0.12
    basis = dict(p["net_settings"]["classes"][0])
    klassen, muster = [], []
    for i, (name, tw, cl, mu) in enumerate(NETZKLASSEN):
        k = dict(basis)
        k.update({"name": name, "track_width": tw, "clearance": cl, "via_diameter": 0.6, "via_drill": 0.3,
                  "priority": 2147483647 if name == "Default" else i})
        klassen.append(k)
        muster += [{"netclass": name, "pattern": m} for m in mu]
    p["net_settings"]["classes"] = klassen
    p["net_settings"]["netclass_patterns"] = muster
    p["net_settings"]["netclass_assignments"] = None
    p["boards"] = []
    (PROJ / f"{PROJEKT}.kicad_pro").write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PROJ / f"{PROJEKT}.kicad_dru").write_text(DRU, encoding="utf-8")
    print(f"Regeln: JLC {LAGEN} Lagen 0,15/0,15, Via 0,3/0,6, Kupfer–Kante 0,3 mm (Taster {TASTER_KANTE}); HF "
          f"{HF_BREITE}/{HF_SPALT} mm = {HF_Z0:.1f} Ω; Netzklassen "
          + ", ".join(f"{n} {w}" for n, w, _, _ in NETZKLASSEN))


DRU = """(version 1)
# Kopfhörer-Platine Entwurf 6 – Zusatzregeln (JLCPCB 2 Lagen; spätere Regeln haben Vorrang)
# Bohrung–Bohrung verschiedener Netze wie JLCPCB: 0,5 mm
(rule "Bohrungen verschiedene Netze"
  (condition "A.NetName != B.NetName && A.Type != 'Pad' || A.NetName != B.NetName && B.Type != 'Pad'")
  (constraint hole_to_hole (min 0.5mm)))
# Bohrungen im Bauteil (ALPS SKRTLAE010: Positionierstifte Ø 0,9 mm nahe der Lötpads, Hersteller-Lötbild)
(rule "Bohrung im Bauteil"
  (condition "A.Parent == B.Parent")
  (constraint hole_clearance (min 0.05mm)))
# Feinraster im Bauteil (USB-C 0,5 mm, WQFN/WSON 0,5 mm): Pad–Pad nach Hersteller-Lötbild
(rule "Feinraster im Bauteil"
  (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.Parent == B.Parent")
  (constraint clearance (min 0.1mm)))
# Wärme: Thermik mit mindestens einem Steg ausreichend (kleine Pads)
(rule "Thermik ein Steg"
  (constraint min_resolved_spokes 1))
# Akku-/USB-Leistungsteile ohne Wärmefallen an GND (kurzer, niederohmiger Rückweg)
(rule "Leistung massiv"
  (condition "A.memberOfFootprint('J1') || A.memberOfFootprint('J9') || A.memberOfFootprint('J2') || A.memberOfFootprint('D1') || A.memberOfFootprint('D3') || A.memberOfFootprint('U2') || A.memberOfFootprint('U5')")
  (constraint zone_connection solid))
# Taster an der Unterkante: Kupfer–Kante auf JLC-Minimum 0,2 mm (Stößel näher an die Gehäuseöffnung, Entwurf 2)
(rule "Taster an der Kante"
  (condition "A.memberOfFootprint('SW1') || A.memberOfFootprint('SW2') || A.memberOfFootprint('SW3') || A.memberOfFootprint('SW4') || A.memberOfFootprint('SW5')")
  (constraint edge_clearance (min 0.19mm)))
# Massefläche an der HF-Leitung und am U.FL-Stecker: volle Anbindung (kurzer Masse-Rückweg)
(rule "HF Masse massiv"
  (condition "A.memberOfFootprint('J8') || A.memberOfFootprint('J108')")
  (constraint zone_connection solid))
"""


# =============================================================================
#  3D-MODELLE
# =============================================================================
def _modell_ausrichtung(unser, std_lib, std_name):
    """Drehung/Versatz des Standard-Footprints auf unseren (EasyEDA-)Footprint (Pad-Abgleich)."""
    import pcbnew
    std = pcbnew.FootprintLoad(f"/usr/share/kicad/footprints/{std_lib}.pretty", std_name)
    if std is None:
        return None
    a = {}
    for p in unser.Pads():
        a.setdefault(p.GetNumber(), []).append((p.GetFPRelativePosition().x / 1e6, p.GetFPRelativePosition().y / 1e6))
    b = {}
    for p in std.Pads():
        b.setdefault(p.GetNumber(), []).append((p.GetFPRelativePosition().x / 1e6, p.GetFPRelativePosition().y / 1e6))
    gem = [n for n in a if n and n in b and len(a[n]) == 1 and len(b[n]) == 1]
    if len(gem) < 2:
        return None
    best = None
    for r in (0, 90, 180, 270):
        c, s = round(math.cos(math.radians(r))), round(math.sin(math.radians(r)))
        rb = {n: (b[n][0][0] * c + b[n][0][1] * s, -b[n][0][0] * s + b[n][0][1] * c) for n in gem}
        dx = sum(a[n][0][0] - rb[n][0] for n in gem) / len(gem)
        dy = sum(a[n][0][1] - rb[n][1] for n in gem) / len(gem)
        err = sum(math.hypot(a[n][0][0] - rb[n][0] - dx, a[n][0][1] - rb[n][1] - dy) for n in gem) / len(gem)
        if best is None or err < best[0]:
            best = (err, r, dx, dy)
    err, r, dx, dy = best
    if err > 0.25:
        return None
    modell = None
    for m in std.Models():
        modell = m.m_Filename.replace(".wrl", ".step")
    return (modell, (dx, -dy, 0.0), r) if modell else None


def quader_daten():
    """Hülle (Quader) aus dem EasyEDA-3D-Umriss (fremd_footprints.json): Mitte/Maße für den Modell-Versatz; Quader-Modell
    nur für Footprints ohne Standardmodell und ohne BAUTEILMODELLE, bei diesen ist es die Hüllenvorgabe (Hüllenprüfung)."""
    q = dict(QUADER)
    for name, t in K.FREMD.items():
        if name in STD_MODELL:
            continue
        xs = [p["x"] for p in t["pads"]]
        ys = [p["y"] for p in t["pads"]]
        u = t["umriss"]
        b_, t_ = (u["t"], u["b"]) if u.get("dreh", "0,0,0").split(",")[-1] in ("90", "270") else (u["b"], u["t"])
        mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        if name == "JLC_USB-C_HRO_TYPE-C-31-M-12":
            my = (5.09 + (5.09 - 7.35)) / 2      # Gehäuse 7,35 mm lang, Front lokal y = 5,09
            t_ = 7.35
        if name == "JLC_LED_RGB_MHS110CRGBCT_seitlich":
            mx, my = u["x"], u["y"]
        if name == "JLC_SW_Alps_SKRTLAE010":
            my, t_ = (1.21 - 1.4) / 2, 2.61    # Gehäuse ohne Stößel (Stößelspitze nur über STOESSEL im Layout, nicht im 3D-Modell)
        q[name] = (round(mx, 3), round(my, 3), round(b_, 3), round(t_, 3), t["hoehe"])
    return q


def modelle_erzeugen(umg):
    """3D-Modelle mit FreeCAD (freecadcmd) erzeugen – nur wenn sie fehlen. Liegen in kopfhoerer.3dshapes/.
    BAUTEILMODELLE: eigene, farbige Nachbauten aus bauteilmodelle.py (nicht wieder als Quader); übrige: schlichter Quader."""
    import subprocess
    d = PROJ / MODELL_DIR
    d.mkdir(exist_ok=True)
    q = quader_daten()
    fehlen = {n: v for n, v in q.items() if not (d / f"{n}.step").exists()}
    if not fehlen:
        return
    env = dict(os.environ, HOME=str(umg), KH_MODELL_DIR=str(d))
    eigene = sorted(n for n in fehlen if n in BAUTEILMODELLE)
    if eigene:
        env["KH_NUR"] = ",".join(eigene)
        subprocess.run(["freecadcmd", str(Path(__file__).resolve().parent / "bauteilmodelle.py")], check=True, env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"3D-Bauteilmodelle erzeugt: {', '.join(eigene)}")
    fehlen = {n: v for n, v in fehlen.items() if n not in BAUTEILMODELLE}
    if not fehlen:
        return
    skript = Path(umg) / "quader.py"
    zeilen = ["import FreeCAD, Part, Import"]
    for n, (mx, my, b, t, h) in fehlen.items():
        zeilen.append(f"b = Part.makeBox({b}, {t}, {h}, FreeCAD.Vector({-b / 2}, {-t / 2}, 0))")
        zeilen.append("d = FreeCAD.newDocument('q'); o = d.addObject('Part::Feature', 'Koerper'); o.Shape = b")
        zeilen.append(f"Import.export([o], {str(d / (n + '.step'))!r}); FreeCAD.closeDocument('q')")
    skript.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    subprocess.run(["freecadcmd", str(skript)], check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"3D-Quader erzeugt: {', '.join(sorted(fehlen))}")


def modell_setzen(fp, name):
    import pcbnew
    m = fp.Models()
    while len(m):
        m.pop()
    neu = pcbnew.FP_3DMODEL()
    if name in STD_MODELL:
        aus = _modell_ausrichtung(fp, *STD_MODELL[name])
        if aus:
            neu.m_Filename = aus[0]
            neu.m_Offset = pcbnew.VECTOR3D(*aus[1])
            neu.m_Rotation = pcbnew.VECTOR3D(0, 0, aus[2])
            m.append(neu)
            return
    q = quader_daten()
    if name in q:
        mx, my = q[name][:2]
        neu.m_Filename = f"${{KIPRJMOD}}/{MODELL_DIR}/{name}.step"
        neu.m_Offset = pcbnew.VECTOR3D(mx, -my, 0)
        m.append(neu)


# =============================================================================
#  PLATINE
# =============================================================================
def _alle_cu():
    import pcbnew
    return (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu) if LAGEN == 4 else (pcbnew.F_Cu, pcbnew.B_Cu)


def _V(Y, Z):
    import pcbnew
    x, y = kicad(Y, Z)
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def _C(v):
    import pcbnew
    return cad(pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))


def _kreis(cx, cy, d, n=32):
    return [(cx + d / 2 * math.cos(2 * math.pi * k / n), cy + d / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]


def regelflaeche(board, name, punkte_cad, lagen, bahnen=True, vias=True, flaeche=True, bauteile=False, pads=False):
    import pcbnew
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    for ly in lagen:
        ls.AddLayer(ly)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(bahnen)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowZoneFills(flaeche)
    z.SetDoNotAllowPads(pads)
    z.SetDoNotAllowFootprints(bauteile)
    ol = z.Outline()
    ol.NewOutline()
    for Y, Z in punkte_cad:
        v = _V(Y, Z)
        ol.Append(v.x, v.y)
    board.Add(z)
    return z


def _pads_welt(fp, lage=None):
    """Eckpunkte aller Kupfer-Pads (KiCad mm)."""
    import pcbnew
    pts = []
    for p in fp.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            continue
        ly = lage if lage is not None else (pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu)
        if not p.IsOnLayer(ly):
            ly = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        poly = p.GetEffectivePolygon(ly)
        for i in range(poly.OutlineCount()):
            o = poly.Outline(i)
            for k in range(o.PointCount()):
                q = o.CPoint(k)
                pts.append((q.x / 1e6, q.y / 1e6))
    return pts


def kante_setzen(fp, ref):
    """Kantenteil nach KANTE positionieren (Drehung fest, nur Z wird bestimmt)."""
    import pcbnew
    Y, dreh, art, vorn, luft, hb = KANTE[ref]
    fp.SetOrientationDegrees(dreh)
    if art == "mund":
        # Vorderkante: lokal +y (Drehung 0) bzw. −y (Drehung 180) zeigt nach −Z. Mit hb > 0: die Ecke an der höher
        # liegenden Kante (gekrümmte Unterkante) wird bündig, nichts ragt über die Kante.
        Zf = max(z_unten(Y - hb), z_unten(Y + hb)) - luft
        fp.SetPosition(_V(Y, Zf + vorn))
        return
    poly = umriss_kicad()
    Z = z_unten(Y) + 3.0
    for _ in range(6):                       # Kupfer exakt auf `luft` mm Randabstand
        fp.SetPosition(_V(Y, Z))
        d = min(rand_abstand(p, poly) for p in _pads_welt(fp))
        Z -= d - luft - 0.005
    fp.SetPosition(_V(Y, Z))


def courtyard_cad(fp):
    import pcbnew
    ly = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    bb = fp.GetCourtyard(ly).BBox()
    if bb.GetWidth() == 0:
        bb = fp.GetBoundingBox(False)
    x0, y0, x1, y1 = bb.GetLeft() / 1e6, bb.GetTop() / 1e6, bb.GetRight() / 1e6, bb.GetBottom() / 1e6
    return x0, y0, x1, y1


def board_mit_bauteilen(netzliste):
    import pcbnew
    comps, nets = lies_netzliste_ts(netzliste)
    T = {t.ref: t for t in K.bauteile()}
    if PCB.exists():
        PCB.unlink()
    board = pcbnew.NewBoard(str(PCB))
    board.SetCopperLayerCount(LAGEN)
    if LAGEN == 4:
        board.SetLayerName(pcbnew.In1_Cu, "In1.Cu")
        board.SetLayerName(pcbnew.In2_Cu, "In2.Cu")
        board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)      # In1 = durchgehende GND-Ebene
        board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_SIGNAL)     # In2 = Signale + GND-Fläche
    netinfo = {}
    for name in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    pin_netz = {k: name for name, kn in nets.items() for k in kn}
    fps = {}
    for ref, c in comps.items():
        nick, name = c["footprint"].split(":")
        libpfad = str(PROJ / f"{K.LIB}.pretty") if nick == K.LIB else f"/usr/share/kicad/footprints/{nick}.pretty"
        fp = pcbnew.FootprintLoad(libpfad, name)
        if fp is None:
            raise RuntimeError(f"Footprint {c['footprint']} nicht gefunden")
        fp.SetFPID(pcbnew.LIB_ID(nick, name))
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['tstamp']}"))
        fp.SetSheetname("Root")
        fp.SetSheetfile(f"{PROJEKT}.kicad_sch")
        t = T[ref]
        fp.GetField("Description").SetText(t.beschr)
        felder = {k: v for k, v in c["props"].items() if not k.startswith(("ki_", "Sheet"))}
        for feld, wert in felder.items():
            fp.SetField(feld, wert)
            fl = fp.GetField(feld)
            fl.SetLayer(pcbnew.F_Fab)
            fl.SetVisible(False)
        fp.SetExcludedFromBOM(not t.in_bom)
        if not t.in_bom or t.dnp:
            fp.SetExcludedFromPosFiles(True)
        if t.dnp:
            fp.SetDNP(True)
        modell_setzen(fp, name)
        board.Add(fp)
        for pad in fp.Pads():
            n = pin_netz.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(netinfo[n])
        fps[ref] = fp
    return board, fps, netinfo, nets, comps


def lies_netzliste_ts(pfad):
    """Wie K.lies_netzliste, zusätzlich mit tstamp (Symbol-UUID) für die Schaltplan-Parität."""
    t = K.sx_parse(Path(pfad).read_text(encoding="utf-8"))
    comps, nets = K.lies_netzliste(pfad)
    for c in K.sx_find(K.sx_find(t, "components")[0], "comp"):
        comps[K.sx_find(c, "ref")[0][1]]["tstamp"] = K.sx_find(c, "tstamps")[0][1]
    return comps, nets


# Platzierer: Anker (Bauteil, Pad) je R/C/Testpad/Lötbrücke – das Teil kommt möglichst nah an dieses Pad
ANKER_JE = {
    "R": {
        "C3": ("Q4", "2"), "C4": ("U6", "4"), "C5": ("U4", "1"), "C6": ("U4", "5"),
        "C7": ("U3", "6"), "C8": ("U1", "33"), "C9": ("U1", "33"), "C10": ("U1", "36"), "C11": ("U1", "35"),
        "C12": ("U1", "31"), "C17": ("U2", "18"), "C18": ("U2", "15"), "C19": ("U2", "20"), "C20": ("U2", "12"),
        "C21": ("U3", "9"), "C22": ("U3", "9"), "R7": ("U6", "3"), "R8": ("U6", "5"), "R6": ("U3", "20"),
        "R35": ("Q4", "1"), "R13": ("U1", "34"), "R14": ("U1", "34"), "R17": ("U1", "17"), "R15": ("U1", "13"),
        "R16": ("U1", "14"), "R36": ("U1", "39"), "C13": ("U2", "2"), "C14": ("U2", "1"), "C15": ("U2", "4"),
        "C16": ("U2", "5"), "R20": ("U2", "6"), "R18": ("U2", "7"), "R19": ("U2", "8"), "R21": ("SW1", "1"),
        "R22": ("SW2", "1"), "R23": ("D2", "4"), "R24": ("D2", "3"), "R25": ("D2", "2"), "R26": ("Q1", "1"),
        "R27": ("Q2", "1"), "R28": ("Q3", "1"), "R9": ("U3", "6"), "R10": ("U3", "6"), "C23": ("U1", "49"),
        "R29": ("U3", "5"), "R30": ("U3", "5"), "R31": ("U3", "5"),
        "TP1": ("U3", "9"), "TP2": ("J7", "4"), "TP3": ("Q4", "2"), "TP4": ("U6", "6"), "TP5": ("U3", "18"),
        "TP6": ("U1", "13"), "TP7": ("U1", "14"), "TP8": ("U1", "15"), "TP9": ("U1", "16"), "TP10": ("U1", "8"),
        "TP11": ("U1", "31"), "TP12": ("U3", "1"),
        # Entwurf 5: Tastenleiter (R37 Pull-up + C24 an PD4, R38/R39 an den Tasten)
        "R37": ("U3", "1"), "C24": ("U3", "1"), "R38": ("SW4", "2"), "R39": ("SW5", "2"),
        # Entwurf 6: USB-C J9, Schottky-ODER für den Verstärker, VCHG-Lötbrücke
        "R40": ("J9", "A5"), "R41": ("J9", "B5"), "R42": ("J9", "A4"), "D3": ("J9", "A4"),
        "D4": ("U2", "20"), "D5": ("U2", "20"), "C25": ("U1", "39"), "LB1": ("U1", "39"),
        # Entwurf 7: Hotplug-Dämpfung (C28/R46 an J9 VBUS), VCHG-Vorwiderstand R47 am Modul-Pin 39, D5-Vorwiderstand R48
        "C28": ("J9", "A4"), "R46": ("J9", "A4"), "R47": ("U1", "39"), "R48": ("U2", "20"),
    },
    "L": {
        "C1": ("U5", "1"), "C2": ("U5", "8"), "R3": ("U5", "2"), "R4": ("U5", "7"), "R5": ("U5", "6"),
        "R1": ("J1", "A5"), "R2": ("J1", "B5"), "LB7": ("U5", "3"), "R32": ("U5", "3"),
        "R45": ("J1", "A4"), "C29": ("J1", "A4"), "R49": ("J1", "A4"), "R43": ("U8", "4"), "R44": ("U8", "4"), "C26": ("U8", "3"), "C27": ("U8", "6"),
        "TP13": ("U5", "1"), "TP14": ("U5", "9"), "TP15": ("U5", "8"), "TP16": ("U5", "5"),
    },
}
ANKER = ANKER_JE[PLATINE]
# Reihenfolge des Platzierers: Abblock-C an Feinraster-ICs zuerst
ZUERST_JE = {"R": ["C19", "C20", "D4", "D5", "C17", "C18", "C13", "C14", "C15", "C16", "C21", "C22", "C8", "C9", "C10", "C11",
                   "C12", "C5", "C6", "C4", "R8", "R7"],
             "L": ["C1", "C2", "R3", "R4", "R5", "C26", "C27"]}
UNTEN_ZUERST = ZUERST_JE[PLATINE]
TEXT_H = 0.8                      # Siebdruck-Texthöhe [mm]
# Entwurf 5: viel Fläche -> großzügigere Gassen zwischen den Courtyards (2 Lagen routbar halten)
ABSTAND_UNTEN = float(os.environ.get("KH_ABSTAND_UNTEN", "0.35"))  # Luft zwischen R/C-Courtyards (Platzierer)
ABSTAND_OBEN = float(os.environ.get("KH_ABSTAND_OBEN", "0.8"))     # Luft R/C oben zu großen Teilen (Routing-Gassen)
# Unterseite (CAD Y0, Z0, Y1, Z1): Platinenname + Datum (links oben im Ring, weit weg von allen Ankern)
NAME_BOX = (-42.0, 27.0, -16.0, 19.0)
STEG_MLCC = 3.5


def _rect_frei(r, belegt, abstand=0.0):
    x0, y0, x1, y1 = r
    for a in belegt:
        if x0 < a[2] + abstand and x1 > a[0] - abstand and y0 < a[3] + abstand and y1 > a[1] - abstand:
            return False
    return True


def _rect_in_platine(r, poly, luft, aussen=0.0):
    """Rechteck auf der Platine: ≥ luft zu Außenkante und Innenloch, zusätzlich ≥ aussen zur Außenkante (Steckrand-
    Band auf der Unterseite). Prüfpunkte: Ecken, Kantenmitten, Mitte (Loch ist konvex von außen -> Kantenmitten nötig)."""
    x0, y0, x1, y1 = r
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (xm, y0), (xm, y1), (x0, ym), (x1, ym)):
        if rand_abstand_loch(p) < luft or rand_abstand_aussen(p) < max(luft, aussen):
            return False
    return True


def _box(pts):
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def sperr_rechtecke(board, fps, oben):
    """Rechtecke (KiCad mm), in denen der Platzierer auf der Seite nichts setzt."""
    r = []
    if PLATINE == "R":
        r.append(_box([kicad(*q) for q in antennen_sperre_cad()]))       # Antennenbereich (alle Lagen) bis außen
    for (Y, Z) in BOHRUNGEN.values():
        x, y = kicad(Y, Z)
        h = BOHRUNG_FREI / 2 + 0.2
        r.append((x - h, y - h, x + h, y + h))
    for (Y, Z) in PASSER:
        x, y = kicad(Y, Z)
        r.append((x - 1.6, y - 1.6, x + 1.6, y + 1.6))
    for fp in fps.values():                                      # Bohrungen/THT-Pads
        for p in fp.Pads():
            if p.GetDrillSize().x > 0:
                bb = p.GetBoundingBox()
                r.append((bb.GetLeft() / 1e6 - 0.3, bb.GetTop() / 1e6 - 0.3, bb.GetRight() / 1e6 + 0.3,
                          bb.GetBottom() / 1e6 + 0.3))
    if oben:
        for ref, fp in fps.items():                              # schon gesetzte Teile der Oberseite
            if ref in OBEN or ref in KANTE:
                x0, y0, x1, y1 = courtyard_cad(fp)
                d = ABSTAND_OBEN - ABSTAND_UNTEN
                r.append((x0 - d, y0 - d, x1 + d, y1 + d))
        for ref in STECKER_OBEN:                                 # Gasse vor der Steckeröffnung (Gegenstecker)
            r.append(_box([kicad(*q) for q in gasse_cad(fps[ref], ref)]))
        for box in text_boxen(fps):                              # Siebdruck-Texte der Oberseite
            r.append(box)
        for a_, b_, _ in HF_PFAD():                              # HF-Leitung + Spalt + Via-Zaun freihalten
            r.append(_box([kicad(*q) for q in segment_rechteck(a_, b_, HF_BREITE / 2 + HF_SPALT + 0.9)]))
    else:
        r.append(_box([kicad(NAME_BOX[0], NAME_BOX[1]), kicad(NAME_BOX[2], NAME_BOX[3])]))
    return r


def gasse_cad(fp, ref):
    """Rechteck (CAD) vor der Steckeröffnung: Courtyard-Breite × GASSE (eingesteckter Gegenstecker)."""
    d = fp.GetOrientationDegrees()
    p = fp.GetPosition()
    x0, x1, yv = _courtyard_lokal(fp)
    Yc, Zc = cad(p.x / 1e6, p.y / 1e6)
    return [fp_lokal_cad(Yc, Zc, d, x, y) for x, y in ((x0, yv), (x1, yv), (x1, yv + GASSE), (x0, yv + GASSE))]


def _courtyard_lokal(fp):
    """(x0, x1, y_vorn) des Courtyards im Footprint-Koordinatensystem (Öffnung = lokal +y)."""
    import pcbnew
    xs, ys = [], []
    for it in fp.GraphicalItems():
        if it.GetLayer() == pcbnew.F_CrtYd and it.GetClass() == "PCB_SHAPE":
            for q in (it.GetStart(), it.GetEnd()):
                lx, ly = _lokal(fp, q)
                xs.append(lx)
                ys.append(ly)
    return min(xs), max(xs), max(ys)


def _lokal(fp, q):
    """Welt-Punkt (KiCad, nm) -> Footprint-lokal (mm)."""
    p = fp.GetPosition()
    dx, dy = (q.x - p.x) / 1e6, (q.y - p.y) / 1e6
    t = math.radians(fp.GetOrientationDegrees())
    # Umkehrung von x' = x cos + y sin, y' = −x sin + y cos
    return (dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t))


def _beschriftung_box(fp, text):
    """Platz für die Beschriftung rechts neben dem Bauteil (Testpads, Lötbrücken) [KiCad mm, relativ zur Mitte]."""
    w = 0.95 * TEXT_H * len(text) + 0.3
    x0, y0, x1, y1 = courtyard_cad(fp)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (x1 - cx, -TEXT_H / 2 - 0.3, x1 - cx + 0.15 + w, TEXT_H / 2 + 0.3), w


def mlcc_sperre():
    """Entwurf 5: keine Haltestege -> keine MLCC-Sperre."""
    return []


def platzieren(board, fps, oben):
    """Gieriger Platzierer: oben die R/C 0603, unten Testpads/Lötbrücken. Je Teil Spiralsuche um das Ankerpad, freie
    Lage im Umriss, beste Drehung (0/90°) nach Abstand des Anker-Netzpads zum Ziel."""
    import pcbnew
    poly = umriss_kicad()
    belegt = sperr_rechtecke(board, fps, oben)
    mlcc = mlcc_sperre() if oben else []
    labels = {}
    unten = [r for r in fps if ((re.fullmatch(r"[RC]\d+", r) or r in DIODEN_AUTO) if oben else r.startswith(UNTEN_PRAEFIX))]
    reihenfolge = [r for r in UNTEN_ZUERST if r in unten] + sorted([r for r in unten if r not in UNTEN_ZUERST],
                                                                  key=lambda r: (not r.startswith("C"), r))
    for ref in reihenfolge:
        fp = fps[ref]
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        fp.SetOrientationDegrees(0)
        if fp.IsFlipped() == oben:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        a_ref, a_pad = ANKER.get(ref, (None, None))
        if a_ref:
            ziel_pad = [p for p in fps[a_ref].Pads() if p.GetNumber() == a_pad][0]
            ziel = (ziel_pad.GetPosition().x / 1e6, ziel_pad.GetPosition().y / 1e6)
            netz = ziel_pad.GetNetname()
        else:
            raise RuntimeError(f"{ref}: kein Anker in ANKER")
        mein_pad = [p for p in fp.Pads() if p.GetNetname() == netz]
        text = fp.GetValue() if ref.startswith("TP") else (ref if ref.startswith("LB") else "")
        gefunden = None
        for rad_i in range(0, 160):
            rad = rad_i * 0.25
            n = 1 if rad == 0 else max(8, int(2 * math.pi * rad / 0.25))
            kand = []
            for k in range(n):
                w = 2 * math.pi * k / n
                px, py = ziel[0] + rad * math.cos(w), ziel[1] + rad * math.sin(w)
                for dreh in (0, 90):
                    fp.SetOrientationDegrees(dreh)
                    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
                    x0, y0, x1, y1 = courtyard_cad(fp)
                    boxen = [(x0, y0, x1, y1)]
                    if text:
                        (bx0, by0, bx1, by1), _ = _beschriftung_box(fp, text)
                        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                        boxen.append((cx + bx0, cy + by0, cx + bx1, cy + by1))
                    if all(_rect_frei(b, belegt + (mlcc if ref.startswith("C") else []), ABSTAND_UNTEN) and
                           _rect_in_platine(b, poly, 0.35, 0.0 if oben else STECKRAND_BAND + 0.2) for b in boxen):
                        if mein_pad:
                            pp = mein_pad[0].GetPosition()
                            guete = math.hypot(pp.x / 1e6 - ziel[0], pp.y / 1e6 - ziel[1])
                        else:
                            guete = rad
                        kand.append((guete, px, py, dreh, boxen))
            if kand:
                gefunden = min(kand, key=lambda k_: k_[0])
                break
        if gefunden is None:
            raise RuntimeError(f"{'Oberseite' if oben else 'Unterseite'}: kein Platz für {ref}")
        _, px, py, dreh, boxen = gefunden
        fp.SetOrientationDegrees(dreh)
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
        belegt += boxen
        if text:
            labels[ref] = (text, boxen[1])
    return labels


def platine(netzliste):
    import pcbnew
    from pcbnew import FromMM as mm
    regeln()
    ZW.mkdir(exist_ok=True)
    modelle_erzeugen(ZW)
    board, fps, netinfo, nets, comps = board_mit_bauteilen(netzliste)
    tb = board.GetTitleBlock()
    tb.SetTitle(K.TITEL)
    tb.SetDate(K.DATUM)
    tb.SetRevision("Layout-Entwurf 6 (Ringplatine, USB-C rechts)")
    tb.SetComment(0, f"{LAGEN} Lagen 1,6 mm, ENIG, einseitig bestückt (oben), JLCPCB 0,15/0,15 mm, Via 0,3/0,6 mm")
    tb.SetComment(1, "CAD: KiCad x = 100 + Y, y = 69 − Z (rechte Muschel, Bestückung zur Kappe +X)" if PLATINE == "R"
                  else "CAD: KiCad x = 100 − Y, y = 69 − Z (linke Muschel, Bestückung zur Kappe −X)")
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(DICKE))
    # ---------- Umriss ----------
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_POLY)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    s.SetFilled(False)
    pts = pcbnew.VECTOR_VECTOR2I()
    for Y, Z in umriss_cad():
        pts.append(_V(Y, Z))
    s.SetPolyPoints(pts)
    board.Add(s)
    loch = pcbnew.PCB_SHAPE(board)                     # Innenloch (Treiberhalter-Ring, Treiberrückseite atmet frei)
    loch.SetShape(pcbnew.SHAPE_T_CIRCLE)
    loch.SetLayer(pcbnew.Edge_Cuts)
    loch.SetWidth(mm(0.1))
    loch.SetFilled(False)
    loch.SetCenter(_V(0, 0))
    loch.SetEnd(_V(LOCH_R, 0))
    board.Add(loch)
    # ---------- Oberseite ----------
    for ref, (Y, Z, r) in OBEN.items():
        fps[ref].SetOrientationDegrees(r)
        fps[ref].SetPosition(_V(Y, Z))
    if PLATINE == "R":                                 # Netzbrücke HP_GND direkt neben den Massepin 13 des Verstärkers
        p13 = [p_ for p_ in fps["U2"].Pads() if p_.GetNumber() == "13"][0].GetPosition()
        c2 = fps["U2"].GetPosition()
        dx, dy = p13.x - c2.x, p13.y - c2.y
        n_ = math.hypot(dx, dy)
        fps["NT1"].SetOrientationDegrees(90 if abs(dy) > abs(dx) else 0)
        fps["NT1"].SetPosition(pcbnew.VECTOR2I(int(p13.x + dx / n_ * mm(1.6)), int(p13.y + dy / n_ * mm(1.6))))
    for ref in KANTE:
        kante_setzen(fps[ref], ref)
    # ---------- Passermarken (auf der Platine, oben) ----------
    for i, (Y, Z) in enumerate(PASSER):
        fp = pcbnew.FootprintLoad("/usr/share/kicad/footprints/Fiducial.pretty", "Fiducial_1mm_Mask2mm")
        fp.SetReference(f"FID{i + 1}")
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM |
                         pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(_V(Y, Z))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        board.Add(fp)
        fps[f"FID{i + 1}"] = fp
    # ---------- Bohrungen M2 ----------
    for i, (ref, (Y, Z)) in enumerate(BOHRUNGEN.items()):
        fp = pcbnew.FootprintLoad("/usr/share/kicad/footprints/MountingHole.pretty", "MountingHole_2.2mm_M2")
        fp.SetReference(ref)
        fp.SetValue("M2")
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM |
                         pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(_V(Y, Z))
        fp.Reference().SetVisible(False)
        board.Add(fp)
        fps[ref] = fp
        regelflaeche(board, f"Bohrung_{ref}", _kreis(Y, Z, BOHRUNG_FREI), _alle_cu(), bauteile=False)
    # ---------- Sperrflächen ----------
    # Antenne bis zur Platinenkante (zusätzlich zur Sperrfläche im Modul-Footprint): Kupfer, Vias, Bauteile, alle Lagen
    if PLATINE == "R":
        regelflaeche(board, "Antenne_bis_Kante", antennen_sperre_cad(),
                     _alle_cu(), bauteile=False, pads=True)   # Bauteile: Footprint-Sperre des Moduls + Wächter
        hf_leitung(board)
    # ---------- R/C oben, Testpads/Lötbrücken unten ----------
    platzieren(board, fps, oben=True)
    labels = platzieren(board, fps, oben=False)
    # ---------- GND-Fanout (eigenes Via je GND-Pad, fest) ----------
    n_f, ohne = gnd_fanout(board, fps) if os.environ.get("KH_FANOUT", "0") == "1" else (0, [])
    print(f"GND-Fanout: {n_f} Pads mit eigenem Via" + (f"; ohne Platz: {', '.join(ohne)}" if ohne else ""))
    # ---------- Siebdruck ----------
    siebdruck(board, fps, labels)
    for ref, fp in fps.items():
        if ref in comps:
            fp.Value().SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
    fehler = pruefe_platzierung(board, fps)
    if fehler:
        pcbnew.SaveBoard(str(PCB), board)
        raise RuntimeError("Platzierung: " + "; ".join(fehler))
    board.BuildConnectivity()
    pcbnew.SaveBoard(str(PCB), board)
    dsn = ZW / f"{PROJEKT}.dsn"
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise RuntimeError("DSN-Export fehlgeschlagen")
    dsn_anpassen(dsn)
    print(f"Platine: {len(comps)} Bauteile platziert ({sum(1 for r in comps if fps[r].IsFlipped())} unten), "
          f"Umriss {len(umriss_cad())} Punkte, DSN exportiert.")


def hf_leitung(board):
    """HF-Leitung Modul-Pin 51 -> J8 als feste (gesperrte) Bahnen, Masse-Via-Zaun daneben (Abstand Mitte Via –
    Leitungskante 0,62 mm, Raster ≈ 1,2 mm ≈ λ/60 bei 2,4 GHz), Sperrfläche für Bahnen/Vias auf der Bezugslage unter
    der Leitung (Massefläche bleibt geschlossen). Idempotent: nach dem SES-Import (Freerouting) erneut aufrufbar."""
    import pcbnew
    from pcbnew import FromMM as mm
    rf = board.FindNet("RF_EXT")
    gnd = board.FindNet("GND")
    vorhanden = [t for t in board.GetTracks() if t.GetNetname() == "RF_EXT"]
    if not vorhanden:
        for a_, b_, w in HF_PFAD():
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(_V(*a_))
            t.SetEnd(_V(*b_))
            t.SetWidth(mm(w))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(rf)
            t.SetLocked(True)
            board.Add(t)
    if not any(z.GetZoneName() == "HF_Bezug" for z in board.Zones()):
        bez = pcbnew.In1_Cu if LAGEN == 4 else pcbnew.B_Cu
        for i, (a_, b_, w) in enumerate(HF_PFAD()):
            h = w / 2 + HF_SPALT + 0.3
            regelflaeche(board, "HF_Bezug", segment_rechteck(a_, b_, h), [bez], bahnen=True, vias=False, flaeche=False)
    # Via-Zaun: Kandidaten beidseits der breiten Segmente; nur setzen, wo zu fremdem Kupfer ≥ 0,2 mm frei ist
    bohr = [(t.GetPosition(), 0.15) for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    bohr += [(p_.GetPosition(), max(p_.GetDrillSize().x, p_.GetDrillSize().y) / 2e6)
             for fp in board.GetFootprints() for p_ in fp.Pads() if p_.GetDrillSize().x > 0]
    fremd = [(fp, p_) for fp in board.GetFootprints() for p_ in fp.Pads()]   # alle Pads (auch GND: kein Via im Pad)
    sperren = [z.Outline() for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()
               and z.GetZoneName() != "HF_Bezug"]
    n = 0
    for a_, b_, w in HF_PFAD():
        if w < HF_BREITE:
            continue
        L = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
        if L < 1e-6:
            continue
        ux, uy = (b_[0] - a_[0]) / L, (b_[1] - a_[1]) / L
        d = w / 2 + 0.62
        for k in range(int(L / 1.2) + 1):
            for seite in (1, -1):
                Y = a_[0] + ux * k * 1.2 - uy * d * seite
                Z = a_[1] + uy * k * 1.2 + ux * d * seite
                v_ = _V(Y, Z)
                if rand_abstand(pcbnew_mm(v_)) < 0.8 or any(sp.Collide(v_, mm(0.35)) for sp in sperren):
                    continue
                if any(math.hypot((v_.x - q.x) / 1e6, (v_.y - q.y) / 1e6) < 0.8 + r for q, r in bohr):
                    continue
                if any(p_.HitTest(v_, mm(0.3 + 0.2)) for _, p_ in fremd):
                    continue
                if any(t.GetNetname() != "GND" and t.GetClass() != "PCB_VIA" and t.HitTest(v_, mm(0.3 + 0.2))
                       for t in board.GetTracks()):
                    continue
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(v_)
                v.SetWidth(mm(0.6))
                v.SetDrill(mm(0.3))
                v.SetNet(gnd)
                v.SetLocked(True)
                board.Add(v)
                bohr.append((v_, 0.15))
                n += 1
    return n


def pcbnew_mm(v):
    return (v.x / 1e6, v.y / 1e6)


def gnd_fanout(board, fps):
    """Jedes GND-Pad (SMD) bekommt vor dem Routing ein eigenes Via (0,3/0,6) mit kurzem Stich, fest (gesperrt):
    Richtung bevorzugt von der Bauteilmitte weg, Abstand zu fremden Pads ≥ 0,2 mm (Via) bzw. 0,15 mm (Stich),
    Loch–Loch ≥ 0,5 mm, nicht in Sperrflächen, nicht unter fremden Courtyards (zweiter Durchgang: doch)."""
    import pcbnew
    from pcbnew import FromMM as mm
    gnd = board.FindNet("GND")
    poly = umriss_kicad()
    sperren = [z.Outline() for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    alle_pads = [(fp, p_) for fp in board.GetFootprints() for p_ in fp.Pads()]
    bohr = [(p_.GetPosition(), pcbnew.ToMM(max(p_.GetDrillSize().x, p_.GetDrillSize().y)) / 2)
            for fp, p_ in alle_pads if p_.GetDrillSize().x > 0]
    cy = {fp.GetReference(): fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
          for fp in board.GetFootprints()}
    vias = []
    n, ohne = 0, []
    reihenfolge = sorted(((fp, p_) for fp, p_ in alle_pads if p_.GetNetname() == "GND" and p_.GetDrillSize().x == 0),
                         key=lambda fp_p: min(fp_p[1].GetSize(pcbnew.F_Cu).x, fp_p[1].GetSize(pcbnew.F_Cu).y))
    for fp, pad in reihenfolge:
        ly = pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
        c = pad.GetPosition()
        f = fp.GetPosition()
        sx, sy = pcbnew.ToMM(pad.GetBoundingBox().GetWidth()) / 2, pcbnew.ToMM(pad.GetBoundingBox().GetHeight()) / 2
        fein = min(sx, sy) < 0.3
        bw = 0.25 if fein else 0.3
        basis = math.atan2(c.y - f.y, c.x - f.x) if (c.x, c.y) != (f.x, f.y) else 0.0
        gross = min(sx, sy) >= 0.45 and max(sx, sy) >= 0.8     # Wärmepad / großes Pad: Via darf ins Pad
        gefunden = None
        for streng in (True, False):
            kand = [(0.0, 0.0)] if gross else []
            for dd in [x * 0.15 for x in range(0, 14)]:
                for k in range(24):
                    w = basis + (math.pi / 12) * ((k + 1) // 2) * (1 if k % 2 else -1)
                    kand.append((w, dd))
            for w, dd in kand:
                r_ = 0.0 if (w, dd) == (0.0, 0.0) and gross else max(abs(sx * math.cos(w)), abs(sy * math.sin(w))) + 0.42 + dd
                v_ = pcbnew.VECTOR2I(c.x + mm(r_ * math.cos(w)), c.y + mm(r_ * math.sin(w)))
                vx, vy = pcbnew.ToMM(v_.x), pcbnew.ToMM(v_.y)
                if rand_abstand((vx, vy), poly) < 0.65:
                    continue
                if any(s.Contains(v_) for s in sperren):
                    continue
                if any(math.hypot(pcbnew.ToMM(v_.x - q.x), pcbnew.ToMM(v_.y - q.y)) < 0.3 + rr + 0.5 for q, rr in bohr):
                    continue
                if any(math.hypot(pcbnew.ToMM(v_.x - q.x), pcbnew.ToMM(v_.y - q.y)) < 0.85 for q in vias):
                    continue
                schlecht = False
                for fp2, p2 in alle_pads:
                    if p2 is pad:
                        continue
                    if p2.GetNetname() != "GND" and p2.HitTest(v_, mm(0.3 + 0.2)):
                        schlecht = True
                        break
                    if p2.GetNetname() == "GND" and p2.HitTest(v_, mm(0.3 + 0.05)):
                        schlecht = True          # kein Via in fremde (GND-)Pads: Lot würde abfließen
                        break
                if schlecht:
                    continue
                if streng and any(fp2.GetReference() != fp.GetReference() and cy[fp2.GetReference()].Contains(v_)
                                  for fp2 in board.GetFootprints() if fp2.GetReference() in cy):
                    continue
                if r_ > 0:
                    pkt = [pcbnew.VECTOR2I(int(c.x + (v_.x - c.x) * i / 16), int(c.y + (v_.y - c.y) * i / 16))
                           for i in range(1, 16)]
                    if any(p2.GetNetname() != "GND" and p2.IsOnLayer(ly) and p2.HitTest(q_, mm(bw / 2 + 0.15 + 0.01))
                           for q_ in pkt for _, p2 in alle_pads):
                        continue
                gefunden = v_
                break
            if gefunden is not None:
                break
        if gefunden is None:
            ohne.append(f"{fp.GetReference()}.{pad.GetNumber()}")
            continue
        if gefunden != c:
            t_ = pcbnew.PCB_TRACK(board)
            t_.SetStart(c)
            t_.SetEnd(gefunden)
            t_.SetWidth(mm(bw))
            t_.SetLayer(ly)
            t_.SetNet(gnd)
            t_.SetLocked(True)
            board.Add(t_)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(gefunden)
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(gnd)
        v.SetLocked(True)
        board.Add(v)
        vias.append(gefunden)
        bohr.append((gefunden, 0.15))
        n += 1
    return n, ohne


def _text(board, t, Y, Z, layer, size=TEXT_H, ang=0, just=None):
    import pcbnew
    from pcbnew import FromMM as mm
    tx = pcbnew.PCB_TEXT(board)
    tx.SetText(t)
    tx.SetLayer(layer)
    tx.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    tx.SetTextThickness(mm(max(0.12, round(size * 0.15, 3))))
    tx.SetPosition(_V(Y, Z))
    tx.SetTextAngleDegrees(ang)
    if layer == pcbnew.B_SilkS:
        tx.SetMirrored(True)
    tx.SetHorizJustify({"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT}
                       .get(just, pcbnew.GR_TEXT_H_ALIGN_CENTER))
    board.Add(tx)
    return tx


# Beschriftung Oberseite: (Text, Y, Z, Größe, Winkel) – neben den Steckern (nicht in der Gasse vor der Öffnung)
def _neben(ref, text, dY, dZ):
    return (text, OBEN[ref][0] + dY, OBEN[ref][1] + dZ, 0.8, 0)


def _j2_pol(x):
    Y, Z, d = OBEN_JE["R"]["J2"]
    return fp_lokal_cad(Y, Z, d, x, -3.23)


SIEBDRUCK_OBEN = {
    "R": [_neben("J2", "AKKU", 0, 5.6), _neben("J3", "NTC", 0, 3.9), _neben("J4", "TR R", 0, 3.9),
          _neben("J7", "KABEL L", 0, -4.1),
          ("+",) + _j2_pol(-2.9) + (1.0, 0), ("−",) + _j2_pol(2.9) + (1.0, 0)] if PLATINE == "R" else [],
    "L": [_neben("J5", "TR L", 0, -4.1), _neben("J6", "KABEL R", 0, -4.1)] if PLATINE == "L" else [],
}[PLATINE]
# Pflichttexte für den Siebdruck-Wächter (zusätzlich Name + Datum)
PFLICHT_TEXTE = {"R": ["+", "−", "PLAY", "QUELLE", "PAIR", "AKKU", "NTC", "TR R", "KABEL L", "USB 5V"],
                 "L": ["TR L", "KABEL R", "USB 5V"]}


def texte_oben(fps):
    """Siebdruck-Texte der Oberseite über den Tasten bzw. dem USB-C: [(Text, Y, Z, Größe, Ausrichtung)] (CAD)."""
    t = []
    for ref in (list(TASTEN_TEXT) + ["J9"] if PLATINE == "R" else ("J1",)):
        x0, y0, x1, y1 = courtyard_cad(fps[ref])
        Ya, Za = cad(x0, y0)
        Yb, Zb = cad(x1, y0)
        text = TASTEN_TEXT.get(ref, "USB 5V")
        g = 1.0 if len(text) == 1 else 0.8
        t.append((text, (Ya + Yb) / 2, max(Za, Zb) + 0.3 + g / 2 + 0.2, g, None))
    return t


def text_boxen(fps):
    """Rechtecke (KiCad mm) der Oberseiten-Texte für den Platzierer."""
    boxen = []
    for text, Y, Z, g, just in texte_oben(fps) + [(t_, Y, Z, g, None) for t_, Y, Z, g, _ in SIEBDRUCK_OBEN]:
        w = 0.95 * g * len(text) + 0.3
        x, y = kicad(Y, Z)
        if just == "right":
            x0, x1 = (x - w, x) if S == 1 else (x, x + w)
        else:
            x0, x1 = x - w / 2, x + w / 2
        boxen.append((x0, y - g / 2 - 0.2, x1, y + g / 2 + 0.2))
    return boxen


def siebdruck(board, fps, labels):
    import pcbnew
    from pcbnew import FromMM as mm
    FS, BS = pcbnew.F_SilkS, pcbnew.B_SilkS
    for ref, fp in fps.items():
        fp.Reference().SetVisible(False)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(TEXT_H), mm(TEXT_H)))
        fp.Reference().SetTextThickness(mm(0.12))
    for t, Y, Z, g, a in SIEBDRUCK_OBEN:
        _text(board, t, Y, Z, FS, g, a)
    # Tasten/USB: Funktion daneben (Zusammenbau: keine Verwechslung, Nutzerwunsch 28.10.2026)
    for text, Y, Z, g, just in texte_oben(fps):
        if just == "right" and S == -1:
            just = "left"
        _text(board, text, Y, Z, FS, g, just=just)
    # Unterseite: Testpads/Lötbrücken beschriften (rechts neben dem Teil)
    for ref, (text, box) in labels.items():
        Y, Z = cad(box[0] + 0.15, (box[1] + box[3]) / 2)
        _text(board, text, Y, Z, BS, just="right")      # gespiegelt: „right“ = von unten gelesen linksbündig
    # Platinenname + Datum (Unterseite)
    Ym = (NAME_BOX[0] + NAME_BOX[2]) / 2
    _text(board, PLATINEN_NAME, Ym, NAME_BOX[1] - 1.4, BS, 1.0)
    _text(board, f"{K.DATUM_DE} · {LAGEN} Lagen", Ym, NAME_BOX[1] - 3.3, BS, 0.9)
    _text(board, "J8 = Option, nicht bestückt" if PLATINE == "R" else "LB7: nur ohne NTC schließen",
          Ym, NAME_BOX[1] - 5.0, BS, 0.8)
    jlc_platzhalter(board)


def jlc_platzhalter(board):
    """Platz für die JLC-Auftragsnummer (Formular „Mark on PCB: Specify a location“), Unterseite unter dem Namen."""
    import pcbnew
    Ym = (NAME_BOX[0] + NAME_BOX[2]) / 2
    if not any(d.GetClass() == "PCB_TEXT" and d.GetText() == "JLCJLCJLCJLC" for d in board.GetDrawings()):
        _text(board, "JLCJLCJLCJLC", Ym, NAME_BOX[1] - 6.8, pcbnew.B_SilkS, 1.0)


def _punkt_in_cad_poly(Y, Z, poly):
    return _innen((Y, Z), poly)


def _box_trifft_poly(box_kicad, poly_cad):
    """Grob: schneidet ein KiCad-Rechteck ein CAD-Polygon? (Rasterpunkte 0,25 mm + Polygonecken im Rechteck)"""
    x0, y0, x1, y1 = box_kicad
    nx, ny = max(2, int((x1 - x0) / 0.25) + 1), max(2, int((y1 - y0) / 0.25) + 1)
    for i in range(nx):
        for j in range(ny):
            if _punkt_in_cad_poly(*cad(x0 + (x1 - x0) * i / (nx - 1), y0 + (y1 - y0) * j / (ny - 1)), poly_cad):
                return True
    return any(x0 <= kicad(*q)[0] <= x1 and y0 <= kicad(*q)[1] <= y1 for q in poly_cad)


def _cy_trifft_poly(fp, poly_cad):
    """Echter (gedrehter) Courtyard ∩ CAD-Polygon (Fläche > 0,01 mm²)."""
    import pcbnew
    cy = pcbnew.SHAPE_POLY_SET(fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd))
    if cy.OutlineCount() == 0:
        return _box_trifft_poly(courtyard_cad(fp), poly_cad)
    sp = pcbnew.SHAPE_POLY_SET()
    sp.NewOutline()
    for q in poly_cad:
        v = _V(*q)
        sp.Append(v.x, v.y)
    cy.BooleanIntersection(sp)
    return cy.OutlineCount() > 0 and cy.Area() > 1e12 * 0.01      # > 0,01 mm² (nm²)


def pruefe_platzierung(board, fps):
    """Courtyard-Überlappung je Seite, Lage auf dem Ring (Kante + Loch), Steckrand-Band unten, Antennensperre."""
    fehler = []
    seiten = {}
    for ref, fp in fps.items():
        if ref.startswith(("H", "FID")):
            continue
        seiten.setdefault(fp.IsFlipped(), []).append((ref, courtyard_cad(fp)))
    for s_, liste in seiten.items():
        for i, (ra, a) in enumerate(liste):
            for rb, b in liste[i + 1:]:
                if a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]:
                    ov = (min(a[2], b[2]) - max(a[0], b[0])) * (min(a[3], b[3]) - max(a[1], b[1]))
                    if ov > 0.05 and not ({ra, rb} & {"U1"} and ov < 0.5):
                        # U1 ist schräg: Bounding-Box-Überlappung ist dort normal -> genauer prüft der DRC
                        if "U1" in (ra, rb):
                            continue
                        fehler.append(f"{ra}/{rb} überlappen ({ov:.2f} mm², {'unten' if s_ else 'oben'})")
    sperre = antennen_sperre_cad() if PLATINE == "R" else None
    for ref, fp in fps.items():
        luft = TASTER_KANTE if ref.startswith("SW") else 0.3
        for p in _pads_welt(fp):
            if rand_abstand(p) < luft - 0.02:
                fehler.append(f"{ref}: Pad {rand_abstand(p):.2f} mm vom Rand")
                break
            if fp.IsFlipped() and rand_abstand_aussen(p) < STECKRAND_BAND:
                fehler.append(f"{ref}: Pad unten im Steckrand-Band ({rand_abstand_aussen(p):.2f} mm < {STECKRAND_BAND})")
                break
        if fp.IsFlipped() and not ref.startswith(UNTEN_PRAEFIX):
            fehler.append(f"{ref}: bestücktes Teil auf der Unterseite (einseitig bestückt)")
        if sperre and ref not in ("U1", "H1", "H2", "H3") and _cy_trifft_poly(fp, sperre):
            fehler.append(f"{ref}: im Antennen-Sperrbereich")
    return fehler


def dsn_anpassen(dsn):
    """Randstreifen (0,35 mm) als Sperrflächen ins DSN: Freerouting hält sonst nur den Bahnabstand zum Rand."""
    text = Path(dsn).read_text(encoding="utf-8")
    # Siebdruck-Konturen der Footprint-Bilder (outline) haben fürs Routing keine Bedeutung, verändern aber das
    # Ergebnis je Netzreihenfolge -> entfernen, damit Siebdruck-Korrekturen das Layout nicht verschieben
    teile, i = [], 0
    while True:
        k = text.find("(outline", i)
        if k < 0:
            teile.append(text[i:])
            break
        tiefe, j = 0, k
        while True:
            if text[j] == "(":
                tiefe += 1
            elif text[j] == ")":
                tiefe -= 1
                if tiefe == 0:
                    break
            j += 1
        s = k
        while s > i and text[s - 1] in " \t":
            s -= 1
        teile.append(text[i:s].rstrip("\n") if text[j + 1:j + 2] == "\n" else text[i:s])
        i = j + 1
    text = "".join(teile)
    b = 0.35
    band = ""
    for poly, i in [(pl, i) for pl in (umriss_kicad(), [kicad(*q) for q in loch_cad()]) for i in range(len(pl))]:
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 1e-6:
            continue
        nx, ny = -(y2 - y1) / L * b, (x2 - x1) / L * b           # Normale (Richtung egal: Streifen beidseitig)
        q = [(x1 - nx, y1 - ny), (x2 - nx, y2 - ny), (x2 + nx, y2 + ny), (x1 + nx, y1 + ny)]
        band += ("    (keepout \"\" (polygon signal 0 " + " ".join(f"{x * 1000:.1f} {-y * 1000:.1f}" for x, y in q)
                 + "))\n")
    # GND bleibt im DSN: Freerouting bindet jedes GND-Pad per Via an die GND-Ebene In1 an (4 Lagen).
    # (Versuche 28.10. mit 2 Lagen: GND mitgeroutet -> 25–31 Verbindungen unverlegt; GND nur über Flächen -> 39 offene
    # GND-Verbindungen; eigener GND-Fanout -> 27 unverlegt; GND als 2. Routing-Stufe -> 91 unverlegt.)
    # KH_GND_ROUTEN=0 nimmt GND aus dem Routing (nur Flächen).
    # Routing-Via im DSN 0,65 mm statt 0,6 mm: Freerouting hält nur Kupferabstand 0,15 -> Mittenabstand 0,8 mm =
    # Loch–Loch 0,5 mm (JLC). Nach dem Import werden die Vias wieder auf 0,6 mm gesetzt.
    # In1 = GND-Ebene (Versorgungslage): Freerouting verlegt dort nichts
    text = re.sub(r"\(layer In1\.Cu\s*\(type signal\)", "(layer In1.Cu\n      (type power)", text)
    # (Eine „plane GND“-Deklaration auf In1 versteht Freerouting 2.5 nicht: GND-Pins blieben unverlegt. GND wird darum
    # wie ein Signal auf F/In2/B mitgeroutet; die GND-Ebene In1 entsteht in `fertigstellen` als Fläche.)
    if os.environ.get("KH_DSN_ROH") == "1":          # Versuch: DSN unverändert lassen
        Path(dsn).write_text(text, encoding="utf-8")
        return
    i0 = text.find(f'(padstack "Via[0-{LAGEN - 1}]_600:300_um"')
    i1 = text.find("(attach off)", i0)
    if i0 < 0 or i1 < 0:
        raise RuntimeError("DSN: Via-Padstack nicht gefunden")
    if os.environ.get("KH_DSN_VIA650", "1") == "1":
        text = text[:i0] + text[i0:i1].replace(" 600))", " 650))") + text[i1:]
    # Abstände +5 µm: Freerouting rundet Lagen auf 0,1 µm, KiCad meldete 0,1492 statt 0,15
    if os.environ.get("KH_DSN_ABSTAND_PLUS", "1") == "1":
        text = re.sub(r"\(clearance (\d+(?:\.\d+)?)\)", lambda m_: f"(clearance {float(m_.group(1)) + 5:g})", text)
    # 2 Lagen (Entwurf 5): R mit GND nur über Flächen (mitgeroutet blieben 34–39 offen); L mit geroutetem GND (nur
    # Flächen ließ R4.2 offen, mitgeroutet 0 offen)
    gnd_std = "0" if LAGEN == 2 and PLATINE == "R" else "1"
    i = text.find("(net GND\n") if os.environ.get("KH_GND_ROUTEN", gnd_std) != "1" else -1
    if i < 0:
        k = text.find("    (via ")
        Path(dsn).write_text(text[:k] + band + text[k:], encoding="utf-8")
        return
    if i < 0:
        raise RuntimeError("Netz GND nicht im DSN")
    tiefe = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            tiefe += 1
        elif text[j] == ")":
            tiefe -= 1
            if tiefe == 0:
                break
    text = text[:i] + "(net GND\n    )" + text[j + 1:]
    k = text.find("    (via ")
    if k < 0:
        raise RuntimeError("DSN: (via nicht gefunden")
    text = text[:k] + band + text[k:]
    Path(dsn).write_text(text, encoding="utf-8")



# =============================================================================
#  FREEROUTING (Varianten mit gemischter Netzreihenfolge, wie K2-Träger)
# =============================================================================
def dsn_mischen(src, dst, seed):
    import random
    t = Path(src).read_text(encoding="utf-8")
    if seed:
        i = t.index("(network")
        j = t.index("(class", i)
        nets = re.findall(r"\s*\(net .*?\n\s*\)", t[i + len("(network"):j], re.S)
        random.Random(seed).shuffle(nets)
        t = t[:i] + "(network\n" + "".join(nets) + "\n    " + t[j:]
    Path(dst).write_text(t, encoding="utf-8")


def _ram_frei_gb():
    for z in Path("/proc/meminfo").read_text().splitlines():
        if z.startswith("MemAvailable:"):
            return int(z.split()[1]) / 1024 / 1024
    return 99.0


def freerouting(jar, dsn, ses, umg, anzahl=8, parallel=2):
    import shutil
    import subprocess
    z = Path(dsn).parent
    env = dict(os.environ)
    for k_ in ("DISPLAY", "WAYLAND_DISPLAY"):
        env.pop(k_, None)
    for d in ("home", "xdg-config", "xdg-state", "xdg-cache"):
        Path(umg, d).mkdir(parents=True, exist_ok=True)
    env.update({"HOME": f"{umg}/home", "XDG_CONFIG_HOME": f"{umg}/xdg-config", "XDG_STATE_HOME": f"{umg}/xdg-state",
                "XDG_CACHE_HOME": f"{umg}/xdg-cache"})
    s0 = int(os.environ.get("KH_SEED_START", "0"))
    # Speicherschutz (28.10.2026: 15 parallele JVMs trieben den Rechner in den OOM-Notstopp): höchstens 2 Läufe,
    # je -Xmx1500m, Start nur bei > 6 GB freiem RAM
    parallel = max(1, min(2, int(os.environ.get("KH_PARALLEL", parallel))))
    ergebnis = []
    for start in range(s0, s0 + anzahl, parallel):
        laeufe = []
        import time
        while _ram_frei_gb() < 6.0:
            print(f"  warte auf freien Speicher ({_ram_frei_gb():.1f} GB < 6 GB) …")
            time.sleep(20)
        for seed in range(start, min(s0 + anzahl, start + parallel)):
            vd, vs, vl = z / f"variante{seed}.dsn", z / f"variante{seed}.ses", z / f"variante{seed}.log"
            dsn_mischen(dsn, vd, seed)
            vs.unlink(missing_ok=True)
            cmd = ["java", "-Xmx1500m", "-Djava.awt.headless=true", f"-Duser.home={umg}/home", "-jar", str(jar), "-de", str(vd),
                   "-do", str(vs), "--router.autorouter.max_passes=100", "--router.automatic_neckdown=false",
                   "--router.fanout.enabled=true", "--gui.enabled=false", "-mt", "1"]
            laeufe.append((seed, vs, vl, subprocess.Popen(cmd, stdout=open(vl, "w"), stderr=subprocess.STDOUT, env=env)))
        for seed, vs, vl, pr in laeufe:
            pr.wait()
            m = re.findall(r"Auto-routing stage completed.*?final score: ([\d.]+) \((\d+) unrouted", vl.read_text())
            if m and vs.exists() and vs.stat().st_size:
                ergebnis.append((int(m[-1][1]), -float(m[-1][0]), seed))
                print(f"  Variante {seed}: {m[-1][1]} unverlegt, Punktzahl {m[-1][0]}")
            else:
                print(f"  Variante {seed}: kein Ergebnis")
    if not ergebnis:
        raise RuntimeError("Freerouting: keine Variante lieferte eine SES-Datei")
    (z / "kandidaten.txt").write_text("\n".join(str(sd) for _, _, sd in sorted(ergebnis)) + "\n")
    unv, _, seed = min(ergebnis)
    shutil.copy(z / f"variante{seed}.ses", ses)
    print(f"Freerouting: Variante {seed} gewählt ({unv} unverlegt).")


def vias_auseinander(teile, board):
    """Vias verschiedener Netze mit Mittenabstand < 0,8 mm (Loch–Loch < 0,5 mm; Freerouting hält den Via-Abstand
    schräg nicht ganz ein) entlang der Verbindungslinie auf 0,82 mm schieben, wenn die neue Lage frei ist (fremde
    Bahnen der SES, Pads der Platine); Bahnenden am Via ziehen mit. Einheit der SES: 0,1 µm, y nach oben."""
    import pcbnew
    netz_von, vias, bahnen = {}, [], []
    for i, teil in enumerate(teile):
        m = re.match(r'\(net "?([^"\s]+)"?', teil)
        if m:
            netz_von[i] = m.group(1)
        for mv in re.finditer(r'\(via "[^"]+" (-?\d+) (-?\d+)\s*\)', teil):
            vias.append([i, int(mv.group(1)), int(mv.group(2))])
        for lage, br, pfad in re.findall(r'\(path (\S+) (\d+)\s+([-\d\s]+)\)', teil):
            z = [int(v) for v in pfad.split()]
            for k in range(0, len(z) - 3, 2):
                bahnen.append((i, z[k], z[k + 1], z[k + 2], z[k + 3], int(br)))
    pads = []
    for fp in board.GetFootprints():
        for p_ in fp.Pads():
            bb = p_.GetBoundingBox()
            pads.append((p_.GetNetname(), round(bb.GetLeft() / 100), round(-bb.GetBottom() / 100),
                         round(bb.GetRight() / 100), round(-bb.GetTop() / 100), p_.GetDrillSize().x > 0))

    def seg(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        ll = dx * dx + dy * dy
        u = 0 if ll == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / ll))
        return math.hypot(px - x1 - u * dx, py - y1 - u * dy)

    def frei(nx, ny, eigen):
        netz = netz_von.get(eigen)
        for v in vias:
            if v[0] != eigen and netz_von.get(v[0]) != netz and math.hypot(v[1] - nx, v[2] - ny) < 8150:
                return False
        for i, x1, y1, x2, y2, br in bahnen:
            if netz_von.get(i) != netz and seg(nx, ny, x1, y1, x2, y2) < 3000 + br / 2 + 1550:
                return False
        for n_, x0, y0, x1, y1, tht in pads:
            if n_ == netz:
                continue
            ddx, ddy = max(x0 - nx, 0, nx - x1), max(y0 - ny, 0, ny - y1)
            if math.hypot(ddx, ddy) < 3000 + 1550 + (2000 if tht else 0):
                return False
        return True
    n = 0
    for a in range(len(vias)):
        for b in range(len(vias)):
            va, vb = vias[a], vias[b]
            if a == b or netz_von.get(va[0]) == netz_von.get(vb[0]):
                continue
            d = math.hypot(vb[1] - va[1], vb[2] - va[2])
            if d == 0 or d >= 8000:
                continue
            for dist in (8200, 8600, 9200):
                nx, ny = round(va[1] + (vb[1] - va[1]) * dist / d), round(va[2] + (vb[2] - va[2]) * dist / d)
                if frei(nx, ny, vb[0]):
                    teile[vb[0]] = re.sub(rf'(?<![\d-]){vb[1]} {vb[2]}(?!\d)', f"{nx} {ny}", teile[vb[0]])
                    vb[1], vb[2] = nx, ny
                    n += 1
                    break
    return n


def loch_abstand(board):
    """Vias verschiedener Netze, deren Bohrungen < 0,5 mm Abstand haben: beide Bohrungen 0,3 -> 0,2 mm."""
    import pcbnew
    vias = [t_ for t_ in board.GetTracks() if t_.GetClass() == "PCB_VIA"]
    n = 0
    for i, a in enumerate(vias):
        for b in vias[i + 1:]:
            if a.GetNetname() == b.GetNetname():
                continue
            d = pcbnew.ToMM((a.GetPosition() - b.GetPosition()).EuclideanNorm())
            if d - (pcbnew.ToMM(a.GetDrill()) + pcbnew.ToMM(b.GetDrill())) / 2 < 0.5:
                for v in (a, b):
                    if v.GetDrill() > pcbnew.FromMM(0.2):
                        v.SetDrill(pcbnew.FromMM(0.2))
                        n += 1
    return n


def stufe2(ses, dsn2):
    """Zweite Routing-Stufe: Signale aus Stufe 1 (SES) einlesen und sperren (im DSN „fix“), dann ein neues DSN MIT
    GND exportieren – Freerouting verlegt in Stufe 2 nur noch GND (und evtl. übrige Verbindungen). So bekommt jedes
    GND-Pad eine sichere Leitung; die Flächen kommen in `fertigstellen` dazu."""
    import pcbnew
    board = pcbnew.LoadBoard(str(PCB))
    ses = ses_bereinigen(ses)
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise RuntimeError("SES-Import fehlgeschlagen")
    for t_ in board.GetTracks():
        if t_.GetClass() == "PCB_VIA":
            t_.SetWidth(pcbnew.FromMM(0.6))
            t_.SetDrill(pcbnew.FromMM(0.3))
        t_.SetLocked(os.environ.get("KH_STUFE2_FEST", "0") == "1")   # offen: Freerouting darf umlegen (ripup)
    pcbnew.SaveBoard(str(PCB), board)
    if not pcbnew.ExportSpecctraDSN(board, str(dsn2)):
        raise RuntimeError("DSN-Export fehlgeschlagen")
    alt = os.environ.get("KH_GND_ROUTEN")
    os.environ["KH_GND_ROUTEN"] = "1"
    dsn_anpassen(dsn2)
    if alt is None:
        os.environ.pop("KH_GND_ROUTEN")
    else:
        os.environ["KH_GND_ROUTEN"] = alt
    n = sum(1 for t_ in board.GetTracks())
    print(f"Stufe 2: {n} Bahnen/Vias aus Stufe 1 gesperrt, DSN mit GND exportiert.")


def ses_bereinigen(ses, board=None):
    """Signal-Vias streichen, an denen nur auf EINER Lage Bahnen enden (Fanout-Reste von Freerouting); Vias desselben
    Netzes mit Mittenabstand < 0,8 mm zusammenlegen (Loch–Loch 0,5 mm). Vor dem Import (Löschen nach dem Import
    bringt die Python-Anbindung von KiCad zum Absturz – Erfahrung K2)."""
    text = Path(ses).read_text(encoding="utf-8")
    teile = re.split(r'(?=\(net )', text)
    raus = zus = 0
    pad_boxen = []
    if board is not None:
        for fp in board.GetFootprints():
            for p_ in fp.Pads():
                bb = p_.GetBoundingBox()
                pad_boxen.append((p_.GetNetname(), round(bb.GetLeft() / 100), round(-bb.GetBottom() / 100),
                                  round(bb.GetRight() / 100), round(-bb.GetTop() / 100)))
    for i, teil in enumerate(teile):
        m = re.match(r'\(net "?([^"\s]+)"?', teil)
        if not m or m.group(1) == "GND":
            continue
        punkte = {}
        for lage, pfad in re.findall(r'\(path (\S+) \d+\s+([-\d\s]+)\)', teil):
            z = [int(v) for v in pfad.split()]
            punkte.setdefault(lage, set()).update(zip(z[0::2], z[1::2]))

        netz = m.group(1)

        def auf_pad(xy):          # Via im/auf einem Pad desselben Netzes (Freerouting setzt Vias auch in SMD-Pads)
            return any(x0 <= xy[0] <= x1 and y0 <= xy[1] <= y1 for n_, x0, y0, x1, y1 in pad_boxen if n_ == netz)

        def pruefe(mv):
            nonlocal raus
            xy = (int(mv.group(1)), int(mv.group(2)))
            if len([ly for ly, pk in punkte.items() if xy in pk]) <= 1 and not auf_pad(xy):
                raus += 1
                return ""
            return mv.group(0)
        teil = re.sub(r'\(via "[^"]+" (-?\d+) (-?\d+)\s*\)\s*', pruefe, teil)
        vs = [(int(a), int(b)) for a, b in re.findall(r'\(via "[^"]+" (-?\d+) (-?\d+)\s*\)', teil)]
        ersetzt = {}
        for a_ in range(len(vs)):
            for b_ in range(a_ + 1, len(vs)):
                if vs[a_] in ersetzt or vs[b_] in ersetzt:
                    continue
                if 0 < math.hypot(vs[a_][0] - vs[b_][0], vs[a_][1] - vs[b_][1]) < 8000:
                    ersetzt[vs[b_]] = vs[a_]
        for (bx, by), (ax, ay) in ersetzt.items():
            teil = re.sub(rf'\(via "[^"]+" {bx} {by}\s*\)\s*', "", teil, count=1)
            teil = re.sub(rf'(?<![\d-]){bx} {by}(?!\d)', f"{ax} {ay}", teil)
            zus += 1
        teile[i] = teil
    geschoben = vias_auseinander(teile, board) if board is not None else 0
    neu = Path(ses).with_name(Path(ses).stem + "_bereinigt.ses")
    neu.write_text("".join(teile), encoding="utf-8")
    print(f"SES bereinigt: {raus} einseitige Vias gestrichen, {zus} zu nahe Vias desselben Netzes zusammengelegt, "
          f"{geschoben} Vias verschiedener Netze auf Loch–Loch 0,5 mm auseinandergeschoben.")
    return neu


# =============================================================================
#  FERTIGSTELLEN: SES einlesen, GND-Flächen beidseitig, Stitching
# =============================================================================
STITCH_RASTER = 3.0          # Datenblatt BT1058 Kap. 9.2: GND-Vias höchstens 3 mm Abstand, auch entlang der Kanten


LADEWEG_NETZE = ("VBUS_R", "LADER_VIN", "VBAT_LADE", "VBAT")   # VBAT: Kabelader 3 -> Q4 auf R gehört zum Ladeweg


def ladeweg_verbreitern(board):
    """Entwurf 7: Bahnen des Ladewegs (Spannungsabfall senken) so breit machen, wie Abstand 0,15 mm (+ 0,02 Reserve) zu fremden
    Pads/Bahnen/Vias und Randabstand 0,3 mm es zulassen (Stufen LADEWEG_BREITE … 0,4 mm). Der DRC prüft anschließend alles."""
    import pcbnew
    from pcbnew import FromMM as mm
    n = 0
    # lange Bahnstücke in ≤ 1 mm lange Stücke teilen, damit eine einzelne Engstelle nicht das ganze Stück schmal hält
    for t in [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() in LADEWEG_NETZE]:
        k = int(pcbnew.ToMM(t.GetLength()) / 1.0)
        if k < 2:
            continue
        a, b = t.GetStart(), t.GetEnd()
        pts = [pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * i / k), int(a.y + (b.y - a.y) * i / k)) for i in range(k + 1)]
        t.SetEnd(pts[1])
        for i in range(1, k):
            nt = pcbnew.PCB_TRACK(board)
            nt.SetStart(pts[i]); nt.SetEnd(pts[i + 1]); nt.SetLayer(t.GetLayer()); nt.SetWidth(t.GetWidth())
            nt.SetNetCode(t.GetNetCode())
            board.Add(nt)
    fremd_alle = [p_ for fp in board.GetFootprints() for p_ in fp.Pads()] + list(board.GetTracks())
    spuren = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() in LADEWEG_NETZE]
    for t in sorted(spuren, key=lambda x: x.GetLength()):
        a, b = t.GetStart(), t.GetEnd()
        L_ = max(1, int(pcbnew.ToMM(t.GetLength()) / 0.08))
        pkt = [pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * i / L_), int(a.y + (b.y - a.y) * i / L_)) for i in range(L_ + 1)]
        ly = t.GetLayer()
        fremd = [o for o in fremd_alle if o.GetNetname() != t.GetNetname() and o.IsOnLayer(ly)]
        alt = t.GetWidth()
        for w in (LADEWEG_BREITE, 0.5, 0.45, 0.4):
            if mm(w) <= alt:
                break
            rd = w / 2 + 0.15 + 0.02
            if any(o.HitTest(q, mm(rd)) for q in pkt for o in fremd):
                continue
            if any(rand_abstand(pcbnew_mm(q)) < w / 2 + 0.3 + 0.05 for q in pkt):
                continue
            t.SetWidth(mm(w))
            n += 1
            break
    return n, len(spuren)


def fertigstellen(ses):
    import pcbnew
    from pcbnew import FromMM as mm
    board = pcbnew.LoadBoard(str(PCB))
    if ses and ses != "-":
        ses = ses_bereinigen(ses, board)
        if not pcbnew.ImportSpecctraSES(board, str(ses)):
            raise RuntimeError("SES-Import fehlgeschlagen")
        for v in board.GetTracks():                   # Routing-Vias (im DSN 0,65 mm) auf 0,6 mm
            if v.GetClass() == "PCB_VIA":
                v.SetWidth(mm(0.6))
                v.SetDrill(mm(0.3))
        if PLATINE == "R":
            n_hf = hf_leitung(board)
            print(f"  HF-Leitung zu J8 geprüft/ergänzt, {n_hf} neue Zaun-Vias")
        # Freerouting verengt einzelne kurze Stücke an Feinraster-Pads unter das JLC-Minimum (29.10.2026: 0,075 mm an
        # BT_SYS_CTRL) -> auf das Minimum verbreitern; ob der Abstand dann reicht, prüft der DRC (Abbruch sonst)
        bmin = mm(0.127 if LAGEN == 2 else 0.09)
        n_breit = 0
        for t_ in board.GetTracks():
            if t_.GetClass() == "PCB_TRACK" and t_.GetWidth() < bmin:
                t_.SetWidth(bmin)
                n_breit += 1
        if n_breit:
            print(f"  {n_breit} Bahnstücke auf die Mindestbreite {bmin / 1e6:.3f} mm verbreitert")
        n_lw, n_lw_ges = ladeweg_verbreitern(board)
        print(f"  Ladeweg: {n_lw} von {n_lw_ges} Bahnstücken (VBUS_R, LADER_VIN, VBAT_LADE, VBAT) auf bis zu {LADEWEG_BREITE} mm verbreitert")
        n_klein = loch_abstand(board) if LAGEN == 4 else 0
        if n_klein:
            print(f"  {n_klein} Via-Bohrungen auf 0,2 mm verkleinert (Loch–Loch ≥ 0,5 mm zu fremden Netzen; "
                  "Ring 0,2 mm, wie K2-Träger ohne Aufpreis)")
    gnd = board.FindNet("GND")
    n_ep = ep_stiche(board)
    if n_ep:
        print(f"  {n_ep} GND-Stiche/Thermal-Vias an den Wärmepads von U2/U5 gesetzt")
    for z in list(board.Zones()):
        if not z.GetIsRuleArea():
            board.Remove(z)
    for layer in _alle_cu():
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNetCode(gnd.GetNetCode())
        z.SetZoneName(f"GND_{board.GetLayerName(layer)}")
        z.SetAssignedPriority(0)
        ol = z.Outline()
        ol.NewOutline()
        for Y, Z in umriss_cad():
            v = _V(Y, Z)
            ol.Append(v.x, v.y)
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.35))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(z)
    # erst MIT Inseln füllen (sonst fehlen Flächenstücke, die erst durch Stitching-Vias angebunden werden), Vias setzen,
    # dann Inseln ohne Anbindung entfernen
    filler = pcbnew.ZONE_FILLER(board)
    for z in board.Zones():
        if not z.GetIsRuleArea():
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    filler.Fill(board.Zones())
    n_vias = stitching(board, filler)
    for z in board.Zones():
        if not z.GetIsRuleArea():
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    filler.Fill(board.Zones())
    n_pad = n_frag = 0
    offen = []
    for _ in range(5):
        for z in board.Zones():
            if not z.GetIsRuleArea():
                z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
        filler.Fill(board.Zones())
        nf = fragmente_verbinden(board)
        n_frag += nf
        if nf:
            filler.Fill(board.Zones())
        n_neu, offen = gnd_nachbinden(board)
        n_pad += n_neu
        for z in board.Zones():
            if not z.GetIsRuleArea():
                z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        filler.Fill(board.Zones())
        if not (n_neu or nf):
            break
    print(f"  {n_frag} Vias verbinden getrennte GND-Flächenstücke oben/unten.")
    if offen:
        print("  GND-Pads ohne Anbindung: " + ", ".join(offen))
    print(f"  {n_pad} GND-Pads per Stich + Via an die Gegenfläche angebunden.")
    n_lose = lose_gnd_bahnen(board)
    if n_lose:
        filler.Fill(board.Zones())
        print(f"  {n_lose} GND-Bahnstücke ohne Pad/Via mit eigenem Via an die GND-Ebene gebunden")
    n_stummel = lose_enden(board)
    if n_stummel:
        print(f"  {n_stummel} Bahnstummel ohne Anschluss entfernt (Freerouting-Reste)")
    n_weg = haengende_gnd_vias(board)
    if n_weg:
        filler.Fill(board.Zones())
        print(f"  {n_weg} GND-Vias entfernt, die nur noch an einer Lage hingen (Flächeninsel entfernt)")
    n_stummel2 = lose_enden(board)           # Stummel, die erst durch die Schritte davor frei geworden sind
    if n_stummel2:
        print(f"  {n_stummel2} weitere Bahnstummel entfernt")
    board.BuildConnectivity()
    pcbnew.SaveBoard(str(PCB), board)
    spuren = list(board.GetTracks())
    vias = [t for t in spuren if t.GetClass() == "PCB_VIA"]
    print(f"Fertig: {len(spuren) - len(vias)} Segmente, {len(vias)} Vias ({n_vias} Stitching), GND auf {LAGEN} Lagen "
          "gefüllt.")


def lose_enden(board, max_mm=float(os.environ.get("KH_STUMMEL_MM", "3.0"))):
    """Kurze Bahnstücke (≤ max_mm), deren eines Ende weder Pad noch Via noch andere Bahn berührt, entfernen."""
    import pcbnew
    weg = []
    bahnen = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = [v for v in board.GetTracks() if v.GetClass() == "PCB_VIA"]
    pads = [p_ for fp in board.GetFootprints() for p_ in fp.Pads()]
    for t in bahnen:
        if t.GetLength() / 1e6 > max_mm or t.GetNetname() == "RF_EXT":
            continue
        for e in (t.GetStart(), t.GetEnd()):
            frei = not any(o is not t and o.GetLayer() == t.GetLayer() and o.GetNetCode() == t.GetNetCode() and
                           (o.HitTest(e, t.GetWidth() // 2)) for o in bahnen) and \
                not any(v.GetNetCode() == t.GetNetCode() and v.HitTest(e) for v in vias) and \
                not any(p_.GetNetCode() == t.GetNetCode() and p_.IsOnLayer(t.GetLayer()) and p_.HitTest(e) for p_ in pads)
            if frei:
                weg.append(t)
                break
    for t in weg:
        board.Remove(t)
    return len(weg)


def haengende_gnd_vias(board):
    """GND-Vias, die auf höchstens einer Kupferlage Anschluss haben (Fläche oder Bahnende), entfernen."""
    import pcbnew
    fl = {}
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == "GND":
            fl[z.GetLayer()] = z.GetFilledPolysList(z.GetLayer())
    bahnen = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND"]
    pads = [p_ for fp in board.GetFootprints() for p_ in fp.Pads() if p_.GetNetname() == "GND"]
    weg = []
    for v in board.GetTracks():
        if v.GetClass() != "PCB_VIA" or v.GetNetname() != "GND":
            continue
        pos = v.GetPosition()
        lagen = 0
        for ly in _alle_cu():
            an = (ly in fl and fl[ly].Contains(pos)) or \
                any(t.GetLayer() == ly and (abs(t.GetStart().x - pos.x) < 2000 and abs(t.GetStart().y - pos.y) < 2000 or
                                            abs(t.GetEnd().x - pos.x) < 2000 and abs(t.GetEnd().y - pos.y) < 2000)
                    for t in bahnen) or any(p_.IsOnLayer(ly) and p_.HitTest(pos) for p_ in pads)
            lagen += 1 if an else 0
        if lagen <= 1:
            weg.append(v)
    for v in weg:
        board.Remove(v)
    return len(weg)


def lose_gnd_bahnen(board):
    """GND-Bahnstücke, die nur über Flächen mit dem Rest verbunden sind (kein Pad, kein Via in ihrem Verbund), bekommen
    ein Via an einem Ende. Grund (29.10.2026): Im 180°-gedrehten Nutzen-Exemplar fiel die Füllung anders aus und ein
    solches Stück an U102 hing in der Luft. Mit Via hängt es zusätzlich an der GND-Ebene L2 (bzw. der Gegenseite)."""
    import pcbnew
    from pcbnew import FromMM as mm
    gnd = board.FindNet("GND")
    bahnen = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND"]
    vias = [v for v in board.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]
    pads = [p_ for fp in board.GetFootprints() for p_ in fp.Pads() if p_.GetNetname() == "GND"]
    # Bahnenden knapp neben einem GND-Pad (Freerouting endet teils auf der Padkante) bis zur Padmitte verlängern
    n_rand = 0
    for t in list(bahnen):
        for e in (t.GetStart(), t.GetEnd()):
            for p_ in pads:
                if p_.IsOnLayer(t.GetLayer()) and not p_.HitTest(e) and p_.HitTest(e, mm(0.15)):
                    s_ = pcbnew.PCB_TRACK(board)
                    s_.SetStart(e)
                    s_.SetEnd(p_.GetPosition())
                    s_.SetWidth(min(t.GetWidth(), mm(0.2)))
                    s_.SetLayer(t.GetLayer())
                    s_.SetNet(gnd)
                    board.Add(s_)
                    n_rand += 1
                    break
    if n_rand:
        print(f"  {n_rand} GND-Bahnenden von der Padkante bis zur Padmitte verlängert")
    # Verbund nur über Bahnen/Vias/Pads (ohne Flächen) bilden
    eltern = list(range(len(bahnen)))

    def w(i):
        while eltern[i] != i:
            eltern[i] = eltern[eltern[i]]
            i = eltern[i]
        return i

    def nah(a, b):
        return abs(a.x - b.x) < 2000 and abs(a.y - b.y) < 2000
    for i, a in enumerate(bahnen):
        for j in range(i + 1, len(bahnen)):
            b = bahnen[j]
            if a.GetLayer() == b.GetLayer() and any(nah(p, q) for p in (a.GetStart(), a.GetEnd())
                                                    for q in (b.GetStart(), b.GetEnd())):
                eltern[w(i)] = w(j)
    verankert = set()
    for i, t in enumerate(bahnen):
        for e in (t.GetStart(), t.GetEnd()):
            if any(nah(e, v.GetPosition()) for v in vias) or any(p_.IsOnLayer(t.GetLayer()) and p_.HitTest(e)
                                                               for p_ in pads):
                verankert.add(w(i))
    sperren = [z.Outline() for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    bohr = _bohrungen(board)
    fremd = [t for t in board.GetTracks() if t.GetNetname() != "GND"] + \
            [p_ for fp in board.GetFootprints() for p_ in fp.Pads() if p_.GetNetname() != "GND"]
    n, erledigt = 0, set()
    for i, t in enumerate(bahnen):
        g = w(i)
        if g in verankert or g in erledigt:
            continue
        for e in (t.GetEnd(), t.GetStart()):
            if any(s_.Contains(e) for s_ in sperren) or not _via_frei(board, e, bohr, 0.85):
                continue
            if any(it.HitTest(e, mm(0.3 + 0.15 + 0.02)) for it in fremd):
                continue
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(e)
            v.SetWidth(mm(0.6))
            v.SetDrill(mm(0.3))
            v.SetNet(gnd)
            board.Add(v)
            bohr.append((e, 0.15))
            erledigt.add(g)
            n += 1
            break
    return n


def ep_stiche(board):
    """GND-Pins von U2 (WQFN-20) und U5 (WSON-8) mit einer kurzen 0,2-mm-Bahn zum eigenen Wärmepad verbinden.
    Grund (29.10.2026): Im 180°-gedrehten Nutzen-Exemplar fiel die GND-Füllung zwischen Pin und Wärmepad anders aus
    (Rundung der Füllgeometrie) -> U102 Pins 9/13/19 unverbunden. Die Bahn läuft senkrecht vom Pin zur Bauteilmitte,
    zwischen den Nachbarpins hindurch (Raster 0,5 mm, Bahn 0,2 mm schmaler als das Pad 0,25 mm). Idempotent."""
    import pcbnew
    from pcbnew import FromMM as mm
    gnd = board.FindNet("GND")
    n = 0
    vorhanden = {(t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) for t in board.GetTracks()
                 if t.GetNetname() == "GND" and t.GetClass() == "PCB_TRACK"}
    fremd = [t for t in board.GetTracks() if t.GetNetname() != "GND"] + \
            [p_ for f_ in board.GetFootprints() for p_ in f_.Pads() if p_.GetNetname() != "GND"]
    gvias = [v.GetPosition() for v in board.GetTracks() if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND"]
    for fp in board.GetFootprints():
        if fp.GetReference() not in ("U2", "U5"):
            continue
        ep = max(fp.Pads(), key=lambda p_: p_.GetSize(pcbnew.F_Cu).x * p_.GetSize(pcbnew.F_Cu).y)
        c = ep.GetPosition()
        # Thermal-Vias im Wärmepad (Wärme + feste Anbindung an die GND-Ebene L2, unabhängig von der Füllung);
        # 0,3/0,6 mm, Raster 1,2 mm, nur wo auf allen Lagen kein fremdes Kupfer näher als 0,2 mm ist
        eb = ep.GetBoundingBox()
        for ox in (-0.6, 0.6):
            for oy in (-0.6, 0.6):
                v_ = pcbnew.VECTOR2I(c.x + mm(ox), c.y + mm(oy))
                if not (eb.GetLeft() + mm(0.3) <= v_.x <= eb.GetRight() - mm(0.3) and
                        eb.GetTop() + mm(0.3) <= v_.y <= eb.GetBottom() - mm(0.3)):
                    continue
                if any(abs(v_.x - q.x) < 1000 and abs(v_.y - q.y) < 1000 for q in gvias):
                    continue
                if any(it.HitTest(v_, mm(0.3 + 0.2)) for it in fremd):
                    continue
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(v_)
                v.SetWidth(mm(0.6))
                v.SetDrill(mm(0.3))
                v.SetNet(gnd)
                board.Add(v)
                gvias.append(v_)
                n += 1
        halb = min(ep.GetSize(pcbnew.F_Cu).x, ep.GetSize(pcbnew.F_Cu).y) / 2
        for p_ in fp.Pads():
            if p_ is ep or p_.GetNetname() != "GND":
                continue
            a = p_.GetPosition()
            pb, eb = p_.GetBoundingBox(), ep.GetBoundingBox()
            if eb.Contains(a):     # Teilstück des Wärmepads selbst
                continue
            # entlang der Pad-Längsachse (senkrecht zur Pinreihe) bis 0,15 mm in das Wärmepad
            if pb.GetWidth() >= pb.GetHeight():
                if not (eb.GetTop() + mm(0.1) < a.y < eb.GetBottom() - mm(0.1)):
                    continue
                x = eb.GetLeft() + mm(0.15) if a.x < c.x else eb.GetRight() - mm(0.15)
                ende = pcbnew.VECTOR2I(x, a.y)
            else:
                if not (eb.GetLeft() + mm(0.1) < a.x < eb.GetRight() - mm(0.1)):
                    continue
                y = eb.GetTop() + mm(0.15) if a.y < c.y else eb.GetBottom() - mm(0.15)
                ende = pcbnew.VECTOR2I(a.x, y)
            if (a.x, a.y, ende.x, ende.y) in vorhanden:     # Stich schon da (idempotent)
                continue
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(a)
            t.SetEnd(ende)
            t.SetWidth(mm(0.2))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(gnd)
            board.Add(t)
            n += 1
    return n


def gnd_verbund(board):
    """Union-Find über GND-Flächenstücke (beide Lagen), GND-Vias, THT-Pads und SMD-Pads (Pad ∩ Flächenstück).
    Rückgabe: (stuecke {(lage, i): poly}, wurzel(), haupt-Wurzel, Pad-Schlüssel)."""
    import pcbnew
    stuecke = {}
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != "GND":
            continue
        ly = z.GetLayer()
        poly = z.GetFilledPolysList(ly)
        for i in range(poly.OutlineCount()):
            sp = pcbnew.SHAPE_POLY_SET()
            sp.AddOutline(poly.Outline(i))
            for j in range(poly.HoleCount(i)):
                sp.AddHole(poly.Hole(i, j))
            stuecke[(ly, i)] = sp
    eltern = {}

    def wurzel(k):
        while eltern.setdefault(k, k) != k:
            eltern[k] = eltern[eltern[k]]
            k = eltern[k]
        return k

    def verbinde(a, b):
        eltern[wurzel(a)] = wurzel(b)
    for k in stuecke:
        wurzel(("S",) + k)
    for v in board.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND":
            kv = ("V", v.m_Uuid.AsString())
            wurzel(kv)
            for (ly, i), sp in stuecke.items():
                if sp.Contains(v.GetPosition()):
                    verbinde(kv, ("S", ly, i))
    bahnen = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND"]
    pads = {}
    for fp in board.GetFootprints():
        for p_ in fp.Pads():
            if p_.GetNetname() != "GND":
                continue
            kp = ("P", fp.GetReference(), p_.GetNumber(), p_.m_Uuid.AsString())
            pads[kp] = (fp, p_)
            wurzel(kp)
            for ly in (pcbnew.F_Cu, pcbnew.B_Cu):
                if not p_.IsOnLayer(ly):
                    continue
                pp_ = p_.GetEffectivePolygon(ly)
                for (sl, i), sp in stuecke.items():
                    if sl == ly:
                        sch = pcbnew.SHAPE_POLY_SET(sp)
                        sch.BooleanIntersection(pp_)
                        if sch.OutlineCount():
                            verbinde(kp, ("S", sl, i))
                for t_ in bahnen:
                    if t_.IsOnLayer(ly) and (pp_.Contains(t_.GetStart()) or pp_.Contains(t_.GetEnd())):
                        verbinde(kp, ("T", t_.m_Uuid.AsString()))
    for t_ in bahnen:
        kt = ("T", t_.m_Uuid.AsString())
        wurzel(kt)
        for ende in (t_.GetStart(), t_.GetEnd()):
            for v in board.GetTracks():
                if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND" and \
                        abs(v.GetPosition().x - ende.x) < 1000 and abs(v.GetPosition().y - ende.y) < 1000:
                    verbinde(kt, ("V", v.m_Uuid.AsString()))
            for (sl, i), sp in stuecke.items():
                if t_.IsOnLayer(sl) and sp.Contains(ende):
                    verbinde(kt, ("S", sl, i))
    # Hauptverbund = der mit den meisten Pads
    zahl = {}
    for kp in pads:
        zahl[wurzel(kp)] = zahl.get(wurzel(kp), 0) + 1
    haupt = max(zahl, key=zahl.get) if zahl else None
    return stuecke, wurzel, haupt, pads


def _via_frei(board, pt, bohr, mind=0.8):
    import pcbnew
    return all(math.hypot(pcbnew.ToMM(pt.x - q.x), pcbnew.ToMM(pt.y - q.y)) >= mind + r for q, r in bohr)


def _bohrungen(board):
    import pcbnew
    b = [(t.GetPosition(), 0.15) for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    b += [(p_.GetPosition(), pcbnew.ToMM(max(p_.GetDrillSize().x, p_.GetDrillSize().y)) / 2)
          for fp in board.GetFootprints() for p_ in fp.Pads() if p_.GetDrillSize().x > 0]
    return b


def fragmente_verbinden(board):
    """GND-Flächenstücke, die nicht zum Hauptverbund gehören, über ein Via an die GND-Ebene (In1) anschließen. Das Via
    muss auf JEDER Lage in einer (um 0,32 mm verkleinerten) GND-Fläche liegen = kein fremdes Kupfer in der Nähe."""
    import pcbnew
    from pcbnew import FromMM as mm
    gnd = board.FindNet("GND")
    stuecke, wurzel, haupt, pads = gnd_verbund(board)
    sperren = [z.Outline() for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    bohr = _bohrungen(board)
    klein = {}
    for k, sp in stuecke.items():
        s2 = pcbnew.SHAPE_POLY_SET(sp)
        s2.Deflate(mm(0.32), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
        klein[k] = s2
    lage_alle = {}
    for (ly, i), sp in klein.items():
        lage_alle.setdefault(ly, pcbnew.SHAPE_POLY_SET()).BooleanAdd(sp)
    # Entwurf 5: auf den Gegenlagen nur die HAUPT-Fläche zulassen (ein Via in eine andere Insel verbindet nichts)
    lage_haupt = {}
    for (ly, i), sp in klein.items():
        if wurzel(("S", ly, i)) == haupt:
            lage_haupt.setdefault(ly, pcbnew.SHAPE_POLY_SET()).BooleanAdd(sp)
    n = 0
    for k in [k for k in stuecke if wurzel(("S",) + k) != haupt]:
        sch = pcbnew.SHAPE_POLY_SET(klein[k])
        for ly in lage_alle:
            if ly != k[0]:
                sch.BooleanIntersection(lage_haupt.get(ly, pcbnew.SHAPE_POLY_SET()))
        if not sch.OutlineCount():
            continue
        bb = sch.BBox()
        gesetzt = None
        y = bb.GetTop()
        while y <= bb.GetBottom() and gesetzt is None:
            x = bb.GetLeft()
            while x <= bb.GetRight():
                pt = pcbnew.VECTOR2I(x, y)
                if sch.Contains(pt) and _via_frei(board, pt, bohr) and not any(s.Contains(pt) for s in sperren):
                    gesetzt = pt
                    break
                x += mm(0.2)
            y += mm(0.2)
        if gesetzt is None:
            continue
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(gesetzt)
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(gnd)
        board.Add(v)
        bohr.append((gesetzt, 0.15))
        n += 1
    return n


def _gnd_cluster(board):
    """GND-Pads, die NICHT mit dem größten GND-Verbund (Flächen + Vias + Bahnen) verbunden sind."""
    board.BuildConnectivity()
    conn = board.GetConnectivity()
    pads = [(fp, p) for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetname() == "GND"]
    gruppen = []
    gesehen = set()
    for fp, p in pads:
        k = p.m_Uuid.AsString()
        if k in gesehen:
            continue
        verb = {it.m_Uuid.AsString() for it in conn.GetConnectedItems(p)} | {k}
        gruppe = [(f2, p2) for f2, p2 in pads if p2.m_Uuid.AsString() in verb]
        gesehen |= {p2.m_Uuid.AsString() for _, p2 in gruppe}
        gruppen.append((len(verb), gruppe))
    gruppen.sort(key=lambda g: -g[0])
    return [x for _, g in gruppen[1:] for x in g]


def gnd_nachbinden(board):
    """Je isoliertem GND-Pad: kurzer Stich (0,3 mm) auf der Padlage zu einem neuen Via, das in der GND-Fläche der
    Gegenlage liegt; frei geprüft gegen fremde Bahnen/Pads/Vias (Abstand 0,2 mm) und Sperrflächen."""
    import pcbnew
    from pcbnew import FromMM as mm
    gnd = board.FindNet("GND")
    stuecke, wurzel, haupt, pads = gnd_verbund(board)
    flaechen = {ly: pcbnew.SHAPE_POLY_SET() for ly in _alle_cu()}
    for (ly, i), sp in stuecke.items():
        if wurzel(("S", ly, i)) == haupt:
            flaechen[ly].BooleanAdd(sp)
    for ly in flaechen:
        flaechen[ly].Deflate(mm(0.32), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
    isoliert = [(fp, p_) for kp, (fp, p_) in pads.items() if wurzel(kp) != haupt]
    sperren = [z.Outline() for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    bohr = [(t.GetPosition(), 0.15) for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    bohr += [(p_.GetPosition(), pcbnew.ToMM(max(p_.GetDrillSize().x, p_.GetDrillSize().y)) / 2)
             for fp in board.GetFootprints() for p_ in fp.Pads() if p_.GetDrillSize().x > 0]
    fremd = {ly: [] for ly in _alle_cu()}
    for t in board.GetTracks():
        if t.GetNetname() != "GND":
            for ly in fremd:
                if t.IsOnLayer(ly):
                    fremd[ly].append(t)
    for fp in board.GetFootprints():
        for p_ in fp.Pads():
            if p_.GetNetname() != "GND":
                for ly in fremd:
                    if p_.IsOnLayer(ly):
                        fremd[ly].append(p_)
    n, offen = 0, []
    for fp, pad in isoliert:
        if pad.GetDrillSize().x > 0:
            offen.append(f"{fp.GetReference()}.{pad.GetNumber()}")
            continue
        ly = pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
        gegen = pcbnew.In1_Cu if LAGEN == 4 else (pcbnew.B_Cu if ly == pcbnew.F_Cu else pcbnew.F_Cu)  # Ziel-Fläche
        c = pad.GetPosition()
        gefunden = None
        for rad in (0.0, 0.7, 0.9, 1.1, 1.3, 1.6, 1.9, 2.3, 2.8, 3.4):
            for k in range(1 if rad == 0 else 32):
                w = 2 * math.pi * k / 32
                v_ = pcbnew.VECTOR2I(c.x + mm(rad * math.cos(w)), c.y + mm(rad * math.sin(w)))
                if rad == 0 and min(pad.GetSize(ly).x, pad.GetSize(ly).y) < mm(0.95):
                    continue
                if not flaechen[gegen].Contains(v_) or any(sp.Contains(v_) for sp in sperren):
                    continue
                if any(math.hypot(pcbnew.ToMM(v_.x - q.x), pcbnew.ToMM(v_.y - q.y)) < 0.55 + r + 0.15 for q, r in bohr):
                    continue
                pkt = [pcbnew.VECTOR2I(int(c.x + (v_.x - c.x) * i / 12), int(c.y + (v_.y - c.y) * i / 12))
                       for i in range(13)]
                if any(it.HitTest(q_, mm(0.15 + 0.15 + 0.02)) for q_ in pkt[1:] for it in fremd[ly]):
                    continue
                if any(it.HitTest(v_, mm(0.3 + 0.15 + 0.02)) for l_ in _alle_cu() for it in fremd[l_]):
                    continue
                gefunden = v_
                break
            if gefunden is not None:
                break
        if gefunden is None:
            # Rückfall (Entwurf 5, 2 Lagen): kein Via-Platz -> Stich 0,25 mm auf derselben Lage in die Haupt-GND-Fläche
            for rad in (0.6, 0.9, 1.2, 1.6, 2.0, 2.5, 3.0, 3.6):
                for k in range(48):
                    w = 2 * math.pi * k / 48
                    q2 = pcbnew.VECTOR2I(c.x + mm(rad * math.cos(w)), c.y + mm(rad * math.sin(w)))
                    if not flaechen[ly].Contains(q2):
                        continue
                    pkt = [pcbnew.VECTOR2I(int(c.x + (q2.x - c.x) * i / 16), int(c.y + (q2.y - c.y) * i / 16))
                           for i in range(17)]
                    if any(it.HitTest(q_, mm(0.125 + 0.15 + 0.02)) for q_ in pkt[1:] for it in fremd[ly]):
                        continue
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(c)
                    t.SetEnd(q2)
                    t.SetWidth(mm(0.25))
                    t.SetLayer(ly)
                    t.SetNet(gnd)
                    board.Add(t)
                    gefunden = q2
                    break
                if gefunden is not None:
                    break
            if gefunden is None:
                offen.append(f"{fp.GetReference()}.{pad.GetNumber()}")
            else:
                n += 1
            continue
        if gefunden != c:
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(c)
            t.SetEnd(gefunden)
            t.SetWidth(mm(0.3))
            t.SetLayer(ly)
            t.SetNet(gnd)
            board.Add(t)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(gefunden)
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(gnd)
        board.Add(v)
        bohr.append((gefunden, 0.15))
        fremd[ly].append(v)     # (gleiches Netz, nur als Abstandshalter für weitere Vias)
        n += 1
    return n, offen


def stitching(board, filler):
    """GND-Vias: Raster 3 mm innen und Reihe 1,0 mm innerhalb der Platinenkante (Abstand ≤ 3 mm), nur wo beide
    Flächen GND sind; nicht in Sperrflächen (Antenne, Bohrungen, Stege)."""
    import pcbnew
    from pcbnew import FromMM as mm
    gnd = board.FindNet("GND")
    flaechen = {}
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == "GND":
            poly = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(z.GetLayer()))
            poly.Deflate(mm(0.36), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
            flaechen[z.GetLayer()] = poly
    bohr = [(t.GetPosition(), 0.3) for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    bohr += [(p_.GetPosition(), pcbnew.ToMM(max(p_.GetDrillSize().x, p_.GetDrillSize().y)) / 2)
             for fp in board.GetFootprints() for p_ in fp.Pads() if p_.GetDrillSize().x > 0]
    sperren = [z.Outline() for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    kandidaten = []
    # Randreihen 1,0 mm innerhalb der Außenkante und 1,0 mm außerhalb des Innenlochs, Schritt 2,5 mm (DB 9.2: GND-Vias
    # höchstens 3 mm Abstand entlang aller Kanten)
    for k_ in range(int(2 * math.pi * 55 / 2.5)):
        t = 2 * math.pi * k_ / int(2 * math.pi * 55 / 2.5)
        Y, Z = ELL_A * math.cos(t), ELL_B * math.sin(t)
        nY, nZ = math.cos(t) / ELL_A, math.sin(t) / ELL_B           # Normale der Ellipse
        nn = math.hypot(nY, nZ)
        kandidaten.append(("rand", kicad(Y - nY / nn * 1.0, Z - nZ / nn * 1.0)))
    for k_ in range(int(2 * math.pi * (LOCH_R + 1) / 2.5)):
        t = 2 * math.pi * k_ / int(2 * math.pi * (LOCH_R + 1) / 2.5)
        kandidaten.append(("rand", kicad((LOCH_R + 1.0) * math.cos(t), (LOCH_R + 1.0) * math.sin(t))))
    x0, y0, x1, y1 = _box([kicad(-ELL_A, ELL_B), kicad(ELL_A, -ELL_B)])
    y = y0 + 1.5
    while y < y1:
        x = x0 + 1.5
        while x < x1:
            kandidaten.append(("raster", (x, y)))
            x += STITCH_RASTER / 2
        y += STITCH_RASTER / 2
    n = 0
    for art, (x, y) in kandidaten:
        if art == "rand" and rand_abstand((x, y)) < 0.9:
            continue
        if art == "raster" and rand_abstand((x, y)) < 0.9:
            continue
        pt = pcbnew.VECTOR2I(mm(x), mm(y))
        mind = 0.8 if art == "rand" else 1.6        # Raster: nicht dichter als nötig
        if any(math.hypot(pcbnew.ToMM(pt.x - q.x), pcbnew.ToMM(pt.y - q.y)) < mind + r for q, r in bohr):
            continue
        if any(sp.Contains(pt) for sp in sperren):
            continue
        if not all(f.Contains(pt) for f in flaechen.values()):
            continue
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pt)
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(gnd)
        board.Add(v)
        bohr.append((pt, 0.15))
        n += 1
    return n


# =============================================================================
#  DRC-Auswertung
# =============================================================================
DRC_WARNUNG_OK = {     # Typ -> Begründung (Warnungen, die bewusst stehen bleiben)
    "silk_over_copper": "Siebdruck wird an Lötstopp-Öffnungen von JLC beschnitten",
    "silk_overlap": "Siebdruck-Texte dicht gesetzt (lesbar geprüft)",
    "silk_edge_clearance": "Siebdruck nahe der Kante (Kantenteile)",
    "lib_footprint_issues": "Footprints mit ergänzten 3D-Modellen",
    "connection_width": "Freerouting-Neckdown 0,1124 mm an Feinraster-Pads; im 180°-gedrehten Nutzen-Teil misst der DRC "
                        "am Übergang Bahn/Via 0,096 mm (Rundung der Formnäherung) – JLC-Minimum 4 Lagen 0,09 mm",
    "lib_footprint_mismatch": "Footprints mit ergänzten 3D-Modellen",
}


def drc_lesen(pfad):
    d = json.loads(Path(pfad).read_text(encoding="utf-8"))
    v = d.get("violations", [])
    u = d.get("unconnected_items", [])
    par = d.get("schematic_parity", [])
    return v, u, par


def drc_fehler(pfad):
    v, u, par = drc_lesen(pfad)
    n = sum(1 for x in v if x["severity"] == "error") + len(u) + sum(1 for x in par if x["severity"] == "error")
    print(n)


def bericht_drc(pfad, aus):
    from collections import Counter
    v, u, par = drc_lesen(pfad)
    alle = v + par
    c = Counter((x["severity"], x["type"]) for x in alle)
    art = "Nutzen" if "nutzen" in str(aus) else "Einzelplatine"
    zeilen = [f"DRC {art} ({K.DATUM_DE}): {sum(1 for x in alle if x['severity'] == 'error')} Fehler, "
              f"{sum(1 for x in alle if x['severity'] == 'warning')} Warnungen, {len(u)} ungeroutete Verbindungen"]
    for (sev, typ), n in sorted(c.items()):
        zeilen.append(f"  {sev:8s} {typ:32s} {n:4d}  {DRC_WARNUNG_OK.get(typ, '') if sev == 'warning' else ''}")
        for x in [x for x in alle if x["type"] == typ][:6]:
            zeilen.append("      " + x.get("description", "") + " | " +
                          "; ".join(i.get("description", "") for i in x.get("items", [])))
    for x in u[:20]:
        zeilen.append("  unverbunden: " + "; ".join(i.get("description", "") for i in x.get("items", [])))
    Path(aus).write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("\n".join(zeilen[:40]))



# =============================================================================
#  EINBAU-/UMRISS-PRÜFUNG
# =============================================================================
def _fp_name(fp):
    n = fp.GetFPID().GetLibItemName()
    return n.wx_str() if hasattr(n, "wx_str") else str(n)


def _feld(fp, name):
    for f_ in fp.GetFields():
        if f_.GetName() == name:
            return f_.GetText()
    return ""


def bauteil_hoehe(fp):
    """Bauhöhe über der Platinenoberseite [mm] aus der EasyEDA-Bibliothek (fremd_footprints.json) bzw. Modul 2,2 mm."""
    name = _fp_name(fp)
    if name in K.FREMD:
        return float(K.FREMD[name]["hoehe"])
    return {"Feasycom_FSC-BT1058": 2.2}.get(name, 0.0)


def stoessel_spitze(fp):
    """CAD (Y, Z) der Stößelspitze eines Kantentasters (lokal +y ab Footprint-Ursprung, Herstellerzeichnung)."""
    lcsc = _feld(fp, "LCSC")
    st = STOESSEL.get(lcsc, 2.0)
    Yc, Zc = cad(fp.GetPosition().x / 1e6, fp.GetPosition().y / 1e6)
    return fp_lokal_cad(Yc, Zc, fp.GetOrientationDegrees(), 0.0, st), st


def pruefe_einbau(aus):
    import pcbnew
    board = pcbnew.LoadBoard(str(PCB))
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    zeilen, fehler = [], []

    def ok(bed, text):
        zeilen.append(("OK    " if bed else "FEHLER") + " " + text)
        if not bed:
            fehler.append(text)
    pts = umriss_cad()
    ys = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    B, H = max(ys) - min(ys), max(zs) - min(zs)
    flaeche = _flaeche(pts) - math.pi * LOCH_R ** 2
    zeilen.append(f"Ringplatine {B:.2f} × {H:.2f} mm (Außenellipse Y ±{ELL_A} / Z ±{ELL_B}, Innenloch r {LOCH_R}), "
                  f"Fläche {flaeche:.0f} mm², Dicke {DICKE} mm, Unterseite bei CAD X {'+' if S == 1 else '−'}{PCB_X}")
    ok(B >= 70 and H >= 70, f"≥ 70 × 70 mm -> JLC bestückt ohne Fertigungsränder (LIESMICH §2.1)")
    luft = min(_ellipse_luft(Y, Zp, WAND_A, WAND_B) for Y, Zp in pts[::4])
    ok(luft >= 0.48, f"Außenkontur in der Muschel-Innenwand {WAND_A}/{WAND_B}: kleinste Luft {luft:.2f} mm (Soll 0,5)")
    ok(LOCH_R - TREIBER_RING_R >= 0.8, f"Innenloch r {LOCH_R} um den Treiberhalter-Ring r {TREIBER_RING_R}: "
       f"{LOCH_R - TREIBER_RING_R:.1f} mm Luft")
    # Steckrand der Schallwand unter der Außenkante: Auflagebreite, Unterseite frei
    aufl = min(ELL_A - STECKRAND_A, ELL_B - STECKRAND_B)
    zeilen.append(f"      Steckrand der Schallwand (innen {STECKRAND_A}/{STECKRAND_B}): Platine liegt auf ≥ {aufl:.1f} mm "
                  f"Breite auf (Platinenkante {ELL_A}/{ELL_B})")
    unten_pads = [(r, min(rand_abstand_aussen(q) for q in _pads_welt(fp))) for r, fp in fps.items()
                  if fp.IsFlipped() and _pads_welt(fp)]
    knapp = [f"{r} {d:.2f}" for r, d in unten_pads if d < STECKRAND_BAND]
    ok(not knapp, f"Unterseite: keine Testpads/Lötbrücken im {STECKRAND_BAND}-mm-Band an der Außenkante "
       f"(kleinster Abstand {min((d for _, d in unten_pads), default=99):.2f} mm){': ' + ', '.join(knapp) if knapp else ''}")
    # Kantenteile
    for ref, (Y, dreh, art, vorn, l, hb) in KANTE.items():
        fp = fps[ref]
        Yi, Zi = cad(fp.GetPosition().x / 1e6, fp.GetPosition().y / 1e6)
        ok(abs(Yi - Y) < 0.01 and abs(fp.GetOrientationDegrees() - (dreh if dreh <= 180 else dreh - 360)) < 0.1,
           f"{ref} bei Y = {Yi:+.2f} (Soll {Y:+.1f}), Drehung {fp.GetOrientationDegrees():.0f}° (Achse −Z wie CAD-Loch)")
        kante = z_unten(Y)
        dmin = min(rand_abstand(q) for q in _pads_welt(fp))
        if art == "mund":
            front = Zi - vorn
            zeilen.append(f"      Front Z {front:.2f}, Platinenkante Z {kante:.2f} -> {kante - front:+.2f} mm über die "
                          f"Kante (Mitte); Kupfer {dmin:.2f} mm innen")
            if ref in ("J1", "J9"):
                ok(abs((kante - front) - 0.3) < 0.02, "      USB-C-Mund 0,3 mm über die Kante (bündig mit der Muschelöffnung)")
            else:
                ecke = max(z_unten(Y - hb), z_unten(Y + hb))
                ok(front >= ecke - 0.01, f"      LED: Linsen-Ecke bündig mit der gekrümmten Kante, Mitte "
                   f"{front - kante:.2f} mm innen, nichts ragt über die Kante")
        else:
            (Ys, Zs), st = stoessel_spitze(fp)
            zeilen.append(f"      Kupfer {dmin:.2f} mm innen; Stößelspitze (Y {Ys:+.2f}, Z {Zs:.2f}) = "
                          f"{z_unten(Ys) - Zs:+.2f} mm über die Kante (+ = ragt hinaus)")
        soll = l if art == "kupfer" else 0.3
        ok(dmin >= soll - 0.01, f"      {ref}: Kupfer–Kante ≥ {soll} mm ({dmin:.2f})")
    if PLATINE == "R":
        u1 = fps["U1"]
        ok(abs(u1.GetOrientationDegrees() - BT_DREH) < 0.1,
           f"BT1058: Mitte (Y {BT_X:+.2f}, Z {BT_Z:+.2f}) auf dem Strahl {BT_PHI:.0f}°, Längsachse {BT_PSI:.1f}° "
           f"(KiCad {BT_DREH:.1f}°), Antenne nach außen")
        spalt_m = rand_abstand_cad(*bt_lokal(0, -K.BT_L / 2))
        spalt_e = [rand_abstand_cad(*bt_lokal(x, -K.BT_L / 2)) for x in (-K.BT_B / 2, K.BT_B / 2)]
        ok(0 <= spalt_m <= 0.5 and min(spalt_e) >= 0,
           f"      Antennenende {spalt_m:.2f} mm vor der Außenkante (DB ≤ 0,5), Ecken {spalt_e[0]:.2f}/{spalt_e[1]:.2f} mm "
           "(Kompromiss: Ring ohne Ecke – Längsseite nicht an einer zweiten Kante)")
        innen = min(rand_abstand_loch(q) for q in _pads_welt(u1))
        ok(innen >= 0.3, f"      Modul-Pads {innen:.2f} mm vor dem Innenloch (Kupfer–Kante ≥ 0,3)")
        am = bt_lokal(0, -K.BT_L / 2 + K.BT_ANTENNE / 2)
        d_mag = math.hypot(*am)
        ok(d_mag > TREIBER_RING_R + 15, f"      Antenne weg vom Treibermagneten: Antennenmitte {d_mag:.1f} mm von der "
           f"Muschelmitte (Ring r {TREIBER_RING_R})")
        d_h = min(math.hypot(am[0] - Y, am[1] - Z) for Y, Z in BOHRUNGEN.values())
        ok(d_h >= 15, f"      Antenne weg von Metall: nächste Schraube M2 {d_h:.1f} mm von der Antennenmitte")
        # Kupfer im Antennen-Sperrbereich (alle Lagen, außer den Modulpads selbst)
        sperre = antennen_sperre_cad()
        sp = pcbnew.SHAPE_POLY_SET()
        sp.NewOutline()
        for q in sperre:
            v = _V(*q)
            sp.Append(v.x, v.y)
        kupfer = []
        for t_ in board.GetTracks():
            if t_.GetClass() == "PCB_VIA":
                if sp.Collide(t_.GetPosition(), t_.GetWidth() // 2):
                    kupfer.append(f"Via {t_.GetNetname()}")
            else:
                a, b = t_.GetStart(), t_.GetEnd()
                for i in range(11):
                    q = pcbnew.VECTOR2I(int(a.x + (b.x - a.x) * i / 10), int(a.y + (b.y - a.y) * i / 10))
                    if sp.Collide(q, t_.GetWidth() // 2):
                        kupfer.append(f"Bahn {t_.GetNetname()}")
                        break
        for fp in board.GetFootprints():
            if fp.GetReference() == "U1":
                continue
            for p_ in fp.Pads():
                if sp.Collide(p_.GetPosition(), max(p_.GetSize(pcbnew.F_Cu).x, p_.GetSize(pcbnew.F_Cu).y) // 2):
                    kupfer.append(f"{fp.GetReference()}.{p_.GetNumber()}")
        for z in board.Zones():
            if z.GetIsRuleArea():
                continue
            for ly in _alle_cu():
                if z.IsOnLayer(ly):
                    f_ = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(ly))
                    f_.BooleanIntersection(sp)
                    if f_.OutlineCount() and f_.Area() > 1e12 * 0.01:     # > 0,01 mm² (nm²)
                        kupfer.append(f"Fläche {z.GetZoneName()}")
        ok(not kupfer, "      Antennen-Sperrbereich (Modulbreite + 2 × 5 mm, Antennenlinie bis über die Kante) "
           "kupferfrei auf allen Lagen: " + (", ".join(sorted(set(kupfer))[:8]) or "frei"))
        rf = [t for t in board.GetTracks() if t.GetNetname() == "RF_EXT"]
        ok(bool(rf), f"HF-Leitung U1.51 -> J8: {len(rf)} Segmente, {HF_BREITE} mm / Spalt {HF_SPALT} mm = {HF_Z0:.1f} Ω "
           f"über GND ({'B.Cu' if LAGEN == 2 else 'In1.Cu'}), ε_eff {HF_EEFF:.2f}, Länge "
           f"{sum(t.GetLength() for t in rf) / 1e6:.1f} mm")
    # Bohrungen
    for ref, (Y, Zb) in BOHRUNGEN.items():
        d_a = rand_abstand_aussen(kicad(Y, Zb))
        d_l = rand_abstand_loch(kicad(Y, Zb))
        ok(d_a >= BOHRUNG_RAND_MIN and d_l >= BOHRUNG_FREI / 2,
           f"Bohrung {ref} M2 bei (Y {Y:+.1f}, Z {Zb:+.1f}): {d_a:.1f} mm von der Außenkontur (≥ {BOHRUNG_RAND_MIN}), "
           f"{d_l:.1f} mm vom Innenloch, kupferfrei Ø {BOHRUNG_FREI}")
    # Stecker: Öffnung, Gasse frei vom Innenloch/der Kante
    for ref, d in OEFFNUNG.items():
        if ref not in fps or ref in KANTE:
            continue
        g = gasse_cad(fps[ref], ref)
        dl = min(rand_abstand_loch(kicad(*q)) for q in g)
        da = min(rand_abstand_aussen(kicad(*q)) for q in g)
        Yc, Zc = cad(fps[ref].GetPosition().x / 1e6, fps[ref].GetPosition().y / 1e6)
        ok(dl >= 0.4 and da >= 0.3,   # ≥ 0,4 mm Luft (Gegenstecker-Länge ANNAHME)
           f"Stecker {ref} bei (Y {Yc:+.1f}, Z {Zc:+.1f}), Öffnung nach ({d[0]:+d}, {d[1]:+d}): "
           f"Gegenstecker-Gasse {GASSE} mm endet {dl:.2f} mm vor dem Innenloch, {da:.2f} mm vor der Außenkante")
    # Bauhöhe
    hoch = sorted(((bauteil_hoehe(fp), r) for r, fp in fps.items() if not fp.IsFlipped()), reverse=True)[:4]
    ok(hoch[0][0] <= BAUHOEHE_MAX, f"Bauhöhe über der Oberseite: max. {hoch[0][0]:.2f} mm ({hoch[0][1]}) ≤ "
       f"{BAUHOEHE_MAX} mm; weitere: " + ", ".join(f"{r} {h:.2f}" for h, r in hoch[1:]))
    # Einseitige Bestückung (Economic PCBA): kein bestücktes Teil auf der Unterseite
    unten = [r for r, fp in fps.items() if fp.IsFlipped() and not fp.IsExcludedFromPosFiles()]
    oben = [r for r, fp in fps.items() if not fp.IsFlipped() and not fp.IsExcludedFromPosFiles()]
    ok(not unten, f"Einseitig bestückt: {len(oben)} Bestückungspositionen oben, unten {len(unten)} "
       f"({', '.join(unten) or 'keine'}); unten nur Testpads/Lötbrücken (Kupfer)")
    Path(aus).write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("\n".join(zeilen))
    if fehler:
        print(f"EINBAU-PRÜFUNG: {len(fehler)} Fehler")
        sys.exit(1)
    print("Einbau-Prüfung OK.")


def _flaeche(pts):
    return abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                   for i in range(len(pts)))) / 2


def _ellipse_luft(Y, Zp, a=51.9, b=60.4):
    # Näherung: Abstand des Punkts zur Innenoval-Ellipse (radial skaliert)
    best = 99
    for k in range(720):
        t = 2 * math.pi * k / 720
        best = min(best, math.hypot(a * math.cos(t) - Y, b * math.sin(t) - Zp))
    return best


def _rect_rect_abst(r, poly):
    x0, y0, x1, y1 = r
    px0, px1 = min(p[0] for p in poly), max(p[0] for p in poly)
    py0, py1 = min(p[1] for p in poly), max(p[1] for p in poly)
    dx = max(px0 - x1, x0 - px1, 0)
    dy = max(py0 - y1, y0 - py1, 0)
    return [math.hypot(dx, dy)]


# =============================================================================
#  SIEBDRUCK-WÄCHTER
# =============================================================================
VERBOTEN = [r"\bKI\b", r"\bAI\b", r"claude", r"anthropic", r"openai", r"gpt", r"opencode", r"generiert", r"generated",
            r"gamecard", r"/home/", r"@"]


def pruefe_siebdruck(aus, pfad=None):
    import pcbnew
    board = pcbnew.LoadBoard(str(pfad or PCB))
    texte = []
    for d in board.GetDrawings():
        if d.GetClass() == "PCB_TEXT":
            texte.append((d.GetText(), d.GetLayer(), d.GetPosition()))
    for fp in board.GetFootprints():
        for f_ in fp.GetFields():
            if f_.IsVisible():
                texte.append((f_.GetShownText(False), f_.GetLayer(), f_.GetPosition()))
        for g in fp.GraphicalItems():
            if g.GetClass() == "PCB_TEXT":
                texte.append((g.GetText(), g.GetLayer(), g.GetPosition()))
    seide = [t for t in texte if t[1] in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
    zeilen, fehler = [], []

    def ok(bed, text):
        zeilen.append(("OK    " if bed else "FEHLER") + " " + text)
        if not bed:
            fehler.append(text)
    # 1. jedes Testpad beschriftet (Text = Wert/Kurzname, Unterseite, ≤ 3 mm)
    for fp in board.GetFootprints():
        r = fp.GetReference()
        if not re.fullmatch(r"TP\d+", r):
            continue
        p = fp.GetPosition()
        nah = [t for t in seide if t[0] == fp.GetValue() and t[1] == pcbnew.B_SilkS and
               math.hypot(t[2].x - p.x, t[2].y - p.y) / 1e6 < 3.5]
        ok(bool(nah), f"Testpad {r} ({fp.GetPadCount() and fp.Pads()[0].GetNetname()}) beschriftet „{fp.GetValue()}“")
    # 2. Polungs-/Pin-1-Marken (Siebdruck) an allen gepolten Teilen
    for fp in board.GetFootprints():
        r = fp.GetReference()
        name = fp.GetFPID().GetLibItemName().wx_str() if hasattr(fp.GetFPID().GetLibItemName(), "wx_str") else \
            str(fp.GetFPID().GetLibItemName())
        if not re.match(r"(U|D|Q|J)\d", r):
            continue
        lage = pcbnew.B_SilkS if fp.IsFlipped() else pcbnew.F_SilkS
        marken = [g for g in fp.GraphicalItems() if g.GetLayer() == lage and g.GetClass() != "PCB_TEXT" and
                  g.IsSolidFill()]
        ok(bool(marken), f"Polungsmarke {r} ({name})")
    # 3. Akku-Polung, Tastenfunktion, Platinenname + Datum
    alle = [t[0] for t in seide]
    if pfad:      # Nutzen: beide Platinen
        pflicht = sorted(set(PFLICHT_TEXTE["L"]) | set(PFLICHT_TEXTE["R"])) + [NAMEN["L"], NAMEN["R"]]
    else:
        pflicht = PFLICHT_TEXTE[PLATINE] + [PLATINEN_NAME]
    for soll in pflicht:
        ok(soll in alle, f"Siebdruck enthält „{soll}“")
    ok(any(K.DATUM_DE in t for t in alle), f"Datum {K.DATUM_DE} im Siebdruck")
    # 4. keine KI-Verweise, keine persönlichen Angaben (alle Texte, alle Lagen inkl. Fab/Kupfer)
    for t, ly, _ in texte:
        for m in VERBOTEN:
            if re.search(m, t, re.I):
                ok(False, f"verbotener Text „{t}“ (Muster {m}) auf {board.GetLayerName(ly)}")
    ok(True, f"{len(texte)} Texte auf KI-Verweise/persönliche Angaben geprüft ({len(seide)} im Siebdruck)")
    Path(aus).write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"Siebdruck-Wächter: {len(zeilen) - len(fehler)} OK, {len(fehler)} Fehler")
    for f_ in fehler:
        print("  FEHLER", f_)
    if fehler:
        sys.exit(1)


# =============================================================================
#  JLC-Dateien (Einzelplatine L bzw. R, eigene Bestellung je Platine – Entwurf 5)
# =============================================================================
def jlc_teile():
    p = HIER / "jlc_teile.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"teile": {}, "stand": "?"}


def _sortkey(r):
    m = re.match(r"([A-Z]+?)(\d+)(.*)", r)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (r, 0, "")


def jlc_dateien(pos_csv, ziel):
    """BOM/CPL im JLC-Format für die Einzelplatine KH_PLATINE (Koordinaten = KiCad-Positionsdatei, Ursprung Platinen-
    Hilfsursprung = absolute KiCad-Koordinaten; JLC verschiebt auf die Platine). R zusätzlich handloeten.csv."""
    import csv
    T = {t.ref: t for t in K.bauteile(PLATINE) if not t.ref.startswith("#")}
    jt = jlc_teile()
    zeilen = list(csv.DictReader(open(pos_csv, encoding="utf-8")))
    ziel = Path(ziel)
    jlc, hand = [], []
    for z in zeilen:
        t = T.get(z["Ref"])
        if t is None:
            continue
        if t.jlc in (K.JLC_HAND, K.JLC_OPTION):
            hand.append((z["Ref"], t))
        elif t.jlc == K.JLC_JA:
            jlc.append((z, t))
    for t in T.values():          # DNP-Optionen/Handlötteile stehen nicht in der Positionsdatei
        if t.jlc in (K.JLC_HAND, K.JLC_OPTION) and t.ref not in [r for r, _ in hand]:
            hand.append((t.ref, t))
    # eine BOM-Zeile je LCSC-Nummer (JLC rechnet die Rüstgebühr je Teilenummer; gleiche Taster/Stecker mit
    # verschiedenen Schaltplan-Werten wie „Play“/„Leiser“ gehören in EINE Zeile)
    gruppen, werte = {}, {}
    for z, t in jlc:
        k = (t.fp, t.lcsc, t.mpn, t.hersteller)
        gruppen.setdefault(k, []).append(z["Ref"])
        werte.setdefault(k, [])
        if t.wert not in werte[k]:
            werte[k].append(t.wert)
    gruppen = {("/".join(werte[k]),) + k: v for k, v in gruppen.items()}
    kosten = {"Basic": 0, "Extended": 0}
    extended = []
    teilepreis = 0.0
    with open(ziel / f"jlcpcb_bom_{PLATINE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Manufacturer", "Quantity", "Notes"])
        for (wert, fp, lcsc, mpn, herst), refs in sorted(gruppen.items(), key=lambda kv: _sortkey(sorted(kv[1], key=_sortkey)[0])):
            refs = sorted(refs, key=_sortkey)
            info = jt["teile"].get(lcsc) or {}
            typ = info.get("typ", "Basic" if lcsc == "C4216" else "?")    # C4216: JLC-Suche 29.10.2026 „base“
            kosten[typ] = kosten.get(typ, 0) + 1
            if typ == "Extended":
                extended.append(lcsc)
            preis = info["preis_usd"][0][1] if info.get("preis_usd") else (0.0021 if lcsc == "C4216" else 0.0)
            teilepreis += preis * len(refs)
            unten = [r for r in refs if next(z for z, _ in jlc if z["Ref"] == r)["Side"].lower().startswith("b")]
            notiz = typ
            if refs[0].startswith(("U", "D", "Q", "J")):
                notiz += "; Pin 1/Drehung in der JLC-Vorschau prüfen (pin1_liste)"
            if unten:
                notiz += "; Unterseite"
            if typ != "?" and info.get("lager") is not None and info["lager"] < 200:
                notiz += f"; LAGER KNAPP ({info['lager']})"
            w.writerow([wert, ",".join(refs), fp.split(":")[1], lcsc, mpn, herst, len(refs), notiz])
    with open(ziel / f"jlcpcb_cpl_{PLATINE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for z, t in sorted(jlc, key=lambda zt: _sortkey(zt[0]["Ref"])):
            lage = "Top" if z["Side"].lower().startswith("top") else "Bottom"
            dreh = (float(z["Rot"]) + K.JLC_DREHUNG.get(t.lcsc, (0,))[0] if t.lcsc in K.JLC_DREHUNG else float(z["Rot"])) % 360
            w.writerow([z["Ref"], f"{float(z['PosX']):.4f}mm", f"{float(z['PosY']):.4f}mm", lage, f"{dreh:.2f}"])
    if hand:
        with open(ziel / "handloeten.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["Designator", "Teil", "Hersteller", "Bezug", "Pflicht/Option", "Bemerkung"])
            for r, t in sorted(hand, key=lambda x: _sortkey(x[0])):
                if t.jlc == K.JLC_OPTION:
                    w.writerow([r, t.mpn, t.hersteller, f"LCSC {t.lcsc} (≈ 0,12 USD) – einzeln bestellen", "Option (DNP)",
                                t.bem + "; Modul vorher auf externe Antenne umbauen lassen bzw. Feasycom-Sondermodul"])
                else:
                    w.writerow([r, t.mpn, t.hersteller, "feasystore.com (kein LCSC-Teil)", "Pflicht", t.bem])
    print(f"JLC-Dateien Platine {PLATINE}: {len(jlc)} SMD-Positionen, alle Oberseite: "
          f"{sum(1 for z, _ in jlc if z['Side'].lower().startswith('b'))} unten; {len(gruppen)} Sorten "
          f"(Basic {kosten.get('Basic', 0)}, Extended {kosten.get('Extended', 0)}); Teilekosten ≈ {teilepreis:.2f} USD "
          f"je Platine (Stückpreis JLC {jt.get('stand')}); Handlötung/Option: {', '.join(r for r, _ in hand) or 'keine'}")
    (ziel / f"kosten_teile_{PLATINE}.json").write_text(json.dumps(
        {"platine": PLATINE, "sorten": len(gruppen), "basic": kosten.get("Basic", 0),
         "extended": kosten.get("Extended", 0), "extended_lcsc": sorted(extended),
         "positionen": len(jlc), "teile_usd_je_platine": round(teilepreis, 2), "stand_preise": jt.get("stand")},
        indent=1) + "\n")


# =============================================================================
#  MECHANIK-SCHNITTSTELLE für das CAD (beide Muscheln, CAD-Weltkoordinaten)
# =============================================================================
def _welt(platine, x, y, z):
    """KiCad-Punkt (x, y in mm; z = Höhe über der Platinen-Unterseite) -> CAD-Welt (X, Y, Z) der jeweiligen Muschel
    über dieselbe Einbaumatrix wie das STEP (STEP: x = KiCad x, y = −KiCad y, z = Höhe)."""
    m = EINBAU_MATRIX[platine]
    v = (x, -y, z)
    return tuple(round(m[4 * i] * v[0] + m[4 * i + 1] * v[1] + m[4 * i + 2] * v[2] + m[4 * i + 3], 3) for i in range(3))


def mechanik(aus):
    import pcbnew
    daten = {
        "stand": K.DATUM_DE, "entwurf": "Entwurf 6 (Ringplatinen, 2 Lagen, USB-C rechts mit USB-Audio)",
        "einheit": "mm, CAD-Weltsystem: rechte Muschel +X (Kappe), linke Muschel Spiegelbild X -> -X; Y vorne +, Z oben +",
        "einbau_matrix_step": {
            "R": EINBAU_MATRIX["R"], "L": EINBAU_MATRIX["L"],
            "hinweis": "Zeilenweise 3x4 (Welt-X/Y/Z = Matrix * STEP-Punkt + Spalte 4); unverändert gegenüber Entwurf 4"},
        "platine": {
            "aussen_ellipse_halbachsen_YZ": [ELL_A, ELL_B], "innenloch_r": LOCH_R, "mitte_YZ": [0.0, 0.0],
            "dicke": DICKE, "unterseite_X": {"R": PCB_X, "L": -PCB_X}, "oberseite_X": {"R": PCB_X + DICKE, "L": -PCB_X - DICKE},
            "steckrand_unterseite_frei_band": STECKRAND_BAND, "bauhoehe_max_erlaubt": BAUHOEHE_MAX},
    }
    for pl in ("L", "R"):
        board = pcbnew.LoadBoard(str(PCB_JE[pl]))
        fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
        s_ = 1 if pl == "R" else -1

        def cad_pl(x, y):
            return (round(s_ * (x - OX), 3), round(OY - y, 3))

        def pos(fp):
            return fp.GetPosition().x / 1e6, fp.GetPosition().y / 1e6
        top = DICKE
        d = {"bohrungen_M2": {}, "stecker": {}, "max_bauhoehe_ueber_oberseite": 0.0}
        for r in ("H1", "H2", "H3"):
            x, y = pos(fps[r])
            d["bohrungen_M2"][r] = {"Y": cad_pl(x, y)[0], "Z": cad_pl(x, y)[1], "bohrung_d": 2.2,
                                    "kupferfrei_d": BOHRUNG_FREI, "X_unterseite": _welt(pl, x, y, 0)[0]}
        hoehen = {r: bauteil_hoehe(fp) for r, fp in fps.items() if not fp.IsFlipped()}
        hmax = max(hoehen.items(), key=lambda kv: kv[1])
        d["max_bauhoehe_ueber_oberseite"] = {"hoehe": hmax[1], "teil": hmax[0],
                                             "X_spitze": _welt(pl, *pos(fps[hmax[0]]), top + hmax[1])[0],
                                             "hinweis": "Gehäusehöhe laut EasyEDA-Bibliothek; eingesteckte Kabel/Stecker "
                                                        "nicht eingerechnet (JST PH/SH liegend: Gegenstecker gleich hoch)"}
        for r, dr in OEFFNUNG_JE[pl].items():
            if r not in fps or r in ("J1", "J9"):
                continue
            fp = fps[r]
            x, y = pos(fp)
            Y, Z = cad_pl(x, y)
            d["stecker"][r] = {"Y": Y, "Z": Z, "X_oberkante": _welt(pl, x, y, top + bauteil_hoehe(fp))[0],
                               "hoehe": bauteil_hoehe(fp), "oeffnung_richtung_YZ": list(dr),
                               "typ": _feld(fp, "MPN"),
                               "gegenstecker_tiefe_ANNAHME": GASSE,
                               "kabel": {"J7": "zur Kabeldurchführung Bügel (Rückwand Y −14, Z +48), Öffnung nach oben",
                                         "J6": "zur Kabeldurchführung Bügel (Rückwand Y −14, Z +48), Öffnung nach oben",
                                         "J2": "Akku, Kabel zur Mitte in die Kappe", "J3": "NTC, Kabel zur Mitte in die Kappe",
                                         "J4": "Treiber R, Kabel zur Mitte (Innenloch)",
                                         "J5": "Treiber L, Kabel zur Mitte (Innenloch)"}.get(r, "")}
        if pl == "R":
            d["tasten"] = {}
            for r in ("SW3", "SW1", "SW4", "SW5", "SW2"):
                fp = fps[r]
                (Ys, Zs), st = stoessel_spitze_pl(fp, s_)
                h = bauteil_hoehe(fp)
                d["tasten"][r] = {"funktion": TASTEN_TEXT[r], "Y_soll": KANTE_JE["R"][r][0], "stoessel_spitze_Y": Ys,
                                  "stoessel_spitze_Z": Zs,
                                  "X_mitte_ANNAHME": _welt(pl, *pos(fp), top + h / 2)[0],
                                  "ueberstand_ueber_platinenkante": round(z_unten(Ys) - Zs, 3),
                                  "betaetigung": [0, -1], "teil": "ALPS SKRTLAE010" if r != "SW2" else "Panasonic EVQP7J01P",
                                  "gehaeusehoehe": h}
            fp = fps["D2"]
            x, y = pos(fp)
            Y, Z = cad_pl(x, y)
            Yf, Zf = fp_lokal_cad_pl(Y, Z, fp.GetOrientationDegrees(), 0.0, -KANTE_JE["R"]["D2"][3], s_)
            d["led_D2"] = {"linse_Y": Yf, "linse_Z": Zf, "X_mitte": _welt(pl, x, y, top + 0.75)[0],
                           "abstrahlung": [0, -1], "platinenkante_Z": round(z_unten(Yf), 3), "teil": "MHS110CRGBCT seitlich"}
            u1 = fps["U1"]
            x, y = pos(u1)
            Y, Z = cad_pl(x, y)
            d["modul_U1"] = {"mitte_Y": Y, "mitte_Z": Z, "laengsachse_grad": BT_PSI, "laenge": K.BT_L, "breite": K.BT_B,
                             "hoehe": 2.2, "antennenende_kantenabstand": round(BT_SPALT, 3),
                             "hinweis": "Antenne zeigt nach außen; im Gehäuse vor/neben der Antenne kein Metall"}
        ur, rolle = ("J9", "Hauptbuchse: Laden + USB-Audio vom PC") if pl == "R" else ("J1", "Reserve: nur Laden")
        fp = fps[ur]
        x, y = pos(fp)
        Y, Z = cad_pl(x, y)
        Yf, Zf = fp_lokal_cad_pl(Y, Z, fp.GetOrientationDegrees(), 0.0, KANTE_JE[pl][ur][3], s_)
        d[f"usb_c_{ur}"] = {"mund_Y": Yf, "mund_Z": Zf, "X_mitte": _welt(pl, x, y, top + 1.63)[0], "rolle": rolle,
                            "mund_b_h": [8.94, 3.26], "ueberstand_ueber_platinenkante": round(z_unten(Yf) - Zf, 3),
                            "richtung": [0, -1], "hinweis": "X_mitte ANNAHME: halbe Gehäusehöhe 3,26 mm"}
        daten["R" if pl == "R" else "L"] = d
    Path(aus).write_text(json.dumps(daten, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Mechanik-Schnittstelle -> {Path(aus).name}")


def fp_lokal_cad_pl(Yc, Zc, dreh, x, y, s_):
    t = math.radians(dreh)
    xs = x * math.cos(t) + y * math.sin(t)
    ys = -x * math.sin(t) + y * math.cos(t)
    return (round(Yc + s_ * xs, 3), round(Zc - ys, 3))


def stoessel_spitze_pl(fp, s_):
    lcsc = _feld(fp, "LCSC")
    st = STOESSEL.get(lcsc, 2.0)
    Yc, Zc = s_ * (fp.GetPosition().x / 1e6 - OX), OY - fp.GetPosition().y / 1e6
    return fp_lokal_cad_pl(Yc, Zc, fp.GetOrientationDegrees(), 0.0, st, s_), st


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "regeln":
        regeln()
    elif cmd == "platine":
        platine(a[0])
    elif cmd == "freerouting":
        freerouting(a[0], a[1], a[2], a[3], int(a[4]) if len(a) > 4 else 8)
    elif cmd == "stufe2":
        stufe2(a[0], a[1])
    elif cmd == "fertigstellen":
        fertigstellen(a[0])
    elif cmd == "drc-fehler":
        drc_fehler(a[0])
    elif cmd == "bericht-drc":
        bericht_drc(a[0], a[1])
    elif cmd == "pruefe-einbau":
        pruefe_einbau(a[0])
    elif cmd == "pruefe-siebdruck":
        pruefe_siebdruck(a[0], a[1] if len(a) > 1 else None)
    elif cmd == "jlc-dateien":
        jlc_dateien(a[0], a[1])
    elif cmd == "aufraeumen":               # nachträglich: Bahnstummel weg, L-Hinweistext kürzen (ohne Neurouting)
        import pcbnew
        b = pcbnew.LoadBoard(str(PCB))
        n_ = 0
        for d in b.GetDrawings():          # zuerst Texte (nach Remove() stürzt die Python-Anbindung beim Iterieren ab)
            if d.GetClass() == "PCB_TEXT" and d.GetText() == "LB7 offen (nur ohne NTC schließen)":
                d.SetText("LB7: nur ohne NTC schließen")
                n_ += 1
        zonen = list(b.Zones())
        n_ += lose_enden(b)
        pcbnew.ZONE_FILLER(b).Fill(zonen)
        pcbnew.SaveBoard(str(PCB), b)
        print(f"Aufgeräumt ({PLATINE}): {n_} Änderungen")
    elif cmd == "jlc-platzhalter":          # nachträglich in eine fertige Platine (ohne Neurouting)
        import pcbnew
        b = pcbnew.LoadBoard(str(PCB))
        jlc_platzhalter(b)
        pcbnew.SaveBoard(str(PCB), b)
    elif cmd == "mechanik":
        mechanik(a[0])
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
