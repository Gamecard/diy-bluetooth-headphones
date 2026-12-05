#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Kopfhörer-Platine – Hilfswerkzeug (übernommen aus dem K2-CM5-Träger) (nur bei Bedarf, braucht Internet)

Holt für Bauteile ohne passenden KiCad-Footprint die Pad-Geometrie (LCSC-Bauteildaten, nach
Hersteller-Datenblatt) und schreibt NUR die abgeleitete Geometrie (Pads, Bohrungen, Umriss, Höhe)
nach ../generator/fremd_footprints.json. Der Generator baut daraus die .kicad_mod-Dateien und
schlichte Quader-3D-Modelle (keine fremden 3D-Daten im Projekt).

Aufruf:  python3 -I werkzeuge/easyeda_import.py <Zwischenordner>
"""
import json
import sys
import subprocess
from pathlib import Path

E = 0.254          # 1 Einheit = 10 mil

# LCSC-Nr. -> (Footprint-Name, Höhe über Platine [mm] laut Datenblatt, Pad-Umbenennung, Bemerkung)
# LCSC-Nr. -> (Footprint-Name, Höhe [mm, Datenblatt/Schätzung], Pad-Umbenennung, Bemerkung)
# Alle von JLC bestückten Teile bekommen den EasyEDA-Footprint (Nullstellung = JLC-Bestückungsautomat, Lehre K2:
# 26 falsch gedrehte Teile mit eigenen Footprints). Pad-Umbenennung auf die Pinnummern der KiCad-Symbole;
# „A+B“ = Pad doppelt anlegen (EasyEDA fasst z. B. USB-C A1/B12 in EINEM Pad zusammen).
TEILE = {
    "C25804": ("JLC_R0603", 0.45, {}, "Chip-Widerstand 0603 (alle UNI-ROYAL 0603WAF… nutzen dasselbe Lötbild)"),
    "C14663": ("JLC_C0603", 0.9, {}, "MLCC 0603 (alle verwendeten 0603-Kondensatoren)"),
    "C165948": ("JLC_USB-C_HRO_TYPE-C-31-M-12", 3.3, {"A1B12": "A1+B12", "B1A12": "B1+A12", "A4B9": "A4+B9",
                                                     "B4A9": "B4+A9", "1": "SH", "2": "SH", "3": "SH", "4": "SH"},
                "HRO TYPE-C-31-M-12, USB-C liegend 16P"),
    "C193402": ("JLC_D_SMF_SOD-123FL", 1.1, {}, "SMF (SOD-123FL), Pad 1 = Kathode"),
    "C7519": ("JLC_SOT-23-6_USBLC6", 1.45, {}, "USBLC6-2SC6 SOT-23-6"),
    "C2681320": ("JLC_SOT-23-6_TPS22917", 1.45, {}, "TPS22917DBVR SOT-23-6"),
    "C3747031": ("JLC_SOT-23-5_TPS7A02", 1.45, {}, "TPS7A0230PDBVR SOT-23-5"),
    "C8545": ("JLC_SOT-23-3", 1.1, {}, "2N7002 SOT-23 (1 G, 2 S, 3 D)"),
    # Nachtrag 28.10.2026: Verpolschutz Akku (P-MOSFET), eigenes EasyEDA-Lötbild (nicht das des 2N7002 übernehmen)
    "C15127": ("JLC_SOT-23-3_AO3401A", 1.1, {}, "AO3401A P-MOSFET SOT-23 (1 G, 2 S, 3 D)"),
    "C5189434": ("JLC_WSON-8_2x2_BQ25172", 0.8, {}, "BQ25172DSGR WSON-8 2 x 2, Pad 9 = EP"),
    "C130046": ("JLC_WQFN-20_4x4_TPA6130A2", 0.8, {}, "TPA6130A2RTJR WQFN-20 4 x 4, Pad 21 = EP"),
    "C5187096": ("JLC_TSSOP-20_CH32V003", 1.2, {}, "CH32V003F4P6 TSSOP-20"),
    "C160402": ("JLC_JST_SH_SM02B-SRSS-TB", 2.95, {"3": "MP", "4": "MP"}, "JST SH 2-pol. liegend"),
    "C295747": ("JLC_JST_PH_S2B-PH-SM4-TB", 4.0, {"3": "MP", "4": "MP"}, "JST PH 2-pol. liegend"),
    "C110293": ("JLC_SW_Alps_SKRTLAE010", 3.3, {"1": "1", "3": "1", "2": "2", "4": "MP", "5": "MP"},
                "ALPS SKRTLAE010 Taster seitlich (Pads 1/3 = Kontakt 1, wie KiCad-Footprint)"),
    # Pads 1'/2' sind die zweiten Anschlüsse desselben Kontakts -> gleiche Padnummer wie 1/2
    "C2828254": ("SW_Panasonic_EVQP7J01P", 1.35, {"1'": "1", "2'": "2"},
                 "Panasonic EVQP7J01P, Taster seitlich 3,5 x 3,55 x 1,35 mm"),
    "C397052": ("JLC_LED_RGB_MHS110CRGBCT_seitlich", 1.5, {},
                "MEIHUA MHS110CRGBCT RGB seitlich abstrahlend, gemeinsame Anode (1 = Anode, 2 = B, 3 = G, 4 = R)"),
    # Nachtrag 29.10.2026 (Aufteilung auf zwei Platinen): Verbindungskabel durch den Bügel, 6 Adern
    # Nachtrag 29.10.2026 (Aufteilung auf zwei Platinen): Verbindungskabel durch den Bügel, 6 Adern
    "C160405": ("JLC_JST_SH_SM06B-SRSS-TB", 2.95, {"7": "MP", "8": "MP"}, "JST SH 6-pol. liegend (Kabel L <-> R)"),
    # Entwurf 3 (verworfen, Nutzer 29.10.2026; Stand in archiv/entwurf3-12pol-kabel/): Kabel 12-polig (Versorgung U4/U6 auf L), Akku + NTC in einem 4-pol. SH-Stecker auf R
    "C160411": ("JLC_JST_SH_SM12B-SRSS-TB", 2.95, {"13": "MP", "14": "MP"}, "JST SH 12-pol. liegend (Kabel L <-> R)"),
    "C160404": ("JLC_JST_SH_SM04B-SRSS-TB", 2.95, {"5": "MP", "6": "MP"}, "JST SH 4-pol. liegend (Akku + NTC)"),
    # Nachtrag 29.10.2026: optionale externe Antenne (ab Werk nicht bestückt)
    "C88374": ("JLC_UFL_Hirose_U.FL-R-SMT-1", 1.25, {"3": "2"},
               "Hirose U.FL-R-SMT-1(80) Koax-Buchse 50 Ohm (1 = Signal, 2 = Masse beidseitig)"),
}


def holen(lcsc, ordner):
    pfad = Path(ordner) / f"{lcsc}.json"
    if not pfad.exists():
        url = f"https://easyeda.com/api/products/{lcsc}/components?version=6.4.19.5"
        # urllib und Browser-User-Agent werden von easyeda.com mit HTTP 403 abgewiesen (28.10.2026) -> curl ohne -A
        subprocess.run(["curl", "-fsS", "-m", "30", "-o", str(pfad), url], check=True)
    return json.loads(pfad.read_text())["result"]["packageDetail"]["dataStr"]


def umwandeln(ds, umbenennen):
    kx, ky = float(ds["head"]["x"]), float(ds["head"]["y"])

    def mm(x, y):
        return (round((float(x) - kx) * E, 4), round((float(y) - ky) * E, 4))
    pads, loecher, umriss = [], [], None
    for s in ds["shape"]:
        f = s.split("~")
        if f[0] == "PAD":
            form, x, y, w, h, lage, nummer = f[1], f[2], f[3], float(f[4]) * E, float(f[5]) * E, f[6], f[8]
            bohr_r = float(f[9] or 0) * E
            pkt = [float(v) for v in f[10].split()] if f[10] else []
            dreh = float(f[11] or 0)
            schlitz = float(f[13] or 0) * E if len(f) > 13 and f[13] else 0.0
            cx, cy = mm(x, y)
            if form == "RECT" and len(pkt) >= 8:
                xs, ys = pkt[0::2], pkt[1::2]
                sx, sy = (max(xs) - min(xs)) * E, (max(ys) - min(ys)) * E
                cx, cy = mm((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)
                kform = "rect"
            elif form == "OVAL":
                waag = True
                if len(pkt) >= 4:
                    waag = abs(pkt[2] - pkt[0]) >= abs(pkt[3] - pkt[1])
                else:
                    waag = dreh % 180 == 0
                lang, kurz = max(w, h), min(w, h)
                sx, sy = (lang, kurz) if waag else (kurz, lang)
                kform = "oval"
            else:                                   # ELLIPSE = rund
                sx = sy = w
                kform = "circle"
            p = {"nummer": umbenennen.get(nummer, nummer), "form": kform, "x": cx, "y": cy,
                 "sx": round(sx, 4), "sy": round(sy, 4), "tht": lage == "11"}
            if lage == "11":
                d = round(2 * bohr_r, 4)
                if schlitz > d:
                    hp = [float(v) for v in f[14].split()] if len(f) > 14 and f[14] else []
                    waag = abs(hp[2] - hp[0]) >= abs(hp[3] - hp[1]) if len(hp) >= 4 else sx >= sy
                    p["bohrung"] = [round(schlitz, 4), d] if waag else [d, round(schlitz, 4)]
                else:
                    p["bohrung"] = [d, d]
            pads.append(p)
        elif f[0] == "HOLE":
            cx, cy = mm(f[1], f[2])
            loecher.append({"x": cx, "y": cy, "d": round(2 * float(f[3]) * E, 4)})
        elif f[0] == "SVGNODE":
            a = json.loads(s.split("~", 1)[1])["attrs"]
            ox, oy = [float(v) for v in a["c_origin"].split(",")]
            cx, cy = mm(ox, oy)
            umriss = {"x": cx, "y": cy, "b": round(float(a["c_width"]) * E, 4), "t": round(float(a["c_height"]) * E, 4),
                      "dreh": a.get("c_rotation", "0,0,0")}
    return pads, loecher, umriss


def main():
    ordner = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = Path(__file__).resolve().parent.parent / "generator" / "fremd_footprints.json"
    aus = {}
    for lcsc, (name, hoehe, umb, bem) in TEILE.items():
        pads, loecher, umriss = umwandeln(holen(lcsc, ordner), umb)
        aus[name] = {"lcsc": lcsc, "hoehe": hoehe, "bemerkung": bem, "pads": pads, "loecher": loecher, "umriss": umriss}
        print(f"{name}: {len(pads)} Pads, {len(loecher)} Bohrungen, Umriss {umriss}")
    ziel.write_text(json.dumps(aus, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("geschrieben:", ziel)


if __name__ == "__main__":
    main()
