# WHITESPACE — open problems, known traps, next directions

## Open problems (ranked by leverage)

1. **Subcritical relaminarization.** Everything here is supercritical
   quench-decay. The idea doc's real target — pipe-puff style decay
   inside a linearly-stable flow — needs a bistable system. Options:
   2D plane Couette at minimal resolution; a Galerkin shell model with
   tuned bistability; or the L=22 "snake" regime of KS which shows
   extremely long chaotic transients (transient chaos IS a decay event
   factory). Cheap first step: hunt transient lifetimes at L ≈ 6π–8π
   from tiny perturbations of the laminar state — those ARE
   relaminarization events, no quench needed.
2. **Projection fragility.** exp03 shows single probes lose the arrow
   within ~10t of the quench. Does a multivariate TE (whole-field
   ordinal patterns, or TE between Fourier shells) keep a clean signal
   through the whole event? Fourier-shell TE is the natural
   coarse-grained "channel" variable for H5 (capacity).
3. **dTE restated.** H2 (|dTE| peaks at boundary) falsified; z-scored
   and event-conditioned variants pending. Also: IAAFT surrogates
   instead of circular shifts.
4. **Nonstationarity handling.** Quench windows straddle a strong
   trend. Detrended ordinal dTE, or dTE on inter-burst intervals only.
5. **Rate kernel of the memory gap (exp04).** Vary ramp speed and hold
   time; decompose branch separation into equilibrium curve + rate
   kernel. The crossing point of the branches is a candidate
   critical-like point.
6. **Tsallis intermittency.** exp01 uses q ∈ {2,3} on increments.
   The burst-gap coexistence at L≈8π should show in a Tsallis q-spectrum
   (compute entropy vs q, look for the peak location moving with L).

## Known traps (do not re-pay)

- Quantile binning erases heavy tails → every regime pins at max
  entropy. Fixed-width robust bins only. (Measured 2026-12-22.)
- KS ghost field: see ARCHITECTURE.md §3. Any new spectral code must
  Hermitian-project every step, not per block.
- `ifft(v)` without `.real` in diagnostics = ghost measurement.
- Domain-quench (spectral coefficient transplantation to smaller L) is
  not relaminarization: coefficients land at higher physical k and die
  at −νk⁴ rates instantly. Only operator-level quenches (ν ramp) carry
  the nonlinear drain.
- Plug-in TE on short windows (< a few hundred symbols) has visible
  finite-sample bias; always run the surrogate baseline in the same
  window.

## Tonight's (2026-12-22) numbers that will move

- exp02 dTE flat ≈ −0.43: depends on ordinal order 3 + (1,1) embedding.
  Different orders/embeddings will shift it; the flatness across L is
  the robust claim, not −0.43.
- exp03 collapse dTE ≈ −0.05…−0.13: single probe, strongly
  nonstationary windows. Treat as existence proof, not magnitude.
- exp04 gap: 50t holds. Slower ramps shrink it; the sign-crossing shape
  should survive.
