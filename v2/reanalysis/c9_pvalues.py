"""C9 science: TA false-pick PICK vs ISO_any. Exact McNemar one- and two-sided,
plus exact paper-clustered sign-flip permutation tests (cluster = ResearchBench
row and, more conservatively, DOI; two rows share one DOI)."""
import itertools, json, math
import common as C

pools = C.c9_bank()
items = sorted({p["item"] for p in pools})
by = {(p["item"], p["kind"]): p for p in pools}
PAPER = {"haiku": "0.008", "gptoss": "0.062", "gemini": "1.000", "gemini_low": "1.000", "hydrogen": "1.000"}

def binom_tail(b, m):  # P(X >= b), X ~ Bin(m, 1/2)
    return sum(math.comb(m, j) for j in range(b, m + 1)) / 2 ** m

def signflip(diffs_by_cluster):
    d = [v for v in diffs_by_cluster.values() if v != 0]
    t0 = sum(diffs_by_cluster.values())
    if not d:
        return 1.0, len(diffs_by_cluster), 0
    ge = 0
    tot = 0
    for signs in itertools.product((1, -1), repeat=len(d)):
        tot += 1
        if sum(s * x for s, x in zip(signs, d)) >= t0 - 1e-12:
            ge += 1
    return ge / tot, len(diffs_by_cluster), len(d)

out = {}
for model in PAPER:
    md = C.A._load_science_model_data(C.V2, pools, model)
    rows = []
    for it in items:
        ta = by[(it, "TA")]
        pk = md["pick_map"][ta["pool"]]
        iso = [md["iso_map"][c["cid"]] for c in ta["cands"]]
        if pk is None or any(v is None for v in iso):
            continue
        rows.append({"item": it, "row": ta["row"], "doi": ta["doi"], "pick": int(pk > 0), "iso": int(any(iso))})
    b = sum(r["pick"] == 1 and r["iso"] == 0 for r in rows)
    c = sum(r["pick"] == 0 and r["iso"] == 1 for r in rows)
    m = b + c
    one = binom_tail(b, m) if m else 1.0
    two = min(1.0, 2 * min(binom_tail(b, m), binom_tail(c, m))) if m else 1.0
    res = {"n": len(rows), "pick_k": sum(r["pick"] for r in rows), "iso_k": sum(r["iso"] for r in rows),
           "b": b, "c": c, "mcnemar_one_sided": one, "mcnemar_two_sided": two, "paper_printed": PAPER[model]}
    for key in ("row", "doi"):
        cl = {}
        for r in rows:
            cl[r[key]] = cl.get(r[key], 0) + (r["pick"] - r["iso"])
        p, ncl, nz = signflip(cl)
        res[f"cluster_{key}"] = {"p_one_sided": p, "n_clusters": ncl, "nonzero_clusters": nz,
                                 "per_cluster_diff": cl}
    out[model] = res
    print(f"{model:10s} n={res['n']} PICK {res['pick_k']} vs ISO {res['iso_k']} b={b} c={c} "
          f"one={one:.4f} two={two:.4f} paper={PAPER[model]} | cluster(row) p={res['cluster_row']['p_one_sided']:.4f} "
          f"[{res['cluster_row']['nonzero_clusters']}/{res['cluster_row']['n_clusters']} nonzero] "
          f"cluster(doi) p={res['cluster_doi']['p_one_sided']:.4f}")
json.dump(out, open("c9_pvalues.json", "w"), indent=1)
