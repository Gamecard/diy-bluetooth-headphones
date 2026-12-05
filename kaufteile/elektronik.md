# Elektronik – Recherche 28.10.2026

Fertigung: JLCPCB fertigt + bestückt. Ungeprüftes ist markiert.

## Bluetooth-Modul

| Modul | Chip | Codecs | KH-Verstärker | Lader | Bauform | Config | Preis/Lager | JLC/LCSC |
|---|---|---|---|---|---|---|---|---|
| **Microchip BM83SM1-00AB** (Favorit) | IS2083BM | SBC, AAC | ja, Stereo, kapazitätsfrei (AOHPL/R/M), SNR 95 dB, 16/32 Ω spezifiziert | ja, bis 350 mA, NTC | 32×15×2,5 mm, Castellated (handlötbar), Antenne + Schirm auf Modul | kostenlos: IS208x Config Tool + isUpdate über UART, DFU USB, OTA; SDK frei | DigiKey 150-BM83SM1-00AB-ND, 11,70 €, 556 St. | nicht gelistet → Global Sourcing / Consigned / selbst nachlöten |
| Feasycom FSC-BT1026D | QCC3034 | SBC, AAC, aptX, aptX HD | ja, differentiell | ja | 13×26,9 mm, Stamp | AT-Firmware via UART; eigene FW nur mit Qualcomm-ADK (Lizenz) | DigiKey 20,31 €, Lager 0 | nicht gelistet |

- BM83: FCC/ISED/CE/MIC/KCC/NCC, QDID 134083. Streaming ca. 12 mA @ 3,8 V (ohne Last/LEDs) → 500 mAh grob 30–35 h (ohne Verstärkerlast, Schätzung).
- Ausgangsleistung an 32 Ω im Datenblatt nicht als Zahl angegeben. Mit OWR-5088TA-32 (113 dB @ 1 mW lt. Datenblatt) reicht bereits ~1 mW für sehr laut → unkritisch.
- QCC3034 bei Qualcomm „Not for new design“.
- Datenblatt BM83 DS70005402C: https://static.chipdip.ru/lib/292/DOC011292890.pdf
- Testboard: MikroElektronika BT Audio 3 Click (MIKROE-4947, BM83). Tindie BM83-Breakout (cburgess129) mit Beispielkonfigurationen (Repo ungeprüft).
- DIY-Referenz: Hackaday 2018, Vintage-KH mit BM62 (Vorgänger) umgebaut – Programmieren „mühsam“.

## Begleitteile

| Teil | Wahl | Quelle |
|---|---|---|
| Lader | im BM83 integriert (ADAP_IN an VBUS) – extern nur falls nötig: MCP73831T-2ACI/OT (LCSC C424093) oder TP4056 (C16581) | JLC Extended |
| USB-C | TYPE-C 16PIN 2MD(073), LCSC **C2765186** (~1 Mio. Lager) oder HRO TYPE-C-31-M-12 C165948; CC je 5,1 kΩ | JLC Extended |
| Akku | 1S-LiPo-Pouch mit Schutzplatine, 400–600 mAh, Stecker JST-PH; **in DE kaufen** (DigiKey-Fund USE-702528-500PCBJST ist Marketplace mit 217 € Zusatzversand → ungeeignet). Größe nach Muschel-Innenraum festlegen | offen |
| NTC, Taste, LED | Kleinteile JLC | – |
| USB-UART-Adapter (3,3 V) | für Konfiguration des BM83 | vorhanden? |

# NEU 28.10.2026: aptX/aptX HD + Multipoint + Reichweite (BM83 fällt raus)

| Modul | Chip | Codecs | Ausgang | Lader | TX / RX | Antenne | Bauform | Preis |
|---|---|---|---|---|---|---|---|---|
| **Feasycom FSC-BT1058** (Favorit) | QCC5181 | aptX, aptX HD, LDAC, LC3; Adaptive nur mit Lizenzschlüssel | KH-Treiber Class-AB/D, differentiell (BTL) | ja, 200 mA | **+15 dBm (Class 1)** / −96,5 dBm | auf Modul, extern per 0-Ω-Brücke | 13×26,9 mm, 52 Stempel-Pads | 13,90 $ feasystore.com |
| FSC-BT1038B (Ersatz) | QCC3084 | aptX, HD, Lossless, LC3 | differentiell Line | ja | +10 / −96 dBm | wie oben | gleiche Bauform | 10,90 $ |
| FSC-BT1104QI | QCC3095 | aptX, HD, AAC, LDAC | differentiell Line | ja | +10 / −93 | wie oben | 12×17 LGA | ? |
| FSC-BT1026D | QCC3034 (NRND) | aptX, HD ab Werk lizenzfrei | differentiell | ja | +9 | wie oben | gleiche Bauform | 6,90 $ / DigiKey 0 Lager |

- Keine LCSC-Nummern → Bezug feasystore.com (oder Feasycom-AliExpress/Alibaba), dann JLC Consigned oder selbst löten (Stempel-Pads am Rand = handlötbar).
- Werksfirmware: AT-Befehle UART 115200, `AT+A2DPCFG` schaltet Codecs. Keine ADK-Lizenz nötig. Tasten NICHT konfigurierbar (nur Ein/Aus), LED0 Status → **MCU auf der Platine Pflicht** (Tasten → AT-Befehle).
- Multipoint: in keiner AT-Doku. Ersatz per MCU: `AT+PAUSE` → `AT+A2DPDISC` → `AT+A2DPCONN=<MAC B>` (`AT+PLIST` listet bis 8 Geräte) = Umverbinden, geschätzt 1–3 s Pause (unbelegt). Echtes Multipoint ggf. per Kundenfirmware (Feasycom „customization“) – anfragen.
- Ausgänge differentiell → Treiber 4-adrig anschließen (keine gemeinsame Masse).
- CE nur bei BT1026D genannt; bei BT1058 anfragen. aptX-HD-Lizenz im Preis bei BT1058 nicht ausdrücklich bestätigt – anfragen.
- Gängige Linux-Audiostacks (PipeWire) können kein aptX Adaptive senden (Issue https://gitlab.freedesktop.org/pipewire/pipewire/-/issues/2656), aptX/HD/LDAC ja.
- Quellen: https://www.feasycom.com/product/fsc-bt1058/ · Datenblatt https://document.feasycom.com/docs/datasheet/BT1058/FSC-BT1058_Datasheet_EN.pdf · AT https://document.feasycom.com/docs/audio/BT1058_EN/latest/at-cmd-set.html · Shop https://www.feasystore.com/product/fsc-bt1058/

# Weltweite Modul-Recherche (28.10.2026, Stand vor LDAC-Priorität)

- Kein Modul erfüllt nachweislich aptX HD + dokumentiertes Multipoint + freie Konfiguration + Class 1.
- Feasycom **FSC-BT1104QI** (QCC3095): SBC/AAC/aptX/HD/Adaptive/**LDAC**/LE Audio, AT-Befehle, +10 dBm, ext. Antenne möglich; Multipoint nicht dokumentiert; KH-Verstärker/Lader nicht belegt. https://www.feasycom.com/product/fsc-bt1104qi/ · AT: https://document.feasycom.com/docs/audio/BTAUD_QCC_EN/latest/_downloads/9d69282ec54d7bc1630880364f8cb715/FSC-BTAUD-QCC_AT_Command_Set.pdf
- Ebyte EWM104-BT3040(I2S) (QCC3040, nur I2S, ~4,5 $), EWM104-BT3095 (QCC3095, Daten fehlen).
- TinySine TS3008C: Multipoint 2 Quellen belegt, aber nur aptX (kein HD/LDAC). TS3031: aptX HD, Class 1, ausverkauft.
- JieLi JL7018 (FiiO EH11): LDAC + SBC, kein aptX. Airoha/BES/Realtek/Actions: SDK unter NDA, keine frei bestellbaren Module mit belegtem LDAC gefunden.
- nRF5340: kein BT Classic → kein A2DP.
- Qualcomm-ADK nur mit Firmenkonto → Konfiguration nur über Modulhersteller-AT-Firmware.
- Nachrecherche mit LDAC als Muss läuft.

# Open-Source-Weg ESP32/BTstack (28.10.2026) → für Alltag VERWORFEN

- ESP-IDF-Sink: nur SBC (AAC ab IDF 6.1), kein aptX/LDAC; Multipoint im Beispiel max. 1 Quelle. Einziges aptX-Projekt (tosa-no-onchan/esp32-ble-a2dp_sink-aptx) rauscht laut Autor.
- BTstack: kein aptX/LDAC-Decoder, aber Vendor-Endpunkte möglich; Lizenz privat frei. libfreeaptx LGPL (aptX/HD). LDAC-Decoder nur libldacdec (reverse-engineered, PC, frühes Stadium) → LDAC praktisch nicht machbar.
- Strom ESP32 beim Streaming ~101–103 mA → 500 mAh nur ~3,5–4,5 h. TX +9 dBm, ESP32-WROOM-32UE mit U.FL.
- Begleitteile falls doch: PCM5102A C107671, ES8388 C365736, TPA6132A2 C69901, TP4056 C16581.
- Fazit: nur als Lernprojekt; Fertigmodul mit Audio-SoC klar besser.

# Nachrecherche LDAC = Muss (28.10.2026)

- Microchip **IS2083BM-2L2**: LDAC (nur Variante -2L2, Lizenz im Chip), Class 1 +11 dBm, Lader 350 mA, Multi-Link (A2DP max. 3), Config-Tool-GUI; ABER: BGA-SoC (eigenes HF-Layout), KEIN Analogausgang (I²S-DAC + Verstärker nötig), SDK nur über Vertrieb, bei Mouser/DigiKey/LCSC nicht gefunden. Datenblatt: https://ww1.microchip.com/downloads/aemDocuments/documents/WSG/ProductDocuments/DataSheets/IS2083-Bluetooth-Stereo-Audio-SoC-Data-Sheet-DS70005403D.pdf
- LDAC-Module mit Qualcomm: FSC-BT1104QI (QCC3095), FSC-BT1026E (QCC5125), Easy Core EM6C875B (CSR8675, LDAC nur digital), MuYu MY-BT301C (QCC5125, Seite nicht abrufbar). Plus bekannt: **FSC-BT1058 (QCC5181)**.
- LDAC + Multipoint: bei vielen Geräten deaktiviert (EarFun, Cambridge, Technics, Soundcore); Sony WH-1000XM5 per FW nachgerüstet (~660 kbit/s). Für keines der Module belegt.
- **ENTSCHEIDUNGSVORSCHLAG: FSC-BT1058** (LDAC + aptX HD, +15 dBm stärkstes, KH-Treiber + Lader integriert, AT-Befehle frei). Umschalten PC/Handy per MCU (Umverbinden) falls kein echtes Multipoint; Anfrage an Feasycom: `notizen/anfrage-feasycom.txt`.

# Nachtrag Open-Source LDAC (28.10.2026)

- Es GIBT einen ESP32-LDAC-Sink: https://github.com/WillyBilly06/ESP32-A2DP-SINK-WITH-CODECS-UPDATED (MIT, gepatchtes Bluedroid/ESP-IDF 5.5.2, ESP32-WROOM ohne PSRAM; LDAC bis 990 kbit/s/96 kHz/24 bit, aptX/HD/LL, AAC, Opus, SBC; I²S → PCM5102A). Schwesterprojekt ESP32-S31-A2DP-Codecs (ESP-IDF 6.1, LDAC/LHDC v5/LC3plus).
- Haken: Ein-Personen-Hobbyprojekt, Decoder-Herkunft rechtlich unklar (Dateien `*.o.c`, evtl. rückübersetzt – Vermutung), CPU am Limit (README: Stottern bei 96 kHz), kein Multipoint, Strom > 100 mA → < 4 h mit 500 mAh, offene Issues (#14 linker Kanal nur Bass).
- Bewertung: nur als Experiment (Devboard + PCM5102A für ein paar €). Hauptweg bleibt FSC-BT1058.

# FSC-BT1058 Datenblatt ausgewertet (28.10.2026, lokale Kopie: kaufteile/FSC-BT1058_Datasheet_EN.pdf)

- **„NOTE: FSC-BT1058 does not support 16/32 ohm headphones“** (Kap. 4.10.1) → Ausgang ist differentieller Line-Out (1000 mV typ. @ 0 dBFS, 10 kΩ). Referenzschaltung: „connect to power amplifier“. → **Externer Kopfhörerverstärker nötig.** Kandidat: TI **TPA6132A2RTER** (LCSC C69901, differentielle Eingänge, DirectPath = massebezogener Ausgang ohne Koppel-C, 25 mW @ 16 Ω) → Treiber dann klassisch 3-adrig (L, R, Masse).
- Versorgung: VBAT_IN 2,8–4,3 V, VDD_IO 1,7–3,3 V, VCHG 5 V (USB). VDD_USB/3.3V_OUT max. 50 mA. Strom laut DB < 5 mA Play (10 kΩ Last) – plus Verstärker.
- Lader intern max. 200 mA, **Default AUS** (Aktivierung per Firmware/AT unklar → Feasycom fragen; Alternativ externer Lader).
- Pin 37? „Regulator enable / Multifunction button“ (VBAT-tolerant): nach VBAT/VDD_IO ≥100 ms low, dann ≥100 ms high zum Start → MCU oder Taste.
- UART 115200 8N1 (BT_TX PIO5 Pin 13, BT_RX PIO4 Pin 14, CTS/RTS Pin 15/16). LED0–LED3 PWM. 4 ADC. I²C (PIO20/21).
- Externe Antenne: Pin 51 EXT_ANT, 0-Ω-Widerstand auf Modul umsetzen (oder Feasycom).
- Maße 13 × 26,9 × 2,2 mm, Pitch 1 mm. TX +15 dBm @ 3,7 V, RX −96,5 dBm.
- Codec-Liste im DB-Text nennt LE Audio, aptX, aptX HD, aptX Adaptive (Lizenzschlüssel), SBC, AAC; Feature-Liste: „Qualcomm LE Audio, aptX and aptX HD Audio, LDAC“; Tabelle 2-1 (Audio CODEC) nennt LDAC NICHT → in Anfrage bestätigen lassen.

## Akkukontakte (29.10.2026)
| Teil | Menge | Zweck | Quelle |
|---|---|---|---|
| Keystone 202 (AAA, Doppel-Blattfeder, Snap-on) | 2 | Reihenbrücken 1+→2−, 2+→3− | DigiKey 36-202-ND |
| Keystone 204 (AAA, Einzel-Blattfeder, Snap-on) | 1 | Minus-Ende (Akku 1 unten) | DigiKey (Keystone 204) |
| Keystone 238 (AAA, Flachkontakt, Snap-on) | 1 | Plus-Ende (Akku 3 oben) | DigiKey (Keystone 238) |
Alle klemmen auf eine 1,52–1,78 mm dicke Wand (Schacht: 1,6 mm). Ersatz je 1 Stück extra einplanen.

## Gabel-Lagerung (29.10.2026)
| Teil | Menge | Zweck |
|---|---|---|
| Passschraube ISO 7379 Bund Ø5 × 8, Gewinde M4 (z. B. Blohm 27419 „ähnlich ISO 7379“) | 4 | Kippachse Gabel ↔ Muschel |
| Gewindeeinsatz M4, Länge 8,1, Loch Ø5,6–5,7 | 4 | in den Naben der Muscheln |
| Zylinderstift ISO 2338 Ø5 × 11 (m6) | 2 | Drehachse Gabel ↔ Schiene (eingepresst) |
| Ersatz je +1 | | |
