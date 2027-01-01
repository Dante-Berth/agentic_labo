# R7 — T-cell channel at 72 h

Registration: [PREREG.md](../../PREREG.md) R7. Runner: `run_cold_72h.py`, built on the functions of
[R6's runner](../2026-12-31_cold_baseline/run_cold_baseline.py) (imported, not copied). Differs from
R6 in the horizon (4320 min) and in reading four frames (0, 24, 48, 72 h) instead of two.

    uv run python experiments/2027-01-01_cold_72h/run_cold_72h.py --workers 6
