---
name: prereg
description: Register a hypothesis in PREREG.md before the data exist — hypothesis, success number, kill number, control, power, and every quantity that will be read — then run it and close the loop in the log. Use before any calibration study, any training comparison, any claim about a policy, and whenever the user types /prereg.
---

# Pre-registering a study

**Why this exists for a simulator specifically.** A simulation can be re-run until it agrees, at
no cost but CPU time, and a spatial summary can be chosen after seeing the result. Neither leaves a
trace in the final number, and neither feels like cheating while it happens: the first looks like
debugging, the second looks like choosing the right metric. Writing the reading down beforehand is
the only cheap defence, and it costs one paragraph.

This matters more here than in a field where data are expensive. When the data generator is yours,
nothing external stops you.

## Step 0 — Check it is not already dead

Read [CLOSED.md](../../../CLOSED.md) first, then [VERDICTS.md](../../../VERDICTS.md). Most registrations
that get drafted are for questions already answered no, and those two reads cost less than one
batch. A registration that reopens a closed direction must satisfy the re-open condition recorded
there, explicitly, in the registration itself.

Then check [LAWS.md](../../../LAWS.md): a study that would violate a law is not registered, it is
redesigned. A study that would *test* a law is welcome and says so.

## Step 1 — Write the registration

Append to [PREREG.md](../../../PREREG.md). Append-only, like the log. **Only the main session
appends** ([CLAUDE.md](../../../CLAUDE.md)); a subagent asked to register a study returns the
block below as text in its report and appends nothing.

```markdown
## R<n> — <title>            (registered <date>, status: open)

**Hypothesis.** <one sentence, falsifiable>
**Success.** <the number and the threshold that would confirm it>
**Kill.** <the number and the threshold that would end it>
**Control.** <what runs alongside so the result is readable>
**Power.** <how many seeds, and the effect that many can detect>
**Reads.** <every quantity that will be looked at>
**Override.** <what would justify continuing past the kill line — usually "nothing">
```

### The parts that do real work

**Kill must be reachable.** "Kill if the effect is zero" cannot happen with five seeds. "Kill if
the paired difference is below 20 return units at n = 12" can. A kill line that no outcome
satisfies is a commitment to never stop.

**Power is arithmetic, not a wish.** Five seeds is the floor ([L3](../../../LAWS.md)) and detects only
large effects. Say which effect the chosen n can detect, and when the answer is "only a very large
one", say that too — a study that cannot resolve the effect it is looking for should be rescoped
before it is run, not after.

Pair where you can. A harness that runs the same layouts and the same replicate units across every
condition, and reports the paired difference with its spread over a dozen pairs, — that reads an effect a
between-group comparison at the same cost would miss.

**Reads is the part that prevents the quiet failure.** List every quantity that will be examined.
A quantity read but not registered is exploratory, goes in the log as exploratory, and cannot carry
a verdict on its own. In a spatial model the summary *is* the inferential choice
([L8](../../../LAWS.md)) — choosing it afterwards is the error this field is most exposed to.

**Control.** For a speedup, the control is the reference engine producing the same results
([L1](../../../LAWS.md)). For a calibration, it is an uncalibrated arm. For a policy, it is the
scripted baseline on the same seeds. A study with no control measures the machine.

## Step 2 — Measure the budget before spending it

Specific to this repository: the expensive arm is usually ABC-SMC, and **its cost is not measured**.
Before registering a three-method comparison at an equal budget, run the cheap model once and
record the wall time per evaluation. A budget stated as "equal" without that measurement is not
equal, it is unknown.

Write the measured budget into the registration. It is a read like any other.

## Step 3 — Run it, unchanged

The registration is now the specification. If the run needs a change — a parameter range was
impossible, a summary was undefined — stop, amend the registration with a dated note saying what
changed and why, and restart. Do not amend after seeing results; that is the thing the file exists
to prevent, and an amendment dated after the first result is visible to any reader.

The three gates of [PROTOCOL.md](../../../docs/PROTOCOL.md) run before the batch, not after. A batch
whose rules did not load is an untreated batch ([L2](../../../LAWS.md)) and no registration survives
that.

## Step 4 — Close the loop

The main session writes the outcome into [RESEARCH_LOG.md](../../../RESEARCH_LOG.md) with the
`/logentry` skill and flips `status` here to `closed`. Confirmed, killed and inconclusive are all
closures.

A registration left open with its run finished is a loose end, and the session protocol in
[CLAUDE.md](../../../CLAUDE.md) treats it as one. An open registration whose run never started is
fine — that is a plan.

## The first registration

R1 is the synthetic-twin protocol of [NEXT.md](../../../NEXT.md) step 4, and it has to be registered
**before the truth model is run even once**. Knowing how the truth behaves contaminates the choice
of summary, and after that no amount of care recovers the independence.
