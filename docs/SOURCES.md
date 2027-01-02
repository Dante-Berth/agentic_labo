# Sources — every article behind a constant, in one place

One entry per article, with what it supports and **how far it was verified**. A constant with no
entry here is "chosen". Status words: **abstract** = the agent read the PubMed abstract; **full
text** = the agent read the article; **not read** = cited by another source or found by title only.
Nothing here was re-read by the main session on 2027-01-02: these are the findings of three
literature agents, so check an entry against its DOI before putting it in a paper.

Add a row here before a constant is marked "sourced" in a `build.py`, and cite the row's DOI there.

## T-cell motility in tumors (feeds `tme-hot`: speed, bias, persistence)

| Article | DOI | Supports | Verified | Caveat |
|---|---|---|---|---|
| Bougherara 2015, Front Immunol | 10.3389/fimmu.2015.00500 | CD8 speed in stroma 3.27 (lung) / 4.04 (ovary) against 6.53 / 5.16 µm/min in islets; angle to the tumor edge 53.8 ± 6.5° (random = 45°) | full text | fresh human slices, ex vivo; absence of bias, not a measured gradient |
| Mrass 2006, J Exp Med | 10.1084/jem.20060710 | endogenous TIL 5.6–5.9 µm/min (IQR 3.8–8.1); movement not directed "against long-range chemokine gradients" | full text | mouse, mostly explant; in vivo n = 4 tumors |
| Boissonnas 2007, J Exp Med | 10.1084/jem.20061890 | OT-I CTL 4 ± 2 µm/min with antigen, 10 ± 4 without; 33 ± 17 % of time stopped | full text | transferred, activated CTL; speed includes stops, so it is not PhysiCell's `migration_speed` |

**Not found:** a persistence time in a tumor; cell volumes as numbers (Wang 2023,
10.1038/s41467-023-42817-y, and Bryan 2014, 10.1039/c3lc51022k, show them in figures only).

## Killing (feeds `tme-hot`: `attack_rate`, `attack_duration`, the damage rule)

| Article | DOI | Supports | Verified | Caveat |
|---|---|---|---|---|
| Halle 2016, Immunity | 10.1016/j.immuni.2016.01.010 | serial killing in vivo, 2–16 targets per CTL per day, mean about 6; killing more likely with more than 2 CTL in contact | abstract | virus-infected targets, not tumor; a mathematical model is in the loop; the rate includes time without contact |
| Weigelin 2021, Nat Commun | 10.1038/s41467-021-25282-3 | solid-tumor killing is additive: about 3 sub-lethal hits, at least 100–150 min from contact to death | abstract | statistical model; melanoma |
| Droplet study (first author named only as "Sullivan" by the agent; title not recorded) | 10.1038/s41419-020-03173-7 | 9.6 h (anti-PD1) to 18.3 h (combination) from encapsulation to death, n = 50 per condition | abstract | in vitro; timed from encapsulation, not from contact |
| Immunity 2017 (author not recorded by the agent; look up the DOI) | 10.1016/j.immuni.2017.03.011 | cytokine niches of 80–120 µm in vivo (IL-2) | abstract | IL-2, not IFN-γ: a transposition, so "grounded" and not "measured" |
| IL-2 reaction–diffusion model, PLoS Comput Biol 2015 (authors not recorded) | 10.1371/journal.pcbi.1004206 | sharp gradient over a few cell diameters | abstract | a model, not a measurement |

**Not found:** diffusion coefficient or half-life of CXCL9/CXCL10 in tissue; the range of IFN-γ around
a CTL. Both stay "chosen" and go to the sensitivity analysis.

## The stromal barrier (feeds the fibroblast idea in [IDEAS.md](../IDEAS.md))

| Article | DOI | Supports | Verified | Caveat |
|---|---|---|---|---|
| Salmon 2012, J Clin Invest | 10.1172/JCI45817 | human live tissue slices: T cells move in loose matrix, poorly in dense, aligned fibres around tumor islets; collagenase raises contacts with cancer cells | abstract | full text refused by PMC; no numbers recovered |
| Hartmann 2014, Clin Cancer Res | 10.1158/1078-0432.CCR-13-2972 | dense collagen abolishes chemokine-guided migration; T cells mostly stay away from tumor nests | abstract | in vitro, densities not in the abstract |
| Mariathasan 2018, Nature | 10.1038/nature25501 | excluded phenotype = CD8 in a fibroblast/collagen-rich stroma; anti-TGF-β plus anti-PD-L1 lets T cells enter and the tumor regress | abstract | mouse effect; no fraction of T cells quantified |
| Feig 2013, PNAS | 10.1073/pnas.1320318110 | FAP+ cell depletion or CXCR4 block lets T cells accumulate among cancer cells | abstract | a chemokine mechanism, not a mechanical one: the main rival explanation |
| Jiang 2016, Nat Med | 10.1038/nm.4123 | FAK inhibition reduces fibrosis, doubles survival, sensitizes to anti-PD-1 | abstract | mouse |
| Arroyo-Vázquez 2026, Comput Methods Programs Biomed | 10.1016/j.cmpb.2026.109690 | a PhysiCell model calibrated on PBMC in collagen at 2 and 4 mg/mL: directed migration drops at 4 mg/mL, read as a chemosensory effect | abstract | PBMC, glioblastoma, two concentrations; another model, so [L7](../LAWS.md) forbids comparing numbers |

**Not found or not searched:** Ene-Obong 2013 (the query failed, retry by DOI); LOX inhibition;
hyaluronidase. No pore size, no speed in the barrier, no fraction of T cells crossing it.

## The "Johnson" model

Jeanette A. I. Johnson is a co-author of BIWT (Bergman et al., Bioinformatics 2025,
10.1093/bioinformatics/btaf571): it initialises PhysiCell models from spatial and single-cell data.
It is **not** a cold-to-hot model. No PhysiCell cold-to-hot paper by that author was found; do not
cite it as one. If the model meant is another, its title or link is needed.

## Three rival readings of "exclusion", so no experiment assumes one

1. A physical barrier (matrix, fibroblasts): Salmon, Hartmann, Mariathasan.
2. A chemokine effect (CXCL12/CXCR4): Feig 2013.
3. A matrix that weakens the chemokine gradient: Arroyo-Vázquez 2026.
