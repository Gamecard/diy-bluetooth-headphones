# Lizenz – Eigenbau-Bluetooth-Kopfhörer (Mechanik, Platinen L und R)

Gilt für dieses Repository ab dem Stand vom 01.12.2026 (Unterlagen-Stand 01.12.2026):

- `cad/` – Mechanik (CAD v23): SolidCraft-Modell, STEP der Baugruppe, STL der Druckteile, Skripte zum Erzeugen und zum
  Einsetzen der Platinen.
- `pcb/` – Elektronik (Entwurf 7): Platinen L und R mit Schaltplan, Layout, Gerber- und Fertigungsdaten, Stückliste,
  Bestückungsdaten, Bilder und Beschreibungen (Hardware-Entwurf) sowie der Programmcode, aus dem die Platinen erzeugt werden
  (Software).
- `kaufteile/`, `notizen/`, `bilder/` – Beschreibungen, Recherchen und Bilder.

## Zwei Lizenzen: Hardware und Software

| Teil | Dateien | Lizenz |
|---|---|---|
| **Hardware-Entwurf** | KiCad-Dateien, Gerber- und Fertigungsdaten, Stücklisten, CAD-Modell, STEP/STL, Bilder, Beschreibungen, Datendateien des Generators (`*.json`, `*.txt`) | CERN-OHL-W v2, Text in [`LICENSE`](LICENSE) |
| **Software** | Programmcode in `pcb/` (`generator/`, `werkzeuge/`, `bauen.sh`) und `cad/` (`kopfhoerer_v18.py`, `platinen_einsetzen.py`, `werkzeug/`) – jede dieser Dateien trägt die Zeile `SPDX-License-Identifier: GPL-3.0-or-later` | GNU General Public License Version 3 oder später, Text in [`LICENSE-GPL-3.0.txt`](LICENSE-GPL-3.0.txt) |

Die mit dem Programmcode **erzeugten** Dateien (Schaltplan, Platine, Fertigungsdaten, CAD-Modell) sind Hardware-Entwurf und
stehen unter der CERN-OHL-W v2, nicht unter der GPL.

## Lizenz des Hardware-Entwurfs

Der Entwurf steht unter der **CERN Open Hardware Licence Version 2 – Weakly Reciprocal (CERN-OHL-W v2)**,
SPDX-Kennung `CERN-OHL-W-2.0`. Der vollständige, maßgebliche Lizenztext liegt in der Datei [`LICENSE`](LICENSE)
(Quelle: <https://ohwr.org/cern_ohl_w_v2.txt>).

### Hinweis nach der Lizenz (Notice)

```
Copyright Gamecard 2026.

This source describes Open Hardware and is licensed under the CERN-OHL-W v2.

You may redistribute and modify this source and make products using it under
the terms of the CERN-OHL-W v2 (https://ohwr.org/cern_ohl_w_v2.txt).

This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING
OF MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE.
Please see the CERN-OHL-W v2 for applicable conditions.

Source location: https://github.com/Gamecard/diy-bluetooth-headphones

As per CERN-OHL-W v2 section 4, should You produce hardware based on this
source, You must where practicable maintain the Source Location visible on
the board or other products you make using this source.
```

### Was das praktisch heißt (Kurzfassung, maßgeblich ist der Lizenztext)

- **Erlaubt:** nachbauen, ändern, weitergeben und auch verkaufen – privat wie gewerblich.
- **Bedingung (schwach wechselseitig):** Wer den Entwurf ändert und geänderte Dateien oder danach gebaute Platinen
  weitergibt, muss die geänderten Quelldateien dieses Entwurfs unter derselben Lizenz zugänglich machen und die Hinweise
  (Urheber, Lizenz, Quellort) erhalten. „Quelldateien“ sind hier die KiCad-Dateien, die Fertigungsdaten und das CAD-Modell;
  der Programmcode, der die Platinen erzeugt, steht unter der GPL (siehe unten).
- **Nicht erfasst:** fremde Teile, die nur zusammen mit dem Entwurf verwendet werden – ein anderes Gerät, eine
  übergeordnete Schaltung oder Software, die die Platinen nur benutzt, muss nicht offengelegt werden.
- **Beim Weitergeben von Platinen:** den Quellort der (geänderten) Unterlagen angeben, möglichst sichtbar auf der Platine
  oder in der Begleitdokumentation.

## Lizenz der Software

Der Programmcode ist freie Software: Er darf unter den Bedingungen der **GNU General Public License**, wie von der Free
Software Foundation veröffentlicht, weitergegeben und verändert werden – Version 3 der Lizenz oder (nach Wahl) jede
spätere Version (SPDX-Kennung `GPL-3.0-or-later`). Der vollständige Lizenztext liegt in
[`LICENSE-GPL-3.0.txt`](LICENSE-GPL-3.0.txt) (Quelle: <https://www.gnu.org/licenses/gpl-3.0.txt>).

```
Copyright (C) 2026 Gamecard

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public
License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later
version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied
warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.
```

Kurz: benutzen, ändern und weitergeben ist erlaubt; wer geänderten Code weitergibt, muss ihn ebenfalls unter der GPL
offenlegen.

## Was NICHT unter diesen Lizenzen steht

- **KiCad-Bibliotheken:** Symbole, Footprints und 3D-Modelle aus den KiCad-Standardbibliotheken bleiben unter deren Lizenz
  (CC BY-SA 4.0 mit der Ausnahme, dass sie in eigenen Entwürfen ohne weitere Auflagen verwendet werden dürfen). Sie liegen
  nicht als Dateien im Repository; die Platinen-STEP-Dateien (`pcb/ausgabe/kopfhoerer_platine_*.step`) und das
  CAD-Modell (`cad/kopfhoerer_v23.sc`, `cad/kopfhoerer_v23_baugruppe.step`) enthalten daraus aber die Gehäuseformen
  einfacher Bauteile (Widerstände, Kondensatoren, SOT-23, TSSOP-20, WQFN-20, JST-SH-Stecker).
- **Herstellerdaten:** Datenblätter (z. B. des Bluetooth-Moduls von Feasycom), aus Bauteildatenbanken geladene Rohdaten,
  Produktfotos und Teilenummern gehören den jeweiligen Herstellern bzw. Anbietern und liegen nicht in diesem Repository. Im
  Entwurf selbst steckt daraus nur die abgeleitete Geometrie (Padmaße, Bohrungen, Umrisse, Bauhöhen in
  `pcb/generator/fremd_footprints.json` und `pcb/kopfhoerer.pretty/`); die 3D-Modelle in `pcb/kopfhoerer.3dshapes/` sind
  eigene, farbige Nachbauten (`pcb/generator/bauteilmodelle.py`) aus Footprint- und Datenblattmaßen, Feinmaße sind Annahmen; Herstellermodelle sind nicht enthalten (übrige Dateien dort: schlichte, selbst erzeugte Quader). Wer neue Bauteile aufnehmen will, lädt die Rohdaten selbst nach
  (`pcb/werkzeuge/easyeda_import.py`).
- **Fremde Modelle:** Treiber, Ohrpolster, Kopfpolster, Akkus, Akkukontakte und Schrauben erscheinen im CAD-Modell nur als
  eigene Platzhalter-Körper (Namen `…_Platzhalter`, `Treiber_L/R`); Modelle der Hersteller sind nicht enthalten.
- **Marken:** Hersteller- und Produktnamen (z. B. Feasycom, JLCPCB, LCSC, JST, beyerdynamic, Sennheiser, Dekoni, Creality)
  dienen nur der Bezeichnung. Dieses Projekt steht in keiner Verbindung zu den genannten Herstellern.

## Status

Der Entwurf ist ein **Konstruktionsstand**: Nach den Unterlagen (Stand 01.12.2026) wurden weder Platinen bestellt noch
Teile gedruckt oder der Kopfhörer aufgebaut und erprobt; die MCU-Firmware existiert noch nicht, USB-Audio (laut Herstellerauskunft von der Standard-Firmware des Moduls unterstützt) ist nicht erprobt. Der Entwurf kann Fehler enthalten. Es gibt keine Zusage, dass danach
gefertigte Teile funktionieren, passen oder sicher sind.

Hinweis für den Nachbau: Die Schaltung arbeitet mit Akkus (NiMH, Ladeschaltung) und wird am Kopf getragen; Fehler können Geräte oder Akkus beschädigen,
im ungünstigen Fall Hitze oder Brand verursachen. Das Bluetooth-Modul des Entwurfs besitzt nach Angabe des Herstellers
keine CE/RED-Konformitätserklärung; eigene Geräte aus diesem Entwurf sind nicht zugelassen und nicht geprüft.

---

**English summary:** Hardware design of a DIY Bluetooth headphone (3D-printed mechanics, two PCBs), not yet built or tested.
Hardware design files are licensed under CERN-OHL-W v2 (weakly reciprocal), see `LICENSE`; program code (generators, tools,
build script) under GPL-3.0-or-later, see `LICENSE-GPL-3.0.txt`. KiCad library parts,
manufacturer data and third-party models are not covered by this licence.
