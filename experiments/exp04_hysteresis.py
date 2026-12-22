"""exp04 — Hysteresis / memory-gap protocol (from the idea doc).

Ramp viscosity up through the relaminarization threshold, then back down,
holding at each step. If the forward and backward E(nu) curves differ, the
system retains a memory of its history inside the (alleged) overlap region —
the "memory gap" of the transition channel. In a strictly supercritical
system like KS the overlap should be empty (single attractor per parameter);
any measured gap is an estimator artifact or a slow-timescale remnant, and
we say which.

Usage: python3 experiments/exp04_hysteresis.py  (writes results/exp04_hysteresis.json)
"""

import json
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sims.ks import KS


def ramp(ks: KS, nus: list[float], hold: float = 50.0) -> list[dict]:
    out = []
    for nu in nus:
        ks.set_nu(nu)
        ks.step(int(hold / ks.h))
        e = float(np.mean([ks.energy() for _ in range(5)]))
        out.append({"nu": nu, "E": e, "t": ks.t})
    return out


def main() -> None:
    ks = KS(L=16 * np.pi, N=256, h=0.1, seed=7)
    ks.step(int(400 / ks.h))  # turbulent steady state, nu=1
    up_nus = [1.0]
    while up_nus[-1] < 100.0:
        up_nus.append(round(up_nus[-1] * 1.5, 4))
    up_nus.append(100.0)
    up = ramp(ks, up_nus)
    down_nus = list(reversed(up_nus))
    down = ramp(ks, down_nus)
    # recovered turbulence check
    ks.set_nu(1.0)
    ks.step(int(200 / ks.h))
    E_recovered = ks.energy()

    # overlap analysis
    up_E = {r["nu"]: r["E"] for r in up}
    gap = []
    for r in down:
        u = up_E.get(r["nu"])
        if u is not None:
            gap.append({"nu": r["nu"], "E_up": u, "E_down": r["E"], "diff": r["E"] - u})
    out = {
        "note": (
            "nu ramped 1->100->1 at L=16π (50t holds). KS is supercritical: "
            "expect E_up == E_down at equal nu except during slow transient "
            "tails. A nonzero diff is the measured memory gap."
        ),
        "up": up,
        "down": down,
        "gap": gap,
        "E_recovered_nu1": E_recovered,
    }
    dest = Path(__file__).resolve().parent.parent / "results" / "exp04_hysteresis.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    main()
