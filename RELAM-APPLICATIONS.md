# RELAM-APPLICATIONS — where the hysteresis fact changes practice

*Written 2026-12-27, alongside the opening of the relam programme
(RELAM-PROGRAMME.md). En-GB spelling. This map is deliberately honest
about its own epistemic status: each entry separates what is measured
from what is extrapolated, and says which is which.*

## The fact being applied

In every governed system we have swept in both directions so far, the
outcome at a control value depends on the direction the value was
approached from, because the system carries state (a ledger, weights,
a cache, a population) that the control value alone does not describe.
Two corollaries, both measured on real systems on 2026-12-27:

1. **The gap is largest mid-boundary.** At the extremes of the control
   range the branches agree; the disagreement peaks in the transition
   zone (85 percentage points at θ = 0.50 on the Thor governor sweep;
   50 points in the ProArt replication).
2. **Reset restores state, not behaviour.** A wipe can be verified to
   restore the carried state exactly, and the system still does not
   return to its original operating point. The operating point is a
   property of the trajectory, not of the control value.

The practical consequence is uniform across domains: **any procedure
that tunes, certifies, or resets a governed system by sweeping in one
direction only — or by testing the reset state rather than the reset
behaviour — is measuring half the system.** The relam audit (up-sweep,
down-sweep, wiped control, two-part reset verdict) is the cheapest
complete measurement. The `relam-audit` crate packages it.

## Applications

### 1. LLM training schedules

- **What changes in practice:** learning-rate and budget schedules are
  normally validated as static curves ("loss at LR x"). If the loss at
  a given LR depends on whether the run arrived there ascending or
  descending — and on whether a mid-training checkpoint restore
  actually restores behaviour — then schedule search, LR-range tests,
  and checkpoint-restart procedures are all systematically mismeasured
  by one-directional probes.
- **What an audit measures:** matched-LR loss gaps between UP, DOWN,
  and RESET arms across seeds, against a pre-stated |gap| ≥ 2·sd
  criterion, with a determinism control proving the apparatus itself
  is not the noise source.
- **Fleet-testable now:** YES — this is programme Branch 1. First
  result (2026-12-27): supported on the ProArt RTX 4050 at tiny scale
  (gap −0.594 ± 0.027 at LR 3e-4); killed on Thor by a chaotic
  stability-edge rung, re-run with a capped ladder in progress.
  Scaling beyond toy models is future work, stated as such.

### 2. Inference-serving governors (rate limits, token budgets, admission control)

- **What changes in practice:** a governor tuned by tightening a
  threshold until refusals look right will land on a different
  operating point than the same threshold reached by loosening —
  measured: at θ = 0.50 the same governor refused 15% approaching from
  above and 100% approaching from below on identical workload. Capacity
  plans and SLA promises made from one-directional tuning are wrong by
  up to the size of the gap.
- **What an audit measures:** refusal/acceptance rate at matched θ on
  both branches over a fixed cached workload; the reset verdict after
  a ledger wipe (the standard "just restart the limiter" remedy).
- **Fleet-testable now:** YES — measured twice (Thor + ProArt, two
  different proposer models). This is the most mature application.

### 3. CRDT and distributed-sync tuning

- **What changes in practice:** sync aggressiveness (our deadband δ)
  has a cliff: at δ = 2, sync traffic falls 65× for 1.86× staleness;
  at δ ≥ 4 syncs nearly stop. A parameter with a cliff is a boundary,
  and boundaries are where approach direction matters — a fleet that
  tightens δ into the cliff from below and one that backs out of it
  from above may sit in different regimes at the same δ.
- **What an audit measures:** bytes synced and staleness at matched δ
  on both sweep directions across a partition/heal cycle; whether a
  state reset (fresh replica) rejoins at the original operating point.
- **Fleet-testable now:** PARTLY — the δ cliff and the escrow results
  are measured (Thor CRDT revisit, 4,096 replicas); the directional
  sweep of δ itself is designed (programme Branch 2) but not yet run.

### 4. Battery and thermal control

- **What changes in practice:** charge/discharge controllers and
  thermal governors are the classical home of hysteresis (it is often
  designed-in as a deadband), but the *learned* and *adaptive*
  controllers now shipping in devices accumulate state their datasheets
  do not describe. A thermal governor that throttles at a temperature
  reached by heating may not un-throttle symmetrically on cooling once
  its estimator state has adapted.
- **What an audit measures:** throttle/limit engagement at matched
  temperature or state-of-charge on heating vs cooling ramps; behaviour
  after a controller reset at the same physical state.
- **Fleet-testable now:** NO — we have no instrumented battery/thermal
  test rig. The Arduino Uno Q on the ProArt is a plausible future
  bench (real sensor + actuator loop) once its bring-up completes.
  Until then this entry is an extrapolation, labelled as such.

### 5. Network congestion control

- **What changes in practice:** congestion controllers (and the queues
  they drive) are governed systems with carried state; the networking
  literature already knows pieces of this as bufferbloat and
  incast hysteresis. What relam adds is the audit discipline: a
  controller certified by ramping load up may behave differently at
  the same offered load on the way down, and a queue reset (drop the
  buffer) is a state reset whose behavioural restoration is assumed,
  not measured.
- **What an audit measures:** throughput/loss/latency at matched
  offered load on up vs down ramps; post-reset behaviour at matched
  load.
- **Fleet-testable now:** PARTLY — trivially simulable and the fleet
  has the machinery, but no experiment is designed yet. Speculative
  until Branch 2 picks it up or drops it.

### 6. Robotics and process control loops

- **What changes in practice:** PID-adjacent and learning-based
  controllers are tuned by sweeping gains; friction, backlash, and
  thermal drift already make real plants path-dependent, and an
  adaptive layer adds carried state on top. A gain set validated on
  an ascending sweep can be the wrong gain set for a plant that
  arrives at the operating point from the other side — and "reset the
  controller" is the standard field remedy whose behavioural half is
  exactly what our two-part verdict tests.
- **What an audit measures:** tracking error / stability margin at
  matched gains on both sweep directions; post-reset behaviour at
  matched plant state.
- **Fleet-testable now:** NO physical plant on the fleet yet. The Uno
  Q (once programmable) plus a motor/fan load is the obvious first
  rig. Extrapolation until then.

## What would make this map wrong

If directional gaps shrink to noise as systems scale — if the effect
is a small-system artefact — most entries above collapse to "measure
both directions anyway; it costs little." The programme's kill
criteria are written to find that out early: Branch 1's scale-up runs
and Branch 2's channel characterisation are the tests. This map will
be revised as verdicts land, and entries that die will be marked dead,
not quietly removed.
