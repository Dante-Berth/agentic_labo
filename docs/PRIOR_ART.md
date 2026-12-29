# Prior art on the central claim

Read this before writing the claim into a paper, a slide or an abstract. The mechanism this
repository was opened to test — *fit a distribution over simulator parameters, then train the
policy over that distribution instead of at one point* — *is already established in robotics*,
with the point-estimate comparison already run and already published. What is open is the
**regime**, not the mechanism.

Established 2026-12-29 by a literature review. PubMed returns 0 for PhysiCell + calibration +
Bayesian and 0 for RL + ABM + tumor microenvironment + policy. bioRxiv offers date and category
only, so it **cannot** be searched for a method, and its silence here is an unchecked gap rather
than a negative result.

## 1. The mechanism is not new

| Work | What it already did |
|---|---|
| **BayesSim** — Ramos, Possas & Fox, RSS 2019, [arXiv:1906.01728](https://arxiv.org/abs/1906.01728) | Likelihood-free inference of a **posterior** over simulator parameters, used as the domain-randomisation distribution. The original. |
| **BayRn** — Muratore et al., 2020, [arXiv:2003.02471](https://arxiv.org/abs/2003.02471) | The same, with the distribution driven by policy return rather than by fit. |
| **NPDR** — Muratore et al., CoRL 2021 (PMLR 164) | Neural posterior estimation, iterated: calibrate, train, re-calibrate. |
| **DROPO** — Tiboni, Arndt & Kyrki, [arXiv:2201.08434](https://arxiv.org/abs/2201.08434), *Robotics and Autonomous Systems* 2023, [10.1016/j.robot.2023.104432](https://doi.org/10.1016/j.robot.2023.104432) | **The closest match to this repository's claim.** Fits a distribution rather than a point, compares explicitly against point-estimate system identification, and includes a misspecified (unmodelled-phenomenon) scenario. |
| Decision-focused learning — Elmachtoub & Grigas [arXiv:1710.08005](https://arxiv.org/abs/1710.08005); Donti, Amos & Kolter [arXiv:1703.04529](https://arxiv.org/abs/1703.04529) | "Calibrate for the decision, not for the fit" as a general principle. Older still: the suboptimality of certainty equivalence under parameter uncertainty, in dual control. |

**Consequence.** "A posterior beats a point" may not be presented as this work's contribution.
Any text that does is wrong, and a reviewer who knows DROPO will say so in one line.

## 2. It is not even a theorem — there are counterexamples

| Work | What it shows |
|---|---|
| Ghosh et al., NeurIPS 2021 (34:25502), [arXiv:2107.06277](https://arxiv.org/abs/2107.06277) | Training over a posterior and deploying a **memoryless** policy is an epistemic POMDP solved only approximately. A policy optimal for the posterior's MDPs can be arbitrarily suboptimal on the truth — in their construction, beaten by a random policy. |
| Chen et al., ICLR 2022, [arXiv:2110.03239](https://arxiv.org/abs/2110.03239) | The domain-randomisation solution is properly a history-dependent-policy problem; a memoryless policy is the wrong object. |
| *Dynamics Randomization Revisited*, [arXiv:2011.02404](https://arxiv.org/abs/2011.02404) | Broad randomisation produces conservative, low-amplitude actions with little real robustness gain. |

The third row is the dangerous one here, because this project's reward **pays for acting less**
(on one such objective the reward was measured as optimal at dose 0 although dose 0.4 cures). See
[L10](../LAWS.md) — an advantage in return that disappears at matched dose was conservatism, not
robustness.

## 3. What is actually open

Not found, in any search run: this mechanism on an **agent-based biological** simulator. The
neighbouring literature exists and does not join up — emulator-based Bayesian calibration of
cancer models (CISNET, [medRxiv 2023.02.27.23286525](https://doi.org/10.1101/2023.02.27.23286525))
and RL on ABMs ([10.1371/journal.pone.0340426](https://doi.org/10.1371/journal.pone.0340426)) are
separate lines.

The regime differs from robotics in three ways that could each break the mechanism:

1. **Per-episode stochasticity may exceed the posterior's parameter spread.** In an ABM the seed
   moves the outcome; in a robot arm it barely does. If seed noise dominates, posterior width is
   a rounding error and the arms cannot separate.
2. **The data are three noisy timepoints of a few count summaries**, not a trajectory. The
   posterior may be near-prior, in which case the arm is mislabelled: width was tested, Bayes
   contributed nothing.
3. **Misspecification is structural**, a missing rule, not a wrong number. No parameter value
   compensates for a rule the model cannot express.

So the honest framing is **"when does posterior-training stop working on a stochastic ABM"**, and
the honest expected outcome is a **boundary condition**, not a win. A boundary condition is
publishable; a rediscovery is not.

## 4. Verification status of this page

The robotics and decision-focused-learning records in §1 and §2 were recognized from prior
knowledge at the time of writing. They were **not** checked against Crossref (curl to Crossref is
denied in this environment) and PubMed does not index them. The two §3 records sit in biomedical
venues and are checkable through the PubMed connector; that check has not been run. Treat every
identifier here as needing one verification pass before it enters a bibliography.
