# Bauteile Platinen L + R (Recherche 28.10.2026, Nachtrag 29.10.2026, JLCPCB-Teile-API; Entwurf 5: + SW3–SW5, R37–R39, C24; Entwurf 6, 01.12.2026: + USB-C J9 rechts, Schottky, 7-pol. Kabel)

**Entwurf 7 (05.12.2026, JLC-Teilesuche 05.12.2026, alle Basic):** R: C28 4,7 µF 16 V X5R 0603 **C19666** (CL10A475KO8NNNC, 2,69 Mio. Stk.), R46 1 Ω **C22936** (0603WAF100KT5E, 310161 Stk.),
R47 10 Ω **C22859** (0603WAF100JT5E, 4,91 Mio. Stk.), R48 2,2 Ω **C22939** (0603WAF220KT5E, 145013 Stk.); L: C29 4,7 µF C19666, R49 1 Ω C22936, **R43 jetzt 33 k C4216**
(0603WAF3302T5E, 2,33 Mio. Stk.; war 30 k C22984), **R40 (L) heißt R45** (Pull-down VBUS_L 10 k). Positionen L 19 → 21 (Sorten 13 → 15), R 77 → 81 (30 → 34); Extended-Rüstgebühr unverändert 57 USD.

Seit 29.10.2026 zwei Platinen (Aufteilung: SCHALTUNG.md). **Entfallen:** U7 USBLC6, D+/D−-Widerstände, LB2/LB3/LB6,
VBUS-Teiler. **Neu (29.10.2026):** J6/J7 Kabelstecker, R36 (VCHG-Pull-down), J8 U.FL-Option (DNP).
**Neu in Entwurf 6 (01.12.2026, Teilesuche JLC 01.12.2026):** J9 (USB-C rechts), R40/R41 (CC), D3 (TVS), R42 (Pull-down VBUS_R),
LB1 (Lötbrücke, Werk geschlossen), C25, D4/D5 (Schottky B5819W für VAMP) auf R; R40 (Pull-down VBUS_L) auf L; **Änderung 01.12.2026 (L):** D6/D7 (Schottky) ersetzt durch den Leistungsumschalter U8 TPS2116DRLR (C3235557) mit R43 30 k, R44 10 k, C26/C27 1 µF; J6/J7 jetzt 7-polig (SM07B-SRSS-TB, C160406).
**Bestückungszahl (JLC-Positionen / Sorten):** L 13 → 19 Positionen (11 → 13 Sorten: + TPS2116 Extended und 30 k Basic; B5819W entfällt auf L; zuvor 16 Positionen/12 Sorten mit D6/D7), R 69 → 77 Positionen (26 → 30 Sorten: + B5819W und 5,1 k Basic, + USB-C und TVS Extended); J6/J7 SM06B → SM07B (Extended bleibt Extended). Bauteile im Schaltplan (ohne PWR_FLAG): L 18 → 24 (mit U8, R43, R44, C26, C27, ohne D6/D7), R 84 → 93.
**Sparmaßnahme (Nutzer 29.10.2026):** C4 1 nF = **C1588** (Samsung CL10B102KB8NNNC), C23 47 nF = **C1622** (Samsung
CL10B473KB8NNNC), beide 50 V X7R 0603 **Basic** statt YAGEO Extended. Die Variante „Versorgung auf L, 12-poliges Kabel“
(Entwurf 3) wurde verworfen – Stand in `archiv/entwurf3-12pol-kabel/`.

Datenblätter: https://www.lcsc.com/datasheet/<C-Nr>.pdf · Lager = JLC-Bestückungslager zum Recherchezeitpunkt.

| Ref | Funktion | Teil | LCSC | JLC | Lager | Preis $ | Bemerkung |
|---|---|---|---|---|---|---|---|
| U1 | BT-Modul | Feasycom FSC-BT1058 | – | – | – | 13,90 | feasystore.com, Handlötung |
| U2 | KH-Verstärker | TI TPA6130A2RTJR (QFN-20 4×4, I²C) | C130046 | Ext. | 4215 | 1,02 | 4 mA Betrieb, 0,4 µA aus. Alternative TPA6132A2 C69901 (nur 23 Stk.), braucht 4× 1 µF Eingangs-C, G = −6 dB |
| U3 | MCU | WCH CH32V003F4P6 (TSSOP-20) | C5187096 | Ext. | 26750 | 0,31 | 2,7–5,5 V, Standby 7,6 µA, Programmierer WCH-LinkE nötig. Alt.: PY32F002A C5292059 |
| U4 | LDO 3,0 V | TI TPS7A0230PDBVR | C3747031 | Ext. | 30477 | 0,32 | 25 nA Ruhestrom, Dropout 205 mV |
| U5 | NiMH-Lader | TI BQ25172DSGR (WSON-8 2×2) | C5189434 | Ext. | 2589 | 1,37 | 1–6 Zellen, ISET 10–800 mA, Timer 4–22 h, TS/NTC, OVP 1,7 V/Zelle, **kein −ΔV** (C/10 + Timer). Alt.: CN3085 C93054 |
| U6 | Lastschalter | TI TPS22917DBVR | C2681320 | Ext. | 35818 | 0,37 | 1–5,5 V, 80 mΩ |
| ~~U7~~ | ~~ESD USB-Daten~~ | entfällt (Entwurf 2) | – | – | – | – | |
| D1 (L), D3 (R) | TVS VBUS_L / VBUS_R | SMF5.0A (MDD) | C193402 | Ext. | 498268 | 0,03 | |
| D4, D5 (R) | Schottky-ODER: VAMP (aus VSYS und VBUS_R) | B5819W SL (CJ), 1 A 40 V, SOD-123 | **C8598** | **Basic** | 2064835 | 0,024 | JLC-Teilesuche 01.12.2026; Kathode = Pad 1; ≈ 0,3 V Abfall. Ersatz (nicht geprüft): gleichwertige 1-A-Schottky SOD-123 (D6/D7 auf L entfallen) |
| U8 (L) | Leistungsumschalter Lader-Eingang: Vorrang VBUS_R (VIN1), sonst VBUS_L (VIN2), Rückstromsperre | TI TPS2116DRLR (SOT-583 DRL, 1,6–5,5 V, 37 mΩ typ./46 mΩ max., 2,5 A) | **C3235557** | Ext. | 51566 (JLC-Teilesuche 01.12.2026) | 0,38 (1 Stk.) | Datenblatt SLVSFG1A; Beschaltung SCHALTUNG.md Abschnitt U8; PR1-Schwelle 4,0 V. Kein pinkompatibler Ersatz |
| R43 (L) | PR1-Teiler oben (VBUS_R → PR1), Schwelle 4,3 V | 33 kΩ 0603 0603WAF3302T5E | C4216 | Basic | 2330736 | 0,0018 | JLC-Teilesuche 05.12.2026 (Entwurf 7; vorher 30 k C22984 = 4,0 V) |
| R44 (L) | PR1-Teiler unten (PR1 → GND) | 10 kΩ 0603 | C25804 | Basic | – | – | |
| C26, C27 (L) | VIN1/VIN2-Eingangskondensator U8 | 1 µF 0603 | C15849 | Basic | – | – | Datenblatt Abschn. 9: CIN 1 µF; COUT = C1 |
| D2 | RGB-LED gem. Anode | XINGLIGHT XL-1615RGBC-RF | C965840 | Ext. | 107323 | 0,02 | Uf R 1,8–2,4 / G,B 2,6–3,4 V → **Anode an VBAT**, Kathoden über N-MOSFET |
| Q1–Q3 | LED-Schalter | 2N7002 (SOT-23) | C8545 (zu prüfen) | Basic? | – | – | Gates an MCU |
| NTC | an den Zellen | Murata NCP18XH103F03RB 0603 | C13564 | Ext. | 190758 | 0,05 | auf kleiner Kabelplatine oder bedrahteter NTC am Akkuhalter |
| J1 (L), J9 (R) | USB-C: L Reserve (nur Laden), R Hauptbuchse (Laden + USB-Audio) | HRO TYPE-C-31-M-12 | C165948 | Ext. | 294293 | 0,19 | Alt. C2765186; auf R zusätzlich R40/R41 5,1 k (CC), R42 10 k, auf L R1/R2 5,1 k, R45 10 k |
| J2 | Akku | JST S2B-PH-SM4-TB | C295747 | Ext. | 14606 | 0,22 | 3×AAA-Halter mit Kabel |
| J3–J5 | NTC (R) / Treiber R (R) / Treiber L (L) | JST SM02B-SRSS-TB | C160402 | Ext. | 77356 | 0,13 | |
| J6, J7 | Kabel L <-> R durch den Bügel (7 Adern, 1:1) | JST SM07B-SRSS-TB(LF)(SN) | **C160406** | Ext. | 21124 | 0,44 | JLC-Teilesuche 01.12.2026 (ersetzt SM06B C160405); Gegenstecker SHR-07V-S + SSH-003T-P0.2 (nicht JLC) |
| J8 | Option externe Antenne (DNP) | Hirose U.FL-R-SMT-1(80) | C88374 | Ext. | 104026 | 0,12 | ab Werk nicht bestückt; Modul-Umbau nötig (DB Note 9) |
| R36 | VCHG-Pull-down | 100 kΩ 0603 | C25803 | Basic | – | – | bleibt; VCHG hängt über LB1 (Werk geschlossen) an VBUS_R |
| C25 | VCHG-Puffer (R) | 1 µF 0603 | C15849 | Basic | – | – | nahe Modul-Pin 39 |
| LB1 | Lötbrücke VBUS_R → VCHG (R) | – | – | – | – | – | Werk geschlossen, kein Bauteil |
| SW1, SW3, SW4, SW5 | Tasten PLAY / − / + / QUELLE (Entwurf 5: 4 Stück, 1 Rüstgebühr) | ALPS SKRTLAE010 seitlich | C110293 | Ext. | 36899 | 0,14 | SW3–SW5 an der Tastenleiter PD4 |
| R37, R38 | Tastenleiter Pull-up / SW4 | 10 kΩ 0603 | C25804 | Basic | – | – | Entwurf 5 |
| R39 | Tastenleiter SW5 | 33 kΩ 0603 1 % 0603WAF3302T5E | C4216 | Basic | 3306309 | 0,002 | JLC-Teilesuche 29.10.2026 |
| C24 | Tastenleiter Entprellung | 100 nF 0603 | C14663 | Basic | – | – | Entwurf 5 |
| SW2 | **Pair-Taste** | Panasonic EVQP7J01P seitlich (kleiner, 3,6×3,5) | C2828254 | Ext. | 9570 | 0,20 | versenkt, damit kein versehentliches Koppeln |
| R1, R2 (L), R40, R41 (R) | 5,1 k (CC) | 0603WAF5101T5E | C23186 | Basic | – | – | |
| R45 (L, früher R40), R42 (R) | Pull-down VBUS_L / VBUS_R | 10 kΩ 0603 | C25804 | Basic | – | – | |

Fallen (aus der Recherche): VBAT_IN max. 4,3 V → VSYS erst bei VBAT < 4,25 V einschalten; CH32V003-ADC erst ab 2,8 V spezifiziert (3,0-V-LDO ok); BQ25172 braucht ~135 mV Spielraum VIN−VOUT (bei VBUS 4,75 V am Ladeende knapp → nur Teilladung, ungefährlich); LED0 des Moduls: Spannungsfestigkeit unbekannt → nur an 3V0-Pull-up, MCU liest LED0 und schaltet Blau selbst.
| C28 (R), C29 (L) | Hotplug-Dämpfung VBUS_R / VBUS_L (in Reihe mit R46 / R49) | 4,7 µF 16 V X5R 0603 CL10A475KO8NNNC | C19666 | Basic | 2694586 | 0,0174 | Entwurf 7; Summe nominal an VBUS < 10 µF (USB) |
| R46 (R), R49 (L) | Serienwiderstand der Dämpfung | 1 Ω 0603 0603WAF100KT5E | C22936 | Basic | 310161 | 0,0031 | Entwurf 7 |
| R47 (R) | VCHG-Vorwiderstand (LB1 → BT_VCHG), Tiefpass mit C25 | 10 Ω 0603 0603WAF100JT5E | C22859 | Basic | 4911970 | 0,0014 | Entwurf 7; Abfall ≈ 0,3 V bei 30 mA |
| R48 (R) | Vorwiderstand Schottky D5 (VAMP-Schutz) | 2,2 Ω 0603 0603WAF220KT5E | C22939 | Basic | 145013 | 0,0027 | Entwurf 7; Abfall ≈ 0,18 V bei 80 mA |
