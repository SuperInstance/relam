"""exp01: entropy signatures across the regime ladder.

Runs KS at L = 4pi, 8pi, 16pi, 32pi; from a probe time series and from
spatial increments computes Shannon / Renyi-2 / Tsallis-2 / Tsallis-3 on
velocity increments. Question: which statistics actually move across the
laminar->chaos ladder, and where?

Outputs: results/exp01_entropy.json, results/exp01_entropy.png
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.entropy import shannon, renyi, tsallis, increments
from sims.ks import KS


def analyze(series: np.ndarray, tau: int = 1) -> dict:
    inc = increments(series, tau)
    inc = inc[np.isfinite(inc)]
    if len(inc) < 50:
        return {k: float("nan") for k in ("shannon", "renyi2", "tsallis2", "tsallis3", "increment_std")}
    return {
        "shannon": shannon(inc),
        "renyi2": renyi(inc, alpha=2.0),
        "tsallis2": tsallis(inc, q=2.0),
        "tsallis3": tsallis(inc, q=3.0),
        "increment_std": float(inc.std()),
    }


def main():
    out = {}
    fig, axes = plt.subplots(1, 5, figsize=(22, 4))
    for col, (name, L) in enumerate(
        [("L4pi", 4 * np.pi), ("L8pi", 8 * np.pi), ("L16pi", 16 * np.pi), ("L32pi", 32 * np.pi)]
    ):
        h = 0.1 if L <= 16 * np.pi else 0.05
        N = 256 if L <= 16 * np.pi else 512
        ks = KS(L=L, N=N, h=h, seed=7)
        t, field = ks.run(T=800.0, sample_every=int(1.0 / h), burn=200.0)  # dt_sample = 1.0
        probe = field[:, field.shape[1] // 2]
        spatial = field[400]  # one snapshot profile
        rec = {
            "L": float(L),
            "energy_mean": float((field**2).mean() / 2),
            "energy_std": float((field**2).std() / 2),
            "probe_time": analyze(probe),
            "probe_spatial_increment": analyze(np.diff(spatial) * 8.0),  # rough scale match
        }
        out[name] = rec
        axes[0].plot(ks.x, field[400], label=name)
        axes[0].set_title("snapshot u(x)")
        for j, key in enumerate(["shannon", "renyi2", "tsallis2", "tsallis3"], start=1):
            axes[j].bar(name, rec["probe_time"][key])
            axes[j].set_title(f"increment {key}")
    axes[0].legend()
    fig.tight_layout()
    Path("results").mkdir(exist_ok=True)
    fig.savefig("results/exp01_entropy.png", dpi=110)
    Path("results/exp01_entropy.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
