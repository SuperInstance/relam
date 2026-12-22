# ROADMAP

## Done (night 1, 2026-12-22)

- [x] Package + estimators (entropy/TE/dTE/capacity), ordinal-first
- [x] KS integrator hardened (dealias, ghost, validation vs RK4)
- [x] exp01 regime ladder — regimes differentiate (post binning fix)
- [x] exp02 arrow ladder — H2 falsified as stated, z-scored variant noted
- [x] exp03 quench events — collapse arrow exists, projection-fragile
- [x] exp04 hysteresis — memory gap measured, sign-crossing branches

## Done (day 2, 2026-12-23, "thoroughly refine through work")

- [x] Multiseed exp01/exp04 (seeds 11/23/42) — H2 flatness robust (sd ≤ 0.025)
- [x] Ramp-rate exp04 (holds 10/200) — memory gap survives 200t holds (+0.32 at ν=1)
- [x] Transient-hunt protocol fixed (onset-gated) + L=6π–8π clean negative
- [x] exp05 channel capacity — H5 SUPPORTED (peak 1.74 bits at L=8π, 65× null)
- [x] exp07 Rényi/Tsallis q-spectrum — H6 SUPPORTED (q-curvature peak at 8π)
- [x] exp08 Fourier-shell TE + exp08b controls — high-|k| arrow snaps to a
      LAMINAR ARTIFACT FLOOR in ~30t (the "arrow survives" reading is
      falsified); low-|k| fades over O(100t); partial quench leaves a real
      small low-shell residual
- [x] Figures for all headline results (results/fig_*.png)
- [x] Public repo created, everything pushed (github.com/SuperInstance/relam)

## Next (queued for autonomous ticks)

1. exp06 near-onset decay hunt (L=3π–5.5π, t_cap=20000, event-instrumented)
   — the no-quench relaminarization event factory. RUNNING (session swift-trail).
2. IAAFT surrogates for exp02 z-scores (AAFT-lite acceptable, note bias).
3. exp05 refinements: ordinal-symbol channel, capacity vs τ curves,
   multiseed error bars.
4. exp04 equilibrium isolation: holds 500–2000t at fixed ν on the
   down-leg (is the memory gap a slow relaxation mode? rate kernel fit).
5. Subcritical Galerkin shell model (bistable minimal DNS) — the real
   puff-decay instrument.

## Harder (needs design thought or external input)

- Entropy production bridge: relate dTE to a coarse-grained entropy
  production via the documented non-equilibrium relations (only under
  stationarity — do NOT apply to quench windows directly).
- Space-time tradeoff: TE vs spatial separation through the transition
  (does the correlation length divergence show up as TE range growth?).
- Capacity of the REGIME channel: input = control parameter history,
  output = symbolic dynamics — the channel the thesis actually claims.

## Repo hygiene

- [x] Pushed to github.com/SuperInstance/relam (public, main).
- CI: none. Each experiment is its own test (deterministic given seed).
