# SPDX-License-Identifier: GPL-3.0-or-later
"""Setzt die echten Platinen-STEPs (pcb/ausgabe/kopfhoerer_platine_{L,R}.step) ins Gesamtmodell ein und prüft Kollisionen.
Lage aus LAYOUT-PLAN.md: R: KiCad x = 100 + Y, y = 69 − Z (STEP: ys = −y), Bestückung +X, Platine ab X = xe.
L: KiCad x = 100 − Y, Bestückung −X. Aufruf: python3 -I -u platinen_einsetzen.py <modell.sc> <ausgabe.sc> [xe]"""
import sys, os, json, base64
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "werkzeug"))
import mcpclient
quelle, ziel = sys.argv[1], sys.argv[2]
xe = float(sys.argv[3]) if len(sys.argv) > 3 else 102.6
PCB = os.path.join(HIER, "..", "pcb", "ausgabe", "kopfhoerer_platine_{}.step")
M = {"R": [0, 0, 1, xe,   1, 0, 0, -100,   0, 1, 0, 69],
     "L": [0, 0, -1, -xe, -1, 0, 0, 100,   0, 1, 0, 69]}
m = mcpclient.MCP()
print(m.call("open", {"path": quelle})[:120])
for s in ("R", "L"):
    r = m.call("execute", {"command": "file.insert_step", "params": {"path": PCB.format(s), "name": f"Platine_{s}", "matrix": M[s]}, "verbose": False})
    print(s, "eingefügt" if '"component"' in r else r[:300])
m.call("save", {"path": ziel})
meas = json.loads(m.call("measure", {}).split("\nNote:")[0])
namen = [b["name"] for b in meas["bodies"]]
gehaeuse = [n for n in namen if n.startswith(("Muschel_", "Schallwand_", "Kappe_", "Gabel_", "Taste_", "Pairtaste_", "AAA_", "Treiber_", "Akkuschacht"))]
for b in meas["bodies"]:
    if b["name"].endswith("_PCB"): print(b["name"], "bbox", b["bbox"])
pcb_teile = [n for n in namen if n not in gehaeuse and not any(k in n for k in ("Platzhalter", "Treiber", "Huelle", "Buegel", "Schiene", "Klemmplatte", "Federstahl", "Taste", "Pairtaste", "Kopfpolster"))]
r = json.loads(m.call("execute", {"command": "inspect.interference", "params": {"bodies": gehaeuse + pcb_teile, "budget_s": 300}, "verbose": False}).split("\nNote:")[0])
treffer = [i for i in r.get("interferences", []) if (i.get("a") in gehaeuse) != (i.get("b") in gehaeuse)]
print("Kollisionen Gehäuse↔Platine:", len(treffer))
for i in treffer[:30]:
    print(f"  {i.get('a')} × {i.get('b')}: {i.get('volume_mm3', i.get('volume', '?'))} mm³, Mitte {i.get('centre') or i.get('center')}")
print("ungeprüft:", len(r.get("unchecked", [])))
for u in r.get("unchecked", []):
    if (u["a"] in gehaeuse) != (u["b"] in gehaeuse): print("  ungeprüft", u["a"], u["b"], u["reason"][:80])
