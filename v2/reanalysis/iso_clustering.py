"""Are ISO acceptances of the wrong candidates in one TA pool independent? (v2.5 review 3.3)
Statistic: number of co-accepted pairs within pools, sum_i k_i (k_i - 1) / 2, against its
distribution when acceptances are independent Bernoulli(f) with f the cell's per-candidate rate
(parametric bootstrap, 20000 draws, one-sided for clustering). Added 4 Dec 2026."""
import json
import numpy as np
import common as C

cells = C.all_cells()
# cross-family over all problems (every stratum)
import analysis_a as A
out = {}
rng = np.random.default_rng(20261204)


def test(ks, K):
    ks = np.array(ks)
    n = len(ks)
    f = ks.sum() / (K * n)
    obs = float((ks * (ks - 1) / 2).sum())
    sim = rng.binomial(K, f, size=(20000, n))
    simv = (sim * (sim - 1) / 2).sum(axis=1)
    anyo = float((ks > 0).mean())
    return {"n": n, "f": float(f), "pairs_obs": obs, "pairs_exp": float(simv.mean()),
            "p_cluster": float((simv >= obs).mean()), "any_obs": anyo, "any_pred": float(1 - (1 - f) ** K)}


for name, ev in cells.items():
    if name.startswith("C9"):
        continue
    ks = [sum(e["iso_ta"]) for e in ev.values()]
    out[name] = test(ks, list(ev.values())[0]["K"])
# cross-family math, all 100 problems
bank = A.load_json(C.V2 / "banks" / "locked_v2" / "c6_crossvendor_math.json")
pools = bank["pools"]
for model, nm in (("gptoss", "gpt-oss"), ("gemini", "gemini-flash")):
    md = A._load_math_model_data(C.V2, pools, model)
    ks = []
    for p in pools:
        if p["kind"] != "TA":
            continue
        v = [md["iso_map"][c["cid"]] for c in p["cands"]]
        if any(x is None for x in v):
            continue
        ks.append(sum(bool(x) for x in v))
    out[f"C6 {nm} All"] = test(ks, 3)
for k, v in out.items():
    print(f"{k:24s} n={v['n']:3d} any obs {v['any_obs']:.3f} pred {v['any_pred']:.3f}  pairs {v['pairs_obs']:.0f} vs {v['pairs_exp']:.1f}  p={v['p_cluster']:.4f}")
json.dump(out, open("iso_clustering.json", "w"), indent=1)
