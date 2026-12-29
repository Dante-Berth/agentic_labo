# Research log

Append-only. One entry per session that produced a result: a run finished, a number was
measured, a hypothesis died. Nothing is edited after it is written — a later entry corrects an
earlier one and says which.

A logged, gated result beats every other document in this repository. When this file and
`NEXT.md` disagree, this file is right and `NEXT.md` is stale.

**Format.** Every entry carries a date, a title, what was run, the numbers with their spread,
and a mandatory one-line `**Verdict:**`. The verdict is the only part copied to
[VERDICTS.md](VERDICTS.md), so it has to stand alone.

```markdown
## 2026-12-29 — <what the session settled>

**Ran.** <command, machine, how many seeds, how long>
**Measured.** <numbers, each with mean ± sd and n>
**Reading fixed beforehand.** <the criterion, or "none — exploratory">
**Verdict:** <one sentence that answers the question or says it stayed open>
```

A session that measured nothing writes no entry. A session that failed to measure what it
intended writes an entry saying so — a dry hole is a result, and an unrecorded dry hole gets
dug twice.

---

## 2026-12-29 — Repository opened

**Ran.** Nothing. This entry records the starting state so later entries have a baseline.

**Inherited, measured elsewhere.** The numbers carried from the PhD repository are listed in
[README.md](README.md) with their run conditions. They were measured on the thesis model, not
on anything in this repository, and none of them transfers by assumption.

**Inherited, not measured.** Two gaps are open from the first day, both recorded in
[NEXT.md](NEXT.md):

- The cold model (`PhysiCell_cold`, branch `cold-model`, `d546d2d5`) runs at
  `dt_diffusion = 0.1`, a working value that was never confirmed. The paired harness that would
  confirm it exists (`exploration/immune_gym/dt_stat.py`) and has not been run to a conclusion
  on that model. On the thesis model the validated value is 0.05, at 160 paired seeds — a
  different model, so it does not carry.
- `cold-model` (`d546d2d5`) descends from `PhysiCell_vroom_vroom` `main` (`516fb300`). Which of
  the fork's accelerations it inherited is untested: the two trees have not been compared.

**Verdict:** The repository starts with two unmeasured speed claims in its own dependency, both
of which [LAWS.md](LAWS.md) L1 forbids relying on until a correctness check passes.
