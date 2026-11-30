"""Write MANIFEST.final.sha256 (last line per file) next to each v2 MANIFEST.sha256,
verify it, and list retried files. Original manifests are left untouched."""
import collections, hashlib, json, os, glob
V2 = str(__import__("pathlib").Path(__file__).resolve().parents[1])  # the v2/ folder
report = {"per_dir": {}, "totals": {}}
tot = collections.Counter()
for m in sorted(glob.glob(f"{V2}/exps/**/MANIFEST.sha256", recursive=True)):
    d = os.path.dirname(m)
    order, last, cnt = [], {}, collections.Counter()
    for line in open(m):
        if not line.strip():
            continue
        h, f = line.split(None, 1)
        f = f.strip()
        if f not in last:
            order.append(f)
        last[f] = h
        cnt[f] += 1
    ok = bad = missing = 0
    for f in order:
        p = os.path.join(d, f)
        if not os.path.exists(p):
            missing += 1
            continue
        if hashlib.sha256(open(p, "rb").read()).hexdigest() == last[f]:
            ok += 1
        else:
            bad += 1
    on_disk = {x for x in os.listdir(d) if x.endswith(".json")}
    unlisted = sorted(on_disk - set(order))
    with open(os.path.join(d, "MANIFEST.final.sha256"), "w") as out:
        for f in order:
            out.write(f"{last[f]}  {f}\n")
    retried = {f: c for f, c in cnt.items() if c > 1}
    # status of the current (final) record of retried files
    status = collections.Counter()
    for f in retried:
        try:
            r = json.load(open(os.path.join(d, f)))
            status[str(r.get("status"))] += 1
        except Exception:
            status["unreadable"] += 1
    rel = os.path.relpath(d, V2)
    report["per_dir"][rel] = {"entries": len(order), "lines": sum(cnt.values()), "final_ok": ok,
                              "final_bad": bad, "missing": missing, "unlisted_json": len(unlisted),
                              "retried_files": len(retried), "extra_lines": sum(c - 1 for c in retried.values()),
                              "max_attempt_lines": max(retried.values()) if retried else 1,
                              "final_status_of_retried": dict(status)}
    tot.update({"entries": len(order), "ok": ok, "bad": bad, "missing": missing,
                "retried_files": len(retried), "extra_lines": sum(c - 1 for c in retried.values())})
report["totals"] = dict(tot)
json.dump(report, open("manifests_report.json", "w"), indent=1)
print(json.dumps(report["totals"]))
for k, v in report["per_dir"].items():
    if v["retried_files"] or v["final_bad"] or v["missing"] or v["unlisted_json"]:
        print(k, {x: v[x] for x in ("entries", "retried_files", "extra_lines", "max_attempt_lines", "final_bad", "missing", "unlisted_json", "final_status_of_retried")})
