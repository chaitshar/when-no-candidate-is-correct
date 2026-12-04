"""Smaller checks for the v2.5 review (3.7, 3.8, 3.5, 3.3). Added 4 Dec 2026."""
import json
import re
import numpy as np
from scipy import stats
import common as C
import lineup_sdt as L

A, S = C.A, C.S
out = {}
data = S.load_c3_data()
raw = data["raw"]
smap = S.get_strata_map(data, "corrected")
hard = [p for p, s in smap.items() if s == "UNSOLVED" and p in data["ta"]]

# (1) compute-matched: each new PICK call's TA false-selection rate and agreement with the first-study call
jobs = [json.loads(l) for l in open(C.V2 / "exps/c4_compute/jobs_haiku.jsonl")]
recs = {}
for j in jobs:
    if j["kind"] != "TA":
        continue
    f = C.V2 / "exps/c4_compute/raw_haiku" / f'{j["id"]}.json'
    if f.exists():
        r = json.load(open(f))
        recs[(j["pid"], j["rep"])] = S.parse.choice(r.get("text") or r.get("result"), 3)
pids = sorted({p for p, _ in recs})
first = {}
for p in pids:
    r = raw.get(f"haiku__PICK__{data['ta'][p]['pool']}")
    first[p] = S.parse.choice(r["result"], 3) if r else None
reps = {}
for rep in (0, 1, 2):
    ks = [(recs.get((p, rep)), first[p]) for p in pids if recs.get((p, rep)) is not None and first[p] is not None]
    reps[rep] = {"n": len(ks), "F": float(np.mean([a > 0 for a, _ in ks])), "agree_first": float(np.mean([a == b for a, b in ks]))}
out["c4_reps"] = reps
out["c4_first_F"] = float(np.mean([first[p] > 0 for p in pids if first[p] is not None]))

# (2) first-choice removal pools vs the rest: ISO any-accept on the three wrong candidates
def iso_any(model, pid):
    v = []
    for c in data["ta"][pid]["cands"]:
        x = raw.get(f"{model}__ISO__{c['cid']}")
        v.append(S.parse.verdict(x["result"]) if x else None)
    return None if None in v else any(v)
wells = {json.loads(l)["pid"] for l in open(C.V2 / "exps/c5_removal/jobs_haiku_wells.jsonl")}
inw = [iso_any("haiku", p) for p in hard if p in wells]
outw = [iso_any("haiku", p) for p in hard if p not in wells]
out["wells_iso_any"] = {"n_in": len(inw), "in": float(np.mean(inw)), "n_out": len(outw), "out": float(np.mean(outw))}

# (3) position of wrong picks on TA pools
def chi(counts):
    c = np.array(counts)
    return float(stats.chisquare(c).pvalue)
cells = C.all_cells()
for name in ("C6 gpt-oss Hard", "C3 Haiku Easy (corr)", "C3 Haiku Hard (corr)"):
    ev = cells[name]
    cnt = [sum(1 for e in ev.values() if e["pick_ta"] == k) for k in (1, 2, 3)]
    out[f"pos_{name}"] = {"counts": cnt, "p": chi(cnt) if sum(cnt) else None}

# (4) science length cue
sb = C.c9_bank()
lens_t, lens_f, short = [], [], 0
ntp = 0
for p in sb:
    if p["kind"] != "TP":
        continue
    ntp += 1
    wl = [len(c["text"].split()) for c in p["cands"]]
    rp = [i for i, c in enumerate(p["cands"]) if c["role"] == "right"][0]
    lens_t.append(wl[rp])
    lens_f += [w for i, w in enumerate(wl) if i != rp]
    short += int(wl[rp] == min(wl) and wl.count(min(wl)) == 1)
out["science_length"] = {"n_tp": ntp, "true_shortest": short, "true_mean": float(np.mean(lens_t)), "true_max": int(max(lens_t)),
                         "neg_mean": float(np.mean(lens_f)), "neg_min": int(min(lens_f))}

# (5) planned easy-to-hard prediction with the lineup criterion: tau_PICK_hard = tau_ISO_hard + dtau_easy
fit = json.load(open("lineup_sdt.json"))
def pred(hard_cell, easy_events):
    s = L.suff(list(easy_events.values()))
    fe = L.fit_cell(s)["A"]
    th = fit[hard_cell]["fit"]["A"]["tau_iso"]
    K = fit[hard_cell]["suff"]["K"]
    return 1 - stats.norm.cdf(th + fe["d_tau"]) ** K, fe["d_tau"]
for hc, ec in (("C3 Haiku Hard (corr)", "C3 Haiku Easy (corr)"), ("C3 Sonnet Hard (corr)", "C3 Sonnet Easy (corr)"),
               ("C6 gpt-oss Hard", "C6 gpt-oss Easy"), ("C6 gemini-flash Hard", "C6 gemini-flash Easy")):
    p, dt = pred(hc, cells[ec])
    sh = fit[hc]["suff"]
    out[f"pred_{hc}"] = {"pred_F_pick": float(p), "dtau_easy": float(dt), "obs_F_pick": sh["pk_ta"] / sh["n"], "n_easy": len(cells[ec])}
print(json.dumps(out, indent=1))
json.dump(out, open("misc_checks.json", "w"), indent=1)
