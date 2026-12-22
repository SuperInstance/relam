"""figures.py — render every headline result as PNG.

Outputs results/fig_*.png. Reads only committed result JSONs.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "results"


def load(name):
    p = R / name
    return json.loads(p.read_text()) if p.exists() else None


def fig_regimes():
    ms = load("exp01_multiseed.json")
    if not ms:
        return
    tags = ["L4pi", "L8pi", "L16pi", "L32pi"]
    Ls = [4, 8, 16, 32]
    for field, fname, ylab in (
        ("probe_time", "fig_entropy_time.png", "H_time (increments, bits)"),
        ("probe_spatial_increment", "fig_entropy_space.png", "H_space (increments, bits)"),
    ):
        means, sds = [], []
        for t in tags:
            vals = [ms[f"s{s}_{t}"][field]["shannon"] for s in (11, 23, 42)]
            means.append(np.mean(vals))
            sds.append(np.std(vals))
        plt.figure(figsize=(5, 3.5))
        plt.errorbar(Ls, means, yerr=sds, marker="o", capsize=4)
        plt.axvline(8, color="gray", ls="--", alpha=0.6, label="boundary L=8π")
        plt.xscale("log", base=2)
        plt.xlabel("domain size L / π")
        plt.ylabel(ylab)
        plt.legend()
        plt.tight_layout()
        plt.savefig(R / fname, dpi=140)
        plt.close()


def fig_arrow():
    ms = load("exp01_multiseed.json")
    d2 = load("exp02_arrow.json")
    if not (ms and d2):
        return
    tags = ["L4pi", "L8pi", "L16pi", "L32pi"]
    Ls = [4, 8, 16, 32]
    dte_m = [np.mean([ms[f"s{s}_{t}"]["dTE"] for s in (11, 23, 42)]) for t in tags]
    dte_s = [np.std([ms[f"s{s}_{t}"]["dTE"] for s in (11, 23, 42)]) for t in tags]
    fig, ax1 = plt.subplots(figsize=(5.5, 3.8))
    ax1.errorbar(Ls, dte_m, yerr=dte_s, marker="o", capsize=4, color="tab:blue", label="dTE")
    ax1.set_xscale("log", base=2)
    ax1.set_xlabel("domain size L / π")
    ax1.set_ylabel("dTE (bits)", color="tab:blue")
    ax2 = ax1.twinx()
    zs = [abs(d2[t]["dTE_z"]) for t in tags]
    ax2.plot(Ls, zs, marker="s", color="tab:red", label="|z| vs surrogates")
    ax2.set_ylabel("significance |z|", color="tab:red")
    ax1.set_title("arrow of time: flat dTE, rising significance (H2 falsified as stated)")
    fig.tight_layout()
    fig.savefig(R / "fig_arrow_of_time.png", dpi=140)
    plt.close()


def fig_hysteresis():
    d = load("exp04_hysteresis.json")
    if not d:
        return
    nus_u = [r["nu"] for r in d["up"]]
    E_u = [r["E"] for r in d["up"]]
    nus_d = [r["nu"] for r in d["down"]]
    E_d = [r["E"] for r in d["down"]]
    plt.figure(figsize=(5, 3.8))
    plt.plot(nus_u, E_u, "o-", label="up-leg (ν: 1→100)")
    plt.plot(nus_d, E_d, "s-", label="down-leg (ν: 100→1)")
    plt.xscale("log")
    plt.xlabel("viscosity ν (log)")
    plt.ylabel("mean energy ⟨E⟩")
    plt.legend()
    plt.title(f"memory gap: E_recovered(ν=1) = {d['E_recovered_nu1']:.3f} vs 0.84 initial")
    plt.tight_layout()
    plt.savefig(R / "fig_hysteresis.png", dpi=140)
    plt.close()


def fig_capacity():
    d = load("exp05_capacity.json")
    if not d:
        return
    tags = ["L4pi", "L6pi", "L8pi", "L12pi", "L16pi", "L32pi"]
    Ls = [4, 6, 8, 12, 16, 32]
    caps = [d[t]["cap_tau1"] for t in tags]
    shuf = [d[t]["cap_shuffled"] for t in tags]
    plt.figure(figsize=(5, 3.5))
    plt.plot(Ls, caps, "o-", label="capacity τ=1")
    plt.plot(Ls, shuf, "x--", color="gray", label="shuffled null")
    plt.axvline(8, color="gray", ls=":", alpha=0.7, label="boundary L=8π")
    plt.yscale("log")
    plt.xlabel("domain size L / π")
    plt.ylabel("channel capacity (bits)")
    plt.legend()
    plt.title("H5: cross-domain capacity peaks at the boundary")
    plt.tight_layout()
    plt.savefig(R / "fig_capacity.png", dpi=140)
    plt.close()


def fig_qspectrum():
    d = load("exp07_qspectrum.json")
    if not d:
        return
    tags = ["L4pi", "L6pi", "L8pi", "L12pi", "L16pi", "L32pi"]
    Ls = [4, 6, 8, 12, 16, 32]
    slopes = [abs(d[t]["slope_renyi_time_q1"]) for t in tags]
    plt.figure(figsize=(5, 3.5))
    plt.plot(Ls, slopes, "o-")
    plt.axvline(8, color="gray", ls="--", alpha=0.6)
    plt.xlabel("domain size L / π")
    plt.ylabel("|dH_renyi/dq| at q=1 (time increments)")
    plt.title("q-curvature peaks at the boundary (H6 supported)")
    plt.tight_layout()
    plt.savefig(R / "fig_qspectrum.png", dpi=140)
    plt.close()


def fig_shell_te():
    d = load("exp08_shell_te.json")
    c = load("exp08b_laminar_control.json")
    if not (d and c):
        return
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharex=True)
    for ax, key in zip(axes, ("nu80", "nu40")):
        r = d[key]
        tw = r["t_windows"]
        for field, lab, col in (
            ("dTE_low", "low |k|", "tab:green"),
            ("dTE_high", "high |k|", "tab:purple"),
        ):
            ys = [np.nan if v is None else v for v in r[field]]
            ax.plot(tw, ys, ".", color=col, label=f"quench {lab}", ms=3)
        tb = c["turbulent_baseline"]["t_windows"]
        hb = [np.nan if v is None else v for v in c["turbulent_baseline"]["dTE_high"]]
        ax.plot(tb, hb, "-", color="tab:orange", alpha=0.7, label="turbulent baseline (high)")
        lb = [np.nan if v is None else v for v in c["laminar"]["dTE_high"]]
        ax.plot(tb, lb, "-", color="gray", alpha=0.7, label="laminar floor (high)")
        ax.set_title(f"ν={key[2:]} quench")
        ax.set_xlabel("t after quench")
        ax.set_ylabel("shell dTE")
        ax.set_ylim(-1.15, 0.15)
    axes[0].legend(fontsize=7)
    fig.suptitle("shell-stratified arrow relaxation: high-|k| snaps to the laminar floor, low-|k| fades slowly")
    fig.tight_layout()
    fig.savefig(R / "fig_shell_te.png", dpi=140)
    plt.close()


def main():
    fig_regimes()
    fig_arrow()
    fig_hysteresis()
    fig_capacity()
    fig_qspectrum()
    fig_shell_te()
    print("figures:", sorted(p.name for p in R.glob("fig_*.png")))


if __name__ == "__main__":
    main()
