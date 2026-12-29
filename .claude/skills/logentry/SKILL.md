---
name: logentry
description: Session-end research-log protocol for this repository — append a dated entry to RESEARCH_LOG.md, copy its one-line verdict into VERDICTS.md, promote anything that generalizes to LAWS.md or closes to CLOSED.md, update NEXT.md, then commit only those files. Run at the end of any session that produced a result (a batch finished, a number was measured, a hypothesis died) or when the user types /logentry.
---

# Writing the log entry

The log is the repository's memory and it outranks every other document here. A result that is
not logged did not happen, and will be measured again by someone — usually the same person, three
weeks later, having forgotten.

Run this at the end of any session that produced a result. Do not wait to be asked: a session that
measured something and ended without an entry has lost the measurement's conditions, which are the
part that cannot be reconstructed.

## Step 1 — Gather from this session, not from memory

Read back what actually ran in this session: the commands, their output, the run directories, the
numbers. Do not reconstruct from recollection and do not copy from a previous entry.

Specifically, collect:

- the command, verbatim, with its arguments;
- the machine, the core placement, and the number of seeds;
- the engine branch and its commit — a number measured on a `<model>-model` branch is not a number
  about `accelerated`, and neither is a number about `upstream` ([L7](../../../LAWS.md));
- the numbers, each with mean ± sd over seeds and its n;
- which gates passed, and whether any was skipped.

A number without its n and its spread does not go in. "Roughly 15% faster" is not a measurement.

## Step 2 — Append the entry

Append to [RESEARCH_LOG.md](../../../RESEARCH_LOG.md). Never edit an earlier entry: a later entry
corrects an earlier one and says which.

```markdown
## <date> — <what the session settled, as a claim>

**Ran.** <command, machine, seeds, wall time>
**Measured.** <numbers, each mean ± sd, with n>
**Reading fixed beforehand.** <the registered criterion, or "none — exploratory">
**Verdict:** <one sentence>
```

The title is a claim, not a topic. "Calibration study" tells a future reader nothing; "ABC-SMC
needs 4x the budget of CMA-ES for the same held-out score" tells them whether to read on.

The **`**Verdict:**` line is mandatory** and has to stand alone, because it is the only part
copied elsewhere. A verdict that reads "see above" is not a verdict.

Write the negative half. A search that found nothing, a gate that failed, a method that did not
converge — these are results and they are cheaper to record than to rediscover. A session that
failed to measure what it set out to measure writes an entry saying so.

## Step 3 — Copy the verdict to the index

Add one row to [VERDICTS.md](../../../VERDICTS.md), newest first, pointing back into the log. A
question that was asked and stayed open gets a row too, marked `OPEN`, so nobody asks it twice by
accident.

## Step 4 — Promote, or close

- **Generalizes beyond its run?** Propose it as a law in [LAWS.md](../../../LAWS.md), with the
  measurement that bought it. Most proposals should die here — that is what the file is for. A law
  that is really a single result stated loudly makes every later reading worse.
- **Kills a direction?** Move it to [CLOSED.md](../../../CLOSED.md) with the re-open condition, when
  one is reserved. A closure without a re-open condition is fine; a closure that is secretly
  reversible is not.
- **Closes a registration?** Flip its status in [PREREG.md](../../../PREREG.md). Confirmed, killed and
  inconclusive are all closures.

## Step 5 — Update the plan

[NEXT.md](../../../NEXT.md) holds the plan in force and only that. A step the session finished leaves
the file; its detail is already in the log. A step the session showed to be harder than written
gets rewritten, not annotated.

If the log and `NEXT.md` now disagree, the log is right and the plan is stale. Fix the plan.

## Step 6 — Consistency check

Before committing, verify by reading, not by assuming:

- every number in the entry appears in the session's actual output;
- the engine commit named in the entry is the one that ran;
- no claim of a speedup lacks its correctness check ([L1](../../../LAWS.md));
- no number from one model series is quoted about another ([L7](../../../LAWS.md));
- the verdict line answers the question in the title.

## Step 7 — Commit only the result's files

```
[log] <the result, in one line>
```

Commit `RESEARCH_LOG.md`, `VERDICTS.md`, and whichever of `LAWS.md`, `CLOSED.md`, `PREREG.md`,
`NEXT.md` changed — plus the experiment folder's own files. Nothing else. A log commit that also
carries a code change makes both unrevertable.

On `main`. **Never push.** Pushing is the owner's decision, every time.

## What does not go in the log

- Anything the code already records. The log explains a result; `git log` records a change.
- Plans. Those are `NEXT.md`.
- An opinion about what to do next without a measurement behind it.
- A number copied from another repository. Cite it where it was measured and say so; re-measuring
  it here is a different entry.
