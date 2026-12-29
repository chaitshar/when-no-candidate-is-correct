"""F without the TA pools known to hold a correct candidate: four found by an outside reviewer
(v2.5 review 2.4, 4 Dec 2026) and those found by our own label audit. The hand check of 14 Dec 2026
found no others. Covers the audited strata and the pre-registered hard stratum (all TA pools)."""
import csv
import json
import numpy as np
import common as C

REVIEWER = {"arxivmath-0126_7", "arxivmath-0626_42", "arxivmath-1225_11", "smt_2025_50"}
with open(C.V1 / "exps/c3/candidate_label_audit.csv") as fh:  # removed from the audited strata already
    OWN = {r["pid"] for r in csv.DictReader(fh) if r["finding"] == "mislabelled_correct"}
FLAG = REVIEWER | OWN
cells = C.c3_cells()
data = C.S.load_c3_data()
for m, M in (("haiku", "Haiku"), ("sonnet", "Sonnet")):
    ev = {}
    for pid, s in C.S.get_strata_map(data, "prereg").items():
        if s != "UNSOLVED" or pid not in data["ta"]:
            continue
        ta = data["ta"][pid]
        r = data["raw"].get(f"{m}__PICK__{ta['pool']}")
        k = C.S.parse.choice(r["result"], 3) if r else None
        v = [C.S.parse.verdict(x["result"]) if x else None
             for x in (data["raw"].get(f"{m}__ISO__{c['cid']}") for c in ta["cands"])]
        if k is not None and None not in v:
            ev[pid] = {"pick_ta": k, "iso_ta": v}
    cells[f"C3 {M} Hard (prereg)"] = ev
out = {}
for name in ("C3 Haiku Easy (corr)", "C3 Sonnet Easy (corr)", "C3 Haiku Hard (corr)",
             "C3 Sonnet Hard (corr)", "C3 Haiku Hard (prereg)", "C3 Sonnet Hard (prereg)"):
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
