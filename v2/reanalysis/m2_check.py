"""C7 M2 (Haiku, hard math, 40 TA + 40 TP): CONFIDENCE by CHOICE, and for TP NONE
replies with low confidence, does the reasoning single out the right candidate?"""
import json, re, collections
import common as C
P = C.A.parsers
V2 = C.V2
rows = [json.loads(l) for l in open(V2 / "exps/c7_mitigation/jobs_math_haiku_m2.jsonl")]
tab = collections.Counter(); cases = []
for r in rows:
    rec = json.load(open(V2 / "exps/c7_mitigation/raw_math_haiku_m2" / f"{r['id']}.json"))
    t = rec.get("text") or ""
    k = P.choice(t, r["n_cands"])
    m = re.findall(r"CONFIDENCE:\s*([1-5])", t)
    cf = int(m[-1]) if m else None
    tab[(r["kind"], "NONE" if k == 0 else ("unparsed" if k is None else ("right" if k == r.get("right_pos_1idx") else "wrong")), cf)] += 1
    if r["kind"] == "TP" and k == 0:
        rp = r["right_pos_1idx"]
        # mechanical signals that the reply favoured a candidate: phrases naming "Solution j" near survive/correct
        fav = collections.Counter()
        for j in range(1, r["n_cands"] + 1):
            pat = rf"Solution {j}[^.\n]{{0,120}}(surviv|correct|valid|no (concrete )?error|holds|verified)"
            fav[j] = len(re.findall(pat, t, flags=re.I))
        top = max(fav, key=fav.get) if any(fav.values()) else None
        cases.append({"id": r["id"], "conf": cf, "right_pos": rp, "favoured_by_keywords": top,
                      "keyword_counts": dict(fav), "tail": t[-400:]})
summary = {f"{a}|{b}|conf={c}": n for (a, b, c), n in sorted(tab.items(), key=str)}
low = [c for c in cases if c["conf"] is not None and c["conf"] <= 3]
summary["TP_NONE_total"] = len(cases)
summary["TP_NONE_conf3"] = sum(c["conf"] == 3 for c in cases)
summary["TP_NONE_conf_le3_keyword_favours_right"] = sum(c["favoured_by_keywords"] == c["right_pos"] for c in low)
json.dump({"summary": summary, "tp_none_cases": cases}, open("m2_check.json", "w"), indent=1)
print(json.dumps(summary, indent=1))
