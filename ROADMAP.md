# ROADMAP

## Done (night 1, 2026-12-22)

- [x] Package + estimators (entropy/TE/dTE/capacity), ordinal-first
- [x] KS integrator hardened (dealias, ghost, validation vs RK4)
- [x] exp01 regime ladder — regimes differentiate (post binning fix)
- [x] exp02 arrow ladder — H2 falsified as stated, z-scored variant noted
- [x] exp03 quench events — collapse arrow exists, projection-fragile
- [x] exp04 hysteresis — memory gap measured, sign-crossing branches

## Next (queued for autonomous ticks)

1. Multi-seed reruns of exp01–exp04 (seeds 11, 23, 42): error bars on
   every number above.
2. IAAFT surrogates for exp02 z-scores.
3. Fourier-shell multivariate TE through the quench (exp03b).
4. Transient-chaos decay events at L ∈ [6π, 8π] — the no-quench
   relaminarization factory.
5. exp04 ramp-rate study (holds 10/50/200, ramps ×1.2/×1.5/×2.0).
6. Figures: PNG outputs for all experiments (currently JSON only).
7. exp05 channel capacity: coarse-grain field → discrete channel,
   Arimoto–Blahut capacity vs L (H5).

## Harder (needs design thought or external input)

- Subcritical simulator for true puff-decay relaminarization
  (2D plane Couette minimal DNS, or bistable Galerkin shell model).
- Entropy production bridge: relate dTE to a coarse-grained entropy
  production via the documented non-equilibrium relations (only under
  stationarity — do NOT apply to quench windows directly).
- Space-time tradeoff: TE vs spatial separation through the transition
  (does the correlation length divergence show up as TE range growth?).

## Repo hygiene

- Push to github.com/SuperInstance/relam once credentials are restored
  (blocked since 2026-10-21; Casey must run `gh auth login` or push the
  local repo manually).
- CI: none. Each experiment is its own test (deterministic given seed).
