# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""2D-Feldloeser (Finite Differenzen, matrixfreies CG) fuer Mikrostreifen/Koplanar-mit-Masse, Einzelleiter oder Paar.
Erweitert um:
 - cg   : koplanare GND-Flaechen auf derselben Lage im Randabstand cg (mm) links/rechts (None = keine)
 - ext  : Abstand der unteren Bezugsflaeche unter der Platinen-Unterseite (0 = Platte direkt unter dem Dielektrikum,
          >0 = Luecke in der Bezugsflaeche, Platte erst ext mm weiter unten; grobe Obergrenze, siehe ERGEBNISSE.md)
 - x-Rand offen (Neumann), oben/unten 0 V."""
import numpy as np
C0 = 299792458.0
def loese(w, s, h=1.51, t=0.035, er=4.5, mask=0.02, erm=3.8, d=0.01, einzel=False, luft=False, cg=None, ext=0.0, rand=6.0, top=4.0):
    B = 2*w + s + 2*rand*h/1.5 + 2.0
    H = ext + h + t + top
    nx, ny = int(B/d), int(H/d)
    x = (np.arange(nx)+0.5)*d - B/2; y = (np.arange(ny)+0.5)*d - ext   # y=0: Unterseite Dielektrikum
    X, Y = np.meshgrid(x, y, indexing="xy")
    eps = np.ones((ny, nx))
    if not luft: eps[(Y > 0) & (Y < h)] = er
    xl = -s/2-w
    xr = (-s/2) if einzel else (s/2+w)
    l1 = (X > xl) & (X < -s/2) & (Y > h) & (Y < h+t)
    l2 = (X > s/2) & (X < s/2+w) & (Y > h) & (Y < h+t)
    if not luft and mask > 0:
        mk = ((Y > h) & (Y < h+mask)) | ((X > xl-mask)&(X < xr+mask)&(Y>h)&(Y<h+t+mask))
        eps[mk & (eps == 1)] = erm   # Lack nur dort, wo sonst Luft waere
    fix = np.zeros((ny, nx), bool); V = np.zeros((ny, nx))
    fix |= l1; V[l1] = 1.0
    if not einzel: fix |= l2; V[l2] = -1.0
    if cg is not None:
        gm = ((X < xl-cg) | (X > xr+cg)) & (Y > h) & (Y < h+t)
        fix |= gm; V[gm] = 0.0
    ex = 2*eps[:, :-1]*eps[:, 1:]/(eps[:, :-1]+eps[:, 1:])
    ey = 2*eps[:-1, :]*eps[1:, :]/(eps[:-1, :]+eps[1:, :])
    eyb = eps[0, :]*2
    def A(p):
        r = np.zeros_like(p)
        fx = ex*(p[:, 1:]-p[:, :-1]); r[:, :-1] -= fx; r[:, 1:] += fx
        fy = ey*(p[1:, :]-p[:-1, :]); r[:-1, :] -= fy; r[1:, :] += fy
        r[0, :] += eyb*p[0, :]
        r[-1, :] += 2*eps[-1, :]*p[-1, :]
        return r
    b = -A(V); b[fix] = 0
    p = np.zeros_like(V); r = b.copy(); z = r.copy(); rr = (r*r).sum(); bb = (b*b).sum()
    for it in range(40000):
        Az = A(z); Az[fix] = 0
        a = rr/(z*Az).sum(); p += a*z; r -= a*Az
        rn = (r*r).sum()
        if rn < 1e-13*bb: break
        z = r + rn/rr*z; rr = rn
    phi = p + V
    W = 0.5*(ex*(phi[:, 1:]-phi[:, :-1])**2).sum() + 0.5*(ey*(phi[1:, :]-phi[:-1, :])**2).sum() \
        + 0.5*(eyb*phi[0, :]**2).sum() + 0.5*(2*eps[-1, :]*phi[-1, :]**2).sum()
    Wj = W*8.8541878128e-12
    return (2*Wj) if einzel else Wj
def Z(w, s=None, **k):
    """s=None: Einzelleiter -> (Z0, eps_eff). Paar: (Zdiff=2*Zodd, eps_eff_odd)."""
    if s is None:
        C = loese(w, 1.0, einzel=True, **k); Ca = loese(w, 1.0, einzel=True, luft=True, **k)
        return 1/(C0*np.sqrt(C*Ca)), C/Ca
    C = loese(w, s, **k); Ca = loese(w, s, luft=True, **k)
    return 2/(C0*np.sqrt(C*Ca)), C/Ca
def hammerstad(w, h, t, er):
    """Reiner Mikrostreifen ohne Lack (Hammerstad/Jensen), zur Plausibilitaet."""
    import math
    u=w/h; ee=(er+1)/2+(er-1)/2/math.sqrt(1+12/u)
    z=60/math.sqrt(ee)*math.log(8/u+u/4) if u<=1 else 120*math.pi/math.sqrt(ee)/(u+1.393+0.667*math.log(u+1.444))
    return z, ee
if __name__ == "__main__":
    import time; t0=time.time()
    z,e=Z(0.15, None, mask=0); print("Einzel 0,15 mm, h 1,51, ohne Lack, t~0: Loeser %.1f Ohm (eeff %.2f) | Hammerstad %.1f (eeff %.2f) | %.0f s"%(z,e,*hammerstad(0.15,1.51,0.035,4.5),time.time()-t0))
