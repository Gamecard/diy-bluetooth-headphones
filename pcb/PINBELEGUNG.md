# MCU-Pinbelegung CH32V003F4P6 (TSSOP-20) – Stand 01.12.2026, Platine R (Entwurf 6, Ringplatine, 5 Tasten, USB-C rechts)

Erzeugt aus `generator/kopfhoerer_pcb.py` (Tabelle `MCU_PINS`; neu erzeugen mit
`python3 generator/kopfhoerer_pcb.py pins`). Der Netzlisten-Wächter prüft jede Zeile gegen die exportierte Netzliste.
Alternativfunktionen aus dem CH32V003-Datenblatt, Kap. 2.1 „Pinbelegung": Namen **ohne** Unterstrich = Standard-Zuordnung,
**mit** Unterstrich (`T2CH4_`) = nur nach Remap (AFIO_PCFR1). FT = 5-V-tolerant (Datenblatt Tabelle Pinbeschreibung:
PC1, PC2, PC5, PC6).

| Pin | Port | Netz | Funktion | Alternativfunktionen (Datenblatt) |
|---|---|---|---|---|
| 1 | PD4 | TASTEN_ADC | ADC A7 – Tastenleiter SW3 −/SW4 +/SW5 Quelle (Pull-up 10 k, 0 / 1,5 / 2,3 / 3,0 V; Testpad TP12 „TADC“); EXTI4 optional zum Wecken mit SW3 | PD4/A7/UCK/T2CH1ETR/OPO/T1CH4ETR_ |
| 2 | PD5 | UART_TX | USART1 TX -> Modul BT_RX (1 kΩ); Modul aus -> Pin hochohmig | PD5/A5/UTX/T2CH4_/URX_ |
| 3 | PD6 | UART_RX | USART1 RX <- Modul BT_TX (1 kΩ); Modul aus -> Eingang ohne Pull-up | PD6/A6/URX/T2CH3_/UTX_ |
| 4 | PD7 | AMP_SD | GPIO Ausgang – Verstärker SD (aktiv LOW, 100 k Pull-down); NRST-Funktion aus (Option Byte) | PD7/NRST/T2CH4/OPP1/UCK_ |
| 5 | PA1 | AUDIO_DET | ADC A1 – Audio-Erkennung (SPK_LP, 1,5 V Arbeitspunkt) | PA1/OSCI/A1/T1CH2/OPN0 |
| 6 | PA2 | VBAT_ADC | ADC A0 – Akkuspannung (Teiler 1 M/1 M) | PA2/OSCO/A0/T1CH2N/OPP0/AETR2_ |
| 7 | VSS | GND | VSS | VSS |
| 8 | PD0 | TASTE1 | GPIO Eingang, EXTI0 – Taste SW1 (aktiv LOW, 100 k Pull-up, Wecken) | PD0/T1CH1N/OPN1/SDA_/UTX_ |
| 9 | VDD | 3V0 | VDD (100 nF + 1 µF) | VDD |
| 10 | PC0 | VSYS_EN | GPIO Ausgang – Lastschalter U6 ON | PC0/T2CH3/UTX_/NSS_/T1CH3_ |
| 11 | PC1 | I2C_SDA | I²C1 SDA -> Verstärker (4,7 k Pull-up) | PC1/SDA/NSS/T2CH4_/T2CH1ETR_/T1BKIN_/URX_ |
| 12 | PC2 | I2C_SCL | I²C1 SCL -> Verstärker (4,7 k Pull-up) | PC2/SCL/URTS/T1BKIN/AETR_/T2CH2_/T1ETR_ |
| 13 | PC3 | LED_G_PWM | TIM1_CH3 PWM – LED grün (Q2) | PC3/T1CH3/T1CH1N_/UCTS_ |
| 14 | PC4 | LED_B_PWM | TIM1_CH4 PWM – LED blau (Q3) | PC4/A2/T1CH4/MCO/T1CH1CH2N_ |
| 15 | PC5 | MCU_SYS_CTRL | GPIO Ausgang – Modul SYS_CTRL (1 k, 100 k Pull-down modulseitig); Modul aus -> LOW | PC5/SCK/T1ETR/T2CH1ETR_/SCL_/UCK_/T1CH3_ |
| 16 | PC6 | BT_LED0 | GPIO Eingang (FT, 5-V-tolerant), EXTI6 – Modul LED0 (100 k Pull-up an BT_3V3, modulseitig) | PC6/MOSI/T1CH1CH3N_/UCTS_/SDA_ |
| 17 | PC7 | TASTE2 | GPIO Eingang, EXTI7 – Pair-Taste SW2 (aktiv LOW, 100 k Pull-up, Wecken) | PC7/MISO/T1CH2_/T2CH2_/URTS_ |
| 18 | PD1 | SWIO | SWIO – Programmierung WCH-LinkE (Testpad) | PD1/SWIO/AETR2/T1CH3N/SCL_/URX_ |
| 19 | PD2 | LED_R_PWM | TIM1_CH1 PWM – LED rot (Q1) | PD2/A3/T1CH1/T2CH3_/T1CH2N_ |
| 20 | PD3 | LADER_STAT | GPIO Eingang, EXTI3 – Lader STAT (LOW = lädt, 1 Hz = Fehler) | PD3/A4/T2CH2/AETR/UCTS/T1CH4_ |

## Peripherie-Zuordnung

| Peripherie | Pins | Remap | Bemerkung |
|---|---|---|---|
| USART1 | PD5 TX, PD6 RX | nein (Standard) | 115200 Bd zum BT1058 (AT-Befehle), je 1 kΩ in Reihe |
| I²C1 | PC1 SDA, PC2 SCL | nein (Standard) | TPA6130A2, Adresse 0x60, Pull-ups 4,7 kΩ an 3V0 |
| SWIO | PD1 | – | Programmierung/Debug mit WCH-LinkE über Testpad TP5 (+ TP1 3V0, TP2 GND) |
| **TIM1 PWM** | **CH1 = PD2 (rot), CH3 = PC3 (grün), CH4 = PC4 (blau)** | nein (Standard) | alle drei Farben auf EINEM Timer (gleiche Frequenz, z. B. 1–20 kHz), Helligkeit per Tastverhältnis; TIM1_CH2 (PA1) ungenutzt, weil PA1 als ADC gebraucht wird |
| ADC | A0 = PA2 (VBAT/2), A1 = PA1 (AUDIO_DET), **A7 = PD4 (Tastenleiter SW3/SW4/SW5, Testpad TP12 „TADC“)** | – | Referenz = VDD = 3,0 V; AUDIO_DET hat ~1,5 MΩ Quellwiderstand → längste Abtastzeit + Mittelung |
| EXTI (Wecken/Interrupt) | PD0 = EXTI0 (SW1 PLAY), PD3 = EXTI3 (Lader STAT), PC6 = EXTI6 (LED0), PC7 = EXTI7 (SW2 PAIR); optional PD4 = EXTI4 (nur SW3 „−“ zieht sicher auf LOW) | – | jede EXTI-Leitung n gibt es nur einmal für alle Ports → alle Nummern verschieden (vom Wächter geprüft) |
| GPIO-Ausgänge | PC0 VSYS_EN, PC5 MCU_SYS_CTRL, PD7 AMP_SD | – | PD7 ist zugleich NRST: **Option Byte so setzen, dass NRST AUS ist** (ANNAHME: Werkszustand = GPIO; mit WCH-LinkUtility prüfen) |

Belegung: **18 von 18 I/O-Pins genutzt** (3 ADC, 3 PWM, 2 UART, 2 I²C, 1 SWIO, 4 Eingänge, 3 Ausgänge). Seit Entwurf 5
hängt an PD4 die Tastenleiter für drei weitere Tasten – es ist kein Pin mehr frei.

## Tasten (Entwurf 5, Nutzer 29.10.2026)

Alle fünf Tasten sitzen auf Platine R an der Unterkante, Betätigung nach −Z (Lage CAD-Y: `ausgabe/mechanik_schnittstelle.json`).
Zwischen den Tasten sitzt seit Entwurf 6 die USB-C-Buchse J9; das Kabel hat 7 Adern.

| Taste | Funktion | Anschluss | Pegel an der MCU |
|---|---|---|---|
| SW3 „−“ | leiser | PD4 direkt nach GND | 0 V |
| SW1 „PLAY“ | Play/Pause, lang = Ein/Aus | PD0, Pull-up R21 100 k, EXTI0 (Wecken) | digital LOW |
| SW4 „+“ | lauter | PD4 über R38 10 kΩ nach GND | 3,0 V · 10/(10+10) = **1,50 V** |
| SW5 „QUELLE“ | Quelle wechseln (PC ↔ Handy) | PD4 über R39 33 kΩ nach GND | 3,0 V · 33/(10+33) = **2,30 V** |
| SW2 „PAIR“ (versenkt) | Koppeln / 5 s = löschen | PC7, Pull-up R22 100 k, EXTI7 (Wecken) | digital LOW |
| – | keine der Leitertasten | Pull-up R37 10 kΩ an 3V0 | **3,0 V** |

Bauteile der Leiter: R37 10 kΩ (Pull-up, C25804), R38 10 kΩ (C25804), R39 33 kΩ (**C4216**, Basic), C24 100 nF (C14663,
Entprellung, τ = 10 kΩ · 100 nF = 1 ms). Alle Basic-Teile.

### Firmware-Hinweis Tastenleiter

- ADC-Kanal A7 (PD4), Referenz = VDD = 3,0 V → Rohwert 10 bit: 0 V ≈ 0, 1,50 V ≈ 512, 2,30 V ≈ 785, 3,0 V ≈ 1023.
- **Schwellen** (Mitte zwischen den Stufen): **0,75 V** (≈ 256), **1,90 V** (≈ 648), **2,65 V** (≈ 904):
  `U < 0,75` → SW3 „−“; `0,75 ≤ U < 1,90` → SW4 „+“; `1,90 ≤ U < 2,65` → SW5 „QUELLE“; `U ≥ 2,65` → keine Taste.
  Toleranz 1 %-Widerstände: SW4 1,485–1,515 V, SW5 2,289–2,316 V – Abstand zu jeder Schwelle ≥ 0,33 V (vom
  Netzlisten-Wächter geprüft, Mindestabstand 0,3 V).
- Abtasten z. B. alle 10 ms, Taste gilt nach 3 gleichen Messungen (30 ms) – C24 dämpft Prellen zusätzlich.
  Quellwiderstand ≤ 10 kΩ → kurze Abtastzeit reicht (anders als AUDIO_DET).
- **Mehrfachdruck ist nicht unterscheidbar:** gleichzeitig gedrückte Leitertasten liefern den Pegel der Taste mit dem
  kleinsten Widerstand nach GND (SW3 vor SW4 vor SW5; SW4+SW5 ≈ 1,2 V = „+“). SW1/SW2 sind getrennt und immer
  zusätzlich erkennbar (z. B. Kombination PLAY + „+“ möglich).
- Wecken aus dem Standby: SW1/SW2 über EXTI. SW3 kann über EXTI4 (PD4, digital LOW) wecken; SW4 (1,5 V) und SW5 (2,3 V)
  liegen nicht sicher unter V_IL und wecken **nicht** – im Standby ignorieren.
- Ruhestrom: ohne Tastendruck 0 (Pull-up gegen offenen Kontakt); SW3 gedrückt 0,3 mA, SW4 0,15 mA, SW5 0,07 mA.

## Firmware-Hinweis: USB-Erkennung (Entwurf 6: USB-C rechts J9 = Laden + USB-Audio, USB-C links J1 = nur Laden, Reserve)

Es gibt **keinen eigenen VBUS-Pin** an der MCU (alle 18 I/O belegt, VBUS-Teiler gestrichen). Zwei Wege:

| Zustand | Erkennung an der MCU | Firmware |
|---|---|---|
| USB **rechts** (J9) steckt | Modul lebt: BT_3V3 vorhanden → BT_LED0 (PC6, Pull-up R17 an BT_3V3) HIGH bzw. UART antwortet, **obwohl VSYS_EN = 0** (das Modul läuft aus VCHG, Datenblatt Kap. 4.5 – Weckquelle VCHG) | VSYS aus lassen (VBAT_IN max. 4,3 V), Verstärker läuft aus VBUS_R über D5 (VAMP); Laden läuft über Kabelader 7 → Umschalter U8 (TPS2116) → Lader; Modul als USB-Soundkarte, SYS_CTRL (Kap. 4.6, Tab. 3-1 Note 3) wie bisher für den Start aus dem Akku |
| USB **links** (J1) steckt | LADER_STAT (PD3, EXTI3, Open Drain, Pull-up R6) LOW **und** Modul tot | VSYS aus, Laden, Anzeige (Verhalten wie bisher) |
| USB rechts abgezogen | Modul stirbt (BT_3V3 weg) | **VSYS einschalten (nur wenn VBAT < 4,25 V) und SYS_CTRL pulsen** (> 20 ms), sonst bleibt das Modul aus |

| STAT-Pegel an PD3 | Bedeutung (BQ25172-DB, Tab. „STAT“) | Firmware |
|---|---|---|
| LOW dauerhaft | lädt (USB links oder rechts steckt) | VSYS aus (U6), rot/grün „lädt“-Anzeige |
| blinkt ≈ 1 Hz | Fehler (Timer, TS heiß/kalt, OVP) | Fehler anzeigen (rot flackern) |
| HIGH | kein USB **oder** Ladung fertig/gesperrt | normaler Betrieb erlaubt, sofern das Modul nicht aus VCHG läuft |

Grenzen: „USB steckt, aber Ladung fertig“ und „TS zu kalt/heiß vor Ladestart“ sehen am Lader wie „kein USB“ aus (STAT hochohmig);
bei USB rechts zeigt trotzdem das lebende Modul bei VSYS_EN = 0 die Buchse an. Bei USB links und fertiger Ladung ist das
nicht unterscheidbar (unkritisch: Einschalten nur bei VBAT < 4,25 V). **Ladeweg (Simulation Entwurf 6/7):** nur U8 kostet ≈ 4 mV (TPS2116, 46 mΩ max. × 80 mA); der **ganze Ladeweg** (Bahnen, Kabel-Adern 3
und 7, Q4, Akku-Ri) kostete in Entwurf 6 ≈ 108 mV, mit den breiteren Bahnen von Entwurf 7 weniger (Zahlen: `simulation/ERGEBNISSE.md`, Abschnitt „Entwurf 7“).
Der BQ25172 (VIN ≥ VBAT + 0,1…0,175 V) lädt bis 4,5 V Akku, solange die Buchse ≥ ≈ 4,7 V liefert; bei dem USB-Mindestwert 4,75 V
bleibt am Ladeende (Zelle ≥ 4,5 V) kaum Reserve. U8 nutzt VBUS_R nur ab ≈ 4,3 V (R43 33 k / R44 10 k, Entwurf 7; vorher 4,0 V), sonst VBUS_L.
**Firmware-Hinweis (Entwurf 7): LADER_STAT HIGH bei Zellenspannung ≥ 4,4 V (VBAT-ADC) als „Ladung voll“ werten** – der Lader kann bei USB-Mindestspannung
am Ladeende in den Schlaf gehen (STAT HIGH), ohne dass der 16-h-Timer abgelaufen ist; das ist unkritisch (kein Schaden, Zelle ist dann praktisch voll).
Ladestrom unverändert 80 mA (R3 3k74).
**LB1 öffnen** = Modul wird nicht aus USB versorgt: dann gilt wieder allein der LADER_STAT-Weg (Rückfall auf Entwurf 5).
**Firmware-Update des Moduls über USB geht laut Hersteller nicht** (nur OTA bzw. UART-Testpads TP6–TP9). Die 5-V-Quelle soll
≥ 500 mA liefern können (Herstellerangabe).


## Firmware-Hinweise: keine Rückspeisung ins ausgeschaltete Modul (Entwurf 2)

Die IO-Domäne des Moduls (VDD_IO, Pin 36) hängt seit Entwurf 2 an der modul-eigenen 3,3-V-Ausgabe (Pin 31, Netz
BT_3V3). Ist das Modul aus (VSYS aus und kein USB rechts), ist BT_3V3 = 0 V. Jeder HIGH-Pegel der MCU an einem
Modul-Pin würde dann über die ESD-Dioden des Moduls in BT_3V3 rückspeisen. Deshalb:

| MCU-Pin | Modul an | Modul aus (VSYS_EN = LOW) |
|---|---|---|
| PD5 UART_TX | USART1-Ausgang | **GPIO-Eingang, floating** (kein Pull-up!) oder USART aus |
| PD6 UART_RX | USART1-Eingang | Eingang **ohne** internen Pull-up |
| PC5 MCU_SYS_CTRL | Impuls HIGH zum Ein-/Ausschalten | **LOW** (oder Eingang; R14 100 kΩ zieht SYS_CTRL modulseitig auf GND) |
| PC6 BT_LED0 | Eingang (Pull-up R17 an BT_3V3) | Eingang ohne internen Pull-up (liest dann LOW) |

Reihenfolge beim Einschalten: VSYS_EN = HIGH → ≥ 5 ms warten (BT_3V3 steigt aus VBAT_IN) → UART aktivieren →
SYS_CTRL-Impuls (> 20 ms, DB 4.6). Beim Ausschalten umgekehrt: UART-Pins hochohmig, SYS_CTRL LOW, dann VSYS_EN = LOW.
Restrisiko, falls die Firmware das vergisst: max. (3,0 V − 0,3 V) / 1 kΩ ≈ 2,7 mA über R16 – unkritisch für die Bauteile.

## Pegelverträglichkeit MCU (3,0 V) ↔ Modul-IO (BT_3V3 = 2,8–3,4 V)

- **Modul → MCU** (BT_TX, LED0): CH32V003-V_IH = 0,22·(VDD − 2,7) + 1,55 = **1,62 V** bei VDD = 3,0 V; Modul-HIGH
  ≥ 2,8 V → sicher erkannt. Standard-IO (PD6) verträgt laut Datenblatt max. VDD + 0,3 V = 3,3 V. Seit Entwurf 6
  ist VCHG bei gestecktem USB rechts wieder gespeist (LB1) → Pin 31 liefert dann 3,2–3,4 V (DB Note 7), bis 0,1 V über der
  3,3-V-Grenze von PD6; R15 = 1 kΩ begrenzt den Klemmstrom (< 0,1 mA, ANNAHME: unkritisch, nicht gemessen). LED0 an PC6 = FT.
- **MCU → Modul** (UART_TX, SYS_CTRL): MCU-HIGH ≈ 2,9–3,0 V. Modul-V_IH ist im FSC-BT1058-Datenblatt nicht
  angegeben – ANNAHME CMOS 0,7 · VDD_IO = 2,0–2,4 V → ausreichend Abstand. SYS_CTRL ist VBAT-tolerant (4,8 V, DB 4.6).
- I²C (MCU ↔ TPA6130A2) unberührt: V_IH 1,3 V, 5-V-tolerant.

## Abweichungen von SCHALTUNG.md (Pin-Knappheit)

- Modul-RESET nur am Testpad TP10 (internes starkes Pull-up auf VDD_IO, DB 4.5). Das Datenblatt empfiehlt ohnehin,
  das Modul per Software statt per RESET# auszuschalten; harter Neustart über den Lastschalter U6.
- Modul-LED0 nur an der MCU (PC6); die MCU spiegelt den BT-Status auf die blaue LED (TIM1_CH4).
