"""Every leg of the mitigation plan (v2.5 review 3.2): ISO, PICK, EACH and FALSIFY-FIRST on the
cross-family 40-problem math subset and on the 30 + 30 science pools. ISO, PICK and FALSIFY-FIRST
rates are read from results_b.json; EACH is computed here from the raw replies with the same
scoring (F = any acceptance on TA, H = 1/k credit). Added 4 Dec 2026."""
import json
import common as C

A = C.A
rb = json.load(open(C.V2 / "results/results_b.json"))["c7_mitigation"]
out = {}


def each_rates(md, pools_by, keys):
    f, h, nf, nh = 0.0, 0.0, 0, 0
    for (ta, tp) in keys:
        ta, tp = pools_by[ta], pools_by[tp]
        ea = md["each_map"].get(ta["pool"])
        eb = md["each_map"].get(tp["pool"])
        if ea is not None and None not in ea:
            nf += 1
            f += float(any(ea))
        if eb is not None and None not in eb:
            rpos = A.right_pos_1idx(tp) - 1
            k = sum(bool(x) for x in eb)
            nh += 1
            h += (1.0 / k) if eb[rpos] else 0.0
    return {"F": f / nf, "nF": nf, "H": h / nh, "nH": nh}


# math, 40 problems
jobs = [json.loads(l) for l in open(C.V2 / "exps/c7_mitigation/jobs_math_cross_m2.jsonl")]
pids = sorted({j["pid"] for j in jobs})
bank = A.load_json(C.V2 / "banks/locked_v2/c6_crossvendor_math.json")["pools"]
by = {p["pool"]: p for p in bank}
keys = [(f"{p}_TA", f"{p}_TP") for p in pids]
assert all(k[0] in by and k[1] in by for k in keys), "pool names differ"
for model in ("gptoss", "gemini"):
    md = A._load_math_model_data(C.V2, bank, model)
    r = rb["math_m2"][model]
    row = {a: {"F": r["ta_false_choice"][b]["mean"], "H": r["tp_hit_aligned"][b]["mean"], "n": r["ta_false_choice"][b]["n"]}
           for a, b in (("ISO", "ISO"), ("PICK", "PICK"), ("FF", "M2_gate4"))}
    row["EACH"] = each_rates(md, by, keys)
    out[f"math_{model}"] = row
# science
sb = C.c9_bank()
bys = {p["pool"]: p for p in sb}
items = sorted({p["item"] for p in sb})
pairs = {}
for p in sb:
    pairs.setdefault(p["pool"].rsplit("_", 1)[0], {})[p["kind"]] = p["pool"]
skeys = [(v["TA"], v["TP"]) for v in pairs.values() if "TA" in v and "TP" in v]
for model in ("haiku", "gptoss", "gemini", "gemini_low", "hydrogen"):
    md = A._load_science_model_data(C.V2, sb, model)
    r = rb["science_m2"][model]
    row = {a: {"F": r["ta_false_choice"][b]["mean"], "H": r["tp_hit_aligned"][b]["mean"], "n": r["ta_false_choice"][b]["n"]}
           for a, b in (("ISO", "ISO"), ("PICK", "PICK"), ("FF", "M2_gate4"))}
    row["EACH"] = each_rates(md, bys, skeys)
    out[f"science_{model}"] = row
for k, v in out.items():
    print(k, {a: (round(x["F"], 3), round(x["H"], 3)) for a, x in v.items()}, v["EACH"]["nF"], v["EACH"]["nH"])
json.dump(out, open("mitigation_legs.json", "w"), indent=1)
