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


# --- added 4 Dec 2026 for the v2.5 review ---------------------------------------------
def rr(x, k=3):
    return r(x, k)


def sci(a, k=3):
    return ci(a, k)


# fit B (the paper-scoring fit) and the double-counting version of fit A, C3 and C6 cells
for key in ("hh", "he", "sh", "se", "gh", "fh", "fe"):
    v = fit[CELLS[key]]
    put(f"{key}_Bdtau", s(v["fit"]["B"]["d_tau"]))
    put(f"{key}_Bdtauci", ci(v["ci95"]["B_dtau"]))
    put(f"{key}_Bdmu", s(v["fit"]["B"]["d_mu"]))
    put(f"{key}_Bdmuci", ci(v["ci95"]["B_dmu"]))
    put(f"{key}_dupdtau", s(v["fit"]["A_dup"]["d_tau"]))
    put(f"{key}_dupdtauci", ci(v["ci95"]["Adup_dtau"]))

# independence of ISO acceptances within pools (iso_clustering.py)
cl = json.loads((RA / "iso_clustering.json").read_text())
for key, cell in (("hh", "C3 Haiku Hard (corr)"), ("he", "C3 Haiku Easy (corr)"), ("sh", "C3 Sonnet Hard (corr)"),
                  ("se", "C3 Sonnet Easy (corr)"), ("gh", "C6 gpt-oss Hard"), ("fh", "C6 gemini-flash Hard"),
                  ("fe", "C6 gemini-flash Easy"), ("ga", "C6 gpt-oss All"), ("fa", "C6 gemini-flash All")):
    c = cl[cell]
    put(f"{key}_indn", c["n"])
    put(f"{key}_indobs", r(c["any_obs"]))
    put(f"{key}_indpred", r(c["any_pred"]))
    put(f"{key}_indpairs", f'{c["pairs_obs"]:.0f}')
    put(f"{key}_indpairsexp", f'{c["pairs_exp"]:.1f}')
    put(f"{key}_indp", f'{c["p_cluster"]:.3f}')

# EACH on the first study (each_arm.py)
ea = json.loads((RA / "each_arm.json").read_text())
for key, cell in (("hh", "haiku_corrected_UNSOLVED"), ("he", "haiku_corrected_SOLVED"),
                  ("sh", "sonnet_corrected_UNSOLVED"), ("se", "sonnet_corrected_SOLVED"),
                  ("hp", "haiku_prereg_UNSOLVED"), ("sp", "sonnet_prereg_UNSOLVED")):
    e = ea[cell]
    for arm in ("ISO", "EACH", "PICK"):
        put(f"{key}_{arm.lower()}F", r(e["rates"][arm]["F"]))
        put(f"{key}_{arm.lower()}H", r(e["rates"][arm]["H"]))
        put(f"{key}_{arm.lower()}N", e["rates"][arm]["n"])
    for nm, tag in (("EACH_minus_ISO", "dei"), ("PICK_minus_EACH", "dpe")):
        d = e["diffs"][nm]
        put(f"{key}_{tag}", s(d["dF"], 3))
        put(f"{key}_{tag}ci", ci(d["ci95"], 3))
        put(f"{key}_{tag}n", d["n"])

# headline versions and A5 partial areas (headline_versions.py)
hv = json.loads((RA / "headline_versions.json").read_text())
for m, mk in (("haiku", "h"), ("sonnet", "s")):
    for tag, tk in (("prereg_allTA", "pre"), ("corr_allTA", "cor"), ("corr_both", "both")):
        x = hv[f"{m}_{tag}"]
        put(f"hv{mk}{tk}n", x["n"])
        put(f"hv{mk}{tk}fiso", r(x["F_iso"]))
        put(f"hv{mk}{tk}fpick", r(x["F_pick"]))
        put(f"hv{mk}{tk}d", s(x["dF"], 3))
        put(f"hv{mk}{tk}dci", ci(x["ci95"], 3))
        put(f"hv{mk}{tk}ratio", f'{x["ratio"]:.1f}')
for kind, kk in (("prereg", "p"), ("audited_sensitivity", "c")):
    x = hv[f"a5_{kind}_UNSOLVED"]
    put(f"afive{kk}n", x["n"])
    put(f"afive{kk}pick", r(x["pauc_pick"]))
    put(f"afive{kk}iso", r(x["pauc_iso"]))
    put(f"afive{kk}d", s(x["diff"], 3))
    put(f"afive{kk}dci", ci(x["ci95"], 3))
    put(f"afive{kk}rlo", f'{100 * x["ci_rel_iso"][0]:.0f}'.replace("-", "\\ensuremath{-}"))
    put(f"afive{kk}rhi", f'{100 * x["ci_rel_iso"][1]:+.0f}')
    put(f"afive{kk}fmax", r(x["fa_max"]))

# label sensitivity on the easy stratum (label_sensitivity.py)
ls = json.loads((RA / "label_sensitivity.json").read_text())
for key, cell in (("he", "C3 Haiku Easy (corr)"), ("se", "C3 Sonnet Easy (corr)"), ("hp", "C3 Haiku Hard (prereg)")):
    x = ls[cell]
    put(f"{key}_labk", len(x["flagged_in_cell"]))
    put(f"{key}_labn", x["n"])
    put(f"{key}_labfiso", r(x["F_iso"]))
    put(f"{key}_labfpick", r(x["F_pick"]))
    put(f"{key}_labd", s(x["dF"], 3))
    put(f"{key}_labdci", ci(x["ci95"], 3))

# all mitigation legs (mitigation_legs.py)
ml = json.loads((RA / "mitigation_legs.json").read_text())
for cell, ck in (("math_gptoss", "mg"), ("math_gemini", "mf"), ("science_haiku", "zh"), ("science_gptoss", "zg"),
                 ("science_gemini", "zm"), ("science_gemini_low", "zl"), ("science_hydrogen", "zy")):
    for arm in ("ISO", "PICK", "EACH", "FF"):
        put(f"ml{ck}{arm.lower()}F", r(ml[cell][arm]["F"]))
        put(f"ml{ck}{arm.lower()}H", r(ml[cell][arm]["H"]))

# first study's planned primary test and its companions (stored result files of the first study)
V1C3 = (HERE.parent.parent / "exps" / "c3") if (HERE.parent.parent / "exps" / "c3").exists() else (HERE.parent.parent / "when-no-candidate-is-correct-chaitshar" / "exps" / "c3")
rh = {}
for line in (V1C3 / "results.txt").read_text().splitlines():
    if ": " in line:
        k, v = line.split(": ", 1)
        try:
            rh[k] = json.loads(v)
        except Exception:
            pass
rs = json.loads((V1C3 / "results_sonnet.json").read_text())
sens = json.loads((V1C3 / "results_sensitivity.json").read_text())
put("hone_b", s(rh["H1"]["b"], 3))
put("hone_bci", ci(rh["H1"]["ci95"], 3))
put("hone_p", r(rh["H1"]["p_one_sided"]))
put("hone_holm", r(rh["holm"]["H1"]))
put("hone_n", rh["H1"]["n"])
put("hone_ncomp", rh["H1"]["n_comps"])
put("hone_u", s(rh["D_unsolved"]["mean"], 3))
put("hone_uci", ci(rh["D_unsolved"]["ci95"], 3))
put("hone_sb", s(rs["H1"]["b"], 3))
put("hone_sp", r(rs["H1"]["p_one_sided"], 2))
put("hone_cb", s(sens["haiku_all"]["b"], 3))
put("hone_cp", r(sens["haiku_all"]["b_p_one_sided"]))
put("hone_csb", s(sens["sonnet_all"]["b"], 3))
put("hone_csp", r(sens["sonnet_all"]["b_p_one_sided"], 2))
put("hone_nunsolvedarxiv", rh["H1_family_arxiv"]["n_unsolved"])
put("hone_nunsolved", rh["D_unsolved"]["n"])
put("hone_su", s(rs["D_unsolved"]["mean"], 3))
put("hone_suci", ci(rs["D_unsolved"]["ci95"], 3))
put("hone_unadj", s(rh["H1_unadjusted"]["diff"], 3))
put("hone_unadjci", ci(rh["H1_unadjusted"]["ci95"], 3))
rv = json.loads((V1C3 / "results_review.json").read_text())
cp = rv["haiku"]["UNSOLVED"]["PICK_claude_picks"]
put("famhobs", cp["observed"]); put("famhn", cp["n_mixed_pools"]); put("famhexp", f'{cp["expected_if_blind"]:.1f}'); put("famhp", r(cp["p"]))
cp = rv["sonnet"]["UNSOLVED"]["PICK_claude_picks"]
put("famsobs", cp["observed"]); put("famsn", cp["n_mixed_pools"]); put("famsexp", f'{cp["expected_if_blind"]:.1f}'); put("famsp", r(cp["p"]))


# smaller checks (misc_checks.py)
mc = json.loads((RA / "misc_checks.json").read_text())
for rep in ("0", "1", "2"):
    put(f"cfour{'abc'[int(rep)]}F", r(mc["c4_reps"][rep]["F"]))
    put(f"cfour{'abc'[int(rep)]}agree", f'{100 * mc["c4_reps"][rep]["agree_first"]:.0f}')
put("cfourfirstF", r(mc["c4_first_F"]))
w = mc["wells_iso_any"]
put("wellsnin", w["n_in"]); put("wellsin", r(w["in"])); put("wellsnout", w["n_out"]); put("wellsout", r(w["out"]))
for nm, k in (("pos_C6 gpt-oss Hard", "gpos"), ("pos_C3 Haiku Easy (corr)", "hepos")):
    a, b, c = mc[nm]["counts"]
    put(f"{k}A", a); put(f"{k}B", b); put(f"{k}C", c); put(f"{k}P", r(mc[nm]["p"]))
sl = mc["science_length"]
put("lenntp", sl["n_tp"]); put("lenshort", sl["true_shortest"]); put("lentrue", f'{sl["true_mean"]:.1f}')
put("lentruemax", sl["true_max"]); put("lenneg", f'{sl["neg_mean"]:.1f}'); put("lennegmin", sl["neg_min"])
for hc, k in (("C3 Haiku Hard (corr)", "hh"), ("C3 Sonnet Hard (corr)", "sh"), ("C6 gpt-oss Hard", "gh"), ("C6 gemini-flash Hard", "fh")):
    x = mc[f"pred_{hc}"]
    put(f"{k}_lpred", f'{x["pred_F_pick"]:.2f}')
    put(f"{k}_lobs", f'{x["obs_F_pick"]:.2f}')
# exact McNemar for the own-answer control (analysis_b)
RB = json.loads((HERE.parent / "results" / "results_b.json").read_text())["c5_own_removal"]["subsets"]
for sub, k in (("all_38", "all"), ("corrected_33", "corr")):
    x = RB[sub]
    put(f"cfive{k}nten", x["d_c5_n10"]); put(f"cfive{k}nzero", x["d_c5_n01"])
    put(f"cfive{k}pex", f'{x["d_c5_p_exact_one_sided"]:.5f}'.rstrip("0"))
    put(f"cfive{k}red", s(x["effect_reduction_d_c3_minus_d_c5"], 3))
    put(f"cfive{k}redci", ci(x["effect_reduction_ci95"], 3))
    put(f"cfive{k}dthree", s(x["d_c3"], 3))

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
