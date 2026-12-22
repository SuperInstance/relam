# THEORY — the transition as an information channel

## Origin

Direction document from Casey Digennaro (kimiidea.md, 2026-12-22): treat
laminar↔turbulent transition as an information channel. Bidirectional
transfer entropy (breakdown vs relaminarization), Tsallis/Rényi
intermittency, channel capacity, arrow-of-time asymmetry, hysteresis /
memory gap. Thesis: the reverse direction (relaminarization) is
under-instrumented. This repo is that instrumentation.

## The channel framing

A turbulent field u(x,t) is a spatiotemporal stochastic process.
Coarse-grain it — in space (probes, Fourier shells), in time (windows),
in amplitude (bins, ordinal patterns) — and questions about transition
become questions about information measures on the coarse-grained
process:

- **Regime discrimination (exp01):** do Shannon/Rényi/Tsallis entropies of
  field increments separate laminar, boundary, and chaotic regimes? H1:
  yes; Rényi/Tsallis with q>1 weight the burst tails where laminar gaps
  and turbulent spikes coexist, so the boundary regime L≈8π should show
  the largest q-sensitivity.

- **Arrow of time (exp02):** transfer entropy is not time-reversal
  symmetric. Define dTE = TE(forward) − TE(reversed). For a probe pair,
  dTE ≠ 0 is a marker of statistical irreversibility. H2 (as first
  stated): |dTE| peaks at the transition. **First-night verdict:
  falsified as stated** — dTE ≈ −0.43 flat across L = 4π…32π, while the
  z-score against surrogates grows monotonically with chaotic strength
  (z ≈ −5, −36, −116, −107). The arrow gets *cleaner* in developed
  chaos, not *larger* at the boundary. The hypothesis needs restating:
  perhaps normalized-to-surrogates asymmetry, or asymmetry conditioned
  on relaminarization events (exp03), is the peaking quantity.

- **Relaminarization events (exp03):** KS is supercritical, so the honest
  event is a viscosity quench (ν ramp until every mode is linearly
  stable). H3: the collapsing field carries a dTE signature
  distinguishable from both steady turbulence and dead laminar flow.
  **Supported, qualified:** the first ~6–10 time units post-quench show
  dTE ≈ −0.05…−0.13 (single-probe ordinal), the partially-quenched case
  (ν=40, marginally unstable) sustains it ~3× longer, and all probes
  collapse to triviality once the field is laminar. Also: the signature
  is projection-fragile — domain-mean probes lose it immediately; local
  probes keep it slightly longer.

- **Memory gap / hysteresis (exp04):** ramp ν up through the
  relaminarization threshold and back. If E_up(ν) ≠ E_down(ν) inside an
  overlap region, the transition retains history. H4: supercritical ⇒ no
  true bistability ⇒ any gap is rate-dependent transient memory.
  **Supported with an interesting shape:** branches differ across the
  full overlap and cross sign (down-leg carries more energy in
  2.25 ≲ ν ≲ 5, up-leg more at high ν where it has not yet drained).
  The crossing pattern is the measurable "memory gap" — bigger holds and
  slower ramps will decompose it into equilibrium curve + rate kernel.

- **Channel capacity (roadmap):** coarse-grain the field into a discrete
  alphabet; the laminar↔turbulent transition is a channel whose input is
  the regime/parameter and whose output is the symbolic dynamics.
  Arimoto–Blahut on the induced discrete channel gives an upper bound
  (memoryless approximation). H5: capacity peaks at the boundary regime.
  Not yet measured end-to-end.

## Estimator cards (what exactly we compute)

All estimators live in `relam/`, pure numpy.

- **Entropy (`entropy.py`):** plug-in Shannon, Rényi, Tsallis on
  fixed-width bins spanning ±5·(MAD-based σ), outliers dropped (tail mass
  lost is part of the signal for q>1). Quantile binning rejected after
  measurement showed it pins every marginal at H = log2(bins).
- **Ordinal patterns (`transfer.py`):** Bandt–Pompe permutation symbols,
  order 3, no ties handling beyond rank stability. TE computed on symbol
  pairs with (k=1, l=1) history, uniform source embedding.
- **Transfer entropy (`transfer.py`):** TE(X→Y) = I(Y_future ; X_past |
  Y_past) via plug-in on joint ordinal/binned histograms.
- **dTE (`asymmetry.py`):** TE(forward) − TE(both-series-reversed).
  Sign convention: negative dTE = reversed series transfers more.
- **Capacity (`capacity.py`):** Arimoto–Blahut for discrete memoryless
  channels; flagged as an upper bound wherever used.

Known biases: plug-in entropy underestimates for finite samples;
ordinal TE is robust to slow drift but blind to amplitude information;
surrogate z-scores (IAAFT-style phase randomization not yet implemented —
current surrogates are circular time shifts) are conservative.

## What this system is not

- Not pipe flow. KS is 1D, supercritical, and its relaminarization is a
  quench protocol. The prize — subcritical puff decay — needs a
  subcritical simulator (roadmap: 2D plane Couette DNS lite, or a
  projected shell model with bistability).
- Not equilibrium statistical mechanics. All TE/dTE numbers here are
  non-equilibrium and nonstationarity-adjacent; interpret via the
  estimator cards, not via fluctuation theorems.
