"""C9 lineup-SDT deltas with a paper-level (DOI) cluster bootstrap, 5000 resamples.
The true idea of each paper is judged alone once and reused in its 3 one-right pools,
so resampling pools understates uncertainty."""
import json, collections
import numpy as np
import common as C
import lineup_sdt as L
rng = np.random.default_rng(L.SEED + 9)
cells = C.c9_cells()
out = {}
for name, items in cells.items():
    ev = list(items.values())
    groups = collections.defaultdict(list)
    for e in ev:
        groups[e["paper"]].append(e)
    keys = sorted(groups)
    res = {"A_dmu": [], "A_dtau": [], "B_dmu": [], "B_dtau": []}
    for _ in range(5000):
        pick = rng.integers(0, len(keys), len(keys))
        sample = [e for i in pick for e in groups[keys[i]]]
        f = L.fit_cell(L.suff(sample))
        res["A_dmu"].append(f["A"]["d_mu"]); res["A_dtau"].append(f["A"]["d_tau"])
        res["B_dmu"].append(f["B"]["d_mu"]); res["B_dtau"].append(f["B"]["d_tau"])
    out[name] = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in res.items()}
    out[name]["n_papers"] = len(keys)
    print(name, out[name], flush=True)
json.dump(out, open("c9_cluster_boot.json", "w"), indent=1)
