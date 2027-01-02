# tme-hot — tme-cold with sourced T-cell motility and a kill path

Built by [build.py](build.py), declared in [model.toml](model.toml). It is a **new series**
([L7](../../LAWS.md)): nothing measured on [tme-cold](../tme-cold/README.md) is comparable with it,
and R6 and R7 remain tme-cold's baseline.

**Why.** On tme-cold the T cell moves at 0.1 µm/min and no cell kills, so no reading there could
say whether a tumor turns hot. The constants that changed, each marked sourced or chosen, are in the
table at the top of [build.py](build.py); the articles behind them, with how far each was verified,
are in [docs/SOURCES.md](../../docs/SOURCES.md).

**Same as tme-cold:** the three cell files (byte copies), the domain, the voxel, the horizon, the
seven original rules. **Still chosen and still open:** the cell volume of 3 µm³, the chemokine
range, the barrier (a ring of macrophages, not a wall), the damage-to-death rule.

Registered study: R9 in [PREREG.md](../../PREREG.md), run in
[experiments/2027-01-02_hot_kill_path/](../../experiments/2027-01-02_hot_kill_path/).
