#!/usr/bin/env python3
"""exp11b — TRAINING HYSTERESIS (Thor re-run, pre-registered fix: ladder capped at 1.92e-2, denser low end; see docs/PHASE-B-2026-12-27.md follow-on 1(a)(ii))
Original header follows: exp11 — TRAINING HYSTERESIS (relam programme, branch A1a).

Question: in real training, does the state of a model at a matched value of
a swept control parameter depend on the direction from which that value was
approached? This is exp04's E(nu) up/down branch structure transplanted from
the KS flow to gradient training: the swept parameter is the learning rate,
the carried state is weights + optimiser moments (the training analogue of
the ledger H in the governor experiment), and the readout is held-out loss.

Design (pre-stated in RELAM-PROGRAMME.md before any run):
- Task: tiny decoder-only transformer (d=64, 2 layers, 4 heads) learning to
  sort sequences of 10 digits (vocab 18). Fixed synthetic data; the batch
  stream at sweep position p is generated from (seed, p) so the up-sweep,
  down-sweep and reset arms all see the SAME block at matched positions
  (the governor experiment's matched-block discipline).
- LR ladder (8 phases x 250 steps, batch 64, AdamW, wd=0):
  (exp11b) 1.5e-4, 3e-4, 4.5e-4, 6e-4, 9e-4, 1.2e-3, 2.4e-3,
  4.8e-3, 9.6e-3, 1.92e-2.
- UP arm: fresh init, LR ascending. DOWN arm: continues from UP's final
  weights + optimiser state, LR descending. RESET arm: for each ladder
  position, fresh init (same seed) trained 250 steps at that LR only —
  the no-history reference (the wiped-ledger arm).
- Readout: mean cross-entropy on a fixed held-out set (1024 sequences,
  eval seed 777) at the end of each phase, computed on target tokens only.
- Determinism control: the UP arm is run twice per seed; the apparatus is
  valid on a substrate only if the two runs agree to <1e-6 relative.
- Seeds: 11, 23, 42 (house seeds). Gap(lr) = mean over seeds of
  (loss_DOWN - loss_UP); noise = sd over seeds of that gap.
- KILL CRITERION (pre-stated): training hysteresis at this scale is KILLED
  if |gap| < 2 * sd(gap) at EVERY matched LR, or if the determinism
  control fails on the substrate. It is SUPPORTED if at least one matched
  LR shows |gap| >= 2 * sd(gap) with a consistent sign across seeds.

Run: python3 exp11_train_hysteresis.py [out.json]
Deterministic given seed on a given substrate; cross-substrate bitwise
identity is NOT expected (different torch/CUDA) and is not claimed.
"""
import json, math, os, platform, statistics, sys, time

import torch
import torch.nn as nn

LADDER = [1.5e-4, 3e-4, 4.5e-4, 6e-4, 9e-4, 1.2e-3, 2.4e-3, 4.8e-3, 9.6e-3, 1.92e-2]
STEPS = 250
BATCH = 64
SEEDS = [11, 23, 42]
VOCAB = 18          # 0=PAD/BOS, 1=SEP, 2..17 digits, plus EOS reuse of 0
NDIG = 10
SEQ = 1 + NDIG + 1 + NDIG + 1   # BOS digits SEP sorted PAD/EOS slot
EVAL_N = 1024
EVAL_SEED = 777


def make_batch(seed, pos, step, n, device):
    """Deterministic batch: a function of (seed, sweep position, step) only,
    so matched positions across arms see identical data."""
    g = torch.Generator().manual_seed(seed * 100000 + pos * 1000 + step)
    digits = torch.randint(2, VOCAB, (n, NDIG), generator=g)
    sorted_d, _ = torch.sort(digits, dim=1)
    bos = torch.zeros(n, 1, dtype=torch.long)
    sep = torch.ones(n, 1, dtype=torch.long)
    seq = torch.cat([bos, digits, sep, sorted_d, bos], dim=1)
    return seq.to(device)


def make_eval(device):
    g = torch.Generator().manual_seed(EVAL_SEED)
    digits = torch.randint(2, VOCAB, (EVAL_N, NDIG), generator=g)
    sorted_d, _ = torch.sort(digits, dim=1)
    bos = torch.zeros(EVAL_N, 1, dtype=torch.long)
    sep = torch.ones(EVAL_N, 1, dtype=torch.long)
    seq = torch.cat([bos, digits, sep, sorted_d, bos], dim=1)
    return seq.to(device)


class TinySorter(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(VOCAB, 64)
        self.pos = nn.Embedding(SEQ, 64)
        layer = nn.TransformerEncoderLayer(64, 4, 128, dropout=0.0,
                                           batch_first=True)
        self.tr = nn.TransformerEncoder(layer, 2)
        self.head = nn.Linear(64, VOCAB)

    def forward(self, x):
        T = x.shape[1]
        mask = torch.triu(torch.ones(T, T, device=x.device) * float("-inf"),
                          diagonal=1)
        h = self.emb(x) + self.pos(torch.arange(T, device=x.device))
        return self.head(self.tr(h, mask=mask))


@torch.no_grad()
def evaluate(model, eval_seq):
    model.eval()
    logits = model(eval_seq[:, :-1])
    tgt = eval_seq[:, 1:]
    # loss on target tokens only: positions predicting SEP onwards
    start = NDIG + 1  # index in tgt of first sorted-digit prediction
    loss = nn.functional.cross_entropy(
        logits[:, start:, :].reshape(-1, VOCAB), tgt[:, start:].reshape(-1))
    model.train()
    return float(loss)


def train_phase(model, opt, seed, pos, lr, device):
    for pg in opt.param_groups:
        pg["lr"] = lr
    for step in range(STEPS):
        seq = make_batch(seed, pos, step, BATCH, device)
        logits = model(seq[:, :-1])
        tgt = seq[:, 1:]
        start = NDIG + 1
        loss = nn.functional.cross_entropy(
            logits[:, start:, :].reshape(-1, VOCAB), tgt[:, start:].reshape(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
    return float(loss)


def fresh(seed, device):
    torch.manual_seed(seed)
    model = TinySorter().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=LADDER[0], weight_decay=0.0)
    return model, opt


def run_seed(seed, device, eval_seq):
    out = {"seed": seed}
    # UP arm (run twice for the determinism control)
    up_runs = []
    for rep in range(2):
        model, opt = fresh(seed, device)
        losses = []
        for pos, lr in enumerate(LADDER):
            train_phase(model, opt, seed, pos, lr, device)
            losses.append(evaluate(model, eval_seq))
        up_runs.append(losses)
        if rep == 0:
            down_losses = []
            for k, lr in enumerate(reversed(LADDER)):
                pos = len(LADDER) - 1 - k
                train_phase(model, opt, seed, pos, lr, device)
                down_losses.append(evaluate(model, eval_seq))
            # align down losses to ladder order (ascending lr)
            out["down"] = list(reversed(down_losses))
    out["up"] = up_runs[0]
    out["up_repeat"] = up_runs[1]
    out["control_max_rel_diff"] = max(
        abs(a - b) / max(abs(a), 1e-9) for a, b in zip(up_runs[0], up_runs[1]))
    # RESET arm: fresh init per ladder position, that LR only
    reset = []
    for pos, lr in enumerate(LADDER):
        model, opt = fresh(seed, device)
        train_phase(model, opt, seed, pos, lr, device)
        reset.append(evaluate(model, eval_seq))
    out["reset"] = reset
    return out


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "exp11b_train_hysteresis.json"
    device = "cuda" if torch.cuda.is_available() else "cpu"
    try:
        torch.use_deterministic_algorithms(True)
        det = True
    except Exception:
        det = False
    eval_seq = make_eval(device)
    t0 = time.time()
    per_seed = [run_seed(s, device, eval_seq) for s in SEEDS]
    gaps, gap_sds = [], []
    for i, lr in enumerate(LADDER):
        g = [ps["down"][i] - ps["up"][i] for ps in per_seed]
        gaps.append(statistics.mean(g))
        gap_sds.append(statistics.stdev(g) if len(g) > 1 else 0.0)
    ctrl = max(ps["control_max_rel_diff"] for ps in per_seed)
    supported = ctrl < 1e-6 and any(
        abs(g) >= 2 * sd and sd > 0 for g, sd in zip(gaps, gap_sds))
    result = {
        "experiment": "exp11b_train_hysteresis",
        "substrate": {
            "hostname": platform.node(),
            "machine": platform.machine(),
            "torch": torch.__version__,
            "device": device,
            "device_name": (torch.cuda.get_device_name(0)
                            if device == "cuda" else "cpu"),
            "deterministic_algorithms": det,
        },
        "config": {"ladder": LADDER, "steps_per_phase": STEPS,
                   "batch": BATCH, "seeds": SEEDS, "task": "sort-10-digits",
                   "model": "tiny transformer d=64 L=2 H=4"},
        "per_seed": per_seed,
        "gap_down_minus_up": gaps,
        "gap_sd_across_seeds": gap_sds,
        "control_max_rel_diff": ctrl,
        "kill_criterion": "|gap| < 2*sd(gap) at every matched LR, or "
                          "determinism control fails -> hysteresis KILLED",
        "verdict": ("SUPPORTED at this scale" if supported else
                    "KILLED at this scale (or apparatus invalid: see control)"),
        "wall_s": round(time.time() - t0, 1),
    }
    with open(out_path, "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps({k: result[k] for k in
                      ("gap_down_minus_up", "gap_sd_across_seeds",
                       "control_max_rel_diff", "verdict", "wall_s")}, indent=1))


if __name__ == "__main__":
    main()
