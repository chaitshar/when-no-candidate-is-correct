"""With skill (mu) held fixed, how does the naive Eq. (2) d' move as the PICK bar (tau) drops?"""
import json
import numpy as np
from scipy import stats
import lineup_sdt as L
rows = []
for K in (3, 4):
    for mu in (0.0, 0.5, 1.0, 2.0):
        for tau in (1.5, 1.0, 0.5, 0.0, -0.5):
            F = L.p_pick_ta(tau, K); H = L.p_right(mu, tau, K)
            rows.append({"K": K, "mu": mu, "tau": tau, "F": round(F, 3), "H": round(H, 3),
                         "naive_dprime": round(float(stats.norm.ppf(H) - stats.norm.ppf(F)), 3)})
json.dump(rows, open("criterion_sweep.json", "w"), indent=1)
for r in rows:
    if r["K"] == 3 and r["mu"] in (0.0, 1.0):
        print(r)
