#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# =============================================================================
#  Kopfhörer-Platinen L + R – kompletter Neubau (Layout-Entwurf 7: Ringplatinen, 2 Lagen, USB-C rechts, Hotplug-Dämpfung, breiter Ladeweg, 05.12.2026)
#  Je Platine (L = linke Muschel/Ladeteil, R = rechte Muschel/Hauptteil):
#    Schaltplan -> ERC -> Netzliste -> Netzlisten-Wächter -> PDF/Stückliste
#  dann Kabel-Wächter (J6 auf L <-> J7 auf R, Pin für Pin, 7 Adern), dann je Platine:
#    Platine (Platzierung, einseitig bestückt, Sperrflächen, HF-Leitung auf R) -> Freerouting -> GND-Flächen + Stitching
#    -> DRC (inkl. Schaltplan-Parität) -> Einbau-, Siebdruck-, Randabstands-Prüfung -> Bilder + STEP
#    -> je Platine eigene Fertigungsdaten (getrennte JLC-Bestellungen, kein Nutzen): Gerber/Bohrdaten-ZIP, JLC-BOM/CPL,
#       Pin-1-Liste;  zuletzt Mechanik-Schnittstelle (mechanik_schnittstelle.json) für das CAD
#
#  Aufruf:   ./bauen.sh
#  Optional: KH_PLATINEN="L"|"R"|"L R"  (welche Platine(n) gebaut werden; Vorgabe "L R". Bei nur einer Platine bleiben Schaltplan,
#                                   Layout und Fertigungsdaten der anderen unberührt; deren Netzliste wird nur gelesen, damit
#                                   Kabel-Wächter und Mechanik-Schnittstelle weiter beide Platinen abdecken)
#            KH_LAGEN=2|4           (Kupferlagen beider Platinen; Vorgabe 2 – Entwurf 6)
#            FREEROUTING_JAR=/pfad/freerouting-2.5.0.jar
#            KH_VARIANTEN_L=2 KH_VARIANTEN_R=4   (Freerouting-Netzreihenfolgen je Platine)
#            KH_SEED_START_L/R=…    (erste Netzreihenfolge)
#            KH_PARALLEL=2          (gleichzeitige Freerouting-Läufe, höchstens 2 – je -Xmx1500m, Start nur bei > 6 GB RAM)
#            KH_ZWISCHEN_BEHALTEN=1 (Zwischenstände in zwischen/ nicht löschen)
#  Benötigt: KiCad 10 (kicad-cli + Python-Modul pcbnew), Java >= 21, python3, freecadcmd (nur einmalig für die 3D-Bauteilmodelle (generator/bauteilmodelle.py))
# =============================================================================
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$(readlink -f "$0")")"
G=generator/kopfhoerer_pcb.py
L=generator/kopfhoerer_layout.py
DIR="$PWD"
Z="$DIR/zwischen"
A="$DIR/ausgabe"
W="$DIR/werkzeuge"   # randabstand_pruefen.py, pin1_liste.py
NZ="$DIR/nutzen/kopfhoerer_nutzen.kicad_pcb"
export KH_LAGEN="${KH_LAGEN:-2}"
PLATINEN="${KH_PLATINEN:-L R}"
for P in $PLATINEN; do [[ "$P" == "L" || "$P" == "R" ]] || { echo "KH_PLATINEN: nur L und/oder R (Vorgabe \"L R\")"; exit 1; }; done
rm -rf "$Z"
mkdir -p "$Z" "$A"

# isolierte KiCad-Umgebung (keine Änderungen an der KiCad-Konfiguration des Benutzers)
UMG="${KH_BAU_TMP:-$Z/umgebung}"
mkdir -p "$UMG"/{kicad-config,kicad-cache,xdg-cache,home,xdg-config,xdg-state}
export KICAD_CONFIG_HOME="$UMG/kicad-config" KICAD_CACHE_HOME="$UMG/kicad-cache" XDG_CACHE_HOME="$UMG/xdg-cache"
export KICAD10_SYMBOL_DIR="${KICAD10_SYMBOL_DIR:-/usr/share/kicad/symbols}"
export KICAD10_FOOTPRINT_DIR="${KICAD10_FOOTPRINT_DIR:-/usr/share/kicad/footprints}"
export KICAD10_3DMODEL_DIR="${KICAD10_3DMODEL_DIR:-/usr/share/kicad/3dmodels}"

JAR="${FREEROUTING_JAR:-$DIR/werkzeuge/freerouting-2.5.0.jar}"
[[ -f "$JAR" ]] || { echo "Freerouting-JAR fehlt: $JAR (FREEROUTING_JAR setzen)"; exit 1; }

schritt() { echo; echo "== $*"; }
leise() { local rc; set +e; "$@" 2>&1 | grep -v -E "Debug: Adding duplicate image handler"; rc=${PIPESTATUS[0]}; set -e; return "$rc"; }

# -----------------------------------------------------------------------------
for P in $PLATINEN; do
  export KH_PLATINE=$P
  schritt "Platine $P – 1 Schaltplan, Bibliotheken, Symbole, Footprints"
  python3 $G schaltplan
  schritt "Platine $P – 2 ERC"
  kicad-cli sch erc --format json --severity-all -o "$Z/erc_$P.json" "$DIR/kopfhoerer_$P.kicad_sch" >/dev/null
  kicad-cli sch erc --format report --severity-all -o "$A/erc-bericht_$P.txt" "$DIR/kopfhoerer_$P.kicad_sch" >/dev/null
  python3 $G bericht-erc "$Z/erc_$P.json"
  schritt "Platine $P – 3 Netzliste + Netzlisten-Wächter"
  kicad-cli sch export netlist -o "$Z/netzliste_$P.net" "$DIR/kopfhoerer_$P.kicad_sch" >/dev/null
  cp "$Z/netzliste_$P.net" "$A/kopfhoerer_$P.net"
  python3 $G pruefe-netzliste "$Z/netzliste_$P.net"
  schritt "Platine $P – 4 Schaltplan-PDF und Stückliste"
  kicad-cli sch export pdf -o "$A/kopfhoerer_${P}_schaltplan.pdf" "$DIR/kopfhoerer_$P.kicad_sch" >/dev/null
  kicad-cli sch export bom -o "$A/stueckliste_$P.csv" \
    --fields 'Reference,Value,Footprint,LCSC,JLC,MPN,Manufacturer,LCSC_ERSATZ,Bemerkung,${QUANTITY}' \
    --labels 'Referenzen,Wert,Footprint,LCSC,JLC,MPN,Hersteller,LCSC_ERSATZ,Bemerkung,Anzahl' \
    --group-by 'Value,Footprint,LCSC,JLC' "$DIR/kopfhoerer_$P.kicad_sch" >/dev/null
done

# nicht gebaute Platine: vorhandene Schaltplan-Datei nur lesen (Netzliste für den Kabel-Wächter), nichts überschreiben
for P in L R; do
  [[ " $PLATINEN " == *" $P "* ]] && continue
  [[ -f "$DIR/kopfhoerer_$P.kicad_sch" ]] || { echo "Platine $P nicht gebaut und kein vorhandener Schaltplan"; exit 1; }
  schritt "Platine $P (nicht neu gebaut) – Netzliste aus vorhandenem Schaltplan (nur lesen)"
  kicad-cli sch export netlist -o "$Z/netzliste_$P.net" "$DIR/kopfhoerer_$P.kicad_sch" >/dev/null
done

schritt "Kabel-Wächter: J6 (L) <-> J7 (R), Pin für Pin"
python3 $G pruefe-kabel "$Z/netzliste_L.net" "$Z/netzliste_R.net" "$A/kabel_belegung.md"

# -----------------------------------------------------------------------------
for P in $PLATINEN; do
  export KH_PLATINE=$P
  PCB="$DIR/kopfhoerer_$P.kicad_pcb"
  VAR_NAME="KH_VARIANTEN_$P"; SEED_NAME="KH_SEED_START_$P"
  [[ "$P" == "L" ]] && VAR_DEF=2 || VAR_DEF=8      # R (2 Lagen, GND nur Flächen): je Reihenfolge andere GND-Inseln -> 8 Versuche
  [[ "$P" == "L" ]] && SEED_DEF=0 || SEED_DEF=8   # R: Reihenfolgen 8–15 (0–7 ergaben Entwurf 6 nur DRC > 0; Entwurf 7: Reihenfolge 12 = DRC 0)
  export KH_SEED_START="${!SEED_NAME:-$SEED_DEF}"
  schritt "Platine $P – 5 Umriss, Platzierung (einseitig), Sperrflächen, Bohrungen, Siebdruck, DSN ($KH_LAGEN Lagen)"
  leise python3 $L platine "$Z/netzliste_$P.net"
  cp "$Z/kopfhoerer_$P.dsn" "$Z/$P.dsn"
  schritt "Platine $P – 6 Freerouting (${!VAR_NAME:-$VAR_DEF} Netzreihenfolge(n) ab Nr. $KH_SEED_START)"
  python3 $L freerouting "$JAR" "$Z/$P.dsn" "$Z/$P.ses" "$UMG" "${!VAR_NAME:-$VAR_DEF}"
  mv "$Z/kandidaten.txt" "$Z/kandidaten_$P.txt"
  for f in "$Z"/variante*.ses; do [[ "$f" =~ _[LR]\.ses$ ]] && continue; mv "$f" "${f%.ses}_$P.ses"; done
  schritt "Platine $P – 7 Routing einlesen, GND-Flächen, Stitching (beste Variante mit DRC 0)"
  cp "$PCB" "$Z/platziert_$P.kicad_pcb"
  BEST_N=999999; BEST_SEED=""
  for SEED in $(head -n "${KH_KANDIDATEN:-8}" "$Z/kandidaten_$P.txt"); do
    cp "$Z/platziert_$P.kicad_pcb" "$PCB"
    echo "-- Variante $SEED"
    leise python3 $L fertigstellen "$Z/variante${SEED}_$P.ses"
    kicad-cli pcb drc --schematic-parity --refill-zones --format json --severity-all -o "$Z/drc_$P.json" "$PCB" >/dev/null 2>&1
    N=$(python3 $L drc-fehler "$Z/drc_$P.json" 2>/dev/null | tail -1)
    echo "   DRC-Fehler + ungeroutete Verbindungen: $N"
    if (( N < BEST_N )); then BEST_N=$N; BEST_SEED=$SEED; fi
    [[ "$N" == "0" ]] && break
  done
  if [[ "$BEST_N" != "0" && -n "$BEST_SEED" && "$SEED" != "$BEST_SEED" ]]; then
    cp "$Z/platziert_$P.kicad_pcb" "$PCB"
    leise python3 $L fertigstellen "$Z/variante${BEST_SEED}_$P.ses"
  fi
  schritt "Platine $P – 8 DRC (inkl. Schaltplan-Parität)"
  kicad-cli pcb drc --schematic-parity --refill-zones --save-board --format json --severity-all -o "$Z/drc_$P.json" "$PCB" >/dev/null 2>&1
  kicad-cli pcb drc --schematic-parity --format report --severity-all -o "$A/drc-bericht_$P.txt" "$PCB" >/dev/null 2>&1
  python3 $L bericht-drc "$Z/drc_$P.json" "$A/drc-zusammenfassung_$P.txt"
  [[ "$(python3 $L drc-fehler "$Z/drc_$P.json" | tail -1)" == "0" ]] || { echo "DRC Platine $P NICHT sauber – Abbruch"; exit 1; }
  schritt "Platine $P – 9 Einbau-/Umriss-Prüfung, Siebdruck-Wächter, Randabstand (Leitfaden §2.2)"
  leise python3 $L pruefe-einbau "$A/einbau-pruefung_$P.txt"
  leise python3 $L pruefe-siebdruck "$A/siebdruck-pruefung_$P.txt"
  /usr/bin/python3 "$W/randabstand_pruefen.py" "$PCB" > "$A/randabstand_$P.txt" 2>&1 || true
  grep -E "^Platine|^JLC|Bauteil|WICHTIG" "$A/randabstand_$P.txt" || true
  schritt "Platine $P – 10 3D-Bilder, STEP"
  kicad-cli pcb render --side top --quality high --width 2000 --height 1100 --background opaque \
    -o "$A/render_${P}_oben.png" "$PCB" >/dev/null 2>&1
  kicad-cli pcb render --side bottom --quality high --width 2000 --height 1100 --background opaque \
    -o "$A/render_${P}_unten.png" "$PCB" >/dev/null 2>&1
  kicad-cli pcb render --side top --quality high --width 2000 --height 1300 --background opaque \
    --rotate '-45,0,25' --perspective -o "$A/render_${P}_schraeg.png" "$PCB" >/dev/null 2>&1 || true
  kicad-cli pcb export step --subst-models --force -o "$A/kopfhoerer_platine_$P.step" "$PCB" >/dev/null 2>&1
  ls -la "$A/kopfhoerer_platine_$P.step" | awk '{print "STEP:", $NF, $5, "Bytes"}'
  LAG="F.Cu,B.Cu"; [[ "$KH_LAGEN" == "4" ]] && LAG="F.Cu,In1.Cu,In2.Cu,B.Cu"
  kicad-cli pcb export pdf -o "$A/platine_${P}_lagen.pdf" --mode-multipage \
    --layers "$LAG,F.Silkscreen,B.Silkscreen,F.Fab,B.Fab" --common-layers Edge.Cuts \
    --include-border-title "$PCB" >/dev/null 2>&1 || true
done

# -----------------------------------------------------------------------------
#  Fertigungsdaten je Platine (Entwurf 6: L und R ≥ 70 × 70 mm -> getrennte Bestellungen, keine Ränder, kein Nutzen)
CU="F.Cu,B.Cu"; [[ "$KH_LAGEN" == "4" ]] && CU="F.Cu,In1.Cu,In2.Cu,B.Cu"
for P in $PLATINEN; do
  export KH_PLATINE=$P
  PCB="$DIR/kopfhoerer_$P.kicad_pcb"
  schritt "Platine $P – 11 Fertigungsdaten JLCPCB ($KH_LAGEN Lagen): Gerber + Bohrdaten als ZIP"
  G_DIR="$A/gerber_$P"
  rm -rf "$G_DIR" && mkdir -p "$G_DIR"
  kicad-cli pcb export gerbers -o "$G_DIR/" \
    --layers "$CU,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
    --no-x2 --no-netlist --subtract-soldermask --check-zones "$PCB" >/dev/null 2>&1
  kicad-cli pcb export drill -o "$G_DIR/" --format excellon --drill-origin absolute \
    --excellon-units mm --excellon-zeros-format decimal --excellon-oval-format alternate \
    --excellon-separate-th "$PCB" >/dev/null 2>&1
  rm -f "$A/kopfhoerer_${P}_gerber_jlcpcb.zip"
  python3 - "$G_DIR" "$A/kopfhoerer_${P}_gerber_jlcpcb.zip" <<'PY2'
import sys, zipfile, pathlib
src, dst = pathlib.Path(sys.argv[1]), sys.argv[2]
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(src.iterdir()):
        z.write(f, f.name)
print("Gerber-ZIP:", pathlib.Path(dst).name, "(", len(list(src.iterdir())), "Dateien )")
PY2
  schritt "Platine $P – 12 JLC-Bestückung: BOM, CPL, Pin-1-Liste"
  kicad-cli pcb export pos -o "$Z/positionen_$P.csv" --format csv --units mm --side both "$PCB" >/dev/null 2>&1
  python3 $L jlc-dateien "$Z/positionen_$P.csv" "$A"
  /usr/bin/python3 "$W/pin1_liste.py" "$PCB" 0 > "$A/pin1_liste_$P.txt"
  echo "Pin-1-Liste $P: $(($(wc -l < "$A/pin1_liste_$P.txt") - 1)) Zeilen (Koordinaten = JLC-Viewer, Platinen-Ecke links unten)"
done

schritt "13 Mechanik-Schnittstelle für das CAD (beide Muscheln, CAD-Weltkoordinaten)"
python3 $L mechanik "$A/mechanik_schnittstelle.json"

# Zwischenstände enthalten absolute Pfade dieses Rechners -> standardmäßig löschen
if [[ "${KH_ZWISCHEN_BEHALTEN:-0}" != "1" ]]; then
  rm -rf "$Z" "$DIR"/*-backups
fi

echo
echo "== FERTIG. Ausgaben in ausgabe/:"
ls -1 "$A"
