# IDEAS.md — the register of what is not yet in force

Append-only, like the log.

## Why this file exists

The repository had nowhere to put an idea. `NEXT.md` holds the plans **in force, and only those**.
`PREREG.md` holds criteria written before data exist. `CLOSED.md` holds what was killed. An idea
that is neither a plan, nor a registration, nor dead had no home, so it lived in a conversation and
was lost with it, or it was promoted straight into `NEXT.md` and inflated the plan.

An entry here is a claim that has **not** been paid for. Nothing in this file may be cited as a
result, and nothing here is a commitment to do the work.

## The one exit rule

An idea leaves this file by becoming exactly one of:

- a numbered step in `NEXT.md` — it is now a plan in force;
- a `## R<n>` section in `PREREG.md` — it is now a criterion registered before the data;
- a row in `CLOSED.md` — it is dead, with the reason.

It is **never deleted and never edited away**. When it leaves, the entry gains a `→` line naming
where it went. An idea that has left and then returns gets a new dated entry, not a revision of the
old one, so the register shows how often an idea had to come back.

## The shape of an entry

Each entry says what the idea is, and then **what would have to be true** for it to be worth doing
— stated as something measurable, not as an opinion. An idea with no such line is not ready to be
written down.

---

## 2026-12-30 — A model owned here, on a plain engine template

Today's model is borrowed from the operator's checkout, and that checkout's `main.cpp:49` loops
over four bit-identical episodes. Every engine call therefore buys one measurement and pays for
four simulations. A model owned in `models/`, with its own build recipe on a plain template, would
pay one.

**What would have to be true.** The per-call wall time drops by close to the factor the episode
count predicts — about 88 s to about 22 s on this machine — and the counts and radii of a fixed
seed are *identical*, not merely close, to the borrowed model's first episode. If they are not
identical the two models are not the same model and the speedup is not a speedup.

**What it would unlock.** R1 cost 154 min for 400 calls. The same design would cost about 37 min,
which is the difference between a study per day and a study per afternoon.

---

## 2026-12-30 — Does the recovery failure follow the model or the summary?

R1 recovered a growth rate and actively mis-set an adhesion. The measured reason is the 63 µm box:
the tumor touches the boundary, so its extent saturates and answers the adhesion non-monotonically.
That is a claim about **this model**, and it has only ever been tested on this model.

**What would have to be true.** On a second model with a domain wide enough that the tumor does not
reach the boundary within the horizon, and the same two parameters, the same search recovers the
adhesion. If it still fails, the cause is the summary or the search, not the domain, and the
explanation written into the log on 2026-12-30 is wrong.

**Cost.** A second model, which this register's first idea would supply anyway.

---

## 2026-12-30 — Every result should carry the model it came from

Gate D confronts a declaration with the engine before a run. It does not yet leave a trace: the
`run.json` of a finished call records the engine, not which model was driven. The failure of
2026-12-30 — a closed study naming the wrong model — would still be reconstructible only from
memory.

**What would have to be true.** A `DeclarationReport` written into each run record makes the model
of a result readable without the operator, and a result whose record names no model is refused at
analysis rather than at run time. The check is cheap to state: take any `results.json` in
`experiments/`, and the model name must be recoverable from the file alone.

→ **Left 2026-12-30, and it was marked "in force" while it was not. Corrected 2026-12-31.**
`run_once(..., model=...)` was written and no study ever passed `model=`: all **800** engine calls of
R1, R2 and R3 recorded `"gate D not requested"`, and no result file held a `model` key. The capability
existed, the gate never ran, and this entry asserted the opposite for a day — the same defect the
whole idea exists to prevent, in the register of the idea itself.

**Now in force, and verified on a real call**: `run_twin.py` calls `open_study` once before any engine
time, passes the declaration to every `RunSpec`, records the per-call gate D verdict in each
evaluation, and writes the model block into the result file, so the chain result → model → bytes
closes inside the result. The check the idea asked for is now possible and was run: a gate-check call
printed the three digests confronted, 6 rules found, and `wrote 4 episode(s) per call, as declared`.

What the idea asked for and did **not** get: the declaration's digests are not compared per run. A
study rewrites the settings XML on purpose, so a per-run digest goes red on every call and teaches
its reader to ignore the gate. The digests sit in `model.open_study`, once, on the files the study
starts from. Still open: **refusing** at analysis a result whose record names no model. The name is
now written; nothing yet refuses a file that lacks it.

---

## 2026-12-30 — Should gate D name the microenvironment's conditions, now that it hashes them?

The named fields compare cell types, substrate **names**, a rule count and a cell count, and say
nothing about each substrate's diffusion coefficient, decay rate, initial value or boundary
condition. `[expect.digest]` now **catches** any change to those, because it hashes the file's
bytes. So the detection hole is closed; what is open is the diagnosis.

A digest refusal says that the settings XML moved. It does not say that `drug_1`'s diffusion went up
by two orders of magnitude until the field is uniform and every spatial effect of a dose vanished —
a failure already met elsewhere, and invisible to every name and count.

**What would have to be true.** Named coefficient fields are worth their weight only if the refusal
they produce is one an operator acts on where the digest refusal sent them bisecting, *and* the
declaration does not become a copy of the XML. A declaration that repeats the file it checks checks
nothing. A plausible middle is to declare only the few parameters a study varies, and to say in the
model's README which ones those are and why the others are left to the digest.

---

## 2026-12-30 — The channel weighting, held in reserve for R2

R2's kill clause says that if a local-packing channel does not beat the extent in at least 3 of 5
replicates, the next move is the **weighting** of the three channels, not a fourth channel. The
discrepancy divides each channel by a noise scale, so a channel whose noise was set generously is
quietly down-weighted against one whose noise was set tightly.

**What would have to be true.** Changing only the weights, with the channels and the search fixed,
moves the adhesion error outside the spread over replicates. If the weights do not matter at that
scale, the channel set is the problem and this idea is dead rather than pending.

**Not registered.** This is deliberately not a `PREREG.md` section: registering it before R2 has
run would be registering a criterion for a result that may never be needed.

**R2 ran, and it is needed — with a number.** R2 closed partial on 2026-12-30. The adhesion error
fell (0.466 → 0.161 for evolution, 0.602 → 0.295 for random) and the **rate error nearly doubled**
(0.040 → 0.068 and 0.058 → 0.091). A third channel entering the same unweighted sum necessarily
dilutes the two that were already working, so the trade is now measured rather than suspected. The
"what would have to be true" clause above still stands, and it gains a second half: the weights must
move the adhesion error **without** giving back the rate. That is the criterion an `## R3` would
register.

→ **Left 2026-12-30, registered as [R3](PREREG.md).** The criterion became two thresholds rather
than one combined number, because a single number over two parameters needs a weighting of its own
— the very thing under test. What the entry did not foresee: the study is mostly **free**.
`RandomSearch.ask` never reads a score, so R2's recorded points can be re-scored at any weighting
and give exactly the random search that weighting would have produced; only the evolution arm needs
the engine.
