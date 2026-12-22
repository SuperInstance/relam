"""exp10a — the payoff RCT: pricing the second step of energy history.

Question (W7, after the MI-ladder burial): does one more step of energy
history — the sign of the energy curvature ddE, beyond the (E, dE) the
channel state already carries — predict success of the marginal quench?

Instrument history (two design burials caught pre-flight, HORIZON.md):
1. prev_bit = E_prev > 1e-2 is CONSTANT at turbulent ambient (E >> 1e-2
   always) — degenerate. The bistable band is not episodic either
   (exp10_regime_probe: no branch switching at 1e-2 noise over 60000t).
2. The curvature bit sign(ddE) varies at turbulent ambient and is exactly
   "the second step of history" the exp09 ladder tried to price.

Design: stratified randomized branch experiment. Long turbulent
trajectories (ambient nu=1, L=16pi), epochs every 4000t, each branched
into the marginal quench (NU_STAR=78, dwell 400t — straddles the
committed-collapse threshold E<1e-3 per pilot6). Strata = (E-bin x
dE-bin); within strata, success rate across the curvature bit. Pooled
effect = Mantel-Haenszel odds ratio, reported in bits (log2 OR).

Unlike the conditional-MI ladder (non-positive by theorem), a payoff lift
CAN be positive: POMDP value-of-information >= 0, strict when the bit
moves branch-conditional success.

Usage: python3 experiments/exp10a_payoff_rct.py
Writes results/exp10a_payoff_rct.json
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sims.ks import KS  # noqa: E402

L = 16 * np.pi
AMBIENT_NU = 1.0
NU_STAR = 78.0          # pilot6: E_end straddles 1e-3 at dwell 400 (marginal)
DWELL = 400.0
SUCCESS_E = 1e-3        # committed-collapse threshold (E<1e-4 never reached
                        # at dwell 400 even at nu=82 — pilot5)
WARMUP = 3000.0
EP_EVERY = 4000.0
EPOCHS_PER_SEED = 16
SEEDS = tuple(range(8))
EP_SPLIT = 1e-2

E_EDGES = (1e-4, 1e-2, 0.1, 0.5, 1.5)
D_EDGES = (-1e-3, 1e-3)


def branch(ks: KS, nu: float, dwell: float) -> dict:
    snap = ks.snapshot()
    t0 = ks.t
    ks.set_nu(nu)
    crossed, t_cross, e_end = False, None, None
    for _ in range(int(dwell / 100.0)):
        ks.step(100)
        e = ks.energy()
        e_end = e
        if not crossed and e < SUCCESS_E:
            crossed, t_cross = True, ks.t - t0
    ks.restore(snap)
    return {"success": crossed, "t_cross": t_cross, "E_end": e_end}


def mh_odds_ratio(tables):
    """tables: list of (a,b,c,d) = (bit1_succ, bit1_fail, bit0_succ, bit0_fail)."""
    num = den = 0.0
    for a, b, c, d in tables:
        n = a + b + c + d
        if n == 0:
            continue
        num += a * d / n
        den += b * c / n
    if den == 0:
        return float("inf") if num > 0 else float("nan")
    return num / den


def fisher_exact_two_sided(a, b, c, d):
    """Hypergeometric enumeration, two-sided on probability-or-more-extreme."""
    n = a + b + c + d
    r1, c1 = a + b, a + c

    def hypergeom(x):
        return (math.comb(c1, x) * math.comb(n - c1, r1 - x)) / math.comb(n, r1)

    p_obs = hypergeom(a)
    lo = max(0, r1 - (n - c1))
    hi = min(r1, c1)
    return float(sum(p for p in (hypergeom(x) for x in range(lo, hi + 1))
                     if p <= p_obs + 1e-12))


def main() -> None:
    records = []
    for seed in SEEDS:
        ks = KS(L=L, N=256, h=0.1, seed=seed)
        ks.set_nu(AMBIENT_NU)
        ks.step(int(WARMUP / ks.h))
        e_hist = [ks.energy()]
        kept = 0
        while kept < EPOCHS_PER_SEED:
            ks.step(int(EP_EVERY / ks.h))
            e_hist = (e_hist[-3:] if len(e_hist) >= 3 else e_hist) + [ks.energy()]
            if len(e_hist) < 4:
                continue
            em3, em2, em1 = e_hist[-4], e_hist[-3], e_hist[-2]
            e_now = e_hist[-1]
            if e_now < 0.1:
                continue
            e_bin = int(np.searchsorted(E_EDGES, e_now))
            d_now = (e_now - em1) / EP_EVERY
            d_prev = (em1 - em2) / EP_EVERY
            d_bin = int(np.searchsorted(D_EDGES, d_now))
            curv_bit = 1 if d_now > d_prev else 0
            r = branch(ks, NU_STAR, DWELL)
            records.append({"seed": seed, "epoch": kept, "E0": e_now,
                            "e_bin": e_bin, "d_bin": d_bin,
                            "curv_bit": curv_bit, **r})
            kept += 1
        print(f"seed {seed} done ({kept} epochs)", flush=True)

    strata = {}
    for r in records:
        strata.setdefault((r["e_bin"], r["d_bin"]), []).append(r)
    tables, table_rows = [], []
    for k in sorted(strata):
        rs = strata[k]
        a = sum(1 for r in rs if r["curv_bit"] == 1 and r["success"])
        b = sum(1 for r in rs if r["curv_bit"] == 1 and not r["success"])
        c = sum(1 for r in rs if r["curv_bit"] == 0 and r["success"])
        d = sum(1 for r in rs if r["curv_bit"] == 0 and not r["success"])
        if a + b + c + d < 8:
            continue
        p = fisher_exact_two_sided(a, b, c, d)
        tables.append((a, b, c, d))
        table_rows.append({"stratum": k, "a": a, "b": b, "c": c, "d": d,
                           "fisher_p": p,
                           "p_succ_curv1": a / (a + b),
                           "p_succ_curv0": c / (c + d)})
    or_mh = mh_odds_ratio(tables)
    bits = math.log2(or_mh) if or_mh > 0 and np.isfinite(or_mh) else None
    n_succ = sum(r["success"] for r in records)
    out = {"L": L, "ambient_nu": AMBIENT_NU, "nu_star": NU_STAR,
           "dwell": DWELL, "success_E": SUCCESS_E,
           "instrument": "curv_bit = 1[dE_now > dE_prev] (2nd history step)",
           "epochs": len(records),
           "overall_success": n_succ / max(len(records), 1),
           "stratum_tables": table_rows,
           "OR_MH": or_mh, "lift_bits_log2OR": bits,
           "records": records}
    dest = Path("/root/relam/results/exp10a_payoff_rct.json")
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(f"epochs={len(records)} overall success={n_succ}/{len(records)}")
    print(f"OR_MH={or_mh:.3f} lift={bits if bits is None else round(bits, 3)} bits")
    for t in table_rows:
        print(f"  stratum {t['stratum']}: p_curv1={t['p_succ_curv1']:.2f} "
              f"p_curv0={t['p_succ_curv0']:.2f} fisher p={t['fisher_p']:.3f}")
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
