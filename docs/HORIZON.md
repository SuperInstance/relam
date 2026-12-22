# HORIZON — where the cited tools stop and this work starts

Date: 2026-12-23. Context: `lau-information-theory`, `channel-capacity`,
and `huffman-entropy` (SuperInstance crates) are cited in arXiv:2610.27951v1
("infomeasure-rs", Büth 2026) — and dismissed in one clause: "single-purpose
or stale crates, or address a different problem (algorithmic complexity,
channel capacity, clustering scores)". The measures are solved. This file is
the map of what is *not*.

## 1. What the toolkit generation covers (the known horizon)

- Entropy / MI / CMI / TE / KLD / JSD with discrete, kernel, ordinal, kNN
  estimators; Rényi/Tsallis via nearest-neighbour; parametric TE on standard
  attractors; IAAFT surrogate testing; speed. (infomeasure-rs §4–7)
- Channel capacity: Arimoto–Blahut on **memoryless** discrete channels —
  this is what `channel-capacity` does and why the paper could exclude it
  from benchmark timing.
- Turbulence uses of TE so far: causal structure *inside* steady turbulence
  (streaks↔bursts, Ling 2024; information flux, Lozano-Durán & Arranz 2022;
  TE across turbulent/porous interfaces 2021). Relaminarization literature:
  stability parameters (Maejima & Kawai, TSFP-14 2026), heat-transfer
  consequences (supercritical reviews 2024–25). "Entropy as a marker" appears
  as a talk title — not a channel theory.
- Finite-state channel capacity theory exists (Gilbert–Elliot;
  Goldsmith–Varaiya FSMC 1996; feedback capacities Chen & Berger 2005;
  upper bounds Huleihel et al. 2021) — **never connected to a flow
  transition**. Nobody has built the empirical finite-state channel of a
  laminar↔turbulent transition and priced its memory.

## 2. The whitespace claims (each falsifiable, each beyond the cited tools)

- **W1 — The transition is a finite-state channel with input-dependent
  state.** Input: the control parameter command (ν ladder). State: quantized
  (E, Ė) — *induced* by input history (exp04 measured its fingerprint:
  sign-crossing hysteresis branches). Induced FSCs are the hard case of FSC
  theory; flows give us a physical one with ground-truth dynamics.
- **W2 — Memory has a price in bits.** exp09 computes C₁ (history-blind
  input policies) vs C₂ (state-conditioned policies) vs the state-permuted
  null. The lifts ΔC are the information-theoretic worth of the transition's
  memory — the number no memoryless-capacity tool can emit.
- **W3 — Relaminarization events carry a pointwise information cascade.**
  Lizier local TE exists as an API (`local_values`); nobody has published a
  spacetime map of local dTE through a *decay event*: where predictability
  dies first, at which shell, at what rate per unit E. exp06 supplies real
  events; exp10 will render the cascade. Prediction (from exp08b): the
  cascade enters low-k and climbs; the laminar floor absorbs last.
- **W4 — The burst/decay asymmetry is spectral, not just temporal.**
  Paluš et al. 2024 (Rényi transfer of extreme events) covers bursts; decay
  is the un-instrumented reverse half-channel. Rényi-α spectra through both
  event classes, compared, give the "carrier structure" claim: extremes
  carry bursts; the laminar skeleton carries decay.
- **W5 — The memoryless capacity bound is a diagnostic, not an answer.**
  THEORY.md already flagged this; exp09 turns the flag into a measured
  gap (C_memoryless − C_true).

## 3b. The prediction layer (W6, W7 — added 2026-12-23 ~04:00)

The ask beyond measurement: *predictive power and useful tooling*. The
channel object already contains a generative model P(y|x,s); prediction is
what falls out when you take it seriously.

- **W6 — Prediction-before-energy.** The channel gives P(relaminarize
  within horizon | current state) as a hitting probability on the
  policy-induced chain — a calibrated probability, not a vibe. Test against
  the trivial energy-threshold detector: an information-channel precursor
  must fire BEFORE E crosses its own collapse threshold, at usable
  false-alarm cost (ROC/lead-time). If dTE/H windows anticipate E, that is
  the headline predictive claim; if they don't, that is a clean negative
  and we say so.
- **W7 — Control from capacity.** The capacity ladder's policies are
  command schedules: policy_k2(state) is literally the next viscosity
  command that keeps the channel at maximal achievable rate. Packaging
  that as `relam-forecast watch` (live KS driver + CSV replay for
  arbitrary flow data exposing a cheap energy observable) is the useful
  tool: state readout, collapse probability within horizon, optimal
  command, live H/dTE features — every step.

## 4. Program status

| Item | Status |
|---|---|
| W1 channel construction | exp09 (running, launched 2026-12-23 04:06) |
| W2 memory price in bits | exp09 (running) |
| W3 pointwise cascade | exp06 relaunched 04:08 (prior run died with its session) → exp10 (pending) |
| W4 Rényi event spectra | exp11 (queued) |
| W5 bound-vs-measured gap | closes when exp09 lands |
| W6 prediction-before-energy | forecast tool built (relam/forecast.py, bin/relam-forecast); ROC study queued behind exp09 bundle |
| W7 control-from-capacity | same tool; `watch` mode live |
| Manuscript | paper/PAPER_DRAFT.md (skeleton up; §5 protocol corrected to match exp06 script) |

## 4. Failure modes we are watching

- **exp09 first pass came back ~0 bits/use — two causes, one ours.** The
  dominant cause was an optimizer bug, ours: greedy corner-ascent jumps to
  deterministic per-state policies, and I(X;Y|S) under a deterministic
  policy is identically zero, so every rung collapsed to 0.0000. Caught by
  the DT=400 tensor showing strong command separation (ν=1 lands E-bin 4,
  ν=80 lands E-bin 0). Fixed with Blahut-Arimoto
  (relam.forecast.ba_conditional), validated on synthetic channels to the
  4th decimal; corner-policy failure reproduced on the same fixture.
  Second cause is physical and stands: at DT=20-25t the state's momentum
  genuinely dominates one-dwell steering (command influence ~0.1 bits/use).
  exp09 v2 = state-enrichment ladder (A: E-bin, B: +trend, C: +1 history
  step) + BA; exp09b v2 sweeps it over DT in {25,100,400}t.
- **exp09b v2 result (2026-12-23 06:00).** Two robust facts and one design
  burial:
  1. C_A(DT) — the energy channel, 6 E-bins — RISES with dwell:
     0.53 (25t) → 0.83 (100t) → 1.08 (400t) bits/use. The rate-capacity
     tradeoff is real and is W1's quantitative spine: slower command
     epochs carry more bits per use (max 2.807 = log2 7; 400t ≈ 39%).
  2. Lifts B−A and C−B are NEGATIVE at every dwell. Diagnosis is
     TWO-fold: (a) sparsity — rung B tensor is 53% smoothing prior, rung C
     82% prior (support 7%/3% of cells), numbers not interpretable as
     geometry; (b) THEOREM — I(X;Y|S,D) ≤ I(X;Y|S) on average, so a
     conditioning-more ladder is structurally incapable of pricing memory.
     Buried design flaw; memory must be tested as a PAYOFF lift (does the
     extra observable improve success-rate-optimal policy value), which
     is exactly W7's comparison. Conditional-MI ladders cannot price
     memory; payoffs can. That's a clean negative methodological result.
  3. exp09's memory-ladder row in the paper table is replaced by the
     C_A(DT) sweep; the memory question moves to exp10's payoff design.


- State quantization is a modeling choice: results must survive a
  coarse/fine re-binning (6×3 vs 4×2) — report both before claiming W2.
- The k=2 policy class is a lower bound on true FSC capacity (which needs
  belief-state DP). Claim the ladder, not the supremum.
- exp09's rate estimator reweights contexts uniformly; stationary π from the
  k=1 policy is computed but not yet used in the objective — disclose.
- Event sample size from exp06 may be small (self-annihilating process);
  W3 claims shape, not rates, unless n ≥ 30 events.

## 5. Events: source decision (2026-12-23)

exp06's near-onset hunt (L in [3pi,5.5pi], 6 seeds, t_cap=20000, tiny-noise
seeds) is a COMPLETE clean negative — all 36 runs reach turbulence and none
decay within cap; the 6pi-8pi band was already negative. Spontaneous decay
events at accessible L are not forthcoming from this protocol. W3/W6 event
source re-aimed: MARGINAL QUENCH stochastic collapses (nu ~ 30-50 at
L=16pi, where outcome is genuinely uncertain — exp03 showed nu=40 sustains
arrow 3x longer). Same command, uncertain fate = a real prediction problem
instead of a scripted one.
