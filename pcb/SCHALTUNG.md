# Platinen Kopfhörer – Schaltungsbeschreibung (Soll-Netzliste), Stand 05.12.2026 (Entwurf 7, ZWEI Ringplatinen)

> **Entwurf 7 (05.12.2026, Simulationsbefunde von Entwurf 6 behoben, `simulation/ERGEBNISSE.md`):**
> - **Hotplug-Schutz** (Einstecken an stromführendem Port, Spitzen bis 7 V; Modul-VCHG Standard max. 5,75 V, TPS2116 und TPA6130A2 abs. max. 6,0 V):
>   **R:** C28 4,7 µF (C19666) in Reihe mit R46 1 Ω (C22936) von VBUS_R nach GND (RC-Dämpfung hinter J9); **R47 10 Ω (C22859) zwischen LB1 und BT_VCHG**
>   (Tiefpass mit C25 1 µF; Spitze am Modul < 5,0 V, Abfall ≈ 0,3 V bei 30 mA); **R48 2,2 Ω (C22939) in Reihe mit Schottky D5** (VAMP-Spitze unter 6 V, Abfall ≈ 0,18 V bei 80 mA).
>   **L:** C29 4,7 µF + R49 1 Ω von VBUS_L nach GND (hinter J1). Kapazität an VBUS_R/VBUS_L nominal unter 10 µF (USB).
>   Neue Netze: DAEMPF_R/DAEMPF_L (RC-Mittelpunkt), VCHG_LB (LB1 → R47), VBUS_D5 (R48 → D5-Anode). Alle neuen Teile JLC **Basic**.
> - **PR1-Schwelle U8:** R43 30 k → **33 k (C4216)**: Schwelle VBUS_R = 1 V × (33k+10k)/10k = **4,3 V** (3,96…4,64 V über VREF 0,92…1,08 V).
> - **Ladeweg breiter:** VBUS_R, LADER_VIN, VBAT_LADE (und VBAT auf R bis Q4) werden nach dem Routing so breit wie frei (bis 0,6 mm) gemacht
>   (`ladeweg_verbreitern()` im Generator); Ladestrom unverändert 80 mA.
> - **R40 auf L heißt jetzt R45** (Pull-down VBUS_L 10 k); R40/R41 sind damit nur noch die CC-Widerstände 5k1 der Buchse J9 auf R.
> - Datenblatt TPA6130A2 (SLOS488F) geprüft: SDA/SCL **5-V-tolerant** (abs. max. 7 V, unabhängig von VDD; VIH ≥ 1,3 V) → Pull-up 3,0 V an 3V0 bei VAMP 2,66 V ist zulässig, keine Änderung.
> - Datenblatt TPS2116: abs. max. VIN/VOUT/PR1 6 V; tSW (Umschaltzeit) 8 µs bei 5 V (RL 10 Ω, CL 10 µF).

# (Stand Entwurf 6, soweit nicht oben geändert)

> **Entwurf 6 (Nutzer 01.12.2026): zweite USB-C-Buchse rechts für USB-Audio.** Rechts sitzt **J9** (USB-C, HRO
> TYPE-C-31-M-12, C165948) als **Hauptbuchse: Laden + USB-Audio vom PC**; die linke Buchse J1 bleibt als **Reserve (nur
> Laden)**. Lader U5 bleibt auf L. Die MCU-Pinbelegung ist unverändert (kein Pin frei, kein VBUS-Pin).
> - **R:** J9 (VBUS-Pins → Netz **VBUS_R**; CC1/CC2 je 5k1 R40/R41 nach GND; TVS D3 SMF5.0A; A6+B6 = **USB_DP** → U1 Pin 37;
>   A7+B7 = **USB_DN** → U1 Pin 38, ohne Serienwiderstände und ohne USBLC6 – Datenblatt Kap. 4.8.3: nicht nötig). R42 10 k
>   Pull-down VBUS_R. **LB1 (Werk: geschlossen)** VBUS_R → BT_VCHG (U1 Pin 39 + 29), R36 100 k bleibt, neu C25 1 µF nach GND.
>   **Verstärker-Versorgung neu: Netz VAMP** = Schottky-ODER aus VSYS (D4) und VBUS_R (D5), Kathoden an VAMP (B5819W,
>   C8598, Basic); U2 Pin 12/20 und C19/C20 hängen an VAMP, U1 Pin 33 bleibt an VSYS.
> - **L:** J1/R1/R2/D1 bleiben, Netz heißt jetzt **VBUS_L**; Lader-Eingang **LADER_VIN** = Ausgang des Leistungsumschalters
>   **U8 TPS2116DRLR** (C3235557, Extended; Änderung 01.12.2026, ersetzt die Schottky D6/D7): VIN1 = VBUS_R (über Kabelader 7)
>   mit Vorrang, VIN2 = VBUS_L; U5 VIN + C1 dort; R45 10 k Pull-down VBUS_L (Entwurf 7, früher R40). Keine Buchse speist die andere zurück
>   (Rückstromsperre im Chip, siehe Abschnitt U8).
> - **Kabel 7 Adern 1:1** (J6/J7 SM07B-SRSS-TB, C160406, Extended): 1 HP_L, 2 HP_GND, 3 VBAT_LADE, 4 GND, 5 LADER_TS,
>   6 LADER_STAT, **7 VBUS_R** (max. ca. 80 mA Ladestrom).
> - **Verhalten:** Bei gestecktem USB rechts läuft das Modul aus VCHG (Herstellerangabe),
>   VSYS bleibt beim Laden aus (VBAT_IN max. 4,3 V), der Verstärker läuft aus VBUS_R über D5. **Firmware-Update des Moduls über
>   USB geht laut Hersteller NICHT** (nur OTA bzw. UART-Testpads TX/RX/CTS/RTS). LB1 öffnen = Modul wird nicht aus USB versorgt
>   (Rückfall auf das Verhalten von Entwurf 5; D+/D− bleiben am Modul).
> - **Firmware-Hinweis:** kein eigener VBUS-Pin. „USB rechts steckt“ erkennt die MCU daran, dass das Modul lebt (BT_3V3
>   vorhanden → BT_LED0-Pull-up HIGH bzw. UART antwortet), obwohl VSYS_EN = 0 ist. LADER_STAT LOW + Modul tot = Laden über die
>   linke Buchse (wie bisher). Mit VCHG ist das Modul laut Datenblatt Kap. 4.5 immer an; SYS_CTRL (Kap. 4.6, Tab. 3-1 Note 3)
>   wie bisher für den Start aus dem Akku. Nach dem Abziehen von USB rechts muss die MCU VSYS einschalten (wenn VBAT < 4,25 V)
>   und SYS_CTRL pulsen.
> - **Lader-Eingang:** kein Diodenabfall mehr. **U8 allein** hat 37 mΩ typ. / 46 mΩ max. (25 °C, 5 V, 200 mA) = ≈ 3–4 mV bei 80 mA (vorher
>   ≈ 0,3 V über die Schottky-Dioden); der **ganze Ladeweg** (Bahnen, Kabeladern 3 und 7, Q4, Akku-Ri) kostet dagegen ≈ 100 mV (Simulation, Zahlen
>   in `simulation/ERGEBNISSE.md`). Der BQ25172 braucht VIN ≥ VBAT + 0,1…0,175 V (Sleep-Schwelle, bis 4,5 V Akku): damit genügt ein
>   USB-Netzteil ab ≈ 4,7 V zum Halten (zum Starten bei Zelle 4,5 V ≈ 4,75 V; vorher ≈ 5,0 V).

> **Entwurf 5 (Nutzer 29.10.2026):** Schaltung wie Entwurf 4 (= Entwurf 2 + Basic-C4/C23), dazu **drei weitere Tasten
> auf R**: SW3 „−“ (leiser), SW4 „+“ (lauter), SW5 „QUELLE“ (PC ↔ Handy), alle ALPS SKRTLAE010 (C110293) wie SW1. Die
> MCU hatte nur noch PD4 (A7) frei → **Widerstandsleiter an PD4**: R37 10 kΩ Pull-up an 3V0; SW3 direkt nach GND (0 V),
> SW4 über R38 10 kΩ nach GND (1,50 V), SW5 über R39 33 kΩ (C4216, Basic) nach GND (2,30 V), Ruhe 3,0 V; C24 100 nF
> an PD4 gegen GND (Entprellung). Netze TASTEN_ADC, TASTE_PLUS_R, TASTE_QUELLE_R. SW1 (PD0) und SW2 (PC7) bleiben
> digital mit EXTI zum Wecken. Schwellen/Firmware: PINBELEGUNG.md. Layout: Ringplatinen 2 Lagen (LAYOUT-PLAN.md).

> Stand 29.10.2026 (nach Nutzer-Entscheidung): Aufteilung wie unten (Entwurf 2). C4 = C1588, C23 = C1622 (Basic,
> gleiche Werte). Die Variante mit Versorgung auf L und 12-poligem Kabel (Entwurf 3) ist verworfen, Stand im Archiv.

## Aufteilung auf zwei Platinen (29.10.2026, vom Nutzer bestätigt)

| Platine | Muschel | Inhalt |
|---|---|---|
| **L** | links (Ladeteil) | USB-C J1 (Reserve, nur Laden), CC-Widerstände R1/R2, TVS D1, Pull-down R45, Umschalter U8 TPS2116 mit R43/R44/C26/C27, Dämpfung C29/R49, NiMH-Lader U5 BQ25172 mit R3/R4/R5 (ISET/VSET/TMR), C1/C2, TS-Ersatz LB7/R32, Treiber-L-Stecker J5, Kabelstecker **J6** (7-pol.) |
| **R** | rechts (Hauptteil) | BT1058 U1 (Handlötung), MCU U3, Verstärker U2, LDO U4, Lastschalter U6, Verpolschutz Q4, Akku J2, NTC J3, Treiber-R-Stecker J4, **USB-C J9** mit R40/R41/R42/D3, Dämpfung C28/R46, LB1 + R47, C25, R48, Schottky D4/D5, SW1–SW5, RGB-LED D2 + Q1–Q3, Testpads, Audio-Abgriff, Kabelstecker **J7** (7-pol.), Option U.FL **J8** (DNP) |

**Kabel durch den Bügel, 7 Adern, JST SH 1,0 mm (SM07B-SRSS-TB, C160406) auf beiden Seiten, 1:1** – Belegung und
Prüfung: `ausgabe/kabel_belegung.md` (vom Kabel-Wächter erzeugt): 1 HP_L, 2 HP_GND, 3 VBAT_LADE (L) → VBAT (R, hinter
Q4), 4 GND, 5 LADER_TS (NTC auf R → TS auf L), 6 LADER_STAT (Lader → MCU PD3, Pull-up R6 auf R), 7 VBUS_R (R: J9 → L: U8 VIN1/MODE, Teiler R43).

**Entfallen (seit Entwurf 2/5):** U7 USBLC6, R33/R34 22 Ω, LB2/LB3 (D+/D−; die Datenleitungen gehen jetzt direkt von J9
an das Modul), LB6 (Lader abklemmbar), VBUS-Teiler R11/R12 (kein VBUS-Pin an der MCU). **LB1** gibt es seit Entwurf 6 wieder
(R, VBUS_R → BT_VCHG, Werk geschlossen). Linke Buchse J1: D+/D− offen.

**Modul-Eingänge VCHG/USB (Entwurf 6):** Datenblatt Tab. 3-1, Pin 29: „If using internal charger or no charger, connect
VCHG_SENSE direct to VCHG.“ → 29 an 39 (Netz BT_VCHG). BT_VCHG hängt über **LB1** an VBUS_R. VCHG ist Weckquelle (DB 4.5:
Neustart durch „connection of VCHG“), das Modul läuft mit USB aus VCHG (Herstellerangabe). R36 100 kΩ nach GND hält VCHG
bei offener LB1 bzw. ohne Stecker auf 0 V (zulässig −0,4 … 5,75 V Standard, 6,5 V nur je nach Firmware, DB Tab. 5-1/5-4; Kap. 4.8.3 nennt 6,5 V dauernd und 7,0 V Transienten); C25 1 µF puffert nahe Pin 39. USB_DP/USB_DN (Pin
37/38) gehen direkt an J9 (Pull-up 1,5 kΩ und ESD intern, DB 4.8.3). BT_3V3 (Pin 31) liegt bei gestecktem USB bei 3,2–3,4 V (Note 7, VCHG) –
die 3,4-V-Grenze zur MCU (PINBELEGUNG.md) gilt wieder. Modul-Firmware-Update nur über die UART-Testpads (TX/RX/CTS/RTS,
TP6–TP9), **nicht über USB** (Feasycom). MCU-Pin PD4 → Testpad TP12.

**Option externe Antenne (Nachtrag 29.10.2026):** Modul-Pin 51 RF_OUT → 50-Ω-Koplanarleitung (2 Lagen 1,24/0,2 mm, 4
Lagen 0,38/0,2 mm, Berechnung in `generator/kopfhoerer_layout.py`) → U.FL **J8** (Hirose U.FL-R-SMT-1(80), C88374), ab
Werk **nicht bestückt** (DNP, nicht in JLC-BOM/CPL, als Option in `handloeten.csv`). Onboard-Antenne bleibt Standard.
**Umschalten erfordert laut Datenblatt (Note 9) das Umsetzen eines 0-Ω-Widerstands AUF dem Modul oder ein
vorkonfiguriertes Modul von Feasycom** – ohne Umbau ist Pin 51 intern nicht verbunden („empty feet“), die Leitung ist dann
eine wirkungslose offene Stichleitung. Der Antennen-Sperrbereich (Y ≥ 27,6) bleibt frei.

Die Abschnitte unten beschreiben die Schaltung im Detail; wo sie noch J1/U5/U7/LB… im Zusammenhang einer Platine
nennen, gilt die Aufteilung oben (verbindlich sind `SOLL_NETZE_JE` und `KABEL` im Generator).

---


Grundlage für den Schaltplan-Generator. Bauteile mit LCSC-Nummern: `bauteile.md`. Konzept: `KONZEPT.md`.
Alle Werte vorläufig, bis Datenblatt-Referenzschaltungen abgeglichen sind (markiert mit „DB prüfen“).

## Versorgungsnetze

| Netz | Quelle | Verbraucher |
|---|---|---|
| VBUS_L (L) | USB-C J1 (5 V, Reserve) | TVS D1, R45 10 k, C29/R49 (Dämpfung), C27 1 µF, U8 VIN2 (Pin 6) |
| VBUS_R (R, über Kabelader 7 auch auf L) | USB-C J9 (5 V, Hauptbuchse) | TVS D3, R42 10 k, LB1 → Modul VCHG, Schottky D5 → VAMP, Kabel J7 Pin 7 → L: U8 VIN1 (Pin 3) + MODE (Pin 5), R43/C26 |
| LADER_VIN (L) | U8 VOUT (Pin 2 + 7), U8 allein ≈ 3–4 mV Abfall bei 80 mA | Lader U5 VIN + C1 (1 µF = COUT von U8), TP13 |
| UM_PR1 (L) | Teiler R43 33 k (VBUS_R) / R44 10 k (GND) | U8 PR1 (Pin 4) |
| VAMP (R) | D4 (aus VSYS) und D5 (aus VBUS_D5 = VBUS_R über R48 2,2 Ω), ≈ 0,3 V (Schottky) + ≤ 0,18 V (R48) Abfall | Verstärker U2 (Pin 12, 20) + C19/C20 |
| VBAT | Akku 3× NiMH AAA über J2 (3,0–4,5 V) **und Verpolschutz Q4** (Nachtrag 28.10.2026) | Lader U5 OUT, Lastschalter U6 VIN, LDO U4 IN, Teiler R_BA → MCU (Akkuspannung) |
| VSYS | Lastschalter U6 VOUT (nur an, wenn MCU es erlaubt: kein Laden UND VBAT < 4,25 V) | Modul U1 VBAT_IN (Pin 33), Schottky D4 → VAMP |
| 3V0 | LDO U4 (TPS7A02 3,0 V, immer an) | MCU U3, I²C-Pull-ups, Tasten-Pull-ups, Audio-Erkennung (Arbeitspunkt) |
| BT_3V3 | Modul U1 Pin 31 VDD_USB/3.3V_OUT (2,8–3,0 V aus VBAT_IN, 3,2–3,4 V bei VCHG; nur da, wenn das Modul läuft) | Modul VDD_IO (Pin 36), LED0-Pull-up (Entwurf 2: keine Rückspeisung aus 3V0) |
| GND | – | alles; Kopfhörermasse über eigene Leitung zum Verstärker-Massepin (Sternpunkt) |

## Verpolschutz Akku (Vorgabe)
- Q4 AO3401A (C15127, Basic) zwischen J2 (+, Netz BAT_RAW) und VBAT: Drain = BAT_RAW, Source = VBAT, Gate über 10 kΩ an GND.
  Richtig gepolt: MOSFET leitet in beide Richtungen (Laden geht). Ganz verpolt (alle 3 Zellen falsch): MOSFET sperrt, nichts bekommt Spannung.
- Eine einzelne verkehrt eingelegte Zelle: Akku zeigt nur ~1,2 V statt 3,6 V → harmlos, MCU startet nicht / meldet „leer“, Laden wird verweigert (Spannung zu niedrig für 3 Zellen → MCU prüft < 2,5 V).
- Mechanisch im gedruckten Zellenhalter: Plus-Kontakt vertieft (ringförmiger Kragen), damit ein flaches Minus-Ende ihn nicht berührt; „+“/„−“ eingeprägt.

## Bauteile und Anschlüsse

### J9 USB-C rechts (HRO TYPE-C-31-M-12, C165948) – Hauptbuchse, Laden + USB-Audio
- VBUS (A4/A9/B4/B9) → VBUS_R. GND (A1/A12/B1/B12) + Schirm → GND.
- CC1 → R40 5,1 k → GND; CC2 → R41 5,1 k → GND (nur Senke, 5 V). D3 SMF5.0A (C193402) VBUS_R → GND, R42 10 k VBUS_R → GND.
- D+ (A6/B6) → USB_DP → U1 Pin 37; D− (A7/B7) → USB_DN → U1 Pin 38; keine Serienwiderstände, kein USBLC6 (DB 4.8.3).
- VBUS_R → LB1 (**geschlossen**) → R47 10 Ω → BT_VCHG; → R48 2,2 Ω → D5 → VAMP; C28 4,7 µF + R46 1 Ω nach GND (Hotplug-Dämpfung); → J7 Pin 7 → Kabel → L (U8 VIN1).

### J1 USB-C links (gleiches Teil) – Reserve, nur Laden
- VBUS → VBUS_L, GND/Schirm → GND, CC1/CC2 je 5,1 k (R1/R2), D+/D− offen, D1 SMF5.0A, R45 10 k Pull-down (Entwurf 7: früher R40), C29 4,7 µF + R49 1 Ω Dämpfung.
- VBUS_L → U8 VIN2 (Pin 6) + C27 1 µF; VBUS_R (Kabel Pin 7) → U8 VIN1 (Pin 3) + MODE (Pin 5) + C26 1 µF + R43. Siehe U8.

### U8 Leistungsumschalter TI TPS2116DRLR (C3235557, SOT-583 DRL, Extended) – DB SLVSFG1A geprüft (ti.com, Mai 2021, Rev. A)
| Pin | Name | Netz | Begründung (Datenblatt) |
|---|---|---|---|
| 1 | GND | GND | Tab. 5-1 |
| 2, 7 | VOUT | LADER_VIN (U5 VIN, C1, TP13) | Tab. 5-1: beide Pins Ausgang; COUT ≥ 0,1 µF (7.3.2), C1 = 1 µF |
| 3 | VIN1 | VBUS_R (Kabelader 7; C26 1 µF, Abschn. 9 „CIN 1 µF“) | Vorrangkanal |
| 4 | PR1 | UM_PR1 = Teiler R43 33 k (von VIN1) / R44 10 k (nach GND) | 7.6.1.1: „Schwelle über Widerstandsteiler von VIN1 nach PR1“; VREF 0,92 / 1,0 / 1,08 V (Tab. 6.5) |
| 5 | MODE | VBUS_R (= VIN1) | Tab. 5-1/7.3.1: „MODE an VIN1 = Prioritätsbetrieb“ |
| 6 | VIN2 | VBUS_L (C27 1 µF) | Ersatzkanal |
| 8 | ST | offen (NC-Marke) | offener Drain, Ausgang zeigt nur an, ob VIN1 benutzt wird (7.3.3); Lader auf L braucht es nicht |
Wahrheitstabelle 7.3.1: PR1 > VREF → VOUT = VIN1; PR1 < VREF und VIN2 ≥ 1,6 V → VOUT = VIN2; bei MODE ≤ 0,35 V (VIN1 = 0) gilt der
höhere Eingang. Schwelle: VBUS_R × 10 k/(33 k + 10 k) = 1 V → **4,3 V** (3,96…4,64 V über VREF-Toleranz; die Teilerwiderstände ±1 %).
Fälle: nur L (VBUS_R = 0): VIN2 → VOUT, VIN1-Kanal gesperrt, Rückstrom nach VBUS_R/Kabel durch den Chip gesperrt (IREV 0,001 µA typ.);
nur R: PR1 ≈ 1,2 V bei 4,75 V → VIN1; beide: VBUS_R hat Vorrang, VIN2-Kanal aus, keine Rückspeisung (RCB 42 mV, 7.3.4);
keine: VOUT stromlos, Lader aus, STAT hochohmig. Umschalten ist break-before-make (tSW; C1 puffert, Soft-Start nur bei VOUT < 1 V).
R44 zieht VBUS_R ohne Kabel/Netzteil auf GND (40 k im Teiler, ≈ 0,125 mA bei 5 V). Ausweichlösung, falls C3235557 nicht lieferbar:
zwei P-MOSFET AO3401A (C15127, Basic) kreuzgekoppelt (Drain VBUS_L/VBUS_R, Source LADER_VIN, Gate je an die andere Buchse) plus
100 k Pull-down VBUS_R – nicht umgesetzt und nicht nachgerechnet (TPS2116 ist mit C3235557, 51566 Stk. am 01.12.2026, bestückbar).

### U5 Lader NiMH 3 Zellen (TI BQ25172DSGR, C5189434) – DB prüfen (SLUSDY5)
- VIN ← LADER_VIN (Ausgang des Umschalters U8, + 1 µF), OUT → VBAT_LADE (+ 1 µF) → Kabel Ader 3 → VBAT.
- ISET: Widerstand für **80 mA** (0,1 C).
- VSET: Widerstand für **3 Zellen NiMH**.
- TMR: Kondensator/Widerstand für **~16 h** Sicherheitstimer.
- TS ← NTC 10 k an den Zellen über J3 (2-polig) + Netzwerk laut DB.
- STAT (Open Drain) → MCU GPIO (Pull-up 3V0) – „lädt“.

### Q4 Verpolschutz Akku (Nachtrag User 28.10.2026)
- P-MOSFET **AO3401A (C15127, Basic)** zwischen J2 und VBAT: Drain = J2 Pin 1 (+, Netz **BAT_RAW**), Source = **VBAT**,
  Gate über **R35 10 kΩ** an GND (Netz BAT_GATE).
- Richtig gepolt: Bodydiode leitet zuerst, dann V_GS = −VBAT (−3,0 … −4,5 V) → Kanal leitet in **beide Richtungen**
  (Laden über den BQ25172 geht weiter), R_DS(on) ≈ 60 mΩ.
- Verpolt: Gate (GND) liegt positiv gegenüber der Source → Kanal sperrt, Bodydiode sperrt ebenfalls.
- Keine Gate-Zener nötig: |V_GS| ≤ 5,1 V (Lader-OVP) < ±12 V zulässig (AO3401A-Datenblatt).
- VBAT-Teiler R9/R10, LDO, Lastschalter, Lader-OUT und LED-Anode hängen **hinter** Q4 an VBAT; NTC/TS-Weg (J3) ist
  davon unabhängig. Siebdruck „+“/„−“ an J2.

### U6 Lastschalter (TI TPS22917DBVR, C2681320)
- VIN ← VBAT, VOUT → VSYS, ON ← MCU GPIO (Pull-down 100 k → aus beim Start), CT/QOD laut DB.

### U4 LDO 3,0 V (TI TPS7A0230PDBVR, C3747031)
- IN ← VBAT (1 µF), EN ← VBAT, OUT → 3V0 (1 µF).

### U1 BT-Modul Feasycom FSC-BT1058 (kein LCSC-Teil → bei JLC nicht bestücken, Handlötung)
- GND 1, 22, 32, 50, 52 → GND.
- 33 VBAT_IN ← VSYS (10 µF + 100 nF).
- 36 VDD_IO ← BT_3V3 (Pin 31, Entwurf 2) mit 100 nF (DB 4.4).
- 35 1.8V_OUT → 1 µF nach GND (DB-Referenzschaltung prüfen).
- 31 VDD_USB/3.3V_OUT → BT_3V3: 1 µF + Testpad; speist nur VDD_IO und den LED0-Pull-up (max. 50 mA laut DB).
- 39 VCHG ← LB1 (**geschlossen**) ← VBUS_R (R36 100 k + C25 1 µF nach GND); 29 VCHG_SENSE → direkt an VCHG (DB: „If using internal charger or no charger, connect VCHG_SENSE direct to VCHG“); 30 CHG_EXT offen.
- 34 SYS_CTRL ← MCU GPIO über 1 k, 100 k Pull-down (DB 4.6: kein interner Pull). LB4 (Notweg) in Entwurf 2 GESTRICHEN.
- 8 RESET → nur Testpad (internes starkes Pull-up auf VDD_IO; MCU-Pins reichen nicht, Hard-Reset über U6).
- 13 BT_TX → MCU RX; 14 BT_RX ← MCU TX (je **1 kΩ** in Reihe: begrenzt Injektion/Rückspeisung); 15 CTS / 16 RTS → Testpads.
- 17 LED0 → MCU-Eingang PC6 (5-V-tolerant), Pull-up 100 k an BT_3V3 (modulseitig).
- 46 SPK_RN, 47 SPK_RP, 48 SPK_LN, 49 SPK_LP → Verstärker-Eingänge (über je 1 µF, siehe U2). SPK_LP zusätzlich → Audio-Erkennung (47 nF, 2 × 1 MΩ Arbeitspunkt, 1 MΩ Reihe → MCU-ADC AUDIO_DET).
- 37 USB_DP, 38 USB_DN ← J9 (direkt). 51 RF_OUT → nur J8 (DNP, On-Board-Antenne bleibt Standard). Antennenbereich: Keep-out auf allen Lagen.
- übrige PIOs/MIC-Pins offen.

### U2 Kopfhörerverstärker (TI TPA6130A2RTJR, C130046; Alternative TPA6132A2 C69901 nur 23 Stk. Lager) – DB prüfen
- Versorgung (Pin 12, 20) ← **VAMP** (2,5–5,5 V; Schottky-ODER aus VSYS und VBUS_R über R48; gerechnet 2,66–2,78 V bei leerem Akku bis ≈ 4,3 V an 5-V-Port, 5,1 V erst bei ≈ 5,4 V Quelle), je 1 µF; Ladungspumpen-Kondensatoren laut DB.
- Eingänge LEFTINP/LEFTINM ← SPK_LP/SPK_LN, RIGHTINP/RIGHTINM ← SPK_RP/SPK_RN, je 1 µF in Reihe.
- I²C SDA/SCL ← MCU (Pull-ups 4,7 k an 3V0; I²C-Pegel 3,0 V; DB SLOS488F: SDA/SCL 5-V-tolerant, abs. max. 7 V, unabhängig von VDD → zulässig).
- SD (Shutdown) ← MCU GPIO.
- HPLEFT → J5 (Kabel zum linken Treiber), HPRIGHT → J4 (rechter Treiber); Masserückleitung beider Treiber auf eigenem Netz HP_GND zum Verstärker-Massepin.

### U3 Mikrocontroller (WCH CH32V003F4P6, C5187096)
- VDD ← 3V0 (100 nF + 1 µF).
- USART1: PD5 TX → Modul BT_RX, PD6 RX ← Modul BT_TX.
- I²C: PC1 SDA, PC2 SCL → U2.
- ADC: VBAT-Teiler (1 M / 1 M + 100 nF); kein VBUS-Teiler (Pin-Mangel).
- GPIO: SW1 PLAY (Pull-up, Wecken), SW2 Pair-Taste (Pull-up, Wecken), Tastenleiter SW3/SW4/SW5 an PD4 (ADC A7), U6 ON, U2 SD, Modul SYS_CTRL, Lader STAT, Modul LED0 (Eingang), LED Rot/Grün/Blau per PWM (TIM1, Gates Q1–Q3), ADC VBAT/VBUS/AUDIO_DET. Alle 18 I/O belegt (Modul-RESET nur Testpad). Belegung: `PINBELEGUNG.md`.
- PD1 SWIO → Testpad (Programmierung mit WCH-LinkE), + Testpads 3V0/GND.
- Pinbelegung im Generator festlegen (Alternativfunktionen laut CH32V003-Datenblatt).

### Bedienteile
- **Fünf Tasten, USB-C J9 und LED an der Unterkante von R**, Betätigung nach −Z, von hinten nach vorn: SW3 „−“, SW1 „PLAY“,
  SW4 „+“, **J9 USB-C**, SW5 „QUELLE“, LED D2, SW2 „PAIR“ – Lagen in `ausgabe/mechanik_schnittstelle.json`.
- SW1 ALPS SKRTLAE010 (C110293), PLAY: kurz Play/Pause, lang 2 s Ein/Aus; PD0 mit Pull-up R21 100 k (EXTI0, Wecken).
- SW3/SW4/SW5 ALPS SKRTLAE010 (C110293) an der Tastenleiter PD4 (siehe Kasten oben).
- D2 RGB-LED **MHS110CRGBCT (C397052, seitlich abstrahlend, Entwurf 2)** statt XL-1615RGBC-RF – Platine steht senkrecht, LED-Loch an der Unterkante; gemeinsame Anode **an VBAT** (bei 3,0 V leuchten Grün/Blau nicht sicher; an VBAT auch beim Laden aktiv, wenn VSYS aus ist). Jede Kathode über Vorwiderstand (Rot 330 Ω, Grün/Blau 150 Ω → ca. 5 mA bei 3,6 V, gedimmt per PWM; Formeln im Generator) und N-MOSFET Q1–Q3 (2N7002) nach GND; Gates an MCU-GPIOs.
- Modul-LED0 (Pin 17) → MCU-Eingang mit Pull-up 100 k an 3V0 (Open Drain, Spannungsfestigkeit unbekannt → nur 3V0). Die MCU spiegelt den BT-Status auf Blau und kennt dadurch auch Koppeln/Verbunden.
- **SW2 Pair-Taste** (Vorgabe), Panasonic EVQP7J01P (C2828254), seitlich, **versenkt** im Gehäuse. → MCU-GPIO (Pull-up). Kurz = Koppelmodus (neues Gerät koppeln, belegt den nächsten Platz: Platz 1 PC, Platz 2 Handy), 5 s halten = gespeicherte Kopplungen löschen.

### Steckverbinder
| Ref | Zweck | Teil |
|---|---|---|
| J2 | Akku (3×AAA-Halter mit Kabel) | JST PH 2-pol. liegend S2B-PH-SM4-TB (C295747) |
| J3 | NTC an den Zellen | JST SH 2-pol. SM02B-SRSS-TB (C160402) |
| J4 | Treiber rechts | JST SH 2-pol. (C160402) |
| J5 | Kabel zum linken Treiber | JST SH 2-pol. (C160402) |
| J6 / J7 | Kabel L <-> R (7 Adern) | JST SH 7-pol. SM07B-SRSS-TB (C160406, Extended) |
| J9 | USB-C rechts | HRO TYPE-C-31-M-12 (C165948) |

### Lötbrücken (Nutzerregel: Werk-AN = geschlossene Lötbrücke)
| Ref | Werkseinstellung | Zweck |
|---|---|---|
| LB1 (R) | geschlossen | VBUS_R → Modul VCHG (Modul läuft bei gestecktem USB aus VCHG); offen = Rückfall auf Entwurf 5 |
| ~~LB2, LB3, LB4, LB6~~ | – | entfallen |
| LB7 (L) | offen | 10-k-Ersatz an TS, nur schließen, wenn kein NTC angeschlossen ist |

## Firmware-Logik (MCU, später)
- Tasten (Entwurf 5): PLAY kurz = Play/Pause, lang 2 s = Ein/Aus (SYS_CTRL-Impuls + U6); „+“/„−“ = Lautstärke (AT-Befehl ans Modul bzw. AVRCP); QUELLE = Quelle wechseln (AT: PAUSE → A2DPDISC → A2DPCONN=<MAC>).
- USB links (nur Laden): LADER_STAT LOW + Modul tot → U6 aus, Laden. USB rechts: Modul lebt (BT_3V3/LED0/UART) bei VSYS_EN = 0 →
  VSYS aus lassen, Verstärker läuft aus VBUS_R; nach Abziehen VSYS einschalten (VBAT < 4,25 V) und SYS_CTRL pulsen. Alkali-Prüfung (Ruhespannung > 4,35 V → nicht laden, rot flackern).
- Akku-Schwellen: 3,45 V rot langsam, 3,30 V rot schnell, 3,00 V Abschalten (Hysterese 0,1 V, gemittelt).
- VSYS nur einschalten, wenn VBAT < 4,25 V (frisch geladene Zellen kurz über 4,3 V!).
- **Stromsparen / Auto-Aus** (User 28.10.2026): Stufe 1: Pause/Stille > 10 s → Verstärker U2 aus (spart ~4 mA, sofort wieder an bei Ton);
  Stufe 2: Stille > 15 min ODER nicht verbunden > 5 min → Kopfhörer ganz aus (wie Ein/Aus-Taste), Wiedereinschalten mit langem Tastendruck.
  Zeiten einstellbar. Erkennung: Wiedergabestatus per AT-Befehl (falls vorhanden) und zusätzlich Hardware-Abgriff AUDIO_DET
  (SPK_LP → 47 nF → MCU-ADC, Vorspannung 2× 1 MΩ, Schutzwiderstand 1 MΩ) – MCU misst Signalaktivität.
