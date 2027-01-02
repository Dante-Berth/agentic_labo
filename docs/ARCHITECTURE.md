# Architecture

One paragraph, then the detail. **`domain/` and `summaries/` are pure**: they take data structures
and return data structures, they read no file, start no process and consult no clock. **`backend/`,
`results/` and `config.py` touch the world**: they write directories, launch PhysiCell, parse its
output and read the environment. A test of the pure half needs no PhysiCell, no C++ toolchain and
no GPU, which is why the whole suite runs on a laptop in seconds and why it is run before every
commit.

**State (2027-01-02): a run, a batch, a study and a search exist; build, calibration and control are not tools yet.** `config.py`
resolves the engine, its branch and its commit; `backend/run.py` builds a run directory and
executes the engine inside it; `backend/gates.py` holds gates A, B and C, `backend/model.py` holds
gate D and reads the declarations under `models/`; `results/` reads the
microenvironment matrix and the cell output. Each gate has been shown refusing against the real
binary before it was shown passing. `backend/batch.py` runs seeds × conditions on pinned cores,
`study.py` opens an experiment and runs gates A–D around a batch (`confirm_gates`), and `explore/`
holds a search validated on the synthetic twin only. No MCP server exists, and no
`calib/` package: calibration is a scaffold, not a tool. Every row marked *planned* below is a
plan, and the tool surface further down is a target, not an interface.

The tests of the impure half run against a stand-in that mirrors `parse_csv_rules_v3` rather than
against PhysiCell, so they too need no toolchain. What they cannot cover is the engine's own
behaviour: gate A is tested against what the engine's source *says* it prints at 1.14.2, which is
one version's worth of fidelity and must be re-read when the engine moves.

## The five layers

```
          physicell-settings (upstream, GPLv3)        <- model definition: XML + rules CSV
                      |
   domain/layout.py   |   our addition: cells.csv, which upstream does not generate
                      v
          backend/build.py, backend/run.py            <- execution: nothing upstream does this
                      |
            summaries/*.py (pure)                     <- what a simulation output is reduced to
                      |
          calib/{cmaes,bo,abc}.py                     <- point, point, posterior
                      |
          PhysiGym + SAC                              <- the policy trains on the posterior
                      |
             evaluated on the truth
```

Each layer is addressable alone. The calibration layer does not know a policy will be trained
later; the policy layer does not know where its parameters came from. The seam between those two
is the whole scientific claim, and it is only visible because they are separate.

## Module map

A directory appears here when its first module does. The ones marked *planned* do not exist yet
and are absent from a clone: git stores no empty directory, and
`agentic_labo/tests/test_repository.py` fails if one is left behind.

| Path | Pure? | State | What lives there |
|---|---|---|---|
| `agentic_labo/domain/` | yes | `paired.py`, `layout.py` | the model as data: parameter sets, bounds, the layout geometry, the rules table, the paired reading. No I/O. |
| `agentic_labo/summaries/` | yes | `spatial.py`, `discrepancy.py` | PhysiCell output → numbers. Contact fraction, radius of gyration, anisotropy, nearest distances. One function per summary, each with the units in its docstring. |
| `agentic_labo/tests/` | — | 484 unit tests + 19 integration | names state the invariant, not the function under test. The integration tests are deselected unless `PHYSICELL_ROOT` points at a build. |
| `agentic_labo/explore/` | yes | `search.py`, `space.py`, `identifiability.py` | random and evolution search and the channel screen, validated on the twin only. CMA-ES, the acquisition function and the ABC-SMC kernel are planned. Takes an objective as an argument, never builds one. |
| `agentic_labo/study.py` | no | written | `open_experiment`, `evaluate`, `confirm_gates`, `seeds_for`: the seam between one experiment folder and the backend. |
| `agentic_labo/calib/` | no | planned | the calibration studies: a method, a budget, a model, a data set. One folder per study. |
| `agentic_labo/backend/` | no | `batch.py`, `gates.py`, `model.py`, `run.py`, `settings.py` | one run, its four gates, a pinned batch, and targeted edits of a settings file (`settings.py`, see [UPSTREAM.md](UPSTREAM.md) §1). Retry, `retries.log` and `cost.csv` are planned. |
| `agentic_labo/results/` | no | `microenvironment.py`, `cells.py` | reads a run's output. The cache and the tables are planned. A reader returns data, never a verdict. |
| `agentic_labo/config.py` | no | written | the only reader of `PHYSICELL_ROOT` and `PHYSIGYM_ROOT`. Resolves the branch and commit of the engine, and raises instead of guessing a path. |

Why the rule is written as a boundary rather than a preference: the moment a summary function
reads a file path, the only way to test it is to have PhysiCell installed, and the suite stops
running on a laptop. That has happened before, in a neighbouring repository, and it cost more than the discipline
does.

## The tool surface

**Specified, none of it built.** No MCP server exists in this repository; this table is a target,
and it is deliberately the *last* thing to write, because a tool surface over a layer that cannot
run is eleven names and no behaviour. The order is: `config.py`, then `backend/run.py` with gate A,
then the run-directory contract, then a `results/` reader — and only then the first tool, which
wraps something already proven from a shell. All four are done, for the microenvironment and for the cell
output; the batch runner comes before any tool.

One prefix, `physicell_`, one verb per tool, and each tool does one thing that a human could have
done by hand.

| Tool | Does |
|---|---|
| `physicell_model_from_xml`, `physicell_model_validate`, `physicell_model_save` | the model layer, through `physicell_config` |
| `physicell_layout_generate` | `cells.csv` from a spatial specification — ours, no upstream equivalent |
| `physicell_build` | compile a project against a chosen engine root |
| `physicell_smoke_run` | one short run, and the four gates |
| `physicell_batch` | seeds × conditions, placed on pinned cores, with cost accounting |
| `physicell_summarize` | a run directory → the registered summaries |
| `physicell_calibrate` | one method, one budget, one data set → point or posterior, plus the identifiability report |
| `physicell_train` | a PhysiGym policy, on a point or on a posterior |
| `physicell_results` | tables and figures from what is on disk |

**A tool describes, it does not program.** Its description says what the tool returns and what it
refuses; it does not tell the agent what to conclude. Everything that constrains a conclusion
lives in [LAWS.md](../LAWS.md) and [PROTOCOL.md](PROTOCOL.md), where a human can read it in one
screen and change it in one commit.

**The validator is the product.** `physicell_model_validate` and the gates of
`physicell_smoke_run` are not conveniences: an agent that can generate a configuration and cannot
tell whether it loaded will generate untreated runs and call them treated ([LAW L2](../LAWS.md)).
Each gate must be shown failing on a deliberately broken input before it is trusted.

## What crosses the boundary, and how

A run directory is the interface between the impure and the pure half. `backend/` produces it;
`summaries/` is handed the parsed content, never the path. A summary that wants a new field asks
for a wider parsed structure, which is a change in one place, instead of opening the file itself,
which is a change that spreads.

Caching lives in `results/`, keyed by the run directory and the summary version. A cached number
whose summary code changed is a wrong number, so the key includes the version and a changed
summary invalidates its cache rather than silently reusing it.
