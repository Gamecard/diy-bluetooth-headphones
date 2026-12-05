# Layout-Plan Platinen L + R – Entwurf 6/7: Ringplatinen mit USB-C rechts (Stand 05.12.2026)

> **Entwurf 7 (05.12.2026):** Umrisse, Bohrungen, Tasten, LED, USB-Mündungen unverändert (`ausgabe/mechanik_schnittstelle.json` identisch zu Entwurf 6); neu nur Passivteile auf der Unterseite (R: C28, R46, R47, R48; L: C29, R49, R40 → R45), Netzklasse „Ladeweg“ (nachträglich bis 0,6 mm verbreitert). Stand Entwurf 6: `archiv/entwurf6-zweite-usb-rechts/`.

Entwurf 6 = Entwurf 5 + **USB-C-Buchse J9 rechts** (Laden + USB-Audio; links bleibt J1 als Reserve, nur Laden), 7-poliges Kabel,
Schottky-ODER für Verstärker (R) und Leistungsumschalter TPS2116 (U8) am Lader-Eingang (L; Änderung 01.12.2026, vorher Schottky D6/D7). Der Stand von Entwurf 5 liegt in
`archiv/entwurf5-ringplatinen-usb-nur-laden/`. Alles unten gilt für Entwurf 6; wo Entwurf 5 galt, steht es ausdrücklich da.

Ältere Stände (Entwurf 5 siehe oben): Entwurf 4 (Segment unter dem Treiber 66 × 28,6 mm, 4 Lagen, Nutzen) in
`archiv/entwurf4-segment-4lagen/` (dort auch der alte Text dieses Plans), Entwurf 1–3 ebenfalls in `archiv/`.

Koordinaten: CAD-Weltsystem der **rechten** Muschel. Platinenebene = YZ (parallel zur Schallwand), Platinen-x = Welt-Y
(vorne +), Platinen-y = Welt-Z (oben +), Bestückung zur Kappe (+X). Die linke Muschel ist das Spiegelbild (X → −X), alle
Y/Z-Lagen von Löchern/Domen/Durchführungen sind gleich; KiCad-Abbildung L: x = 100 − Y, y = 69 − Z (R: x = 100 + Y).

## Warum Ringplatine (Nutzer-Entscheidung 29.10.2026)

Das Segment unter dem Treiber (Entwurf 4) war zu klein für 2 Lagen (R: 78 % Courtyard-Belegung, 47–57 offene
Verbindungen). Die Ringplatine nutzt die ganze Schallwand-Rückseite (≈ 7200 mm² statt ≈ 1500 mm²) → **2 Lagen reichen**
(gemessen, s. unten). Sie wird zusammen mit der Schallwand von vorn eingesetzt – die alte Ø-73,2-Einbaugrenze entfällt.

## Mechanik

| Größe | Wert | Herkunft |
|---|---|---|
| Außenkontur | Ellipse Halbachsen Y 51,4 / Z 59,9, Mitte (0, 0) | Muschel-Innenwand 51,9/60,4 − 0,5 Luft |
| Innenloch | Kreis r 28,0 | Treiberhalter-Ring r 27,1 ragt durch; Treiberrückseite atmet frei |
| Platinenlage | Unterseite X = 105,8, Dicke 1,6 (Oberseite 107,4); L: −105,8 … −107,4 | wie Entwurf 4 |
| Auflage | Steckrand der Schallwand (Ellipsenring 50,5…51,7 / 59,0…60,2) unter der Außenkante | Unterseite: 2-mm-Band ohne Testpads/Lötbrücken |
| Bauhöhe | max. 14 mm erlaubt; tatsächlich R 4,0 mm (J2 JST PH; J9 USB-C und Taster 3,3 mm), L 3,3 mm (J1 USB-C) | Rückwand |
| Befestigung | 3 × M2 (Schraubdome auf der Schallwand), kupferfrei Ø 5, ≥ 6 mm von der Außenkontur | s. Tabelle unten |
| STEP-Einbau | R [0,0,1,105.8 · 1,0,0,−100 · 0,1,0,69], L [0,0,−1,−105.8 · −1,0,0,100 · 0,1,0,69] (unverändert) | `ausgabe/mechanik_schnittstelle.json` |

Bohrungen (CAD Y, Z, gleich auf L und R): **H1 (−27, +43)** (Vorschlag −20/+46 um 7 mm nach hinten-unten verschoben:
dort läge der Schraubenkopf 1,5 mm neben dem Kabelstecker J7 an der Kabeldurchführung), **H2 (−40, −22)**,
**H3 (+40, −22)** (wie vorgeschlagen).

## Platzierung R (Hauptteil)

| Teil | Lage (CAD) | Bemerkung |
|---|---|---|
| U1 FSC-BT1058 | Mitte auf dem Strahl 65° (oben vorn), Längsachse 55°, Antenne nach außen | DB Abb. 9-1: Antennenende ≤ 0,5 mm vor der Kante (hier ≈ 0,49). **Kompromiss:** Ring ohne Ecke – die zweite Kante (Längsseite ≤ 1 mm) gibt es nicht; Sperrbereich Modulbreite + 2 × 5 mm von der Antennenlinie bis über die Kante, alle Lagen; die Achse ist 10° gegen radial gekippt, damit das Antennenende parallel zur gekrümmten Kante liegt und die inneren Pads ≥ 0,3 mm vor dem Innenloch bleiben |
| J8 U.FL (DNP) | rechts neben dem Modul, an Pin 51 | 50-Ω-Leitung 1,24 mm / Spalt 0,2 mm über GND auf B.Cu (2 Lagen), ≈ 5 mm |
| U2 Verstärker | (37, 20) | rechts vom Modul (SPK-Pins 46–49 zeigen dorthin), NT1 an Pin 13 |
| U6 Lastschalter | (41, 12) | unter dem Verstärker |
| J4 Treiber R, J3 NTC, J2 Akku | (34,1 / 8), (34,8 / −1,5), (34,8 / −13,5), Öffnung zur Mitte | Gegenstecker (≈ 3 mm) endet vor dem Innenloch (ANNAHME: nicht über das Loch, Höhe des Treiberhalter-Rings unbekannt); Kabel gehen zur Mitte nach oben in die Kappe (Öffnung Ø 84,8) |
| Q4 Verpolschutz | (43,2, −12) | hinter J2 |
| J7 Kabel zum Bügel (7-pol. SM07B) | (−14, 47), Öffnung nach oben | direkt unter der Kabeldurchführung (−14, +48); Ader 7 = VBUS_R |
| J9 USB-C (Hauptbuchse) | Unterkante Y 0, Mund 0,3 mm über die Kante (wie J1 auf L) | Schirm wie J1; CC-Widerstände R40/R41, TVS D3, R42 direkt dahinter; D+/D− (USB_DP/USB_DN) von J9 zu U1 Pin 37/38 |
| D4/D5 Schottky (VAMP) | vom Platzierer nahe U2 Pin 20 gesetzt | VSYS → VAMP und VBUS_R → VAMP, U2 Pin 12/20 + C19/C20 an VAMP |
| LB1, C25 | Unterseite bzw. nahe U1 Pin 39 | VBUS_R → BT_VCHG (Werk geschlossen), 1 µF nach GND |
| U3 MCU, U4 LDO | (2, −40), (−8, −38) | über der Tastenreihe |
| Q1–Q3 LED-Schalter | (11…19, −46,5) | neben D2 |
| 5 Tasten + LED | Unterkante, Betätigung −Z | Tabelle unten |
| Passermarken | (−44, 5), (−22, −36), (0, 52) | 3 Stück auf der Platine (kein Rahmen) |

## Platzierung L (Ladeteil)

J1 USB-C an der Unterkante Y = 0 (Mund 0,3 mm über die Kante; Reserve, nur Laden), U5 Lader (−2, −45), D1 (7, −49), U8 TPS2116 (1, −39,5; SOT-583 2,1 × 1,6 mm, 0,6 mm hoch; mit R43/R44/C26/C27 und C1/C2/R40 sind es ≈ 8 × 8 mm Fläche nahe U5), R40/R43/R44/C26/C27 vom Platzierer nahe U8/J1, J5 Treiber L (−14, −34,5, Öffnung zur Mitte), J6 Kabel (7-pol., −14, 47, Öffnung nach oben). Der Rest des Rings ist frei (Flächen-GND).

## USB-C, Tasten und LED an der Unterkante (R) – Endwerte Entwurf 6 (Y von hinten nach vorn)

Reihenfolge: SW3 −29, SW1 −20, SW4 −11, **J9 0**, SW5 +11, D2 +18, SW2 +26 (alle Y wie vorgegeben, keine Abweichung nötig).
J9 liegt wie J1 auf L: Mund Z −60,20 (0,3 mm über der Platinenkante Z −59,90), Kupfer 1,19 mm innen. Abstand der Courtyards
J9–SW4 und J9–SW5: **je 2,90 mm** (Vorgabe ≥ 2,4 mm).

| Teil | Funktion | Y | Stößelspitze / Linse Z | Überstand über die Platinenkante | X-Mitte (ANNAHME halbe Gehäusehöhe) |
|---|---|---|---|---|---|
| SW3 ALPS SKRTLAE010 | „−“ leiser | −29 | −47,70 | **−1,75** (liegt dahinter) | 109,05 |
| SW1 ALPS SKRTLAE010 | „PLAY“ | −20 | −54,25 | −0,93 | 109,05 |
| SW4 ALPS SKRTLAE010 | „+“ lauter | −11 | −58,19 | −0,32 | 109,05 |
| J9 USB-C HRO TYPE-C-31-M-12 | Laden + USB-Audio | 0 | Mund −60,20 | **+0,30** (ragt hinaus, bündig mit der Muschelöffnung) | 109,03 |
| SW5 ALPS SKRTLAE010 | „QUELLE“ | +11 | −58,19 | −0,32 | 109,05 |
| D2 MHS110CRGBCT | LED, Licht −Z | +18 | Linse −55,42 | Mitte 0,69 innen, Ecke bündig | 108,15 |
| SW2 Panasonic EVQP7J01P | „PAIR“ (versenkt) | +26 | −50,39 | **−1,28** | 108,08 |

Kupfer–Kante an den Tastern 0,20 mm (JLC-Minimum, ANNAHME), Drehung 0°/180° (Achse −Z). Wegen der gekrümmten Unterkante
liegen die äußeren Taster (SW3 bei Y −29, SW2 bei Y +26) mit dem Stößel 1,75 bzw. 1,28 mm hinter der Kante → **Tastenkappen
im CAD entsprechend länger** (Werte in `ausgabe/mechanik_schnittstelle.json`, dort jetzt auch `usb_c_J9`). Bei Bedarf SW3
um bis zu 2 mm Richtung Mitte schieben – kostet einen neuen Bau (Routing).
Siebdruck: „USB 5V“ über J9 (wie über J1 auf L).

## Lagen und Routing (gemessen 29.10.2026)

**2 Lagen erreicht**, beide Platinen einseitig bestückt (alle Teile oben, unten nur Testpads/Lötbrücken).

| Versuch (Freerouting 2.5, je 2 parallel, −Xmx1500m) | Ergebnis |
|---|---|
| L, GND mitgeroutet, 2 Reihenfolgen | 0 unverlegt, DRC 0/0/0 |
| L, GND nur über Flächen | 1 GND-Pad (R4.2) ohne Anbindung → verworfen |
| R, GND mitgeroutet, 4 Reihenfolgen | 34–39 unverlegt (54 GND) → verworfen |
| R, GND nur über Flächen, Signale geroutet | 0 Signale offen (nur die feste HF-Leitung zählt als „offen“); je nach Reihenfolge 0–4 GND-Pads in Inseln (MCU U3.7/TP2) |
| R, B.Cu-Bahnsperre unter U3/U2 | 11–15 Signale offen → verworfen |
| R, zweistufig (GND in Stufe 2) | Signale gingen beim SES-Import verloren → verworfen |
| **Entwurf 6**, R, 8 Reihenfolgen (0–7), D5 nahe U2-Ost | beste: 4 Fehler + 2 offen + 1 GND-Pad (U4.2) in Insel → verworfen |
| **Entwurf 6**, R, Platzierer: D4/D5 an U2-Pin 20 (Nord), 8 Reihenfolgen (0–7) | beste: DRC 0 Fehler, aber 1 Warnung + 1 GND-Pad offen → verworfen |
| **Entwurf 6, R, Reihenfolgen 8–15 (Standard in `bauen.sh`), 4. geprüfter Kandidat** | **DRC 0 Fehler, 0 Warnungen, 0 ungeroutet**; L (Reihenfolge 1): ebenfalls 0/0/0. USB_DP 107,3 mm (2 Vias, F.Cu/B.Cu), USB_DN 114,2 mm (4 Vias) – lang, weil J9 unten und Modul oben rechts liegen (USB Full Speed, keine Impedanzkontrolle) |
| **Entwurf 7**, R, Reihenfolgen 8–15, 5. geprüfter Kandidat (Reihenfolge 12) | **DRC 0 Fehler, 0 Warnungen, 0 ungeroutet** (Kandidaten 8–11: 2 / 5 / 2 / 3). Neu: C28/R46 (nahe J9), R47 (nahe U1 Pin 39), R48 (nahe U2 Pin 20); Ladeweg-Bahnen bis 0,6 mm. USB_DP 129,0 mm (4 Vias), USB_DN 111,4 mm (3 Vias). L: Reihenfolge 0 (Freerouting 0 unverlegt), DRC 0/0/0; neu C29/R49 nahe J1, R43 33 k |
| (Entwurf 5) R, GND über Flächen, 8 Reihenfolgen, beste mit DRC 0 | **DRC 0 Fehler, 0 Warnungen, 0 ungeroutet** (5. geprüfter Kandidat von 8) |

Lagen: F.Cu Bauteile/Signale/GND-Fläche, B.Cu Signale/GND-Fläche/Testpads. GND-Stitching Raster 1,5 mm + Randreihen
1 mm innerhalb der Außenkante und um das Innenloch (DB 9.2: ≤ 3 mm). HF-Leitung zu J8: 1,24/0,2 mm = 49,9 Ω gegen
GND auf B.Cu (Sperre für Bahnen auf B.Cu darunter). Vorgaben in `bauen.sh`: `KH_LAGEN=2`, R 8 Reihenfolgen,
L GND mitgeroutet, R GND über Flächen (`dsn_anpassen`).

## Fertigung

Beide Platinen sind ≥ 70 × 70 mm → **getrennte Bestellungen ohne Nutzen, ohne Fertigungsränder, ohne Haltestege**
(Begründung und Kosten: BESTELLUNG-JLC.md). Damit gibt es keine Steg-/V-Cut-Gefahr an Unterkante (Tasten, LED, USB-C)
und Antenne.
