# RELAM-PROGRAMME — the standing relam research programme

*Opened 2026-12-27 at Casey's direction: "keep working with the relam, it's
an important project and we are just at its infancy — the science behind
this could become a completely new part of training technology among other
things." This document is the programme's research tree: every branch has a
design and pre-stated kill criteria BEFORE runs begin. Process is recorded
in the body of each write-up, not appended afterwards. En-GB spelling.*

## What relam has established so far (the ground we stand on)

- In the KS flow, the laminar↔turbulent boundary is an information channel:
  cross-domain capacity peaks at the boundary (1.74 bits at L=8π vs 0.05 in
  chaos, exp05), and the E(ν) branches differ by approach direction —
  the memory gap survives 200t holds (exp04).
- On a REAL governed system (Thor, Qwen3-Coder-30B behind a ledger
  governor, 2026-12-27): hysteresis confirmed — refusal-rate gap at matched
  θ peaks at **85 percentage points** (θ=0.50) against a pre-stated kill
  threshold of 21.2pp. The ledger wipe verifiably resets the *state*; it
  does **not** restore the original *behaviour* at strict θ (reset arm 0%
  refusal where the up-sweep showed 100%). Operating point is a property of
  the trajectory, not of the control value alone.
- The return direction is the under-instrumented half everywhere we have
  looked. That asymmetry is the programme.

## Substrate rule (standing)

Every experiment runs on at least two substrates where feasible — Thor
(ARM, NVIDIA Thor GPU, 122 GiB unified) and the ProArt RTX 4050 (x86,
6 GiB, small-VRAM discipline) — with identical seeds and code. **A result
that holds on only one substrate is a substrate fact, not a theory fact**,
and is reported as such.

---

## Branch 1 — TRAINING TECHNOLOGY (the headline branch)

Thesis under test: training is a governed dynamical system with a control
parameter, a carried state (weights + optimiser moments), and a readout
(loss/quality). If relam is a real phenomenon and not a flow metaphor, the
same three signatures must appear in training: approach-direction branches,
a reset that restores state but not behaviour, and an approach-direction
(curriculum) effect.

### 1(a) LR / budget sweep hysteresis — FIRST EXPERIMENT (Phase B, running)

Design: tiny decoder-only transformer (d=64, 2 layers, 4 heads) sorting
10-digit sequences; LR ladder 3e-4 → 3.84e-2 (8 phases × 250 steps,
batch 64, AdamW); UP arm ascending from fresh init, DOWN arm continuing
from UP's final weights + optimiser state, RESET arm fresh init per rung
(the no-history reference); matched data blocks per sweep position;
held-out loss readout; determinism control = UP run twice. Seeds 11/23/42.
Runs on BOTH substrates (Thor + ProArt 4050).

**Kill criterion (pre-stated):** |loss gap (down − up)| < 2× the
across-seed sd of the gap at EVERY matched LR → training hysteresis is
killed at this scale. Determinism control failure invalidates the
apparatus on that substrate, not the claim.

Follow-ons once (a) lands, in order: (i) swap the swept parameter to a
*token/step budget* per phase (the governor's θ in training dress);
(ii) scale ladder — 10M and 100M-parameter models on the Thor, where the
carried state is large enough that branch separation, if real, should
grow rather than wash out; (iii) ramp-rate dependence (phase length
250 → 2000 steps): the flow result says the gap is rate-dependent and
survives long holds — training must show the same or the analogy breaks.

**Amendment (2026-12-27, after Phase B):** before scaling, re-run (a)
with the ladder capped at 1.92e-2 and a denser low end. Phase B showed
the uncapped top rung (3.84e-2) sits at the stability edge: whether a
seed's UP arm diverges there is chaotically substrate-dependent, and a
diverged inheritance poisons the DOWN arm (Thor verdict was killed by
the resulting variance; ProArt supported cleanly). Any relam training
claim must state its distance from the stability edge. Full record:
`docs/PHASE-B-2026-12-27.md`.

### 1(b) Checkpoint reset: state vs behaviour

Design: train to a mid-run checkpoint; branch A continues untouched;
branch B restores the checkpoint weights but with FRESH optimiser state
and a wiped LR-schedule position (the training analogue of the wiped
ledger); branch C restores weights + optimiser exactly (control). Compare
A/B/C loss trajectories and final quality at matched total steps.
Prediction from the governor result: B ≠ A behaviourally even though B's
weights are bit-identical to the checkpoint; C = A bit-for-bit.

**Kill criterion:** if B tracks A within seed noise at every matched step
after the restore, the reset claim does not transfer to training — killed
for this branch, recorded as such.

### 1(c) Curriculum as approach direction

Design: difficulty as the control parameter. Easy→hard and hard→easy
curricula over the same task family and the same total budget, with a
matched-difficulty probe set read at every phase boundary — the E(ν)
branches of training. The relam prediction is not "easy→hard wins" (that
is ordinary curriculum learning); it is that the probe loss at MATCHED
difficulty differs by approach direction, and that the difference is
largest near the model's current capability boundary (the laminar↔
turbulent edge of the task space), not at the extremes.

**Kill criterion:** matched-difficulty probe gaps within seed noise
everywhere, or gaps largest at the extremes rather than mid-boundary →
the relam reading of curriculum is killed; what remains is ordinary
curriculum learning, which needs no new science.

---

## Branch 2 — CHANNEL CHARACTERISATION on real systems

The original claim — information capacity peaks at the boundary — has so
far been measured in the KS flow and (as hysteresis, not capacity) in one
governor. This branch measures the *capacity* form on real systems:

- **Inference serving:** mutual information between a governed server's
  admission pattern and its offered load, swept across the governor θ;
  prediction: the admission channel's capacity peaks at the θ where the
  refusal gap peaks (mid-boundary), not at the permissive or strict ends.
- **CRDT sync:** deadband-sync's δ is a boundary knob with a measured
  cliff at δ≥4 (syncs nearly stop). Instrument the sync channel's
  information rate across δ on the Thor-scale revisit harness (N up to
  4096); prediction: information per byte peaks just below the cliff.
- **Cascade tiers:** each tier of the perception cascade is a channel
  with a diff-gate; measure per-tier capacity vs gate threshold and test
  whether the system's total capacity is maximised when each tier sits at
  its own boundary rather than uniformly permissive/strict.

**Kill criterion (branch-level):** if capacity is monotone in the control
parameter on two of the three systems, the boundary-peak claim is a
flow-specific fact, not a systems law — the branch narrows to the flow
and says so.

## Branch 3 — RETURN-DIRECTION INSTRUMENTATION (the "relam audit")

Doctrine: every governed system we ship gets its down-sweep measured, not
just its up-sweep. The audit is a fixed pattern, applied as a design
requirement to constraint-governor, deadband-sync, and future governed
crates:

1. **Up-sweep** — control parameter permissive → strict, fresh state.
2. **Down-sweep** — strict → permissive on the SAME carried state.
3. **Wiped control** — state reset, down-sweep values re-run fresh.
4. **Gap report** — per matched control value: up vs down vs wiped,
   gap vs a pre-stated noise estimate, and the reset verdict stated in
   two parts (state restored? behaviour restored?) — never as one word.

An audit that finds no gap is a publishable result, not a failure of the
audit. First application beyond the original governor: the ProArt
replication below (Phase B), which is simultaneously Branch 3's second
audit and the substrate-independence check of the 85pp gap.

---

## Phase B — first runs (2026-12-27, this programme's opening moves)

1. **exp11 (Branch 1a)** on Thor AND ProArt 4050, identical seeds/code.
2. **Governor replication (Branch 3)** on the ProArt's local model
   (Ollama gemma2:2b): identical prompt stream (seed 20261227), identical
   governor (C=6000, same θ ladder, same sweep code) — only the model and
   substrate change. Success bar pre-stated: gap direction the same and
   peak gap the same order of magnitude as Thor's 85pp; an exact match is
   NOT expected and would itself be suspicious (different γ distribution).

Results are written into `experiments/` + `results/` of this repo and
into the constraint-native-papers programme record, with the process —
including dead ends and apparatus failures — in the body.

## Standing cautions

- Read-only probes where possible: an actuating probe can manufacture
  the hysteresis it measures (relam-boundaries finding). Training runs
  are actuating by nature — that is why the matched-block and
  determinism-control disciplines are not optional.
- Asserted numbers from any seed document are claims until re-measured
  (the muse5 permutohedral lesson). This programme re-measures; it does
  not inherit.
