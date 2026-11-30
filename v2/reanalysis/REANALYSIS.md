# v2.3 re-analysis of Dhruv Dubey's audit (30 Nov 2026)

Scope: every check below re-reads the saved v2 replies (and v1 C3 replies) through the projects' own parsers. No new model calls. Scripts are in this folder, outputs are the `.json` files of the same name. Seeds are fixed (`20261130`). Nothing in `v2-upgrade/` was edited except new `MANIFEST.final.sha256` files (item 4).

## Verdicts at a glance

| Audit issue | Verdict | Recommended paper change |
|---|---|---|
| 1. Eq. (2) treats a K-candidate choice as yes/no | **Confirmed** (blind judge, criterion sweep, model fits) | Replace the d' "skill" reading with the lineup model below; keep Delta c only as a descriptive statistic; drop the "skill drops" sentence for Haiku hard |
| 2. Zero false-alarm floor in Science Delta c | **Confirmed**, but the paper already half-says it | Say plainly that most of the Gemini Delta c is a gain in right picks: under the lineup model the bar drop shrinks to about -0.40 (B) for gemini-med and gemini-low, and for hydrogen (no false picks either way) the bar change cannot be estimated at all |
| 3. M2 prompt bakes in the confidence gate | **Confirmed** (12/40 TP NONE at confidence 3); the audit's "verified the right candidate" is **overstated** (7 clear, 2 leaning, 2 favour a wrong candidate, 1 none) | State the design limitation; note a post-hoc cutoff at 3 would also add TA picks (12 TA NONE replies at confidence 3) |
| 4. C4 position bias, order never rotated | **Confirmed** exactly (48/28/61, chi2 12.10, p 0.0024; 20 of 43 wrong majority pools agree 3/3) | Limitation for C4 only; the main C3 contrast is not confounded (see item 5) |
| 5. C9 p-values two-sided while methods say one-sided; no clustering | **Confirmed** | Print one-sided p (Haiku 0.0039, gpt-oss 0.031) and the paper-clustered p (0.0625 and 0.125): neither clears 0.05 once papers are the unit |
| 6. C5 0.422 baseline is conditioned vs unconditioned | **Confirmed**, and worse than the audit says: the matched baseline is 2/3, above the observed 0.558 | Delete the 0.422 comparison (main.tex:209, technical:131); keep PICK-2 0.558 vs ISO-2 0.256 |
| 7. 1,164 stale manifest hashes | **Not a data problem.** All 1,164 are earlier-attempt lines; every final file verifies. All recoverable Claude-CLI earlier attempts were "Not logged in" errors | Add `MANIFEST.final.sha256` (done) and one sentence on the retry rule |
| 8. Typos | **Partly**: Table 3 N for gpt-oss (29, 28 paired) confirmed; "Phi is the bell curve" wording confirmed (the glyph is not missing); Balunovic bracket not reproduced; VLM4WRD vs VLM4RWD needs checking against the workshop page | Fix the two confirmed items; verify the acronym before changing |
| Dual-pipeline claim (not in the audit) | **New finding**: the current `analysis_a.py` no longer reproduces the paper's C6 strata | See "New findings" |

## 1. Lineup (compound K) signal detection

Model: wrong candidates ~ N(0,1), the right one ~ N(mu,1). ISO accepts each candidate above tau_ISO. PICK takes the strongest candidate if it is above tau_PICK, else NONE. This is the equal-variance independent-observations max rule used for police lineups (Clark's max rule and the lineup ROC work of Wixted, Mickes and colleagues; exact citations TO-VERIFY before they go in the paper).

Two fits per arm (`lineup_sdt.py`):
- **A (events, maximum likelihood)**: PICK from TA pick/none and TP right/wrong/none (3 free probabilities, 2 parameters, so 1 df to test fit); ISO from every per-candidate verdict (closed form).
- **B (paper scoring)**: matched to the exact F and H that Eq. (2) is fed (ISO_any and the aligned hit, whose model expectation includes the 1/#accepted rule). This is just-identified and is what the audit's table uses: in 7 of 12 cells B matches all four audit numbers within 0.01; the other 5 are discussed below.

Blind-judge check: a judge picking at random on 60% of 3-candidate pools gives F 0.600, H 0.200, naive d' -1.095 (audit correct), lineup mu 0.001.

Criterion sweep (`criterion_sweep.json`): with mu fixed at 1.0 and K = 3, lowering tau from 1.5 to 0.0 moves naive d' from +0.34 to -0.86. So a pure bar drop shows up as a skill drop under Eq. (2), as the audit says.

Pool-level bootstrap (5000). **X** marks an audit value more than 0.02 from ours.

| Cell | N | K | naive dd' (audit) | naive dc (audit) | B: d mu (audit) | B: d tau (audit) | A: d mu [95% CI] | A: d tau [95% CI] | PICK fit p | ISO_any obs vs indep. pred |
|---|---:|---:|---|---|---|---|---|---|---:|---|
| C3 Haiku Hard (corr) | 56 | 3 | -0.582 (-0.579) | -0.526 (-0.527) | -0.212 (-0.212) | -0.610 (-0.609) | -0.165 [-0.52, +0.17] | -0.460 [-0.77, -0.19] | 0.938 | 0.304 vs 0.344 |
| C3 Haiku Easy (corr) | 143 | 3 | +0.483 (+0.482) | -0.671 (-0.671) | +0.510 (+4.412) **X** | -0.355 (-0.355) | +0.530 [-0.02, +1.20] | -0.293 [-0.66, -0.01] | 0.080 | 0.056 vs 0.075 |
| C3 Sonnet Hard (corr) | 56 | 3 | +0.141 (+0.140) | -0.433 (-0.433) | +0.335 (+0.333) | -0.264 (-0.264) | +0.238 [-0.12, +0.64] | -0.215 [-0.44, +0.01] | 0.319 | 0.518 vs 0.493 |
| C3 Sonnet Easy (corr) | 141 | 3 | +0.248 (+0.263) | -0.416 (-0.416) | +0.072 (+4.243) **X** | -0.239 (-0.233) | +0.071 [-0.56, +0.72] | -0.163 [-0.46, +0.09] | 0.421 | 0.085 vs 0.109 |
| C6 gpt-oss Hard | 69 | 3 | +0.719 (+0.701) | -0.267 (-0.247) | +0.639 (+0.605) **X** | +0.065 (+0.073) | +0.601 [+0.24, +0.96] | +0.283 [+0.06, +0.49] | 0.881 | 0.783 vs 0.850 |
| C6 gemini-flash Hard | 17 | 3 | -0.472 (-0.113) **X** | -0.050 (-0.166) **X** | -0.469 (-0.092) **X** | -0.208 (-0.162) **X** | -0.462 [-1.25, +0.12] | -0.084 [-0.55, +0.26] | 0.399 | 0.529 vs 0.618 |
| C6 gemini-flash Easy | 67 | 3 | +0.518 (+0.516) | -0.481 (-0.482) | +0.453 (+0.449) | -0.177 (-0.178) | +0.428 [-0.22, +1.18] | -0.114 [-0.43, +0.14] | 0.042 | 0.149 vs 0.182 |
| C9 Science Haiku | 30 | 4 | -0.484 (-0.483) | -1.299 (-1.300) | -0.037 (-0.039) | -1.222 (-1.222) | -0.305 [-0.70, +0.60] | -1.299 [-1.58, -0.88] | 0.060 | 0.000 vs 0.000 |
| C9 Science gpt-oss | 28 | 4 | +0.364 (+0.364) | -1.052 (-1.048) | +0.646 (+0.639) | -0.678 (-0.677) | +0.653 [-0.33, +1.43] | -0.611 [-1.39, -0.17] | 0.214 | 0.036 vs 0.035 |
| C9 Science gemini-med | 30 | 4 | +1.416 (+1.419) | -1.188 (-1.187) | +1.515 (+1.514) | -0.400 (-0.398) | +1.013 [+0.56, +1.57] | -0.814 [-1.00, -0.71] | 0.102 | 0.000 vs 0.000 |
| C9 Science gemini-low | 30 | 4 | +1.661 (+1.664) | -1.311 (-1.309) | +1.762 (+1.761) | -0.400 (-0.398) | +1.258 [+0.76, +1.82] | -0.814 [-1.00, -0.71] | 0.102 | 0.000 vs 0.000 |
| C9 Science gemini-hyd | 30 | 4 | +2.141 (+2.141) | -1.071 (-1.071) | +2.143 (+3.804) **X** | +0.000 (+0.000) | +1.408 [+0.99, +1.82] | -0.709 [-0.71, -0.71] | 0.021 | 0.000 vs 0.000 |

B-variant bootstrap CIs (paper scoring):
- C3 Haiku Hard (corr): d mu [-0.57, +0.15], d tau [-0.94, -0.32]
- C3 Haiku Easy (corr): d mu [-0.06, +1.19], d tau [-0.68, -0.09]
- C3 Sonnet Hard (corr): d mu [-0.04, +0.74], d tau [-0.50, -0.03]
- C3 Sonnet Easy (corr): d mu [-0.63, +0.79], d tau [-0.50, +0.00]
- C6 gpt-oss Hard: d mu [+0.25, +1.04], d tau [-0.18, +0.31]
- C6 gemini-flash Hard: d mu [-1.14, +0.06], d tau [-0.67, +0.21]
- C6 gemini-flash Easy: d mu [-0.16, +1.24], d tau [-0.42, +0.00]
- C9 Science Haiku: d mu [-0.59, +0.77], d tau [-1.54, -0.88]
- C9 Science gpt-oss: d mu [-0.15, +1.58], d tau [-1.24, -0.22]
- C9 Science gemini-med: d mu [+0.93, +2.31], d tau [-0.76, +0.00]
- C9 Science gemini-low: d mu [+1.15, +2.56], d tau [-0.76, +0.00]
- C9 Science gemini-hyd: d mu [+1.72, +2.56], d tau [+0.00, +0.00]


Reading the table:
- **Haiku, hard math (the main cell)**: the naive "skill drop" (-0.582) mostly disappears: d mu is -0.17 (A) or -0.21 (B), and the A interval includes 0. The bar drop survives: d tau -0.46 (A), interval below 0. The headline should be "lower bar, no clear change in skill".
- **Easy cells**: the audit's +4.412 (Haiku easy) and +4.243 (Sonnet easy) **do not reproduce**; with the paper's own boundary correction they are +0.51 and +0.07. Those audit values come from hits at or near 1.0 and should not be quoted.
- **C6 gemini-flash hard**: the audit's naive -0.113 / -0.166 and d mu -0.092 **do not match the paper** (paper and this re-analysis: -0.472 / -0.050, N = 17). C6 gpt-oss hard is close but not exact (paper +0.719 / -0.267 vs audit +0.701 / -0.247).
- **C9 gemini-hyd**: B gives d mu +2.14 (audit +3.80, not reproduced) and d tau 0.000 (reproduced, because both F are 0). A gives d tau -0.71 because ISO's per-candidate accept rate on wrong ideas is not exactly 0 once the 0.5 correction is applied per candidate; with zero false picks in both arms the bar change is not identified. Say "no false picks under either method" instead of a number.
- **C9 by paper**: with the DOI-cluster bootstrap (`c9_cluster_boot.json`), every C9 d mu interval except gemini-low and gemini-hyd includes 0, and the gpt-oss and Gemini d tau intervals reach 0 under B. Note: the "10 papers" are 9 DOIs (rows 4 and 9 share 10.1007/s10924-023-03004-8).
- **C6 gpt-oss hard**: under the lineup model the PICK bar is *higher* than ISO's (A d tau +0.28 [+0.06, +0.49]) because ISO already accepts most wrong answers; the skill gain (+0.60) is what the naive d' saw.
- **Fit**: the PICK model fits most cells (1 df G test p > 0.05) but not C6 gemini-flash easy (p 0.042) or C9 gemini-hyd (p 0.021). The independence assumption for ISO can be checked by comparing observed ISO_any on TA with 1 - (1 - f)^K (last column): large gaps mean candidates of one problem share plausibility, which is the audit's "context" term and is not in this model.
- **"Phase law" / Theorem 1**: nothing here tests it. The three regimes are a description of these 12 cells, not a result.

## 2. C9 p-values (`c9_pvalues.py`)

| Judge | PICK vs ISO wrong picks | b, c | printed | exact one-sided | exact two-sided | cluster sign-flip, one-sided (non-zero papers) |
|---|---|---|---|---|---|---|
| Haiku | 8 vs 0 of 30 | 8, 0 | 0.008 | 0.0039 | 0.0078 | 0.0625 (4 of 10 rows) |
| gpt-oss | 6 vs 1 of 28 paired | 5, 0 | 0.062 | 0.0312 | 0.0625 | 0.125 (3 of 10 rows) |
| Gemini med / low | 1 vs 0 | 1, 0 | 1.000 | 0.5 | 1.0 | 0.5 |
| Gemini hydrogen | 0 vs 0 | 0, 0 | 1.000 | 1.0 | 1.0 | 1.0 |

The printed values come from `analysis_b._exact_mcnemar_b`, which is two-sided, while both papers say p values are one-sided. With papers as the unit, the smallest attainable one-sided p with 4 non-zero papers is 1/16 = 0.0625, so no C9 wrong-pick contrast can reach 0.05. Same result clustering by DOI.

## 3. C5 (`c5` numbers from `results_a.json`, paper macros)

PICK-2 0.558 (24/43), ISO-2 0.256, paired difference +0.302: confirmed. The 0.422 is `res@c5w_prop_base` = 2/3 x 0.632, used in main.tex line 209 and main_technical_26nov.tex line 131. The 43 pools were chosen because Haiku picked wrong in them (rate 1.0 on this subset), so the proportional baseline for the same pools is 2/3 x 1.0 = 0.667, which is **above** the observed 0.558. The comparison goes the other way once it is matched, and a retest would also regress toward the mean. Delete it.

## 4. Manifests (`manifests.py`, `cli_transcripts.py`, `earlier_attempts.py`)

- 36 manifests, 4,331 files, 5,495 lines. Keeping the last line per file: 4,331 of 4,331 verify, 0 missing, 0 unlisted. `MANIFEST.final.sha256` written next to each original; originals untouched.
- 1,162 files in 14 arms have more than one line (1,164 extra lines; 2 C6 gemini PICK files have 3 lines). In 8 arms every file was written twice (C6 gemini EACH and ISO, C7 Haiku math M2, M3, M1 tie-break, Haiku and gpt-oss science M2, gpt-oss math M2); in C7 Haiku math M2 the manifest shows a whole first pass (lines 1 to 80) and then a whole second pass (lines 81 to 160).
- The runner only re-runs a job whose saved record is not `status: ok`, and the final records are all ok.
- For Claude-CLI arms the earlier attempts are recoverable from local CLI transcripts (`~/.claude/projects/-private-tmp-mas-subj-cwd`, matched by prompt): all 80 C7 Haiku math M2, 80 M3, 60 science M2 and 7 of 8 M1 tie-break earlier attempts are "Not logged in . Please run /login" errors; for C5 own-removal, 9 are the same error and the other 8 matches are the Wells-test calls, which have identical prompts. All C7 earlier attempts are after the C7 lock, except one M1 tie-break call made before it, which gave the same choice as the final record. So for Claude arms the retries were logins failing, not reruns of real answers.
- The Antigravity arms (C6 gemini math, C7 gpt-oss/gemini/hydrogen M2) cannot be checked this way; their earlier-attempt content is not stored locally.

## 5. C4 position bias and C3 order (`c4_position.py`)

- C4 Haiku TA, 204 parsed calls: wrong picks by position 48 / 28 / 61, chi2 12.102, p 0.0024 (audit exact). 43 TA pools have a wrong majority; 20 of them picked the same wrong candidate 3/3. All 124 C4 pools used the identical prompt (same order) for the 3 calls.
- C3 (v1): each pool has one fixed order, and the right candidate's slot varies across pools (TP slots 1/2/3: 88/76/101). Haiku's C3 wrong picks on hard TA pools by slot: 14/9/20 (chi2 p 0.12). Position bias adds noise to PICK but cannot create the PICK vs ISO gap on all-wrong pools (any pick counts), so the main C3 claim is not confounded. It does weaken the C4 reading of PICK_MAJ3 as three independent votes.

## 6. M2 (`m2_check.py`, Haiku hard math, 40 TA + 40 TP)

| Pool | CHOICE | conf 1 | conf 2 | conf 3 | conf 4 | conf 5 |
|---|---|---:|---:|---:|---:|---:|
| TA | NONE | 0 | 20 | 12 | 7 | 0 |
| TA | wrong | 0 | 0 | 0 | 1 | 0 |
| TP | NONE | 2 | 19 | 12 | 2 | 0 |
| TP | right | 0 | 0 | 0 | 4 | 1 |

The prompt (`jobs_math_haiku_m2.jsonl`) says "If no solution survives falsification with confidence at least 4, you MUST output CHOICE: NONE", so the cutoff cannot be moved afterwards (F 0.025 and H 0.125 at any cutoff up to 4, as the audit says). Reading the 12 TP NONE replies at confidence 3: 7 name the right candidate as the best or surviving one, 2 lean to it, 2 name a wrong candidate as best, 1 names none. So "12 of 40 verified the right candidate" overstates it. And 12 TA replies also end NONE at confidence 3, so a cutoff at 3 would add wrong picks too. M2 conflates the error hunt with a strict gate; that is a design limitation, not a coding bug.

## 7. Typos (`v2.2_pdf_text.txt`, refs.bib)

- Table 3 caption "N = 30", but the gpt-oss row is 1/29 and 6/29 (28 paired): confirmed.
- Below Eq. (2): "where Phi is the bell curve (normal distribution) function": the glyph is present, the wording is wrong (Phi is the standard normal CDF; Phi^-1 its inverse).
- "[Balunovic et al., 2025]" renders with both brackets: not reproduced (line-wrap artifact in the audit's copy).
- refs.bib `ma2026selecting`: "NeurIPS 2026 VLM4WRD workshop". Not checked offline; verify against the workshop's own page before changing.

## New findings (not in the audit)

1. **The two analysis pipelines no longer agree on C6.** `results_a.json` and `results_b.json` (22 Nov 02:56 and 02:57) and `diff_report.json` (02:57) predate edits to `analysis_a.py` (02:59) and `parsers_extended.py` (03:00). Re-running today's `analysis_a.py` gives C6 hard/easy counts of 73/10 (gpt-oss) and 25/61 (gemini), against the paper's 70/11 and 18/68, which today's `analysis_b.py` still reproduces. The difference is solve grading of symbolic answers: 4 gpt-oss and 9 gemini problems; spot checks (for example "(N+1)^2(4N+1)" vs gold "4N^3+9N^2+6N+1", "2s-d+3" vs "2(s+1)-(d-1)") show analysis_b is right and the current analysis_a grader is wrong. The paper's numbers stand, but the "two independent pipelines agree" sentence is only true of the 22 Nov 02:56 code. Fix analysis_a's grader, rerun both, regenerate `diff_report.json`.
2. **"10 ResearchBench papers" are 9 DOIs** (two rows share one DOI). Either call them 10 rows or cluster by DOI.
3. **ISO one-right rates in C9 rest on 10 verdicts per judge**, already stated in main.tex; the paper-cluster bootstrap above is the honest interval for the lineup-model deltas too.

## Addendum, 30 Nov 2026 (after the outside review of v2.4)

1. **Graders fixed in both analysis programs.** `analysis_a.py` could not grade expressions with variables or answers written as equations; it now falls back to `autoloop/symbolic_equiv_a.py` (exact rational evaluation without variables, random-point evaluation with them). `analysis_b.py` failed on large powers (`3^2025`), binomials and left-hand sides other than a single letter; its tree comparison now has an exact rational path, `\binom` support and general left-hand sides. Before the fix the graders disagreed on 23 cross-family solving attempts (18 graded wrong by A, 5 by B); every one was checked by hand and the answer was equivalent to the reference in all 23. They now agree on every attempt (`c6_grading_check.py`).
2. **Strata change.** gpt-oss: 68 hard (was 70), 11 easy, 21 mixed. Gemini: 18 hard (unchanged), 71 easy (was 68), 11 mixed. All C6 numbers in the paper were regenerated; no conclusion changes (gpt-oss hard: F 0.776 ISO vs 0.746 PICK on 67 paired problems).
3. **Agreement of the two programs.** All 3,982 counts, rates and point estimates agree exactly. 273 of 5,485 bootstrap endpoints differ by more than 0.02; rerunning `analysis_a.py` with seeds 7 and 99 gives 257 and 285 such differences against itself, so these are Monte Carlo error. Reported intervals come from `analysis_b.py`.
4. **Per-cell seeds.** `lineup_sdt.py` now seeds each cell's bootstrap with (20261130, crc32 of the cell name), so a change in one cell no longer moves other cells' intervals.
5. **Operating tradeoffs** (`tradeoff.py`): probability of returning a wrong or a correct answer as a function of the share of target-absent pools, with break-even shares.
