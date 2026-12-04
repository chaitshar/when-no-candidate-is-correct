# v2: Lineups Without a Culprit

Data, code and records for "Lineups Without a Culprit: LLM Judges Select More Readily When Candidates Are Shown Together" by Chaitanya Sharma. Release tag: `v2.6`.

**Current manuscript:** `paper_conf/Lineups-Without-a-Culprit-v2.6.pdf`, source `paper_conf/main.tex`, arXiv bundle `paper_conf/arxiv_submission_conf.zip`. Every number in it comes from `paper_conf/results.tex`, `results_extra.tex` (from `results/results_b.json`) and `derived.tex` (from `reanalysis/*.json`, written by `paper_conf/make_derived.py`); figures from `paper_conf/make_figures.py`. The older plain-language manuscript in `paper/` is superseded.

**Changes in v2.6** (after Dhruv Dubey's verification of v2.5): a shared Unicode normalisation step (`autoloop/unicode_math.py`) fixes 14 cross-family solving attempts that both graders marked wrong, which moves six gpt-oss problems and one Gemini problem out of the hard stratum; the lineup-model fit now counts each distinct wrong candidate once and integrates exactly from the criterion; the paper now reports the first study's planned primary test (inconclusive), the EACH arm, all mitigation legs, a second model fit, an independence check, the three versions of the hard-stratum contrast, the self-preference planned test and the length cue in the hypothesis pools. New scripts in `reanalysis/`: `each_arm.py`, `headline_versions.py`, `iso_clustering.py`, `label_sensitivity.py`, `misc_checks.py`, `mitigation_legs.py`. They need `numpy` and `scipy` (`pip install numpy scipy`) and find the data from their own location; set `LINEUPS_V2` and `LINEUPS_V1` to override. Run them from `reanalysis/`, then `python3 paper_conf/make_derived.py` from this folder.

**Changes in v2.5** (after an outside review of v2.4): both analysis programs now have equivalence-aware graders (23 disputed solving attempts checked by hand, all equivalent to the reference), which moves two gpt-oss problems from hard to mixed and three Gemini problems from mixed to easy; all affected numbers were regenerated. The two programs now agree exactly on every count, rate and point estimate; their bootstrap intervals differ only by Monte Carlo error (see `reanalysis/REANALYSIS.md`, addendum). New: `reanalysis/tradeoff.py` (wrong and correct answers returned as a function of the share of target-absent pools). Earlier tags: `v2.0` to `v2.4`.

## Experiment codes

The letter C stands for "confirmation": a test that was planned before it was run.

| Code | What it tests | Folder |
|---|---|---|
| C3 | First study: PICK, ISO and EACH on math, two Claude judges | `../exps/c3/` |
| C4 | Same compute: three PICK calls against three ISO calls | `exps/c4_compute/` |
| C5 | Removal: take out the judge's own answer, or its first pick | `exps/c5_removal/` |
| C6 | Two judges from other companies on new math pools | `exps/c6_crossvendor/` |
| C7 | Three fixes, called M1, M2 and M3 | `exps/c7_mitigation/` |
| C8 | One Gemini judge with less thinking | `exps/c6_crossvendor/` (the `gemini_low` files) |
| C9 | Science ideas (ResearchBench) instead of math | `exps/c6_crossvendor/` (the `science` files) |

## Where things are

| Path | Contents |
|---|---|
| `paper/` | Paper source (`main.tex`), PDF, generated numbers (`results.tex`, `results_extra.tex`), references, figures, and the arXiv source bundle. `main_technical_26nov.tex` is an earlier wording of the same paper with more technical terms; its numbers are the same |
| `PREREGISTRATION_V2.md`, `MASTER_PUBLICATION_PLAN.md`, `exps/c7_mitigation/PREREG_C7.md` | Plan documents, fixed before the judge calls |
| `LOCKED.sha256`, `banks/locked_v2/LOCKED.sha256`, `exps/c7_mitigation/C7_LOCKED.sha256` | SHA-256 fingerprints of the locked files |
| `banks/locked_v2/` | Locked candidate pools and `BANK_MANIFEST.md` |
| `exps/` | Job files (the exact prompts) and raw judge replies for every experiment |
| `autoloop/` | Runner, parsers, the two analysis programs (`analysis_a.py`, `analysis_b.py`), the table generator, the data figures (`figures_svg.py`) and the explanatory diagrams (`figures_explain.py`) |
| `scripts/` | Pool builder, audit helpers, and `final_sensitivity.py` (extra checks added at the end) |
| `results/` | Outputs of both analysis programs, their value-by-value comparison, and the extra checks |
| `audit/` | Parser audit, list of differences between the two analysis programs, and a tool for a human label check (not yet done) |

## Check the locks and rebuild the numbers

Run these from this `v2/` folder with Python 3.9 or newer.

```
shasum -a 256 -c LOCKED.sha256
python3 autoloop/make_results_tex.py
python3 scripts/final_sensitivity.py
python3 autoloop/figures_svg.py
python3 autoloop/figures_explain.py
git diff --stat paper/
```

The last command should show no change in `paper/results.tex`, `paper/results_extra.tex` and the `.svg` figures. The PDF figures were made from the SVG files with a headless browser.

## Recompute everything from the raw replies

This is the full check. It reads the raw judge replies, recomputes every rate, range and test, and compares the result with the published numbers. It needs only Python 3.9 or newer (no extra packages) and takes about 30 seconds. Run it from this `v2/` folder.

```
python3 autoloop/analysis_b.py --root . --c3-root .. --out /tmp/results_check.json
python3 autoloop/diff_results.py --a results/results_b.json --b /tmp/results_check.json
```

The second command should end with `Mismatches: 0`. `analysis_a.py` is the second, separately written program:

```
python3 autoloop/analysis_a.py --root . --v1-root .. --out /tmp/results_a_check.json
python3 autoloop/diff_results.py --a /tmp/results_a_check.json --b /tmp/results_check.json
```

This should report 0 mismatches for counts, rates and point estimates. About 270 of 5,485 bootstrap endpoints differ by more than 0.02 because the programs use separate random streams; rerunning `analysis_a.py` with another `--seed` gives a similar number against itself.

## Limits to keep in mind

- The mechanism checks (C4, C5) and two of the three fixes use one judge, claude-haiku-5-5.
- The planned main test of C6 is not supported, and both C6 judges miss the planned minimum group size.
- The science test (C9) uses pools from only 10 papers.
- Labels come from automatic grading with two independent equivalence-aware graders plus AI audits; no blind human audit has been done.
- "Planned" or "preregistered" means fixed in a locally hashed file before the calls, not filed with an outside registry.
- Some files contain absolute paths from the author's computer. They are kept unchanged because the locked files must keep their fingerprints.

## Licences and sources

Math problems and candidate solutions derive from [MathArena](https://arxiv.org/abs/2505.23281) (CC BY-NC-SA 4.0), as in v1. The science pools in `banks/locked_v2/c9_science_pools.json` and the `science` job files derive from [ResearchBench](https://arxiv.org/abs/2503.21248); the paper abstracts and hypotheses in them belong to their original authors and are included here only so that the study can be checked. Please cite the original datasets.

## Use of AI

AI coding agents (Google Antigravity and Claude Code) wrote the programs, ran the experiments and analysis, and drafted the paper under rules set by the author. See the paper's "Use of AI" section.
