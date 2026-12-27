# relam — Relaminarization as an Information Channel

Treat the laminar ↔ turbulent transition as a **communication channel**:
entropy measures what the flow says, transfer entropy measures what one
part of the flow tells another, and the *reverse* direction —
relaminarization — is the under-instrumented half of the channel.

Born from a direction document by Casey Digennaro (see
`docs/THEORY.md` § Origin). Public research repo, MIT license.

## Thesis

The laminar→turbulent transition is heavily instrumented (loss of
predictability, entropy production, bifurcation ladders). The
turbulent→laminar direction is not. This repo builds the instruments:

- **exp01** — regime ladder: entropy measures (Shannon, Rényi, Tsallis)
  of turbulent fields across domain sizes, laminar → boundary → chaos.
- **exp02** — arrow of time: time-reversal asymmetry of transfer entropy
  (dTE) across the same ladder, with surrogate baselines.
- **exp03** — relaminarization events: viscosity-quench collapse of KS
  turbulence, instrumented with sliding-window TE/dTE through the event.
- **exp04** — hysteresis / memory gap: viscosity ramped up then down;
  the E(ν) branches measure how much history the transition retains.

## First-night results (2026-12-22, hypothesis vs observed)

| Claim | Status |
|---|---|
| dTE magnitude peaks at the transition boundary (L≈8π) | **falsified as stated** — dTE is flat ≈ −0.43 across L, but its *significance* grows with chaos (z: −5 → −36 → −116 → −107) |
| Entropy measures differentiate regimes | supported (exp01 separates L4π…L32π after fixing a binning flaw that pinned every regime at max entropy) |
| Relaminarization carries an information signature | supported, qualified — the quench event shows dTE ≈ −0.05…−0.13 for the first ~6–10 time units on a single probe, then collapses; partially-quenched (marginally unstable) runs sustain the arrow 3× longer |
| The transition has a measurable memory gap | supported — exp04 E(ν) up/down branches differ across the whole overlap and *cross sign* (rate-dependent hysteresis; 50t holds are not equilibrium; 200t holds still show +0.32 at ν=1) |

## Second pass (2026-12-23, multiseed + new experiments)

| Claim | Status |
|---|---|
| H2 flatness is seed-robust | confirmed — dTE means −0.41…−0.44, sd ≤ 0.025 across seeds 11/23/42 (exp01 multiseed) |
| H5: cross-domain channel capacity peaks at the boundary | **supported** — capacity(τ=1) = 1.74 bits at L=8π vs 0.05 at 16π, 65× the shuffled null (exp05) |
| H6: Rényi q-curvature peaks at the boundary (intermittency marker) | **supported** — \|dH/dq\| at q=1 on time increments: 1.22 at 8π vs 0.23–0.62 elsewhere (exp07); consistent with the overnight L=8π low-entropy marker |
| Spontaneous decay (transient chaos) at L=6π–8π | **clean negative** — 24/24 runs (8 seeds × 3 sizes) reach turbulence and none decay within t=8000 (exp03, onset-gated metric) |
| Shell-resolved arrow through the quench | mixed, honest — high-\|k\| dTE snaps to a **laminar artifact floor** within ~30t (control exp08b: the floor is present with NO event, E=2e-8); low-\|k\| fades from −0.47 (turbulent) to 0 over O(100t); partial quench leaves a small real low-shell residual |
| Near-onset spontaneous decay (L=3π–5.5π) | running (exp06) — the no-quench relaminarization event hunt |

## Honest-ledger caveats (read before citing anything)

1. **KS is supercritical.** There is no subcritical bistability and no
   pipe-style puff decay in 1D KS. "Relaminarization" here is
   viscosity-quench decay of a field whose scales have been made linearly
   stable. It is the cleanest 1D analog, not the real thing.
2. **Estimators are plug-in** with known finite-sample bias. Ordinal
   (Bandt–Pompe) TE is parameter-free; binned variants use fixed-width
   robust bins. Quantile binning was tried and **rejected** (it erases
   heavy tails by construction — measured and documented).
3. **Quench windows are strongly nonstationary.** dTE on them is an
   event marker, not an entropy-production estimate. Detrended/stationary
   variants are on the roadmap.
4. All experiments record config + seed in their JSON outputs. Nothing
   here has been peer reviewed. Numbers will move as estimators improve.

## Layout

```
relam/            estimators (pure numpy): entropy, windows, transfer,
                  asymmetry, capacity
sims/             Kuramoto–Sivashinsky spectral integrator (ETDRK4,
                  dealiased, Hermitian-projected), CML reference system
experiments/      exp01_regimes.py … exp04_hysteresis.py
results/          JSON outputs (committed; regenerate anytime)
docs/THEORY.md    the channel framing, hypotheses H1–H5, estimator cards
docs/ARCHITECTURE.md  module map + invariants
docs/WHITESPACE.md    open problems, known traps, next directions
ROADMAP.md        sequenced work plan
RELAM-PROGRAMME.md  the standing research programme (2026-12-27):
                  training technology, channel characterisation on real
                  systems, return-direction instrumentation (relam audit);
                  Phase B results in docs/PHASE-B-2026-12-27.md
```

## Run

```
python3 experiments/exp01_regimes.py
python3 experiments/exp02_arrow.py
python3 experiments/exp03_relaminarize.py
python3 experiments/exp04_hysteresis.py
```

Pure Python 3.12 + numpy. No build step. Each experiment is
self-contained and writes `results/<name>.json`.

## License

MIT, copyright Casey Digennaro. See LICENSE.
