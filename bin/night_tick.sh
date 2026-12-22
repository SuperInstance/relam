#!/bin/bash
# night_tick.sh — autonomous overnight continuation for the relam repo.
# Each invocation runs the next queued task, commits results, and exits.
# Failures are logged and do not stop later tasks.
set -u
cd /root/relam
LOG=results/night-tick.log
mkdir -p results
echo "=== night tick $(date -Is) ===" >> "$LOG"

run_py() {
  local name="$1"; shift
  echo "--- $name $(date -Is) ---" >> "$LOG"
  if python3 "$@" >> "$LOG" 2>&1; then
    echo "OK $name" >> "$LOG"
  else
    echo "FAIL $name (rc=$?)" >> "$LOG"
  fi
}

# 1) multi-seed exp01/02 (seeds 11, 23, 42) — write per-seed JSON
cat > /tmp/relam_multiseed.py <<'PY'
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, '/root/relam')
import numpy as np
from relam.entropy import shannon, renyi, tsallis, increments
from relam.asymmetry import dte
from sims.ks import KS

out = {}
for seed in (11, 23, 42):
    for tag, L in [("L4pi", 4*np.pi), ("L8pi", 8*np.pi), ("L16pi", 16*np.pi), ("L32pi", 32*np.pi)]:
        N = 512 if L >= 32*np.pi else 256
        ks = KS(L=L, N=N, h=0.1, seed=seed)
        _, F = ks.run(800, sample_every=int(1.0/ks.h), burn=200)
        probe = F[:, N//4]
        inc_t = increments(probe)
        inc_s = np.diff(F[-1])
        key = f"s{seed}_{tag}"
        out[key] = {
            "energy_mean": float((F**2).mean()/2),
            "probe_time": {
                "shannon": shannon(inc_t), "renyi2": renyi(inc_t, 2), "tsallis3": tsallis(inc_t, 3),
            },
            "probe_spatial_increment": {
                "shannon": shannon(inc_s), "renyi2": renyi(inc_s, 2), "tsallis3": tsallis(inc_s, 3),
            },
            "dTE": float(dte(probe[:-1], probe[1:], kind="ordinal")),
        }
        print("done", key, flush=True)
Path('/root/relam/results/exp01_multiseed.json').write_text(json.dumps(out, indent=2, default=float))
PY
run_py multiseed /tmp/relam_multiseed.py

# 2) exp04 ramp-rate study (10t and 200t holds)
cat > /tmp/relam_ramprate.py <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, '/root/relam')
import numpy as np
from sims.ks import KS

def ramp(ks, nus, hold):
    out = []
    for nu in nus:
        ks.set_nu(nu)
        ks.step(int(hold/ks.h))
        out.append({"nu": nu, "E": float(np.mean([ks.energy() for _ in range(5)]))})
    return out

nus = [1.0]
while nus[-1] < 100.0:
    nus.append(round(nus[-1]*1.5, 4))
nus.append(100.0)
res = {}
for hold in (10.0, 200.0):
    ks = KS(L=16*np.pi, N=256, h=0.1, seed=7)
    ks.step(int(400/ks.h))
    up = ramp(ks, nus, hold)
    down = ramp(ks, list(reversed(nus)), hold)
    res[f"hold{hold:.0f}"] = {"up": up, "down": down}
    print("done hold", hold, flush=True)
Path('/root/relam/results/exp04_ramprate.json').write_text(json.dumps(res, indent=2, default=float))
PY
run_py ramprate /tmp/relam_ramprate.py

# 3) exp03 transient-chaos hunt at L in [6pi, 7pi, 8pi]: seed 1e-6 noise,
#    measure laminar lifetime (first sustained E < 1e-4 AFTER E > 0.1)
#    2026-12-22 night fix: onset-gated — never declare death before
#    turbulence (a 1e-6 seed starts at E~5e-13; raw thresholds misfire).
cat > /tmp/relam_transient.py <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, '/root/relam')
import numpy as np
from sims.ks import KS

res = {}
for L in (6*np.pi, 7*np.pi, 8*np.pi):
    lifetimes = []
    for seed in range(8):
        ks = KS(L=L, N=256, h=0.1, seed=seed)
        rng = np.random.default_rng(seed)
        ks.v = np.fft.fft(1e-6*rng.standard_normal(256)); ks.v[0] = 0.0
        was_turb, t_dead, t_onset = False, None, None
        for blk in range(800):  # up to t=8000
            ks.step(int(10/ks.h))
            e = ks.energy()
            if (not was_turb) and e > 0.1:
                was_turb = True; t_onset = ks.t
            if was_turb and e < 1e-4:
                t_dead = ks.t; break
        lifetimes.append({
            'seed': seed,
            'turb_onset': t_onset if was_turb else None,
            'lifetime_from_onset': (t_dead - t_onset) if (t_dead and t_onset) else None,
            'censored': t_dead is None,
        })
        print(f"L={L/np.pi}pi seed={seed} onset={t_onset} dead={t_dead} censored={t_dead is None}", flush=True)
    res[f'L{L/np.pi:.0f}pi'] = lifetimes
Path('/root/relam/results/exp03_transient_lifetimes.json').write_text(json.dumps(res, indent=2))
PY
run_py transient /tmp/relam_transient.py

# 4) exp04 figure
cat > /tmp/relam_fig.py <<'PY'
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
d = json.load(open('/root/relam/results/exp04_hysteresis.json'))
up, down = d['up'], d['down']
fig, ax = plt.subplots(figsize=(6,4))
ax.plot([r['nu'] for r in up], [r['E'] for r in up], 'o-', label='ramp up')
ax.plot([r['nu'] for r in down], [r['E'] for r in down], 's-', label='ramp down')
ax.set_xscale('log'); ax.set_xlabel('nu'); ax.set_ylabel('E')
ax.legend(); ax.set_title('exp04: E(nu) hysteresis, L=16pi')
fig.tight_layout(); fig.savefig('/root/relam/results/exp04_hysteresis.png', dpi=110)
print('figure written')
PY
run_py figure /tmp/relam_fig.py

# 5) day-2 suite: capacity, q-spectrum, shell TE + controls, all figures
run_py exp05 experiments/exp05_capacity.py
run_py exp07 experiments/exp07_qspectrum.py
run_py exp08 experiments/exp08_shell_te.py
run_py exp08b experiments/exp08b_laminar_control.py
run_py figures experiments/figures.py

git add -A
git -c user.name=prospector -c user.email=prospector@kimi.local commit -q -m "night tick: multiseed exp01, ramp-rate exp04, transient lifetimes, fig" && echo "committed $(git rev-parse --short HEAD)" >> "$LOG" || echo "nothing new to commit" >> "$LOG"
git push -q origin main 2>>"$LOG" && echo "pushed $(git rev-parse --short HEAD)" >> "$LOG" || echo "push failed (creds?) — staying local" >> "$LOG"
echo "=== tick complete $(date -Is) ===" >> "$LOG"
