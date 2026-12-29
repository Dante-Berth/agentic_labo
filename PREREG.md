# Pre-registrations

The criterion, written before the data exist. Append-only, like the log.

Why this file exists: a simulation can be re-run until it agrees, and a spatial summary can be
chosen after seeing the result. Both are invisible in the final number. Writing the reading
down first is the only cheap defence, and it costs one paragraph.

**Before registering anything, read [CLOSED.md](CLOSED.md).** Most registrations that get
written are for questions already answered no.

## Format

```markdown
## R<n> — <title>            (registered <date>, status: open | closed)

**Hypothesis.** <one sentence, falsifiable>
**Success.** <the number and the threshold that would confirm it>
**Kill.** <the number and the threshold that would end it; must be reachable>
**Control.** <what is run alongside so the result is readable>
**Power.** <how many seeds, and the effect that many seeds can detect>
**Reads.** <every quantity that will be looked at; anything not listed is exploratory>
**Override.** <what would make me keep going past the kill line — usually "nothing">
```

`Reads` is the part that does the work. A quantity examined but not registered goes in the log
as exploratory and cannot support a verdict on its own.

## Closing a registration

A registration closes by writing its outcome into [RESEARCH_LOG.md](RESEARCH_LOG.md) and
flipping `status` here. Confirmed, killed and inconclusive are all closures. A registration left
open with its run finished is a loose end, and the session protocol in [CLAUDE.md](CLAUDE.md)
lists it as one.

---

*No registration yet. The first one is R1, the synthetic-twin protocol of*
*[NEXT.md](NEXT.md) step 5: it must be registered before the truth model is run even once,*
*because knowing the truth's behaviour contaminates the choice of summary.*
