"""Operating tradeoffs of PICK and ISO as a function of the target-absent base rate.

For a pipeline in which a fraction pi of pools contain no correct candidate, each
protocol returns a wrong answer with probability   pi * F + (1 - pi) * W
and a correct answer with probability              (1 - pi) * H,
where F is the false-selection rate on TA pools, H the hit rate on TP pools and W the
rate of selecting a wrong candidate on TP pools. ISO selects uniformly among the
candidates it accepts (scored in expectation). Intervals: 5,000 paired problem
resamples, seed (20261130, crc32 of the cell name). Added 30 Nov 2026 in response to
the outside review of v2.4 (point 5). No model calls.
"""
import json
import zlib

import numpy as np

import common as C

PIS = [0.1, 0.25, 0.5, 0.75, 0.9]
SEED = 20261130
NB = 5000


def rates(evs):
    F = {"PICK": [], "ISO": []}
    H = {"PICK": [], "ISO": []}
    W = {"PICK": [], "ISO": []}
    for e in evs:
        F["PICK"].append(1.0 if e["pick_ta"] else 0.0)
        F["ISO"].append(1.0 if any(e["iso_ta"]) else 0.0)
        H["PICK"].append(1.0 if e["tp_out"] == "R" else 0.0)
        W["PICK"].append(1.0 if e["tp_out"] == "W" else 0.0)
        k_wrong = sum(1 for v in e["iso_tp_wrong"] if v)
        k = k_wrong + (1 if e["iso_tp_right"] else 0)
        H["ISO"].append((1.0 / k) if (k and e["iso_tp_right"]) else 0.0)
        W["ISO"].append((k_wrong / k) if k else 0.0)
    return {m: (np.array(F[m]), np.array(H[m]), np.array(W[m])) for m in ("PICK", "ISO")}


def summarise(r, idx=None):
    out = {}
    for m, (f, h, w) in r.items():
        if idx is not None:
            f, h, w = f[idx], h[idx], w[idx]
        out[m] = (f.mean(), h.mean(), w.mean())
    return out


def break_even(s):
    """pi at which PICK and ISO return wrong answers equally often (None if no crossing in [0,1])."""
    (fp, _, wp), (fi, _, wi) = s["PICK"], s["ISO"]
    den = (fp - wp) - (fi - wi)
    if abs(den) < 1e-12:
        return None
    pi = (wi - wp) / den
    return pi if 0.0 <= pi <= 1.0 else None


def main():
    cells = {}
    cells.update(C.c3_cells())
    cells.update(C.c6_cells())
    res = {}
    for name, items in cells.items():
        evs = list(items.values())
        n = len(evs)
        r = rates(evs)
        s = summarise(r)
        rng = np.random.default_rng([SEED, zlib.crc32(name.encode())])
        boots = {pi: [] for pi in PIS}
        for _ in range(NB):
            idx = rng.integers(0, n, n)
            sb = summarise(r, idx)
            for pi in PIS:
                wr = {m: pi * sb[m][0] + (1 - pi) * sb[m][2] for m in sb}
                boots[pi].append(wr["PICK"] - wr["ISO"])
        rows = {}
        for pi in PIS:
            wr = {m: pi * s[m][0] + (1 - pi) * s[m][2] for m in s}
            cr = {m: (1 - pi) * s[m][1] for m in s}
            prec = {m: cr[m] / (cr[m] + wr[m]) if (cr[m] + wr[m]) > 0 else None for m in s}
            lo, hi = np.percentile(boots[pi], [2.5, 97.5])
            rows[str(pi)] = {"wrong": wr, "correct": cr, "precision": prec,
                             "wrong_diff_pick_minus_iso": wr["PICK"] - wr["ISO"],
                             "wrong_diff_ci95": [float(lo), float(hi)]}
        res[name] = {"n": n, "F": {m: s[m][0] for m in s}, "H": {m: s[m][1] for m in s},
                     "W_tp": {m: s[m][2] for m in s}, "break_even_pi": break_even(s), "by_pi": rows}
        be = res[name]["break_even_pi"]
        print(f"{name:24s} n={n:3d}  F {s['PICK'][0]:.3f}/{s['ISO'][0]:.3f}  H {s['PICK'][1]:.3f}/{s['ISO'][1]:.3f}"
              f"  W {s['PICK'][2]:.3f}/{s['ISO'][2]:.3f}  break-even pi {('%.2f' % be) if be is not None else 'none'}")
    json.dump(res, open("tradeoff.json", "w"), indent=1)


if __name__ == "__main__":
    main()
