# Simulationen der Kopfhörer-Platinen L und R, Entwurf 6 (05.12.2026)

Alle Modelle sind Näherungen (gemittelte Verhaltensmodelle, 2D-Feldlösung, Widerstandsnetz). Skripte liegen in den Unterordnern. Die Simulation liest Platine, Generator und CAD nur und ändert nichts daran.
Werkzeuge: ngspice 47, Python 3 mit numpy/matplotlib/PIL und `pcbnew` (KiCad 10). **scipy fehlt** (nicht gebraucht, nichts installiert).

**Was nicht aus Schaltplan, Code oder lokalem Datenblatt stammt, ist unten als ANNAHME (A) geführt.** Lokal lag nur das Datenblatt des BT1058 vor. Die TI-Datenblätter (TPS2116, BQ25172, TPA6130A2, TPS22917) lagen nicht vor: ihre Werte
kommen aus der Projektdoku oder sind Annahmen und gehören vor einer Entscheidung gegen das Datenblatt geprüft.

## Annahmen (alle ändern das Ergebnis; Skripte: `einschalten/modell.py` Kopf, `impedanz/feld.py`)
| Nr | Annahme | Wert | Herkunft |
|---|---|---|---|
| A1 | USB-Quelle + Kabel | 4,75 / 5,0 / 5,25 V, 0,2 Ω, 1 µH | A (USB-Mindestwert am Gerät 4,75 V) |
| A2 | Bügelkabel 7 Adern | AWG 30, 40 cm: 0,135 Ω je Ader + 2 JST-Kontakte 0,04 Ω = 0,175 Ω, 0,35 µH | Länge/Querschnitt = Annahme in `ausgabe/kabel_belegung.md`, Kontakte A |
| A3 | Kupfer | 35 µm außen, Hülsen 18 µm | A (JLC-Standard) |
| A4 | Akku 3× NiMH AAA | Ruhespannung 3,0 … 4,6 V (leer … Ladeende 1,5 V/Zelle), Ri 0,25 Ω gesamt | Doku: 3,0 V Abschalten, bis 4,5 V Ladung; Ri A |
| A5 | Ströme | Modul 15 mA (Akku) / 30 mA (aus VCHG), Spitze 185 mA; Verstärker 4 / 15 / 40 / 80 mA; LDO+MCU 2 mA | A (DB BT1058: „Play <5 mA“ nur Line-Out; Class-1-Funk mehr) |
| A6 | Schottky B5819W | Vf 0,21 V bei 4 mA, 0,27 V bei 40 mA, Leck 10 µA bei 4 V (Is 2,7e-6, n 1,1, Rs 0,1 Ω, 400 kΩ parallel) | A |
| A7 | TPS2116 | Ron 37 mΩ, VREF 1,0 V (0,92…1,08), Hysterese 50 mV (A), Umschaltpause 25 µs (A, 2…50 µs durchgerechnet), bei fehlendem VIN2 bleibt VIN1 (A) | Ron, VREF: Doku |
| A8 | BQ25172 | 80 mA (R3 3k74, K_ISET 300 aus Code), Start bei VIN−VOUT ≥ 175 mV, Schlaf unter 100 mV (Doku-Spanne 0,1…0,175 V), Iq 1 mA (A) | Doku/Code |
| A9 | TVS SMF5.0A | Durchbruch 6,7 V, 0,12 Ω dynamisch | A |
| A10 | 1-µF-Kondensatoren | verlieren bei 5 V etwa 20 % (vk = 8 V) | A |
| A11 | Lagenaufbau | **steht weder in .kicad_pcb noch .kicad_pro** (nur 1,6 mm): JLC 2 Lagen, Dielektrikum 1,51 mm, εr 4,5, Lack 20 µm, εr 3,8 | A |
| A12 | Grenzen Bauteile | TPA6130A2 ab 2,5 V (Doku); TPS2116 abs. max. 6 V **(A, aus Erinnerung)** | |
| A13 | Wärme | Rth: BQ25172 80, LDO 200, TPA6130A2 40, Modul 60, SOD-123 150 K/W; Innenluft 40 °C | A |

## 1. Stromversorgung / Einschalten (`einschalten/`, ngspice)
Modell: Host → Kabel → TVS/R42 → LB1/VCHG-Modul und D5 → VAMP (D4 aus VSYS) → Verstärker; J7 → Kabelader 7 → U8 TPS2116 (PR1-Komparator, break-before-make) →
LADER_VIN → BQ25172 (Konstantstrom, Schlafschwelle) → Kabelader 3 → Q4 → Akku. Leiterbahnwiderstände aus `spannungsabfall/`. Bilder: `s1_…`, `s3_…`, `s4_…`, `s5_…`, `s7_…png`.

**1a USB rechts einstecken (S1):** Hochlauf sauber. U8 wählt VIN1 bei VBUS_R ≈ 4,0 V, Lader startet 0,7–0,9 ms nach Einstecken (1-ms-Rampe), 80 mA.
VAMP wechselt **ohne Einbruch** von D4 auf D5 (kleinster Wert = Wert vorher). Eingangsstrom 127 mA (80 Lader + 30 Modul + 15 Verstärker + ca. 1 mA Teiler/Pull-downs).
Verlust im Lader: 149 mW bei leerem Akku (3,0 V), 77 mW bei 3,9 V, 37 mW bei 4,4 V.
Hinweis: 127 mA liegen über den 100 mA, die ein USB-2.0-Gerät vor der Aufzählung ziehen darf (bei Typ-C mit 5k1 meist unkritisch, Firmware kann Lader nicht drosseln).

**1b Wichtigster Punkt: Lader-Reserve VIN − VOUT bis zum Ladeende** (Mittelwert nach 30 ms; Schlaf unter 100 mV, Start ab 175 mV). Werte in mV:

| Quelle am Stecker | Weg | Zelle 3,0 V | 4,2 V | 4,4 V | 4,5 V | 4,6 V |
|---|---|---|---|---|---|---|
| 4,75 V | USB rechts (mit Modul 30 mA + Verstärker 15 mA) | 1617 | 417 | 217 | **117** | 141, **Lader startet nicht** |
| 4,75 V | USB links | 1654 | 454 | 254 | **154** | 151, **startet nicht** |
| 5,0 V | rechts / links | 1867 / 1904 | 667 / 704 | 467 / 504 | 367 / 404 | 267 / 304 |
| 5,25 V | rechts / links | 2117 / 2154 | 917 / 954 | 717 / 754 | 617 / 654 | 517 / 554 |

- Ab 5,0 V ist überall Reserve (≥ 267 mV). **Beim USB-Mindestwert 4,75 V bleibt nur 17 mV über der Schlafschwelle (4,5 V Zelle), über ≈ 4,52 V (rechts) bzw. ≈ 4,55 V (links) Zellspannung hält der Lader nicht, über ≈ 4,57 V startet er nicht** (STAT geht HIGH, Ladung endet früh, kein Schaden).
- Ursache: Die Doku rechnet nur den Umschalter (≈ 4 mV). Der ganze Ladeweg kostet bei 80 mA: Eingangsseite 45 mV (Bahn R 13 + Kabel 14 + Bahn L 15 + U8 3 mV) und Ausgangsseite 63 mV zwischen OUT und Zelle (Bahn L 12 + Kabelader 3 14 + Bahn R 12 + Q4 5 + Akku-Ri 20 mV) = **ca. 108 mV statt 4 mV** (dazu Port/Kabel 0,2 Ω: 16 mV). Benötigte Spannung am Stecker bei Zelle 4,5 V: **4,71 V zum Halten, 4,78 V zum Starten**; die Doku nennt „≈ 4,7 V“.
- Rechts ist die Reserve 37 mV kleiner als links (Modul und Verstärker hängen am selben Kabel).

**1c Nur links (S3):** U8 nimmt VIN2, VBUS_R-Netz bleibt tot (PR1 14 mV), Lader 80 mA. Der Ladestrom fließt über Kabelader 4 zurück: Masse L liegt 14 mV tiefer als Masse R, das verschiebt die NTC-Schwellen am TS-Pin um etwa 2 Kelvin (B = 3380 K A) – unkritisch.

**1d Beide Buchsen, Umschalten (S4, Akku 3,9 V):**
- R kommt dazu, links liefert schon 5 V: U8 wählt VIN1 **schon bei 4,0 V** (PR1-Schwelle) und LADER_VIN folgt der Rampe nach unten auf ≈ 4,0 V. Mit Akku ≥ 3,9 V pausiert der Lader dabei (Reserve < 100 mV), bis VBUS_R oben ist. Bei schwachem R-Port (4,0–4,7 V) bliebe der Lader bei vollem Akku dauerhaft in Schlaf, obwohl links 5 V anliegen (Vorrang gewollt, Schwelle für den Ladezweck zu tief).
- Die Umschaltpause belastet nur C1 (1 µF, ≈ 0,85 µF mit Bias): 80 mA × t / C. Ergebnis (LADER_VIN-Minimum beim Zuschalten | Lader-Unterbrechung): 2 µs 4,02 V | 0, 5 µs 4,02 V | 0, 10 µs 3,95 V | 0, **25 µs 3,25 V | 17 µs**, 50 µs 3,09 V | 42 µs. Bis ≈ 10 µs unkritisch. **tSW des TPS2116 ist nicht geprüft** (Datenblatt nicht lokal).
- R wird gezogen: VBUS_R-Netz fällt in 0,04 ms unter die Rückfallschwelle, LADER_VIN sinkt kurz auf 3,4–3,6 V, Lader 15–86 µs aus. Ob der BQ25172 dabei seinen 16-h-Timer neu startet, ist unbekannt.

**1e Abziehen im Betrieb (S5):** Läuft das Modul aus VCHG und wird USB rechts gezogen, fällt VCHG in 0,17 ms unter 3,0 V, VAMP in 0,29 ms unter 2,5 V. Es gibt keine Überbrückung (VSYS ist aus): Ton weg, Modul startet neu, sobald die MCU VSYS einschaltet. Das ist laut Doku so gewollt; die Zeit ist hier nur beziffert. Modul-Bootzeit unbekannt.

**1f Akkubetrieb ohne USB (S6, VSYS an):** VAMP = VSYS − Schottky.

| Ruhespannung | Verstärker 4 mA | 15 mA | 40 mA | 80 mA | Reserve zu 2,5 V bei 80 mA |
|---|---|---|---|---|---|
| 3,00 V (leer) | 2,78 V | 2,74 V | 2,70 V | 2,66 V | 161 mV |
| 3,15 V | 2,93 V | 2,89 V | 2,85 V | 2,81 V | 311 mV |
| 3,6 V | 3,38 V | 3,33 V | 3,29 V | 3,25 V | 754 mV |
| 4,5 V | 4,28 V | 4,24 V | 4,20 V | 4,16 V | 1661 mV |

- Leerer Akku mit Modul-Funkspitze 150 mA + Verstärker 40 mA: VBAT 2,93 V, VSYS 2,91 V (Modul ≥ 2,8 V, Datenblatt), VAMP 2,63 V.
- LDO 3V0: bei den kleinen Strömen kein Problem (Dropout 205 mV bei 200 mA, hier ≈ 3 mV); 3V0 sinkt unter 3,0 V erst bei VBAT < 3,0 V (2,97 V bei Ruhespannung 3,0 V).
- **Offen:** Die I²C-Pull-ups (R18/R19) hängen an 3V0 (3,0 V), VAMP kann auf 2,66 V fallen: Pull-up liegt dann 0,34 V über der Verstärkerversorgung. Ob TPA6130A2 das erlaubt (VDD + 0,3 V?), ist im Datenblatt zu prüfen.

**1g Rückstrom (S9):** Ohne USB lässt der Schottky-Leckstrom (A6) VBUS_R auf ≈ 56 mV stehen (VSYS an) bzw. 28 mV (VSYS aus). PR1 liegt bei 14 mV (Schwelle 1 V), VCHG bei 56 mV: harmlos. Die Akku-Mehrbelastung ist 10 µA. Keine Rückspeisung der einen Buchse in die andere (U8 sperrt, idealisiert modelliert).

**1h Einstecken unter Spannung (S7, schlimmster Fall):** Kontakt schließt in 0,2 µs auf 5,25 V (z. B. A-auf-C-Kabel an stromführendem Port). Spitze am VBUS_R-Netz (TVS D3 mit A9):

| Kabel L \ R | 0,1 Ω | 0,2 Ω | 0,4 Ω |
|---|---|---|---|
| 0,3 µH | 6,11 V | 5,57 V | 5,22 V |
| 1,0 µH | 6,88 V | 6,74 V | 5,86 V |
| 2,0 µH | 6,95 V | 6,85 V | 6,60 V |

- Modul-VCHG: Datenblatt-Tabelle 5.1 nennt **5,75 V als Standard-Maximum, 6,5 V nur je nach Firmware** (Kap. 4.8.3 nennt 6,5 V dauernd, 7,0 V Transienten). Überschritten (5,75 V) in 7 von 9 Fällen, über 6,5 V in 5 von 9.
- U8 VIN1 und LADER_VIN sehen bis 7,05 V (abs. max. TPS2116 A12: 6 V, nicht geprüft). VAMP bis 6,7 V.
- Die TVS (Durchbruch ≥ 6,4 V) greift erst darüber und hilft nicht. Weiche USB-C-Quellen (VBUS erst nach CC-Erkennung) zeigen keine Spitze (S1).
- Gesamtkapazität am VBUS_R-Netz ≈ 4–5 µF: unter dem USB-Limit von 10 µF und der VCHG-Vorgabe 1–10 µF des Moduls.

## 2. USB_DP / USB_DN auf R (`impedanz/`, eigener 2D-Feldlöser, Genauigkeit etwa ±7 %)
Der Löser wurde an der Hammerstad-Formel geprüft: Einzelleiter 0,15 mm über 1,51 mm FR4, ohne Lack: 151,5 Ω gegen 154,4 Ω (Formel).
- **Geometrie (aus .kicad_pcb gelesen):** alle Segmente 0,15 mm breit. D+ 107,3 mm (92,6 F.Cu + 14,8 B.Cu, 2 Vias), D− 114,2 mm (80,7 + 33,5, 4 Vias). Doku bestätigt. Längenunterschied 6,9 mm = **40 ps**.
- **Kein durchgehendes Paar:** Nur etwa 19 mm je Leitung laufen mit 0,16 mm Abstand eng zusammen, ca. 12 mm mit 0,93 mm und der Rest (D+ 84 mm) mit mehr als 0,2 mm, überwiegend 2–3 mm und mehr. Die differentielle Impedanz ist damit nur für etwa ein Fünftel der Länge definiert, der Rest verhält sich wie zwei einzelne Leitungen.
- **Koplanares Kupfer:** Auf F.Cu liegt fast überall 0,2 mm neben der Bahn GND-Fläche (≈ 54 mm beidseitig, weitere ≈ 60 mm einseitig), auf B.Cu 36 mm beidseitig.

| Fall (0,15 mm Bahn, h 1,51 mm) | Impedanz |
|---|---|
| Paar 0,16 mm, nur Platte darunter | **126 Ω** diff. |
| Paar 0,16 mm, GND koplanar 0,2 mm | **118 Ω** diff. (Ziel 90 Ω ±15 % = 76–104 Ω) |
| Paar 0,16 mm, Platte unterbrochen (3 mm tiefer), mit/ohne Guss | 118 / 127 Ω (praktisch unverändert) |
| Paar 0,93 mm | 218 Ω (ohne Guss) / 180 Ω (mit Guss), kaum noch gekoppelt |
| Einzelleiter, nur Platte | 142 Ω gegen Masse |
| Einzelleiter, GND koplanar 0,2 / 0,6 mm | 86 / 117 Ω |
| Einzelleiter ohne Platte und ohne Guss | 199 Ω |
| Paar 0,16 mm bei εr 4,2 / 4,8, Breite 0,13 mm | 120 / 116 / 127 Ω |

- Gegenüber 90 Ω ist das gekoppelte Stück **+31 % (mit Guss) bis +40 %** zu hoch. Grund: Dielektrikum 1,51 mm bei 0,15 mm Breite. Für 90 Ω bräuchte es auf 2 Lagen ca. 0,8 mm Breite bei 0,2 mm Abstand (89 Ω; 0,5 mm: 101 Ω) – auf dem Ring nicht sinnvoll.
- **Bezugsfläche:** Auf der Gegenlage liegt unter D+ auf 85 von 107 mm (79 %), unter D− auf 61 von 114 mm (53 %) GND-Kupfer. Die größte Lücke: **D− 24,8 mm auf F.Cu bei x 112,8–128, y 79–98** über zwei B.Cu-Leitungen (VSYS_EN, MCU_SYS_CTRL), dazu Lücken von 1–5,5 mm an Via-Feldern, LED-Anschlüssen und U1. Auf die Impedanz des engen Paars wirkt das kaum (Zeile 3), auf einzelne Abschnitte ohne Guss bis +40 %.
- **Full Speed (12 Mbit/s):** Flanken 4–20 ns, Laufzeit D+ nur 0,59 ns (εeff ≈ 3), das sind 0,15 der kürzesten Flanke: elektrisch kurz. ngspice (verlustfreie Leitungsstücke, Treiber 36 Ω, Kabel 90 Ω/1 m, Empfänger 10 pF; alles A): Überschwingen am Modul mit der Platinenbahn 4,63 V (4-ns-Flanke) gegen 4,60 V ohne Bahn, bei 20 ns 3,87 gegen 3,77 V. Der Beitrag der Bahn ist ≤ 0,1 V, das Überschwingen kommt aus Kabel und Empfänger. **Nicht kritisch.** Schlechte Passung und die Lücken würden erst bei High Speed (480 Mbit/s) zählen; das Modul hat einen FS-Port.
- Nicht nachprüfbar: Serienwiderstände und ESD sind laut Datenblatt im Modul. Die Treiberimpedanz 28–44 Ω ist Annahme.

## 3. Spannungsabfall (`spannungsabfall/`, Widerstandsnetz aus den Platinen)
Bahnen, Vias und GND-Flächen aus `kopfhoerer_R/L.kicad_pcb`, Ströme aus A5. Abfall Quelle → Last:

| Netz | Strom | Abfall |
|---|---|---|
| R VBUS_R J9 → J7 Pin 7 (Ladeweg allein) | 80 mA | 12,9 mV (161 mΩ) |
| R VBUS_R mit Modul + Verstärker gleichzeitig: → J7 / LB1 / D5 | 125 mA gesamt | 19,4 / 20,9 / 21,3 mV |
| R BT_VCHG LB1 → U1 Pin 39 | 30 mA | 1,8 mV |
| R VBAT Q4 → U6 + LDO (Spitze) | 225 mA | 9,0 mV |
| R VBAT Kabel J7.3 → Q4 (Ladestrom) | 80 mA | 12,0 mV (150 mΩ) |
| R VSYS U6 → U1 Pin 33 / D4 | 185 / 40 mA | 12,5 / 8,3 mV |
| R VAMP → U2 Pin 12 / 20 | 80 mA | 1,3 / 0,5 mV |
| L VBUS_R J6.7 → U8 | 80 mA | 14,7 mV (184 mΩ) |
| L VBUS_L J1 → U8 | 80 mA | 3,0 mV |
| L LADER_VIN U8 → U5 | 81 mA | 0,7 mV |
| L VBAT_LADE U5 → J6.3 | 80 mA | 12,1 mV (151 mΩ) |
| GND R (Akku-Spitze, USB rechts) / GND L | bis 225 mA | ≤ 0,3 mV / 0,1 mV |

- Nichts ist elektrisch kritisch. **Nur der Ladeweg zählt**, weil er die Lader-Reserve aufzehrt (Punkt 1b): Leiterbahnen 52 mV bei 80 mA. Kabel (2 × 14 mV) und U8/Q4/Akku-Ri kommen dazu.
- Lange dünne Strecken: VBUS_R 190 mm auf R und 123 mm auf L mit 0,35 mm, VBAT_LADE 108 mm. Bei 80–125 mA keine Erwärmung von Belang.

## 4. Wärme (`waerme/ueberschlag.py`, nur Überschlag; keine Finite-Differenzen-Rechnung nötig)
| Bauteil | Verlust | Rth (A) | ΔT |
|---|---|---|---|
| BQ25172, Akku leer, 5,25 V Quelle | 185 mW | 80 K/W | **14,8 K** (ca. 55 °C) |
| BQ25172, Akku 3,9 V / voll | 93 / 45 mW | | 7,4 / 3,6 K |
| TPA6130A2 aus USB 4,7 V, 2 × 50 mW | 276 mW | 40 K/W | 11,0 K |
| TPA6130A2 aus Akku, 2 × 20 mW | 59 mW | | 2,4 K |
| BT1058, 35 mA | 126 mW | 60 K/W | 7,6 K |
| Schottky D5 (80 mA) / D4 (40 mA) | 26 / 11 mW | 150 K/W | 4,0 / 1,6 K |
| LDO 3 mA / 20 mA Ausreißer | 5 / 30 mW | 200 K/W | 0,9 / 6,0 K |
| U6, Q4 | 4 / 3 mW | | ≤ 1 K |
| Platine R gesamt 0,4 W (h 5–12 W/m²K) | | | 2–6 K |

Alles bleibt unter 15 K über der Innenluft (40 °C angenommen), weit unter 85 °C und unter der Abregelung des Laders. Stärkste Annahme: Rth der Gehäuse und der Innenluft. Am Muster messen, falls im Sommer in der Sonne getragen.

## 5. Abweichungen Doku ↔ Schaltplan/Code/Datenblatt
- `PINBELEGUNG.md` Tabellenzeile „USB rechts steckt“: „Laden läuft über Kabelader 7 → **D7** → Lader“. D6/D7 gibt es seit dem Umschalter U8 nicht mehr (Schaltplan L: U8, R43, R44, C26, C27).
- `SCHALTUNG.md`/`PINBELEGUNG.md`: „Lader-Eingangsspannung nur ≈ 4 mV unter der Buchse“ gilt nur für U8. Der ganze Ladeweg kostet ≈ 108 mV (Punkt 1b); „ab ≈ 4,7 V“ stimmt knapp (Halten 4,71 V), zum Starten bei 4,5 V Zelle sind 4,78 V nötig.
- `SCHALTUNG.md`: VCHG „zulässig −0,4 … 6,5 V (DB 5.1)“. Das Datenblatt führt in Tab. 5-1 **5,75 V Standard, 6,5 V nur je nach Firmware**; Kap. 4.8.3 sagt dagegen 6,5 V dauernd und 7,0 V Transienten. Widersprüchlich im Datenblatt, in der Doku vereinfacht.
- `SCHALTUNG.md` Netztabelle „VAMP ≈ 2,7–5,1 V“: gerechnet 2,66–2,78 V (leerer Akku) bis 4,7 V (5-V-Port); 5,1 V erst bei ca. 5,4 V Quelle.
- Bezeichner: **R40 ist auf L 10 kΩ (Pull-down VBUS_L), auf R 5k1 (CC1)**. Getrennte Platinen und BOMs, aber Verwechslungsgefahr beim Handbestücken.
- `kabel_belegung.md`: Länge 40 cm und AWG 30 sind dort selbst nur Annahme; der Spannungsabfall im Kabel hängt daran (14 mV je Ader bei 80 mA).
- Lagenaufbau und Impedanzvorgabe fehlen in `.kicad_pcb`/`.kicad_pro` (JLC-Standard angenommen).
- Bestätigt (aus den Pads gelesen): Netze U8 (Pins 1–8), R43/R44 (UM_PR1), D4/D5/VAMP, LB1, VBUS_R auf J7.7/J6.7, USB-Längen 107/114 mm und 2/4 Vias stimmen mit der Doku überein.

## 6. Gefundene Schwachstellen (nach Gewicht)
1. **Lader-Reserve zu knapp bei USB-Mindestspannung** (4,75 V): Ladeweg ≈ 108 mV, Reserve bei 4,5 V Zelle 117 mV (rechts) / 154 mV (links) gegen 100…175 mV Schwelle; über ≈ 4,52 V (rechts) / 4,55 V (links) Zelle endet die Ladung durch den Lader-Schlaf statt durch den Timer. Kein Schaden, aber die Doku-Aussage „≈ 4 mV Abfall“ trägt nicht.
2. **Hotplug-Spitzen** 6,6–7,0 V bei ungünstigem Kabel (A1/A2), über VCHG-Standardgrenze 5,75 V und (A) über der TPS2116-Grenze; die TVS hilft nicht. Nur Fall „A-auf-C-Kabel an stromführendem Port“.
3. **PR1-Schwelle 4,0 V** zu tief für den Ladezweck: bei beiden Buchsen und schwachem R-Port (4,0–4,7 V) lädt U8 über den schwächeren Eingang.
4. **Eingangsstrom 127 mA** (USB rechts) über 100 mA vor der USB-Aufzählung; **Ton-/Modulausfall** in 0,3 ms beim Abziehen (gewollt laut Doku).
5. **Offen:** I²C-Pull-up 3,0 V bei VAMP bis 2,66 V (TPA6130A2-Grenze prüfen); VAMP-Reserve zum 2,5-V-Minimum nur 161 mV bei leerem Akku und 80 mA (Schottky-Spannung A6).
6. USB-Daten: nicht kritisch bei Full Speed. Die 24,8-mm-Lücke unter D− und die nur 19 mm lange Paarführung sind kosmetisch.
7. Wärme, Spannungsabfall in Bahnen: kein Befund.

## 7. Verbesserungsvorschläge (offen, Nutzerentscheidung; nichts umgesetzt)
- Reserve (Punkt 1): Port-Mindestwert akzeptieren (Ladung endet bei ≈ 1,5 V/Zelle früh, Timer-Ladung bleibt sicher) **oder** weniger Abfall im Ladeweg: dickere Litze/kürzere Adern für Ader 3 und 7 (AWG 26 spart ≈ 13 mV), Ladestrom 60 mA (R3 5k) spart ≈ 27 mV und senkt zugleich die Reserveanforderung, **oder** Firmware wertet STAT HIGH bei Zelle ≥ 4,4 V als „voll“.
- PR1-Schwelle (Punkt 3): R43 33 kΩ statt 30 kΩ → ca. 4,3 V (3,96–4,64 V über VREF-Toleranz); wirkt nur geringfügig, Preis: schwache Ports springen früher auf links. Oder so lassen.
- Hotplug (Punkt 2): RC-Dämpfung hinter der Buchse (z. B. 4,7 µF mit ≈ 1 Ω in Reihe, Summe unter 10 µF) oder Ferritperle; erst am Muster mit Oszilloskop messen, dann entscheiden.
- Doku (Abschnitt 5) berichtigen: D7, 4 mV, VCHG-Grenze, VAMP-Bereich.
- Beim nächsten Layout: D−-Lücke (24,8 mm) und die Länge ohne Paar vermeiden, falls jemals High Speed gewünscht wäre. Bei Full Speed ohne Wirkung.

## 8. Nicht gerechnet / Grenzen
- Keine Messung am Muster. Alle TI-Datenblattwerte außer den in der Doku genannten sind Annahmen (A1–A13).
- TVS-Leckstrom/Standoff von D1/D3 (SMF5.0A, 5,0 V Standoff bei Ports bis 5,5 V): nicht gerechnet.
- Verhalten des BQ25172-Timers bei Unterbrechung, Modul-Bootzeit, Kapazitätsverlust der Kondensatoren bei Temperatur, Streuung der Schottky-Spannung: nicht gerechnet.
- Der Feldlöser rechnet 2D ohne Verluste; Via-Übergänge und die Lücken sind nur über Ersatzfälle abgedeckt.
- Wärme nur als Überschlag, keine Finite-Differenzen-Rechnung, weil alle Bauteile < 15 K bleiben.

## Dateien
`einschalten/` modell.py (Netzliste), lauf.py (alle Szenarien, ≈ 3 min), plot.py, ergebnis.txt, *.json, *.png · `impedanz/` feld.py, geo.py, luecken.py, koplanar.py, lauf.py, ergaenzung.py, breite.py, fs_leitung.py, plot.py, impedanz.png, kurve*.json · `spannungsabfall/` extract.py (liest die Platinen), model.py, run.py, ergebnis.txt · `waerme/` ueberschlag.py, ergebnis.txt.

---

# Entwurf 7 (05.12.2026): Befunde behoben, neu gebaut, neu simuliert

Platinen neu über den Generator gebaut (`pcb/bauen.sh`), Entwurf 6 liegt nur in der Git-Historie. Die Abschnitte 1–8 oben gelten für Entwurf 6 und bleiben unverändert.
Skripte angepasst: `einschalten/modell.py` (neue Parameter: Dämpfungsglieder, R43, VCHG-Vorwiderstand, D5-Vorwiderstand, Bahnwiderstände aus dem neuen Layout, tSW 8 µs) und `lauf.py` (S7 mit Vergleich Entwurf 6/7 und Stecker links), `spannungsabfall/run.py` (R47/R48 als Pfadanfang), `impedanz/fs_leitung.py` (Paar nicht mehr eng gekoppelt). `einschalten/ergebnis.txt`, `*.json`, `*.png` und `spannungsabfall/ergebnis.txt` enthalten jetzt die Werte von Entwurf 7 (Entwurf 6 steht in diesem Dokument oben).
**Neu aus Datenblättern geprüft (ti.com, 05.12.2026, ersetzt Annahmen A7/A12):** TPS2116 (SLVSFG1A): VIN1/VIN2/VOUT/PR1 abs. max. **6 V** (A12 bestätigt), **tSW 8 µs** bei 5 V (RL 10 Ω, CL 10 µF; A7 hatte 25 µs). TPA6130A2 (SLOS488F): VDD 2,5–5,5 V empfohlen, **abs. max. 6,0 V**; SDA/SCL/SD **5-V-tolerant, abs. max. 7 V unabhängig von VDD**, VIH ≥ 1,3 V.

## Änderungen an der Schaltung (alles JLC Basic, Rüstgebühr unverändert)
| Ref | Teil | LCSC | Zweck |
|---|---|---|---|
| C28 (R) / C29 (L) | 4,7 µF 16 V X5R 0603 | C19666 | Hotplug-Dämpfung, in Reihe mit R46/R49, von VBUS_R / VBUS_L nach GND |
| R46 (R) / R49 (L) | 1 Ω 0603 | C22936 | Serienwiderstand der Dämpfung |
| R47 (R) | 10 Ω 0603 | C22859 | zwischen LB1 und BT_VCHG, Tiefpass mit C25 (Spitze am Modul) |
| R48 (R) | 2,2 Ω 0603 | C22939 | in Reihe mit Schottky D5 (VAMP-Spitze unter 6 V) |
| R43 (L) | 33 kΩ 0603 (statt 30 k C22984) | C4216 | PR1-Schwelle 4,0 → 4,3 V |
| R40 (L) → R45 | 10 kΩ | C25804 | nur umbenannt (R40 auf R = CC1 5k1) |
Bahnen: VBUS_R, LADER_VIN, VBAT_LADE (und VBAT auf R bis Q4) nach dem Routing bis 0,6 mm verbreitert (Generator `ladeweg_verbreitern()`, 340 von 391 Stücken R, 254 von 269 L); Ladestrom unverändert 80 mA (R3 3k74).
Kapazität an VBUS_R (nominal, ohne Bias-Verlust): C28 4,7 + C25 1 + C19/C20 2 + C26 1 (auf L) + C1 1 (hinter U8) = 9,7 µF < 10 µF; an VBUS_L: 4,7 + 1 + 1 (C1) = 6,7 µF.
Auslegung der Dämpfung (Vorversuche mit dem Modell): reine Parallel-Dämpfung 4,7 µF/1 Ω senkt die Spitze nur von 6,95 auf 6,83 V (die Quelle mit 0,1 Ω und 2 µH ist ein sehr schwach gedämpfter Kreis); entscheidend ist der Vorwiderstand vor VCHG (4,7 Ω: 6,0 V, 6,8 Ω: 5,4 V, 10 Ω: 4,9 V, 22 Ω: 4,6 V). Ein Zener (5,6 V) als Klemme bringt mit seinem Innenwiderstand nichts (D3 SMF5.0A wirkt ohnehin ab 6,4 V) und wurde verworfen. 6,8 Ω wäre Extended; 10 Ω (Basic) gewählt.

## Vorher / nachher
| Befund | Entwurf 6 | Entwurf 7 |
|---|---|---|
| 1 Hotplug, Maximum über 9 Kabelfälle (Stecker rechts, Spitze am Pin) | J9 6,98 V · **VCHG 6,98 V** · VAMP 6,70 V · U8-VIN1 7,20 V · LADER_VIN 7,21 V | J9 6,58 V · **VCHG 4,94 V** · **VAMP 5,72 V** · U8-VIN1 6,59 V · LADER_VIN 6,59 V |
| 1 Hotplug, Stecker links (J1) | VBUS_L 7,48 V · LADER_VIN 7,10 V | VBUS_L 6,75 V · LADER_VIN 6,45 V |
| 1 Fälle über VCHG-Standardgrenze 5,75 V / über 6,5 V | 7 von 9 / 5 von 9 | **0 von 9 / 0 von 9** (Maximum 4,94 V) |
| 1 Fälle über 6 V (TPS2116 abs. max.) am U8 | 6 von 9 | 3 von 9 (L 1,0 µH/0,1 Ω: 6,16 V; 2,0/0,1: 6,59 V; 2,0/0,2: 6,05 V) |
| 2 PR1-Schwelle (U8 wählt VIN1) | 4,0 V (3,68–4,32 V) | **4,3 V (3,96–4,64 V)**; S4: U8 schaltet bei 1-ms-Rampe nach 40,87 ms (VBUS_R ≈ 4,3 V) |
| 3 Leiterbahnen Ladeweg bei 80 mA | 52,3 mV (J9→J7 12,9 + J6→U8 14,7 + LADER_VIN 0,7 + VBAT_LADE 12,1 + J7→Q4 12,0) | **35,4 mV** (9,0 + 8,2 + 0,6 + 8,7 + 8,8) |
| 3 Lader-Reserve bei 4,75 V Quelle, Zelle 4,5 V | rechts 117 mV / links 154 mV | rechts **134 mV** / links **161 mV** (Schlafschwelle 100 mV, Start 175 mV) |
| 3 Hält der Lader bis Zelle (4,75 V Quelle) | R 4,52 V / L 4,55 V | R **4,53 V** / L **4,56 V**; bei 5,0 V Quelle unverändert Reserve ≥ 267 mV (Zelle 4,6 V) |
| 4 TPA6130A2 I²C, Pull-up 3,0 V bei VAMP 2,66 V | offen | **zulässig** (SDA/SCL 5-V-tolerant, abs. max. 7 V), keine Änderung nötig |
| 5 Eingangsstrom rechts nach dem Einstecken | 127 mA | 127 mA (unverändert, siehe unten) |
| Umschalten U8 (S4): Lader-Unterbrechung beim Zuschalten R / beim Ziehen R | tSW 25 µs (A): 17 µs / 50 µs; bis 10 µs 0 µs / 27 µs | tSW 8 µs (DB): **0 µs** / 15 µs, Ladestrom-Minimum 80 mA (vorher 13 mA bei 25 µs) |
| S5 R ziehen: VAMP < 2,5 V / VCHG < 3,0 V nach | 0,29 ms / 0,17 ms | 0,41 ms / 0,30 ms (C28, R47) |
| S9 Ruheleck VBUS_R an J9 (VSYS an) | 55,7 mV (nach 20 ms, noch nicht eingeschwungen) | 93,6 mV eingeschwungen (Entwurf 6 nachgerechnet: 92,4 mV, d. h. praktisch gleich; der Wert 55,7 mV oben war ein 20-ms-Zwischenstand). VSYS aus: 0 mV. PR1 dabei ≈ 22 mV ≪ 1 V, harmlos |
| Stationär USB rechts (S1, 5,0 V): VCHG / VAMP | 4,974 V / 4,728 V | **4,674 V** / 4,695 V (R47 0,30 V bei 30 mA, R48 ≈ 0,03 V bei 15 mA) |
| USB D+/D− auf R | D+ 107,3 mm (2 Vias), D− 114,2 mm (4 Vias), Δ 6,9 mm = 40 ps, ≈ 19 mm eng gekoppelt | **D+ 129,0 mm (4 Vias), D− 111,4 mm (3 Vias)**, Δ 17,6 mm = 102 ps (0,12 % der Bitzeit), kein enges Paar mehr; GND-Gegenfläche unter D+ 69 %, D− 73 % (vorher 79 / 53 %) |
| FS-Überschwingen am Modul (4-ns-Flanke) | 4,63 V (Referenz ohne Bahn 4,60 V) | 4,61 V mit Guss / 4,76 V ohne Guss (Bahn ≈ 126 mm als Einzelleitung); Laufzeit D+ 0,73 ns = 0,18 der Flanke, weiter elektrisch kurz, **nicht kritisch** |

## Bewertung
- **Hotplug:** Das Modul-VCHG bleibt im ungünstigsten Fall unter 5,0 V (Entwurf 6: bis 7,0 V), die Grenze 5,75 V wird in keinem der 9 Fälle erreicht. Die Dämpfung C28/R46 allein hilft kaum (6,98 → 6,58 V am Netz); der Schutz kommt vom Vorwiderstand R47 mit C25. R48 hält VAMP (U2, abs. max. 6 V) unter 5,72 V.
  **Offen:** TPS2116 (U8) und der Lader-Eingang sehen im Netz VBUS_R weiterhin bis 6,59 V (µs-Spitze, nur bei „A-auf-C-Kabel an stromführendem Port“, Kabel 2 µH/0,1 Ω, 3 von 9 Fällen über 6 V). Weitere Dämpfung ginge nur über mehr Kapazität (USB-Grenze 10 µF erreicht) oder Serienwiderstand im Ladeweg (kostet Lader-Reserve) – nicht umgesetzt. Am Muster mit Oszilloskop messen; eine TVS mit niedrigerer Klemmspannung gibt es für 5-V-Ports nicht (Mindest-Durchbruch 6,4 V).
- **Ladeweg:** Bahnen −17 mV (R) bzw. −7 mV (L-Pfad über VBUS_L, dort nur VBAT_LADE verbreitert). Die Reserve bei 4,75 V und 4,5-V-Zelle steigt nur auf 134 mV (R); den größten Anteil machen Kabel (2 × 14 mV), Port (0,2 Ω, 16 mV), U8/Q4/Akku-Ri aus. Weiter breiter geht nicht (Länge 127 mm auf L/R ist fest, Pad-Zugänge schmal). Firmware-Hinweis STAT HIGH bei Zelle ≥ 4,4 V = „voll“ steht in `PINBELEGUNG.md`.
- **Eingangsstrom 127 mA:** Er besteht aus 80 mA Lader + 30 mA Modul + 15 mA Verstärker + ≈ 2 mA Teiler/Pull-downs und ist Dauerstrom, die Dämpfung ändert ihn nicht (C28 vergrößert nur den Einschaltstoß um 4,7 µF × 5 V ≈ 24 µC, gedämpft durch R46). Ein Sanftanlauf des Laders ist am BQ25172 nicht einstellbar (ISET fest), das Modul braucht VCHG sofort. **Nur dokumentiert:** über 100 mA vor der Aufzählung liegt nur bei Typ-A-Quellen mit strenger Strombegrenzung; USB-Ladeports und Typ-C mit 5k1 liefern das (1,5 A).
- **PR1:** 4,3 V (3,96–4,64 V über VREF-Toleranz); ein 4,75-V-Port wird sicher als „vorhanden“ erkannt (höchste Schwelle 4,64 V), schwache Ports 4,0–4,3 V gehen jetzt an die linke Buchse. 36 k (4,6 V) wurde nicht gewählt, weil die obere Toleranz (4,97 V) einen 4,75-V-Port nicht mehr sicher erfasst.
- **Dokumentation korrigiert:** PINBELEGUNG (D7 → U8; „≈ 4 mV“ nur für U8, Ladeweg ≈ 100 mV; Firmware-Hinweis), SCHALTUNG (VCHG 5,75 V Standard / 6,5 V firmwareabhängig; VAMP 2,66–2,78 V bis ≈ 4,3 V, 5,1 V erst bei 5,4 V Quelle; I²C-Aussage), R40 auf L jetzt **R45** (eindeutig; R40/R41 gibt es nur noch als CC 5k1 auf R).
- **Nicht geprüft/offen:** Bias-/Temperaturverlust von C19666 (16 V X5R, bei 5 V ≈ −30 %: Dämpfung etwas schwächer, USB-Summe damit kleiner); Messung am Muster; BQ25172-Timer bei Unterbrechung; Modul-Bootzeit; Modul-Stromaufnahme aus VCHG (30 mA angenommen, davon hängt der Abfall an R47 ab: 15 mA → 0,15 V, 50 mA → 0,5 V; VCHG-Mindestwert voller Spezifikation 4,75 V, reduzierte 3,1 V, DB Tab. 5-4).
