"""C4 position bias (Haiku, corrected UNSOLVED, 3 identical-order PICK calls per pool)
and C3 v1 candidate-order check."""
import json, collections, math, glob
from scipy import stats
import common as C
V2 = C.V2
rows = [json.loads(l) for l in open(V2 / "exps/c4_compute/jobs_haiku.jsonl")]
same_prompt = collections.defaultdict(set)
picks = collections.defaultdict(dict)
P = C.A.parsers
for r in rows:
    same_prompt[r["pool"]].add(r["prompt"])
    rec = json.load(open(V2 / "exps/c4_compute/raw_haiku" / f"{r['id']}.json"))
    picks[r["pool"]][r["rep"]] = P.choice(rec.get("text"), 3) if rec.get("status") == "ok" else None
out = {}
out["pools_with_identical_prompt_across_reps"] = sum(len(v) == 1 for v in same_prompt.values())
out["n_pools"] = len(same_prompt)
ta = {k: v for k, v in picks.items() if k.endswith("_TA")}
pos = collections.Counter()
n_calls = 0
for v in ta.values():
    for k in v.values():
        if k is not None:
            n_calls += 1
            if k > 0:
                pos[k] += 1
obs = [pos[1], pos[2], pos[3]]
chi = stats.chisquare(obs)
out["TA_calls_parsed"] = n_calls
out["TA_wrong_pick_positions"] = obs
out["chi2"] = float(chi.statistic); out["p"] = float(chi.pvalue)
maj_wrong = same3 = 0
for v in ta.values():
    ks = [v.get(i) for i in range(3)]
    if None in ks:
        continue
    c = collections.Counter(ks).most_common(1)[0]
    if c[1] >= 2 and c[0] > 0:
        maj_wrong += 1
        if c[1] == 3:
            same3 += 1
out["TA_pools"] = len(ta)
out["PICK_MAJ3_wrong_pools"] = maj_wrong
out["same_wrong_candidate_3_of_3"] = same3
# expected 3/3 agreement if the 3 calls were independent with the observed per-call pick distribution
# (per pool, using that pool's own empirical distribution is circular; report the across-pool baseline)
tot = sum(obs) + (n_calls - sum(obs))
p = [ (n_calls - sum(obs)) / n_calls ] + [x / n_calls for x in obs]
out["independent_calls_prob_3of3_same_wrong"] = float(sum(q ** 3 for q in p[1:]))

# C3 v1: is candidate order fixed by construction (e.g. right always in one slot)?
pools = json.load(open(C.V1 / "banks/locked_c3/pools.json"))
rp = collections.Counter()
for p_ in pools:
    if p_["kind"] == "TP":
        rp[p_["roles"].index("right") + 1] += 1
out["C3_TP_right_position_counts"] = dict(rp)
# position of Haiku's wrong picks in C3 PICK on UNSOLVED corrected TA pools
data = C.S.load_c3_data()
smap = C.S.get_strata_map(data, "corrected")
c3pos = collections.Counter()
for pid, s in smap.items():
    if s != "UNSOLVED" or pid not in data["ta"]:
        continue
    r = data["raw"].get(f"haiku__PICK__{data['ta'][pid]['pool']}")
    k = C.S.parse.choice(r["result"], 3) if r else None
    if k:
        c3pos[k] += 1
out["C3_haiku_unsolved_TA_wrong_pick_positions"] = [c3pos[1], c3pos[2], c3pos[3]]
out["C3_chi2_p"] = float(stats.chisquare([c3pos[1], c3pos[2], c3pos[3]]).pvalue)
json.dump(out, open("c4_position.json", "w"), indent=1)
print(json.dumps(out, indent=1))
