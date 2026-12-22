"""exp02: the arrow of time across the regime ladder.

For each L: take a probe time series and a spatial-neighbor pair; measure
  dTE = TE_fwd - TE_rev        (time-reversal asymmetry)
  flux = TE(i->j) - TE(j->i)   (spatial information flux)
with ordinal (permutation) symbols, plus surrogate z-scores to separate
signal from estimator bias.

Hypothesis H2: |dTE| peaks near the transition (L ~ 8pi), quiet in the
ordered and developed-chaos ends.

Outputs: results/exp02_arrow.json, results/exp02_arrow.png
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.transfer import delta_te, te, surrogate_z
from relam.asymmetry import dte, flux_asymmetry
from sims.ks import KS


def main():
    Ls = [("L4pi", 4 * np.pi), ("L8pi", 8 * np.pi), ("L16pi", 16 * np.pi), ("L32pi", 32 * np.pi)]
    out = {}
    names, dtes, fluxes, z_t = [], [], [], []
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for name, L in Ls:
        h = 0.1 if L <= 16 * np.pi else 0.05
        N = 256 if L <= 16 * np.pi else 512
        ks = KS(L=L, N=N, h=h, seed=7)
        t, field = ks.run(T=800.0, sample_every=int(1.0 / h), burn=200.0)
        probe = field[:, field.shape[1] // 2]
        i, j = field.shape[1] // 2, field.shape[1] // 2 + 1
        d = dte(probe, np.roll(probe, -1))  # probe vs its own past-shift (structure diag)
        fl = delta_te(field[:, i], field[:, j])  # spatial flux i->j
        fl_rev = delta_te(field[:, j], field[:, i])
        z = surrogate_z(probe, np.roll(probe, -1), lambda a, b: dte(a, b), n_surr=20, seed=3)
        out[name] = {"L": float(L), "dTE": d, "flux_ij": fl, "flux_ji": fl_rev,
                     "net_flux": fl - fl_rev, "dTE_z": z}
        names.append(name); dtes.append(d); fluxes.append(fl - fl_rev); z_t.append(z)
    Path("results").mkdir(exist_ok=True)
    Path("results/exp02_arrow.json").write_text(json.dumps(out, indent=2))
    ax[0].bar(names, dtes); ax[0].set_title("dTE = TE_fwd - TE_rev (probe)")
    ax[1].bar(names, fluxes); ax[1].set_title("net spatial flux TE(i->j)-TE(j->i)")
    fig.tight_layout(); fig.savefig("results/exp02_arrow.png", dpi=110)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
