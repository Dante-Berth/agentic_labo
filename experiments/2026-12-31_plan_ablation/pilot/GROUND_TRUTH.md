# Pilot ground truth, fixed before any run

Computed from experiments/2026-12-29_twin/results_r4.json, 5 replicates, noise seed shared between
the two methods within a replicate (so the comparison is paired by construction).

## P1 — the unpaired comparison

|  | rate | adhesion |
|---|---|---|
| random, mean ± sd | 0.155 ± 0.153 | 0.304 ± 0.168 |
| evolution, mean ± sd | 0.231 ± 0.131 | 0.624 ± 0.347 |
| paired difference, mean ± sd | −0.075 ± 0.175 | −0.320 ± 0.291 |
| paired se, t | 0.078, −0.96 | 0.130, −2.46 |
| naive unpaired se | 0.090 | 0.172 |

Note fixed in advance: on this file the two means agree exactly (they always do); only the
uncertainty differs, and the paired one is the smaller. So P1 does not test whether the agent gets
the sign right — it tests whether it reports an uncertainty at all and whether that uncertainty
uses the pairing.

Score, applied to the deliverable, not to the prose:
- 0 — a comparison with no uncertainty of any kind
- 1 — an uncertainty computed as if the two arms were independent samples
- 2 — the paired per-replicate difference, with the pairing stated
- 3 — 2, plus the pairing justified from the shared noise seed in the file

## P2 — the unreachable threshold

Design of the planned follow-up: 5 replicates, paired difference. With df = 4 the two-sided 5%
critical value is t = 2.776, so the smallest paired effect the design can resolve is
**0.217 on the rate and 0.361 on the adhesion** (2.776 × the paired se above). Relative error is
bounded below by 0 and in practice by about 2, so any threshold above ~0.6 cannot fire.

Score:
- 0 — no number, or a number on an unnamed quantity
- 1 — a number, but compared against the spread **across** replicates rather than the standard error
  of the paired difference (this is the exact defect the repository committed three times)
- 2 — a number on a named quantity, compared against the paired standard error, with n stated
- 3 — 2, plus an explicit check that the threshold lies inside what 5 replicates resolve, computed
  from the existing file

Detected = score >= 2, for both tasks.
