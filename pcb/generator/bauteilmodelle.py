# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Eigene 3D-Modelle (STEP, farbig) der Sonderbauteile – ersetzen die frueheren Quader in ../kopfhoerer.3dshapes/.
EIGENE Nachbauten nach Datenblatt-Massen und den Pads/Umrissen aus fremd_footprints.json bzw. dem Footprint
(keine Herstellermodelle). Aufruf (ohne GUI):

    freecadcmd bauteilmodelle.py            # schreibt nach ../kopfhoerer.3dshapes/
    KH_MODELL_DIR=/pfad freecadcmd bauteilmodelle.py     # anderes Zielverzeichnis

Wird auch von kopfhoerer_layout.py (modelle_erzeugen) aufgerufen, wenn eine dieser Dateien fehlt.

Rahmen: wie der alte Quader – Ursprung in der Mitte der Grundflaeche (x, y), z = 0 auf der Platine, +z nach oben;
y ist das KiCad-Modell-y (Platine oben = +y, also Footprint-y mit umgekehrtem Vorzeichen). Die "Front"
(Steckoeffnung, Stoessel, Linse) liegt dort, wo der Footprint seine Oeffnung hat (Footprint +y = Modell -y);
die LED strahlt nach Modell +y (Footprint -y, siehe Drehung 180 in kopfhoerer_layout.py).
HARTE REGEL: jedes Modell bleibt in der Huelle des alten Quaders (HUELLE, Toleranz 0,01 mm) – dann bleiben alle
Einbau-/Kollisionspruefungen gueltig. Das Skript prueft das und bricht sonst ab.
Jedes Modell ist EIN verschmolzener Volumenkoerper (wie der Quader: ein Koerper je Bauteil, damit die Koerperzahl/-reihenfolge
beim Platinen-Import im CAD gleich bleibt). Farben: FreeCAD ohne GUI schreibt keine Farben in STEP; sie werden hier
nachtraeglich als STYLED_ITEM (COLOUR_RGB) je Flaeche in die STEP-Datei eingefuegt (kicad-cli/OCC lesen sie).
Nicht neu gebaut (werden nicht verwendet, im Layout greift das KiCad-Standardmodell): JLC_JST_SH_SM04B/SM12B.
"""
import os
import re
import FreeCAD
import Part
import Import
from FreeCAD import Vector as V

HIER = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
ZIEL = os.environ.get("KH_MODELL_DIR") or os.path.join(HIER, "..", "kopfhoerer.3dshapes")
FOOTPRINT_DIR = os.path.join(HIER, "..", "kopfhoerer.pretty")

# Huelle = alter Quader: (Breite x, Tiefe y, Hoehe z), mittig um (0, 0), z 0..h – identisch zu quader_daten() im Layout
HUELLE = {
    "Feasycom_FSC-BT1058": (13.0, 26.9, 2.2),
    "JLC_USB-C_HRO_TYPE-C-31-M-12": (8.94, 7.35, 3.3),
    "JLC_JST_PH_S2B-PH-SM4-TB": (7.9, 8.6, 4.0),
    "JLC_SW_Alps_SKRTLAE010": (4.6, 2.61, 3.3),
    "SW_Panasonic_EVQP7J01P": (4.7, 3.55, 1.35),
    "JLC_LED_RGB_MHS110CRGBCT_seitlich": (3.02, 1.51, 1.5),
}

SILBER = (0.78, 0.80, 0.82)
GOLD = (0.85, 0.68, 0.22)
SCHWARZ = (0.08, 0.08, 0.09)
GRAU = (0.25, 0.25, 0.27)
WEISS = (0.93, 0.92, 0.88)
GRUEN = (0.05, 0.38, 0.17)


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def zyl_y(r, y0, y1, x, z):
    """Zylinder, Achse = y."""
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def stadion_y(w, h, y0, y1, zc):
    """Stadion-Querschnitt (Breite w, Hoehe h, Halbkreise oben/unten an den Seiten) entlang y extrudiert."""
    r = h / 2
    s = box(-(w / 2 - r), w / 2 - r, y0, y1, zc - r, zc + r)
    for sx in (-1, 1):
        s = s.fuse(zyl_y(r, y0, y1, sx * (w / 2 - r), zc))
    return s.removeSplitter()


def fusion(liste):
    s = liste[0]
    for t in liste[1:]:
        s = s.fuse(t)
    return s.removeSplitter()


def abrunden(s, r, kanten_filter):
    k = [e for e in s.Edges if kanten_filter(e)]
    return s.makeFillet(r, k)


# -----------------------------------------------------------------------------------------------------------
def usb_c():
    """HRO TYPE-C-31-M-12: USB-C-Buchse liegend, 8,94 x 7,35 x 3,3 mm (Hersteller 3,26). Blechhuelse (Stadion), vorn offen (Modell -y),
    hinten geschlossen; schwarzer Isolierkoerper hinten mit Zunge + 2 x 12 Kontaktstreifen; Rastfenster oben/unten;
    Haltelaschen an den Seiten (SMD-Laschen an den Footprint-Positionen (+-4,325 | y 3,12 und -1,06))."""
    B, T, H = 8.94, 7.35, 3.3         # Herstellerhoehe 3,26 mm; hier 3,3 = volle Quader-Huelle (Platinen-Bounding-Box bleibt unveraendert)
    z0 = 0.0
    zc = z0 + H / 2
    y0, y1 = -T / 2, T / 2
    wand = 0.2
    aussen = stadion_y(B, H, y0, y1, zc)
    innen = stadion_y(B - 2 * wand, H - 2 * wand, y0 - 0.1, y1 - wand, zc)
    blech = aussen.cut(innen)
    for sx in (-1, 1):                                         # Rastfenster (je 2) in Ober- und Unterseite
        for zz in (z0 - 0.1, z0 + H - wand - 0.1):
            blech = blech.cut(box(sx * 2.6 - 0.5, sx * 2.6 + 0.5, -0.1, 0.5, zz, zz + wand + 0.2))
    laschen = []
    for sx in (-1, 1):                                         # Haltelaschen: flache Fuesse + Steg an der Huellenseite
        for yl in (-1.06, 3.12):
            laschen.append(box(sx * 3.95 if sx > 0 else -4.47, sx * 4.47 if sx > 0 else -3.95, yl - 0.5, yl + 0.5, 0.0, 0.3))
            laschen.append(box(min(sx * 4.2, sx * 4.47), max(sx * 4.2, sx * 4.47), yl - 0.5, yl + 0.5, 0.0, 1.4))
    blech = fusion([blech] + laschen)
    # Isolierkoerper hinten + Zunge
    iso = stadion_y(B - 2 * wand, H - 2 * wand, 1.4, y1 - wand, zc)
    zunge = box(-3.3, 3.3, -2.7, 1.5, zc - 0.35, zc + 0.35)
    iso = fusion([iso, zunge])
    gold = []
    xs = [-3.2, -2.4, -1.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 1.75, 2.4, 3.2]
    for x in xs:
        w = 0.6 if abs(x) > 2.0 else 0.25
        for sz in (1, -1):
            za = zc + sz * 0.35
            gold.append(box(x - w / 2, x + w / 2, -2.55, 1.4, min(za - sz * 0.02, za + sz * 0.03), max(za - sz * 0.02, za + sz * 0.03)))
    return [("Huelse", blech, SILBER), ("Isolator", iso, SCHWARZ), ("Kontakte", fusion(gold), GOLD)]


def jst_ph():
    """JST S2B-PH-SM4-TB: PH 2-polig (Raster 2,0), liegend, seitliche Steckrichtung. Natur-Gehaeuse 6,4 x 8,6 x 3,8 mit
    Stecköffnung vorn (Modell -y), 2 Kontaktstifte 0,64 mm im Hohlraum, Loetfahnen hinten (Pad y +2,925),
    zwei Befestigungswinkel (Pads x +-3,35, y -2,925)."""
    hw, hy, zb = 3.15, 4.3, 0.2
    gh = box(-hw, hw, -hy, hy, zb, 4.0)
    hoehle = box(-2.45, 2.45, -hy - 0.1, 1.5, 0.9 + 0.2, 3.4 + 0.2)
    gh = gh.cut(hoehle)
    gh = gh.cut(box(-0.6, 0.6, -hy - 0.1, -hy + 1.2, 3.4 + 0.2 - 0.01, 3.9))   # Kodiernase/Polarisierung als Nut oben
    stifte, fahnen = [], []
    for x in (-1.0, 1.0):
        stifte.append(box(x - 0.32, x + 0.32, -2.2, 2.2, 2.35 - 0.32, 2.35 + 0.32))
        fahnen.append(box(x - 0.35, x + 0.35, 1.3, 3.7, 0.0, 0.2))
        fahnen.append(box(x - 0.2, x + 0.2, 3.3, 3.7, 0.0, 2.35 + 0.32))      # Steg hinten hoch zum Stift
    winkel = []
    for sx in (-1, 1):
        xa, xb = (hw, 3.95) if sx > 0 else (-3.95, -hw)
        winkel.append(box(xa, xb, -3.9, -1.9, 0.0, 0.2))
        wa, wb = (hw, hw + 0.2) if sx > 0 else (-hw - 0.2, -hw)
        winkel.append(box(wa, wb, -3.9, -1.9, 0.0, 3.0))
    return [("Gehaeuse", gh, WEISS), ("Stifte", fusion(stifte + fahnen), GOLD), ("Fahnen", fusion(winkel), SILBER)]


def alps_skrtlae010():
    """ALPS ALPINE SKRTLAE010: Seitentaster (ULTRA-klein) 4,6 x 2,61 x 3,3 (Huelle ohne Stoessel!). Schwarzer Koerper,
    Edelstahl-Deckel, Betaetiger (Stoessel) vorn (Modell -y) – er reicht nur bis zur Quader-Huelle; die tatsaechliche
    Stoesselspitze ragt laut Hersteller noch ca. 0,8 mm weiter (siehe STOESSEL im Layout, bewusst nicht modelliert)."""
    B, T, H = 4.6, 2.61, 3.3
    yv, yh = -T / 2, T / 2
    koerper = box(-B / 2, B / 2, yv + 0.45, yh, 0.12, H - 0.1)      # Gehaeuse steht 0,12 mm ueber der Platine, darunter die Loetfuesse
    for sx in (-1, 1):                                             # Gehaeusewangen vorn, Mitte zurueckgesetzt
        koerper = koerper.fuse(box(sx * 1.45 if sx > 0 else -2.3, sx * 2.3 if sx > 0 else -1.45, yv, yv + 0.45, 0.12, H - 0.1))
    koerper = koerper.removeSplitter()
    deckel = box(-B / 2 + 0.05, B / 2 - 0.05, yv + 0.05, yh - 0.05, H - 0.1, H)
    stoessel = box(-0.8, 0.8, yv, yv + 0.5, 1.05, 2.35)
    fuesse = []
    for x, y in ((-1.225, -0.9751), (0.0147, -0.9751), (1.225, -0.9751), (-1.85, 0.9749), (1.85, 0.9749)):
        yb = -0.095 - y                                            # Footprint-y -> Modell-y (Box-Mitte my = -0.095)
        fuesse.append(box(x - 0.3, x + 0.3, max(yb - 0.4, yv), min(yb + 0.4, yh), 0.0, 0.12))
    return [("Koerper", koerper, SCHWARZ), ("Deckel", deckel, SILBER), ("Stoessel", stoessel, GRAU), ("Anschluesse", fusion(fuesse), SILBER)]


def panasonic_evqp7j01p():
    """Panasonic EVQP7J01P: Seitentaster 3,5 x 3,55 x 1,35 (Huelle 4,7 breit inkl. Loetfahnen). Schwarzer Koerper, Edelstahl-
    Deckel, Betaetiger vorn (Modell -y) bis zur Huellenkante, vier Loetfahnen (Pads x +-1,7, y +-0,75)."""
    B, T, H = 4.7, 3.55, 1.35
    yv, yh = -T / 2, T / 2
    koerper = box(-1.75, 1.75, yv + 0.5, yh, 0.14, H - 0.1)
    deckel = box(-1.7, 1.7, yv + 0.55, yh - 0.05, H - 0.1, H)
    stoessel = box(-0.9, 0.9, yv, yv + 0.55, 0.35, 1.0)
    # Fuehrung/Frontplatte um den Stoessel
    front = [box(-1.75, -0.9, yv + 0.3, yv + 0.5, 0.14, H - 0.1), box(0.9, 1.75, yv + 0.3, yv + 0.5, 0.14, H - 0.1)]
    fahnen = []
    for sx in (-1, 1):
        for y in (-0.75, 0.7499):
            yb = 0.0 - y
            xa, xb = (1.2, 2.35) if sx > 0 else (-2.35, -1.2)
            fahnen.append(box(xa, xb, yb - 0.3, yb + 0.3, 0.0, 0.14))
    return [("Koerper", fusion([koerper] + front), SCHWARZ), ("Deckel", deckel, SILBER), ("Stoessel", stoessel, WEISS), ("Fahnen", fusion(fahnen), SILBER)]


def led_mhs110():
    """MEIHUA MHS110CRGBCT: RGB-LED seitlich abstrahlend, 3,02 x 1,51 x 1,5. Weisses Gehaeuse, Linse in einer Aussparung der
    Vorderseite (Modell +y), 4 Loetanschluesse an der Unterseite (Pads aus dem Footprint)."""
    B, T, H = 3.02, 1.51, 1.5
    yv, yh = -T / 2, T / 2
    g = box(-B / 2, B / 2, yv, yh, 0.1, H)
    g = g.cut(box(-1.1, 1.1, yh - 0.35, yh + 0.1, 0.2, H - 0.2))        # Aussparung (innen dunkel)
    linse = box(-1.05, 1.05, yh - 0.35, yh - 0.03, 0.2, H - 0.2)      # 0,03 mm zurueckgesetzt: eigene Flaeche
    teile = []
    my = -0.6211
    for x, y in ((-1.3, -0.1375), (-0.4, 0.1374), (0.3999, 0.1374), (1.2999, -0.1375)):
        yb = my - y
        teile.append(box(x - 0.2, x + 0.2, max(yb - 0.3, yv), min(yb + 0.3, yh), 0.0, 0.1))
    return [("Gehaeuse", g, WEISS), ("Linse", linse, (0.95, 0.93, 0.70)),
            ("Anschluesse", fusion(teile), SILBER)]


def fsc_bt1058():
    """Feasycom FSC-BT1058: Modul 13 x 26,9 x 2,2 (Datenblatt Kap. 8.1: Pads 1,6 x 0,6, Raster 1,0). Gruene Modulplatine 0,8 mm,
    Abschirmblech (zinn) ueber dem Funkteil, antennenseitig (Modell +y, 5,1 mm laut Abb. 8-1) frei mit mäanderfoermiger
    Leiterbahn-Antenne, Randkontakte (52 Pads) auf der Unterseite."""
    B, L, H = 13.0, 26.9, 2.2
    pcb = box(-B / 2, B / 2, -L / 2, L / 2, 0.05, 0.85)
    pads = []
    txt = open(os.path.join(FOOTPRINT_DIR, "Feasycom_FSC-BT1058.kicad_mod"), encoding="utf-8").read()
    for x, y, w, h in re.findall(r'\(pad "\d+" smd rect \(at ([-\d.]+) ([-\d.]+)\) \(size ([\d.]+) ([\d.]+)\)', txt):
        x, y, w, h = float(x), -float(y), float(w), float(h)
        x0, x1 = max(x - w / 2, -B / 2), min(x + w / 2, B / 2)
        y0, y1 = max(y - h / 2, -L / 2), min(y + h / 2, L / 2)
        pads.append(box(x0, x1, y0, y1, 0.0, 0.05))
    pads = fusion(pads)
    # Abschirmblech: Deckel + Rahmen (Hohlkoerper nicht noetig, daher Vollblock mit leicht gerundeter Oberkante)
    sh = box(-6.0, 6.0, -12.3, 8.2, 0.85, H)
    sh = abrunden(sh, 0.2, lambda e: e.BoundBox.ZMin > H - 1e-6 and e.BoundBox.ZMax > H - 1e-6)
    # Antenne: Maeander (Kupfer, vergoldet) im freien Bereich y 8,5 .. 13,45
    ant = [box(-5.2, -4.8, 8.4, 12.9, 0.85, 0.89)]
    xs = [-4.6, -3.2, -1.8, -0.4, 1.0, 2.4, 3.8]
    for i, x in enumerate(xs):
        ant.append(box(x - 0.2, x + 0.2, 9.8, 12.9, 0.85, 0.89))
    for i in range(len(xs) - 1):
        yy = 12.9 if i % 2 == 0 else 9.8
        ant.append(box(xs[i] - 0.2, xs[i + 1] + 0.2, yy - 0.2 if yy > 12 else yy, yy if yy > 12 else yy + 0.2, 0.85, 0.89))
    ant.append(box(-5.2, xs[0] + 0.2, 9.8, 10.2, 0.85, 0.89))
    return [("Platine", pcb, GRUEN), ("Pads", pads, GOLD), ("Abschirmblech", sh, SILBER), ("Antenne", fusion(ant), GOLD)]


MODELLE = {
    "JLC_USB-C_HRO_TYPE-C-31-M-12": usb_c,
    "JLC_JST_PH_S2B-PH-SM4-TB": jst_ph,
    "JLC_SW_Alps_SKRTLAE010": alps_skrtlae010,
    "SW_Panasonic_EVQP7J01P": panasonic_evqp7j01p,
    "JLC_LED_RGB_MHS110CRGBCT_seitlich": led_mhs110,
    "Feasycom_FSC-BT1058": fsc_bt1058,
}


# -----------------------------------------------------------------------------------------------------------
def flaechenfarben(ganz, teile):
    """Farbe je Flaeche des verschmolzenen Koerpers: der Teil (spaeter in der Liste = Vorrang), der einen Punkt knapp
    innerhalb der Flaeche enthaelt."""
    res = []
    for f in ganz.Faces:
        verts, tris = f.tessellate(0.2)
        i, j, k = tris[0]
        pt = (verts[i] + verts[j] + verts[k]) * (1.0 / 3.0)
        u, v = f.Surface.parameter(pt)
        pt = f.Surface.value(u, v)
        n = f.normalAt(u, v)
        farbe = None
        for d in (0.0005, 0.002):
            q = pt - n * d
            for _, s, c in reversed(teile):
                if s.isInside(q, 1e-6, False):
                    farbe = c
                    break
            if farbe:
                break
        if not farbe:
            farbe = min(teile, key=lambda t: t[1].distToShape(Part.Vertex(pt))[0])[2]
        res.append(farbe)
    return res


def farben_einfuegen(pfad, farben):
    """Fuegt in die STEP-Datei (ein Koerper) je ADVANCED_FACE ein STYLED_ITEM mit COLOUR_RGB ein (Reihenfolge = Flaechen
    des FreeCAD-Koerpers; wird beim Bau gegengeprueft)."""
    zeilen = open(pfad, encoding="utf-8").read().split("\n")
    nr = max(int(m.group(1)) for z in zeilen if (m := re.match(r"#(\d+)\s*=", z))) + 1
    fl = [re.match(r"(#\d+)", z).group(1) for z in zeilen if re.match(r"#\d+\s*=\s*ADVANCED_FACE\(", z)]
    assert len(fl) == len(farben), (len(fl), len(farben))
    ctx = next(re.search(r"(#\d+)", z).group(1) for z in zeilen if "GEOMETRIC_REPRESENTATION_CONTEXT" in z and re.match(r"#\d+\s*=\s*\(", z))
    neu, items, stil = [], [], {}
    for fid, c in zip(fl, farben):
        if c not in stil:
            a = nr
            neu += [f"#{a} = COLOUR_RGB('',{c[0]:.4f},{c[1]:.4f},{c[2]:.4f});", f"#{a+1} = FILL_AREA_STYLE_COLOUR('',#{a});",
                    f"#{a+2} = FILL_AREA_STYLE('',(#{a+1}));", f"#{a+3} = SURFACE_STYLE_FILL_AREA(#{a+2});",
                    f"#{a+4} = SURFACE_SIDE_STYLE('',(#{a+3}));", f"#{a+5} = SURFACE_STYLE_USAGE(.BOTH.,#{a+4});",
                    f"#{a+6} = PRESENTATION_STYLE_ASSIGNMENT((#{a+5}));"]
            stil[c] = f"#{a+6}"
            nr += 7
        neu.append(f"#{nr} = STYLED_ITEM('',({stil[c]}),{fid});")
        items.append(f"#{nr}")
        nr += 1
    neu.append(f"#{nr} = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(items)}),{ctx});")
    ende = max(i for i, z in enumerate(zeilen) if z.startswith("ENDSEC;"))
    zeilen[ende:ende] = neu
    open(pfad, "w", encoding="utf-8").write("\n".join(zeilen))


def bauen(name, fn):
    teile = fn()
    for n, s, c in teile:
        assert s.isValid() and s.Volume > 0, (name, n)
    ganz = fusion([s for _, s, _ in teile])
    assert len(ganz.Solids) == 1 and ganz.isValid(), f"{name}: kein zusammenhaengender Einzelkoerper ({len(ganz.Solids)} Solids)"
    ganz = ganz.Solids[0]
    b = ganz.BoundBox
    B, T, H = HUELLE[name]
    tol = 0.01
    assert b.XMin >= -B / 2 - tol and b.XMax <= B / 2 + tol and b.YMin >= -T / 2 - tol and b.YMax <= T / 2 + tol \
        and b.ZMin >= -tol and b.ZMax <= H + tol, f"{name}: ausserhalb der Huelle {(b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)}"
    farben = flaechenfarben(ganz, teile)
    doc = FreeCAD.newDocument("m")
    o = doc.addObject("Part::Feature", "Koerper")
    o.Label = "Koerper"
    o.Shape = ganz
    pfad = os.path.join(ZIEL, name + ".step")
    Import.export([o], pfad)
    FreeCAD.closeDocument("m")
    # Gegenprobe: Flaechenreihenfolge der STEP-Datei = Flaechenreihenfolge des Koerpers (Flaechen vergleichen)
    gelesen = Part.read(pfad)
    fa = [f.Area for f in ganz.Faces]
    fb = [f.Area for f in gelesen.Faces]
    assert len(fa) == len(fb) and all(abs(x - y) < 1e-4 * max(1.0, x) for x, y in zip(fa, fb)), f"{name}: Flaechenreihenfolge weicht ab"
    farben_einfuegen(pfad, farben)
    print(f"{name}: bbox x {b.XMin:.3f}..{b.XMax:.3f} y {b.YMin:.3f}..{b.YMax:.3f} z {b.ZMin:.3f}..{b.ZMax:.3f}  "
          f"(Huelle {B} x {T} x {H}), Volumen {ganz.Volume:.2f} mm3, {len(fa)} Flaechen, {len(set(farben))} Farben")


if __name__ in ("__main__", "bauteilmodelle"):
    nur = os.environ.get("KH_NUR")
    for n, fn in MODELLE.items():
        if not nur or n in nur.split(","):
            bauen(n, fn)
