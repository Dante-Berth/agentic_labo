---
name: dig
description: Take one lead — a mechanism, a modelling choice, an anomaly in a run — three levels deep instead of surveying ten leads at one level. Ends with a verdict and a cost, and reports dry holes as output rather than discarding them. Use when a result is surprising, when a parameter choice has to be defended, or when the user types /dig.
---

# Digging one lead

A survey tells you ten things are possible. A dig tells you whether one of them is true. This
repository has more candidate mechanisms than it can ever test, so the scarce resource is depth,
not breadth, and the failure mode is a session that touched eight ideas and settled none.

**One lead, three levels, one verdict.** Finish or abandon; never park.

## Level 1 — State the lead as a claim that can be wrong

Not "look at chemotaxis" but "chemotaxis, not the action space, explains the §6.1 collapse". A
lead that cannot be wrong cannot be dug.

Write what you expect to find **before** looking. Then, when the finding matches, you know whether
you predicted it or recognized it afterwards, which are different and feel identical.

## Level 2 — The four hard questions

Ask all four, in this order, and write the answer to each even when it is "unknown".

1. **What would have to be true?** List the conditions. Most leads die here, at the cost of one
   paragraph, because one condition is already known to be false.
2. **What is the cheapest thing that would discriminate?** Usually not a batch. Reading one
   configuration file, counting rules, measuring a diffusion length, or one PubMed search often
   settles it. The 64 µm domain at D = 0.3 gives a diffusion length of 2.45 µm — arithmetic, not a
   simulation, and it decides what any action can do ([L9](../../../LAWS.md)).
3. **What else would explain the same observation?** Name at least two alternatives. An explanation
   with no rivals has not been tested, it has been adopted. A known case: two series differed in
   four hyperparameters **and** in one cell behaviour, and that behaviour alone reproduced the whole
   collapse — the first explanation was confounded, and only naming rivals found that.
4. **If it is true, what changes?** A lead whose confirmation changes nothing is not worth level 3,
   however interesting. Say so and stop.

## Level 3 — Measure, with a control

Run the discriminating test from question 2, with the control from question 3. Five seeds,
mean ± sd ([L3](../../../LAWS.md)). Paired against the alternative where the design allows it.

When the test needs a batch, register it first ([prereg](../prereg/SKILL.md)) — a dig that reaches
level 3 is a study, and the fact that it started as curiosity does not exempt it.

### Reading a configuration counts as measuring

A good fraction of digs in this repository end at level 2 with a file read, and that is the
cheapest possible outcome. A rules CSV with zero loaded rules explains an entire anomalous batch
([L2](../../../LAWS.md)) and costs one `wc -l` plus one line of engine output. Check the boring causes
before the interesting ones: wrong working directory, unrebuilt checkout, replayed seed after a
worker died, a value changed in a runtime-mutated XML.

## Filter at the end, not at the start

Dig first, judge afterwards. A lead filtered out at level 1 because it seemed unlikely is a lead
nobody examined, and "seemed unlikely" is the same reasoning that produced the confound in the
first place.

## Dry holes are output

A lead that died is reported, with what killed it and what it cost. This is not consolation: an
unrecorded dry hole gets dug again, usually by the same person, and the second dig costs the same
as the first.

It becomes a line in [VERDICTS.md](../../../VERDICTS.md) and an entry in
[RESEARCH_LOG.md](../../../RESEARCH_LOG.md) if anything was measured. When the lead was killed by
arithmetic or by a file read, the entry is three lines, and those three lines are the most
cost-effective text in the repository.

**Who writes it:** the main session, which is the only writer of the registers
([CLAUDE.md](../../../CLAUDE.md)). A subagent digging a lead returns the verdict line and the log
entry as text in its report, written out ready to paste, and touches neither file.

## Output format

```markdown
**Lead.** <the claim>
**Expected.** <what I predicted before looking>
**Would have to be true.** <conditions, with the state of each>
**Rivals.** <at least two>
**Cheapest discriminator.** <what was run or read>
**Found.** <numbers with n and spread, or the file content>
**Verdict:** <confirmed | killed | open, and what it cost>
```

## Pitfalls

- **Breadth creep.** A second interesting lead appears at level 2. Write it in `NEXT.md` and keep
  digging the first. Two half-digs settle nothing.
- **Confirming instead of discriminating.** A test that the lead passes and its rivals would also
  pass has measured nothing. Ask what the rivals predict before running it.
- **Quoting across model series.** A number measured on one model does not settle a question about
  another ([L7](../../../LAWS.md)), however close the two look.
- **A tie that looks like a signal.** One binary cell-state readout inverted at step 0, because a
  tie at zero put every cell in the first class. Check the boundary cases of a readout before building on it.
- **Stopping at "it works".** A dig that confirms the lead still owes question 4: what changed.
