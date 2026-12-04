"""Compound K-lineup SDT (equal-variance max rule) for every cell in the audit's 3.1.

Model. In a pool of K candidates, wrong lures have strength ~ N(0,1) and the right
candidate ~ N(mu,1), independent.
  ISO  : each candidate judged alone, accepted iff its strength > tau_ISO.
  PICK : the strongest candidate is chosen iff its strength > tau_PICK, else NONE.
PICK probabilities:
  TA (all wrong): P(pick)  = 1 - Phi(tau)^K
  TP (one right): P(right) = int_tau^inf phi(x - mu) Phi(x)^(K-1) dx
                  P(none)  = Phi(tau)^(K-1) Phi(tau - mu)
                  P(wrong) = 1 - P(right) - P(none)
Two fits per arm:
  A. "events" (maximum likelihood on the item-level events):
       PICK from TA pick/none and TP right/wrong/none (3 free probabilities,
       2 parameters, so 1 df goodness-of-fit test).
       ISO from every per-candidate verdict (wrong accept rate, right accept rate):
       closed form tau = z(1 - f_w), mu = tau - z(1 - f_r).
  B. "paper scoring" (moment matching to the numbers Eq. (2) is fed):
       PICK: F = TA pick rate, H = TP right-pick rate.
       ISO : F = ISO_any (any acceptance on TA), H = aligned hit
             (1/#accepted if the right candidate is accepted), whose model
             expectation is (1 - Phi(tau - mu)) * E[1/(1+B)], B ~ Bin(K-1, 1 - Phi(tau)).
       This is the exactly identified fit the audit's table appears to use.
Boundary counts: 0.5 pseudo-successes per binary rate on n+1 trials (the Hautus
log-linear rule the paper already uses); for the 3-outcome TP PICK events, 1/3
pseudo-count per category. Parameters are bounded to [-6, 8].
Bootstrap: 5000 problem resamples, paired across arms; seed (20261130, crc32 of the cell name) per cell.
"""
import json
import math
import sys
from functools import lru_cache

import zlib
import numpy as np
from scipy import optimize, stats

import common as C

SEED = 20261130
NBOOT = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
LO, HI = -6.0, 8.0
GRID = np.linspace(-9.0, 14.0, 4601)
DX = GRID[1] - GRID[0]
PHI_G = stats.norm.cdf(GRID)
z = stats.norm.ppf
Phi = stats.norm.cdf


_GL_X, _GL_W = np.polynomial.legendre.leggauss(160)


def p_right(mu, tau, K):
    # 4 Dec 2026 (v2.5 review 3.4): integrate from tau exactly (Gauss-Legendre on
    # [tau, max(tau, mu) + 10]) so the likelihood is smooth in tau; the earlier version
    # snapped tau to a 0.005 grid and the optimiser could stop early in the easy cells.
    hi = max(tau, mu, 0.0) + 10.0
    if hi <= tau:
        return 0.0
    x = 0.5 * (hi - tau) * _GL_X + 0.5 * (hi + tau)
    f = stats.norm.pdf(x - mu) * stats.norm.cdf(x) ** (K - 1)
    return float(0.5 * (hi - tau) * np.dot(_GL_W, f))


def p_none(mu, tau, K):
    return float(Phi(tau) ** (K - 1) * Phi(tau - mu))


def p_pick_ta(tau, K):
    return float(1.0 - Phi(tau) ** K)


# ---------------------------------------------------------------- PICK fits

@lru_cache(maxsize=None)
def fit_pick_events(n_ta, k_ta, n_r, n_w, n_n, K):
    """ML fit of (mu, tau) for PICK; returns mu, tau, G (1 df), p_gof."""
    a = 1.0 / 3.0
    kt, nt = k_ta + 0.5, n_ta + 1.0
    r, w, nn = n_r + a, n_w + a, n_n + a

    def nll(th):
        mu, tau = th
        pt = min(max(p_pick_ta(tau, K), 1e-12), 1 - 1e-12)
        pr = max(p_right(mu, tau, K), 1e-12)
        pn = max(p_none(mu, tau, K), 1e-12)
        pw = max(1.0 - pr - pn, 1e-12)
        return -(kt * math.log(pt) + (nt - kt) * math.log(1 - pt)
                 + r * math.log(pr) + w * math.log(pw) + nn * math.log(pn))

    tau0 = z(min(max(1 - kt / nt, 1e-6), 1 - 1e-6) ** (1.0 / K)) if K else 0.0
    best = None
    for mu0 in (0.0, 1.0, 2.5):
        res = optimize.minimize(nll, x0=[mu0, tau0], method="L-BFGS-B",
                                bounds=[(LO, HI), (LO, HI)])
        if best is None or res.fun < best.fun:
            best = res
    mu, tau = best.x
    # goodness of fit vs saturated (TA binary + TP trinomial), raw counts
    tot_tp = n_r + n_w + n_n
    exp = [n_ta * p_pick_ta(tau, K), n_ta * (1 - p_pick_ta(tau, K)),
           tot_tp * p_right(mu, tau, K), tot_tp * (1 - p_right(mu, tau, K) - p_none(mu, tau, K)),
           tot_tp * p_none(mu, tau, K)]
    obs = [k_ta, n_ta - k_ta, n_r, n_w, n_n]
    G = 2.0 * sum(o * math.log(o / max(e, 1e-12)) for o, e in zip(obs, exp) if o > 0)
    return float(mu), float(tau), float(G), float(stats.chi2.sf(G, 1))


@lru_cache(maxsize=None)
def fit_pick_paper(n, k_f, k_h, K):
    """Exactly identified fit to (F, H) with Hautus-adjusted rates."""
    F = (k_f + 0.5) / (n + 1.0)
    H = (k_h + 0.5) / (n + 1.0)
    tau = float(z((1.0 - F) ** (1.0 / K)))
    tau = min(max(tau, LO), HI)
    g = lambda mu: p_right(mu, tau, K) - H
    if g(LO) > 0:
        return LO, tau
    if g(HI) < 0:
        return HI, tau
    return float(optimize.brentq(g, LO, HI)), tau


# ---------------------------------------------------------------- ISO fits

@lru_cache(maxsize=None)
def fit_iso_events(n_w, k_w, n_r, k_r):
    fw = (k_w + 0.5) / (n_w + 1.0)
    fr = (k_r + 0.5) / (n_r + 1.0)
    tau = float(z(1.0 - fw))
    mu = tau - float(z(1.0 - fr))
    return min(max(mu, LO), HI), min(max(tau, LO), HI)


def _e_inv_1pb(f, m):
    # E[1/(1+B)], B ~ Bin(m, f)  =  (1 - (1-f)^(m+1)) / ((m+1) f)
    if f < 1e-12:
        return 1.0
    return (1.0 - (1.0 - f) ** (m + 1)) / ((m + 1) * f)


@lru_cache(maxsize=None)
def fit_iso_paper(n, k_any, h_sum_x1000, K):
    F = (k_any + 0.5) / (n + 1.0)
    H = (h_sum_x1000 / 1000.0 + 0.5) / (n + 1.0)
    tau = float(z((1.0 - F) ** (1.0 / K)))
    tau = min(max(tau, LO), HI)
    f = 1.0 - Phi(tau)
    c = _e_inv_1pb(f, K - 1)
    target = H / c
    if target >= 1.0:
        return HI, tau
    mu = tau - float(z(1.0 - target))
    return min(max(mu, LO), HI), tau


# ---------------------------------------------------------------- naive Eq. (2)

def hautus(h_sum, f_sum, n):
    zh = z((h_sum + 0.5) / (n + 1.0))
    zf = z((f_sum + 0.5) / (n + 1.0))
    return zh - zf, -0.5 * (zh + zf)


# ---------------------------------------------------------------- per cell

def _wu(e):
    u = e.get("iso_wrong_unique")
    return u if u is not None else list(e["iso_ta"]) + list(e["iso_tp_wrong"])


def suff(events):
    K = events[0]["K"]
    n = len(events)
    d = {
        "K": K,
        "n": n,
        # PICK
        "pk_ta": sum(e["pick_ta"] > 0 for e in events),
        "pk_r": sum(e["tp_out"] == "R" for e in events),
        "pk_w": sum(e["tp_out"] == "W" for e in events),
        "pk_n": sum(e["tp_out"] == "N" for e in events),
        # ISO per candidate: each distinct wrong candidate once (4 Dec 2026, review 3.3)
        "iw_n": sum(len(_wu(e)) for e in events),
        "iw_k": sum(sum(_wu(e)) for e in events),
        # the v2.5 count, which used the TP pool's reused wrong candidates twice
        "iw_n_dup": sum(len(e["iso_ta"]) + len(e["iso_tp_wrong"]) for e in events),
        "iw_k_dup": sum(sum(e["iso_ta"]) + sum(e["iso_tp_wrong"]) for e in events),
        "ir_n": n,
        "ir_k": sum(e["iso_tp_right"] for e in events),
        # ISO paper scoring
        "iso_any": sum(any(e["iso_ta"]) for e in events),
        "iso_h": sum((1.0 / (1 + sum(e["iso_tp_wrong"]))) if e["iso_tp_right"] else 0.0 for e in events),
    }
    return d


def fit_cell(s):
    K, n = s["K"], s["n"]
    out = {}
    mu_p, tau_p, G, pg = fit_pick_events(n, s["pk_ta"], s["pk_r"], s["pk_w"], s["pk_n"], K)
    mu_i, tau_i = fit_iso_events(s["iw_n"], s["iw_k"], s["ir_n"], s["ir_k"])
    out["A"] = {"mu_pick": mu_p, "tau_pick": tau_p, "mu_iso": mu_i, "tau_iso": tau_i,
                "d_mu": mu_p - mu_i, "d_tau": tau_p - tau_i, "pick_gof_G": G, "pick_gof_p": pg}
    mu_d, tau_d = fit_iso_events(s["iw_n_dup"], s["iw_k_dup"], s["ir_n"], s["ir_k"])
    out["A_dup"] = {"d_mu": mu_p - mu_d, "d_tau": tau_p - tau_d}
    mu_p2, tau_p2 = fit_pick_paper(n, s["pk_ta"], s["pk_r"], K)
    mu_i2, tau_i2 = fit_iso_paper(n, s["iso_any"], int(round(s["iso_h"] * 1000)), K)
    out["B"] = {"mu_pick": mu_p2, "tau_pick": tau_p2, "mu_iso": mu_i2, "tau_iso": tau_i2,
                "d_mu": mu_p2 - mu_i2, "d_tau": tau_p2 - tau_i2}
    dp_p, c_p = hautus(s["pk_r"], s["pk_ta"], n)
    dp_i, c_i = hautus(s["iso_h"], s["iso_any"], n)
    out["naive"] = {"d_dprime": dp_p - dp_i, "d_c": c_p - c_i}
    return out


def iso_independence_check(events):
    """Is ISO acceptance independent across candidates of one problem?
    Compare observed ISO_any on TA with 1 - (1 - f_w)^K implied by the per-item rate."""
    K = events[0]["K"]
    fw = sum(sum(e["iso_ta"]) for e in events) / (K * len(events))
    pred = 1 - (1 - fw) ** K
    obs = sum(any(e["iso_ta"]) for e in events) / len(events)
    # distribution of number accepted among K wrongs on TA vs Binomial(K, fw)
    counts = np.bincount([sum(e["iso_ta"]) for e in events], minlength=K + 1)
    expb = len(events) * stats.binom.pmf(np.arange(K + 1), K, fw)
    # Monte Carlo test (4 Dec 2026): under independence with the observed per-candidate rate,
    # how often is ISO_any as low as (or lower than) observed? one-sided, 20000 draws
    rng = np.random.default_rng(20261204)
    sim = (rng.random((20000, len(events), K)) < fw).any(axis=2).mean(axis=1)
    p_low = float((sim <= obs + 1e-12).mean())
    return {"f_wrong_TA": fw, "ISO_any_obs": obs, "ISO_any_pred_indep": pred, "p_clustering": p_low,
            "n_accepted_hist": counts.tolist(), "binom_expected": [round(x, 2) for x in expb]}


def boot(events, rng):
    keys = list(range(len(events)))
    res = {"A_dmu": [], "A_dtau": [], "B_dmu": [], "B_dtau": [], "Adup_dtau": []}
    for _ in range(NBOOT):
        idx = rng.integers(0, len(keys), len(keys))
        s = suff([events[i] for i in idx])
        f = fit_cell(s)
        res["A_dmu"].append(f["A"]["d_mu"])
        res["A_dtau"].append(f["A"]["d_tau"])
        res["B_dmu"].append(f["B"]["d_mu"])
        res["B_dtau"].append(f["B"]["d_tau"])
        res["Adup_dtau"].append(f["A_dup"]["d_tau"])
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in res.items()}


AUDIT = {  # audit section 3.1: naive d_dprime, d_mu, naive d_c, d_tau
    "C3 Haiku Hard (corr)": (-0.579, -0.212, -0.527, -0.609),
    "C3 Haiku Easy (corr)": (0.482, 4.412, -0.671, -0.355),
    "C3 Sonnet Hard (corr)": (0.140, 0.333, -0.433, -0.264),
    "C3 Sonnet Easy (corr)": (0.263, 4.243, -0.416, -0.233),
    "C6 gpt-oss Hard": (0.701, 0.605, -0.247, 0.073),
    "C6 gemini-flash Hard": (-0.113, -0.092, -0.166, -0.162),
    "C6 gemini-flash Easy": (0.516, 0.449, -0.482, -0.178),
    "C9 Science Haiku": (-0.483, -0.039, -1.300, -1.222),
    "C9 Science gpt-oss": (0.364, 0.639, -1.048, -0.677),
    "C9 Science gemini-med": (1.419, 1.514, -1.187, -0.398),
    "C9 Science gemini-low": (1.664, 1.761, -1.309, -0.398),
    "C9 Science gemini-hyd": (2.141, 3.804, -1.071, 0.000),
}


def blind_judge_check():
    """A judge that picks uniformly at random with prob p on every pool, K=3."""
    p, K = 0.6, 3
    F, H = p, p / K
    naive = z(H) - z(F)
    tau = z((1 - F) ** (1 / K))
    mu = optimize.brentq(lambda m: p_right(m, tau, K) - H, -6, 6)
    return {"F": F, "H": H, "naive_dprime_eq2": float(naive), "lineup_mu": float(mu)}


def main():
    rng = np.random.default_rng(SEED)
    cells = C.all_cells()
    rows = {}
    for name in AUDIT:
        ev = list(cells[name].values())
        s = suff(ev)
        f = fit_cell(s)
        # one fixed seed per cell, so a change in one cell cannot move another cell's intervals
        ci = boot(ev, np.random.default_rng([SEED, zlib.crc32(name.encode())]))
        rows[name] = {"suff": s, "fit": f, "ci95": ci, "iso_indep": iso_independence_check(ev),
                      "audit": AUDIT[name]}
        a = AUDIT[name]
        print(f"{name:24s} n={s['n']:3d} naive dd'={f['naive']['d_dprime']:+.3f} (audit {a[0]:+.3f}) "
              f"dc={f['naive']['d_c']:+.3f} (audit {a[2]:+.3f}) | "
              f"B dmu={f['B']['d_mu']:+.3f} (audit {a[1]:+.3f}) dtau={f['B']['d_tau']:+.3f} (audit {a[3]:+.3f}) | "
              f"A dmu={f['A']['d_mu']:+.3f} [{ci['A_dmu'][0]:+.2f},{ci['A_dmu'][1]:+.2f}] "
              f"dtau={f['A']['d_tau']:+.3f} [{ci['A_dtau'][0]:+.2f},{ci['A_dtau'][1]:+.2f}] "
              f"gof p={f['A']['pick_gof_p']:.3f}", flush=True)
    rows["_blind_judge"] = blind_judge_check()
    json.dump(rows, open("lineup_sdt.json", "w"), indent=1)


if __name__ == "__main__":
    main()
