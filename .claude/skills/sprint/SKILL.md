---
name: sprint
description: Run a bounded multi-agent session on one question — scout, parallel exploration in worktrees, red-team, register, confirm, second reader, log — where the main session is the only writer of the registry files. Use for a question big enough to need several angles at once and small enough to finish in one sitting, or when the user types /sprint.
---

# Sprint

Several agents, one question, one sitting. The point is parallel **exploration**, not parallel
writing: subagents read, run and report; the main session decides and writes.

**Budget: two hours of wall time.** A sprint that overruns has become a project and should be
written into [NEXT.md](../../../NEXT.md) as one.

## The rule that makes it work

**The main session is the only writer of `LAWS.md`, `CLOSED.md`, `VERDICTS.md`, `RESEARCH_LOG.md`,
`PREREG.md` and `NEXT.md`, and of any shared index such as `reports/README.md`.** Subagents never
touch them, and the main session is the only one that commits.

Why: those six files are the shared state, and a subagent writing to them cannot see what another
subagent wrote a second earlier. Concurrent appends to an append-only log either conflict or
silently interleave, and the second is worse. A subagent reports; the main session integrates.

Subagents may freely write code, run batches, and write into their own worktree and their own
experiment folder.

## The eight steps

### 1. State the question

One sentence, falsifiable, in the main session. Everything after this inherits it, so a vague
question produces eight vague reports.

### 2. Scout — cheap, read-only, first

One scout agent establishes what is already known: read
[CLOSED.md](../../../CLOSED.md), [VERDICTS.md](../../../VERDICTS.md), [LAWS.md](../../../LAWS.md), the
relevant log entries, and the upstream survey. It reports in a dozen lines whether the question is
already answered.

Often it is, and the sprint ends here at a cost of a few minutes. That is the best outcome
available and it should not feel like a wasted setup.

### 3. Explore — in parallel, each in its own worktree

Two to four explorer agents, one angle each, **each in its own git worktree** so they cannot
collide on a file or on a build directory. Give each one the question, its angle, and the budget.

For a question in this repository the angles are usually: the model (does the mechanism exist in
the configuration), the engine (is it a numerical artefact), the literature (is the mechanism
supported — [source-a-parameter](../source-a-parameter/SKILL.md)), and the measurement (does the
readout mean what we think at its boundary cases).

Each explorer returns numbers, not impressions. An explorer that reports "this looks promising"
has not finished.

### 4. Red-team — read-only, adversarial

One agent whose task is to break what the explorers found. It has no write access and no stake in
the answer. Its checklist is this repository's standing failure modes:

- Did the rules load? Was the loaded count compared against the CSV ([L2](../../../LAWS.md))?
- Is the comparison confounded — did more than one thing differ between the arms?
- Is the speedup claim backed by matching results, or only by a wall time ([L1](../../../LAWS.md))?
- Five seeds, mean ± sd, or one lucky run ([L3](../../../LAWS.md))?
- Are two model series being mixed ([L7](../../../LAWS.md))?
- Was the summary chosen before or after the result was seen?
- Does the readout invert, saturate or tie at a boundary?

The red-team's objections are written down even when they are overruled, with the reason.

### 5. Register

Main session only. Anything that will now be measured properly gets a registration in
[PREREG.md](../../../PREREG.md) ([prereg](../prereg/SKILL.md)) before the confirming run.

### 6. Confirm

Run the registered test. Gates first ([PROTOCOL.md](../../../docs/PROTOCOL.md)), then the batch. This
is the only part of a sprint that produces a citable number; everything before it produced
candidates.

### 7. Second reader

One agent reads the whole chain — question, findings, objections, registration, result — and
answers one question: **does the conclusion follow from the numbers?** Not whether it is plausible,
and not whether it is interesting.

A second reader that agrees with everything has not read it. Require it to name the weakest link
even when it accepts the conclusion.

### 8. Log

Main session, with [logentry](../logentry/SKILL.md). One entry, one verdict, promotions and
closures as they fall out. The sprint's cost in wall time goes in the entry, because step 6 of
[NEXT.md](../../../NEXT.md) will need it: the agentic layer is itself under measurement, and a sprint
with no recorded cost cannot be compared against the same work done by hand.

## Not disturbing a running station

Batches share machines. Before any agent is given `ssh` access, ask whether something is running
there — a wide `find` or `grep` on a loaded station is itself a disturbance, read-only or not. A
sprint that slows down someone's week-long run has cost more than it found.

## When not to sprint

- **One obvious angle.** Use [dig](../dig/SKILL.md); a sprint adds coordination and nothing else.
- **The answer needs a long batch.** Register it, launch it, and come back. Parallel agents cannot
  make a simulation finish sooner.
- **The question is not falsifiable yet.** Spend the sitting making it falsifiable instead. That is
  a good use of a sitting.
