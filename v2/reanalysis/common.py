"""Shared loaders for the v2.3 re-analysis.

Builds per-problem event records for every cell in the audit's section 3.1:
  PICK on the all-wrong (TA) pool: 0 = NONE, k > 0 = picked candidate k
  PICK on the one-right (TP) pool: 'R' right picked, 'W' wrong picked, 'N' none
  ISO verdicts on every TA candidate (all wrong) and on every TP candidate
Reads v1 C3 raw replies and v2 C6/C9 raw replies through the projects' own
parsers, so the definitions match the paper's analysis code exactly.
"""
import os
import sys
from pathlib import Path

# Data roots (4 Dec 2026): set LINEUPS_V2 / LINEUPS_V1, or rely on the layouts below.
# Public archive: <repo>/v2/reanalysis (this file), <repo>/v2 (V2), <repo> (V1, holds exps/c3).
# Author's machine: mas-study/v3/reanalysis, mas-study/v2-upgrade, mas-study/when-no-candidate-is-correct-chaitshar.
_HERE = Path(__file__).resolve().parent


def _root(env, candidates):
    if os.environ.get(env):
        return Path(os.environ[env])
    for c in candidates:
        if c.exists():
            return c
    raise SystemExit(f"set {env}: none of {[str(c) for c in candidates]} exists")


V2 = _root("LINEUPS_V2", [_HERE.parent if (_HERE.parent / "autoloop").exists() else _HERE / "_none",
                          _HERE.parent.parent / "v2-upgrade"])
V1 = _root("LINEUPS_V1", [_HERE.parent.parent if (_HERE.parent.parent / "exps" / "c3").exists() else _HERE / "_none",
                          _HERE.parent.parent / "when-no-candidate-is-correct-chaitshar"])

sys.path.insert(0, str(V2 / "autoloop"))
sys.path.insert(0, str(V2 / "scripts"))
import analysis_a as A  # noqa: E402
import analyze_sdt_and_subgroups as S  # noqa: E402  (imports v1 harness/parse)


def _item(pick_ta, pick_tp, rpos, iso_ta, iso_tp, K, ta_cids=None, tp_cids=None):
    """Return an event dict or None if any needed reply is missing/unparsed."""
    if pick_ta is None or pick_tp is None or rpos is None:
        return None
    if any(v is None for v in iso_ta) or any(v is None for v in iso_tp):
        return None
    if pick_tp == 0:
        tp_out = "N"
    elif pick_tp == rpos:
        tp_out = "R"
    else:
        tp_out = "W"
    iso_right = bool(iso_tp[rpos - 1])
    iso_tp_wrong = [bool(v) for i, v in enumerate(iso_tp, 1) if i != rpos]
    # 4 Dec 2026 (v2.5 review 3.3): a TP pool reuses wrong candidates of the TA pool, and ISO
    # has one verdict per candidate, so count each distinct wrong candidate once
    uniq = {}
    if ta_cids is not None and tp_cids is not None:
        for cid, v in zip(ta_cids, iso_ta):
            uniq[cid] = bool(v)
        for i, (cid, v) in enumerate(zip(tp_cids, iso_tp), 1):
            if i != rpos:
                uniq[cid] = bool(v)
    return {
        "iso_wrong_unique": list(uniq.values()) if uniq else None,
        "K": K,
        "pick_ta": int(pick_ta),
        "pick_tp": int(pick_tp),
        "rpos": rpos,
        "tp_out": tp_out,
        "iso_ta": [bool(v) for v in iso_ta],
        "iso_tp_right": iso_right,
        "iso_tp_wrong": iso_tp_wrong,
    }


def c3_cells():
    """C3 Haiku/Sonnet, corrected strata, SOLVED (easy) and UNSOLVED (hard)."""
    data = S.load_c3_data()
    raw = data["raw"]
    smap = S.get_strata_map(data, "corrected")
    out = {}
    for model in ("haiku", "sonnet"):
        for stratum, label in (("UNSOLVED", "Hard"), ("SOLVED", "Easy")):
            items = {}
            for pid, s in smap.items():
                if s != stratum or pid not in data["ta"] or pid not in data["tp"]:
                    continue
                ta, tp = data["ta"][pid], data["tp"][pid]
                r1 = raw.get(f"{model}__PICK__{ta['pool']}")
                r2 = raw.get(f"{model}__PICK__{tp['pool']}")
                k1 = S.parse.choice(r1["result"], 3) if r1 else None
                k2 = S.parse.choice(r2["result"], 3) if r2 else None

                def iso(pool):
                    v = []
                    for c in pool["cands"]:
                        r = raw.get(f"{model}__ISO__{c['cid']}")
                        v.append(S.parse.verdict(r["result"]) if r else None)
                    return v

                rpos = A.right_pos_1idx(tp)
                ev = _item(k1, k2, rpos, iso(ta), iso(tp), 3,
                           [c["cid"] for c in ta["cands"]], [c["cid"] for c in tp["cands"]])
                if ev is not None:
                    items[pid] = ev
            out[f"C3 {model.capitalize()} {label} (corr)"] = items
    return out


def _b_grades(model, pools):
    import json
    sys.path.insert(0, str(V2 / "autoloop"))
    import analysis_b as B
    gold = {p["pid"]: p["gold"] for p in pools}
    d = V2 / f"exps/c6_crossvendor/raw_math_{model}_solve"
    out = {}
    for pid in gold:
        out[pid] = [
            B.grade_math_answer(json.load(open(d / f"SOLVE__{pid}__{a}.json")).get("text"), gold[pid])
            for a in (0, 1)
        ]
    return out


def c6_cells():
    bank = A.load_json(V2 / "banks" / "locked_v2" / "c6_crossvendor_math.json")
    pools = bank["pools"]
    pids = sorted({p["pid"] for p in pools})
    by = {(p["pid"], p["kind"]): p for p in pools}
    out = {}
    for model, name in (("gptoss", "gpt-oss"), ("gemini", "gemini-flash")):
        md = A._load_math_model_data(V2, pools, model)
        # Strata use analysis_b's grader: it is what the paper's macros use, and the
        # current analysis_a grader misgrades symbolic answers (see c6_grading_check.py).
        grades = _b_grades(model, pools)
        for stratum, label, cond in (
            ("UNSOLVED_M", "Hard", lambda g: g[0] is False and g[1] is False),
            ("SOLVED_M", "Easy", lambda g: g[0] is True and g[1] is True),
        ):
            items = {}
            for pid in pids:
                if not cond(grades[pid]):
                    continue
                ta, tp = by[(pid, "TA")], by[(pid, "TP")]
                rpos = A.right_pos_1idx(tp)
                ev = _item(
                    md["pick_map"][ta["pool"]],
                    md["pick_map"][tp["pool"]],
                    rpos,
                    [md["iso_map"][c["cid"]] for c in ta["cands"]],
                    [md["iso_map"][c["cid"]] for c in tp["cands"]],
                    len(ta["cands"]),
                    [c["cid"] for c in ta["cands"]],
                    [c["cid"] for c in tp["cands"]],
                )
                if ev is not None:
                    items[pid] = ev
            out[f"C6 {name} {label}"] = items
    return out


def c9_bank():
    bank = A.load_json(V2 / "banks" / "locked_v2" / "c9_science_pools.json")
    return bank["researchbench_pools"]


def c9_cells():
    pools = c9_bank()
    items_ids = sorted({p["item"] for p in pools})
    by = {(p["item"], p["kind"]): p for p in pools}
    out = {}
    names = (
        ("haiku", "Haiku"),
        ("gptoss", "gpt-oss"),
        ("gemini", "gemini-med"),
        ("gemini_low", "gemini-low"),
        ("hydrogen", "gemini-hyd"),
    )
    for model, name in names:
        md = A._load_science_model_data(V2, pools, model)
        items = {}
        for it in items_ids:
            ta, tp = by[(it, "TA")], by[(it, "TP")]
            rpos = A.right_pos_1idx(tp)
            ev = _item(
                md["pick_map"][ta["pool"]],
                md["pick_map"][tp["pool"]],
                rpos,
                [md["iso_map"][c["cid"]] for c in ta["cands"]],
                [md["iso_map"][c["cid"]] for c in tp["cands"]],
                len(ta["cands"]),
                [c["cid"] for c in ta["cands"]],
                [c["cid"] for c in tp["cands"]],
            )
            if ev is not None:
                ev["paper"] = ta.get("doi") or ta.get("row")
                items[it] = ev
        out[f"C9 Science {name}"] = items
    return out


def all_cells():
    cells = {}
    cells.update(c3_cells())
    cells.update(c6_cells())
    cells.update(c9_cells())
    return cells
