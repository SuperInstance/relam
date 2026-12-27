# exp11b — Training hysteresis, Thor re-run with pre-registered fix

**Date:** 2026-12-27 (run 14:02–14:08 AKST) · **Substrate:** Thor (NVIDIA Thor, aarch64, torch 2.11.0, `~/ml/.venv`)
**Fix applied (docs/PHASE-B-2026-12-27.md follow-on 1(a)(ii)):** ladder capped at 1.92e-2 (the 3.84e-2 rung that diverged chaotically on Thor in exp11 is removed) and denser low end added. Original `exp11_train_hysteresis.py` unmodified; this run is the new file `exp11b_train_hysteresis.py`. Everything else identical: seeds 11/23/42, 250 steps/phase, batch 64, arms UP / DOWN / RESET, same kill criterion.

**Final ladder (10 rungs):** 1.5e-4, 3e-4, 4.5e-4, 6e-4, 9e-4, 1.2e-3, 2.4e-3, 4.8e-3, 9.6e-3, 1.92e-2

## Verdict: **SUPPORTED at this scale**

Determinism control passed, and |gap| ≥ 2·sd with a consistent (negative) sign across all seeds at the four lowest LRs.

## Determinism control

UP arm run twice per seed: **control_max_rel_diff = 0.0** — bit-identical on all three seeds. Apparatus valid on Thor's torch build.

## Per-LR gaps (DOWN − UP, mean ± sd across seeds 11/23/42)

| LR | gap ± sd | \|gap\|/sd | passes 2·sd? |
|---|---|---|---|
| 1.5e-4 | −1.2800 ± 0.0305 | 42.0 | ✅ |
| 3e-4 | −0.2692 ± 0.0216 | 12.5 | ✅ |
| 4.5e-4 | −0.0948 ± 0.0136 | 7.0 | ✅ |
| 6e-4 | −0.0293 ± 0.0088 | 3.3 | ✅ |
| 9e-4 | −0.0101 ± 0.0089 | 1.1 | — |
| 1.2e-3 | −0.0042 ± 0.0117 | 0.4 | — |
| 2.4e-3 | −0.0131 ± 0.0320 | 0.4 | — |
| 4.8e-3 | −0.0055 ± 0.0151 | 0.4 | — |
| 9.6e-3 | −0.0517 ± 0.0965 | 0.5 | — |
| 1.92e-2 | −0.1885 ± 0.3137 | 0.6 | — |

Sign is negative at every rung (DOWN ends with lower held-out loss than UP at matched LR); per-seed gaps are sign-consistent at all four passing rungs. At 3e-4 — the LR where ProArt exp11 found −0.594 ± 0.027 — Thor exp11b finds −0.269 ± 0.022: same sign, same conclusion; magnitude differs because the ladder history differs (the extra 1.5e-4 rung precedes it). The Thor exp11 KILL is therefore attributable to the removed top rung, as the pre-registered diagnosis held: with the ladder capped, Thor agrees with ProArt.

## Divergence incidents

- **No NaNs / no full divergences** in any seed or arm (contrast exp11 on Thor, where seed 11 diverged chaotically at 3.84e-2 and inflated every sd to ~0.87–0.90).
- Seed 11, UP arm, top rung 1.92e-2: loss jumped 0.025 → 0.864 — a partial blow-up at the (now) top rung; its DOWN phase at 1.92e-2 partially recovered to 0.313. This single incident is what inflates the sd at 1.92e-2 (0.314) and, via carry-over, at 9.6e-3.
- Seed 42, UP arm, 9.6e-3: transient spike to 0.150 (neighbours ~0.01–0.11), recovered at the next rung (0.115).
- The ~1.25–1.31 losses at 1.5e-4 in UP/RESET are **not** divergence: 250 steps at the smallest LR simply undertrains; UP and RESET agree there exactly, as they must at the first rung.

## Wall time

**347.1 s** on Thor GPU (script-reported; includes UP×2 + DOWN + RESET for all 3 seeds).

## Booking note

No `schedule/` board exists under `~/workspace/agent-inbox`; the board lives at `~/workspace/agent-inbox-coord/schedule/thor.md`. Its last rows (thor-revisit-crdt, check-by 22:42 UTC; thor-expansion-20261227, check-by 23:10 UTC, CPU/API-light with tiny GPU bursts) were still nominally live at run start (22:59 UTC). Per the task's fallback for unclear booking infra, the job was kept small (~6 min GPU, detached, no resident services touched) and no board commit was made — parent may retro-book.

## Files

- `exp11b_train_hysteresis_thor.json` — full results, same schema as the original exp11 result files (experiment name `exp11b_train_hysteresis`).
- `exp11b_train_hysteresis.py` — the exact script run (copy also left on Thor at `~/relam-exp11b_train_hysteresis.py`, results at `~/exp11b_train_hysteresis_thor.json`).
