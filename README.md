# When No Candidate Is Correct

**When every answer is wrong, will an AI judge still pick one?**

This repository has the code, data and papers for two studies by Chaitanya Sharma. The latest paper is **"Lineups Without a Culprit: LLM Judges Select More Readily When Candidates Are Shown Together"** ([PDF](v2/paper_conf/Lineups-Without-a-Culprit-v2.8.pdf)).

## The idea in one minute

Many AI systems work like this: the model writes several answers, and then a "judge" model picks the best one. This only works if at least one answer is right. But what happens when **all** the answers are wrong? A good judge should say "none of these".

We tested two ways to ask the judge:

![Two ways to ask the judge](v2/paper/figures/figA_two_ways.svg)

- **PICK:** show all answers together and ask the judge to pick one, or say NONE.
- **ISO:** show each answer alone and ask "is this correct?".

The idea comes from police lineups. A witness who sees all suspects together tends to pick "the closest one", even when the real culprit is not there. We wanted to know if AI judges do the same.

## What we found

**Yes, they often do.** On 56 hard math problems where every answer was wrong, the judge (claude-haiku-5-5) picked a wrong answer **62.5%** of the time with PICK. With ISO, it accepted a wrong answer only **30.4%** of the time.

We checked the obvious explanations, and none of them made the gap go away:

- **More compute?** Give both methods three calls each. PICK still picks wrong more often (63.2% vs 35.3%).
- **Does the judge just like its own answer?** Remove the judge's own answer from the pool. The gap stays (44.7% vs 18.4%).
- **Other companies' judges?** Here the answer is mixed. On math, gpt-oss did not pick more wrong answers with PICK, and the Gemini result is too small to be sure. On science questions, Claude Haiku and gpt-oss both picked more wrong answers with PICK.

![Results for every test](v2/paper/figures/figD_glance.svg)

Each row is one test. The blue dot is ISO and the orange dot is PICK. Further right means more wrong picks.

## What fixes it

We tried three fixes. The one that works best is simple: **check each answer alone first, then pick only among the answers that passed.** It removes the extra wrong picks, but it costs about three times as many calls.

![The three fixes](v2/paper/figures/figC_fixes.svg)

**Takeaway for builders:** if your system picks the best answer from several, do not assume one of them is right. Test your judge on pools where every answer is wrong.

## What is in this repository

| Folder | What it has |
|---|---|
| `v2/` | **Main study (latest paper).** Paper, locked answer pools, exact prompts, every raw judge reply, and the analysis code. Start with [`v2/README.md`](v2/README.md). |
| `v2/paper_conf/` | The paper (PDF and LaTeX source) |
| `v2/pipeline/` | Code that runs the judges, reads their replies, and computes every number |
| `v2/audit/` | Tool for checking the right/wrong labels by hand |
| `paper/` | The first paper (v1) |
| `exps/` | First-study experiments: prompts, raw replies, results |
| `banks/` | First-study answer pools, locked with a SHA-256 fingerprint |
| `harness/`, `analysis/` | First-study code: prompts, graders, and the scripts that make every number and figure |
| `data/`, `results/` | Source records for references, and first-study result files |

## Check our numbers yourself

You only need Python 3.9 or newer. No extra packages. Run this from the `v2/` folder:

```
shasum -a 256 -c LOCKED.sha256
python3 pipeline/analysis_b.py --root . --c3-root .. --out /tmp/results_check.json
python3 pipeline/diff_results.py --a results/results_b.json --b /tmp/results_check.json
```

The first line checks that the locked files were not changed after the tests were planned. The last line should end with `Mismatches: 0`. That means every rate, range and test in the paper comes out the same from the raw replies. It takes about 30 seconds.

## Limits

These are the things to keep in mind when you read the results:

- **Which judges and tasks.** The first study used two judges from one company (Anthropic) and only math problems with one final answer. The second study adds judges from two other companies and a science task, but the science task is small (10 papers).
- **Labels.** "Right" and "wrong" come from automatic grading with two separate graders. The author made one quick blind pass over 92 labels, and an AI model then rechecked them (`v2/audit/`). This found no new errors in the 56 problems behind the headline, but it is not a careful independent human audit, and it covered only 32 of those 56. The planned hard group of 90 still has 6 pools known to hold a correct answer; without them the gap is 57.1% vs 32.1%.
- **Planned tests.** "Planned" means the plan was saved and locked with a SHA-256 fingerprint before the judges were called. It was not filed with a public registry.
- **First-study history.** Some commit hashes in the first paper point to the private working repository, so you cannot check those dates from here.
- **Who&When logs.** The original logs in `exps/screens/s5_whowhen/` are not included because that dataset has no licence. Run `build.py` in that folder to rebuild them. Our labels and the judge replies are included.

## Licence and data sources

This repository is released under CC BY-NC-SA 4.0 (`LICENSE`), unless a file says otherwise. The math problems and answers come from [MathArena](https://arxiv.org/abs/2505.23281) (CC BY-NC-SA 4.0). Some first-study pools come from [PRM800K](https://github.com/openai/prm800k) and [MATH](https://github.com/hendrycks/math) (MIT). The science pools come from [ResearchBench](https://arxiv.org/abs/2503.21248). Please cite the original datasets.

AI coding tools helped write the code and run the experiments, as the paper explains in its "Use of AI Assistance" section.
