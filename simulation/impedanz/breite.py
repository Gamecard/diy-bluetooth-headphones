# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""Welche Breite/Abstand ergibt 90 Ohm differentiell auf dem 1,6-mm-2-Lagen-Aufbau (h 1,51)? Nur Platte darunter, ohne koplanare Masse -> breite.log"""
from feld import Z
for w,s in ((0.3,0.2),(0.5,0.2),(0.8,0.2),(1.2,0.2)):
    z,e=Z(w,s); print("Paar w=%.2f s=%.2f: %.1f Ohm (eeff %.2f)"%(w,s,z,e),flush=True)
