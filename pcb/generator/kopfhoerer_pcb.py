#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
Kopfhörer-Elektronik auf ZWEI Platinen (L = linke Muschel, Ladeteil; R = rechte Muschel, Hauptteil) –
Schaltplan-Generator für KiCad 10 (Stand 29.10.2026, Layout-Entwurf 6 = Ringplatinen 2 Lagen, 5 Tasten, USB-C rechts mit USB-Audio; ältere Stände in ../archiv/).

Welche Platine erzeugt wird, bestimmt die Umgebungsvariable KH_PLATINE (L oder R, Vorgabe R). Beide Platinen teilen
sich die Projekt-Bibliothek (kopfhoerer.kicad_sym, kopfhoerer.pretty) und die Bibliothekstabellen; jede hat eigene
Projektdateien kopfhoerer_L.* bzw. kopfhoerer_R.*. Verbunden sind sie über ein 7-adriges Kabel durch den Bügel
(Tabelle KABEL, J6 auf L <-> J7 auf R, Pin 1 = Pin 1).

Erzeugt aus den Bauteil- und Netzdefinitionen dieser Datei ein vollständiges KiCad-Projekt. Grundlage:
../SCHALTUNG.md (verbindliche Soll-Schaltung), ../bauteile.md, ../KONZEPT.md und die Datenblatt-Referenzschaltungen
(Werte-Herleitung siehe Abschnitt „Werte“). Aufbau und Hilfsfunktionen stammen aus dem Generator des K2-CM5-Trägers.

  schaltplan            -> Projektdatei, Bibliothekstabellen, Projekt-Symbole/-Footprints, Schaltplan (KH_PLATINE)
  pruefe-netzliste N    -> Netzlisten-Wächter: Netzliste N gegen die Soll-Belegung (SOLL_NETZE) + Regeln
  pruefe-kabel NL NR AUS -> Kabel-Wächter: J6 (L) und J7 (R) Pin für Pin gegen KABEL, schreibt AUS (Markdown)
  bericht-erc J         -> ERC-Zusammenfassung aus kicad-cli-JSON (Abbruch bei Fehlern)
  pins                  -> Tabelle der MCU-Pinbelegung (für PINBELEGUNG.md)

Normalerweise nicht direkt aufrufen, sondern ../bauen.sh benutzen.
"""
import json
import math
import os
import re
import sys
import uuid
from pathlib import Path

HIER = Path(__file__).resolve().parent
PROJ = HIER.parent
SYMDIR = Path("/usr/share/kicad/symbols")
PLATINE = os.environ.get("KH_PLATINE", "R").upper()
if PLATINE not in ("L", "R"):
    raise SystemExit("KH_PLATINE muss L oder R sein")
PROJEKT = f"kopfhoerer_{PLATINE}"
LIB = "kopfhoerer"                     # Projekt-Symbol- und Footprint-Bibliothek (gemeinsam für L und R)
TITEL_JE = {"R": "Kopfhörer-Platine R, rechte Muschel (BT1058 + TPA6130A2 + CH32V003 + USB-C)",
            "L": "Kopfhörer-Platine L, linke Muschel (USB-C Reserve + NiMH-Lader BQ25172)"}
TITEL = TITEL_JE[PLATINE]
STAND = "Entwurf 6 (Ringplatinen, 2 Lagen, USB-C rechts)"
DATUM = "2026-12-01"
DATUM_DE = "01.12.2026"
NS = uuid.UUID("3f6a0c52-1d7e-4b8a-9e21-6c4d2b7f0a93")

# =============================================================================
#  WERTE – aus den Datenblatt-Referenzschaltungen berechnet (Formeln mit Quelle)
# =============================================================================
# --- BQ25172 (TI SLUSDY5, Juni 2022) -------------------------------------------------------------------------
# ISET: I_CHG = K_ISET / R_ISET, K_ISET = 300 A·Ω (typ., 270…330), gültig 375 Ω … 30 kΩ.
#       Ziel 80 mA (0,1 C, KONZEPT.md) -> R = 300 AΩ / 0,080 A = 3750 Ω -> E96 3,74 kΩ -> I = 80,2 mA (72…88 mA).
LADESTROM_SOLL = 0.080
K_ISET = 300.0
R_ISET = 3740.0
# VSET (Tabelle 7-2): 24 kΩ = 3 Zellen (ohne Erhaltungsladung); 18 kΩ wäre „3 Zellen + intermittent charge“.
#       Überspannungsabschaltung VOUT_OVP = 1,70 V/Zelle -> 5,1 V für 3 Zellen.
R_VSET = 24000.0
# TMR (Tabelle 7-1): 8,2 kΩ = 16 h Sicherheitstimer (0,1 C × 16 h = 1,6 C Lademenge, übliche C/10-Ladung).
#       Achtung DB 7.3.2.1: In thermischer Regelung läuft der Timer mit halbem Takt.
R_TMR = 8200.0
# TS (Pin 3): DB Tabelle 5-1 „Connect a NTC thermistor directly from TS to GND (103AT-2)“ – KEIN Teiler-Netzwerk.
#       I_TS = 38 µA: heiß 45 °C bei V_TS = 0,188 V -> R_NTC = 4,95 kΩ; kalt 0 °C bei 1,04 V -> 27,4 kΩ.
#       Murata NCP18XH103 (B = 3380 K, LCSC C13564): R(45 °C) ≈ 4,9 kΩ, R(0 °C) ≈ 27 kΩ -> passt zu 103AT-2.
#       Ohne NTC (J3 offen) klemmt TS auf 2,6 V = „kalt“ -> keine Ladung (sicherer Zustand). Ersatz-10 kΩ über
#       Lötbrücke LB7 (offen) laut DB „If TS function is not needed, connect an external 10-kΩ resistor“.
# STAT: Open Drain, DB empfiehlt 10 kΩ Pull-up (hier an 3V0, MCU liest den Pegel).
# IN/OUT: je ≥ 1 µF (Tabelle 5-1).

# --- TPS22917 (TI SLVSDW8B) -----------------------------------------------------------------------------------
# CT (Gl. 5/6): Slew = I_RUSH / C_L, CT = SR_ON / Slew, SR_ON = 1900 (mV/µs)·pF bei VIN = 3,6 V (Tab. 7.6).
#       C_L an VSYS ≈ 10 µF + 100 nF (Modul) + 2 × 1 µF (Verstärker) ≈ 12,1 µF; I_RUSH ≤ 50 mA
#       -> Slew ≤ 4,1 mV/µs -> CT ≥ 1900/4,1 = 463 pF -> 1 nF (Slew 1,9 mV/µs, I_RUSH ≈ 23 mA, t_R ≈ 3,8 µs/pF × 1 nF
#       = 3,8 ms). CT laut DB „from this pin to VIN“.
CT_PF = 1000
# QOD: externer Widerstand VOUT–QOD (Variante 1 laut Tab. 6-1): R_QOD = 100 Ω + intern 150 Ω -> τ = 250 Ω × 12,1 µF
#       ≈ 3 ms (Modul und Verstärker sicher aus), Entladestrom ≤ 4,3 V / 250 Ω = 17 mA.
#       (Direktverbindung QOD–VOUT ginge auch, erzeugt aber einen ERC-Konflikt Open-Collector an Power-Output.)
# ON: 100 kΩ Pull-down (SCHALTUNG.md) zusätzlich zum internen Smart-Pull-down (750 kΩ) -> aus beim Start.

# --- TPS7A02 (TI SBVS277C) ------------------------------------------------------------------------------------
# DBV-Pinbelegung: 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT. C_IN = C_OUT = 1 µF (Empfehlung, mind. 0,5 µF effektiv).
#       EN an IN (immer an). 0603-X5R 1 µF/50 V: DC-Bias-Verlust bei 3 V gering (ANNAHME > 0,5 µF effektiv).

# --- TPA6130A2 (TI SLOS488F) ----------------------------------------------------------------------------------
# I²C-Adresse fest 1100000b = 0x60 (DB 9.2.2.4.1). SCL/SDA/SD: V_IH = 1,3 V, 5-V-tolerant -> 3V0-Pegel ok.
# Versorgung VDD 2,5…5,5 V -> VAMP (Entwurf 6: Schottky-ODER aus VSYS und VBUS_R, 2,7…5,1 V). Je VDD-Pin 1 µF (Pin 20 zu 19, Pin 12 zu 13).
# Ladungspumpe: Flying-C 1 µF (CPP–CPN), CPVSS 1 µF (≥ Flying-C, DB 9.2.2.2).
# Eingangs-C (DB Gl. 1/2): C_IN = C_Block / 2, f_c = 1 / (2π · R_IN · C_IN), R_IN min. 37 kΩ.
#       SCHALTUNG.md: 1 µF je Eingang -> C_IN = 0,5 µF -> f_c = 1 / (2π · 37 kΩ · 0,5 µF) = 8,6 Hz (DB-Beispiel
#       0,47 µF -> 18 Hz). 1 µF bleibt.
# I²C-Pull-ups 4,7 kΩ an 3V0: Senkstrom 3,0 V / 4,7 kΩ = 0,64 mA (< 3 mA), t_r = 0,8473 · R · C_bus
#       = 0,8473 · 4,7 kΩ · 50 pF (ANNAHME) = 0,2 µs (< 0,3 µs für 400 kHz).

# --- USBLC6-2SC6 (ST) -----------------------------------------------------------------------------------------
# I/O1 = Pin 1/6 (durchgeschleift), I/O2 = Pin 3/4, Pin 5 VBUS, Pin 2 GND. Kein Bauteil nötig.

# --- CH32V003F4P6 (WCH V1.x) ----------------------------------------------------------------------------------
# VDD (Pin 9) 100 nF + 1 µF gegen VSS (Pin 7). ADC erst ab 2,8 V spezifiziert -> 3V0 ok.
# Spannungsteiler (ADC-Referenz = VDD = 3,0 V):
#   VBAT: 1 MΩ / 1 MΩ -> U_ADC = VBAT/2, max. 5,1 V (Lader-OVP) -> 2,55 V < 3,0 V; 100 nF -> τ = 500 kΩ · 100 nF = 50 ms
#         (Puffer für den ADC-Abtastkondensator, Ruhestrom 2,6 µA bei 5,1 V).
#   VBUS: 100 kΩ / 100 kΩ -> 5,5 V -> 2,75 V.
# Audio-Erkennung (Auto-Aus bei Stille, Nachtrag 28.10.2026): SPK_LP –47 nF– AUDIO_AC, Arbeitspunkt 2 × 1 MΩ
#       (3V0/GND) = 1,5 V, Hochpass f_g = 1 / (2π · 500 kΩ · 47 nF) = 6,8 Hz; 1 MΩ in Reihe vor dem ADC-Pin (Schutz).
#       Quellwiderstand am ADC ≈ 1,5 MΩ -> lange Abtastzeit nötig (ANNAHME: Firmware mit 241 Zyklen + Mittelung).

# --- RGB-LED MHS110CRGBCT (C397052, seitlich abstrahlend) über 2N7002, Anode an VBAT, PWM-gedimmt -------------
#   (Entwurf 1: XL-1615RGBC-RF strahlte senkrecht zur Platine – Loch liegt an der Unterkante -> Side-View-LED)
# R = (U_VBAT − U_F − U_DS) / I_F, Auslegung I_F = 5 mA bei VBAT = 3,6 V (Nachtrag: höhere Maximalhelligkeit).
#   U_F bei 5 mA (ANNAHME, DB nennt nur 20 mA: R 1,7…2,4 V, G/B 2,7…3,6 V): Rot 1,9 V, Grün/Blau 2,9 V;
#   U_DS = 5 mA · ~4 Ω (2N7002 bei U_GS = 3,0 V) ≈ 0,02 V (vernachlässigt).
#   Rot: (3,6 − 1,9) / 5 mA = 340 Ω -> 330 Ω (5,2 mA; bei 4,5 V: 7,9 mA < 25 mA).
#   Grün/Blau: (3,6 − 2,9) / 5 mA = 140 Ω -> 150 Ω (4,7 mA; bei 4,5 V: 10,7 mA < 25 mA). Unter ~3,3 V leuchten
#   Grün/Blau bei U_F-Exemplaren am oberen Ende (3,6 V @ 20 mA) nur noch schwach (bekannte Grenze, Anode an VBAT).
# Gate-Pull-downs 100 kΩ: LED sicher aus, solange die MCU im Reset ist (Ergänzung zu SCHALTUNG.md).
R_LED_ROT = 330
R_LED_GB = 150

# =============================================================================
#  Bauteile (LCSC-Nummern per JLCPCB-Teilesuche am 28.10.2026 geprüft – vor Bestellung erneut prüfen)
# =============================================================================
# Footprints aller von JLC bestückten Teile: EasyEDA-/JLC-Bibliothek (werkzeuge/easyeda_import.py ->
# fremd_footprints.json), damit die Drehungen beim JLC-Bestückungsautomaten stimmen (LIESMICH §2.3).
FREMD = json.loads((HIER / "fremd_footprints.json").read_text(encoding="utf-8"))
FP_NACH_LCSC = {t["lcsc"]: f"{LIB}:{name}" for name, t in FREMD.items()}
R_FP = f"{LIB}:JLC_R0603"
C_FP = f"{LIB}:JLC_C0603"
# Teile mit LCSC-Nummer, die KEINEN EasyEDA-Footprint haben: LCSC-Nr. -> (Drehkorrektur für die JLC-CPL [°],
# Begründung). Derzeit leer – alle JLC-Teile nutzen EasyEDA-Footprints (Wächter prüft das).
JLC_DREHUNG = {}


def jfp(lcsc):
    return FP_NACH_LCSC[lcsc]
TP_FP = "TestPoint:TestPoint_Pad_D1.0mm"
JLC_JA = "bestücken (JLC SMT)"
JLC_HAND = "nicht bestücken (Handlötung)"

WIDERSTAENDE = {   # Wert -> (LCSC, MPN), alle UNI-ROYAL 0603 1 % 100 mW
    "22": ("C23345", "0603WAF220JT5E"), "100": ("C22775", "0603WAF1000T5E"), "150": ("C22808", "0603WAF1500T5E"), "330": ("C23138", "0603WAF3300T5E"),
    "1k": ("C21190", "0603WAF1001T5E"), "3k74": ("C23016", "0603WAF3741T5E"), "4k7": ("C23162", "0603WAF4701T5E"),
    "5k1": ("C23186", "0603WAF5101T5E"), "8k2": ("C25981", "0603WAF8201T5E"), "10k": ("C25804", "0603WAF1002T5E"),
    "24k": ("C23352", "0603WAF2402T5E"), "100k": ("C25803", "0603WAF1003T5E"), "1M": ("C22935", "0603WAF1004T5E"),
    "30k": ("C22984", "0603WAF3002T5E"),   # Basic, JLC-Teilesuche 01.12.2026 (2,06 Mio. Lager): PR1-Teiler des TPS2116 (L)
    "33k": ("C4216", "0603WAF3302T5E"),   # Basic, JLC-Teilesuche 29.10.2026 (3,3 Mio. Lager); Entwurf 7: auch R43 (PR1-Teiler)
    # Entwurf 7 (05.12.2026, JLC-Teilesuche): Hotplug-Dämpfung, VCHG-Vorwiderstand, Schutzwiderstand D5 – alle Basic
    "1R": ("C22936", "0603WAF100KT5E"), "2R2": ("C22939", "0603WAF220KT5E"), "10R": ("C22859", "0603WAF100JT5E"),
}
KONDENSATOREN = {  # Wert -> (LCSC, MPN, Hersteller, Bemerkung)
    # Nutzer 29.10.2026 (Sparvorschlag 3): 1 nF und 47 nF als JLC-Basic-Teile (gleicher Wert, 50 V, X7R, 0603; Basic-
    # Status per JLC-Teilesuche 29.10.2026 geprüft) statt YAGEO C100040/C107093 (Extended) -> 2 Rüstgebühren weniger
    "1n": ("C1588", "CL10B102KB8NNNC", "Samsung", "1 nF 50 V X7R 0603 (Basic)"),
    "47n": ("C1622", "CL10B473KB8NNNC", "Samsung", "47 nF 50 V X7R 0603 (Basic)"),
    "100n": ("C14663", "CC0603KRX7R9BB104", "YAGEO", "100 nF 50 V X7R 0603"),
    "1u": ("C15849", "CL10A105KB8NNNC", "Samsung", "1 µF 50 V X5R 0603"),
    "10u": ("C19702", "CL10A106KP8NNNC", "Samsung", "10 µF 10 V X5R 0603"),
    "4u7": ("C19666", "CL10A475KO8NNNC", "Samsung", "4,7 µF 16 V X5R 0603 (Basic)"),
}


# Lehre K2 Nr. 6: knappe Teile mit Ersatz-LCSC-Nummer (Bestand JLC am 28.10.2026 in Klammern)
ERSATZ = {
    "C5189434": ("C93054", "BQ25172 (2589 Stk.) -> CN3085: NICHT pinkompatibel, anderes Ladeverfahren – nur mit Umbau"),
    "C130046": ("C69901", "TPA6130A2 (4215 Stk.) -> TPA6132A2RTE: NICHT pinkompatibel (QFN-16, G = −6 dB), Umbau nötig"),
    "C7519": ("C558442", "USBLC6-2SC6 -> TPUSBLC6-2SC6 (Techpublic), pinkompatibel SOT-23-6"),
    "C193402": ("C151296", "SMF5.0A (MDD) -> SMF5.0A anderer Hersteller, pinkompatibel"),
    "C160406": ("", "SM07B-SRSS-TB (JLC 21124 Stk. am 01.12.2026): kein geprüfter Ersatz – Bestand am Bestelltag prüfen"),
    "C3235557": ("", "TPS2116DRLR (51566 Stk. am 01.12.2026, Extended): kein pinkompatibler Ersatz; Ausweichlösung 2× AO3401A kreuzgekoppelt + 100 kΩ (SCHALTUNG.md)"),
    "C8598": ("", "B5819W (CJ): Basic; Ersatz gleichwertige 1-A-Schottky SOD-123 (z. B. SS14W/SS14) – nicht geprüft"),
    "C2828254": ("", "EVQP7J01P (9570 Stk.): kein geprüfter Ersatz – Bestand am Bestelltag prüfen"),
    "C23016": ("C23186", "3,74 kΩ (15112 Stk.): Notersatz nur als Wertänderung (z. B. 3,6 kΩ -> 83 mA) – nicht 1:1"),
}


class Teil:
    def __init__(self, ref, lib, wert, fp, pins, gruppe, lcsc="", mpn="", hersteller="", bem="", beschr="",
                 jlc=JLC_JA, in_bom=True, hinweise=None, dnp=False):
        self.ref, self.lib, self.wert, self.fp, self.pins, self.gruppe = ref, lib, wert, fp, pins, gruppe
        self.ersatz, self.ersatz_hinweis = ERSATZ.get(lcsc, ("", ""))
        self.lcsc, self.mpn, self.hersteller, self.bem, self.beschr = lcsc, mpn, hersteller, bem, beschr
        self.jlc, self.in_bom, self.hinweise, self.dnp = jlc, in_bom, hinweise or {}, dnp
        self.sch = None


TP_KURZ = {"3V0": "3V0", "GND": "GND", "VBAT": "VBAT", "VSYS": "VSYS", "SWIO": "SWIO", "BT_TX": "TX", "BT_RX": "RX",
           "BT_CTS": "CTS", "BT_RTS": "RTS", "BT_RESET": "RST", "BT_3V3": "3V3", "TASTEN_ADC": "TADC",
           # Platine L
           "LADER_VIN": "VIN", "VBAT_LADE": "VBL", "LADER_STAT": "STAT"}
JLC_OPTION = "nicht bestücken (Option, DNP)"

# =============================================================================
#  KABEL durch den Bügel (Entwurf 6, 01.12.2026): 7 Adern, JST SH 1,0 mm liegend auf beiden Platinen (SM07B-SRSS-TB,
#  LCSC C160406, EasyEDA-Footprint). Pin 1 = Pin 1 (1:1-Kabel, beide Stecker gleich ausgerichtet).
#  Pin -> (Netz auf L, Netz auf R, Bedeutung)
# =============================================================================
KABEL_REF = {"L": "J6", "R": "J7"}
KABEL_LCSC = "C160406"
KABEL = {
    1: ("HP_L", "HP_L", "Verstärker-Ausgang links (R: U2 HPLEFT) -> Treiber L (L: J5 Pin 1)"),
    2: ("HP_GND", "HP_GND", "Treibermasse links -> Sternpunkt NT1 am Verstärker (R); auf L NICHT mit GND verbunden"),
    3: ("VBAT_LADE", "VBAT", "Ladestrom: Lader-OUT (L: U5 Pin 8) -> VBAT hinter dem Verpolschutz Q4 (R)"),
    4: ("GND", "GND", "Masse (Rückleiter Ladestrom, Bezug für NTC und STAT)"),
    5: ("LADER_TS", "LADER_TS", "NTC an den Zellen (R: J3) -> Lader TS (L: U5 Pin 3)"),
    6: ("LADER_STAT", "LADER_STAT", "Lader STAT, Open Drain (L) -> MCU PD3 mit 10-kΩ-Pull-up an 3V0 (R)"),
    7: ("VBUS_R", "VBUS_R", "USB-5-V der rechten Buchse J9 (R) -> Lader-Eingang über den Umschalter U8 (TPS2116, L; Vorrang VBUS_R); Laden über beide Buchsen"),
}
# Strom/Spannung je Ader: max. 80 mA Ladestrom (Ader 3/4 und 7), Kopfhörersignal (1/2, ≤ 100 mA Spitze bei 16 Ω).
# JST SH: 1 A je Kontakt, Leiter AWG 28–32 -> ausreichend (ANNAHME: Litze AWG 30, Länge ≈ 40 cm, R ≈ 0,15 Ω je Ader;
# Spannungsabfall Ladestrom 80 mA × 0,3 Ω ≈ 24 mV, Kopfhörer 16 Ω: Pegelverlust < 0,1 dB).


# USB-C-Buchse -> (Ref CC1-Widerstand, Ref CC2-Widerstand, Ref TVS)
CC_REF = {"J1": (1, 2, "D1"), "J9": (40, 41, "D3")}


def bauteile(platine=None):
    platine = (platine or PLATINE).upper()
    return bauteile_L() if platine == "L" else bauteile_R()


def _helfer(T):
    def R(ref, wert, a, b, gr, beschr):
        lcsc, mpn = WIDERSTAENDE[wert]
        T.append(Teil(ref, "Device:R", wert, R_FP, {"1": a, "2": b}, gr, lcsc, mpn, "UNI-ROYAL",
                      "Dickschicht 0603, 1 %, 100 mW", beschr))

    def C(ref, wert, a, b, gr, beschr):
        lcsc, mpn, herst, bem = KONDENSATOREN[wert]
        T.append(Teil(ref, "Device:C", wert, C_FP, {"1": a, "2": b}, gr, lcsc, mpn, herst, bem, beschr))

    def LB(ref, a, b, offen, gr, beschr):
        art = "Open" if offen else "Bridged"
        T.append(Teil(ref, f"Jumper:SolderJumper_2_{art}", "offen" if offen else "geschlossen",
                      f"Jumper:SolderJumper-2_P1.3mm_{art}_RoundedPad1.0x1.5mm", {"1": a, "2": b}, gr,
                      bem=f"Lötbrücke, werkseitig {'OFFEN' if offen else 'GESCHLOSSEN'}", beschr=beschr,
                      jlc="– (Lötbrücke)", in_bom=False))

    def SCHOTTKY(ref, anode, kathode, gr, beschr):
        T.append(Teil(ref, "Device:D_Schottky", "B5819W", jfp("C8598"), {"1": kathode, "2": anode}, gr, "C8598",
                      "B5819W SL", "CJ (Changjiang)", "Schottky 1 A 40 V SOD-123, Kathode = Pad 1 (Basic)", beschr))

    def USBC(ref, vbus, dp, dn, beschr):
        j = {p: vbus for p in ("A4", "A9", "B4", "B9")}
        j.update({p: "GND" for p in ("A1", "A12", "B1", "B12", "SH")})
        j.update({"A5": "CC1", "B5": "CC2", "A8": None, "B8": None, "A6": dp, "B6": dp, "A7": dn, "B7": dn})
        T.append(Teil(ref, "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", jfp("C165948"), j, "USB", "C165948",
                      "TYPE-C-31-M-12", "HRO", "USB-C-Buchse liegend, nur Senke 5 V", beschr))
        R(f"R{CC_REF[ref][0]}", "5k1", "CC1", "GND", "USB", "CC1-Pull-down (Senke)")
        R(f"R{CC_REF[ref][1]}", "5k1", "CC2", "GND", "USB", "CC2-Pull-down (Senke)")
        T.append(Teil(CC_REF[ref][2], "Device:D_Zener", "SMF5.0A", jfp("C193402"), {"1": vbus, "2": "GND"}, "USB",
                      "C193402", "SMF5.0A", "MDD", "TVS unidirektional 5 V, Kathode = Pad 1 an VBUS", f"TVS {vbus}"))

    def TP(ref, netz):
        # Wert = Siebdruck-Kurztext (Lehre K2 Nr. 4: jedes Testpad beschriftet)
        T.append(Teil(ref, "Connector:TestPoint", TP_KURZ[netz], TP_FP, {"1": netz}, "Testpads", bem="Testpad Ø 1,0 mm",
                      beschr=f"Testpad {netz}", jlc="– (Pad)", in_bom=False))

    def FLG(ref, netz):
        T.append(Teil(ref, "power:PWR_FLAG", "PWR_FLAG", "", {"1": netz}, "Flags", in_bom=False, jlc="–"))

    def KABELSTECKER(platine):
        sp = 1 if platine == "L" else 2
        T.append(Teil(KABEL_REF[platine], "Connector_Generic:Conn_01x07", "Kabel L-R", jfp(KABEL_LCSC),
                      {str(n): v[sp - 1] for n, v in KABEL.items()}, "Kabel", KABEL_LCSC, "SM07B-SRSS-TB", "JST",
                      "JST SH 7-pol. liegend; Kabel durch den Bügel 1:1 (Pin 1 = Pin 1)",
                      f"Verbindungskabel zur Platine {'R' if platine == 'L' else 'L'}"))
    return R, C, LB, TP, FLG, KABELSTECKER, SCHOTTKY, USBC


def bauteile_L():
    """Platine L (linke Muschel, Ladeteil): USB-C, CC, TVS, Lader BQ25172, Treiber L, Kabelstecker.
    Referenzen bewusst wie in Entwurf 1 (J1, R1–R5, D1, U5, C1/C2, R32, LB7, J5) – auf beiden Platinen eindeutig."""
    T = []
    R, C, LB, TP, FLG, KABELSTECKER, SCHOTTKY, USBC = _helfer(T)
    # ---------------- USB-C links (Reserve, nur Laden; Datenleitungen offen) ----------------
    USBC("J1", "VBUS_L", None, None, "USB-C links (Reserve, nur Laden; D+/D− offen)")
    FLG("#FLG01", "GND")
    FLG("#FLG02", "VBUS_L")
    FLG("#FLG03", "LADER_VIN")
    # Entwurf 6 (Änderung 01.12.2026): Leistungsumschalter TPS2116 statt zweier Schottky-Dioden (kein Diodenabfall am Lader-Eingang)
    #   Prioritätsbetrieb (Datenblatt 7.3.1/7.6.1): MODE an VIN1, PR1 über Teiler R43/R44 aus VIN1; VIN1 = VBUS_R (rechte Hauptbuchse)
    #   hat Vorrang, solange PR1 > VREF (1 V typ.) = VBUS_R > 4,3 V (33k/10k, Entwurf 7); sonst VIN2 = VBUS_L. Rückstromsperre je Kanal im Chip.
    FLG("#FLG04", "VBUS_R")
    T.append(Teil("U8", f"{LIB}:TPS2116DRL", "TPS2116DRLR", jfp("C3235557"),
                  {"1": "GND", "2": "LADER_VIN", "3": "VBUS_R", "4": "UM_PR1", "5": "VBUS_R", "6": "VBUS_L",
                   "7": "LADER_VIN", "8": None}, "USB", "C3235557", "TPS2116DRLR", "Texas Instruments",
                  "Leistungsumschalter 2:1, 1,6–5,5 V, 40 mΩ, Rückstromsperre, SOT-583 (DRL), Extended",
                  "Umschalter Buchsen -> Lader-Eingang (Vorrang VBUS_R)",
                  hinweise={8: "ST offen (nicht benötigt)"}))
    R("R43", "33k", "VBUS_R", "UM_PR1", "USB", "PR1-Teiler oben: Schwelle VBUS_R = 1 V × (33k+10k)/10k = 4,3 V (Entwurf 7: war 30k = 4,0 V)")
    R("R44", "10k", "UM_PR1", "GND", "USB", "PR1-Teiler unten (zieht VBUS_R ohne Kabel/Netzteil auf GND)")
    C("C26", "1u", "VBUS_R", "GND", "USB", "VIN1-Eingangskondensator TPS2116 (Datenblatt 9: CIN 1 µF)")
    C("C27", "1u", "VBUS_L", "GND", "USB", "VIN2-Eingangskondensator TPS2116 (Datenblatt 9: CIN 1 µF)")
    R("R45", "10k", "VBUS_L", "GND", "USB", "Pull-down VBUS_L (definierter Pegel ohne Stecker; Entwurf 7: war R40, jetzt eindeutig getrennt von R40 = CC1 auf R)")
    # Entwurf 7: Hotplug-Dämpfung hinter J1 (RC-Glied C29 4,7 µF + R49 1 Ω gegen GND; Summe an VBUS_L < 10 µF)
    C("C29", "4u7", "VBUS_L", "DAEMPF_L", "USB", "Hotplug-Dämpfung VBUS_L (4,7 µF in Reihe mit R49 1 Ω)")
    R("R49", "1R", "DAEMPF_L", "GND", "USB", "Hotplug-Dämpfung VBUS_L: Serienwiderstand zu C29")
    # ---------------- Lader BQ25172 (Werte siehe oben) ----------------
    T.append(Teil("U5", f"{LIB}:BQ25172DSG", "BQ25172DSGR", jfp("C5189434"),
                  {"1": "LADER_VIN", "2": "LADER_ISET", "3": "LADER_TS", "4": "GND", "5": "LADER_STAT",
                   "6": "LADER_TMR", "7": "LADER_VSET", "8": "VBAT_LADE", "9": "GND"}, "Lader", "C5189434",
                  "BQ25172DSGR", "Texas Instruments", "NiMH-Linearlader 1–6 Zellen, WSON-8", "Lader 3× NiMH, 80 mA, 16 h"))
    C("C1", "1u", "LADER_VIN", "GND", "Lader", "Lader IN = Ausgangskondensator TPS2116 (Datenblatt: COUT ≥ 0,1 µF)")
    C("C2", "1u", "VBAT_LADE", "GND", "Lader", "Lader OUT (Akku-Puffer C3 sitzt auf R)")
    R("R3", "3k74", "LADER_ISET", "GND", "Lader", "ISET: 300 AΩ / 3,74 kΩ = 80 mA")
    R("R4", "24k", "LADER_VSET", "GND", "Lader", "VSET: 24 kΩ = 3 Zellen")
    R("R5", "8k2", "LADER_TMR", "GND", "Lader", "TMR: 8,2 kΩ = 16 h")
    LB("LB7", "LADER_TS", "TS_ERSATZ", True, "Lader", "TS-Ersatzwiderstand (nur ohne NTC schließen)")
    R("R32", "10k", "TS_ERSATZ", "GND", "Lader", "TS-Ersatz 10 kΩ (DB: ohne NTC)")
    # ---------------- Treiber links, Kabel ----------------
    T.append(Teil("J5", "Connector_Generic:Conn_01x02", "Treiber L", jfp("C160402"),
                  {"1": "HP_L", "2": "HP_GND"}, "Kabel", "C160402", "SM02B-SRSS-TB", "JST", "JST SH 2-pol. liegend",
                  "Treiber links (Signal kommt über das Kabel vom Verstärker auf R)"))
    KABELSTECKER("L")
    # ---------------- Testpads (Unterseite) ----------------
    for i, n in enumerate(("LADER_VIN", "GND", "VBAT_LADE", "LADER_STAT")):
        TP(f"TP{13 + i}", n)
    return T


def bauteile_R():
    """Platine R (rechte Muschel, Hauptteil): Modul, MCU, Verstärker, Versorgung, Akku, NTC, Bedienung, LED."""
    T = []
    R, C, LB, TP, FLG, KABELSTECKER, SCHOTTKY, USBC = _helfer(T)
    FLG("#FLG01", "GND")
    FLG("#FLG02", "VBAT")          # VBAT wird über das Kabel (Lader auf L) bzw. den Akku gespeist
    FLG("#FLG03", "VBUS_R")
    FLG("#FLG04", "VAMP")
    # ---------------- Akku, Verpolschutz, NTC, Lader-STAT ----------------
    T.append(Teil("J3", "Connector_Generic:Conn_01x02", "NTC", jfp("C160402"),
                  {"1": "LADER_TS", "2": "GND"}, "Akku", "C160402", "SM02B-SRSS-TB", "JST",
                  "JST SH 2-pol. liegend; NTC 10 k (z. B. NCP18XH103, C13564) an den Zellen", "NTC an den Zellen"))
    T.append(Teil("J2", "Connector_Generic:Conn_01x02", "Akku 3×AAA", jfp("C295747"),
                  {"1": "BAT_RAW", "2": "GND"}, "Akku", "C295747", "S2B-PH-SM4-TB", "JST",
                  "JST PH 2-pol. liegend; Pin 1 = Plus (ANNAHME, Kabel des Halters prüfen)", "Akku 3× NiMH AAA"))
    C("C3", "10u", "VBAT", "GND", "Akku", "Puffer Akku")
    # Verpolschutz Akku (Nachtrag User 28.10.2026): P-MOSFET AO3401A (C15127, Basic) zwischen J2 Pin 1 (BAT_RAW) und VBAT.
    #   Drain = BAT_RAW (Akku +), Source = VBAT, Gate über 10 kΩ an GND. Richtig gepolt leitet der Kanal in BEIDE
    #   Richtungen (V_GS = −VBAT), Laden (Strom über das Kabel -> VBAT -> Akku) geht ungehindert. Verpolt sperren Kanal
    #   und Bodydiode. |V_GS| max. 5,1 V (Lader-OVP) < ±12 V -> keine Gate-Zener.
    T.append(Teil("Q4", "Transistor_FET:AO3401A", "AO3401A", jfp("C15127"),
                  {"1": "BAT_GATE", "2": "VBAT", "3": "BAT_RAW"}, "Akku", "C15127", "AO3401A", "Alpha & Omega",
                  "P-MOSFET SOT-23 −30 V, Verpolschutz (Basic)", "Verpolschutz Akku"))
    R("R35", "10k", "BAT_GATE", "GND", "Akku", "Gate Verpolschutz an GND")
    R("R6", "10k", "3V0", "LADER_STAT", "Akku", "STAT-Pull-up (Lader sitzt auf L, Signal über das Kabel)")
    KABELSTECKER("R")

    # ---------------- Lastschalter, LDO, Messung ----------------
    T.append(Teil("U6", "Power_Management:TPS22917DBV", "TPS22917DBVR", jfp("C2681320"),
                  {"1": "VBAT", "2": "GND", "3": "VSYS_EN", "4": "VSYS_CT", "5": "VSYS_QOD", "6": "VSYS"}, "Versorgung",
                  "C2681320", "TPS22917DBVR", "Texas Instruments", "Lastschalter 2 A, 80 mΩ", "Lastschalter VSYS"))
    C("C4", "1n", "VSYS_CT", "VBAT", "Versorgung", "CT (zu VIN): Anstieg 3,8 ms, Inrush ≈ 23 mA")
    R("R7", "100k", "VSYS_EN", "GND", "Versorgung", "ON-Pull-down (aus beim Start)")
    R("R8", "100", "VSYS_QOD", "VSYS", "Versorgung", "QOD-Widerstand (Schnellentladung)")
    T.append(Teil("U4", f"{LIB}:TPS7A02DBV", "TPS7A0230PDBVR", jfp("C3747031"),
                  {"1": "VBAT", "2": "GND", "3": "VBAT", "4": None, "5": "3V0"}, "Versorgung", "C3747031",
                  "TPS7A0230PDBVR", "Texas Instruments", "LDO 3,0 V, 25 nA Ruhestrom", "LDO 3V0 (immer an)"))
    C("C5", "1u", "VBAT", "GND", "Versorgung", "LDO IN")
    C("C6", "1u", "3V0", "GND", "Versorgung", "LDO OUT")
    R("R9", "1M", "VBAT", "VBAT_ADC", "Versorgung", "Teiler VBAT oben")
    R("R10", "1M", "VBAT_ADC", "GND", "Versorgung", "Teiler VBAT unten")
    C("C7", "100n", "VBAT_ADC", "GND", "Versorgung", "Teiler VBAT Puffer")
    # VBUS-Teiler R11/R12 entfallen (kein VBUS-Pin an der MCU, PINBELEGUNG.md): „USB rechts steckt“ erkennt die MCU daran,
    # dass das Modul lebt (BT_3V3 / BT_LED0 / UART) obwohl VSYS_EN = 0; LADER_STAT LOW + Modul tot = Laden über links.

    # ---------------- USB-C rechts (Entwurf 6): Hauptbuchse, Laden + USB-Audio ----------------
    USBC("J9", "VBUS_R", "USB_DP", "USB_DN", "USB-C rechts: Laden + USB-Audio (D+/D− an Modul Pin 37/38)")
    R("R42", "10k", "VBUS_R", "GND", "USB", "Pull-down VBUS_R (definierter Pegel ohne Stecker)")
    LB("LB1", "VBUS_R", "VCHG_LB", False, "Modul", "VBUS_R -> (R47) -> Modul VCHG (Werk: geschlossen; offen = Modul läuft nicht aus USB)")
    # Entwurf 7: Hotplug-Schutz (Simulation: Spitze an J9 bis 6,9 V). R47 10 Ω + C25 = Tiefpass vor VCHG (Spitze am Modul < 5,0 V,
    #   Modul-Standardgrenze 5,75 V); C28 4,7 µF + R46 1 Ω dämpft das Netz VBUS_R (Summe < 10 µF); R48 2,2 Ω schützt VAMP/U2 (6 V)
    R("R47", "10R", "VCHG_LB", "BT_VCHG", "Modul", "VCHG-Vorwiderstand 10 Ω: Tiefpass mit C25 gegen Hotplug-Spitzen (Abfall ≈ 0,3 V bei 30 mA)")
    C("C28", "4u7", "VBUS_R", "DAEMPF_R", "USB", "Hotplug-Dämpfung VBUS_R (4,7 µF in Reihe mit R46 1 Ω)")
    R("R46", "1R", "DAEMPF_R", "GND", "USB", "Hotplug-Dämpfung VBUS_R: Serienwiderstand zu C28")
    R("R48", "2R2", "VBUS_R", "VBUS_D5", "Versorgung", "Vorwiderstand 2,2 Ω vor Schottky D5: begrenzt VAMP bei Hotplug unter 6 V (TPA6130A2 abs. max.)")
    C("C25", "1u", "BT_VCHG", "GND", "Modul", "VCHG-Puffer (nahe Pin 39)")
    SCHOTTKY("D4", "VSYS", "VAMP", "Versorgung", "Verstärker-Versorgung aus VSYS (Akku)")
    SCHOTTKY("D5", "VBUS_D5", "VAMP", "Versorgung", "Verstärker-Versorgung aus VBUS_R (USB rechts)")

    # ---------------- BT-Modul FSC-BT1058 ----------------
    # VCHG/VCHG_SENSE (Entwurf 6): DB Tab. 3-1 Pin 29 „If using internal charger or no charger, connect VCHG_SENSE direct to
    #   VCHG.“ -> 29 an 39 (Netz BT_VCHG). BT_VCHG hängt über die Lötbrücke LB1 (Werk: geschlossen) an VBUS_R der rechten
    #   USB-C-Buchse J9 (Herstellerangabe: Modul läuft bei gestecktem USB aus VCHG, VBAT_IN max. 4,3 V bleibt am Akku-
    #   Pfad VSYS aus). VCHG ist Weckquelle (DB 4.5: „connection of VCHG“ startet das Modul). R36 100 kΩ nach GND hält
    #   VCHG bei offener LB1 bzw. ohne Stecker definiert auf 0 V, zulässig −0,4 V … 6,5 V (DB 5.1); C25 1 µF puffert.
    #   USB_DP/DN (37/38) an J9 A6/B6 bzw. A7/B7: DB 4.8.3 – Pull-up 1,5 kΩ und ESD intern, keine Serienwiderstände, kein
    #   USBLC6 nötig. Firmware-Update über USB geht laut Hersteller NICHT (nur OTA bzw. UART-Testpads TX/RX/CTS/RTS).
    # Pin 51 RF_OUT: optional externe Antenne über J8 (U.FL, ab Werk NICHT bestückt). DB Note 9: Pin 51 ist ab Werk ein
    #   „empty feet“ (intern nicht verbunden); erst nach Umsetzen eines 0-Ω-Widerstands AUF dem Modul (oder als
    #   vorkonfiguriertes Modul von Feasycom) liegt dort das HF-Signal. Die 50-Ω-Leitung ist ohne Umbau eine offene
    #   Stichleitung an einem freien Pin – ohne Wirkung auf die Onboard-Antenne.
    u1 = {str(p): None for p in range(1, 53)}
    u1.update({p: "GND" for p in ("1", "22", "32", "50", "52")})
    u1.update({"33": "VSYS", "36": "BT_3V3", "35": "BT_1V8", "31": "BT_3V3", "39": "BT_VCHG", "29": "BT_VCHG",
               "34": "BT_SYS_CTRL", "8": "BT_RESET", "13": "BT_TX", "14": "BT_RX", "15": "BT_CTS", "16": "BT_RTS",
               "37": "USB_DP", "38": "USB_DN", "17": "BT_LED0", "46": "SPK_RN", "47": "SPK_RP", "48": "SPK_LN", "49": "SPK_LP", "51": "RF_EXT"})
    T.append(Teil("U1", f"{LIB}:FSC-BT1058", "FSC-BT1058", f"{LIB}:Feasycom_FSC-BT1058", u1, "Modul", "",
                  "FSC-BT1058", "Feasycom", "kein LCSC-Teil: feasystore.com, von Hand löten (Stempel-Pads 1 mm)",
                  "Bluetooth-Audio-Modul QCC5181", jlc=JLC_HAND,
                  hinweise={37: "USB D+ an J9", 38: "USB D− an J9"}))
    C("C8", "10u", "VSYS", "GND", "Modul", "VBAT_IN (DB-Referenz 4,7 µF)")
    C("C9", "100n", "VSYS", "GND", "Modul", "VBAT_IN HF")
    C("C10", "100n", "BT_3V3", "GND", "Modul", "VDD_IO (DB 4.4: 100 nF), gespeist aus Pin 31")
    C("C11", "1u", "BT_1V8", "GND", "Modul", "1.8V_OUT (DB-Referenz „NC/1uF“)")
    C("C12", "1u", "BT_3V3", "GND", "Modul", "3.3V_OUT (DB-Referenz „2.2uF/NC“), speist nur VDD_IO + LED0-Pull-up")
    R("R13", "1k", "MCU_SYS_CTRL", "BT_SYS_CTRL", "Modul", "SYS_CTRL-Reihenwiderstand")
    R("R14", "100k", "BT_SYS_CTRL", "GND", "Modul", "SYS_CTRL-Pull-down (DB 4.6: kein interner Pull)")
    R("R15", "1k", "BT_TX", "UART_RX", "Modul", "UART Modul TX -> MCU RX (begrenzt Injektionsstrom)")
    R("R16", "1k", "UART_TX", "BT_RX", "Modul", "UART MCU TX -> Modul RX (begrenzt Rückspeisung)")
    R("R17", "100k", "BT_3V3", "BT_LED0", "Modul", "LED0-Pull-up modulseitig (Open Drain)")
    R("R36", "100k", "BT_VCHG", "GND", "Modul", "VCHG ohne Ladeeingang definiert auf 0 V (kein Fehl-Wecken)")
    T.append(Teil("J8", "Connector:Conn_Coaxial", "U.FL (Option)", jfp("C88374"), {"1": "RF_EXT", "2": "GND"}, "Modul",
                  "C88374", "U.FL-R-SMT-1(80)", "Hirose",
                  "Option externe Antenne, ab Werk NICHT bestückt; braucht 0-Ω-Umbau auf dem Modul (DB Note 9)",
                  "Option: externe Antenne (U.FL)", jlc=JLC_OPTION, dnp=True))

    # ---------------- Verstärker TPA6130A2 ----------------
    T.append(Teil("U2", f"{LIB}:TPA6130A2RTJ", "TPA6130A2RTJR", jfp("C130046"),
                  {"1": "AMP_LINM", "2": "AMP_LINP", "3": "GND", "4": "AMP_RINP", "5": "AMP_RINM", "6": "AMP_SD",
                   "7": "I2C_SDA", "8": "I2C_SCL", "9": "GND", "10": "GND", "11": "HP_R", "12": "VAMP", "13": "GND",
                   "14": "HP_L", "15": "AMP_CPVSS", "16": "AMP_CPVSS", "17": "AMP_CPN", "18": "AMP_CPP", "19": "GND",
                   "20": "VAMP", "21": "GND"}, "Verstaerker", "C130046", "TPA6130A2RTJR", "Texas Instruments",
                  "DirectPath-Kopfhörerverstärker, I²C 0x60, WQFN-20", "Kopfhörerverstärker"))
    C("C13", "1u", "SPK_LP", "AMP_LINP", "Verstaerker", "Eingang L+ (f_c 8,6 Hz)")
    C("C14", "1u", "SPK_LN", "AMP_LINM", "Verstaerker", "Eingang L−")
    C("C15", "1u", "SPK_RP", "AMP_RINP", "Verstaerker", "Eingang R+")
    C("C16", "1u", "SPK_RN", "AMP_RINM", "Verstaerker", "Eingang R−")
    C("C17", "1u", "AMP_CPP", "AMP_CPN", "Verstaerker", "Ladungspumpe Flying-C")
    C("C18", "1u", "AMP_CPVSS", "GND", "Verstaerker", "Ladungspumpe CPVSS")
    C("C19", "1u", "VAMP", "GND", "Verstaerker", "VDD Pin 20 (zu Pin 19)")
    C("C20", "1u", "VAMP", "GND", "Verstaerker", "VDD Pin 12 (zu Pin 13)")
    R("R18", "4k7", "3V0", "I2C_SDA", "Verstaerker", "I²C SDA Pull-up")
    R("R19", "4k7", "3V0", "I2C_SCL", "Verstaerker", "I²C SCL Pull-up")
    R("R20", "100k", "AMP_SD", "GND", "Verstaerker", "SD-Pull-down (Verstärker aus ohne MCU)")
    T.append(Teil("NT1", "Device:NetTie_2", "HP_GND", "NetTie:NetTie-2_SMD_Pad0.5mm", {"1": "HP_GND", "2": "GND"},
                  "Verstaerker", bem="Sternpunkt Kopfhörermasse am Verstärker-Massepin", beschr="Netzbrücke HP_GND–GND",
                  jlc="– (Kupfer)", in_bom=False))
    T.append(Teil("J4", "Connector_Generic:Conn_01x02", "Treiber R", jfp("C160402"),
                  {"1": "HP_R", "2": "HP_GND"}, "Verstaerker", "C160402", "SM02B-SRSS-TB", "JST", "JST SH 2-pol. liegend",
                  "Treiber rechts"))
    # (J5 Treiber links sitzt seit Entwurf 2 auf Platine L; HP_L/HP_GND laufen über das Kabel J7 Pin 1/2)

    # ---------------- MCU CH32V003 ----------------
    u3 = {str(p): n for p, (n, _, _) in MCU_PINS.items()}
    u3.update({"7": "GND", "9": "3V0"})
    T.append(Teil("U3", "MCU_WCH_RiscV:CH32V003FxPx", "CH32V003F4P6", jfp("C5187096"), u3, "MCU",
                  "C5187096", "CH32V003F4P6", "WCH", "RISC-V-MCU 48 MHz, TSSOP-20", "Mikrocontroller"))
    C("C21", "100n", "3V0", "GND", "MCU", "VDD")
    C("C22", "1u", "3V0", "GND", "MCU", "VDD")
    T.append(Teil("SW1", "Switch:SW_Push", "Play", jfp("C110293"),
                  {"1": "TASTE1", "2": "GND"}, "MCU", "C110293", "SKRTLAE010", "ALPS",
                  "seitlich, Unterkante; aktiv LOW (Wecken, EXTI0)", "Taste PLAY (Play/Pause, Ein/Aus)"))
    # Entwurf 5 (Nutzer 29.10.2026): drei weitere Tasten an EINEM ADC-Pin (PD4/A7) als Widerstandsleiter.
    #   Pull-up R37 10 kΩ an 3V0. SW3 „−“ zieht direkt auf GND (0 V), SW4 „+“ über R38 10 kΩ (3,0 V · 10/20 = 1,50 V),
    #   SW5 „Quelle“ über R39 33 kΩ (3,0 V · 33/43 = 2,30 V), Ruhe 3,0 V. Schwellen (Mitte zwischen den Stufen):
    #   0,75 / 1,90 / 2,65 V. Toleranz 1 %: SW4 1,485…1,515 V, SW5 2,289…2,316 V – weit weg von den Schwellen.
    #   C24 100 nF entprellt (τ = 10 kΩ · 100 nF = 1 ms bei SW3; Anstieg nach Loslassen 1 ms). Mehrfachdruck: die
    #   Taste mit dem kleinsten Widerstand gewinnt (SW3 vor SW4 vor SW5) – nicht unterscheidbar (PINBELEGUNG.md).
    for ref, wert, netz2, beschr in (("SW3", "Leiser", "GND", "Taste − (leiser), Leiter 0 V"),
                                     ("SW4", "Lauter", "TASTE_PLUS_R", "Taste + (lauter), Leiter 1,5 V"),
                                     ("SW5", "Quelle", "TASTE_QUELLE_R", "Taste QUELLE (PC <-> Handy), Leiter 2,3 V")):
        T.append(Teil(ref, "Switch:SW_Push", wert, jfp("C110293"), {"1": "TASTEN_ADC", "2": netz2}, "MCU", "C110293",
                      "SKRTLAE010", "ALPS", "seitlich, Unterkante; Widerstandsleiter an PD4 (ADC A7)", beschr))
    R("R37", "10k", "3V0", "TASTEN_ADC", "MCU", "Tastenleiter Pull-up")
    R("R38", "10k", "TASTE_PLUS_R", "GND", "MCU", "Tastenleiter SW4 (+): 1,50 V")
    R("R39", "33k", "TASTE_QUELLE_R", "GND", "MCU", "Tastenleiter SW5 (Quelle): 2,30 V")
    C("C24", "100n", "TASTEN_ADC", "GND", "MCU", "Tastenleiter Entprellung (1 ms)")
    R("R21", "100k", "3V0", "TASTE1", "MCU", "SW1 Pull-up")
    T.append(Teil("SW2", "Switch:SW_Push", "Pair", jfp("C2828254"), {"1": "TASTE2", "2": "GND"}, "MCU",
                  "C2828254", "EVQP7J01P", "Panasonic", "seitlich, versenkt; aktiv LOW", "Pair-Taste"))
    R("R22", "100k", "3V0", "TASTE2", "MCU", "SW2 Pull-up")
    C("C23", "47n", "SPK_LP", "AUDIO_AC", "MCU", "Audio-Erkennung Koppel-C (f_g 6,8 Hz)")
    R("R29", "1M", "3V0", "AUDIO_AC", "MCU", "Audio-Erkennung Arbeitspunkt oben")
    R("R30", "1M", "AUDIO_AC", "GND", "MCU", "Audio-Erkennung Arbeitspunkt unten")
    R("R31", "1M", "AUDIO_AC", "AUDIO_DET", "MCU", "Audio-Erkennung Schutzwiderstand vor ADC")

    # ---------------- RGB-LED ----------------
    # Seitlich abstrahlend: MEIHUA MHS110CRGBCT, C397052, Pin 1 = gemeinsame Anode, 2 = Blau, 3 = Grün, 4 = Rot
    T.append(Teil("D2", "Device:LED_ABGR", "MHS110CRGBCT", jfp("C397052"),
                  {"1": "VBAT", "2": "LED_BK", "3": "LED_GK", "4": "LED_RK"}, "LED", "C397052", "MHS110CRGBCT",
                  "MEIHUA", "RGB seitlich abstrahlend, gemeinsame Anode an VBAT; Linse zur Platinen-Unterkante",
                  "Status-LED (Side View)"))
    for i, (farbe, kurz, wert) in enumerate((("rot", "R", str(R_LED_ROT)), ("grün", "G", str(R_LED_GB)),
                                             ("blau", "B", str(R_LED_GB)))):
        R(f"R{23 + i}", wert, f"LED_{kurz}K", f"LED_{kurz}_D", "LED", f"Vorwiderstand {farbe} (5 mA bei 3,6 V)")
        T.append(Teil(f"Q{1 + i}", "Transistor_FET:2N7002", "2N7002", jfp("C8545"),
                      {"1": f"LED_{kurz}_PWM", "2": "GND", "3": f"LED_{kurz}_D"}, "LED", "C8545", "2N7002",
                      "Changjiang Electronics", "N-MOSFET SOT-23", f"LED-Schalter {farbe} (PWM)"))
        R(f"R{26 + i}", "100k", f"LED_{kurz}_PWM", "GND", "LED", f"Gate-Pull-down {farbe}")

    # ---------------- Testpads (Unterseite) ----------------
    for i, n in enumerate(("3V0", "GND", "VBAT", "VSYS", "SWIO", "BT_TX", "BT_RX", "BT_CTS", "BT_RTS", "BT_RESET",
                           "BT_3V3", "TASTEN_ADC")):
        TP(f"TP{i + 1}", n)
    return T


# =============================================================================
#  MCU-Pinbelegung CH32V003F4P6 (TSSOP-20) – Pin -> (Netz, Funktion, Datenblatt-Alternativfunktionen)
#  Alternativfunktionen aus dem CH32V003-Datenblatt, Kap. 2.1 (ohne „_“ = Standard-Zuordnung, mit „_“ = Remap).
#  Regeln: USART1 Standard (PD5/PD6), I²C1 Standard (PC1/PC2), SWIO PD1, LED-PWM alle auf TIM1 Standard-Kanäle
#  (CH1 PD2, CH3 PC3, CH4 PC4) -> kein Remap, keine Kollision; ADC-Kanäle A0/A1/A7; EXTI-Leitungen der Weck-
#  Eingänge verschieden (EXTI n gibt es nur einmal für alle Ports: PD0 = 0, PD3 = 3, PC6 = 6, PC7 = 7).
# =============================================================================
MCU_PINS = {
    1: ("TASTEN_ADC", "ADC A7 – Tastenleiter SW3 −/SW4 +/SW5 Quelle (Pull-up 10 k, 0 / 1,5 / 2,3 / 3,0 V; Testpad TP12 "
        "„TADC“); EXTI4 optional zum Wecken mit SW3", "PD4/A7/UCK/T2CH1ETR/OPO/T1CH4ETR_"),
    2: ("UART_TX", "USART1 TX -> Modul BT_RX (1 kΩ); Modul aus -> Pin hochohmig", "PD5/A5/UTX/T2CH4_/URX_"),
    3: ("UART_RX", "USART1 RX <- Modul BT_TX (1 kΩ); Modul aus -> Eingang ohne Pull-up", "PD6/A6/URX/T2CH3_/UTX_"),
    4: ("AMP_SD", "GPIO Ausgang – Verstärker SD (aktiv LOW, 100 k Pull-down); NRST-Funktion aus (Option Byte)",
        "PD7/NRST/T2CH4/OPP1/UCK_"),
    5: ("AUDIO_DET", "ADC A1 – Audio-Erkennung (SPK_LP, 1,5 V Arbeitspunkt)", "PA1/OSCI/A1/T1CH2/OPN0"),
    6: ("VBAT_ADC", "ADC A0 – Akkuspannung (Teiler 1 M/1 M)", "PA2/OSCO/A0/T1CH2N/OPP0/AETR2_"),
    8: ("TASTE1", "GPIO Eingang, EXTI0 – Taste SW1 (aktiv LOW, 100 k Pull-up, Wecken)", "PD0/T1CH1N/OPN1/SDA_/UTX_"),
    10: ("VSYS_EN", "GPIO Ausgang – Lastschalter U6 ON", "PC0/T2CH3/UTX_/NSS_/T1CH3_"),
    11: ("I2C_SDA", "I²C1 SDA -> Verstärker (4,7 k Pull-up)", "PC1/SDA/NSS/T2CH4_/T2CH1ETR_/T1BKIN_/URX_"),
    12: ("I2C_SCL", "I²C1 SCL -> Verstärker (4,7 k Pull-up)", "PC2/SCL/URTS/T1BKIN/AETR_/T2CH2_/T1ETR_"),
    13: ("LED_G_PWM", "TIM1_CH3 PWM – LED grün (Q2)", "PC3/T1CH3/T1CH1N_/UCTS_"),
    14: ("LED_B_PWM", "TIM1_CH4 PWM – LED blau (Q3)", "PC4/A2/T1CH4/MCO/T1CH1CH2N_"),
    15: ("MCU_SYS_CTRL", "GPIO Ausgang – Modul SYS_CTRL (1 k, 100 k Pull-down modulseitig); Modul aus -> LOW", "PC5/SCK/T1ETR/T2CH1ETR_/SCL_/UCK_/T1CH3_"),
    16: ("BT_LED0", "GPIO Eingang (FT, 5-V-tolerant), EXTI6 – Modul LED0 (100 k Pull-up an BT_3V3, modulseitig)", "PC6/MOSI/T1CH1CH3N_/UCTS_/SDA_"),
    17: ("TASTE2", "GPIO Eingang, EXTI7 – Pair-Taste SW2 (aktiv LOW, 100 k Pull-up, Wecken)",
         "PC7/MISO/T1CH2_/T2CH2_/URTS_"),
    18: ("SWIO", "SWIO – Programmierung WCH-LinkE (Testpad)", "PD1/SWIO/AETR2/T1CH3N/SCL_/URX_"),
    19: ("LED_R_PWM", "TIM1_CH1 PWM – LED rot (Q1)", "PD2/A3/T1CH1/T2CH3_/T1CH2N_"),
    20: ("LADER_STAT", "GPIO Eingang, EXTI3 – Lader STAT (LOW = lädt, 1 Hz = Fehler)", "PD3/A4/T2CH2/AETR/UCTS/T1CH4_"),
}
# Timer-Kanäle, die laut Datenblatt (Standard-Zuordnung, ohne Remap) PWM liefern können
PWM_STANDARD = {5: "TIM1_CH2", 13: "TIM1_CH3", 14: "TIM1_CH4", 19: "TIM1_CH1", 1: "TIM2_CH1", 20: "TIM2_CH2",
                10: "TIM2_CH3", 4: "TIM2_CH4"}
ADC_KANAL = {6: "A0", 5: "A1", 14: "A2", 19: "A3", 20: "A4", 2: "A5", 3: "A6", 1: "A7"}

# =============================================================================
#  SOLL-NETZE – unabhängig von bauteile() von Hand aus SCHALTUNG.md (+ Nachträge 28.10.2026) übertragen.
#  Der Wächter vergleicht die exportierte Netzliste Netz für Netz hiermit UND mit bauteile().
# =============================================================================
def _s(text):
    return {tuple(x.split(".")) for x in text.split()}


SOLL_NETZE_JE = {
    "L": {
        "GND": _s("J1.A1 J1.A12 J1.B1 J1.B12 J1.SH R1.2 R2.2 D1.2 U5.4 U5.9 R3.2 R4.2 R5.2 R32.2 C1.2 C2.2 J6.4 TP14.1 "
                  "R45.2 U8.1 R44.2 C26.2 C27.2 R49.2 #FLG01.1"),
        "VBUS_L": _s("J1.A4 J1.A9 J1.B4 J1.B9 D1.1 R45.1 U8.6 C27.1 C29.1 #FLG02.1"),
        "DAEMPF_L": _s("C29.2 R49.1"),
        "LADER_VIN": _s("U8.2 U8.7 U5.1 C1.1 TP13.1 #FLG03.1"), "VBUS_R": _s("J6.7 U8.3 U8.5 R43.1 C26.1 #FLG04.1"),
        "UM_PR1": _s("U8.4 R43.2 R44.1"),
        "CC1": _s("J1.A5 R1.1"), "CC2": _s("J1.B5 R2.1"),
        "LADER_ISET": _s("U5.2 R3.1"), "LADER_VSET": _s("U5.7 R4.1"), "LADER_TMR": _s("U5.6 R5.1"),
        "LADER_TS": _s("U5.3 LB7.1 J6.5"), "TS_ERSATZ": _s("LB7.2 R32.1"), "LADER_STAT": _s("U5.5 J6.6 TP16.1"),
        "VBAT_LADE": _s("U5.8 C2.1 J6.3 TP15.1"),
        "HP_L": _s("J5.1 J6.1"), "HP_GND": _s("J5.2 J6.2"),
    },
    "R": {
        "GND": _s("J3.2 J2.2 C3.2 U6.2 R7.2 U4.2 C5.2 C6.2 R10.2 C7.2 U1.1 U1.22 U1.32 U1.50 U1.52 C8.2 C9.2 C10.2 C11.2 "
                  "C12.2 R14.2 R36.2 J8.2 U2.3 U2.9 U2.10 U2.13 U2.19 U2.21 C18.2 C19.2 C20.2 R20.2 NT1.2 U3.7 C21.2 C22.2 "
                  "SW1.2 SW2.2 Q1.2 Q2.2 Q3.2 R26.2 R27.2 R28.2 R30.2 TP2.1 #FLG01.1 R35.2 J7.4 SW3.2 R38.2 R39.2 C24.2 "
                  "J9.A1 J9.A12 J9.B1 J9.B12 J9.SH R40.2 R41.2 D3.2 R42.2 C25.2 R46.2"),
        "VBUS_R": _s("J9.A4 J9.A9 J9.B4 J9.B9 D3.1 R42.1 R48.1 LB1.1 J7.7 C28.1 #FLG03.1"),
        "VBUS_D5": _s("R48.2 D5.2"), "DAEMPF_R": _s("C28.2 R46.1"), "VCHG_LB": _s("LB1.2 R47.1"),
        "CC1": _s("J9.A5 R40.1"), "CC2": _s("J9.B5 R41.1"),
        "USB_DP": _s("J9.A6 J9.B6 U1.37"), "USB_DN": _s("J9.A7 J9.B7 U1.38"),
        "LADER_TS": _s("J3.1 J7.5"), "LADER_STAT": _s("R6.2 U3.20 J7.6"),
        "VBAT": _s("Q4.2 C3.1 U6.1 C4.2 U4.1 U4.3 C5.1 R9.1 D2.1 TP3.1 J7.3 #FLG02.1"),
        "BAT_RAW": _s("J2.1 Q4.3"), "BAT_GATE": _s("Q4.1 R35.1"),      # Verpolschutz (Nachtrag 28.10.2026)
        "VSYS_EN": _s("U6.3 R7.1 U3.10"), "VSYS_CT": _s("U6.4 C4.1"), "VSYS_QOD": _s("U6.5 R8.1"),
        "VSYS": _s("U6.6 R8.2 U1.33 C8.1 C9.1 TP4.1 D4.2"),
        "VAMP": _s("U2.12 U2.20 C19.1 C20.1 D4.1 D5.1 #FLG04.1"),
        "3V0": _s("U4.5 C6.1 U3.9 C21.1 C22.1 R6.1 R18.1 R19.1 R21.1 R22.1 R29.1 TP1.1 R37.1"),
        "VBAT_ADC": _s("R9.2 R10.1 C7.1 U3.6"),
        "TASTEN_ADC": _s("U3.1 TP12.1 R37.2 SW3.1 SW4.1 SW5.1 C24.1"),       # Entwurf 5: Tastenleiter
        "TASTE_PLUS_R": _s("SW4.2 R38.1"), "TASTE_QUELLE_R": _s("SW5.2 R39.1"),
        "BT_1V8": _s("U1.35 C11.1"), "BT_3V3": _s("U1.31 U1.36 C10.1 C12.1 R17.1 TP11.1"),
        "BT_VCHG": _s("U1.39 U1.29 R36.1 R47.2 C25.1"), "RF_EXT": _s("U1.51 J8.1"),
        "BT_SYS_CTRL": _s("U1.34 R13.2 R14.1"), "MCU_SYS_CTRL": _s("R13.1 U3.15"),
        "TASTE1": _s("SW1.1 R21.2 U3.8"), "TASTE2": _s("SW2.1 R22.2 U3.17"),
        "BT_RESET": _s("U1.8 TP10.1"),
        "BT_TX": _s("U1.13 R15.1 TP6.1"), "UART_RX": _s("R15.2 U3.3"),
        "BT_RX": _s("U1.14 R16.2 TP7.1"), "UART_TX": _s("R16.1 U3.2"),
        "BT_CTS": _s("U1.15 TP8.1"), "BT_RTS": _s("U1.16 TP9.1"), "BT_LED0": _s("U1.17 R17.2 U3.16"),
        "SPK_RN": _s("U1.46 C16.1"), "SPK_RP": _s("U1.47 C15.1"), "SPK_LN": _s("U1.48 C14.1"),
        "SPK_LP": _s("U1.49 C13.1 C23.1"),
        "AMP_LINP": _s("C13.2 U2.2"), "AMP_LINM": _s("C14.2 U2.1"), "AMP_RINP": _s("C15.2 U2.4"),
        "AMP_RINM": _s("C16.2 U2.5"), "AMP_CPP": _s("U2.18 C17.1"), "AMP_CPN": _s("U2.17 C17.2"),
        "AMP_CPVSS": _s("U2.15 U2.16 C18.1"), "AMP_SD": _s("U2.6 R20.1 U3.4"),
        "I2C_SDA": _s("U2.7 R18.2 U3.11"), "I2C_SCL": _s("U2.8 R19.2 U3.12"),
        "HP_R": _s("U2.11 J4.1"), "HP_L": _s("U2.14 J7.1"), "HP_GND": _s("J4.2 J7.2 NT1.1"),
        "SWIO": _s("U3.18 TP5.1"),
        "LED_R_PWM": _s("U3.19 Q1.1 R26.1"), "LED_G_PWM": _s("U3.13 Q2.1 R27.1"), "LED_B_PWM": _s("U3.14 Q3.1 R28.1"),
        "LED_RK": _s("D2.4 R23.1"), "LED_GK": _s("D2.3 R24.1"), "LED_BK": _s("D2.2 R25.1"),
        "LED_R_D": _s("R23.2 Q1.3"), "LED_G_D": _s("R24.2 Q2.3"), "LED_B_D": _s("R25.2 Q3.3"),
        "AUDIO_AC": _s("C23.2 R29.2 R30.1 R31.1"), "AUDIO_DET": _s("R31.2 U3.5"),
    },
}
SOLL_NETZE = SOLL_NETZE_JE[PLATINE]
SOLL_WERTE_JE = {"L": {"R1": "5k1", "R2": "5k1", "R3": "3k74", "R4": "24k", "R5": "8k2", "R32": "10k", "R45": "10k", "R43": "33k", "R49": "1R", "C29": "4u7"},
                 "R": {"R23": "330", "R24": "150", "R25": "150", "C4": "1n", "C23": "47n", "R15": "1k", "R16": "1k",
                       "R6": "10k", "R36": "100k", "R40": "5k1", "R41": "5k1", "R42": "10k", "C25": "1u", "R46": "1R", "R47": "10R", "R48": "2R2", "C28": "4u7",
                       "R37": "10k", "R38": "10k", "R39": "33k", "C24": "100n"}}
SOLL_WERTE = SOLL_WERTE_JE[PLATINE]
LB_SOLL = {"L": {"LB7": "Open"}, "R": {"LB1": "Bridged"}}[PLATINE]
# Teile, die es seit Entwurf 2 nicht mehr gibt (dürfen auf keiner Platine auftauchen); LB1 gibt es seit Entwurf 6 wieder (R)
GESTRICHEN = {"U7", "LB2", "LB3", "LB4", "LB6", "R11", "R12", "R33", "R34"} | ({"LB1"} if PLATINE == "L" else set())


# =============================================================================
#  Hilfen (aus k2_traeger.py übernommen)
# =============================================================================
def uid(*teile):
    return str(uuid.uuid5(NS, "/".join(str(t) for t in teile)))


ROOT_UUID = uid("root-sheet", PLATINE)


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def sx_tokens(s):
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in "()":
            yield c
            i += 1
        elif c.isspace():
            i += 1
        elif c == '"':
            j, buf = i + 1, []
            while s[j] != '"':
                if s[j] == "\\":
                    buf.append("\n" if s[j + 1] == "n" else s[j + 1])
                    j += 2
                else:
                    buf.append(s[j])
                    j += 1
            yield ("S", "".join(buf))
            i = j + 1
        else:
            j = i
            while j < n and not s[j].isspace() and s[j] not in "()":
                j += 1
            yield s[i:j]
            i = j


def sx_parse(s):
    st = [[]]
    for t in sx_tokens(s):
        if t == "(":
            st.append([])
        elif t == ")":
            x = st.pop()
            st[-1].append(x)
        else:
            st[-1].append(t[1] if isinstance(t, tuple) else t)
    return st[0][0]


def sx_find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def roh_symbol(text, name):
    """Rohtext eines Top-Level-Symbols aus einer .kicad_sym-Datei (stringbewusst)."""
    marker = f'(symbol "{name}"'
    i, depth, n = 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            i += 1
            while text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c == "(":
            if depth == 1 and text.startswith(marker, i) and text[i + len(marker)] in " \n\t\r":
                d, j = 0, i
                while True:
                    cj = text[j]
                    if cj == '"':
                        j += 1
                        while text[j] != '"':
                            j += 2 if text[j] == "\\" else 1
                    elif cj == "(":
                        d += 1
                    elif cj == ")":
                        d -= 1
                        if d == 0:
                            return text[i:j + 1]
                    j += 1
            depth += 1
        elif c == ")":
            depth -= 1
        i += 1
    raise KeyError(name)


def _top_kinder(raw):
    teile, tiefe, start, i = [], 0, None, 0
    while i < len(raw):
        c = raw[i]
        if c == '"':
            i += 1
            while raw[i] != '"':
                i += 2 if raw[i] == "\\" else 1
        elif c == "(":
            tiefe += 1
            if tiefe == 2:
                start = i
        elif c == ")":
            if tiefe == 2:
                teile.append((start, i + 1))
            tiefe -= 1
        i += 1
    return teile


_libcache = {}


def flach_symbol(lib, name):
    """Rohtext eines Symbols; abgeleitete Symbole (extends) werden aufgelöst (Grafik/Pins vom Eltern-Symbol)."""
    if lib not in _libcache:
        quelle = PROJ / f"{LIB}.kicad_sym" if lib == LIB else SYMDIR / f"{lib}.kicad_sym"
        _libcache[lib] = quelle.read_text(encoding="utf-8")
    raw = roh_symbol(_libcache[lib], name)
    m = re.search(r'\(extends "([^"]+)"\)', raw)
    if not m:
        return raw
    eltern = m.group(1)
    praw = flach_symbol(lib, eltern)
    praw = praw.replace(f'(symbol "{eltern}"', f'(symbol "{name}"', 1)
    praw = re.sub(r'\(symbol "' + re.escape(eltern) + r'_(\d+)_(\d+)"', f'(symbol "{name}_\\1_\\2"', praw)
    kind_props = {}
    for a, b in _top_kinder(raw):
        pm = re.match(r'\(property "([^"]+)"', raw[a:b])
        if pm:
            kind_props[pm.group(1)] = raw[a:b]
    neu, letzte, gesehen = [], 0, set()
    for a, b in _top_kinder(praw):
        el = praw[a:b]
        pm = re.match(r'\(property "([^"]+)"', el)
        neu.append(praw[letzte:a])
        if pm and pm.group(1) in kind_props:
            neu.append(kind_props[pm.group(1)])
            gesehen.add(pm.group(1))
        else:
            neu.append(el)
        letzte = b
    neu.append(praw[letzte:])
    text = "".join(neu)
    rest = "".join(f"\n\t\t{el}" for k, el in kind_props.items() if k not in gesehen)
    if rest:
        i = text.find("(property ")
        text = text[:i] + rest.strip() + "\n\t\t" + text[i:]
    return text


class LibSym:
    def __init__(self, lib_id):
        lib, name = lib_id.split(":")
        raw = flach_symbol(lib, name)
        tree = sx_parse(raw)
        self.lib_id = lib_id
        self.raw = raw.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
        self.pins, self.props = {}, {}
        for p in sx_find(tree, "property"):
            at = sx_find(p, "at")[0]
            self.props[p[1]] = (float(at[1]), float(at[2]))

        def walk(x):
            if isinstance(x, list):
                if x and x[0] == "pin":
                    at = sx_find(x, "at")[0]
                    self.pins[sx_find(x, "number")[0][1]] = (float(at[1]), float(at[2]), float(at[3]))
                for y in x:
                    walk(y)
        walk(tree)


# =============================================================================
#  Projekt-Symbole (Pinnummern/-namen exakt nach Datenblatt)
# =============================================================================
def _pin(art, x, y, winkel, name, nummer, laenge=2.54):
    return (f'(pin {art} line (at {f(x)} {f(y)} {winkel}) (length {f(laenge)}) '
            f'(name {q(name)} (effects (font (size 1.27 1.27)))) '
            f'(number {q(nummer)} (effects (font (size 1.27 1.27)))))')


def _prop(name, wert, x, y, versteckt=False):
    h = " (hide yes)" if versteckt else ""
    return f'(property {q(name)} {q(wert)} (at {f(x)} {f(y)} 0){h} (effects (font (size 1.27 1.27))))'


def _symbol(name, ref, fp, beschr, breite, hoehe, pins, ds="", oben=0.0):
    """oben = zusätzlicher Abstand für Referenz/Wert über Pins an der Oberseite (Labels dort)."""
    return [f'(symbol {q(name)} (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
            _prop("Reference", ref, 0, hoehe / 2 + 3.81 + oben), _prop("Value", name, 0, hoehe / 2 + 1.27 + oben),
            _prop("Footprint", fp, 0, -hoehe / 2 - 2.54, True), _prop("Datasheet", ds, 0, -hoehe / 2 - 5.08, True),
            _prop("Description", beschr, 0, -hoehe / 2 - 7.62, True),
            f'(symbol {q(name + "_0_1")} (rectangle (start {f(-breite / 2)} {f(hoehe / 2)}) (end {f(breite / 2)} '
            f'{f(-hoehe / 2)}) (stroke (width 0.254) (type default)) (fill (type background))))',
            f'(symbol {q(name + "_1_1")}', *pins, ')', '(embedded_fonts no)', ')']


# FSC-BT1058, Datenblatt Tabelle 3-1 (Pin, Name, Typ). Pin 51 heißt in der Tabelle RF_OUT (Pin-Bild: EXT_ANT).
BT1058_PINS = {
    1: ("GND", "power_in"), 2: ("AIO3/LED3", "bidirectional"), 3: ("NC", "no_connect"),
    4: ("PCM_CLK/PIO16", "bidirectional"), 5: ("PCM_IN/PIO19", "bidirectional"), 6: ("PCM_OUT/PIO18", "bidirectional"),
    7: ("PCM_SYNC/PIO17", "bidirectional"), 8: ("RESET", "bidirectional"), 9: ("PCM_MCLK_OUT/PIO15", "bidirectional"),
    10: ("PIO6", "bidirectional"), 11: ("PIO7", "bidirectional"), 12: ("PIO8", "bidirectional"),
    13: ("BT_TX/PIO5", "bidirectional"), 14: ("BT_RX/PIO4", "bidirectional"), 15: ("BT_CTS/PIO3", "bidirectional"),
    16: ("BT_RTS/PIO2", "bidirectional"), 17: ("AIO0/LED0", "bidirectional"), 18: ("AIO1/LED1", "bidirectional"),
    19: ("AIO2/LED2", "bidirectional"), 20: ("PIO34", "bidirectional"), 21: ("PIO35", "bidirectional"),
    22: ("GND", "power_in"), 23: ("PIO36", "bidirectional"), 24: ("PIO37", "bidirectional"),
    25: ("PIO38", "bidirectional"), 26: ("PIO39", "bidirectional"), 27: ("PIO20", "bidirectional"),
    28: ("PIO21", "bidirectional"), 29: ("VCHG_SENSE", "passive"), 30: ("CHG_EXT", "passive"),
    31: ("VDD_USB/3.3V_OUT", "power_out"), 32: ("GND", "power_in"), 33: ("VBAT_IN", "power_in"),
    34: ("SYS_CTRL", "input"), 35: ("1.8V_OUT", "power_out"), 36: ("VDD_IO", "power_in"), 37: ("USB_DP", "bidirectional"),
    38: ("USB_DN", "bidirectional"), 39: ("VCHG", "passive"), 40: ("MIC_RP", "passive"), 41: ("MIC_RN", "passive"),
    42: ("NC", "no_connect"), 43: ("MIC_LP", "passive"), 44: ("MIC_LN", "passive"), 45: ("MIC_BIAS", "passive"),
    46: ("SPK_RN", "passive"), 47: ("SPK_RP", "passive"), 48: ("SPK_LN", "passive"), 49: ("SPK_LP", "passive"),
    50: ("GND", "power_in"), 51: ("RF_OUT", "passive"), 52: ("GND", "power_in"),
}


def erzeuge_symbole():
    bt = []
    for p, (name, art) in BT1058_PINS.items():
        if p <= 21:            # links, Pin 1 oben
            bt.append(_pin(art, -22.86, 38.1 - 2.54 * (p - 1), 0, name, str(p)))
        elif p <= 31:          # unten, Pin 22 links
            bt.append(_pin(art, -11.43 + 2.54 * (p - 22), -43.18, 90, name, str(p)))
        else:                  # rechts, Pin 52 oben
            bt.append(_pin(art, 22.86, 38.1 - 2.54 * (52 - p), 180, name, str(p)))
    tpa = [_pin("input", -15.24, 7.62, 0, "LEFTINP", "2"), _pin("input", -15.24, 5.08, 0, "LEFTINM", "1"),
           _pin("input", -15.24, 0, 0, "RIGHTINP", "4"), _pin("input", -15.24, -2.54, 0, "RIGHTINM", "5"),
           _pin("input", -15.24, -7.62, 0, "SD", "6"), _pin("bidirectional", -15.24, -10.16, 0, "SDA", "7"),
           _pin("input", -15.24, -12.7, 0, "SCL", "8"),
           _pin("output", 15.24, 7.62, 180, "HPLEFT", "14"), _pin("output", 15.24, 5.08, 180, "HPRIGHT", "11"),
           _pin("passive", 15.24, 0, 180, "CPP", "18"), _pin("passive", 15.24, -2.54, 180, "CPN", "17"),
           _pin("power_out", 15.24, -7.62, 180, "CPVSS", "15"), _pin("passive", 15.24, -10.16, 180, "CPVSS", "16"),
           _pin("power_in", -2.54, 17.78, 270, "VDD", "20"), _pin("power_in", 2.54, 17.78, 270, "VDD", "12"),
           *[_pin("power_in" if p != "21" else "passive", -6.35 + 2.54 * i, -20.32, 90, "GND" if p != "21" else "EP", p)
             for i, p in enumerate(("3", "9", "10", "13", "19", "21"))]]
    bq = [_pin("power_in", -12.7, 5.08, 0, "IN", "1"), _pin("passive", -12.7, 0, 0, "TS", "3"),
          _pin("passive", -12.7, -2.54, 0, "ISET", "2"), _pin("passive", -12.7, -5.08, 0, "VSET", "7"),
          _pin("passive", -12.7, -7.62, 0, "TMR", "6"),
          _pin("power_out", 12.7, 5.08, 180, "OUT", "8"), _pin("open_collector", 12.7, 0, 180, "STAT", "5"),
          _pin("power_in", -1.27, -15.24, 90, "GND", "4"), _pin("passive", 1.27, -15.24, 90, "EP", "9")]
    ldo = [_pin("power_in", -10.16, 2.54, 0, "IN", "1"), _pin("input", -10.16, -2.54, 0, "EN", "3"),
           _pin("no_connect", 10.16, -2.54, 180, "NC", "4"), _pin("power_out", 10.16, 2.54, 180, "OUT", "5"),
           _pin("power_in", 0, -10.16, 90, "GND", "2")]
    # TPS2116DRL (TI SLVSFG1A, Tabelle 5-1): 1 GND, 2/7 VOUT, 3 VIN1, 4 PR1, 5 MODE, 6 VIN2, 8 ST (offener Drain)
    # VOUT passive (PWR_FLAG am Netz LADER_VIN), VIN1/VIN2 power_in (PWR_FLAG an VBUS_L/VBUS_R)
    mux = [_pin("power_in", -10.16, 5.08, 0, "VIN1", "3"), _pin("input", -10.16, 2.54, 0, "MODE", "5"),
           _pin("input", -10.16, 0, 0, "PR1", "4"), _pin("power_in", -10.16, -5.08, 0, "VIN2", "6"),
           _pin("passive", 10.16, 2.54, 180, "VOUT", "2"), _pin("passive", 10.16, 0, 180, "VOUT", "7"),
           _pin("open_collector", 10.16, -5.08, 180, "ST", "8"), _pin("power_in", 0, -10.16, 90, "GND", "1")]
    inhalt = ['(kicad_symbol_lib (version 20251024) (generator "kopfhoerer_generator") (generator_version "10.0")',
              *_symbol("FSC-BT1058", "U", f"{LIB}:Feasycom_FSC-BT1058", "Feasycom FSC-BT1058, Bluetooth 5.3 Audio "
                       "(QCC5181), 52 Stempel-Pads, Pins nach Datenblatt Tabelle 3-1", 40.64, 81.28, bt,
                       "../kaufteile/FSC-BT1058_Datasheet_EN.pdf"),
              *_symbol("TPA6130A2RTJ", "U", "Package_DFN_QFN:WQFN-20-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
                       "DirectPath-Stereo-Kopfhörerverstärker mit I²C (0x60), WQFN-20 (RTJ), Pad 21 = EP", 25.4, 33.02,
                       tpa, "https://www.ti.com/lit/ds/symlink/tpa6130a2.pdf", oben=12.7),
              *_symbol("BQ25172DSG", "U", "Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm",
                       "800-mA-Linearlader für 1–6 NiMH-Zellen, WSON-8 (DSG), Pad 9 = EP", 20.32, 25.4, bq,
                       "https://www.ti.com/lit/ds/symlink/bq25172.pdf"),
              *_symbol("TPS7A02DBV", "U", "Package_TO_SOT_SMD:SOT-23-5", "LDO 200 mA, 25 nA Iq, SOT-23-5 (DBV)",
                       15.24, 15.24, ldo, "https://www.ti.com/lit/ds/symlink/tps7a02.pdf"),
              *_symbol("TPS2116DRL", "U", "Package_TO_SOT_SMD:SOT-583-8", "Leistungsumschalter 2:1 mit Prioritäts-/Handbetrieb, "
                       "1,6–5,5 V, Rückstromsperre, SOT-583 (DRL)", 15.24, 15.24, mux,
                       "https://www.ti.com/lit/ds/symlink/tps2116.pdf"),
              ')']
    (PROJ / f"{LIB}.kicad_sym").write_text("\n".join(inhalt) + "\n", encoding="utf-8")
    _libcache.pop(LIB, None)


# =============================================================================
#  Projekt-Footprints
# =============================================================================
def _fp_kopf(name, beschr, tags, ref_y, wert_y, attr="smd"):
    return [f'(footprint {q(name)} (version 20260206) (generator "kopfhoerer_generator") (layer "F.Cu")',
            f'(descr {q(beschr)})', f'(tags {q(tags)})',
            f'(property "Reference" "REF**" (at 0 {f(ref_y)} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
            f'(property "Value" {q(name)} (at 0 {f(wert_y)} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
            f'(attr {attr})']


def _linie(a, b, layer, w=0.12):
    return (f'(fp_line (start {f(a[0])} {f(a[1])}) (end {f(b[0])} {f(b[1])}) (stroke (width {f(w)}) (type solid)) '
            f'(layer {q(layer)}))')


def _rechteck(x0, y0, x1, y1, layer, w):
    return [_linie((x0, y0), (x1, y0), layer, w), _linie((x1, y0), (x1, y1), layer, w),
            _linie((x1, y1), (x0, y1), layer, w), _linie((x0, y1), (x0, y0), layer, w)]


def _text(t, x, y, layer, size=0.8):
    return (f'(fp_text user {q(t)} (at {f(x)} {f(y)} 0) (layer {q(layer)}) '
            f'(effects (font (size {f(size)} {f(size)}) (thickness {f(round(size * 0.15, 3))}))))')


# FSC-BT1058 – Maßzeichnung Datenblatt Abb. 8-1 (Draufsicht), Ursprung = Modulmitte, y nach unten, Antenne oben.
BT_B, BT_L = 13.0, 26.9          # Breite × Länge ±0,2 mm
BT_PAD = (1.6, 0.6)              # Pad 1,6 × 0,6 mm (±0,2), Raster 1,0 mm
BT_PIN21_RAND = 1.5              # Mitte Pin 21/32 über der Unterkante (Abb. 8-1: 1,5 mm)
BT_PIN22_RAND = 2.0              # Mitte Pin 22/31 von der Seitenkante (Abb. 8-1: 2,0 mm)
BT_ANTENNE = 5.1                 # Antennenbereich ab Oberkante (Abb. 8-1: 5,1 mm)
BT_SPERR_SEITE = 5.0             # Keep-out seitlich über das Modul hinaus (Abb. 8-1: 5,0 mm)
BT_SPERR_OBEN = 10.1 - 5.1       # Keep-out über die Oberkante hinaus (Abb. 8-1: 10,1 mm gesamt − 5,1 mm Antenne)
# ANNAHME: Die Pads liegen mittig auf der Modulkante (0,8 mm innen / 0,8 mm außen) – Abb. 8-1 zeigt die Pads
#          über der Kante, ein Maß Pad–Kante fehlt. Für Handlötung ist der Überstand nach außen günstig.
# Abgeleitet: Pin 1 = Oberkante + 26,9 − 1,5 − 20 × 1,0 = 5,4 mm (passt zu 5,1 mm Antenne + 0,3 mm halbe Padbreite).


def bt1058_pad(n):
    """(x, y, sx, sy) von Pad n in Footprint-Koordinaten."""
    oben = -BT_L / 2
    y1 = oben + BT_L - BT_PIN21_RAND - 20 * 1.0          # Pin 1 / Pin 52
    if n <= 21:
        return (-BT_B / 2, round(y1 + (n - 1), 4), BT_PAD[0], BT_PAD[1])
    if n <= 31:
        return (round(-BT_B / 2 + BT_PIN22_RAND + (n - 22), 4), BT_L / 2, BT_PAD[1], BT_PAD[0])
    return (BT_B / 2, round(y1 + (52 - n), 4), BT_PAD[0], BT_PAD[1])


def erzeuge_bt1058(d):
    L = []
    for n in range(1, 53):
        x, y, sx, sy = bt1058_pad(n)
        L.append(f'(pad {q(n)} smd rect (at {f(x)} {f(y)}) (size {f(sx)} {f(sy)}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    x0, y0, x1, y1 = -BT_B / 2, -BT_L / 2, BT_B / 2, BT_L / 2
    ya = y0 + BT_ANTENNE
    L += _rechteck(x0, y0, x1, y1, "F.Fab", 0.1)
    L.append(_linie((x0, ya), (x1, ya), "F.Fab", 0.1))
    L.append(_text("ANTENNE", 0, y0 + 2.5, "F.Fab", 1.0))
    # Siebdruck: nur außerhalb der Pads (Oberkante + Ecken), Pin-1-Markierung links neben Pad 1
    s = 0.2
    # (Layout 28.10.2026: keine Siebdrucklinie an der Antennen-Stirnseite – die liegt 0,3 mm vor der Platinenkante)
    L += [_linie((x0 - s, y0 + 1.0), (x0 - s, bt1058_pad(1)[1] - 0.6), "F.SilkS"),
          _linie((x1 + s, y0 + 1.0), (x1 + s, bt1058_pad(52)[1] - 0.6), "F.SilkS"),
          _linie((x0 - s, y1 - 0.7), (x0 - s, y1 + s), "F.SilkS"), _linie((x0 - s, y1 + s), (x0 + 1.2, y1 + s), "F.SilkS"),
          _linie((x1 + s, y1 - 0.7), (x1 + s, y1 + s), "F.SilkS"), _linie((x1 + s, y1 + s), (x1 - 1.2, y1 + s), "F.SilkS")]
    px, py = bt1058_pad(1)[0] - 0.4, bt1058_pad(1)[1] - 0.95   # Pin-1-Punkt zur Antennenseite (nicht über die Platinenkante)
    L.append(f'(fp_circle (center {f(px)} {f(py)}) (end {f(px + 0.2)} {f(py)}) (stroke (width 0.1) (type solid)) '
             f'(fill yes) (layer "F.SilkS"))')
    # Sperrfläche Antenne (Abb. 8-1 „Keep Out“): kein Kupfer, keine Vias, keine Bauteile auf ALLEN Lagen
    kx0, kx1 = x0 - BT_SPERR_SEITE, x1 + BT_SPERR_SEITE
    ky0, ky1 = y0 - BT_SPERR_OBEN, ya
    L.append(f'(zone (net 0) (net_name "") (layers "*.Cu") (uuid {q(uid("bt-keepout"))}) (name "Antenne_Keepout") '
             f'(hatch full 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no) '
             f'(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) '
             f'(footprints not_allowed)) (placement (enabled no) (sheetname "")) '
             f'(fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) '
             f'(polygon (pts (xy {f(kx0)} {f(ky0)}) (xy {f(kx1)} {f(ky0)}) (xy {f(kx1)} {f(ky1)}) (xy {f(kx0)} {f(ky1)}))))')
    L += _rechteck(kx0, ky0, kx1, ky1, "Cmts.User", 0.1)
    L.append(_text("KEEP-OUT Antenne: kein Kupfer/Vias/Bauteile, alle Lagen (DB Abb. 8-1)", 0, ky0 + 1.0, "Cmts.User", 0.7))
    L.append(_text("DB Abb. 9-1: um den Antennenbereich keine leitfähigen Teile, Massefläche drumherum", 0,
                   ky0 + 2.2, "Cmts.User", 0.7))
    L.append(_text("Pads ANNAHME mittig auf Modulkante", 0, 6.0, "Cmts.User", 0.7))
    # Courtyard (Layout 28.10.2026): Modul + Pads + Sperrbereich vor der Antenne. Der seitliche Sperrbereich (5 mm
    # neben der Antenne) bleibt Regelfläche (keine Bauteile), gehört aber nicht zum Courtyard – sonst sperrt er die
    # ganze Modullänge für Bauteile neben dem Modul.
    L += _rechteck(x0 - BT_PAD[0] / 2 - 0.25, ky0 - 0.25, x1 + BT_PAD[0] / 2 + 0.25, y1 + BT_PAD[0] / 2 + 0.25,
                   "F.CrtYd", 0.05)
    inhalt = _fp_kopf("Feasycom_FSC-BT1058", "Feasycom FSC-BT1058 Bluetooth-Modul 13 x 26,9 x 2,2 mm, 52 Stempel-Pads "
                      "1,6 x 0,6 mm, Raster 1,0 mm, nach Datenblatt Abb. 8-1; Antennen-Keep-out als Regelfläche",
                      "Bluetooth Modul QCC5181 Feasycom", ky0 - 1.2, y1 + 2.0) + L + ['(embedded_fonts no)', ")"]
    (d / "Feasycom_FSC-BT1058.kicad_mod").write_text("\n".join(inhalt) + "\n", encoding="utf-8")


# Polungs-/Pin-1-Marken (LIESMICH §2.4): Footprint -> (Marken-Pad, Art). Art: „pin1“ = Punkt, „kathode“ = Balken,
# „stecker“ = Punkt + Ziffer 1. Nicht gepolt (keine Marke nötig): R/C 0603, Taster.
POL_MARKE = {
    "JLC_USB-C_HRO_TYPE-C-31-M-12": ("A1", "stecker"), "JLC_D_SMF_SOD-123FL": ("1", "kathode"),
    "JLC_SOT-23-6_USBLC6": ("1", "pin1"), "JLC_SOT-23-6_TPS22917": ("1", "pin1"), "JLC_SOT-23-5_TPS7A02": ("1", "pin1"),
    "JLC_SOT-23-3": ("1", "pin1"),
    "JLC_SOT-23-3_AO3401A": ("1", "pin1"), "JLC_SOT-583-8_TPS2116DRL": ("1", "pin1"), "JLC_WSON-8_2x2_BQ25172": ("1", "pin1"), "JLC_WQFN-20_4x4_TPA6130A2": ("1", "pin1"),
    "JLC_TSSOP-20_CH32V003": ("1", "pin1"), "JLC_JST_SH_SM02B-SRSS-TB": ("1", "stecker"),
    "JLC_JST_PH_S2B-PH-SM4-TB": ("1", "stecker"), "JLC_LED_RGB_MHS110CRGBCT_seitlich": ("1", "pin1"),
    "Feasycom_FSC-BT1058": ("1", "pin1"), "JLC_JST_SH_SM07B-SRSS-TB": ("1", "stecker"), "JLC_D_SOD-123_B5819W": ("1", "kathode"),
    "JLC_UFL_Hirose_U.FL-R-SMT-1": ("1", "pin1"),
}
MARKE_PAD_ABSTAND = 0.3        # Mindestabstand Siebdruck-Marke -> Kupferpad [mm]


def _marke_ort(pads, ziel, cx, cy):
    """Ort für die Marke neben dem Pad `ziel`: außerhalb aller Pads (>= MARKE_PAD_ABSTAND + Radius), möglichst nah am
    Pad und möglichst weit von der Bauteilmitte weg."""
    zx, zy, zsx, zsy = ziel

    def frei(x, y, r):
        return all(math.hypot(max(abs(x - px) - sx / 2, 0), max(abs(y - py) - sy / 2, 0)) >= MARKE_PAD_ABSTAND + r
                   for px, py, sx, sy in pads)
    for d in (0.45, 0.7, 1.0, 1.4, 1.9):
        kand = []
        for k in range(16):
            w = 2 * math.pi * k / 16
            x = zx + math.cos(w) * (zsx / 2 + d)
            y = zy + math.sin(w) * (zsy / 2 + d)
            if frei(x, y, 0.15):
                kand.append((-math.hypot(x - cx, y - cy), round(x, 3), round(y, 3)))
        if kand:
            return min(kand)[1:]
    raise RuntimeError("kein Platz für die Polungsmarke")


def _polmarke(name, pads_n, alle):
    """Siebdruck- und Fab-Marke für gepolte Footprints. pads_n: Nummer -> (x, y, sx, sy)."""
    if name not in POL_MARKE:
        return []
    pad, art = POL_MARKE[name]
    xs = [p[0] for p in alle]
    ys = [p[1] for p in alle]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    zx, zy, zsx, zsy = pads_n[pad]
    L = []
    if art == "kathode":       # Balken an der Kathodenseite (außen neben dem Kathodenpad)
        dx = 1 if zx > cx else -1
        bx = round(zx + dx * (zsx / 2 + MARKE_PAD_ABSTAND + 0.2), 3)
        h = round(zsy / 2, 3)
        L.append(f'(fp_poly (pts (xy {f(bx - 0.15)} {f(-h + zy)}) (xy {f(bx + 0.15)} {f(-h + zy)}) (xy {f(bx + 0.15)} '
                 f'{f(h + zy)}) (xy {f(bx - 0.15)} {f(h + zy)})) (stroke (width 0.05) (type solid)) (fill yes) '
                 f'(layer "F.SilkS"))')
    else:
        mx, my = _marke_ort(alle, (zx, zy, zsx, zsy), cx, cy)
        L.append(f'(fp_circle (center {f(mx)} {f(my)}) (end {f(round(mx + 0.15, 3))} {f(my)}) (stroke (width 0.1) '
                 f'(type solid)) (fill yes) (layer "F.SilkS"))')
        if art == "stecker":
            # „1“ auf die vom Bauteil abgewandte Seite der Marke (nicht über das Nachbarpad), JLC: Schrift ≥ 0,8 mm
            seite = (1 if mx > zx else -1) if abs(mx - zx) > 0.3 else (1 if zx > cx else -1)
            L.append(_text("1", round(mx + 0.85 * seite, 3), my, "F.SilkS", 0.8))
    # Fab-Marke: Dreieck auf dem Marken-Pad (Bestückungszeichnung)
    L.append(f'(fp_poly (pts (xy {f(zx - 0.2)} {f(zy - 0.2)}) (xy {f(zx + 0.2)} {f(zy - 0.2)}) (xy {f(zx)} {f(zy + 0.2)})) '
             f'(stroke (width 0.05) (type solid)) (fill yes) (layer "F.Fab"))')
    return L


def erzeuge_fremd(d):
    """Footprints aus der JLC-/EasyEDA-Pad-Geometrie (werkzeuge/easyeda_import.py -> fremd_footprints.json).
    Ursprung und Drehung bleiben wie in der EasyEDA-Bibliothek (= JLC-Bestückungsautomat)."""
    for name, t in FREMD.items():
        L, alle, pads_n = [], [], {}
        for p in t["pads"]:
            form = {"rect": "roundrect", "oval": "oval", "circle": "circle"}[p["form"]]
            for nummer in p["nummer"].split("+"):          # „A1+B12“ -> zwei Pads an derselben Stelle
                if p["tht"]:
                    bx, by = p["bohrung"]
                    bohr = f"(drill oval {f(bx)} {f(by)})" if abs(bx - by) > 1e-6 else f"(drill {f(bx)})"
                    L.append(f'(pad {q(nummer)} thru_hole {"rect" if form == "roundrect" else form} (at {f(p["x"])} '
                             f'{f(p["y"])}) (size {f(p["sx"])} {f(p["sy"])}) {bohr} (layers "*.Cu" "*.Mask"))')
                else:
                    rr = " (roundrect_rratio 0.15)" if form == "roundrect" else ""
                    L.append(f'(pad {q(nummer)} smd {form} (at {f(p["x"])} {f(p["y"])}) (size {f(p["sx"])} '
                             f'{f(p["sy"])}) (layers "F.Cu" "F.Paste" "F.Mask"){rr})')
                pads_n.setdefault(nummer, (p["x"], p["y"], p["sx"], p["sy"]))
            alle.append((p["x"], p["y"], p["sx"], p["sy"]))
        for h in t["loecher"]:
            L.append(f'(pad "" np_thru_hole circle (at {f(h["x"])} {f(h["y"])}) (size {f(h["d"])} {f(h["d"])}) '
                     f'(drill {f(h["d"])}) (layers "*.Cu" "*.Mask"))')
            alle.append((h["x"], h["y"], h["d"], h["d"]))
        px0 = min(x - sx / 2 for x, y, sx, sy in alle)
        px1 = max(x + sx / 2 for x, y, sx, sy in alle)
        py0 = min(y - sy / 2 for x, y, sx, sy in alle)
        py1 = max(y + sy / 2 for x, y, sx, sy in alle)
        u = t["umriss"] or {}
        if u and u["b"] < 20 and u["t"] < 20:
            # Gehäusegröße aus dem EasyEDA-3D-Kasten, zentriert auf die Padmitte (die Lage des 3D-Kastens ist in
            # EasyEDA teils gegen den Footprint versetzt; sonst Pad-Umriss)
            b_, t_ = (u["t"], u["b"]) if u.get("dreh", "0,0,0").split(",")[-1] in ("90", "270") else (u["b"], u["t"])
            mx, my = (px0 + px1) / 2, (py0 + py1) / 2
            ux0, uy0, ux1, uy1 = mx - b_ / 2, my - t_ / 2, mx + b_ / 2, my + t_ / 2
        else:
            ux0, uy0, ux1, uy1 = px0, py0, px1, py1
        L += _rechteck(round(ux0, 3), round(uy0, 3), round(ux1, 3), round(uy1, 3), "F.Fab", 0.1)
        L += _rechteck(round(min(px0, ux0) - 0.25, 2), round(min(py0, uy0) - 0.25, 2), round(max(px1, ux1) + 0.25, 2),
                       round(max(py1, uy1) + 0.25, 2), "F.CrtYd", 0.05)
        L += _polmarke(name, pads_n, alle)
        attr = "through_hole" if all(p["tht"] for p in t["pads"]) else "smd"
        inhalt = _fp_kopf(name, f'{t["bemerkung"]} (LCSC {t["lcsc"]}); Pad-Geometrie, Ursprung und Drehung aus der '
                          f'JLC-/EasyEDA-Bibliothek, Höhe {t["hoehe"]} mm', name, round(min(py0, uy0) - 1.2, 2),
                          round(max(py1, uy1) + 1.2, 2), attr) + L + ['(embedded_fonts no)', ")"]
        (d / f"{name}.kicad_mod").write_text("\n".join(inhalt) + "\n", encoding="utf-8")


def erzeuge_footprints():
    d = PROJ / f"{LIB}.pretty"
    d.mkdir(exist_ok=True)
    for alt in d.glob("*.kicad_mod"):          # veraltete Footprints (z. B. 1615-LED aus Entwurf 1) entfernen
        alt.unlink()
    erzeuge_bt1058(d)
    erzeuge_fremd(d)


# =============================================================================
#  Schaltplan (ein Blatt; Symbole gruppenweise in Reihen, Verbindungen über globale Labels)
# =============================================================================
def rot(px, py, r):
    x, y = px, -py
    c, s = round(math.cos(math.radians(r))), round(math.sin(math.radians(r)))
    return (x * c + y * s, -x * s + y * c)


def richtung(winkel):
    return (round(math.cos(math.radians(winkel))), -round(math.sin(math.radians(winkel))))


def r2(v):
    return round(v + 0.0, 2)


class Schaltplan:
    def __init__(self):
        self.el = []

    def draht(self, a, b):
        self.el.append(f'(wire (pts (xy {f(r2(a[0]))} {f(r2(a[1]))}) (xy {f(r2(b[0]))} {f(r2(b[1]))})) '
                       f'(stroke (width 0) (type default)) (uuid {q(uid("w", a, b))}))')

    def label(self, text, at, winkel):
        just = "left" if winkel in (0, 90) else "right"
        self.el.append(f'(global_label {q(text)} (shape passive) (at {f(r2(at[0]))} {f(r2(at[1]))} {winkel}) '
                       f'(fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just})) '
                       f'(uuid {q(uid("l", text, at))}) '
                       f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {f(r2(at[0]))} {f(r2(at[1]))} 0) '
                       f'(effects (font (size 1.27 1.27)) (hide yes))))')

    def nc(self, at):
        self.el.append(f'(no_connect (at {f(r2(at[0]))} {f(r2(at[1]))}) (uuid {q(uid("nc", at))}))')

    def text(self, t, at, size=1.27, bold=False, just="left bottom"):
        b = " (bold yes)" if bold else ""
        self.el.append(f'(text {q(t)} (exclude_from_sim no) (at {f(r2(at[0]))} {f(r2(at[1]))} 0) '
                       f'(effects (font (size {size} {size}){b}) (justify {just})) (uuid {q(uid("t", t, at))}))')


def pin_info(sym, t, p):
    px, py, pw = sym.pins[p]
    x0, y0, r = t.sch
    dx, dy = rot(px, py, r)
    return (x0 + dx, y0 + dy), int((pw + 180 + r) % 360)


def symbol_instanz(t, sym):
    x, y, r = t.sch
    if t.lib in ("Device:R", "Device:C"):
        (rx, ry, rj), (vx, vy, vj) = (x + 2.54, y - 1.27, "left"), (x + 2.54, y + 1.27, "left")
    elif t.lib == "Connector:TestPoint":
        (rx, ry, rj), (vx, vy, vj) = (x, y - 5.08, ""), (x, y - 7.62, "")
    else:
        a = rot(*sym.props.get("Reference", (0, 0)), r)
        b = rot(*sym.props.get("Value", (0, 0)), r)
        (rx, ry, rj), (vx, vy, vj) = (x + a[0], y + a[1], ""), (x + b[0], y + b[1], "")

    def eff(just, hide=False):
        return f"(effects (font (size 1.27 1.27)){f' (justify {just})' if just else ''}{' (hide yes)' if hide else ''})"
    felder = [("Footprint", t.fp), ("Datasheet", "~"), ("Description", t.beschr), ("LCSC", t.lcsc), ("JLC", t.jlc),
              ("MPN", t.mpn), ("Manufacturer", t.hersteller), ("Bemerkung", t.bem), ("LCSC_ERSATZ", t.ersatz),
              ("Ersatz_Hinweis", t.ersatz_hinweis)]
    out = [f'(symbol (lib_id {q(t.lib)}) (at {f(x)} {f(y)} {r}) (unit 1) (exclude_from_sim no) '
           f'(in_bom {"yes" if t.in_bom else "no"}) (on_board yes) (dnp {"yes" if t.dnp else "no"}) (uuid {q(uid("sym", t.ref))})',
           f'(property "Reference" {q(t.ref)} (at {f(r2(rx))} {f(r2(ry))} 0) {eff(rj)})',
           f'(property "Value" {q(t.wert)} (at {f(r2(vx))} {f(r2(vy))} 0) {eff(vj)})']
    out += [f'(property {q(k)} {q(v)} (at {f(x)} {f(y)} 0) {eff("", True)})' for k, v in felder]
    out += [f'(pin {q(p)} (uuid {q(uid("pin", t.ref, p))}))' for p in sorted(sym.pins, key=lambda s: (len(s), s))]
    out += [f'(instances (project {q(PROJEKT)} (path {q("/" + ROOT_UUID)} (reference {q(t.ref)}) (unit 1))))', ")"]
    return "\n".join(out)


GRUPPEN = [("Modul", "U1 – Bluetooth-Modul FSC-BT1058 (Handlötung; Antennen-Keep-out; J8 U.FL = Option, DNP)"),
           ("Verstaerker", "U2 – Kopfhörerverstärker TPA6130A2 (I²C 0x60), Treiber J4, Sternpunkt HP_GND"),
           ("MCU", "U3 – Mikrocontroller CH32V003F4P6, Tasten PLAY/PAIR digital, −/+/QUELLE als Leiter an PD4, Audio-Erkennung"),
           ("USB", "USB-C (nur Senke): R = J9 Laden + USB-Audio, TVS D3, CC R40/R41; L = J1 nur Laden (Reserve), TVS D1"),
           ("Lader", "U5 – NiMH-Lader BQ25172 (3 Zellen, 80 mA, 16 h), Ausgang VBAT_LADE über das Kabel nach R"),
           ("Akku", "Akku J2 mit Verpolschutz Q4, NTC J3 (zum Lader auf L), STAT-Pull-up R6"),
           ("Kabel", "Kabel L <-> R durch den Bügel (JST SH 7-pol., Pin 1 = Pin 1)"),
           ("Versorgung", "Lastschalter U6 (VSYS), LDO U4 (3V0, immer an), ADC-Teiler"),
           ("LED", "RGB-LED D2 (Anode VBAT), PWM über TIM1 und Q1–Q3"),
           ("Testpads", "Testpads (Unterseite, Pogo-Pins)"), ("Flags", "ERC-Markierungen")]
PAPIER = {"A3": (420, 297), "A2": (594, 420), "A1": (841, 594)}


def schaltplan_lage(T, syms, breite):
    def huelle(t):
        sym = syms[t.lib]
        x0 = y0 = x1 = y1 = 0.0
        for p, (px, py, pw) in sym.pins.items():
            ex, ey = rot(px, py, 0)
            d = richtung(int((pw + 180) % 360))
            net = t.pins.get(p)
            lg = (2.54 + 0.95 * len(net) + 3.5) if net else 2.54
            ax, ay = ex + d[0] * lg, ey + d[1] * lg
            x0, y0, x1, y1 = min(x0, ex, ax), min(y0, ey, ay), max(x1, ex, ax), max(y1, ey, ay)
        return x0 - 3.81, y0 - 8.89, x1 + 3.81, y1 + 3.81
    rechts = breite - 20.0
    titel = []
    x_start, y = 20.32, 66.04
    x, zeile_h = x_start, 0.0
    for gr, text in GRUPPEN:
        teile = [t for t in T if t.gruppe == gr]
        if not teile:
            continue
        gesamt = sum(huelle(t)[2] - huelle(t)[0] for t in teile)
        if x > x_start and x + gesamt > rechts:   # Gruppe passt nicht mehr ganz in die Zeile -> neue Zeile
            y += zeile_h + 10.16
            x, zeile_h = x_start, 0.0
        titel.append((text, (x, y)))
        for t in teile:
            x0, y0, x1, y1 = huelle(t)
            w, h = x1 - x0, y1 - y0 + 6.35
            if x + w > rechts:
                y += zeile_h + 7.62
                x, zeile_h = x_start, 0.0
            t.sch = (round((x - x0) / 2.54) * 2.54, round((y + 6.35 - y0) / 2.54) * 2.54, 0)
            x += w
            zeile_h = max(zeile_h, h)
        x += 15.24
    return titel, y + zeile_h


KABEL_TEXT = " · ".join(f"{n} {v[0]}{'/' + v[1] if v[1] != v[0] else ''}" for n, v in KABEL.items())
HINWEISE_JE = {
    "R": (
        "Platine R (rechte Muschel). Gegenstück: Platine L (USB-C Reserve + Lader). Kabel J7 (Pin = Netz auf L/R): " + KABEL_TEXT + "\n"
        "Netze: VBAT (3× NiMH, 3,0–5,1 V; Ladestrom kommt über J7 Pin 3) · VSYS (über U6, nur wenn MCU erlaubt: kein Laden "
        "UND VBAT < 4,25 V; nur Modul VBAT_IN) · VBUS_R (USB-C J9, über J7 Pin 7 zum Lader auf L) · VAMP (Verstärker, Schottky-ODER "
        "aus VSYS und VBUS_R) · 3V0 (LDO U4, immer an) · BT_3V3 (Modul Pin 31 -> VDD_IO, LED0-Pull-up) · HP_GND (Sternpunkt NT1)\n"
        "USB rechts: J9 (Laden + USB-Audio), D+/D− direkt an Modul 37/38, VBUS_R über LB1 (Werk: geschlossen) an VCHG = "
        "VCHG_SENSE (R36 100 kΩ, C25 1 µF); Modul läuft bei gestecktem USB aus VCHG, VSYS bleibt aus; „USB rechts steckt“ = Modul lebt "
        "bei VSYS_EN = 0, LADER_STAT LOW + Modul tot = Laden über links; Tasten −/+/Quelle als Widerstandsleiter an PD4 (ADC A7, 0/1,5/2,3/3,0 V). J8 U.FL (externe Antenne) ab Werk NICHT bestückt – braucht 0-Ω-Umbau auf "
        "dem Modul (DB Note 9).\n"
        "ANNAHMEN: BT1058-Pads mittig auf der Modulkante · Pinlage Side-View-LED nach EasyEDA (Pad 1 = Anode) · U_F der LED "
        "bei 5 mA · J2 Pin 1 = Plus · PD7 per Option Byte als GPIO (NRST aus) · I²C-Buskapazität 50 pF.\n"
        "Abweichungen von SCHALTUNG.md: Modul-RESET nur Testpad · LED0 nur an der MCU (Blau per PWM) · Ergänzt: SYS_CTRL-"
        "Pull-down R14 (DB 4.6), SD-Pull-down R20, Gate-Pull-downs R26–R28, VCHG-Pull-down R36, USB-C-Beschaltung R40–R42/D3."),
    "L": (
        "Platine L (linke Muschel). Gegenstück: Platine R (Hauptteil). Kabel J6 (Pin = Netz auf L/R): " + KABEL_TEXT + "\n"
        "Netze: VBUS_L (USB 5 V links) · VBUS_R (rechte Buchse, Kabel Ader 7) · LADER_VIN (Lader-Eingang, Umschalter U8 TPS2116: Vorrang VBUS_R, sonst VBUS_L, mit Rückstromsperre) · UM_PR1 (PR1-Teiler R43/R44, Schwelle VBUS_R ≈ 4 V) · VBAT_LADE (Lader-Ausgang, über das Kabel an VBAT hinter dem Verpolschutz auf R) · "
        "HP_L/HP_GND (vom Verstärker auf R zum Treiber L, HP_GND hier NICHT an GND)\n"
        "USB-C links nur zum Laden (Reserve, D+/D− offen). Lötbrücke LB7 werkseitig OFFEN (TS-Ersatz nur ohne NTC schließen). "
        "STAT-Pull-up sitzt auf R (R6 an 3V0)."),
}
HINWEISE = HINWEISE_JE[PLATINE]


def erzeuge_schaltplan(T):
    sp = Schaltplan()
    syms = {}
    for t in T:
        if t.lib not in syms:
            syms[t.lib] = LibSym(t.lib)
    for papier, (b, h) in PAPIER.items():
        titel, unten = schaltplan_lage(T, syms, b)
        if unten < h - 15:
            break
    for t in T:
        sym = syms[t.lib]
        for p in sym.pins:
            if p not in t.pins:
                raise RuntimeError(f"{t.ref}: Symbol-Pin {p} ohne Zuordnung (None = offen)")
            ende, aussen = pin_info(sym, t, p)
            net = t.pins[p]
            if net is None:
                sp.nc(ende)
                hw = t.hinweise.get(int(p)) if p.isdigit() else None
                if hw:
                    d = richtung(aussen)
                    sp.text(hw, (ende[0] + d[0] * 2.54, ende[1] + d[1] * 2.54 + 0.6), size=1.0,
                            just="right bottom" if d[0] < 0 else "left bottom")
                continue
            d = richtung(aussen)
            stub = (ende[0] + d[0] * 2.54, ende[1] + d[1] * 2.54)
            sp.draht(ende, stub)
            sp.label(net, stub, aussen)
        for p in t.pins:
            if p not in sym.pins:
                raise RuntimeError(f"{t.ref}: Pin {p} existiert nicht im Symbol {t.lib}")
    for txt, (x, y) in titel:
        sp.text(txt, (x, y), size=2.0, bold=True)
    sp.text(f"{TITEL} – {STAND}, {DATUM_DE}", (20.32, 22.86), size=4.0, bold=True)
    sp.text(HINWEISE, (20.32, 30.48), size=1.6, just="left top")
    tb = (f'(title_block (title {q(TITEL)}) (date {q(DATUM)}) (rev {q(STAND)}) '
          f'(comment 1 "Soll-Schaltung: SCHALTUNG.md; Werte-Herleitung: generator/kopfhoerer_pcb.py") '
          f'(comment 2 {q("U1 FSC-BT1058: Handlötung, bei JLC nicht bestücken; J8 U.FL: Option (DNP)" if PLATINE == "R" else "Platine L: Ladeteil, Kabel J6 zur Platine R")}) '
          f'(comment 3 "Lötbrücken statt Stiftleisten; Testpads für Pogo-Pins"))')
    inhalt = ['(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0")',
              f"(uuid {q(ROOT_UUID)})", f'(paper "{papier}")', tb,
              "(lib_symbols", *[s.raw for s in syms.values()], ")", *sp.el,
              *[symbol_instanz(t, syms[t.lib]) for t in T],
              '(sheet_instances (path "/" (page "1")))', "(embedded_fonts no)", ")"]
    (PROJ / f"{PROJEKT}.kicad_sch").write_text("\n".join(inhalt) + "\n", encoding="utf-8")
    print(f"Schaltplan: Papier {papier}, belegt bis y = {unten:.0f} mm")


def erzeuge_projekt():
    p = json.loads(Path("/usr/share/kicad/template/RaspberryPi-HAT/RaspberryPi-HAT.kicad_pro").read_text())
    p["meta"]["filename"] = f"{PROJEKT}.kicad_pro"
    p["sheets"] = [[ROOT_UUID, "Root"]]
    p["text_variables"] = {}
    p["boards"] = []
    sch = p["schematic"]
    sch["bom_export_filename"] = "ausgabe/stueckliste.csv"
    sch["legacy_lib_dir"] = ""
    sch["legacy_lib_list"] = []
    sch["plot_directory"] = "ausgabe/"
    (PROJ / f"{PROJEKT}.kicad_pro").write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fp_libs = ["Button_Switch_SMD", "Capacitor_SMD", "Connector_JST", "Connector_USB", "Diode_SMD", "Jumper", "NetTie",
               "Package_DFN_QFN", "Package_SO", "Package_SON", "Package_TO_SOT_SMD", "Resistor_SMD", "TestPoint"]
    z = ["(fp_lib_table", "  (version 7)",
         f'  (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.pretty")(options "")(descr "Projekt-Footprints"))']
    z += [f'  (lib (name "{lib}")(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty")(options "")(descr ""))'
          for lib in fp_libs]
    (PROJ / "fp-lib-table").write_text("\n".join(z + [")"]) + "\n", encoding="utf-8")
    sym_libs = ["Connector", "Connector_Generic", "Device", "Jumper", "MCU_WCH_RiscV", "Power_Management",
                "Power_Protection", "Switch", "Transistor_FET", "power"]
    z = ["(sym_lib_table", "  (version 7)"]
    z += [f'  (lib (name "{lib}")(type "KiCad")(uri "${{KICAD10_SYMBOL_DIR}}/{lib}.kicad_sym")(options "")(descr ""))'
          for lib in sym_libs]
    z.append(f'  (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.kicad_sym")(options "")(descr "Projekt-Symbole"))')
    (PROJ / "sym-lib-table").write_text("\n".join(z + [")"]) + "\n", encoding="utf-8")


# =============================================================================
#  Netzliste lesen / prüfen (Netzlisten-Wächter), ERC-Bericht
# =============================================================================
def lies_netzliste(pfad):
    t = sx_parse(Path(pfad).read_text(encoding="utf-8"))
    comps = {}
    for c in sx_find(sx_find(t, "components")[0], "comp"):
        d = {"value": sx_find(c, "value")[0][1], "footprint": (sx_find(c, "footprint") or [[None, ""]])[0][1],
             "props": {}}
        for pr in sx_find(c, "property"):
            val = sx_find(pr, "value")
            d["props"][sx_find(pr, "name")[0][1]] = val[0][1] if val else ""
        comps[sx_find(c, "ref")[0][1]] = d
    nets = {}
    for n in sx_find(sx_find(t, "nets")[0], "net"):
        nets[sx_find(n, "name")[0][1]] = {(sx_find(nd, "ref")[0][1], sx_find(nd, "pin")[0][1])
                                         for nd in sx_find(n, "node")}
    return comps, nets


def pruefe_netzliste(pfad):
    T = bauteile()
    comps, nets = lies_netzliste(pfad)
    fehler = []
    # 1. Generator-Bauteilliste gegen die handgeschriebene Soll-Belegung (SCHALTUNG.md)
    gen = {}
    nc = []
    for t in T:
        for p, n in t.pins.items():
            if n is None:
                nc.append((t.ref, p))
            else:
                gen.setdefault(n, set()).add((t.ref, p))
    for n in sorted(set(gen) | set(SOLL_NETZE)):
        if gen.get(n) != SOLL_NETZE.get(n):
            fehler.append(f"Generator ≠ Soll bei {n}: zu viel {sorted(gen.get(n, set()) - SOLL_NETZE.get(n, set()))}, "
                          f"fehlt {sorted(SOLL_NETZE.get(n, set()) - gen.get(n, set()))}")
    # 2. Netzliste gegen die Soll-Belegung, Netz für Netz
    for n, soll in SOLL_NETZE.items():
        soll = {x for x in soll if not x[0].startswith("#")}      # PWR_FLAG stehen nicht in der Netzliste
        ist = nets.get(n, set())
        if ist != soll:
            fehler.append(f"Netz {n}: fehlt {sorted(soll - ist)}, zu viel {sorted(ist - soll)}")
    for n, k in nets.items():
        if n not in SOLL_NETZE and not n.startswith("unconnected-"):
            fehler.append(f"unerwartetes Netz {n}: {sorted(k)}")
        if n.startswith("unconnected-") and len(k) != 1:
            fehler.append(f"Netz {n} verbindet mehrere Pins: {sorted(k)}")
    belegt = {x for k in SOLL_NETZE.values() for x in k}
    for n, k in nets.items():
        for x in k:
            if n.startswith("unconnected-") and x in belegt:
                fehler.append(f"Pin {x[0]}.{x[1]} ist offen, soll an {[m for m, s in SOLL_NETZE.items() if x in s]}")
    for ref, p in nc:
        if (ref, p) in belegt:
            fehler.append(f"Pin {ref}.{p} im Generator offen, laut Soll belegt")
    # 3. Bauteile: Referenzen, LCSC-Feld, JLC-Bestückung, Lötbrücken-Art, Werte
    soll_refs = {t.ref for t in T if not t.ref.startswith("#")}
    if set(comps) != soll_refs:
        fehler.append(f"Bauteile: fehlt {sorted(soll_refs - set(comps))}, zu viel {sorted(set(comps) - soll_refs)}")
    for ref, c in comps.items():
        pr = c["props"]
        if ref.startswith(("LB", "TP", "NT")):
            continue
        if ref == "U1":
            if pr.get("LCSC", "x") != "" or pr.get("JLC") != JLC_HAND or "Feasycom_FSC-BT1058" not in c["footprint"]:
                fehler.append(f"U1: LCSC muss leer, JLC = „{JLC_HAND}“, Footprint {LIB}:Feasycom_FSC-BT1058 sein")
        elif not re.fullmatch(r"C\d+", pr.get("LCSC", "")) or pr.get("JLC") != (JLC_OPTION if ref == "J8" else JLC_JA):
            fehler.append(f"{ref}: LCSC-Nummer fehlt/ungültig ({pr.get('LCSC')!r}) oder JLC-Feld falsch")
        if not c["footprint"]:
            fehler.append(f"{ref}: kein Footprint")
    for ref, art in LB_SOLL.items():
        fp = comps.get(ref, {}).get("footprint", "")
        if f"_{art}_" not in fp or "SolderJumper" not in fp:
            fehler.append(f"{ref}: Footprint {fp!r} – Soll SolderJumper {art}")
    if any(r.startswith("JP") for r in comps):
        fehler.append("Stiftleisten-Jumper (JP…) gefunden – Nutzerregel: nur Lötbrücken")
    for ref, w in SOLL_WERTE.items():
        if comps.get(ref, {}).get("value") != w:
            fehler.append(f"{ref}: Wert {comps.get(ref, {}).get('value')!r}, Soll {w}")
    if abs(K_ISET / R_ISET - LADESTROM_SOLL) > 0.005:
        fehler.append(f"Ladestrom {K_ISET / R_ISET * 1000:.1f} mA weicht von 80 mA ab")
    # 4. Sicherheits-/Funktionsregeln
    def an(n):
        return nets.get(n, set())
    if any(r in GESTRICHEN for r in comps):
        fehler.append(f"seit Entwurf 2 gestrichene Teile vorhanden: {sorted(set(comps) & GESTRICHEN)}")
    kab = KABEL_REF[PLATINE]
    for n, v in KABEL.items():
        soll = v[0] if PLATINE == "L" else v[1]
        if (kab, str(n)) not in an(soll):
            fehler.append(f"Kabelstecker {kab} Pin {n}: nicht an {soll} (Tabelle KABEL)")
    if PLATINE == "L":
        if an("HP_GND") & an("GND"):
            fehler.append("L: HP_GND darf auf L nicht an GND (Sternpunkt NT1 auf R)")
        if sorted(p for r, p in an("VBUS_L") if r == "J1") != ["A4", "A9", "B4", "B9"]:
            fehler.append("L: USB-C VBUS-Pins nicht vollständig an VBUS_L")
        if any(("J1", p) in k for k in nets.values() for p in ("A6", "A7", "B6", "B7") if len(k) > 1):
            fehler.append("L: USB-Datenleitungen D+/D− sollen offen sein (linke Buchse nur Laden)")
        if ("U5", "8") not in an("VBAT_LADE") or ("U5", "1") not in an("LADER_VIN"):
            fehler.append("L: Lader IN an LADER_VIN, OUT an VBAT_LADE")
        # Umschalter U8 (TPS2116DRL, Datenblatt Tabelle 5-1): Pin-Zuordnung, Prioritätsbetrieb, keine Direktverbindung der Buchsen
        u8 = {"1": "GND", "2": "LADER_VIN", "3": "VBUS_R", "4": "UM_PR1", "5": "VBUS_R", "6": "VBUS_L", "7": "LADER_VIN"}
        for pin_, netz_ in u8.items():
            if ("U8", pin_) not in an(netz_):
                fehler.append(f"U8 (TPS2116) Pin {pin_} muss an {netz_} liegen (1 GND, 2/7 VOUT, 3 VIN1 = VBUS_R mit Vorrang, "
                              f"4 PR1, 5 MODE = VIN1 -> Prioritätsbetrieb, 6 VIN2 = VBUS_L)")
        if any(r == "U8" for n_, k_ in nets.items() for r, p_ in k_ if p_ == "8" and len(k_) > 1):
            fehler.append("U8 Pin 8 (ST, offener Drain) soll offen bleiben")
        if an("UM_PR1") != {("U8", "4"), ("R43", "2"), ("R44", "1")} or ("R43", "1") not in an("VBUS_R") or ("R44", "2") not in an("GND"):
            fehler.append("PR1-Teiler: R43 (33k) VBUS_R -> PR1, R44 (10k) PR1 -> GND, sonst nichts an PR1")
        if an("VBUS_L") & an("VBUS_R") or an("VBUS_L") & an("LADER_VIN") or an("VBUS_R") & an("LADER_VIN"):
            fehler.append("L: VBUS_L, VBUS_R und LADER_VIN dürfen nicht direkt verbunden sein (nur über U8)")
        if any(r in ("D6", "D7") for n_, k_ in nets.items() for r, _p in k_):
            fehler.append("L: D6/D7 (Schottky-Entkopplung) sind durch U8 ersetzt")
    else:
        if ("U1", "33") not in an("VSYS") or any(r == "U1" for r, _ in an("VBAT")):
            fehler.append("Modul VBAT_IN (33) nur an VSYS – nie direkt an VBAT (max. 4,3 V)")
        if any(r in ("U1", "U2") for r, _ in an("VBAT")):
            fehler.append("Modul/Verstärker hängen direkt an VBAT")
        if any(r == "U1" for r, _ in an("3V0")) or ("U1", "36") not in an("BT_3V3") or ("U1", "31") not in an("BT_3V3"):
            fehler.append("Rückspeisung: Modul-Pins dürfen nicht an 3V0 hängen, VDD_IO (36) nur an BT_3V3 (Pin 31)")
        if sorted(p for r, p in an("GND") if r == "U1") != sorted(["1", "22", "32", "50", "52"]):
            fehler.append("Modul-GND nicht genau Pins 1/22/32/50/52")
        if an("RF_EXT") != {("U1", "51"), ("J8", "1")}:
            fehler.append("Modul RF_OUT (51) darf nur an die U.FL-Option J8 (DNP) – Onboard-Antenne bleibt Standard")
        if comps.get("J8", {}).get("props", {}).get("JLC") != JLC_OPTION:
            fehler.append("J8 (U.FL) muss als DNP-Option gekennzeichnet sein")
        if an("BT_VCHG") != {("U1", "39"), ("U1", "29"), ("R36", "1"), ("R47", "2"), ("C25", "1")}:
            fehler.append("VCHG/VCHG_SENSE: 29 direkt an 39 (DB), nur R36/C25 nach GND und R47 (10 Ω) -> LB1 -> VBUS_R")
        if an("VBUS_R") & {("U1", p) for p in map(str, range(1, 53))} or ("LB1", "1") not in an("VBUS_R"):
            fehler.append("VBUS_R darf nur über LB1 an das Modul (VCHG), nie an andere Modulpins")
        if an("USB_DP") != {("J9", "A6"), ("J9", "B6"), ("U1", "37")} or an("USB_DN") != {("J9", "A7"), ("J9", "B7"), ("U1", "38")}:
            fehler.append("USB D+/D−: Modul 37/38 nur an J9 A6+B6 / A7+B7 (keine Serienwiderstände, kein ESD-Baustein)")
        if sorted(p for r, p in an("VBUS_R") if r == "J9") != ["A4", "A9", "B4", "B9"]:
            fehler.append("R: USB-C J9 VBUS-Pins nicht vollständig an VBUS_R")
        # Verstärker-Versorgung (Entwurf 6): U2 nur an VAMP; VAMP nur über zwei Schottky (Kathode an VAMP) aus VSYS und VBUS_R
        if any(r == "U2" for r, _ in an("VSYS")) or {p for r, p in an("VAMP") if r == "U2"} != {"12", "20"}:
            fehler.append("Verstärker-Versorgung U2 12/20 nur an VAMP (nicht direkt an VSYS)")
        for d_, quelle in (("D4", "VSYS"), ("D5", "VBUS_D5")):   # D5 über R48 (2,2 Ω, Entwurf 7) an VBUS_R
            if ("%s" % d_, "1") not in an("VAMP") or (d_, "2") not in an(quelle):
                fehler.append(f"{d_}: Kathode (Pad 1) muss an VAMP, Anode (Pad 2) an {quelle}")
        if an("VBUS_D5") != {("R48", "2"), ("D5", "2")} or ("R48", "1") not in an("VBUS_R"):
            fehler.append("D5-Anode nur über R48 (2,2 Ω) an VBUS_R")
        if comps.get("LB1", {}).get("value") != "geschlossen":
            fehler.append("LB1 muss werkseitig geschlossen sein")
        if an("HP_GND") & an("GND") or ("NT1", "1") not in an("HP_GND") or ("NT1", "2") not in an("GND"):
            fehler.append("HP_GND nicht getrennt über die Netzbrücke NT1 an GND")
        u3 = {p: n for n, k in nets.items() for r, p in k if r == "U3"}
        for pin, (netz, _, _) in MCU_PINS.items():
            if u3.get(str(pin)) != netz:
                fehler.append(f"MCU-Pin {pin}: Netz {u3.get(str(pin))!r}, Soll {netz}")
        if (u3.get("2"), u3.get("3"), u3.get("11"), u3.get("12"), u3.get("18")) != ("UART_TX", "UART_RX", "I2C_SDA",
                                                                                     "I2C_SCL", "SWIO"):
            fehler.append("USART1 (PD5/PD6), I²C1 (PC1/PC2) oder SWIO (PD1) nicht auf den Standardpins")
        for farbe in ("R", "G", "B"):
            pins = [p for p, n in u3.items() if n == f"LED_{farbe}_PWM"]
            if len(pins) != 1 or int(pins[0]) not in PWM_STANDARD:
                fehler.append(f"LED {farbe}: Gate nicht auf einem PWM-Timer-Kanal ({pins})")
        for netz in ("VBAT_ADC", "AUDIO_DET", "TASTEN_ADC"):
            pins = [p for p, n in u3.items() if n == netz]
            if len(pins) != 1 or int(pins[0]) not in ADC_KANAL:
                fehler.append(f"{netz}: nicht auf einem ADC-Kanal ({pins})")
        exti = [int(p) for p, n in u3.items() if n in ("TASTE1", "TASTE2", "BT_LED0", "LADER_STAT")]
        nummern = [int(re.match(r"P[ACD](\d)", MCU_PINS[p][2]).group(1)) for p in exti]
        if len(set(nummern)) != len(nummern):
            fehler.append(f"Weck-/Interrupt-Eingänge teilen sich eine EXTI-Leitung: {exti}")
        # Tastenleiter (Entwurf 5): Pegel je Taste und Abstand zu den Firmware-Schwellen 0,75 / 1,9 / 2,65 V
        def _ohm(w):
            return float(w.replace("k", "e3").replace("M", "e6"))
        r_pu = _ohm(comps.get("R37", {}).get("value", "0"))
        pegel = [0.0] + [3.0 * _ohm(comps.get(r, {}).get("value", "0")) /
                         (r_pu + _ohm(comps.get(r, {}).get("value", "0"))) for r in ("R38", "R39")] + [3.0]
        for u, (lo, hi) in zip(pegel, ((None, 0.75), (0.75, 1.9), (1.9, 2.65), (2.65, None))):
            if (lo is not None and u - lo < 0.3) or (hi is not None and hi - u < 0.3):
                fehler.append(f"Tastenleiter: Pegel {u:.2f} V zu nah an einer Schwelle (0,75/1,9/2,65 V)")
    # 5. Lehren aus dem K2 (LEHREN-AUS-K2.md)
    for ref, c in comps.items():
        if not re.fullmatch(r"[A-Z]+[0-9]+", ref):
            fehler.append(f"Referenz {ref!r}: muss Buchstaben + Zahl sein (Lehre 5)")
        fp = c["footprint"]
        if re.search(r"PinHeader|PinSocket|Jumper:.*Pin|Jumper_\dx|Jumper:Jumper", fp):
            fehler.append(f"{ref}: Stiftleisten-/Jumper-Footprint {fp} verboten – nur Lötbrücken (Lehre 1)")
        if ref.startswith("TP") and c["value"] != TP_KURZ.get(next((n for n, k in nets.items() if (ref, "1") in k), ""), None):
            fehler.append(f"{ref}: Wert {c['value']!r} ist nicht der Siebdruck-Kurztext (Lehre 4)")
    # 6. JLC-Drehungen (LIESMICH §2.3): jedes Teil mit LCSC-Nummer hat einen EasyEDA-Footprint oder JLC_DREHUNG
    for ref, c in comps.items():
        lcsc = c["props"].get("LCSC", "")
        if not lcsc:
            continue
        fp_name = c["footprint"].split(":", 1)[-1]
        if not (c["footprint"].startswith(f"{LIB}:") and fp_name in FREMD) and lcsc not in JLC_DREHUNG:
            fehler.append(f"{ref} ({lcsc}): Footprint {c['footprint']} ist kein EasyEDA-Footprint und fehlt in JLC_DREHUNG")
        elif fp_name in FREMD and FREMD[fp_name]["lcsc"] != lcsc and fp_name not in ("JLC_R0603", "JLC_C0603"):
            # R/C 0603: ein gemeinsames Lötbild für alle Werte (ANNAHME: EasyEDA-Gehäuse „R0603“/„C0603“ identisch)
            fehler.append(f"{ref}: EasyEDA-Footprint {fp_name} gehört zu {FREMD[fp_name]['lcsc']}, Teil ist {lcsc}")
    # 7. Polungsmarken (LIESMICH §2.4): jedes gepolte Teil (U, D, Q, J) hat eine gefüllte Siebdruck-Marke neben dem
    #    Pin-1-/Kathoden-Pad und eine Fab-Marke
    for ref, c in comps.items():
        if not re.match(r"(U|D|Q|J)\d", ref):
            continue
        fp_name = c["footprint"].split(":", 1)[-1]
        if fp_name not in POL_MARKE:
            fehler.append(f"{ref}: Footprint {fp_name} hat keine Polungsmarke (POL_MARKE)")
            continue
        baum = sx_parse(fp_datei(c["footprint"]).read_text(encoding="utf-8"))
        pad = [x for x in sx_find(baum, "pad") if x[1] == POL_MARKE[fp_name][0]]
        if not pad:
            fehler.append(f"{ref}: Marken-Pad {POL_MARKE[fp_name][0]} fehlt im Footprint")
            continue
        px, py = float(sx_find(pad[0], "at")[0][1]), float(sx_find(pad[0], "at")[0][2])
        lagen = {}
        for el in sx_find(baum, "fp_circle") + sx_find(baum, "fp_poly"):
            if not sx_find(el, "fill") or sx_find(el, "fill")[0][1] != "yes":
                continue
            pts = sx_find(el, "center") or (sx_find(sx_find(el, "pts")[0], "xy") if sx_find(el, "pts") else [])
            for pt in pts:
                if math.hypot(float(pt[1]) - px, float(pt[2]) - py) <= 2.5:
                    lagen[sx_find(el, "layer")[0][1]] = True
        if not ("F.SilkS" in lagen and "F.Fab" in lagen) and not (ref == "U1" and "F.SilkS" in lagen):
            fehler.append(f"{ref}: Polungsmarke fehlt (Siebdruck {'F.SilkS' in lagen}, Fab {'F.Fab' in lagen})")
    knapp = []
    for fp in sorted({c["footprint"] for c in comps.values()}):
        d = padabstand(fp)
        if d <= PADABSTAND_MIN + 1e-6:
            knapp.append(f"{fp} ({d:.3f} mm)")
            if fp not in PADABSTAND_AUSNAHMEN:
                fehler.append(f"Footprint {fp}: Padabstand {d:.3f} mm <= {PADABSTAND_MIN} mm und nicht als Ausnahme "
                              "dokumentiert (Lehre 7)")
    if fehler:
        print("NETZLISTEN-WÄCHTER: FEHLER")
        for x in fehler:
            print("  -", x)
        sys.exit(1)
    regeln_txt = ("USB-C nur Senke, D+/D− offen, Lader IN=LADER_VIN (TPS2116 U8 aus VBUS_R mit Vorrang und VBUS_L)/OUT=VBAT_LADE, "
                  "HP_GND nicht an GND, LB7 offen"
                  if PLATINE == "L" else
                  "Modul VBAT_IN nur an VSYS, VCHG=VCHG_SENSE über LB1 (geschlossen) an VBUS_R, USB D+/D− an J9, "
                  "Verstärker an VAMP (Schottky aus VSYS/VBUS_R), RF_OUT nur an J8 (DNP), HP_GND über NT1, "
                  "U1 Handlötung, MCU-Pins: USART1/I²C1/SWIO Standard, LED-PWM TIM1, ADC A0/A1/A7")
    print(f"Netzlisten-Wächter Platine {PLATINE} OK: {len(SOLL_NETZE)} Netze exakt wie Soll, {len(nc)} offene Pins, "
          f"{len(comps)} Bauteile; Kabelstecker {KABEL_REF[PLATINE]} Pin für Pin wie KABEL; {regeln_txt}; "
          f"Referenzen Buchstabe+Zahl, keine Stiftleisten, Testpads beschriftet; alle JLC-Teile mit EasyEDA-Footprint "
          f"(JLC_DREHUNG: {len(JLC_DREHUNG)} Einträge), Polungsmarken an allen gepolten Teilen.")
    print(f"Padabstand <= {PADABSTAND_MIN} mm (dokumentierte Ausnahmen): " + (", ".join(knapp) or "keine"))


# Lehre K2 Nr. 7: Padabstand (Kante–Kante, verschiedene Pads) >= 0,2 mm bevorzugt; unvermeidbare Ausnahmen hier
PADABSTAND_MIN = 0.2
# Footprints mit Padabstand <= 0,2 mm (gemessen mit „kopfhoerer_pcb.py padabstand“, 28.10.2026) – unvermeidbar:
PADABSTAND_AUSNAHMEN = {
    f"{LIB}:JLC_USB-C_HRO_TYPE-C-31-M-12": "USB-C-Kontaktraster 0,5 mm, Hersteller-Lötbild",
    f"{LIB}:JLC_WQFN-20_4x4_TPA6130A2": "TPA6130A2 nur als QFN/DSBGA lieferbar",
    f"{LIB}:JLC_WSON-8_2x2_BQ25172": "BQ25172 nur als WSON-8 lieferbar",
}


def fp_datei(fp):
    lib, name = fp.split(":")
    if lib == LIB:
        return PROJ / f"{LIB}.pretty" / f"{name}.kicad_mod"
    return Path("/usr/share/kicad/footprints") / f"{lib}.pretty" / f"{name}.kicad_mod"


def padabstand(fp):
    """Kleinster Kante-zu-Kante-Abstand zweier Kupferpads mit verschiedener Nummer (Rechteck-Näherung)."""
    pads = []
    for pd in sx_find(sx_parse(fp_datei(fp).read_text(encoding="utf-8")), "pad"):
        lagen = sx_find(pd, "layers")
        if pd[2] == "np_thru_hole" or not any("Cu" in x for x in (lagen[0][1:] if lagen else [])):
            continue            # Bohrungen ohne Kupfer, reine Pasten-Öffnungen
        at, size = sx_find(pd, "at")[0], sx_find(pd, "size")[0]
        w, h = float(size[1]), float(size[2])
        if len(at) > 3 and round(float(at[3])) % 180 == 90:
            w, h = h, w
        pads.append((pd[1], float(at[1]), float(at[2]), w, h))
    best = 99.0
    for i, a in enumerate(pads):
        for b in pads[i + 1:]:
            if a[0] == b[0] and a[0] != "":
                continue
            dx = abs(a[1] - b[1]) - (a[3] + b[3]) / 2
            dy = abs(a[2] - b[2]) - (a[4] + b[4]) / 2
            d = math.hypot(dx, dy) if dx > 0 and dy > 0 else max(dx, dy)
            if d > 0:           # überlappende Pads = absichtlich verschmolzenes Kupfer (z. B. USB-C A1/B12)
                best = min(best, d)
    return round(best, 3)


def pruefe_kabel(netz_l, netz_r, aus):
    """Kabel-Wächter: J6 (Platine L) und J7 (Platine R) Pin für Pin gegen die Tabelle KABEL, gleicher Steckertyp und
    gleicher Footprint auf beiden Seiten (1:1-Kabel, Pin 1 = Pin 1). Schreibt die Kabelbelegung als Markdown."""
    fehler, zeilen = [], []
    seiten = {}
    for pl, pfad in (("L", netz_l), ("R", netz_r)):
        comps, nets = lies_netzliste(pfad)
        ref = KABEL_REF[pl]
        if ref not in comps:
            fehler.append(f"Platine {pl}: Kabelstecker {ref} fehlt")
            continue
        pin_netz = {p: n for n, k in nets.items() for r, p in k if r == ref}
        anschl = {n: sorted(f"{r}.{p}" for r, p in nets[n] if r != ref) for n in set(pin_netz.values())}
        seiten[pl] = (comps[ref], pin_netz, anschl)
    if len(seiten) == 2:
        (cl, pl_, al), (cr, pr_, ar) = seiten["L"], seiten["R"]
        if cl["footprint"] != cr["footprint"] or cl["props"].get("LCSC") != cr["props"].get("LCSC"):
            fehler.append(f"Kabelstecker verschieden: {cl['footprint']} / {cr['footprint']}")
        for n, (nl, nr, bed) in KABEL.items():
            il, ir = pl_.get(str(n)), pr_.get(str(n))
            ok = il == nl and ir == nr
            if not ok:
                fehler.append(f"Ader {n}: L {il!r} (Soll {nl}), R {ir!r} (Soll {nr})")
            zeilen.append(f"| {n} | {nl} | {', '.join(al.get(il, [])) or '–'} | {nr} | {', '.join(ar.get(ir, [])) or '–'} | "
                          f"{bed} | {'OK' if ok else 'FEHLER'} |")
        extra = sorted(set(pl_) - {str(n) for n in KABEL}) + sorted(set(pr_) - {str(n) for n in KABEL})
        if extra:
            fehler.append(f"Kabelstecker: unerwartete belegte Pins {extra}")
    text = [f"# Kabelbelegung L <-> R (erzeugt {DATUM_DE} vom Kabel-Wächter, generator/kopfhoerer_pcb.py)", "",
            f"Stecker auf beiden Platinen: JST SH 1,0 mm, 7-polig, liegend, **SM07B-SRSS-TB (LCSC {KABEL_LCSC}, JLC Extended)**, "
            f"auf L = **{KABEL_REF['L']}**, auf R = **{KABEL_REF['R']}**. Kabel: 7 Adern **1:1** (Pin 1 = Pin 1), "
            "Gegenstecker JST SHR-07V-S(-B) + 7 SSH-003T-P0.2-Crimpkontakte je Seite (oder fertig konfektioniertes "
            "JST-SH-7-Kabel „gleiche Richtung“/„same side“ – bei Fertigkabeln auf 1:1 achten, manche sind gedreht!).", "",
            "Aderwahl (ANNAHME): Litze AWG 30, Länge nach Bügel (≈ 40 cm), Ader 1/2 (Kopfhörer L) miteinander verdrillt, "
            "Ader 3/4 (Laden) miteinander verdrillt; Ader 7 (VBUS_R) neben Ader 6 oder 4 führen.", "",
            "| Pin | Netz auf L | angeschlossen auf L | Netz auf R | angeschlossen auf R | Bedeutung | Prüfung |",
            "|---|---|---|---|---|---|---|", *zeilen, "",
            "Hinweise:",
            "- Ader 2 HP_GND ist die Masse-Rückleitung des linken Treibers. Sie ist auf L **nicht** mit GND verbunden und "
            "trifft erst auf R am Sternpunkt NT1 (Verstärker-Massepin) auf GND – sonst Brummschleife über Ader 4.",
            "- Ader 3 trägt den Ladestrom (max. 80 mA) vom Lader-Ausgang (L) zu VBAT hinter dem Verpolschutz Q4 (R). "
            "Bei verpolt gestecktem Akku sperrt Q4; der Lader sieht dann keine Zellen (TS/VSET-Logik) – nichts geht kaputt.",
            "- Ader 7 führt das USB-5-V der rechten Buchse J9 (R) zum Lader auf L (Umschalter U8 TPS2116 auf L, VIN1 mit Vorrang, "
            "Schwelle ≈ 4 V über R43/R44; Rückstromsperre im Chip): max. ca. 80 mA Ladestrom; die linke Buchse (VIN2) wird nur "
            "benutzt, wenn VBUS_R fehlt oder unter ≈ 4 V liegt; keine Buchse speist die andere zurück.",
            "- Ader 5 (NTC) und 6 (STAT) beziehen sich auf Ader 4 (GND). STAT ist Open Drain, der Pull-up R6 (10 kΩ an 3V0) "
            "sitzt auf R; ohne USB (Lader stromlos) bleibt STAT hochohmig = HIGH.",
            "", f"Ergebnis: {'OK – beide Seiten stimmen Pin für Pin mit der Tabelle KABEL überein' if not fehler else 'FEHLER'}"]
    text += [f"- {x}" for x in fehler]
    Path(aus).write_text("\n".join(text) + "\n", encoding="utf-8")
    if fehler:
        print("KABEL-WÄCHTER: FEHLER")
        for x in fehler:
            print("  -", x)
        sys.exit(1)
    print(f"Kabel-Wächter OK: {KABEL_REF['L']} (L) und {KABEL_REF['R']} (R) Pin für Pin wie KABEL ({len(KABEL)} Adern, 1:1), "
          f"gleicher Footprint; Belegung -> {Path(aus).name}")


def bericht_erc(pfad):
    from collections import Counter
    d = json.loads(Path(pfad).read_text(encoding="utf-8"))
    v = [x for sh in d.get("sheets", []) for x in sh.get("violations", [])]
    c = Counter(x["severity"] for x in v)
    print(f"ERC: {len(v)} Einträge (Fehler {c.get('error', 0)}, Warnungen {c.get('warning', 0)})")
    for (sev, typ), n in sorted(Counter((x["severity"], x["type"]) for x in v).items()):
        print(f"    {sev:8s} {typ:35s} {n}")
        for x in [x for x in v if x["type"] == typ][:4]:
            print("        ", x.get("description", ""), "|", "; ".join(i.get("description", "") for i in x.get("items", [])))
    if c.get("error", 0):
        print("ERC: FEHLER – Abbruch.")
        sys.exit(1)


def pins_tabelle():
    print("| Pin | Port | Netz | Funktion | Alternativfunktionen (Datenblatt) |")
    print("|---|---|---|---|---|")
    alle = dict(MCU_PINS)
    alle[7] = ("GND", "VSS", "VSS")
    alle[9] = ("3V0", "VDD (100 nF + 1 µF)", "VDD")
    for p in sorted(alle):
        n, fkt, alt = alle[p]
        print(f"| {p} | {alt.split('/')[0]} | {n} | {fkt} | {alt} |")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    cmd = sys.argv[1]
    if cmd == "schaltplan":
        T = bauteile()
        erzeuge_projekt()
        erzeuge_symbole()
        erzeuge_footprints()
        erzeuge_schaltplan(T)
        print(f"Schaltplan erzeugt: {len([t for t in T if not t.ref.startswith('#')])} Bauteile")
    elif cmd == "pruefe-netzliste":
        pruefe_netzliste(sys.argv[2])
    elif cmd == "pruefe-kabel":
        pruefe_kabel(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "bericht-erc":
        bericht_erc(sys.argv[2])
    elif cmd == "padabstand":
        for t in bauteile():
            if t.fp:
                print(f"{t.ref:5s} {padabstand(t.fp):6.3f}  {t.fp}")
    elif cmd == "pins":
        pins_tabelle()
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
