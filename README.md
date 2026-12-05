# Eigenbau-Bluetooth-Kopfhörer – gedruckte Mechanik und zwei Platinen

**English summary:** A DIY over-ear Bluetooth headphone designed for maximum wearing comfort: 3D-printed housing, fork,
sliding headband and swappable round back caps (closed or open grille), bought-in drivers and ear pads, and two own PCBs (left:
reserve USB-C socket for charging and the charger switch; right: Feasycom FSC-BT1058 Bluetooth module with LDAC, headphone amplifier, MCU,
five buttons, RGB LED, main USB-C socket for charging and USB audio from a PC, 3x NiMH AAA).
Included are the SolidCraft CAD model (v23) with STEP and STL files, the generator-built KiCad design of both boards (layout draft 7)
with Gerber, BOM and pick-and-place files for JLCPCB, plus the circuit and layout simulations (ngspice, 2D field solver, resistor network)
with their results. Status: designed and checked by calculation/DRC
in CAD and KiCad; nothing ordered, printed, built or tested yet; the MCU firmware does not exist yet; USB audio is supported by the
module's standard firmware according to the manufacturer but untested (state 2026-12-05). Not affiliated with any
manufacturer named. Licences: hardware design CERN-OHL-W v2 (`LICENSE`), program code GPL-3.0-or-later (`LICENSE-GPL-3.0.txt`).
The documentation is in German.

Stand: konstruiert und im CAD bzw. in KiCad geprüft, **nicht bestellt, nicht gedruckt, nicht gebaut, nicht erprobt**
(Unterlagen-Stand 05.12.2026: Platinen-Entwurf 7, CAD v23). Lizenz: [`LIZENZ.md`](LIZENZ.md).

![CAD-Modell, Gesamtansicht (Bild vom Stand v21)](bilder/cad-gesamt-iso.png)

## Worum es geht

Ein Over-Ear-Kopfhörer, der vor allem eines sein soll: **extrem bequem**, auch nach mehreren Stunden – kein Druckschmerz, kein
Hitzestau. Bauart geschlossen **und** offen (wechselbare runde Rückkappen), Verbindung per Bluetooth (zusätzlich USB-Ton vom PC über
die rechte USB-C-Buchse), bewusst ohne Extras
(kein Mikrofon, kein ANC): nur Ein/Aus, Pairing, Lautstärke- und Wiedergabetasten und eine Status-LED. Treiber und Ohrpolster werden
gekauft, alles andere wird gedruckt oder als eigene Platine gefertigt.

Die wichtigsten Entwurfsentscheidungen:

- **Gewicht und Druck:** Ziel war höchstens 250 g und ein niedriger Anpressdruck von etwa 2,5–3,5 N je Seite; große, tiefe, ovale
  Polster, Muscheln in zwei Achsen beweglich (drehen und kippen), Federstahlband im Bügel mit gedruckter Rastschiene zur
  Längenverstellung. Der Entwurf ist auf **einen** Kopf ausgelegt (die Maße sind nicht Teil der Veröffentlichung) und hat einen engen Verstellbereich.
- **Wechselbare Rückkappen:** runde Kappe mit Bajonett, geschlossen (rechts) oder mit Lochgitter (links); die Gabel sitzt auf dem
  Kappenrohr der Muschel, der Muschelrand dient beim Sturz als Kragen.
- **Bluetooth:** fertiges Modul **Feasycom FSC-BT1058** (QCC5181) mit LDAC, aptX und aptX HD. Das Modul treibt keine
  Kopfhörer direkt, deshalb sitzt ein eigener Kopfhörerverstärker (TPA6130A2) auf der Platine. Umschalten zwischen zwei Quellen
  (PC und Handy) soll ein kleiner Mikrocontroller (CH32V003) per Taste über AT-Befehle übernehmen.
- **Akku:** kein LiPo, sondern **3× NiMH AAA** in einem Akkuschacht in der rechten Kappe, im Gerät über USB-C geladen
  (Lade-IC BQ25172 auf der linken Platine; geladen wird über beide USB-C-Buchsen, die rechte hat Vorrang, ein Leistungsumschalter
  TPS2116 auf der linken Platine schaltet den Lader-Eingang um).
- **USB-C und USB-Audio (seit Entwurf 6):** Die **rechte Buchse J9** (unten mittig an der rechten Muschel) dient zum Laden und für
  USB-Ton vom PC: D+/D− gehen direkt an das Bluetooth-Modul (Pins 37/38), die 5 V der Buchse speisen über eine Lötbrücke den Ladeeingang des
  Moduls und über zwei Schottky-Dioden den Kopfhörerverstärker. Die **linke Buchse J1** bleibt als Reserve (nur Laden). Das Bügelkabel
  hat **7 Adern**; die siebte führt die 5 V der rechten Buchse zum Lader links, Datenleitungen laufen nicht durch den Bügel. Laut
  Herstellerauskunft unterstützt die Standard-Firmware des Moduls USB-Audio; das ist **nicht erprobt**. Ein Firmware-Update über USB gibt es
  nicht (laut Hersteller nur Over-the-Air bzw. Kundenfirmware), Ton über die linke Buchse ebenfalls nicht.
- **Fertigung:** Platinen bei JLCPCB gefertigt und einseitig bestückt (Economic), Druckteile auf einem Creality K2 Plus.

![Treiber der rechten Muschel (Nachbau, Schnitt): Korb, Membran mit Sicke, Magnet](bilder/cad-treiber-schnitt.png)
![Drei AAA-Zellen (Nachbauten) im Akkuschacht](bilder/cad-akkuzellen.png)
![Rechte Muschel v22: USB-C-Öffnung, LED-Loch und Tastenkappen (Schrägansicht von unten)](bilder/cad-usb-rechts.png)
![Rechte Muschel v22: Tastenkappen, Pair-Taste, USB-C-Öffnung und LED-Loch von der Seite](bilder/cad-tasten-rechts.png)

## Inhalt des Repositorys

| Ordner / Datei | Inhalt |
|---|---|
| [`cad/kopfhoerer_v23.sc`](cad/) | SolidCraft-Modell des Kopfhörers (aktueller Stand v23, mit den Platinen von Entwurf 7; Platinenbauteile, Treiber, Ohr-/Kopfpolster und Akkuzellen als erkennbare Nachbauten) |
| `cad/kopfhoerer_v23_baugruppe.step` | STEP der Baugruppe (aus dem .sc exportiert, ohne den ausgeblendeten Körper „Testring“) |
| [`cad/stl_v22/`](cad/stl_v22/) | 22 Druckteile als STL (unverändert für v23, da sich die Platinen nur in Passivteilen ändern) (Muscheln, Schallwände, Gabeln, Bügelenden, Hüllen, Schienen, Kappen, Akkuschacht, Tastenkappen, Klemmplatten) und `Testring_Bajonett_R.stl` (Probedruck für Bajonett und Klick) |
| [`cad/kopfhoerer_v18.py`](cad/kopfhoerer_v18.py), [`cad/platinen_einsetzen.py`](cad/platinen_einsetzen.py), [`cad/werkzeug/`](cad/werkzeug/) | Skripte (Python, über `solidcraft-mcp`): Grundmodell erzeugen, Platinen-STEP einsetzen. **Sie erzeugen nicht v22** – siehe unten |
| [`pcb/`](pcb/) | KiCad-Projekte `kopfhoerer_L` und `kopfhoerer_R`, Python-Generator (`generator/`), Bibliotheken (`kopfhoerer.pretty`, `kopfhoerer.kicad_sym`, `kopfhoerer.3dshapes`), Bauskript `bauen.sh`, Werkzeuge, Beschreibungen (`KONZEPT.md`, `SCHALTUNG.md`, `PINBELEGUNG.md`, `LAYOUT-PLAN.md`, `bauteile.md`, `LEHREN-AUS-K2.md`) |
| [`pcb/BESTELLUNG-JLC.md`](pcb/BESTELLUNG-JLC.md) | Bestellanleitung für JLCPCB (Formularwerte, Teile, Kosten-Schätzung, Checkliste) |
| [`pcb/ausgabe/`](pcb/ausgabe/) | Fertigungsdaten: Gerber-ZIP je Platine, JLC-BOM und -CPL, Handlöt-Liste, Pin-1-Liste, Stückliste, Netzliste, Schaltplan-PDF, Lagen-PDF, Renders, Platinen-STEP, Prüfberichte (ERC, DRC, Einbau, Siebdruck, Randabstand), Kabelbelegung, `mechanik_schnittstelle.json` |
| [`simulation/`](simulation/) | Simulationen zu Entwurf 6/7: Einschalten, Laden und Heißstecken (ngspice), USB-Leitungsimpedanz (2D-Feldlösung), Spannungsabfall der Leiterbahnen (Widerstandsnetz), Wärmeüberschlag; Ergebnisse und Annahmen in [`simulation/ERGEBNISSE.md`](simulation/ERGEBNISSE.md) (ohne große Rohdaten der Läufe) |
| [`kaufteile/`](kaufteile/) | Recherche Elektronik/Bluetooth-Modul, Ohrpolster, Treiber |
| [`notizen/`](notizen/) | Vorbild-Kopfhörer und Anleitung zum Ausmessen des Kopfes |
| `LICENSE`, `LICENSE-GPL-3.0.txt`, [`LIZENZ.md`](LIZENZ.md) | Lizenztexte (Hardware CERN-OHL-W v2, Programmcode GPL-3.0-or-later), Kurzfassung, Ausnahmen |

![Platine R (Hauptplatine) als Ring](bilder/platine-R.png) ![Platine L (Ladeteil) als Ring](bilder/platine-L.png)

## Das CAD-Modell und seine Skripte

`cad/kopfhoerer_v23.sc` ist mit **SolidCraft** (parametrisches CAD) erstellt. Die Version v23 ist nicht aus einem Skript
entstanden: Das Skript `kopfhoerer_v18.py` baut das Grundmodell, die Platinen kommen mit `platinen_einsetzen.py` hinein, und die
Änderungen danach (Akkuschacht, Kantenrundungen, Bajonett v2, neue Gabel-Lagerung, v20: neue Platinen-STEP, v21: Nachbauten von Treibern, Polstern und Akkuzellen, v22: Platinen von Entwurf 6 neu eingesetzt, v23: Platinen von Entwurf 7 neu eingesetzt, USB-C-Öffnung in der rechten Muschel, neue Lagen der Tasten-/LED-Öffnungen und der fünf Tastenkappen) wurden von Hand bzw. mit einzelnen Befehlen am Modell gemacht.
`kopfhoerer_v18.py` ist außerdem noch nicht komplett durchgelaufen (die Dom-Reihenfolge Steg → Dom wurde dort nicht getestet).
Wer das Modell ändern will, öffnet daher die `.sc`-Datei. Die STL-Dateien in `cad/stl_v22/` sind der Export aus v22 und gelten unverändert für v23 (Entwurf 7 ändert an Umriss, Tasten, LED und USB-Öffnungen nichts); gegenüber v21 sind nur `Muschel_R` und die fünf Tastenkappen neu.

## Druckteile

Alle Teile sind für einen Creality K2 Plus (Bauraum 350 mm) ausgelegt; gedruckt wurde **noch nichts**. Hinweise aus der
Entwicklung (alle ungeprüft): PETG, ASA oder PA-CF, **kein PLA** (verformt sich bei Wärme); Gabel flach liegend drucken
(Schichten folgen dem Bogen), Hüllen auf der Seite liegend, Schallwand und Muschel als getrennte Teile (ohne Stützmaterial,
verklebt bzw. gesteckt). **Zuerst** `Testring_Bajonett_R.stl` und `Kappe_geschlossen_R.stl` als Probedruck – Klickkraft und Spiel
des Bajonetts sind ausdrücklich noch nicht erprobt.

## Simulationen

Zu Entwurf 6 wurden Simulationen gerechnet, mit denen Entwurf 7 entstand (`simulation/`, Ergebnisse und alle Annahmen in
[`simulation/ERGEBNISSE.md`](simulation/ERGEBNISSE.md)): Einschalt- und Ladeverhalten sowie Heißstecken mit ngspice, die Impedanz des
USB-D+/D−-Paars mit einem 2D-Feldlöser, der Spannungsabfall der Leiterbahnen im Ladeweg mit einem Widerstandsnetz und ein Wärmeüberschlag.
Befunde waren ein zu hoher Spannungsabfall im Ladeweg, Spannungsspitzen beim Heißstecken (Modul, Verstärker, Umschalter) und eine zu
tiefe Schwellenspannung des Umschalters. Entwurf 7 behebt sie mit Dämpfungsgliedern, einem Vorwiderstand am Ladeeingang des Moduls, einem
Schutzwiderstand vor der Verstärkerdiode, einem 4,3-V-Schwellenteiler am TPS2116 und breiteren Bahnen im Ladeweg. Offen bleibt eine
kurze Spannungsspitze am Umschalter (über 6 V in 3 von 9 Kabelfällen; am Muster messen). Alle Werte sind Modellrechnungen mit teils
angenommenen Parametern, **keine Messungen**. Die großen Rohdaten der Läufe (`*.dat`, `*.pkl`) liegen nicht im Repository; die
Skripte erzeugen sie neu (ngspice, Python mit numpy/matplotlib, KiCad-`pcbnew`).

## Platinen bestellen

Beide Platinen sind Ringplatinen (102,8 × 119,8 mm, 2 Lagen, einseitig bestückt), werden **getrennt** bestellt und von JLCPCB als
Economic-PCBA bestückt. Das Bluetooth-Modul FSC-BT1058 gibt es nicht bei JLC/LCSC; es wird selbst bestellt (beim Hersteller
Feasycom) und von Hand aufgelötet (`pcb/ausgabe/handloeten.csv`). Dateien, Formularwerte, Teilelisten und Prüfpunkte stehen in
[`pcb/BESTELLUNG-JLC.md`](pcb/BESTELLUNG-JLC.md); die Kabelbelegung der 7-adrigen Verbindung zwischen den Platinen in
[`pcb/ausgabe/kabel_belegung.md`](pcb/ausgabe/kabel_belegung.md). **Das Dokument sagt ausdrücklich: noch nicht bestellen**, bevor
offene Punkte geklärt sind (siehe unten). Preise und Lagerbestände in der Anleitung sind Schätzungen vom 28./29.10.2026, die neuen Teile von Entwurf 6 (JST SM07B, TPS2116, Schottky) vom 01.12.2026, die von Entwurf 7 (Widerstände, 4,7-µF-Kondensator, alle Basic) vom 05.12.2026.

### Platinen neu erzeugen

`pcb/bauen.sh` baut beide Platinen komplett aus dem Generator neu (Schaltplan, ERC, Netzliste, Platzierung, Routing, DRC,
Prüfungen, Gerber, BOM/CPL, STEP). Voraussetzungen: KiCad 10 (`kicad-cli`, Python-Modul `pcbnew`), Java 21 oder neuer, Python 3,
`freecadcmd` (nur einmalig für die 3D-Bauteilmodelle) und das Routing-Programm **Freerouting** (JAR-Datei selbst laden, z. B. 2.5.0, und
`FREEROUTING_JAR=/pfad/freerouting-2.5.0.jar` setzen oder die Datei nach `pcb/werkzeuge/` legen). Der Lauf überschreibt `pcb/ausgabe/`.

**Fremde Bauteildaten:** Im Repository liegt nur die aus Bibliotheksdaten **abgeleitete Geometrie** der JLC-Bauteile
(`pcb/generator/fremd_footprints.json`, Footprints in `pcb/kopfhoerer.pretty/`); die 3D-Modelle in `pcb/kopfhoerer.3dshapes/`
sind eigene, farbige Nachbauten (`pcb/generator/bauteilmodelle.py`, aus Footprint- und Datenblattmaßen; Feinmaße sind Annahmen, keine Herstellermodelle) bzw. schlichte Quader; das Neu-Erzeugen dieser Modelle mit dem Generator (`freecadcmd`) ist hier ungetestet. Die Platinen lassen sich deshalb **ohne Nachladen** neu bauen. Nur wenn man **neue**
Bauteile aufnehmen will, holt `python3 -I pcb/werkzeuge/easyeda_import.py <Zwischenordner>` die Rohdaten (Internet nötig) und
schreibt nur die abgeleiteten Maße in `fremd_footprints.json`; die Rohdaten gehören ins (ignorierte) Verzeichnis `pcb/zwischen/`.
Datenblätter (z. B. das des FSC-BT1058) und Produktfotos sind nicht Teil des Repositorys; sie sind beim jeweiligen Hersteller
erhältlich.

## Kaufteile

Eine vollständige, geprüfte Stückliste der Mechanik gibt es noch nicht; die Kaufteile sind in den Recherchen und im
Unterlagen verteilt:

| Teil | Stand der Auswahl |
|---|---|
| Treiber 50 mm, ca. 32 Ω | Kandidat Ole Wolff OWR-5088TA-32 (DigiKey); die Entscheidung steht noch aus, siehe [`kaufteile/treiber.md`](kaufteile/treiber.md) |
| Ohrpolster | HD800-Nachbau, Velours (Innenöffnung ca. 76 × 62 mm), siehe [`kaufteile/polster.md`](kaufteile/polster.md); Aufnahme „nach Lieferung vermessen“ |
| Kopfpolster | Kühlgel-Überzug mit Klett-Polster für den Bügel (Hersteller Geekria) |
| Bluetooth-Modul | Feasycom FSC-BT1058, siehe [`kaufteile/elektronik.md`](kaufteile/elektronik.md) |
| Akku | 3× NiMH AAA, Akkukontakte Keystone-Federn Typ 202 (2×), 204 und 238 |
| Federstahlband | 20 × 0,5 mm, ca. 40 cm; Schrauben, Gewindeeinsätze, Stifte (u. a. Passschraube ISO 7379 Bund Ø5, M4-Gewindeeinsatz, Zylinderstift Ø5 × 11, M2-Blechschrauben) |
| Verbindungskabel | 7 Adern 1:1 mit JST-SH-Steckern, SHR-07V-S (Litze AWG 30 ist eine Annahme) |

## Stand und offene Punkte (Unterlagen-Stand 05.12.2026)

**Was geprüft ist:**

- Mechanik: im CAD keine echten Kollisionen im Gesamtmodell v19 (307 Körperpaare geprüft, nur Berührflächen unter 0,02 mm³); für v20/v21 nicht
  neu geprüft (nur Volumen/Bounding-Box und Kontaktflächen der geänderten Körper verglichen). Für v22 wurde geprüft: Platinen kollidieren nicht
  mit Muscheln, Schallwänden, Treibern, Akkuschacht und Kappen; die Tastenkappen berühren die Muschel nur minimal (höchstens etwa 0,025 mm³);
  die Öffnungen liegen an den Lagen der neuen Platinen. Eine volle Paarprüfung aller Körper wurde für v22 nicht wiederholt.
  Platinen passen in die Muscheln. Das ist eine **geometrische Prüfung am Modell**, keine Festigkeits- oder Praxisprüfung.
- Platinen (Entwurf 7): ERC und DRC ohne Fehler und Warnungen, keine offenen Verbindungen (einschließlich Schaltplan-Parität); die Netze
  der neuen USB-, Versorgungs- und Umschalterschaltung (VBUS_R, VBUS_L, VAMP, USB_DP/USB_DN, BT_VCHG, LADER_VIN) wurden in den Netzlisten kontrolliert; eigene
  Prüfungen für Einbau, Siebdruck, Randabstände und Pin-1-Lage liegen in `pcb/ausgabe/`.
- Der Hersteller des Bluetooth-Moduls hat laut eigenen Angaben bestätigt: LDAC (Einzelverbindung) in der Standard-Firmware,
  Line-Out 1 Vrms an 10 kΩ, Umschalten zwischen Quellen per AT-Befehl grundsätzlich machbar; USB-Audio unterstützt die Standard-Firmware
  ebenfalls (Betrieb an 5 V an VCHG, Quelle mindestens 500 mA), ein Firmware-Update über USB nicht.

**Was nicht geprüft oder offen ist:**

- **Nichts ist bestellt, gedruckt, gebaut oder erprobt.** USB-Audio ist nicht ausprobiert. Weder ein Teil gedruckt noch eine Platine gefertigt; die Prüfpunkte „Gerber im
  Viewer ansehen“ und „Bestellung“ sind in der Bestellanleitung offen. Nächster geplanter Schritt war der Probedruck von
  Testring und Kappe.
- **Gewicht:** Ziel 250 g, der letzte berechnete Wert (v17) war etwa 378 g, danach kam noch der Akkuschacht (ca. 15 g) hinzu. Eine
  Gewichtsreduktion ist ausdrücklich noch offen.
- **Firmware:** Die Firmware für den Mikrocontroller (Tastenumschaltung, Laden, LED, Auto-Aus, Erkennen der USB-Buchsen) **existiert noch nicht**; auch das AT-Befehls-Handbuch des Moduls musste erst noch besorgt werden.
- **Zulassung:** Das Bluetooth-Modul hat laut Hersteller keine CE/RED-Konformitätserklärung.
- **Mechanik offen:** Gegenstecker-Länge (Annahme 3 mm), Höhe des Treiberhalter-Rings über der Platine, Kabelwege zur Kappe,
  Tastenkappen-Länge zu den Tasterstößeln (Stößel liegen etwa 0,6–1,75 mm hinter der Kante; die Kappe der Taste „−“ wird außen nicht vom Loch geführt), Kabelkanal für 7 statt 6 Adern, Platz für den Gegenstecker J7, Maße der Akkukontakte 204/238 an der Wand,
  Probedruck von Kappe und Bajonett.
- **Platinen offen (Entwurf 7):** Drehung/Pin 1 des Umschalters U8 (TPS2116) in der JLC-Vorschau; Verhalten des Modul-Laders an VCHG (laut Hersteller nur mit Kundenfirmware aktiv); die Eingänge des Moduls (BT_3V3) können bis etwa 3,4 V erreichen, an den MCU-Eingängen über 1 kΩ (Annahme: unkritisch); Größengrenze für Economic-PCBA am Bestelltag prüfen; Drehung/Pin 1 gepolter Teile in der
  JLC-Vorschau; Pinlage der seitlich abstrahlenden RGB-LED am Muster prüfen; die optionale U.FL-Antenne wirkt nur, wenn der
  0-Ω-Widerstand auf dem Modul umgesetzt wird.
- **Kosten:** Die Bestellkosten (etwa 150–180 USD für zwei Sätze, ohne Steuer; die Extended-Rüstgebühren stiegen mit Entwurf 6 von 48 auf 57 USD) sind eine Schätzung.
- Viele Maße (Polster, Treiber, Akkukontakte, Kabel) sind Annahmen oder Datenblattwerte und nicht am Teil gemessen.

Der Entwurf ist auf einen bestimmten Kopf ausgelegt; die Maße sind nicht Teil der Veröffentlichung. Für andere Köpfe muss der
Verstellbereich neu ausgelegt werden (der Generator `cad/kopfhoerer_v18.py` liest die Maße aus den Umgebungsvariablen
`KOPFBREITE`, `BUEGELWEG` und `OHR_H`).

## Lizenz

Der Hardware-Entwurf steht unter der **CERN Open Hardware Licence Version 2 – Weakly Reciprocal (CERN-OHL-W v2)**, der
Programmcode (Generator, Werkzeuge, Bauskript, CAD-Skripte) unter der **GNU General Public License Version 3 oder später**. Die
Lizenztexte enthalten [`LICENSE`](LICENSE) und [`LICENSE-GPL-3.0.txt`](LICENSE-GPL-3.0.txt); Kurzfassung und Ausnahmen
(KiCad-Bibliotheken, Herstellerdaten, fremde Modelle) enthält [`LIZENZ.md`](LIZENZ.md). Hinweis: Die Schaltung lädt NiMH-Akkus; Fehler im Entwurf können Akkus oder
Geräte beschädigen.

## Hinweis zu Marken

Dieses Projekt steht in keiner Verbindung zu Feasycom, JLCPCB, LCSC, Creality, beyerdynamic, Sennheiser, Dekoni, Geekria, Ole Wolff,
Keystone, Texas Instruments, WCH, JST oder anderen genannten Herstellern. Marken- und Produktnamen dienen nur der Bezeichnung der
Teile, mit denen der Entwurf zusammenarbeiten soll. Vorbild und Anregungen (z. B. ein beyerdynamic-DT-990-PRO-Kopfhörer) werden nur
im Text erwähnt; Produktfotos sind nicht enthalten.
