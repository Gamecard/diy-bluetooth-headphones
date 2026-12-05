# Lehren aus der K2-CM5-Trägerplatine (Alpha 1, Okt. 2026) – Pflichtregeln für die Kopfhörer-Platine

**Maßgeblich ist der persönliche JLC-Bestell-Leitfaden des Autors (12-Punkte-Checkliste; nicht Teil dieses Repos) – vor der
Bestellung vollständig lesen und abarbeiten.** Werkzeuge dort: `randabstand_pruefen.py`, `pin1_liste.py` (beide liegen in `pcb/werkzeuge/`) und
`jlc_produktionsdatei_pruefen.py` (nicht im Repo) – in `bauen.sh` einbinden.

Quellen: K2-Projekt `KOMPROMISSE-UND-OFFENE-PUNKTE.md`, `BESTELLUNG-JLC.md`, Nutzer-Rückmeldungen (Memory).
Jede Regel soll, wo möglich, als **automatische Prüfung im Generator** (`bauen.sh`) laufen – nicht nur als Notiz.

| # | Was beim K2 schiefging | Regel für den Kopfhörer | Prüfung |
|---|---|---|---|
| 1 | Option „ab Werk an“ als Stiftleiste + Jumper – JLC steckt keine Kappen | Werk AN = geschlossene Lötbrücke, Werk AUS = offene Lötbrücke, nie Jumper | Generator: kein Footprint `PinHeader*`/`Jumper:*Pin*` erlaubt |
| 2 | JLC setzte automatisch 7-mm-Ränder + **V-Cut**, obwohl Remark „Mausbisse, kein V-Cut“ verlangte; Stecker standen an der Kante | **Nutzen selbst zeichnen** (gefräste Schlitze + Mausbisse, Ränder, Fiducials, Werkzeuglöcher), „Panel by Customer“ bestellen; USB-C nur an einer Kante ohne Rand; sonst ≥ 3 mm Abstand zur Kante | Generator: Abstand jedes Bauteils zur Rand-/Trennkante; USB-C-Überstand nur an der freien Kante |
| 3 | Unterschied erst in der JLC-Produktionsdatei bemerkt | **„Confirm Production File“ immer mitbestellen** und die JLC-ZIP prüfen (vcut/ko/tl) | Bestell-Checkliste |
| 4 | Messpads ohne Beschriftung (Verwechslungsgefahr) | Jedes Testpad mit lesbarem Siebdruck-Kürzel (3V0, GND, VBAT, VSYS, SWIO, TX, RX …) | Generator: Siebdruck-Wächter (jedes TP hat Text) |
| 5 | Referenzen ohne Endziffer → „J9b?“ im Export | Referenzen immer Buchstabe(n) + Zahl (LB1, TP3 …) | Generator: Regex-Prüfung |
| 6 | Lagerbestand knapp (ausverkauft-Gefahr) | Bestand am Bestelltag prüfen, knappe Teile mit Ersatzteil im Generator hinterlegen (z. B. TPA6132A2 → TPA6130A2) | Skript fragt JLC-Bestand ab, Warnung < 200 Stk. |
| 7 | MSOP-10 mit 0,15 mm Padabstand = JLC-Minimum | Footprints mit ≥ 0,2 mm Padabstand bevorzugen, Minimum nur wo unvermeidbar und dokumentiert | DRC-Regel + Liste |
| 8 | Bestellanleitung musste Felder raten | Bestellanleitung `BESTELLUNG-JLC.md` mit jeder Formularoption und Begründung, Schätzungen markiert | – |
| 9 | Kleine Platine (< 70 mm) → Standardbestückung verlangt Ränder | Kleine Platine ohnehin im eigenen Nutzen (z. B. 4 Stück) → ≥ 70 × 70 mm ohne JLC-Ränder | Generator: Nutzen-Maße |
| 10 | **26 Teile in der JLC-Vorschau falsch gedreht** (eigene/KiCad-Footprints mit anderer Nullstellung) | Für alle von JLC bestückten Teile **Footprints aus der JLC-/EasyEDA-Bibliothek** (easyeda_import) – oder Korrekturtabelle `JLC_DREHUNG` je Teilenummer. Entwurf 1 nutzt noch KiCad-Standard-Footprints → **vor dem Layout umstellen** | Generator: jedes JLC-Teil hat EasyEDA-Footprint oder Eintrag in JLC_DREHUNG |
| 11 | DFM-Prüfung aufwendig | **Pin-1-/Kathoden-/Polungsmarke** im Bestückungsdruck bei jedem gepolten Teil, Stecker mit „1“ + Signalnamen | Siebdruck-Wächter |
| 12 | Röntgen-Rückfrage (USB-C) | **X-ray gleich mitbestellen** für verdeckte Lötstellen: hier WQFN-20 (U2), WSON-8 (U5), ggf. USB-C | Bestell-Checkliste |
| 13 | Nachzahlung 96 h, Rückfrage-Mails | Rückfragen binnen 1 Tag beantworten (Vorlagen im Leitfaden §5), Supplement binnen 96 h zahlen | – |
| 14 | PCB vor DFM freigegeben; „Yes“ vorausgewählt | Erst Produktionsdatei **und** Bestückungs-DFM prüfen, dann freigeben; Freigabe nur nach ausdrücklichem OK des Users | – |
| 15 | Kommentar > 500 Zeichen abgeschnitten | Kommentare kurz, Länge vorher prüfen | – |

Zusätzlich für dieses Projekt:
- BT-Modul wird nicht von JLC bestückt → Footprint gut handlötbar (Pads 0,5 mm über das Modul hinaus), Bestückungshinweis im Siebdruck.
- Antennen-Keep-out des Moduls auf allen Lagen und im Nutzen (keine Mausbisse/Ränder vor der Antenne).
- Vor der Bestellung: Platine als 3D-Modell ins CAD (SolidCraft) einsetzen und Passung in der Muschel prüfen (USB-C-, Tasten-, LED-Öffnungen).
