"""exp03 — Relaminarization as an information event.

Protocol (viscosity quench): develop turbulence at L=16π, nu=1, then
raise nu so that nu*k^4 - k^2 > 0 for every active mode (nu > (L/2π)²).
The turbulent field's large scales become linearly stable and drain
through the nonlinear term — the closest 1D supercritical analog of
pipe-flow relaminarization. Honest framing: KS has NO subcritical
bistability, so this measures quench-decay, not puff decay.

Variants:
  nu=80  full stabilization  -> monotone decay to laminar
  nu=40  partial             -> collapse then weak-chaotic re-growth
                               (gravest mode m=1 stays slightly unstable)
  nu=20  marginal            -> rapid collapse to low-level chaos

Measured along the decay:
  * E(t) curve (dense sampling through the event),
  * local probe u(x_q, t) — ordinal TE and time-reversal dTE on sliding
    windows through the relaminarization event (the under-instrumented
    direction the project is about),
  * forward leg for contrast: growth-rate of 1e-4 noise at several L.

Usage: python3 experiments/exp03_relaminarize.py  (writes results/exp03_relaminarize.json)
"""

import json
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.asymmetry import dte as dte_fn
from relam.transfer import te
from sims.ks import KS


def quench_run(nu: float, T_dense: float = 100.0, T_total: float = 400.0, seed: int = 7) -> dict:
    src = KS(L=16 * np.pi, N=256, h=0.1, seed=seed)
    src.step(int(400 / src.h))  # develop turbulence (t=0..400, nu=1)
    E0 = src.energy()
    src.set_nu(nu)
    n_q = 256 // 4  # local probe at quarter domain
    # sampling order is the physics: the event lives at t in (400, 410].
    # phase 1: ultra-dense (0.1t) through the collapse itself
    ts, Es, probe = [400.0], [E0], [src.u()[n_q]]
    for _ in range(100):
        src.step(1)
        ts.append(src.t)
        Es.append(src.energy())
        probe.append(src.u()[n_q])
    # phase 2: dense (0.2t) for the slow-drain shoulder, t in (410, 500]
    for _ in range(450):
        src.step(2)
        ts.append(src.t)
        Es.append(src.energy())
        probe.append(src.u()[n_q])
    # phase 3: sparse tail to T_total
    for _ in range(int((T_total - 100.0) / 5.0)):
        src.step(int(5.0 / src.h))
        ts.append(src.t)
        Es.append(src.energy())
        probe.append(src.u()[n_q])
    E_final = Es[-1]
    E_arr = np.array(Es)
    E_floor = max(E_arr[-10:].mean(), 1e-12)
    # time for E to fall below 1/e of the way to the floor
    thresh = E_floor + (E0 - E_floor) / np.e
    mask = E_arr < thresh
    tau = float(np.array(ts)[mask][0] - 400.0) if mask.any() else float("inf")
    # arrow through the event on sliding windows of the local probe
    p = np.array(probe)
    arrow = []
    W, stride = 120, 50  # 12 and 5 time units on the 0.1t grid
    for s in range(0, len(p) - W + 1, stride):
        seg = p[s: s + W]
        if np.std(seg) < 1e-12:
            arrow.append({"t_mid": ts[s + W // 2] - 400.0, "dTE": 0.0, "TE_fwd": 0.0})
            continue
        x = seg[:-1]
        y = seg[1:]
        arrow.append({
            "t_mid": ts[s + W // 2] - 400.0,
            "dTE": float(dte_fn(x, y, kind="ordinal")),
            "TE_fwd": float(te(x, y, kind="ordinal")),
        })
    # collapse-phase zoom: shortest windows through phase 1 only
    cp = np.array(probe[:101])
    ct = ts[:101]
    collapse_arrow = []
    Wc, sc = 60, 10  # 6 and 1 time units
    for s in range(0, len(cp) - Wc + 1, sc):
        seg = cp[s: s + Wc]
        if np.std(seg) < 1e-12:
            continue
        collapse_arrow.append({
            "t_mid": ct[s + Wc // 2] - 400.0,
            "dTE": float(dte_fn(seg[:-1], seg[1:], kind="ordinal")),
            "TE_fwd": float(te(seg[:-1], seg[1:], kind="ordinal")),
        })
    return {
        "nu": nu, "E0": E0, "E_final": E_final, "tau_decay": tau,
        "E_series": {"t": [round(t - 400.0, 3) for t in ts], "E": Es},
        "arrow_series": arrow,
        "collapse_arrow": collapse_arrow,
        "relaminarized": bool(E_final < 0.5 * E0),
    }


def growth_run(L: float, seed: int = 3) -> dict:
    ks = KS(L=L, N=256, h=0.1, seed=seed)
    rng = np.random.default_rng(seed)
    ks.v = np.fft.fft(1e-4 * rng.standard_normal(256))
    ks.v[0] = 0.0
    ts, Es = [0.0], [ks.energy()]
    for _ in range(80):  # to t=400
        ks.step(int(5 / ks.h))
        ts.append(ks.t)
        Es.append(ks.energy())
    E = np.array(Es)
    late = float(np.median(E[-10:]))
    half = 0.5 * late
    t2 = next((t for t, e in zip(ts, E) if t > 10.0 and e >= half), 400.0)
    m = (np.array(ts) >= 10.0) & (np.array(ts) <= t2)
    rate = float(np.polyfit(np.array(ts)[m], np.log(E[m]), 1)[0]) if m.sum() >= 3 and np.all(E[m] > 0) else 0.0
    return {"L": L, "growth_rate": rate, "E_end": late}


def main() -> None:
    quenches = []
    for nu in [80.0, 40.0, 20.0]:
        try:
            quenches.append(quench_run(nu))
        except Exception as exc:  # noqa: BLE001 — record, don't die
            quenches.append({"nu": nu, "error": repr(exc)})
    growths = []
    for L in [6 * np.pi, 8 * np.pi, 10 * np.pi, 12 * np.pi]:
        try:
            growths.append(growth_run(L))
        except Exception as exc:  # noqa: BLE001
            growths.append({"L": L, "error": repr(exc)})
    out = {
        "note": (
            "Viscosity-quench relaminarization of KS turbulence (L=16π): nu>64 "
            "stabilizes every mode; nu=40 leaves mode m=1 weakly unstable "
            "(collapse then weak-chaotic regrowth); nu=20 marginal. KS is "
            "supercritical — this is quench-decay, not pipe-puff decay."
        ),
        "quenches": [
            {k: v for k, v in q.items() if k not in ("E_series", "arrow_series")}
            for q in quenches
        ],
        "growths": growths,
        "arrow_detail": {f"nu{q['nu']:.0f}": q.get("arrow_series") for q in quenches},
        "collapse_arrow_detail": {f"nu{q['nu']:.0f}": q.get("collapse_arrow") for q in quenches},
    }
    dest = Path(__file__).resolve().parent.parent / "results" / "exp03_relaminarize.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2, default=float))
    for q in quenches:
        if "E_series" in q:
            (dest.parent / f"exp03_Eseries_nu{q['nu']:.0f}.json").write_text(
                json.dumps(q["E_series"], default=float)
            )
    print(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    main()
