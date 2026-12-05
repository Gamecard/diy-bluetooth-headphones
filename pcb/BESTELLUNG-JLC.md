# Bestellung bei JLCPCB – Kopfhörer-Platinen L + R, Entwurf 6 (Ringplatinen, 2 Lagen, zwei getrennte Bestellungen, USB-C rechts)

Stand 01.12.2026 (Entwurf 5: `archiv/entwurf5-ringplatinen-usb-nur-laden/BESTELLUNG-JLC.md`). Nach dem Leitfaden `~/Dokumente/PCB-Bestellung-JLC/LIESMICH.md` (12-Punkte-Checkliste). Preise,
Lagerbestände und Feldnamen der Bestellmaske ändern sich – am Bestelltag gegenprüfen. **Schätzwerte sind als
„Schätzung“ markiert.** Teilepreise/-typen: `generator/jlc_teile.json` (JLC-Teilesuche 28./29.10.2026), C4216 (33 kΩ)
per JLC-Teilesuche 29.10.2026: Basic, 3,3 Mio. Lager. Vorgänger Entwurf 4 (Segment, 4 Lagen, gemeinsamer Nutzen):
`archiv/entwurf4-segment-4lagen/BESTELLUNG-JLC.md`.

**Noch NICHT bestellen** – erst CAD-Passung der Ringplatinen (Steckrand, Dome H1–H3, Tastenkappen, Kabelwege) prüfen
(`ausgabe/mechanik_schnittstelle.json`, STEP-Dateien) und die offenen Punkte unten klären.

## 0. Entscheidung: zwei getrennte Bestellungen statt gemeinsamer Nutzen

Beide Ringplatinen messen **102,8 × 119,8 mm** – über 70 × 70 mm, also bestückt JLC sie ohne Fertigungsränder
(LIESMICH §2.1). Ein Kleinplatinen-Nutzen ist nicht mehr nötig. Verglichen:

| Posten (USD, Schätzung, ohne Steuer) | (a) L und R getrennt, je 5 Platinen, je **2 bestückt** | (b) Nutzen 1×L + 1×R (≈ 222 × 134 mm), 5 Nutzen, **2 Nutzen bestückt** |
|---|---|---|
| Leiterplatten 2 Lagen 1,6 mm ENIG | 2 × ≈ 15–22 = 30–44 | ≈ 35–55 (2,4-fache Fläche) |
| Einrichtung Economic PCBA | 2 × 8 = 16 | 8 |
| Schablone | 2 × ≈ 1,5 = 3 | ≈ 1,5–3 |
| Rüstgebühr Extended (3 USD je Teilenummer) | L 7 + R 12 = 19 × 3 = **57** | 17 (C160402/C160406/C165948/C193402 nur einmal) × 3 = **51** |
| Bauteile + Ausschuss | 2 L + 2 R: ≈ 5,3 + 9,6 + Zugabe ≈ 18–20 | 4 L + 4 R (Mindestmenge 2 Nutzen!): ≈ 35–40 |
| Röntgen (U2 WQFN, U5 WSON) | 4 Teile ≈ 6 | 8 Teile ≈ 13 |
| Lötstellen/Bestückungsbild | ≈ 4 | ≈ 4 |
| „Different Design“ im Nutzen | – | ≈ 0–10 (Schätzung) |
| Versand (beide Aufträge in einem Warenkorb, gemeinsamer Versand – Schätzung) | 25–40 | 25–40 |
| **Summe** | **≈ 150–180 USD für 2 Sätze** | ≈ 165–215 USD für 4 Sätze |
| je Kopfhörer-Satz | ≈ 75–90 | ≈ 41–54 |

**Gewählt: (a) zwei getrennte Bestellungen.** Gründe: (1) für die gewünschten **2 Sätze** am günstigsten – beim Nutzen
zwingt die JLC-Mindestmenge von 2 bestückten Einheiten zu 4 Sätzen (doppelte Bauteile und Röntgen); (2) keine
Haltestege/Mausbisse an einer Ringplatine, deren Kante fast überall belegt ist (Tasten/LED/USB-C unten, Antenne oben
vorn) – kein Risiko wie beim K2 (V-Cut an Steckern); (3) 222 mm Nutzenbreite liegt evtl. über der Economic-Grenze
(ANNAHME, nicht geprüft). Wer später **4 Sätze** will: (b) ist dann je Satz deutlich billiger (Nutzen müsste neu
gezeichnet werden – Code für Nutzen liegt in `archiv/entwurf4-segment-4lagen/generator/`).
Mehrkosten (a) gegenüber (b) bei 2 Sätzen: zweite Einrichtung (8) und doppelte Rüstgebühr für J-Stecker C160402/C160406 und USB-C/TVS C165948/C193402
(12) – wird durch kleinere Platinenfläche, halbe Bauteil-/Röntgenmenge mehr als ausgeglichen.
Vergleich Entwurf 4 (4 Lagen, Nutzen, 2 Sätze): ≈ 150–205 USD → Entwurf 5 ist **etwa gleich teuer bis ≈ 25 USD
günstiger**; die 2-Lagen-Ersparnis wird von der größeren Fläche und den 3 zusätzlichen Tasten teils aufgezehrt.

Quellen der Gebühren: JLC-Seite „PCB prototype assembly“ (Mindestmenge 2), Forenangaben (Economic-Einrichtung 8 USD,
Extended 3 USD je Teil) – am Bestelltag im Angebot prüfen.

## 1. Checkliste (LIESMICH §1)

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | Größe ≥ 70 × 70 mm → keine Fertigungsränder: **102,8 × 119,8 mm** (beide) | ✔ `einbau-pruefung_*.txt` |
| 2 | Stecker/überstehende Teile nicht an Randkanten (≥ 3 mm) – ohne Ränder/Stege gibt es keine Randkanten; USB-C (L) und Tasten/LED (R) sitzen bewusst an der freien Unterkante | ✔ `randabstand_L.txt`, `randabstand_R.txt` („Kein Bauteil zu nah …“) |
| 3 | Footprints aus der JLC-/EasyEDA-Bibliothek, `JLC_DREHUNG` leer | ✔ Netzlisten-Wächter |
| 4 | Pin-1-/Polungsmarken, „+“/„−“ an J2, Tastentexte „−“, „PLAY“, „+“, „QUELLE“, „PAIR“, „USB 5V“, Stecker „KABEL L/R“, „TR L/R“, „AKKU“, „NTC“ | ✔ `siebdruck-pruefung_*.txt` |
| 5 | Basic bevorzugt, **einseitig** (alle Teile oben) → Economic | ✔ R 26 Sorten (16 Basic/10 Extended), L 13 (6/7) |
| 6 | Gerber/Bohrdaten/BOM/CPL exportiert – **im JLC-Gerber-Viewer ansehen** (Innenloch, Ellipse) | ☐ am Bestelltag |
| 7–8 | Formular nach Abschnitt 3/4, „Confirm Production File“ = Yes, **X-ray gleich mitbestellen** | ☐ |
| 9–12 | Rückfragen ≤ 1 Tag, Nachzahlung ≤ 96 h, erst Produktionsdatei **und** DFM prüfen, dann freigeben („Yes“ vorausgewählt!) | ☐ nach der Bestellung |
| – | DRC L/R: 0 Fehler, 0 Warnungen, 0 ungeroutet (inkl. Schaltplan-Parität), ERC 0 | ✔ 29.10.2026 |

## 2. Dateien (alle in `ausgabe/`)

| Datei | Bestellung L | Bestellung R |
|---|---|---|
| Gerber + Bohrdaten (2 Kupferlagen, Lötstopp, Paste, Druck, Umriss mit Innenloch, PTH/NPTH getrennt) | `kopfhoerer_L_gerber_jlcpcb.zip` | `kopfhoerer_R_gerber_jlcpcb.zip` |
| BOM | `jlcpcb_bom_L.csv` | `jlcpcb_bom_R.csv` (U1, J8 fehlen absichtlich) |
| CPL (alle „Top“) | `jlcpcb_cpl_L.csv` | `jlcpcb_cpl_R.csv` |
| Pin-1-Soll für die DFM-Prüfung (Viewer-Koordinaten, Platinenecke links unten) | `pin1_liste_L.txt` | `pin1_liste_R.txt` |
| Handlötung | – | `handloeten.csv` (U1 FSC-BT1058 Pflicht, J8 U.FL Option) |

Kabel L–R (**7 Adern** 1:1, Ader 7 = VBUS_R): `kabel_belegung.md`.

## 3. Leiterplatte (für L und R gleich)

| Feld | Wert | Begründung |
|---|---|---|
| Base Material | FR-4 | – |
| Layers | **2** | Entwurf 5: Ringplatine, gemessen routbar (LAYOUT-PLAN.md) |
| Dimensions | automatisch (≈ 102,9 × 119,9 mm) | aus dem Gerber |
| PCB Qty | **5** | Mindestmenge |
| Product Type | Industrial/Consumer electronics | – |
| Different Design | 1 | je Bestellung nur eine Platine |
| Delivery Format | **Single PCB** | kein Nutzen, keine Ränder |
| PCB Thickness | **1.6 mm** | CAD: Unterseite X ±105,8, Oberseite ±107,4 |
| PCB Color / Silkscreen | Green / White | – |
| Surface Finish | **ENIG** (Schätzung Aufpreis ≈ 8–12 USD je Bestellung) | WQFN-20 (U2, R) und WSON-8 (U5, L) mit 0,5-mm-Raster und Wärmepad: ebene Oberfläche. Sparoption: „LeadFree HASL“ (beim K2 nicht erprobt) |
| Outer Copper Weight | 1 oz | Standard |
| Specify Layer Stackup / Impedance | No / No | HF-Leitung zu J8 (Option, DNP) für 2 Lagen 1,6 mm gerechnet: 1,24/0,2 mm = 49,9 Ω über B.Cu-GND; 5,9 mm lang |
| Via Covering | **Tented** | Vias unter dem BT-Modul abgedeckt |
| Min via hole size | 0.3 mm (Standard) | Vias 0,3/0,6 mm |
| Min track/spacing | Standard (5/5 mil) | Bahnen ≥ 0,127 mm (kurze Verengungen an Feinraster-Pads werden auf 0,127 verbreitert), Abstand ≥ 0,15 |
| Board Outline Tolerance | ±0.2 mm | – |
| **Confirm Production File** | **Yes** | Pflicht laut Leitfaden |
| Mark on PCB | **Specify a location** | Platzhalter „JLCJLCJLCJLC“ auf der Unterseite unter dem Platinennamen |
| Electrical Test | Flying Probe Fully Test | – |
| Remark | `Single board, no panel, no edge rails. Board has an internal round cutout (r 28 mm) - please route it.` | Innenloch ist Teil der Kontur |

## 4. Bestückung (PCBA)

| Feld | L | R |
|---|---|---|
| PCBA Type | **Economic** | **Economic** |
| Assembly Side | Top | Top |
| PCBA Qty | **2** (Mindestmenge = 2 Sätze) | **2** |
| Edge Rails / Fiducials | keine Ränder; 3 Passermarken auf der Platine (Ø 1 mm, Unterlage Ø 2 mm) | wie L |
| Confirm Parts Placement | Yes | Yes |
| X-ray | **Yes: U5** (BQ25172 WSON-8) | **Yes: U2** (TPA6130A2 WQFN-20) |
| Bake / Coating / Depanel | No / No / – | No / No / – |
| Assembly Remark (englisch) | `All parts on top side. Please X-ray U5 (WSON-8).` | `Do not place U1 (FSC-BT1058, not in BOM) and J8 (U.FL option) - hand soldered by customer. All parts on top side. Please X-ray U2 (WQFN-20).` |

BOM/CPL hochladen: „Add BOM File“ → `jlcpcb_bom_<P>.csv`, „Add CPL File“ → `jlcpcb_cpl_<P>.csv`; jede Zeile mit genau der
LCSC-Nummer der Datei, „Alternative“-Vorschläge ablehnen. In der Vorschau gepolte Teile gegen `pin1_liste_<P>.txt`
prüfen (LIESMICH §7), besonders J6/J7 (Pin 1 auf beiden Platinen gleich, sonst ist das 1:1-Kabel verdreht) und die
fünf Taster (Betätigungsseite zur Unterkante).

## 5. Teile und Rüstgebühr

| Platine | Positionen | Sorten | Basic | Extended (je 3 USD) | Teile je Platine (JLC-Stückpreis) |
|---|---|---|---|---|---|
| L | 21 | 15 | 8 | 7: C165948 USB-C, C193402 TVS, C5189434 BQ25172, **C3235557 TPS2116 (U8)**, C23016 3,74 kΩ, C160402 SH2, C160406 SH7 | ≈ 2,63 USD |
| R | 81 | 34 | 22 | 12: C110293 Taster (×4, eine Gebühr), C2828254 Pair-Taster, C130046 TPA6130A2, C5187096 CH32V003, C3747031 LDO, C2681320 Lastschalter, C397052 LED, C295747 PH2, C160402 SH2, C160406 SH7, **C165948 USB-C, C193402 TVS** | ≈ 4,64 USD |

Neu in Entwurf 6 (Stand JLC-Teilesuche 01.12.2026): **C160406** JST SM07B-SRSS-TB (Extended, 21124 Stk., ersetzt C160405 SM06B; Bestand am
Bestelltag prüfen), **C8598** B5819W SL Schottky SOD-123 (**Basic**, 2,06 Mio. Stk.; Kathode = Pad 1; D4/D5 auf R; D6/D7 auf L entfallen seit 01.12.2026, siehe nächster Absatz), USB-C J9 und
TVS D3 auf R (gleiche Teilenummern wie J1/D1 auf L, aber jeweils eigene Bestellung → je 1 Rüstgebühr), R40/R41 5,1 k (C23186), R42 und R40 (L)
10 k (C25804), C25 1 µF (C15849). LB1 (R, Werk **geschlossen**) ist eine Lötbrücke ohne Bauteil. Röntgen: zusätzlich J9/J1 optional (verdeckte Lötstellen).

**Entwurf 7 (05.12.2026):** neu nur Basic-Teile (keine zusätzliche Rüstgebühr; Extended-Gesamt bleibt 19 × 3 = 57 USD): C19666 4,7 µF (C28 R, C29 L), C22936 1 Ω (R46 R, R49 L),
C22859 10 Ω (R47 R), C22939 2,2 Ω (R48 R), C4216 33 k (R43 L, ersetzt C22984 30 k; C4216 ist auf R schon als R39 Basic). L 19 → 21 Positionen (13 → 15 Sorten), R 77 → 81 (30 → 34);
Teile je Platine L ≈ 2,61 → 2,63 USD, R ≈ 4,61 → 4,64 USD (Preisstand 05.12.2026 nur für die neuen Teile).

**Änderung L (01.12.2026): Lader-Eingang über Leistungsumschalter statt Schottky.** D6/D7 entfallen; neu U8 **C3235557** TI TPS2116DRLR
(SOT-583, **Extended**, 51566 Stk. laut JLC-Teilesuche 01.12.2026 → Bestand am Bestelltag prüfen; eine zusätzliche Rüstgebühr 3 USD, ≈ 0,38 USD
je Stück), R43 30 k **C22984** (Basic, 2,06 Mio. Stk.), R44 10 k (C25804), C26/C27 1 µF (C15849). L: 16 → 19 Positionen, 12 → 13 Sorten
(Basic 6 → 6, Extended 6 → 7); Gesamt-Rüstgebühr (a) 54 → 57 USD, Teile je Platine L ≈ 2,25 → 2,61 USD; Summe der Bestellung ≈ +3,5 USD je Satz
(Schätzung). Röntgen für U8 voraussichtlich nicht nötig (ANNAHME: SOT-583 hat seitlich herausgeführte Anschlüsse, keine verdeckten Lötstellen; nicht geprüft). In der JLC-Vorschau U8 gegen
`pin1_liste_L.txt` prüfen (Pin 1 unten links im Viewer). Footprint = EasyEDA/JLC-Lötbild (Pads 0,28 × 0,68 mm, Raster 0,5 mm, Reihenabstand
1,28 mm; TI-Beispiel-Lötbild DRL0008A hat 0,3 × 0,67 mm bei 1,48 mm Reihenabstand – das JLC-Bild wurde bewusst übernommen, damit die Drehung
zum Bestückungsautomaten passt).

Aus Entwurf 5: SW3/SW4/SW5 (gleiche Teilenummer wie SW1 → keine zusätzliche Rüstgebühr), R37/R38 10 kΩ (C25804),
R39 33 kΩ (C4216), C24 100 nF (C14663) – alles Basic. Sparvorschlag unverändert: R3 3,74 kΩ (Extended) → 3,6 kΩ Basic
spart 3 USD (Ladestrom 83 statt 80 mA). Dazu: 2× FSC-BT1058 (≈ 13,90 USD, feasystore.com), Kabel (SHR-07V-S + Kontakte, 7 Adern).

## 6. Nach der Bestellung

Rückfragen binnen 1 Tag (Vorlagen LIESMICH §5), Nachzahlung (X-ray) binnen 96 h, erst Produktionsdatei
(`python3 -I ~/Dokumente/PCB-Bestellung-JLC/werkzeuge/jlc_produktionsdatei_pruefen.py <zip>`: keine Ränder/kein V-Cut,
Innenloch gefräst) **und** Bestückungs-DFM prüfen, dann freigeben.

## 7. Option externe Antenne (J8, ab Werk nicht bestückt)

Hirose U.FL-R-SMT-1(80), LCSC C88374, selbst löten. Leitung Modul-Pin 51 → 0,6-mm-Stück zwischen den GND-Pads 50/52 →
50-Ω-Koplanarleitung 1,24/0,2 mm über GND auf B.Cu (2 Lagen, h ≈ 1,53 mm, ε_r 4,5, Wadell-Formel) → J8, 5,9 mm.
Ohne Umsetzen des 0-Ω-Widerstands **auf dem Modul** (DB Note 9) ist Pin 51 nicht angeschlossen – die Leitung ist dann
wirkungslos.
