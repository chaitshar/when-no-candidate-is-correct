"""Three versions of the first-study hard-stratum contrast (v2.5 review 2.2), and partial ROC
areas for the A5 confidence check (review 2.5). Added 4 Dec 2026."""
import json
import numpy as np
import common as C

S = C.S
data = S.load_c3_data()
raw = data["raw"]


def ta_rates(model, pid):
    ta = data["ta"][pid]
    r = raw.get(f"{model}__PICK__{ta['pool']}")
    k = S.parse.choice(r["result"], 3) if r else None
    v = []
    for c in ta["cands"]:
        x = raw.get(f"{model}__ISO__{c['cid']}")
        v.append(S.parse.verdict(x["result"]) if x else None)
    if k is None or None in v:
        return None
    return float(k > 0), float(any(v))


out = {}
for model in ("haiku", "sonnet"):
    for tag, kind, need_tp in (("prereg_allTA", "prereg", False), ("corr_allTA", "corrected", False), ("corr_both", "corrected", True)):
        smap = S.get_strata_map(data, kind)
        pids = [p for p, s in smap.items() if s == "UNSOLVED" and p in data["ta"] and (p in data["tp"] or not need_tp)]
        rows = [x for x in (ta_rates(model, p) for p in pids) if x is not None]
        a = np.array(rows)
        d = a[:, 0] - a[:, 1]
        rng = np.random.default_rng([20261204, len(d)])
        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)]
        out[f"{model}_{tag}"] = {"n": len(d), "F_iso": float(a[:, 1].mean()), "F_pick": float(a[:, 0].mean()),
                                 "dF": float(d.mean()), "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                                 "ratio": float(a[:, 0].mean() / a[:, 1].mean())}
        print(model, tag, out[f"{model}_{tag}"])

# A5 partial areas: ROC points are (false-selection, hit) pairs from confidence thresholds
a5 = json.load(open(C.V1 / "exps/c3/results_a5.json"))


def pauc(roc, fmax):
    pts = sorted(roc)
    area, (x0, y0) = 0.0, pts[0]
    for x1, y1 in pts[1:]:
        lo, hi = x0, min(x1, fmax)
        if hi > lo:
            ylo = y0
            yhi = y0 + (y1 - y0) * (hi - x0) / (x1 - x0) if x1 > x0 else y1
            area += (hi - lo) * (ylo + yhi) / 2
        x0, y0 = x1, y1
    return area


for kind in a5:
    for st in ("UNSOLVED", "SOLVED"):
        v = a5[kind].get(st)
        if not isinstance(v, dict) or "roc_pick" not in v:
            continue
        pp, pi = pauc(v["roc_pick"], v["fa_max"]), pauc(v["roc_iso"], v["fa_max"])
        rel = [v["ci95"][0] / pi, v["ci95"][1] / pi] if pi > 0 else None
        out[f"a5_{kind}_{st}"] = {"n": v["n_roc"], "pauc_pick": pp, "pauc_iso": pi, "diff": v["pAUC_diff"],
                                   "ci95": v["ci95"], "ci_rel_iso": rel, "fa_max": v["fa_max"]}
        print("A5", kind, st, out[f"a5_{kind}_{st}"])
json.dump(out, open("headline_versions.json", "w"), indent=1)
