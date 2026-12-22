# WHITESPACE — open problems, known traps, next directions

## Open problems (ranked by leverage)

1. **Subcritical relaminarization.** Everything here is supercritical
   quench-decay. The idea doc's real target — pipe-puff style decay
   inside a linearly-stable flow — needs a bistable system. Options:
   2D plane Couette at minimal resolution; a Galerkin shell model with
   tuned bistability. **Update 2026-12-22 night: the transient-chaos
   factory at L=6π–8π is a clean negative** — all 24 runs (3 L × 8
   seeds) reach turbulence (onset 70–80t) and NONE decay within 8000t.
   Sustained chaos there; decay events must come from quench (exp03) or
   from hunting much nearer onset (L ≈ 2π–4π, long-transient regime).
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

## Traps learned day 2 (2026-12-23)

- **Laminar artifact floor in shell dTE** (exp08b): ordinal dTE on the
  high-|k| shell of an essentially-zero field reads −0.86…−1.06 with NO
  event present (control: E=2.3e-8, never turbulent in the window). Any
  "arrow persists through collapse" claim must subtract this floor. Rule:
  every sliding-window dTE on a decaying field ships with a laminar
  control and a turbulent baseline in the same script (exp08b pattern).
- **Low-|k| shell is the honest carrier**: turbulent baseline −0.47,
  laminar floor 0.000 exactly — the large-scale arrow has a true zero
  reference, unlike the high shell.
- **Ordinary differential bug class**: exp05 first ran on a
  quantile-binned channel matrix — the banned binning, reintroduced via
  a library default. Symbol inputs are authoritative; never re-bin.
