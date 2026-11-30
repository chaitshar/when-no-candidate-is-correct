"""C6 solve-grading disagreement between analysis_a (current code) and analysis_b (paper)."""
import json, sys
from pathlib import Path
import common as C
sys.path.insert(0, str(C.V2 / "autoloop"))
import analysis_b as B

bank = C.A.load_json(C.V2 / "banks/locked_v2/c6_crossvendor_math.json")
pools = bank["pools"]
gold = {p["pid"]: p["gold"] for p in pools}
out = {}
for model in ("gptoss", "gemini"):
    md = C.A._load_math_model_data(C.V2, pools, model)
    d = C.V2 / f"exps/c6_crossvendor/raw_math_{model}_solve"
    diffs = []
    bgr = {}
    for pid in sorted(gold):
        gb = []
        for att in (0, 1):
            rec = json.load(open(d / f"SOLVE__{pid}__{att}.json"))
            gb.append(B.grade_math_answer(rec.get("text"), gold[pid]))
        bgr[pid] = gb
        if list(md["solve_grades"][pid]) != gb:
            diffs.append({"pid": pid, "gold": gold[pid], "a": md["solve_grades"][pid], "b": gb})
    out[model] = {"b_grades": bgr, "n_attempt_disagreements": len(diffs), "examples": diffs[:12]}
    print(model, "problems with disagreeing grades:", len(diffs))
    for x in diffs[:8]:
        print("   ", x["pid"], "gold", x["gold"], "a", x["a"], "b", x["b"])
json.dump(out, open("c6_grading_check.json", "w"), indent=1)
