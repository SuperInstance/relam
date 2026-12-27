# Estimator swap — do the two headlines survive bias correction?

**Date:** 2026-12-27 · **Experiment:** `experiments/exp12_estimator_swap.py`
· **Data:** `results/exp12_estimator_swap.json` · Runtime 288 s on one VM core.

Prompt: an external lesson (infomeasure-rs, arXiv:2610.27951) is that
plug-in entropy/MI estimators carry finite-sample bias. relam's README
already admits its numbers are plug-in and "will move as estimators
improve". This run moves them deliberately: same simulations, same
seeds, same binning — only the estimators change, plus permutation /
resampling significance tests the originals never had.

## Verdicts

| Headline | Verdict | Old → corrected |
|---|---|---|
| exp05: capacity peaks at L=8π, 1.74 bits (τ=1) vs 0.05 in chaos (L=16π) | **HOLDS** (small move) | peak **1.74 → 1.66–1.71 bits**; chaos end **0.05 → 0.06–0.08 bits**; permutation p = 0.004 (floor) at the peak |
| exp04: E(ν) branch gap survives 200t holds | **MOVES** — gap real in aggregate, the quoted figure dies | mean \|gap\| at 200t ≈ **0.064** across 16 seeds (global sign-flip p < 10⁻⁴), but the quoted **+0.32 at ν=1 → +0.08 (p = 0.19, snapshot) / −0.01 (p = 0.79, time-averaged)**: not significant, wrong sign at 50t holds |

## exp05 — process and numbers

The raw time series were never saved, so each L was regenerated with
exp05's exact pipeline (KS seed=5, run 600 / burn 200, sample every 1t,
probes at N/4 and 3N/4, fixed-width robust 5-bin symbols, N = 599–600
pairs per τ). For every (L, τ): plug-in Arimoto–Blahut capacity (the
original estimator), plug-in MI, Miller–Madow MI, exact leave-one-out
jackknife MI, Hausser–Strimmer shrinkage MI, delete-20-block jackknife
capacity, shrinkage capacity (channel shrunk toward independence, then
AB), and a 250-permutation test (sink symbols shuffled; p =
(1+#≥obs)/251). The permutation mean is itself a bias estimate: it is
what this estimator reports when there is *no* coupling at all.

τ=1 (the headline lag), bits:

| L | saved | plug-in (regen) | cap jackknife | cap shrinkage | cap perm-centred | perm mean (bias floor) | perm p |
|---|---|---|---|---|---|---|---|
| 4π | 0.470 | 0.470 | 0.470 | 0.413 | 0.444 | 0.025 | 0.004 |
| 6π | 1.337 | 1.364 | 1.282 | 1.342 | 1.197 | 0.167 | 0.004 |
| **8π** | **1.737** | **1.737** | **1.712** | **1.696** | **1.663** | 0.074 | **0.004** |
| 12π | 0.107 | 0.136 | 0.025 | 0.082 | 0.127 | 0.010 | 0.004 |
| 16π | 0.045 | 0.119 | 0.065 | 0.083 | 0.111 | 0.008 | 0.004 |
| 32π | 0.027 | 0.009 | −0.013 | 0.000 | −0.001 | 0.010 | 0.474 |

Why it holds: at the peak, *every* correction is small. MI bias
corrections at L=8π move MI by only 0.010–0.018 bits (plug-in 1.454 →
MM 1.444, jackknife 1.439, shrinkage 1.436); the capacity bias floor
(permutation mean) is 0.074 bits against a 1.74-bit signal. L=8π is the
argmax under every estimator at τ=1 (and τ=20). The peak-to-chaos ratio
shrinks from the saved 39× (1.74/0.045) to ≈21–26× on corrected
regenerated numbers — the contrast is real, the saved ratio was
flattered by a low single-run chaos value. At L=32π the corrected
capacity is ≈0 and the permutation test finds nothing (p = 0.47): the
developed-chaos end genuinely carries no detectable cross-domain
coupling at these lags, which strengthens, not weakens, the peak claim.
Note the permutation test is significant at *every* L except 32π — it
tests coupling-vs-independence, not peak-vs-neighbours; the peak claim
rests on the corrected ordering across L.

## exp04 — process and numbers

E(ν) is an energy, not an entropy — there is no plug-in bias to correct.
The estimator weakness here is different, and worse: exp04's ramp takes
`mean([ks.energy() for _ in range(5)])` — five *identical* calls on one
frozen state. Each branch point is a **single instantaneous snapshot
from a single seed**, with zero within-branch variance. The swap
therefore has two parts:

1. **Exact reproduction** (seed 7, holds 50t and 200t; the 200t pipeline
   was recovered from `bin/night_tick.sh`, it was never a committed
   script).
2. **Multi-seed replication**: 16 seeds (7 + 100–114) at holds 50t and
   200t, trajectory untouched, recording at each hold end both the
   original snapshot estimator and a time-averaged estimator (mean E
   over the final 10t). Tests: per-ν and global sign-flip (label-swap)
   permutation tests on the down−up diffs across seeds, 10,000 flips.

What survives: a systematic branch gap in the *middle* of the ν range.
At 200t holds, diffs at ν = 5.06…129.75 are consistently negative
(down-branch below up-branch — decay lag going up, regrowth lag coming
down) with per-ν p ≤ 0.0003 under both estimators; the global signed
gap gives p < 10⁻⁴ (test floor), mean |gap| = 0.064 (snapshot) / 0.059
(time-averaged). The gap does **not** shrink significantly from 50t to
200t holds (paired mean |gap| 0.069 → 0.064, p = 0.38). As a
slow-transient asymmetry, the gap is real and it does survive 200t.

What dies: the specific figure the README cites — "+0.32 at ν=1 with
200t holds". Across 16 seeds the ν=1 endpoint diff at 200t is +0.075
(snapshot, p = 0.19) and −0.013 with the time-averaged estimator
(p = 0.79); at 50t holds it is −0.167 (p = 0.023) — the *opposite*
sign. The endpoint gap is snapshot noise whose sign depends on hold
time and seed; seed 7's +0.32 was a draw from that noise. Any future
citation should use the aggregate gap (≈0.06, mid-ν, sign-negative)
and drop the ν=1 figure.

## Caveats (honest ledger)

- **Saved JSONs do not bitwise reproduce on this machine.** The saved
  exp04/exp05 files were produced on the night-tick host; coherent
  regimes (L=4π, 8π — including the 1.7369 peak itself) reproduce
  *exactly*, chaotic ones diverge by 0.01–0.27 (exp04 seed-7 max Δ
  0.196 up / 0.041 down). Verified: re-running the *unmodified*
  original scripts today reproduces exp12's plug-in numbers exactly
  (exp05 Δ = 0.0 on all 18 values; exp04 deltas identical), and git
  history shows no integrator-numerics change since (only
  snapshot/restore helpers). So the divergence is platform
  floating-point amplified by chaos — itself a finding: single-seed
  chaotic-regime numbers are not portable at quoted precision.
- **No NSB estimator.** Hausser–Strimmer shrinkage stands in as the
  Bayesian-flavoured estimator; at the peak MM, jackknife and shrinkage
  agree to ~0.02 bits, so an NSB number would be very unlikely to
  change the exp05 verdict.
- **Block jackknife can misbehave** on 600 temporally-correlated
  samples (L=6π τ=5: 0.48 vs shrinkage 1.06). It is reported in the
  JSON for completeness and was not used for any verdict.
- Corrected capacities can go slightly negative (jackknife at 32π:
  −0.013) — read as ≈0.
- The exp05 permutation shuffle is iid: it also destroys the sink's
  temporal structure. It tests the x→y pairing, nothing more.
- exp04's sign-flip test assumes diffs are symmetric about 0 under the
  null across seeds; direction is time-ordered within a run, so the
  test is a statement about across-seed consistency, not about any
  single run. And the standing KS caveat applies with full force:
  KS is supercritical, the equilibrium gap must be zero — what
  survives at 200t is a *lag* (decay + regrowth timescales), not
  bistability. exp04's own docstring already suspected exactly this;
  exp12 confirms it with seeds and a p-value.
