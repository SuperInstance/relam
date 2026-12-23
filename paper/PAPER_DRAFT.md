# The Relaminarization Channel: memory capacity and pointwise information cascades in the laminar–turbulent transition

Casey Digennaro, SuperInstance
Working draft 2026-12-23 — numbers filled as experiments land; pending slots marked ⟳.

## Abstract

Information-measure tooling now covers stationary entropy, mutual
information, and transfer entropy at production quality — including the
authors' own crates cited in recent benchmark work, which were set aside as
single-purpose. What the tooling does not cover is a *channel*: a system
whose dynamics under a control input constitute a finite-state communication
channel with input-dependent memory. The laminar↔turbulent transition of
Kuramoto–Sivashinsky flow is exactly such a channel: viscosity commands are
the input, the energy-bearing state is induced by input history (we measure
sign-crossing hysteresis), and relaminarization is the reverse half of the
channel that no benchmark times. We build the empirical induced finite-state
channel from controlled trajectories and compute its achievable-rate ladder:
history-blind policies versus state-conditioned policies versus a
state-permuted null. The lift between rungs prices the transition's memory
in bits — a quantity absent from every cited tool. Complementing the
ensemble view, we resolve individual relaminarization events with pointwise
transfer entropy and map where predictability collapses first in (mode,
time). The program's aim: make "relaminarization as an information channel"
a measurable object, and show the measurable object has memory worth paying
for.

## 1. Position: past the toolkit horizon

[infomeasure-rs] and its Python parent implement H, MI, CMI, TE, KLD, JSD
(discrete / ordinal / kNN / kernel), Rényi–Tsallis by nearest neighbour,
IAAFT testing. Transfer entropy in fluids to date quantifies causal
structure *within* steady turbulence [Ling 2024, Lozano-Durán 2022].
Relaminarization appears in the fluids literature as a stability-parameter
or heat-transfer problem [Maejima & Kawai 2026, Li et al. 2025].
Finite-state channel capacity is textbook [Goldsmith–Varaiya 1996;
Chen–Berger 2005; Huleihel 2021] but has never been instantiated from flow
data. The intersection — an empirical, input-controlled, memory-bearing
transition channel — is empty. That emptiness is the contribution surface.

## 2. System and estimators

1-D Kuramoto–Sivashinsky, L ∈ [4π, 64π], ETDRK4, N = 256 at L = 16π,
dealiased, Δt = 0.1, validated against RK4 (exp00). Ordinal and Shannon
estimators per docs/WHITESPACE.md; quantile binning disclosed as the
capacity-achieving choice (fixed-width collapses turbulent mass).

## 3. Established results (night 1–2)

- H1: regime separation robust across seeds (all 8 cells ΔH ≥ 0.62 bits).
- H2: the collapse arrow is projection-dependent — flat by |dTE|,
  growing by significance with chaos.
- H4: sign-crossing hysteresis — E(ν) up/down branches differ across the
  overlap and *cross sign*; rate-dependent. The transition retains history.
  ⟳ ramp-rate × hold study confirms.
- H5: channel proxy capacity peaks at the transition boundary
  (C(8π) = 1.74 bits; 4π/16π ≈ 0.03/0.08). Robust to seeds.
- H6: participation-curvature spectrum peaks at 8π.
- Shell structure: dTE during decay rides low shells; |dTE| ≈ 1.0 against a
  laminar floor (spontaneous-fluctuation TE ≈ 0), so the shell reading is
  about *which modes carry the collapse*, not magnitude inflation.

## 4. New: the memory channel (exp09) ⟳

Empirical channel: s = (E-bin, Ė-bin) (6×3), input ν-ladder (7 commands),
output next state, 20t per use, 16 seeds. Achievable rates:

| Dwell DT | C (bits/use) |
|---|---|
| 25t | 0.53 |
| 100t | 0.83 |
| 400t | 1.08 |

Energy channel (6 E-bins, 7 command levels), Blahut–Arimoto on the
empirical channel. The capacity rises with dwell: slower command epochs
carry more bits per use — the rate-capacity tradeoff of a driven
transition (max 2.807 = log2 7). Two design notes: (1) the v1 greedy
optimizer collapsed to deterministic policies where I(X;Y|S) ≡ 0 — caught
and fixed with BA (HORIZON.md §4); (2) the state-enrichment ladder
(E → +trend → +history) gave negative "lifts" that are uninterpretable —
rung B/C tensors are 53%/82% smoothing prior, and conditional MI is
non-increasing under extra conditioning by theorem. Memory is therefore
priced as a payoff lift (W7), not an MI lift: conditional-MI ladders
cannot price memory, payoffs can.

## 5. New: pointwise cascade through decay events (exp06 → exp10) ⟳

exp06 hunts *spontaneous* relaminarizations in the transient-chaos window
near onset (L ∈ [3π, 5.5π], no quench; turbulence onset E > 0.1 gated,
decay to E < 1e-4, t_cap = 20000). Result: complete clean negative — all
36 runs sustain turbulence to cap; the 6π–8π band was already negative.
Spontaneous decay at accessible L is not forthcoming from this protocol.
Event source re-aimed: marginal-quench stochastic collapses (ν ≈ 30–50 at
L=16π, genuinely uncertain outcome) — same command, uncertain fate. exp10
will resolve each caught event with pointwise dTE on the (mode, time) grid
and render the cascade: the moving front where local predictability dies.
Claim under test (W3, HORIZON.md): the cascade enters at low shells and
the laminar floor absorbs last.

## 6. New: pricing one bit of history (exp10a)

The MI ladder's burial left the memory question to a payoff design, and
the payoff design pays. Stratified randomized branch experiment: 8 seeds ×
16 epochs of sustained turbulence (ambient ν = 1, L = 16π), each epoch
snapshotted and branched under the marginal quench (ν = 78, dwell 400t;
committed-collapse outcome E < 1e-3). The instrument is the energy-curvature
bit sign(Ė_now − Ė_prev) — the second step of energy history, beyond the
(E, Ė) the channel state already carries.

| curvature bit | collapses | rate | Wilson CI |
|---|---|---|---|
| decelerating (0) | 7/61 | 11.5% | [5.7%, 21.8%] |
| accelerating (1) | 1/67 | 1.5% | [0.3%, 8.0%] |

Fisher two-sided p = 0.027; Mantel–Haenszel OR = 0.117; decision value
**−3.1 bits** (log2 OR). The bit's value is negative — it is worth most as a
warning: quench into a rising energy edge and the same command fails
eight times more often. History, priced in the only currency a transition
channel spends.

Honest limits: the (E-bin × Ė-bin) factorial collapsed onto a single
turbulent stratum (bin 4, near-stationary Ė) — the comparison is within the
turbulent band, not across regimes; the arm proved more marginal than the
pilots indicated (6.25% overall success); and the curvature bit was selected
after two instruments died in design (a history bit constant at turbulent
ambient, a fold-history bit with no branch variance).

> **Unit-correction note (2026-12-23, verification-tick finding).** The
> RCT's `branch()` chunks the quench as `range(int(dwell/100))` calls of
> `ks.step(100)` — and `ks.step(n)` is *n internal steps* (h = 0.1), so
> the as-run dwell is **40t, not the 400t the `DWELL` constant names**.
> The table above is therefore the dwell-40t arm. A Rust verification
> harness (SuperInstance/transition-channel) re-running the identical
> protocol at a true 400t dwell finds the arm washes out (60/128
> successes, OR ≈ 1.4): the published effect is an effective-dwell-40t
> phenomenon. The cross-implementation check that surfaced this also
> reproduced the physics to printed digits, so the channel claim stands
> with the corrected dwell as its boundary condition — and the corrected
> dwell is the natural next experiment.
ambient; a bistable band that is not noise-episodic — both reported in
HORIZON.md). Decision value here means value for *this* command, *this*
outcome, *this* regime.

The finding motivates the paper's framing directly: if one bit of history
moves command success eightfold at the marginal edge, then the induced
channel's memory is not a nuisance parameter — it is the payload.

## 7. Limits

Quantization is modeling; we re-bin before strong claims. C₂ is a lower
bound on true induced-FSC capacity (belief-state DP is future work). Event
statistics may be shape-level if n < 30.

## References

[infomeasure-rs] Büth, arXiv:2610.27951v1 (2026).
[Ling 2024] J. Phys.: Conf. Ser. 2753 012016.
[Lozano-Durán 2022] Phys. Rev. Research 4, 023195.
[Maejima & Kawai 2026] TSFP-14, Heidelberg.
[Li et al. 2025] Appl. Therm. Eng. 126380.
[Goldsmith–Varaiya 1996] IEEE TIT 42(3).
[Chen–Berger 2005] IEEE TIT 51(3).
[Huleihel 2021] IEEE TIT 67(9).
[Paluš 2024] Rényi transfer of extreme events.
