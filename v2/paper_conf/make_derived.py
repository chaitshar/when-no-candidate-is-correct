"""Write paper_conf/derived.tex: macros for every number that comes from the re-analysis
(lineup-model fits, C9 paper-level tests, C4 positions, M2 confidence counts), so that no
number in the paper is typed by hand.

Run from v2-upgrade/:  python3 paper_conf/make_derived.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RA = HERE.parent / "reanalysis" if (HERE.parent / "reanalysis").exists() else HERE.parent.parent / "v3" / "reanalysis"
fit = json.loads((RA / "lineup_sdt.json").read_text())
c9p = json.loads((RA / "c9_pvalues.json").read_text())
c4p = json.loads((RA / "c4_position.json").read_text())
m2 = json.loads((RA / "m2_check.json").read_text())["summary"]

out = []


def put(name, val):
    out.append("\\expandafter\\def\\csname der@%s\\endcsname{%s}" % (name, val))


def r(x, k=3):
    return f"{x:.{k}f}"


def s(x, k=2):
    if abs(x) < 0.5 * 10 ** (-k):
        return "0." + "0" * k
    v = f"{x:+.{k}f}"
    return v.replace("-", "\\ensuremath{-}") if v.startswith("-") else v


def ci(a, k=2):
    return f"[{s(a[0], k)}, {s(a[1], k)}]"


CELLS = {
    "hh": "C3 Haiku Hard (corr)", "he": "C3 Haiku Easy (corr)",
    "sh": "C3 Sonnet Hard (corr)", "se": "C3 Sonnet Easy (corr)",
    "gh": "C6 gpt-oss Hard", "fh": "C6 gemini-flash Hard", "fe": "C6 gemini-flash Easy",
    "zh": "C9 Science Haiku", "zg": "C9 Science gpt-oss", "zm": "C9 Science gemini-med",
    "zl": "C9 Science gemini-low", "zy": "C9 Science gemini-hyd",
}
for key, cell in CELLS.items():
    v = fit[cell]
    S, A, C = v["suff"], v["fit"]["A"], v["ci95"]
    n = S["n"]
    put(f"{key}_n", n)
    put(f"{key}_K", S["K"])
    put(f"{key}_fisok", S["iso_any"])
    put(f"{key}_fpickk", S["pk_ta"])
    put(f"{key}_fiso", r(S["iso_any"] / n))
    put(f"{key}_fpick", r(S["pk_ta"] / n))
    put(f"{key}_hiso", r(S["iso_h"] / n))
    put(f"{key}_hpick", r(S["pk_r"] / n))
    put(f"{key}_hpickk", S["pk_r"])
    put(f"{key}_dtau", s(A["d_tau"]))
    put(f"{key}_dtauci", ci(C["A_dtau"]))
    put(f"{key}_dmu", s(A["d_mu"]))
    put(f"{key}_dmuci", ci(C["A_dmu"]))
    put(f"{key}_muiso", r(A["mu_iso"], 2))
    put(f"{key}_tauiso", r(A["tau_iso"], 2))
    put(f"{key}_taupick", r(A["tau_pick"], 2))
    put(f"{key}_gof", r(A["pick_gof_p"]))
    put(f"{key}_naiveddp", s(v["fit"]["naive"]["d_dprime"]))

# goodness of fit: how many of the 12 cells have p > 0.05
put("gof_ok", sum(1 for c in CELLS.values() if fit[c]["fit"]["A"]["pick_gof_p"] > 0.05))
put("gof_total", len(CELLS))

for j, key in [("haiku", "zh"), ("gptoss", "zg")]:
    d = c9p[j]
    put(f"{key}_mcn", r(d["mcnemar_one_sided"], 3))
    put(f"{key}_clu", f'{d["cluster_row"]["p_one_sided"]:.4f}'.rstrip("0"))
    put(f"{key}_clunz", d["cluster_row"]["nonzero_clusters"])
    put(f"{key}_cludoi", f'{d["cluster_doi"]["p_one_sided"]:.4f}'.rstrip("0"))
    put(f"{key}_b", d["b"])
    put(f"{key}_c", d["c"])
put("ndoi", c9p["haiku"]["cluster_doi"]["n_clusters"])

a, b, c = c4p["TA_wrong_pick_positions"]
put("posA", a)
put("posB", b)
put("posC", c)
put("posTot", a + b + c)
put("posChi", f"{c4p['chi2']:.2f}")
put("posP", f"{c4p['p']:.4f}")
put("posMaj", c4p["PICK_MAJ3_wrong_pools"])
put("posSame", c4p["same_wrong_candidate_3_of_3"])
put("posSameIndep", f"{c4p['independent_calls_prob_3of3_same_wrong']:.3f}")
put("posCthreeP", f"{c4p['C3_chi2_p']:.2f}")

put("mtwoTPnoneThree", m2["TP|NONE|conf=3"])
put("mtwoTAnoneThree", m2["TA|NONE|conf=3"])
put("mtwoTPnone", m2["TP_NONE_total"])


# --- operating tradeoffs across target-absent base rates (tradeoff.py) ---
tr = json.loads((RA / "tradeoff.json").read_text())
for key, cell in [("hh", "C3 Haiku Hard (corr)"), ("sh", "C3 Sonnet Hard (corr)"), ("gh", "C6 gpt-oss Hard"),
                  ("he", "C3 Haiku Easy (corr)"), ("se", "C3 Sonnet Easy (corr)"), ("fe", "C6 gemini-flash Easy")]:
    t = tr[cell]
    be = t["break_even_pi"]
    put(f"{key}_be", "none" if be is None else f"{be:.2f}")
    put(f"{key}_wpick", r(t["W_tp"]["PICK"]))
    put(f"{key}_wiso", r(t["W_tp"]["ISO"]))
    for pi, tag in [("0.25", "a"), ("0.5", "b"), ("0.75", "c")]:
        row = t["by_pi"][pi]
        put(f"{key}_{tag}_wrp", r(row["wrong"]["PICK"]))
        put(f"{key}_{tag}_wri", r(row["wrong"]["ISO"]))
        put(f"{key}_{tag}_crp", r(row["correct"]["PICK"]))
        put(f"{key}_{tag}_cri", r(row["correct"]["ISO"]))
        put(f"{key}_{tag}_prp", r(row["precision"]["PICK"]))
        put(f"{key}_{tag}_pri", r(row["precision"]["ISO"]))
        put(f"{key}_{tag}_dw", s(row["wrong_diff_pick_minus_iso"]))
        put(f"{key}_{tag}_dwci", ci(row["wrong_diff_ci95"]))

# --- agreement between the two analysis pipelines (results/diff_report.json) ---
V2DIR = HERE.parent
dr = json.loads((V2DIR / "results" / "diff_report.json").read_text())
tiers = dr["tiers"]
put("dp_checked", f"{dr['checked_count']:,}".replace(",", "{,}"))
put("dp_exact_checked", f"{tiers['count_or_rate']['checked'] + tiers['stat']['checked']:,}".replace(",", "{,}"))
put("dp_exact_mm", tiers["count_or_rate"]["mismatches"] + tiers["stat"]["mismatches"])
put("dp_ci_checked", f"{tiers['ci']['checked']:,}".replace(",", "{,}"))
put("dp_ci_mm", tiers["ci"]["mismatches"])

(HERE / "derived.tex").write_text("% generated by make_derived.py; do not edit\n" + "\n".join(out) + "\n")
print(len(out), "macros")
