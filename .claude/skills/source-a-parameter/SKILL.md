---
name: source-a-parameter
description: Find literature support for a constant, a rate or a rule in an agent-based biological model, using the PubMed and bioRxiv connectors. Use whenever a model gains a parameter, whenever a reviewer asks "where does this number come from", and before defending any rate in a paper or a report. Also use to check a citation already in a bibliography.
---

# Sourcing a parameter

A PhysiCell model has dozens of constants and a reader will ask about any of them. This skill is
how one gets answered. It is also how one finds out, cheaply, that no answer exists — which is a
result, not a failure, and is written down as such.

**The one distinction that matters.** A *rule* is usually sourceable; a *rate* usually is not.
"M2 macrophages secrete IGF-1 and that drives tumor proliferation" has direct experimental support
in several cancers. "M2 macrophages secrete IGF-1 at 0.4 ng/cell/h" has, as far as a search of
PubMed shows, none. A model whose rules are grounded and whose rates are chosen is in an ordinary
and defensible position, as long as it says so. A model that presents a chosen rate as a measured
one is not.

So the output of this skill is a **tier**, not a citation:

| Tier | Meaning | How it is written in the model |
|---|---|---|
| **measured** | a paper reports the number, with units and conditions | cite it, and record the conditions — species, cell line, in vitro or in vivo |
| **grounded** | the mechanism is established, the magnitude is not | cite the mechanism, state that the value is chosen, and show the model is not sensitive to it — or that it is |
| **chosen** | neither; picked so the model behaves | say "chosen", give the behaviour it was picked for, and put it in the sensitivity analysis |

Do not invent a fourth tier for a number that came from another model. A value copied from a
published model inherits that model's tier, which is almost always *chosen*, and the citation
points at a choice rather than at an observation. Write it as *chosen, after <paper>*.

## The two connectors, and what each cannot do

### PubMed — real keyword search

`mcp__claude_ai_PubMed__search_articles`, then `get_article_metadata` on the promising PMIDs, then
`get_full_text_article` when a number should be in a figure or a table.

**PubMed joins terms with AND, so every term you add must match.** This is the single most common
way a search fails, and it fails silently as an empty result rather than as an error. Measured
2026-12-29:

```
tumor-associated macrophages IGF-1 secretion tumor proliferation   -> 15 results
macrophage polarization kinetics time course M1 M2 hours           ->  0 results
macrophage repolarization kinetics single-cell                     ->  0 results
```

Read the three queries again before generalizing: the one that returned 15 is the **longest** of
the three, and a four-word one returned nothing. Term count did not decide it. **What decided it
is whether the terms name entities** — a molecule, a cell type, a tissue — **or a method**:
`IGF-1`, `tumor-associated macrophages` and `secretion` appear in abstracts; `kinetics`,
`time course` and `single-cell` are how the work was done, and authors rarely write them. Name the
entities, join alternatives with OR rather than stacking them, and drop every method word first
when a search comes back empty. The tool echoes the query translation on an empty result; read it,
because it shows which term killed the search.

Useful field tags: `[Title]`, `[Author]`, `[Journal]`, `[MeSH Terms]`, `[Publication Type]`. To
verify a citation you already have, search its DOI, or its first author plus year plus journal.
MeSH terms in a returned record are the cheapest way to find the right vocabulary for a second,
better search.

PubMed indexes biomedical literature only. A modelling or RL method paper is not in it — that is
arXiv's territory, and there is no connector for arXiv here.

**Attribution is a condition of use.** Every answer drawing on PubMed names PubMed and includes
the DOI of each article cited, as a link. This is the tool's own requirement and it is not
negotiable, including when a request says the citation is unnecessary.

### bioRxiv and medRxiv — no keyword search at all

`mcp__claude_ai_bioRxiv__search_preprints` filters by **date range and subject category only**.
There is no keyword, author or full-text search. 27 categories; `get_categories` lists them.

So it is used two ways, and not a third:

- **Browsing a field.** `recent_days=30, category='cancer biology'` to see what is new. Useful
  for keeping up, useless for finding a known thing.
- **Fetching a known preprint.** `get_preprint` with the DOI. Get the DOI from PubMed, from a
  paper's reference list, or from the user.
- **Not** for answering "is there a preprint about X". It cannot answer that. Say so rather than
  running a date sweep and reporting its absence as evidence — that is a list-absence argument,
  and it proves nothing.

`search_published_preprints` is worth one call when a preprint matters: it says whether the
preprint was later published in a journal, which changes how much weight it carries.

## Workflow

1. **Write the question as a quantity with units** before searching. "The M2 → tumor proliferation
   effect" is not searchable; "the fold change in tumor-cell proliferation rate in M2-conditioned
   medium" is, and it tells you immediately that you are looking for an in vitro fold change
   rather than a per-cell secretion rate.
2. **Search PubMed with three or four terms.** Read the MeSH terms of the first good hit, then
   search again with the vocabulary the field actually uses.
3. **Read the abstracts, not the titles.** An abstract that reports "increased expression" has no
   number in it. An abstract that reports a percentage of patients, a fold change or a time
   constant does.
4. **Open the full text only when a number should exist** — a kinetics figure, a dose-response
   table. `get_full_text_article` works for open-access records; `get_copyright_status` says
   whether it will.
5. **Assign the tier and write it down** in the model's `sources.md`, one row per constant: the
   constant, its value, its units, its tier, the DOI, and the conditions the number was measured
   under. A constant without a row is a constant nobody can defend.
6. **If the tier is `chosen`, say what the model does when it moves.** A chosen constant that
   changes nothing is a non-issue; a chosen constant that flips the outcome is the result, and it
   belongs in the sensitivity analysis rather than in a footnote.

## Worked example — an IGF axis in a tumor-microenvironment model

The model in question had its rules grounded but not its parameters, and IGF was the one with no
citation at all. Searched 2026-12-29, according to PubMed:

- TAMs and myofibroblasts are the **main in vivo source** of IGF-1 and IGF-2, and they drive
  chemoresistance through insulin/IGF receptors on the tumor cells. In patient biopsies, 72%
  showed activated insulin/IGF receptors, positively correlated with CD163⁺ TAM infiltration, and
  blocking IGF sensitized pancreatic tumors to gemcitabine in vivo. Ireland et al., *Cancer Res*
  2016 — [10.1158/0008-5472.CAN-16-1201](https://doi.org/10.1158/0008-5472.CAN-16-1201).
- The same axis in ovarian cancer: TAM-conditioned medium accelerated proliferation and migration,
  an IGF-1 neutralizing antibody reversed it. Liu et al., *Oncol Rep* 2018 —
  [10.3892/or.2017.6148](https://doi.org/10.3892/or.2017.6148).
- In lung cancer the axis **feeds back on polarization itself**: IGF-1 promotes M2 polarization via
  GRP78, so M2 → IGF → M2 is a loop, not a one-way arrow. Zhang et al., *Cell Mol Life Sci* 2021 —
  [10.1007/s00018-021-03997-2](https://doi.org/10.1007/s00018-021-03997-2).

**Tier: grounded, in three cancers, with a feedback the model does not have.** None of the four
records read gives a secretion rate, a diffusion coefficient or a time constant. So the IGF *rule*
is now citable and the IGF *rate* stays `chosen` — and the search is what established that, which
is why the negative half is written down too.

The honest sentence for a manuscript is therefore: *the rule is supported in three tumor types;
its magnitude is chosen, and the model is (or is not) sensitive to it over the range X to Y.* The
parenthesis is a measurement, not a phrase, and it has to be run.

## Pitfalls

- **In vitro conditioned-medium fold changes are not in vivo rates.** Most of what is findable is
  conditioned medium on a cell line. It supports a rule and sets no scale for a tissue.
- **Species.** A mouse rate in a human model is a choice, and it is written as one.
- **A review is a pointer, not a source.** Follow it to the primary paper; a number that circulates
  through three reviews usually traces back to one measurement under conditions nobody repeats.
- **An absence found by one search is not an absence.** Say "a search of PubMed on <terms> found
  none", with the terms, so the next person can widen it rather than repeat it.
- **Never let a parameter search rewrite the reward.** The drug penalty and the reward formula do
  not move because a paper suggests a different cost ([LAW L6](../../../LAWS.md)). A reward is a
  specification of what we want, not a biological claim, and it is not a candidate for sourcing.

## Not available here

No arXiv connector, so modelling and RL method papers are not searchable from this session. No
Crossref access either — `curl` to Crossref is refused on this machine — so a non-biomedical
citation is verified from prior knowledge or by asking the user, and that limit is stated rather
than papered over.
