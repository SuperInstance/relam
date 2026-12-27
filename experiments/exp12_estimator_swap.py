"""exp12 — estimator swap: do the exp05 / exp04 headlines survive
bias-corrected estimators and permutation tests?

Motivation: an external lesson (infomeasure-rs, arXiv:2610.27951) is that
plug-in entropy/MI estimators carry finite-sample bias that grows with
alphabet size and shrinks with N. relam's own README admits its numbers
are plug-in and "will move as estimators improve". This experiment moves
them, on purpose, and reports what happens.

Design — ONLY the estimator changes; the simulation pipelines are the
originals, verbatim:

exp05 part (capacity peak):
  * Same KS runs as exp05 (seed=5, same L ladder, same run/burn/sample,
    same fixed-width robust binning, BINS=5, TAUS=(1,5,20)), regenerated
    here because the raw time series were never saved — only the JSON
    summaries were. Reproduction is checked against
    results/exp05_capacity.json and the deltas are recorded in the output.
  * For every (L, tau): plug-in capacity (Arimoto-Blahut on the plug-in
    channel matrix, as before) alongside
      - MI plug-in at the empirical input prior,
      - MI Miller-Madow (bias (Kxy-Kx-Ky+1)/(2N ln2) bits, support counts),
      - MI jackknife (exact leave-one-out, aggregated over distinct pairs),
      - MI shrinkage (Hausser-Strimmer shrinkage of the joint toward
        uniform),
      - capacity jackknife (delete-20-blocks jackknife of the AB value),
      - capacity shrinkage (channel rows shrunk toward the output
        marginal — the independence channel — with the HS lambda, then AB),
      - capacity permutation-centred (plug-in C minus the mean plug-in C
        under label permutation: the permutation mean IS an estimate of
        the finite-sample bias floor of this estimator at this N).
  * Permutation test: >=200 permutations of the sink symbol sequence
    (destroys x->y pairing, keeps both marginals), plug-in capacity each
    time; p = (1 + #{C_perm >= C_obs}) / (1 + n_perm).

exp04 part (hysteresis gap):
  * E(nu) is not an entropy; there is no plug-in bias to correct. The
    estimator weakness in exp04 is different and worse: the "mean of 5
    energy() calls" in the original ramp is a mean of 5 IDENTICAL calls
    on one frozen state — i.e. a single instantaneous snapshot per
    (nu, direction), with zero within-branch variance, from ONE seed.
  * Step 1: reproduce seed=7 exactly at hold=50 (vs exp04_hysteresis.json)
    and hold=200 (vs exp04_ramprate.json, pipeline recovered from
    bin/night_tick.sh). Deltas recorded.
  * Step 2: multi-seed replication (16 seeds incl. 7) at hold=50 and
    hold=200. The trajectory is untouched; at the end of each hold we
    record BOTH the original snapshot estimator AND a time-averaged
    estimator (mean E over the final 10t of the hold, sampled every 1t).
    energy() does not mutate state, so both estimators read the same run.
  * Resampling test: per-nu and global sign-flip (label-swap) permutation
    tests on the up/down diffs across seeds (10,000 flips, seeded):
    under no-direction-effect, swapping the up/down labels within a
    (seed, nu) pair is exchangeable, so diffs are symmetric about 0.
  * Rate check: is the hold=200 gap smaller than the hold=50 gap
    (paired across seeds)? A true equilibrium gap survives longer holds;
    a slow-transient / snapshot artifact shrinks and/or flips sign.

Usage: python3 experiments/exp12_estimator_swap.py
Writes results/exp12_estimator_swap.json   (pure numpy + stdlib)
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from relam.capacity import channel_matrix, arimoto_blahut
from sims.ks import KS

ROOT = Path(__file__).resolve().parent.parent
LN2 = np.log(2.0)

# ---------------------------------------------------------------- exp05 part
BINS = 5
TAUS = (1, 5, 20)
LS = {
    "L4pi": (4 * np.pi, 256),
    "L6pi": (6 * np.pi, 256),
    "L8pi": (8 * np.pi, 256),
    "L12pi": (12 * np.pi, 256),
    "L16pi": (16 * np.pi, 256),
    "L32pi": (32 * np.pi, 512),
}
N_PERM = 250
PERM_SEED = 20261227
N_BLOCKS_JK = 20


def symbols_from_probe(f: np.ndarray, bins: int = BINS) -> np.ndarray:
    """Verbatim from exp05_capacity.py (fixed-width robust bins)."""
    x = np.asarray(f, dtype=float)
    med = np.median(x)
    mad = np.median(np.abs(x - med)) * 1.4826
    half = 5.0 * (mad if mad > 0 else (x.std() or 1.0))
    edges = np.linspace(med - half, med + half, bins + 1)
    idx = np.searchsorted(edges, x) - 1
    return np.clip(idx, 0, bins - 1)


def counts_matrix(xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """Joint counts on the observed alphabets (same support channel_matrix uses)."""
    ux, xi = np.unique(xs, return_inverse=True)
    uy, yi = np.unique(ys, return_inverse=True)
    C = np.zeros((len(ux), len(uy)))
    np.add.at(C, (xi, yi), 1.0)
    return C


def mi_from_counts(C: np.ndarray) -> float:
    n = C.sum()
    pj = C / n
    px = pj.sum(axis=1, keepdims=True)
    py = pj.sum(axis=0, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = pj * np.log2(pj / (px @ py))
    return float(np.nansum(terms))


def mi_miller_madow(C: np.ndarray) -> float:
    n = C.sum()
    kx = int((C.sum(axis=1) > 0).sum())
    ky = int((C.sum(axis=0) > 0).sum())
    kxy = int((C > 0).sum())
    return mi_from_counts(C) - (kxy - kx - ky + 1) / (2.0 * n * LN2)


def mi_jackknife(xs: np.ndarray, ys: np.ndarray, C: np.ndarray) -> float:
    """Exact leave-one-out jackknife of plug-in MI, aggregated by pair type."""
    n = int(C.sum())
    theta = mi_from_counts(C)
    loo_sum = 0.0
    ux, xi = np.unique(xs, return_inverse=True)
    uy, yi = np.unique(ys, return_inverse=True)
    pair_id = xi * len(uy) + yi
    ids, w = np.unique(pair_id, return_counts=True)
    for pid, wi in zip(ids, w):
        i, j = divmod(int(pid), len(uy))
        C2 = C.copy()
        C2[i, j] -= 1.0
        loo_sum += wi * mi_from_counts(C2)
    theta_loo_mean = loo_sum / n
    return float(n * theta - (n - 1) * theta_loo_mean)


def hs_lambda(counts_flat: np.ndarray, target: np.ndarray) -> float:
    """Hausser-Strimmer shrinkage intensity toward `target` (probabilities)."""
    n = counts_flat.sum()
    p = counts_flat / n
    num = 1.0 - np.sum(p**2)
    den = (n - 1.0) * np.sum((target - p) ** 2)
    if den <= 0:
        return 0.0
    return float(min(1.0, max(0.0, num / den)))


def mi_shrinkage(C: np.ndarray) -> tuple[float, float]:
    flat = C.ravel()
    k = flat.size
    target = np.full(k, 1.0 / k)
    lam = hs_lambda(flat, target)
    p = flat / flat.sum()
    p_shrunk = lam * target + (1.0 - lam) * p
    pj = p_shrunk.reshape(C.shape)
    px = pj.sum(axis=1, keepdims=True)
    py = pj.sum(axis=0, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        mi = float(np.nansum(pj * np.log2(pj / (px @ py))))
    return mi, lam


def capacity_from_counts(C: np.ndarray) -> float:
    P = C / (C.sum(axis=1, keepdims=True) + 1e-300)
    return float(arimoto_blahut(P, tol=1e-10, iters=2000)[0])


def capacity_shrinkage(C: np.ndarray) -> tuple[float, float]:
    """Shrink the joint toward independence (HS lambda), rebuild channel, AB."""
    flat = C.ravel()
    pj = (C / C.sum()).ravel()
    px = (C / C.sum()).sum(axis=1)
    py = (C / C.sum()).sum(axis=0)
    target = np.outer(px, py).ravel()
    lam = hs_lambda(flat, target)
    pj_s = (lam * target + (1.0 - lam) * pj).reshape(C.shape)
    P = pj_s / (pj_s.sum(axis=1, keepdims=True) + 1e-300)
    return float(arimoto_blahut(P, tol=1e-10, iters=2000)[0]), lam


def capacity_block_jackknife(xs: np.ndarray, ys: np.ndarray, C: np.ndarray,
                             n_blocks: int = N_BLOCKS_JK) -> float:
    n = len(xs)
    theta = capacity_from_counts(C)
    blocks = np.array_split(np.arange(n), n_blocks)
    loo = []
    for blk in blocks:
        keep = np.ones(n, dtype=bool)
        keep[blk] = False
        loo.append(capacity_from_counts(counts_matrix(xs[keep], ys[keep])))
    g = len(loo)
    return float(g * theta - (g - 1) * np.mean(loo))


def exp05_part(old: dict) -> dict:
    rng = np.random.default_rng(PERM_SEED)
    out = {}
    for tag, (L, N) in LS.items():
        ks = KS(L=L, N=N, h=0.1, seed=5)
        _, F = ks.run(600, sample_every=int(1.0 / ks.h), burn=200)
        a = symbols_from_probe(F[:, N // 4])
        b = symbols_from_probe(F[:, 3 * N // 4])
        rec = {"L": float(L), "n_samples": int(len(a)), "taus": {}}
        for tau in TAUS:
            xs, ys = a[:-tau], b[tau:]
            C = counts_matrix(xs, ys)
            cap_plugin = float(arimoto_blahut(channel_matrix(xs, ys, bins=BINS),
                                              tol=1e-10, iters=2000)[0])
            mi_s, lam_mi = mi_shrinkage(C)
            cap_s, lam_cap = capacity_shrinkage(C)
            # permutation distribution of the plug-in capacity itself
            perm_caps = np.empty(N_PERM)
            for i in range(N_PERM):
                yp = rng.permutation(ys)
                perm_caps[i] = capacity_from_counts(counts_matrix(xs, yp))
            p_val = float((1 + np.sum(perm_caps >= cap_plugin)) / (1 + N_PERM))
            rec["taus"][f"tau{tau}"] = {
                "n_pairs": int(len(xs)),
                "cap_plugin_bits": cap_plugin,
                "cap_plugin_saved_exp05": float(old[tag][f"cap_tau{tau}"]),
                "cap_reproduction_delta": cap_plugin - float(old[tag][f"cap_tau{tau}"]),
                "mi_plugin_bits": mi_from_counts(C),
                "mi_miller_madow_bits": mi_miller_madow(C),
                "mi_jackknife_bits": mi_jackknife(xs, ys, C),
                "mi_shrinkage_bits": mi_s,
                "mi_shrinkage_lambda": lam_mi,
                "cap_jackknife_block_bits": capacity_block_jackknife(xs, ys, C),
                "cap_shrinkage_bits": cap_s,
                "cap_shrinkage_lambda": lam_cap,
                "cap_permutation_mean_bits": float(perm_caps.mean()),
                "cap_permutation_sd_bits": float(perm_caps.std()),
                "cap_permutation_centred_bits": cap_plugin - float(perm_caps.mean()),
                "permutation_p": p_val,
                "n_permutations": N_PERM,
            }
        out[tag] = rec
        t1 = rec["taus"]["tau1"]
        print(f"exp05 {tag}: cap {t1['cap_plugin_bits']:.4f} -> JK "
              f"{t1['cap_jackknife_block_bits']:.4f} / shrink {t1['cap_shrinkage_bits']:.4f} "
              f"/ perm-centred {t1['cap_permutation_centred_bits']:.4f}; "
              f"perm p={t1['permutation_p']:.4f}", flush=True)
    return out


# ---------------------------------------------------------------- exp04 part
UP_NUS = [1.0]
while UP_NUS[-1] < 100.0:
    UP_NUS.append(round(UP_NUS[-1] * 1.5, 4))
UP_NUS.append(100.0)

FLIPS = 10_000
FLIP_SEED = 20261227
SEEDS = [7] + list(range(100, 115))  # 16 seeds, incl. the original


def ramp_dual(ks: KS, nus: list[float], hold: float) -> list[dict]:
    """Original ramp, plus a time-averaged E over the last 10t of each hold.

    The stepping schedule is identical to exp04's ramp (set_nu, then
    int(hold/h) steps). energy() is read-only, so interleaving extra
    energy() reads during the final 10t does not change the trajectory:
    the snapshot value recorded here is exactly the original estimator.
    """
    out = []
    tail_steps = int(10.0 / ks.h)
    sample_every = int(1.0 / ks.h)
    for nu in nus:
        ks.set_nu(nu)
        total = int(hold / ks.h)
        tail = []
        for i in range(total):
            ks.step()
            if i >= total - tail_steps and (i % sample_every == 0):
                tail.append(ks.energy())
        e_snap = float(np.mean([ks.energy() for _ in range(5)]))  # original: 5 identical calls
        out.append({"nu": nu, "E_snapshot": e_snap,
                    "E_mean_tail10": float(np.mean(tail)) if tail else e_snap})
    return out


def signflip_p(diffs: np.ndarray, rng: np.random.Generator) -> float:
    """Two-sided sign-flip permutation p for mean(diffs) == 0."""
    diffs = np.asarray(diffs, dtype=float)
    obs = abs(diffs.mean())
    signs = rng.choice([-1.0, 1.0], size=(FLIPS, diffs.size))
    null = np.abs(signs @ diffs) / diffs.size
    return float((1 + np.sum(null >= obs)) / (1 + FLIPS))


def summarise_gap(runs: list[dict], key: str) -> dict:
    """runs: per-seed {'up': [...], 'down': [...]} with E under `key`."""
    rng = np.random.default_rng(FLIP_SEED)
    # down lists are in reversed-nu order; align by matching nu
    per_nu = []
    for idx, nu in enumerate(UP_NUS):
        diffs = []
        for r in runs:
            up_e = r["up"][idx][key]
            down_e = next(d[key] for d in r["down"] if d["nu"] == nu)
            diffs.append(down_e - up_e)
        diffs = np.array(diffs)
        per_nu.append({"nu": nu, "mean_diff": float(diffs.mean()),
                       "sd_diff": float(diffs.std(ddof=1)) if len(diffs) > 1 else 0.0,
                       "frac_positive": float(np.mean(diffs > 0)),
                       "signflip_p": signflip_p(diffs, rng)})
    seed_signed_mean = np.array([
        np.mean([next(d[key] for d in r["down"] if d["nu"] == nu) - r["up"][i][key]
                 for i, nu in enumerate(UP_NUS)]) for r in runs])
    seed_mean_abs = np.array([
        np.mean([abs(next(d[key] for d in r["down"] if d["nu"] == nu) - r["up"][i][key])
                 for i, nu in enumerate(UP_NUS)]) for r in runs])
    nu1 = per_nu[0]
    return {
        "estimator": key,
        "per_nu": per_nu,
        "global_signed_mean_diff": float(seed_signed_mean.mean()),
        "global_signflip_p_on_seed_signed_means": signflip_p(seed_signed_mean, rng),
        "mean_abs_diff_across_nu_and_seeds": float(seed_mean_abs.mean()),
        "nu1_mean_diff": nu1["mean_diff"],
        "nu1_signflip_p": nu1["signflip_p"],
        "nu1_frac_positive": nu1["frac_positive"],
    }


def exp04_part(old50: dict, old200: dict) -> dict:
    out = {}
    # --- step 1: exact reproduction, seed 7, both holds
    repro = {}
    for hold, old, name in ((50.0, old50, "hold50"), (200.0, old200["hold200"], "hold200")):
        ks = KS(L=16 * np.pi, N=256, h=0.1, seed=7)
        ks.step(int(400 / ks.h))
        up = ramp_dual(ks, UP_NUS, hold)
        down = ramp_dual(ks, list(reversed(UP_NUS)), hold)
        def max_delta(new, old_list, k="E_snapshot"):
            return max(abs(n[k] - o["E"]) for n, o in zip(new, old_list))
        repro[name] = {
            "max_abs_delta_up_vs_saved": max_delta(up, old["up"]),
            "max_abs_delta_down_vs_saved": max_delta(down, old["down"]),
        }
        print(f"exp04 repro {name}: max|delta| up={repro[name]['max_abs_delta_up_vs_saved']:.3e} "
              f"down={repro[name]['max_abs_delta_down_vs_saved']:.3e}", flush=True)
    out["reproduction_seed7"] = repro

    # --- step 2: multi-seed replication at both holds
    for hold, name in ((50.0, "hold50"), (200.0, "hold200")):
        runs = []
        for seed in SEEDS:
            ks = KS(L=16 * np.pi, N=256, h=0.1, seed=seed)
            ks.step(int(400 / ks.h))
            up = ramp_dual(ks, UP_NUS, hold)
            down = ramp_dual(ks, list(reversed(UP_NUS)), hold)
            runs.append({"seed": seed, "up": up, "down": down})
        out[name] = {
            "seeds": SEEDS,
            "snapshot": summarise_gap(runs, "E_snapshot"),
            "mean_tail10": summarise_gap(runs, "E_mean_tail10"),
            "per_seed_mean_abs_diff_snapshot": [
                float(np.mean([abs(next(d["E_snapshot"] for d in r["down"] if d["nu"] == nu)
                                   - r["up"][i]["E_snapshot"])
                               for i, nu in enumerate(UP_NUS)])) for r in runs],
            "per_seed_mean_abs_diff_mean_tail10": [
                float(np.mean([abs(next(d["E_mean_tail10"] for d in r["down"] if d["nu"] == nu)
                                   - r["up"][i]["E_mean_tail10"])
                               for i, nu in enumerate(UP_NUS)])) for r in runs],
        }
        s = out[name]["snapshot"]
        print(f"exp04 {name}: nu1 diff mean {s['nu1_mean_diff']:+.4f} (p={s['nu1_signflip_p']:.4f}), "
              f"mean|diff| {s['mean_abs_diff_across_nu_and_seeds']:.4f}", flush=True)
    # paired rate check on mean|diff| (snapshot estimator)
    rng = np.random.default_rng(FLIP_SEED)
    d = (np.array(out["hold50"]["per_seed_mean_abs_diff_snapshot"])
         - np.array(out["hold200"]["per_seed_mean_abs_diff_snapshot"]))
    out["rate_check_snapshot"] = {
        "mean_absdiff_hold50_minus_hold200": float(d.mean()),
        "signflip_p": signflip_p(d, rng),
        "frac_seeds_gap_shrinks_with_longer_hold": float(np.mean(d > 0)),
    }
    return out


def main() -> None:
    t0 = time.time()
    old05 = json.loads((ROOT / "results" / "exp05_capacity.json").read_text())
    old04 = json.loads((ROOT / "results" / "exp04_hysteresis.json").read_text())
    old04r = json.loads((ROOT / "results" / "exp04_ramprate.json").read_text())
    res = {
        "experiment": "exp12_estimator_swap",
        "date": "2026-12-27",
        "note": ("Raw time series were not saved by exp04/exp05; all series "
                 "regenerated with the original seeds/pipelines. exp05 "
                 "reproduction deltas and exp04 seed-7 reproduction deltas "
                 "are recorded in the output."),
        "exp05_capacity": exp05_part(old05),
        "exp04_hysteresis": exp04_part(old04, old04r),
        "runtime_s": None,
    }
    res["runtime_s"] = round(time.time() - t0, 1)
    dest = ROOT / "results" / "exp12_estimator_swap.json"
    dest.write_text(json.dumps(res, indent=2, default=float))
    print(f"wrote {dest} in {res['runtime_s']}s")


if __name__ == "__main__":
    main()
