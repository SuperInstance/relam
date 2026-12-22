# ARCHITECTURE

## Invariants

1. **Pure numpy.** No build step, no compiled deps. Python 3.12+.
2. **Every experiment is self-contained**: config and seed live in the
   script; output JSON carries the numbers needed to regenerate.
3. **Receipts over claims**: anything labeled H (hypothesis) in docs is
   distinguished from measured results in results/.
4. **No silent estimator changes**: if a binning or symbolization rule
   changes, the experiment's output filename/version note changes.

## Module map

```
relam/
  entropy.py     shannon/renyi/tsallis on fixed-width robust bins;
                 _probs shared by all; alphabet cap 64 (guard against
                 accidental continuous alphabets)
  windows.py     DualRing: O(1) sliding-window push/view, forward and
                 time-reversed views for asymmetry estimators
  transfer.py    ordinal (Bandt-Pompe) + binned TE; surrogate_z vs
                 circular-shift surrogates
  asymmetry.py   dte(x, y), flux_asymmetry
  capacity.py    channel_matrix + arimoto_blahut (memoryless upper bound)
sims/
  ks.py          Kuramoto–Sivashinsky, ETDRK4 (Kassam–Trefethen),
                 2/3-rule truncation of the SOLUTION every step,
                 Hermitian projection EVERY step (the imaginary ghost
                 grows at the physical linear rate from roundoff and
                 pollutes ifft(v).real — see WHITESPACE.md), mean and
                 Nyquist pinned, set_nu() for quench protocols
  cml.py         coupled logistic map lattice (spatiotemporal chaos
                 reference system, independent of KS numerics)
experiments/
  exp01_regimes.py        entropy ladder over L = 4π…32π
  exp02_arrow.py          dTE ladder + surrogate z
  exp03_relaminarize.py   viscosity-quench events, sliding-window arrow
  exp04_hysteresis.py     E(ν) up/down branches, memory gap
```

## KS integrator — the three traps that cost a night each

Documented here so nobody re-pays the tuition:

1. **Dealiasing must truncate the solution, not just the nonlinearity.**
   Masking only N(v) leaves |m| ∈ (N/3, N/2] free to alias-fold into the
   retained band; blow-up follows at t ≈ 350–450 regardless of h. Fix:
   truncate v itself to |m| ≤ N/3 every step; then the quadratic product
   on the N-grid is alias-free in the retained band (Orszag).
2. **The imaginary ghost.** With `_nonlin` reading `ifft(v).real`, the
   imaginary part of v is a free linear system: roundoff seeds in the
   |k|<1 band grow unsaturated at the physical rate (e.g. mode-1 at
   L=16π gains e^{0.25 t}). From 1e-16 it reaches O(1) in ~400 time
   units; its Hermitian-asymmetric part then enters `ifft(v).real`
   through the a·cosθ − b·sinθ cross term and corrupts everything.
   Fix: project v ← (v + conj(flip(v)))/2 EVERY step. Block-cadence
   projection (every 500 steps) is NOT sufficient — the ghost
   re-seeds and re-grows within each block.
3. **Diagnostic contamination.** `abs(ifft(1j·k·v))` without `.real`
   measures the ghost, not the field. Several "instabilities" debugged
   tonight were the ghost wearing a costume.

Validation: ETDRK4 vs brute-force RK4 at N=32, L=4π, t=5 (linear phase):
L2 = 2.9e-7. Post-fix: all five (L, N) configs stable to t=2000 with
max|u| ≈ 2.4–2.9, E ≈ 0.7–1.4 — the textbook KS attractor ranges.
