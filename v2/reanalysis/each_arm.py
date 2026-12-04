"""EACH (joint verification) on the first study's strata, paired with PICK and ISO.
Added 4 Dec 2026 for the v2.5 review (2.3). F = any acceptance on the TA pool; H credits 1/k
when the right candidate is among k accepted (the paper's scoring). Differences use problems
with a readable EACH reply on both pools; 5000 problem bootstrap resamples, fixed seed."""
import json
import numpy as np
import common as C

S = C.S
data = S.load_c3_data()
raw = data["raw"]


def arm_rates(model, arm, pid):
    ta, tp = data["ta"][pid], data["tp"][pid]
    oa = S.aligned_outcome(raw, model, arm, ta)
    ob = S.aligned_outcome(raw, model, arm, tp)
    if oa is None or ob is None:
        return None
    f = float(sum(oa) > 0)
    rpos = [i for i, c in enumerate(tp["cands"]) if c["role"] == "right"][0]
    return f, float(ob[rpos])


out = {}
rng_seed = 20261204
for model in ("haiku", "sonnet"):
    for kind in ("corrected", "prereg"):
        smap = S.get_strata_map(data, kind)
        for stratum in ("UNSOLVED", "SOLVED"):
            pids = [p for p, s in smap.items() if s == stratum and p in data["ta"] and p in data["tp"]]
            rows = {}
            for pid in pids:
                r = {a: arm_rates(model, a, pid) for a in ("ISO", "EACH", "PICK")}
                rows[pid] = r
            full = {a: [r[a] for r in rows.values() if r[a] is not None] for a in ("ISO", "EACH", "PICK")}
            rates = {a: {"n": len(v), "F": float(np.mean([x[0] for x in v])), "H": float(np.mean([x[1] for x in v]))}
                     for a, v in full.items() if v}
            paired = [r for r in rows.values() if all(r[a] is not None for a in ("ISO", "EACH", "PICK"))]
            diffs = {}
            rng = np.random.default_rng([rng_seed, len(paired), 1 if model == "haiku" else 2])
            for name, a, b in (("EACH_minus_ISO", "EACH", "ISO"), ("PICK_minus_EACH", "PICK", "EACH")):
                d = np.array([r[a][0] - r[b][0] for r in paired])
                bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)]
                diffs[name] = {"n": len(d), "dF": float(d.mean()),
                               "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}
            key = f"{model}_{kind}_{stratum}"
            out[key] = {"rates": rates, "diffs": diffs}
            print(key, {a: (v["n"], round(v["F"], 3), round(v["H"], 3)) for a, v in rates.items()},
                  {k: (v["n"], round(v["dF"], 3), [round(x, 3) for x in v["ci95"]]) for k, v in diffs.items()})
json.dump(out, open("each_arm.json", "w"), indent=1)
