"""Easy-stratum F without the four pools an outside reviewer judged to hold a correct candidate
(v2.5 review 2.4). Added 4 Dec 2026."""
import json
import numpy as np
import common as C

FLAG = {"arxivmath-0126_7", "arxivmath-0626_42", "arxivmath-1225_11", "smt_2025_50"}
cells = C.c3_cells()
out = {}
for name in ("C3 Haiku Easy (corr)", "C3 Sonnet Easy (corr)", "C3 Haiku Hard (corr)"):
    ev = cells[name]
    hit = sorted(FLAG & set(ev))
    keep = [e for p, e in ev.items() if p not in FLAG]
    fp = np.array([float(e["pick_ta"] > 0) for e in keep])
    fi = np.array([float(any(e["iso_ta"])) for e in keep])
    d = fp - fi
    rng = np.random.default_rng(20261204)
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)]
    full_p = np.mean([e["pick_ta"] > 0 for e in ev.values()])
    full_i = np.mean([any(e["iso_ta"]) for e in ev.values()])
    out[name] = {"flagged_in_cell": hit, "n": len(keep), "F_iso": float(fi.mean()), "F_pick": float(fp.mean()),
                 "dF": float(d.mean()), "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                 "full": {"n": len(ev), "F_iso": float(full_i), "F_pick": float(full_p)}}
    print(name, out[name])
json.dump(out, open("label_sensitivity.json", "w"), indent=1)
