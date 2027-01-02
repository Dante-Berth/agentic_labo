# R9 — the kill path of tme-hot

Registration: R9 in [PREREG.md](../../PREREG.md), written before any run. Model:
[models/tme-hot](../../models/tme-hot/README.md), a new series; nothing here is pooled with tme-cold.

Run: `PHYSICELL_ROOT=~/Documents/Git/PhysiCell uv run python experiments/2027-01-02_hot_kill_path/run_hot_kill_path.py --workers 6`

- 3 arms (desert, excluded, suppressed) × 2 conditions (attack on, off) × 5 seeds = 30 calls, 24 h,
  hourly frames, one episode read. Same 5 seeds (hashed from `R9`) in every cell of the design.
- Attack off = `attack_rate` (T cell → tumor) written to 0 in the run's own copy of the settings,
  read back from that copy and stored in the record (`attack_rate_read_back`).
- Verdict reads only the tumor count at 24 h. Claim 1: paired on − off ≤ −20 cells in every arm,
  all 5 seeds negative; fault if any arm is above −5. Claim 2: desert − suppressed (on) > 2 pooled
  sd; killed within 1 sd or wrong sign.
- Gates: D on opening, A in every call (8 rules), B on desert attack on. No gate C: no field.
- Sources of the constants: [docs/SOURCES.md](../../docs/SOURCES.md).
- Graders are tested in [test_tme_hot.py](../../agentic_labo/tests/test_tme_hot.py), including a
  deliberately broken input (attack on equals attack off must be a fault, not a finding).
