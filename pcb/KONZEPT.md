# Platine Kopfhörer – Konzept (Stand 28.10.2026, USB-Teile aktualisiert 01.12.2026 für Entwurf 6)

> **Entwurf 7 (05.12.2026):** Simulationsbefunde behoben (Hotplug-Dämpfung C28/R46 bzw. C29/R49, VCHG-Vorwiderstand R47, D5-Vorwiderstand R48, PR1-Schwelle 4,3 V, breiterer Ladeweg); Einzelheiten SCHALTUNG.md und `simulation/ERGEBNISSE.md`.
>
> **Entwurf 6 (01.12.2026):** Zwei Ringplatinen L/R (Details: SCHALTUNG.md, LAYOUT-PLAN.md). **Rechts** sitzt die USB-C-Hauptbuchse
> J9 (Laden + USB-Audio vom PC, D+/D− direkt am Modul, VBUS_R über LB1 an VCHG), **links** bleibt J1 als Reserve (nur Laden); der
> Lader BQ25172 sitzt auf L, die Buchsen speisen ihn über den Leistungsumschalter TPS2116 (Vorrang VBUS_R; vorher zwei Schottky-Dioden; VBUS_R kommt über Kabelader 7 nach links). Der
> Verstärker hängt an VAMP (Schottky-ODER aus VSYS und VBUS_R). Der Blockschaltbild-/LiPo-Teil unten ist der historische Stand
> von Anfang 28.10.2026 (Akku inzwischen 3× NiMH AAA mit Lader BQ25172).

Fertigung: JLCPCB, Leiterplatte + SMT-Bestückung. Das BT-Modul FSC-BT1058 ist bei JLC/LCSC nicht gelistet →
Bezug feasystore.com, von Hand auflöten (Stempel-Pads, Raster 1 mm) oder per Consigned Parts.
Regeln (Nutzer): Werk-AN-Optionen als **geschlossene Lötbrücke** (keine Stiftleiste + Jumper), Ränder/Trennart
selbst festlegen, Stecker weg von Randkanten (V-Cut-Vorfall Alpha 1).

## Blockschaltbild

```
 USB-C rechts (J9: Laden + USB-Audio, D+/D- → Modul) ─VBUS_R─┬─ LB1 (zu) → VCHG des Moduls; Schottky → Verstärker
 USB-C links (J1: Reserve, nur Laden) ──VBUS_L──────────────┴─ TPS2116-Umschalter → Lader (extern, NTC) ──┐
               │                                                                                  ▼
               ▼                                            LiPo 1S (mit Schutzplatine; heute 3× NiMH)
          ESD/TVS                                           │ VBAT
               ▼                                            ├──────► BT1058 VBAT_IN
          ESD/TVS                                           ├──────► Verstärker VDD
                                                            ├──► Always-on-LDO 3,0 V ──► MCU, Modul VDD_IO
                                                            └──► Spannungsteiler (MCU-ADC, Akkustand)

 Taste ──► MCU ──UART 115200──► BT1058 (AT-Befehle: Quelle wechseln, Play/Pause, …)
            └──GPIO──► SYS_CTRL (Pin 34, Ein/Aus)          LB4 (offen): Taste direkt an SYS_CTRL (Notweg)
 BT1058 SPK_LP/LN/RP/RN (differentiell, Line) ──► Kopfhörerverstärker (diff. Eingang, massebezogen) ──► Treiber R
                                                                                                  └──► Kabel ► Treiber L
 BT1058 LED0 ──► Status-LED
```

## Entscheidungen

| Punkt | Entscheidung | Grund |
|---|---|---|
| Kopfhörerausgang | externer Verstärker (TPA6132A2 o. ä.) | Datenblatt BT1058: „does not support 16/32 ohm headphones“ |
| Laden | externer Lader-IC mit NTC | interner Modul-Lader ab Werk AUS, Freischaltung unklar (beim Hersteller zu klären) |
| Akku | **in die runde Kappe rechts** (neuer Platz aus v6) statt links | kein Akkustrom über das dünne Bügelkabel; Kabel nach links nur noch 2–3 Adern (L, Masse, ggf. Schirm). Gewichtsausgleich links ggf. später |
| Bedienung | 1 Taste an der MCU: kurz = Quelle PC ↔ Handy, doppelt = Play/Pause, lang = Ein/Aus | Werksfirmware des Moduls kennt nur Ein/Aus |
| Versorgung MCU + VDD_IO | eigener Always-on-LDO 3,0 V | MCU muss laufen, wenn das Modul aus ist (Taste wecken); UART-Pegel ≤ 3,3 V |
| Programmierung | Testpads: MCU-Programmierschnittstelle + UART zum Modul (Konfiguration per AT) | kein Steckverbinder nötig, Pogo-Pins |
| USB-Datenleitungen | seit Entwurf 6: D+/D− der **rechten** Buchse J9 direkt an Modul Pin 37/38 (keine Lötbrücken, keine Serienwiderstände, kein ESD-Baustein, DB 4.8.3); linke Buchse ohne Daten | USB-Audio vom PC (Herstellerangabe: Standard-Firmware); Firmware-Update über USB geht laut Feasycom **nicht** (nur OTA/UART) |

## BT1058 – benutzte Pins (aus Datenblatt, Kopie in `kaufteile/`)

| Pin | Name | Anschluss |
|---|---|---|
| 1, 22, 32, 50, 52 | GND | Masse |
| 8 | RESET | MCU-GPIO (optional) + Pull-up |
| 13 / 14 | BT_TX / BT_RX | UART ↔ MCU RX / TX |
| 15 / 16 | CTS / RTS | offen (Testpad) |
| 17 | LED0 | Status-LED (Open Drain) |
| 31 | VDD_USB / 3.3V_OUT | nicht belastet (Testpad) |
| 33 | VBAT_IN | Akku |
| 34 | SYS_CTRL | MCU-GPIO (Ein/Aus-Impuls), Notweg Taste über LB4 |
| 35 | 1.8V_OUT | Abblock-C laut Referenzschaltung |
| 36 | VDD_IO | 3,0 V aus LDO |
| 37 / 38 | USB_DP / DN | USB-C J9 (rechts) direkt |
| 39 | VCHG | VBUS_R über LB1 (Werk zu) + 1 µF + 100 k nach GND |
| 46–49 | SPK_RN/RP/LN/LP | Verstärkereingänge |
| 51 | RF_OUT | nur bei externer Antenne (0-Ω auf dem Modul umsetzen) |

## Platine (mechanisch, aus CAD v8)

- Platz: unterer Randring der rechten Muschel, Platzhalter 32 × 17 mm, 1,6 mm. USB-C, Taste und LED an der Unterkante
  (Gehäuseöffnungen existieren im CAD: USB-C mittig, Taste 15 mm dahinter, LED 13 mm davor).
- USB-C-Buchse NICHT an einer V-Cut-Kante; Platine wird gefräst (Tab-Routing / Mausbisse), Ränder selbst festgelegt.
- Antenne des Moduls zeigt nach unten-außen, kein Kupfer und keine Masse unter dem Antennenbereich, kein Akku davor.

## Akku und Schutz (User bestätigt 28.10.2026: Akku in die Kappe rechts)

Der Akku ist noch nicht gekauft. Schutz in drei Stufen:

| Stufe | Wo | Schützt vor |
|---|---|---|
| 1. Schutzplatine (PCM, „BMS“ für 1 Zelle) | **am Akku**, beim Kauf darauf achten („mit Schutzschaltung/PCM“) | Überladung (> 4,25 V), Tiefentladung (< ~2,5–3,0 V), Überstrom, Kurzschluss |
| 2. Lade-IC mit NTC | auf unserer Platine | lädt nur bei 0–45 °C, Konstantstrom/Konstantspannung 4,2 V, begrenzter Ladestrom |
| 3. Mikrocontroller | auf unserer Platine | misst die Akkuspannung, schaltet das Modul bei ~3,3 V geordnet ab (lange bevor Stufe 1 hart trennt) |

Optional Stufe 1b: Schutz-IC auf der Platine (z. B. DW01A + Doppel-MOSFET), falls ein Akku ohne PCM verbaut wird – als Bestückungsoption mit Lötbrücke.

Akkuwahl (Platz in der Kappe: Ø 73,6 innen, ~12 mm tief, Lagernaben bei y = ±32…39 freihalten):
- Empfehlung: LiPo-Pouch **≤ 8 mm dick, ca. 30–34 × 40–50 mm, 800–1000 mAh**, mit PCM und möglichst **3 Adern (+, −, NTC 10 k)**.
- Laufzeit grob: Modul < 5 mA + Verstärker + MCU → bei 1000 mAh deutlich über 50 h (Schätzung, Verstärker-Ruhestrom fehlt noch).
- Gewicht ca. 15–20 g (statt 10 g bei 500 mAh).

## Akku NiMH 3× AAA – Laden und Anzeige (User-Vorgaben 28.10.2026)

- Ladestrom **höchstens 1 C** (User-Vorgabe). Geplant: **ca. 0,1 C (80 mA)**, schonend und ohne aufwendige Volladeerkennung;
  Abschaltung durch Timer (16 h), NTC an den Zellen (> 45 °C), Spannung (> 4,5 V gesamt) und −ΔV.
- Lastschalter trennt BT-Modul + Verstärker beim Laden (VBAT_IN max. 4,3 V).
- Alkali-Schutz: vor dem Laden Ruhespannung messen, > 4,35 V → nicht laden, LED-Warnung. Hinweis „nur NiMH“ in der Kappe.
- **Tiefentladeschutz mit Warnung** (Vorgabe). Spannungen unter Last, 3 Zellen:

| Akkuspannung | je Zelle | Verhalten |
|---|---|---|
| > 3,45 V | > 1,15 V | normal |
| ≤ 3,45 V | ≤ 1,15 V | **rot blinkt langsam** (alle 5 s), ca. 10–15 % Rest – optional zusätzlich Ansage/Ton über das BT-Modul (falls AT-Befehl vorhanden) |
| ≤ 3,30 V | ≤ 1,10 V | **rot blinkt schnell** (1× pro s), nur noch Minuten |
| ≤ 3,00 V | ≤ 1,00 V | geordnet abschalten (Modul aus), MCU schläft, rot blinkt 3× beim Tastendruck; erst nach Laden wieder an |

  Schwellen mit Hysterese (+0,1 V), gemessen über mehrere Sekunden gemittelt (Lastspitzen ignorieren). Werte nach Test anpassen.

- **LED-Konzept:** eine RGB-LED (gemeinsame Anode) hinter dem LED-Loch:

| Farbe | Steuerung | Bedeutung |
|---|---|---|
| Blau | BT-Modul LED0 | Bluetooth: blinkt = Koppeln, an = verbunden |
| Rot dauerhaft | MCU | lädt |
| Grün | MCU | voll geladen (an USB) |
| Rot langsam / schnell blinkend | MCU | Akku fast leer / gleich leer |
| Rot sehr schnell flackernd | MCU | Laden verweigert (Alkali-Batterie? Zelle defekt?) |

## Offen

1. Bauteilauswahl mit LCSC-Nummern (Recherche läuft): Verstärker, MCU, LDO, Lader, USB-C, ESD, Stecker, Taste, LED.
2. Herstellerangaben klären: interner Lader, LDAC, Ausgangspegel, Multipoint.
3. Platinenform an Muschel anpassen (Bogen der Ovalwand), danach KiCad-Projekt.
