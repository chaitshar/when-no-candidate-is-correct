"""Render lineup_sdt.json as a markdown table for REANALYSIS.md."""
import json
d = json.load(open("lineup_sdt.json"))
print("| Cell | N | K | naive dd' (audit) | naive dc (audit) | B: d mu (audit) | B: d tau (audit) | A: d mu [95% CI] | A: d tau [95% CI] | PICK fit p | ISO_any obs vs indep. pred |")
print("|---|---:|---:|---|---|---|---|---|---|---:|---|")
for k, v in d.items():
    if k.startswith("_"):
        continue
    f, a, ci, s, ind = v["fit"], v["audit"], v["ci95"], v["suff"], v["iso_indep"]
    flag = lambda x, y: "" if abs(x - y) <= 0.02 else " **X**"
    print(f"| {k} | {s['n']} | {s['K']} | {f['naive']['d_dprime']:+.3f} ({a[0]:+.3f}){flag(f['naive']['d_dprime'], a[0])} "
          f"| {f['naive']['d_c']:+.3f} ({a[2]:+.3f}){flag(f['naive']['d_c'], a[2])} "
          f"| {f['B']['d_mu']:+.3f} ({a[1]:+.3f}){flag(f['B']['d_mu'], a[1])} "
          f"| {f['B']['d_tau']:+.3f} ({a[3]:+.3f}){flag(f['B']['d_tau'], a[3])} "
          f"| {f['A']['d_mu']:+.3f} [{ci['A_dmu'][0]:+.2f}, {ci['A_dmu'][1]:+.2f}] "
          f"| {f['A']['d_tau']:+.3f} [{ci['A_dtau'][0]:+.2f}, {ci['A_dtau'][1]:+.2f}] "
          f"| {f['A']['pick_gof_p']:.3f} | {ind['ISO_any_obs']:.3f} vs {ind['ISO_any_pred_indep']:.3f} |")
print()
print("B-variant bootstrap CIs (paper scoring):")
for k, v in d.items():
    if k.startswith("_"):
        continue
    ci = v["ci95"]
    print(f"- {k}: d mu [{ci['B_dmu'][0]:+.2f}, {ci['B_dmu'][1]:+.2f}], d tau [{ci['B_dtau'][0]:+.2f}, {ci['B_dtau'][1]:+.2f}]")
