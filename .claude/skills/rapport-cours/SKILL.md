---
name: rapport-cours
description: Write a readable, meaningful course-like LaTeX/PDF report in reports/ (coloured boxes for definitions with framed formulas, properties, proofs, how-to-read, traps and measured values; figures right after what they show; abstract, how-to box, introduction, conclusion with numbered points, glossary; French and English twins). Use whenever the user asks for a report, a course, a note explaining a result, metrics or a method, or a document "like critic_metrics / tme_synthesis", whatever the topic. For the long detailed record, use /report-detailed after this skill.
---

# /rapport-cours — readable reports

Synced 2026-12-25 from the herc_llm skill `report` (itself ported from this skill on 2026-12-16, then extended there:
numbers as macros, `reporter` agent, layout check of every page, `/report-detailed`). The rules of this repo are in
« Rules of this repo that a report must keep ».

Reference instances: boxes and proofs `reports/2026-11-23/critic_report/critic_metrics_{fr,en}.tex`; short coloured body
`reports/2026-12-16/tme_metrics_short/` and `reports/2026-12-18/tme_synthesis/`; macros written by a script
`tables/aim_macros_k500.tex` (`experiments/understanding/make_k500.py`). When in doubt, do what they do.

## Files

- `cours.sty` (this folder, master copy): colours, boxes, language words. **Copy it next to the new .tex**
  (`\usepackage{cours}` for French, `\usepackage[english]{cours}` for English); a change goes here first, then is copied out.
- `template.tex` (this folder): the skeleton, in the order below. Copy and fill; swap its French words in the English twin.
- `make_figures_template.py` (this folder): the figure script skeleton (palette, size, `save()`).
- One script in the experiment folder, `experiments/<name>/make_<name>_report.py` (run with
  `~/Documents/Git/PhysiCell/.venv/bin/python`): computes every number and writes `<report dir>/<name>_macros.tex`
  (`\newcommand{\nSeeds}{5}`), the tables (`tab_*.tex`) and the figures (`fig_*.pdf/png`, one function per figure).
  **No number is typed in the .tex**: the prose uses the macros, so a rerun updates the report.
- The folder `reports/<YYYY-MM-DD>/<name>/` with the two .tex, their macros, tables, figures, `.bib`, `cours.sty` and the
  PDFs. A dated report is never rebuilt with newer numbers: a new date gets a new folder (copy the previous one forward) and
  the old row in `reports/README.md` becomes **replaced**.

Reports are LaTeX and PDF only (no HTML, no artifact, no markdown report).

**Who writes.** The main session writes the numbers script and checks its output; the `reporter` agent (Haiku,
`.claude/agents/reporter.md`) writes the .tex from a content brief and builds it; the main session reads the rendered pages
before reporting.

## Order of the document

1. Title = the question, in plain words; subtitle = what the document is; date line = date, status (`25 décembre 2026
   (lot~11 en cours)`) and the script that rebuilds it.
2. `resume` box, at most 150 words: context (1 sentence), problem (1-2), what the document does (1), the answer with its
   numbers (2-3), status and next date (1).
3. `modeemploi` box: one question per section (with `\ref`), « Cinq minutes seulement ? Lire la conclusion » / "Five
   minutes only? Read the conclusion", `\legendecouleurs`.
4. `\tableofcontents`.
5. Introduction: `\paragraph`s Context, Problem, Related work (cite), Contributions (numbered, with sections), Plan.
6. Body: one section per question, its title is the question.
7. Conclusion: 3 sentences; `retenir` box, at most 10 numbered points, each **bold claim** + one sentence with its number;
   `\paragraph{Limits.}`; `\paragraph{Next.}`.
8. References (`\bibliography`; an entry written from memory is marked unchecked, and the user is told).
9. Appendix: glossary (symbol / meaning / unit), then **Definitions, proofs and detailed measurements**, then
   **State on <date>**: everything stale within a week (numbers of a running lot, tool how-tos, wandb keys, smoke details).
   The body must not depend on it.

## Skeleton of a body section

**The body is short and coloured; the detail is in the appendix** (user's choice 2026-12-16, instance
`reports/2026-12-16/tme_metrics_short/`):

- Body: question in the title → `idee` box (green) → main result figure → `analyse`. A claim to remember goes in a
  `resultat` box (red).
- `idee{name}`: the question in words, what is computed, one example, a toy drawing inside the box (beside the text if
  narrow, under it if wide; marked « dessin inventé » / "toy drawing"), then « (Détails : annexe, définition X.) ». No
  formula, no undefined symbol. The toy numbers of the example may be typed; they illustrate and are not results.
- `resultat{claim}`: the claim in one or two plain sentences, with the same link to the appendix; its numbers are macros.
- Appendix section « Definitions, proofs and detailed measurements »: `defi` with a `\cadre{formula}`, its symbols and
  units → `\lire{}` → `\piege{}`; `prop` → `demo` (starts with `\hyp{assumptions}`, ends with `\hfill$\square$`, says where
  it stops holding); `mesure{what, n, source, date}` boxes; secondary tables and figures.

**Every results figure is followed by an `analyse` box** (bright violet, tinted, « Analyse des résultats » / "Analysis of
the results"; user's choice 2026-12-03): 3-5 bullets, each a **bold finding** + its number read on that figure, then one
line `\textbf{Conclusion:}` saying what follows. Only what the figure shows; check each claim against the PNG first.
A secondary figure goes to the appendix with its `analyse` box.

The table and the box rules below apply to the appendix boxes and to `analyse`.

| box | colour | put in it | never |
|---|---|---|---|
| `defi[label=def:x]{name}` | green | one object, its framed formula, symbols, units | a claim, a number from a run |
| `prop[label=prop:x]{claim}` | red, thick | what is true and must be remembered | a dated number |
| `demo[prop:x]{title}` | violet | assumptions, steps, where it fails | a proof without its assumptions |
| `\lire` | blue bar | how to read the value: limit cases, scale, typical value | |
| `\piege` | orange dashed | the most likely misreading and why it is wrong | |
| `analyse` | bright violet, tinted | under a figure: bold finding + number, one-line conclusion | a claim the figure does not show |
| `mesure` | grey | measured numbers, with n, source, date; say what is estimated | a number without source |

`defi` and `prop` share one counter numbered by section (5.1, 5.2, ...). Keep the coloured frames: the user likes them.

## Readable definitions and boxes (2026-12-07)

A reader who skips the rest must still understand a `defi`. Fixed layout of every `defi`, in this order:

1. **Lead-in sentence before the box**: what the previous object left open and why this definition is needed.
2. **Idea**: one sentence in words, no symbols.
3. **Objects**: an itemized list, one line per symbol: what it is, its range or unit, and what it does *not* depend on.
   Every symbol of the formula is listed, including functions (`$\mu(s)$`) and edited or indexed objects. When the formula
   compares two things, say which is subtracted from which (« modifié moins original »).
4. **The framed formula** (`\cadre`; several quantities in one `aligned`).
5. **Example**: one concrete instance with the real names from the code. Toy numbers are allowed here (three candidates,
   not eight) because they illustrate the formula and are not results; say « exemple inventé » if there is any doubt.
   Recompute them by hand before writing.
6. **Transition after the box**: one sentence linking to the next `\lire`, `prop` or `defi`.

Check the notation against the code that computes it: a formula copied from a docstring can hide an ambiguity.

The other boxes follow the same discipline:

- `prop`: the claim in one plain sentence, then (i), (ii) if several; the last line says **why it matters** for reading the
  results. The assumptions go in the `demo`.
- `demo`: one line **Idea of the proof**, then `\hyp{...}`, numbered steps each with its reason, then **where it stops holding**.
- `\lire`: the scale (what $0$, $1$, a typical value mean), the limit cases, the comparison value (random level, spread over seeds).
- `\piege`: the misreading in quotation marks, why it is wrong, and the check that exposes it.
- `mesure`: say which numbers are measured and which estimated; n, source, date; no interpretation (that is `analyse`).
- Two boxes of different types never follow each other without one sentence between them (the question raised, the answer
  coming). Exception: a `defi` and its own `\lire`.
- A symbol used in a box is defined in that box or in an earlier one that the text points to with `\ref`; the glossary
  repeats every symbol that appears in two sections.
- The `reporter` agent works from the content brief, so the brief must carry the Objects list, the example and the
  transitions, and for each `idee` box its question, its example and its drawing; a brief with only the formula produces
  the defect this section removes.

## Rules of this repo that a report must keep

- **Always two documents**: French `_fr.tex` and English twin `_en.tex` (user rule 2026-12-09), both from the start: same
  structure, labels, macros and figures; page counts equal within 1. English uses `\howto`, `\trap` (aliases).
- Every curve over seeds has its mean and a ±1 sd band; every number is mean ± sd over seeds with n (skill `wandb-plots`).
  Paired comparisons say "paired by seed" and give the per-seed values in the appendix.
- Every number: unit (« unité de retour »), n (runs, seeds, episodes), source (wandb project, file); « mesuré » or
  « estimé ». A dated number goes to the appendix.
- Readings fixed before a lot (README of the experiment) are applied as written; a reading invented after seeing the data
  is labelled « post hoc ». A lot that is still running is marked partial, with the n of finished seeds.
- English is American spelling (tumor, -ize, behavior). Connectors at sentence start (« However, … », never « X, however, Y »).
- Short declarative sentences, no idioms, no phrasal verbs, no rare English words; define a symbol before its first use. The
  user is French: prefer words that exist with the same meaning in French and English (test, obtain, examine, verify,
  exclude, result, important). A technical term without a shared word stays (seed, batch, reward).
- A report reads no new data and adds no run unless the user asked for it.
- Add a row to `reports/README.md` (mark what it replaces).

## Writing

- `\lire{...}` and `\piege{...}` are commands with one argument, never environments: `\begin{piege}` boxes only the next
  letter and leaves the rest outside.
- Each property gets a proof or a citation; a proof states where it stops holding.
- Cite where the idea appears (`\citep`, `\citet`, `\citealp` inside parentheses), not in a block at the end. One `.bib` per
  report folder; copy entries from the project bibliography when they exist. No `%` comment on the line of an entry key (bibtex loses
  the entry); an entry written from memory is marked unchecked at the top of the `.bib` and listed to the user.
- Words go in captions, symbols and code names in figures, so one figure set serves both languages; the caption says
  « données synthétiques » when they are.
- Figures are drawn at 6.5 in and included at `width=\textwidth`; a smaller width makes the labels unreadable. One
  function per figure, fixed seed, fixed order and colour per mode. Look at every figure as PNG (Read) before inserting it.
- **Length**: the body (introduction to conclusion, figures included) is at most 10 pages; details, secondary tables and
  extra measurements go to the appendix. The abstract and the conclusion must be understood alone: say what each unit is,
  and against what each number is compared.
- **Haiku reread**, before delivering: a fresh Haiku agent (`Agent`, `model: "haiku"`, not the `reporter` that wrote the
  text) lists, for both versions, the sentences that can be simpler and the words that are not shared by French and
  English. Apply what keeps the meaning; never change a number, formula, label or citation on its advice.
- **Comprehension test**, after that reread: give another fresh Haiku agent only the text of the `resume` box and of the
  conclusion, and ask three questions (which problem, which result, which limit). Compare its answers with the report; a
  wrong or empty answer marks a passage to rewrite, then test again.

## Build and check

```bash
~/Documents/Git/PhysiCell/.venv/bin/python experiments/<name>/make_<name>_report.py
cd reports/<date>/<name> && for d in <name>_fr <name>_en; do latexmk -pdf -interaction=nonstopmode $d.tex; grep -c '^!' $d.log; grep -i 'undefined\|overfull' $d.log; done
pdftoppm -r 55 -png <name>_fr.pdf <scratchpad>/page   # Read every page (layout check below)
```

Before building, run the **readability checklist** on every `defi` and `prop`: Idea, Objects (every symbol of the formula listed),
Example (hand-checked), transition after; every symbol in the glossary; no two boxes in a row without a sentence; the notation
matches the code that computes it.

0 errors, 0 undefined references and 0 overfull boxes is the target (an `infwarerr` package line is not a warning).

**Layout check (every page, before the report is called done).** Render every page and read the bottom third of each:
a figure, its caption, a box or a formula must not be cut by a page break or run past the margin. Fix a split by
`\begin{figure}[H]` with `\FloatBarrier` before the next section, a `\needspace{6\baselineskip}` before a box, or a
shorter figure width; never by dropping content. A cut box is a defect even when LaTeX reports no error.

Build files are ignored by git; commit (only when asked, on main, never push) the .tex, macros, tables, figures,
`cours.sty`, `.bib` and the PDFs.

## Report to the user

Name the audience in one line, link the PDFs, give page counts and warnings left, list unchecked references, say whether
anything is committed.

## Detailed version

For the long record (one section per study, protocol, readings fixed before the run, doubts, errors, plus a
machine-readable twin for AI readers), use `/report-detailed` after this skill; its Part II is written by Sonnet subagents
from the same numbers script.
