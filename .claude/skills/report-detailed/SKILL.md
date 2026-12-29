---
name: report-detailed
description: Companion of /rapport-cours. Writes the long, detailed record of a research project (one section per study or lot with protocol, readings fixed before the run, doubts, errors, decision) from the same numbers script as the short report, plus a machine-readable twin for AI readers. Use when the user asks for "rapport détaillé", "report detailed", "the long version", "the version with the details and the questioning", or both a short and a detailed PDF. Written by Sonnet subagents, not Haiku. Read /rapport-cours first.
---

# /report-detailed — the detailed record (humans and AI)

Synced 2026-12-25 from the herc_llm skill of the same name. `/rapport-cours` answers "what holds?" in about ten pages. This
skill keeps the path: why each run or lot was launched, what was feared, what was written down before the run, what went
wrong, what was decided. The long version is useful to a human who wants to audit one study and to an AI that must pick up
the project without the conversation, so it is written for both.

## What is produced (one folder, one numbers script)

Same dated folder as the short report: `reports/<date>/<name>/`.
- `<name>_{fr,en}.pdf` — the short reports (/rapport-cours, unchanged).
- `<name>_detailed.pdf` — short body + **Part II "Detailed record"** + appendix. No page limit for Part II. English only
  unless the user asks for a French twin.
- `studies.json` — registry of studies, source of truth (see below). Part II and the AI twin are generated from it and
  from the macros, so nothing is typed twice.
- `<name>_detailed.md` — AI twin: same content, no layout, stable ids, one block per study, claims table at the end.
- `build_detailed.py` — writes `studies.json` checks, `part_detailed.tex`, the `.md`, and runs the lint below.

One source, two outputs: `\newif\ifdetailed` in the `.tex`; the short PDF sets `\detailedfalse`. All numbers are macros written
by the numbers script (`/rapport-cours` rule: no number typed in the `.tex`).

## Methodology (what makes it reliable)

1. **Studies registry.** `studies.json`: one record per study (a lot, a replay campaign, a model test), in the order run,
   with stable id (`L11-dt0p05`): `date, question, trigger (user request in plain words), data (wandb project, station folder),
   protocol, criteria (copied from the experiment README or the script docstring), criteria_written_before_run (true/false),
   scripts, result_files, macros (keys used), verdict (SETTLED|OPEN|REJECTED|no information, as in RESEARCH_LOG.md), decision,
   doubts [{doubt, control, number_macro}], errors [{what, before, after}], open`.
   Build it from `RESEARCH_LOG.md` (one `###` entry = one candidate) + `experiments/*/README.md` + script docstrings. A study
   without a result file is listed as "not reproducible" and flagged.
2. **Claims register.** Table at the end (and in the `.md`): claim, macro, value, source file, status
   (`measured` | `estimated` | `modelled` | `fixed before the run` | `post hoc hypothesis`). Every claim of the short report appears here.
3. **Verdict card first.** Each study section opens with a 3-line card (question, verdict with its number and p-value or
   threshold, decision) so a human can skim; the detail comes after. A one-page **verdict table** of all studies opens Part II.
4. **Eight parts per study** (always in this order, as `\paragraph{}`): Question and why now; Data and protocol (code commit,
   model hash, stations, seeds, what was *not* used); Readings fixed before the run (label "written after seeing data" when
   true, then the result is a hypothesis); Results (macro tables, per-seed tables, mean ± sd); Doubts, each paired with the
   control that answered it and its number; What we got wrong (before/after numbers); Decision (and the file it created); Open.
5. **Lint (blocking).** `build_detailed.py` fails when: a number with a decimal or a % sign appears in Part II prose outside a
   macro; a macro is defined and never used in either PDF; a `\ref` is undefined; a result file cited does not exist; a log
   entry of the period has no study; a verdict contradicts its number (e.g. "no information" with p < threshold). Print the
   list, fix, rerun.
6. **Freshness line.** Title block states the data cutoff (last wandb run read, station status time), the commit hash of the
   numbers script, and that the dated folder is never rebuilt with newer numbers (new date, new folder).
7. **Fixed chapters** (after the studies): model, code and conventions (model hash, decisions, return); metrics with formulas
   and a hand-checked example; synthesis of everything tested; "Tested, with no figure in the short report"; what to keep and
   what to drop; per-seed tables; global "What we got wrong and caveats"; "What could still be studied"; "How to reproduce"
   (script, input, output, runtime).

## Who writes: Sonnet, in parallel, isolated

The detailed record is long and repetitive in structure: write it with **Sonnet subagents** (`Agent`, `model: "sonnet"`), not Haiku.
Haiku is kept for the two reread checks of /rapport-cours. Procedure:
1. The main session builds the `studies.json` skeleton, the numbers script and the macros file (it owns every number).
2. Split the studies into 2-4 chapters. Give each Sonnet agent: its study ids, the paths of the README sections, script
   docstrings and result files, the old report sections if any, the macros file (names only to use), the eight-part template,
   the style rules below. Each agent writes **only its own files** (`part_<chapter>.tex`, `detail_<chapter>_macros.tex` and
   tables from its own `build_<chapter>.py`), never the shared script, results, or logs. If a number is missing it adds a
   macro computed from the result files, never a typed value.
3. The main session merges (`\input` in order), runs the lint, builds twice, renders the pages and reads them, reports defects.
4. Short reread by Haiku and comprehension test (as in /rapport-cours) on the detailed PDF's verdict table and conclusion.

## Style

Plain words, cognate-friendly for a French reader (no idioms, no phrasal verbs). Say measured vs estimated. Mean ± sd over
seeds with n beside every number. Every "no information" carries the p-value and the threshold. Never hide a negative or a
post-hoc result: they are the reason for the detailed version. Build twice, 0 errors, no undefined reference, no overfull
above 1 pt; look at every page (`pdftoppm -r 55`).
