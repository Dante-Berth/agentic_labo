# models/ — what a model must say about itself

This repository drives simulators; it does not own most of the models it drives. A model here is a
**declaration**, not necessarily a copy of the data files. One folder, one `model.toml`, and a
`README.md` of at most a page.

## Why a declaration at all

On 2026-12-30 a closed study, a registration and a README were all found to name the wrong model.
The configuration driven by every run was whatever happened to sit in the engine checkout's
`config/`, nothing declared what that was, and so nothing could notice. A paragraph of prose would
not have caught it. A declaration confronted with a measurement does, which is exactly how gates A,
B and C already work. That confrontation is `backend/model.py`, gate D.

## The minimum

```toml
[model]
name            = "..."     # one slug, used in the log and in run directories
engine          = "..."     # which simulator; "physicell" is the only one driven today
engine_version  = "..."     # compared against the checkout's VERSION.txt, not assumed
episodes_per_call = 1       # how many episodes one engine call writes

[files]
root     = "engine:config"  # or a path inside this folder
settings = "..."
rules    = "..."
cells    = "..."

[expect]
cell_types = [...]          # in declaration order; compared against the settings XML
substrates = [...]          # in declaration order; compared against the settings XML
rules      = 6              # compared against the rules file
cells      = 292            # optional; rows of the cells file

[expect.digest]             # optional per file; SHA-256 over the file's bytes
settings = "sha256:..."
rules    = "sha256:..."
cells    = "sha256:..."
```

Each load-bearing field answers a failure already paid for:

| field | the failure it catches |
|---|---|
| `engine` / `engine_version` | a checkout at another version, or another simulator, driven silently |
| `expect.rules` | gate A compares the engine against the same CSV the rules come from, so a **truncated CSV passes gate A**. Only a number declared outside that file catches it. |
| `episodes_per_call` | an engine whose `main.cpp` loops over identical episodes charges that factor on **every** call. Four where one was budgeted is a budget wrong by four. |
| `expect.digest` | everything the named fields do not cover: a diffusion coefficient, a boundary condition, an initial value, a cell position. All of these move while every name and count stays identical. |

### Why both a digest and named fields

The digest subsumes the named comparisons, and the named comparisons are kept anyway, because they
answer different questions. **A digest says that something changed and never what.** A refusal
reading "the rules file declares 2 rules, the model declares 6" can be acted on; a refusal naming
two hexadecimal strings is the start of a bisection. So the digest is the complete check, the named
fields are the readable one, and gate D reports both.

### Why the digest is optional, per file

Some workflows rewrite a settings XML in place to inject a seed or an output folder. A model whose
XML changes at every run cannot declare a stable digest for it, and a digest that fails for a reason
nobody investigates twice is worse than none: it trains the operator to ignore the gate. Such a
model declares the digests of the files that are stable and leaves the mutated one out.

A digest **declared and not compared** is refused outright. Gate D requires the file paths whenever
any digest is declared, because a check that reads like a check and is not one is the exact failure
this gate exists for.

## Borrowed or owned

`root = "engine:config"` means the data files live in the operator's engine checkout. The model is
**borrowed**: this repository reads it and never writes it, and does not redistribute it. Any other
`root` is a path inside the model's own folder, and the model is **owned** here.

A borrowed model's numbers are not reproducible by someone who clones this repository. That is a
fact to state in its `README.md`, not a defect to hide.

## No second research log

A model folder's `README.md` says what the model represents, what it is **not**, and points into the
single append-only `RESEARCH_LOG.md` by anchor. It never holds results of its own. A result that
compares two models would otherwise have no home, and the repository would grow one markdown per
model — a cost already refused once.
