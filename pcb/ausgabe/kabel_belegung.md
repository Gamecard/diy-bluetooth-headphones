# Kabelbelegung L <-> R (erzeugt 01.12.2026 vom Kabel-Wächter, generator/kopfhoerer_pcb.py)

Stecker auf beiden Platinen: JST SH 1,0 mm, 7-polig, liegend, **SM07B-SRSS-TB (LCSC C160406, JLC Extended)**, auf L = **J6**, auf R = **J7**. Kabel: 7 Adern **1:1** (Pin 1 = Pin 1), Gegenstecker JST SHR-07V-S(-B) + 7 SSH-003T-P0.2-Crimpkontakte je Seite (oder fertig konfektioniertes JST-SH-7-Kabel „gleiche Richtung“/„same side“ – bei Fertigkabeln auf 1:1 achten, manche sind gedreht!).

Aderwahl (ANNAHME): Litze AWG 30, Länge nach Bügel (≈ 40 cm), Ader 1/2 (Kopfhörer L) miteinander verdrillt, Ader 3/4 (Laden) miteinander verdrillt; Ader 7 (VBUS_R) neben Ader 6 oder 4 führen.

| Pin | Netz auf L | angeschlossen auf L | Netz auf R | angeschlossen auf R | Bedeutung | Prüfung |
|---|---|---|---|---|---|---|
| 1 | HP_L | J5.1 | HP_L | U2.14 | Verstärker-Ausgang links (R: U2 HPLEFT) -> Treiber L (L: J5 Pin 1) | OK |
| 2 | HP_GND | J5.2 | HP_GND | J4.2, NT1.1 | Treibermasse links -> Sternpunkt NT1 am Verstärker (R); auf L NICHT mit GND verbunden | OK |
| 3 | VBAT_LADE | C2.1, TP15.1, U5.8 | VBAT | C3.1, C4.2, C5.1, D2.1, Q4.2, R9.1, TP3.1, U4.1, U4.3, U6.1 | Ladestrom: Lader-OUT (L: U5 Pin 8) -> VBAT hinter dem Verpolschutz Q4 (R) | OK |
| 4 | GND | C1.2, C2.2, C26.2, C27.2, D1.2, J1.A1, J1.A12, J1.B1, J1.B12, J1.SH, R1.2, R2.2, R3.2, R32.2, R4.2, R44.2, R45.2, R49.2, R5.2, TP14.1, U5.4, U5.9, U8.1 | GND | C10.2, C11.2, C12.2, C18.2, C19.2, C20.2, C21.2, C22.2, C24.2, C25.2, C3.2, C5.2, C6.2, C7.2, C8.2, C9.2, D3.2, J2.2, J3.2, J8.2, J9.A1, J9.A12, J9.B1, J9.B12, J9.SH, NT1.2, Q1.2, Q2.2, Q3.2, R10.2, R14.2, R20.2, R26.2, R27.2, R28.2, R30.2, R35.2, R36.2, R38.2, R39.2, R40.2, R41.2, R42.2, R46.2, R7.2, SW1.2, SW2.2, SW3.2, TP2.1, U1.1, U1.22, U1.32, U1.50, U1.52, U2.10, U2.13, U2.19, U2.21, U2.3, U2.9, U3.7, U4.2, U6.2 | Masse (Rückleiter Ladestrom, Bezug für NTC und STAT) | OK |
| 5 | LADER_TS | LB7.1, U5.3 | LADER_TS | J3.1 | NTC an den Zellen (R: J3) -> Lader TS (L: U5 Pin 3) | OK |
| 6 | LADER_STAT | TP16.1, U5.5 | LADER_STAT | R6.2, U3.20 | Lader STAT, Open Drain (L) -> MCU PD3 mit 10-kΩ-Pull-up an 3V0 (R) | OK |
| 7 | VBUS_R | C26.1, R43.1, U8.3, U8.5 | VBUS_R | C28.1, D3.1, J9.A4, J9.A9, J9.B4, J9.B9, LB1.1, R42.1, R48.1 | USB-5-V der rechten Buchse J9 (R) -> Lader-Eingang über den Umschalter U8 (TPS2116, L; Vorrang VBUS_R); Laden über beide Buchsen | OK |

Hinweise:
- Ader 2 HP_GND ist die Masse-Rückleitung des linken Treibers. Sie ist auf L **nicht** mit GND verbunden und trifft erst auf R am Sternpunkt NT1 (Verstärker-Massepin) auf GND – sonst Brummschleife über Ader 4.
- Ader 3 trägt den Ladestrom (max. 80 mA) vom Lader-Ausgang (L) zu VBAT hinter dem Verpolschutz Q4 (R). Bei verpolt gestecktem Akku sperrt Q4; der Lader sieht dann keine Zellen (TS/VSET-Logik) – nichts geht kaputt.
- Ader 7 führt das USB-5-V der rechten Buchse J9 (R) zum Lader auf L (Umschalter U8 TPS2116 auf L, VIN1 mit Vorrang, Schwelle ≈ 4 V über R43/R44; Rückstromsperre im Chip): max. ca. 80 mA Ladestrom; die linke Buchse (VIN2) wird nur benutzt, wenn VBUS_R fehlt oder unter ≈ 4 V liegt; keine Buchse speist die andere zurück.
- Ader 5 (NTC) und 6 (STAT) beziehen sich auf Ader 4 (GND). STAT ist Open Drain, der Pull-up R6 (10 kΩ an 3V0) sitzt auf R; ohne USB (Lader stromlos) bleibt STAT hochohmig = HIGH.

Ergebnis: OK – beide Seiten stimmen Pin für Pin mit der Tabelle KABEL überein
