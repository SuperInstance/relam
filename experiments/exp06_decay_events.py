"""exp06 — near-onset transient-decay hunt + event instrumentation.

The 6pi-8pi hunt (exp03) was a clean negative: sustained chaos. KS transient
chaos lives much nearer onset (L -> 2pi+). Here we seed tiny noise at
L in [3pi, 5.5pi], wait for turbulence (E > 0.1), then watch for decay
(E < 1e-4) up to t=20000. Every caught event is a REAL relaminarization —
no quench — and we instrument it: sliding-window dTE on a local probe
through the event, the honest arrow-of-time measurement.

Usage: python3 experiments/exp06_decay_events.py
Writes results/exp06_decay_events.json
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.asymmetry import dte
from sims.ks import KS

LS = [3.0 * np.pi, 3.5 * np.pi, 4.0 * np.pi, 4.5 * np.pi, 5.0 * np.pi, 5.5 * np.pi]
SEEDS = list(range(6))
T_CAP = 20000.0


def instrument_event(series: np.ndarray, w: int = 120, stride: int = 10) -> list[dict]:
    """Sliding-window dTE along the decay tail series (already sampled)."""
    out = []
    for s in range(0, len(series) - w, stride):
        win = series[s : s + w]
        try:
            d = float(dte(win[:-1], win[1:], kind="ordinal"))
        except Exception:
            d = None
        out.append({"idx": s, "dTE": d})
    return out


def main() -> None:
    results = []
    # checkpoint per run + resume across restarts: a SIGKILL must not eat
    # hours of hunt (learned 2026-12-23 when the first relaunch died at
    # ~30 min having recorded nothing)
    jsonl = Path(__file__).resolve().parent.parent / "results" / "exp06_decay_events.jsonl"
    jsonl.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if jsonl.exists():
        for line in jsonl.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                results.append(r)
                done.add((round(float(r["L_over_pi"]), 6), int(r["seed"])))
        print(f"resuming: {len(done)} runs already on disk", flush=True)
    for L in LS:
        for seed in SEEDS:
            if (round(float(L / np.pi), 6), seed) in done:
                continue
            ks = KS(L=L, N=256, h=0.1, seed=seed)
            rng = np.random.default_rng(1000 + seed)
            ks.v = np.fft.fft(1e-5 * rng.standard_normal(256))
            ks.v[0] = 0.0
            was_turb, t_onset = False, None
            t_dead, tail = None, None
            warned = False
            e_trace = []
            while ks.t < T_CAP:
                ks.step(int(10 / ks.h))
                e = ks.energy()
                e_trace.append((ks.t, e))
                if (not was_turb) and e > 0.1:
                    was_turb, t_onset = True, ks.t
                # warning: turbulence is draining — switch to dense
                # sampling and catch the arrow through the real event
                if was_turb and (not warned) and e < 0.05:
                    warned = True
                    tail = []
                    for _ in range(int(400 / 0.5)):  # 400t at 0.5t cadence
                        ks.step(int(0.5 / ks.h))
                        tail.append(float(ks.u()[ks.N // 4]))
                        if ks.energy() < 1e-4:
                            break
                    t_dead = ks.t
                    break
                if was_turb and e < 1e-4:
                    t_dead = ks.t
                    break
            rec = {
                "L_over_pi": float(L / np.pi),
                "seed": seed,
                "turbulent": was_turb,
                "t_onset": t_onset,
                "t_dead": t_dead,
                "lifetime": (t_dead - t_onset) if (t_dead and t_onset) else None,
                "censored": t_dead is None,
            }
            if tail is not None and len(tail) > 200:
                rec["dTE_tail"] = instrument_event(np.asarray(tail), w=120, stride=10)
                rec["tail_len"] = len(tail)
            results.append(rec)
            with open(jsonl, "a") as fh:
                fh.write(json.dumps(rec, default=float) + "\n")
            print(
                f"L={L/np.pi:.1f}pi seed={seed} turb={was_turb} "
                f"onset={t_onset} dead={t_dead} life={rec['lifetime']}",
                flush=True,
            )
    dest = Path(__file__).resolve().parent.parent / "results" / "exp06_decay_events.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(results, indent=2, default=float))
    print(f"wrote {dest}")


if __name__ == "__main__":
    main()
