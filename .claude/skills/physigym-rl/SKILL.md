---
name: physigym-rl
description: Build, run and debug reinforcement learning on PhysiCell with PhysiGym (gymnasium env, ModelPhysiCellEnv hooks, action and observation modes, SAC training, vectorized workers). Use whenever an env, reward, observation, action space or training script is written or changed.
---

# PhysiGym and RL on PhysiCell

The engine is **PhysiCell**; the `accelerated` branch only makes it faster and changes no result.
Engine roots are resolved by `agentic_labo/config.py` and nowhere else — see
[docs/INTEGRATION.md](../../../docs/INTEGRATION.md). Every number on this page was measured on one
model: it is a reference point, not a property of PhysiGym, and none of them transfers to a new
model without being re-measured ([L7](../../../LAWS.md)).

## How the pieces fit

1. **The core env is never edited.** `CorePhysiCellEnv` (`physicell_core.py`) owns `reset` (starts
   PhysiCell from the settings XML), `step` (applies the action, advances one gym step, observes)
   and `close`.
2. **A model subclasses it** as `ModelPhysiCellEnv` and implements the hooks the base class raises
   `NotImplementedError` for: `get_action_space`, `get_observation_space`, `get_observation`,
   `get_info`, `get_terminated`, `get_reset_values`, `get_reward`, `get_img`. The reward lives in
   `get_reward` and nowhere else.
3. **`step(action)` takes a dict**, and each key must match a `user_parameter`, `custom_variable`
   or `custom_vector` label declared in the XML. Bool and int values go through
   `physicell.set_variable`, the rest through `set_parameter`. The C++ side reads them in
   `custom.cpp`, which is where an intervention gets **one** entry point — one function, so that
   the dose gate has one thing to measure.
4. **A wrapper sits on top** and owns what is an experimental choice rather than a model property:
   action mode, delta clipping, action repeat, observation mode, reward terms, traces.
5. **A training script** trains the agent or runs a baseline policy; a vectorized module runs N
   envs in subprocesses.

**One PhysiCell env per process.** Never create two in one runtime: that is the engine's global
state, not a convention.

## Install and import

- PhysiGym installs a model by copying its package into a PhysiCell user project, then overlaying
  the model's own env files onto the installed `physigym/envs/`. The C++ extension builds with
  `pip install --no-deps --no-build-isolation` from its `extending` directory.
- **The interpreter is not interchangeable.** Only an environment where both the compiled
  extension and the RL library are installed can run a training script; a script that drives a
  real engine states its interpreter explicitly.
- **Import order decides which checkout loads.** Several entries are needed on `sys.path` — the env
  package, its parent, and the tree root. With one missing, the import silently resolves to another
  checkout and fails later with an unrelated keyword error, which reads as a bug in your model.
- Put the freshly built extension first on `PYTHONPATH`; a stale shared object is the usual cause
  of a worker that dies at reset.
- Build the env with the tree root as the working directory: it needs `config/` and the compiled
  binary beside it. A wrong working directory loads **zero rules** and still exits 0
  ([L2](../../../LAWS.md)).
- Never mix the env files of two checkouts.

## Choices that change a result

Each of these is a condition of the experiment, fixed in the registration before the run, not a
setting to adjust once the numbers are in.

- **The action space is a Python flag, not an XML field.** A spatially uniform action and a
  targeted one (position, radius, amplitude) are the same XML with a different wrapper. Declare
  which one ran; the XML will not tell you.
- **The observation mode gets one short ID** and one meaning, used in every file, figure and log
  line. An image mode embeds its grid size in that ID.
- **The cost term of the reward is frozen** once runs exist ([L6](../../../LAWS.md)). A global
  scale over the whole reward is allowed, because it keeps the balance between terms; reweighting
  one term is not. A cost term weighted by volume charges a uniform action far more than a targeted
  one for the same commanded quantity — measured at 15.9x on one model — so its weight is often the
  effect under study rather than a nuisance.
- **Action repeat and the gym step length set the decision rate**, which is a condition. Report
  decisions per simulated hour, not the raw step count.
- **Delta clipping happens in the wrapper**, so the replay buffer stores the clipped action. Any
  post-hoc reading of the commanded action is reading the clipped one.
- **The terminal convention matters.** When the time limit is treated as a terminal state, a
  potential-shaping term stays policy-invariant only if the potential is zero at that state. Test
  that before trusting a shaped return.
- **A reported return is usually smoothed.** State the window and whether it is discounted. Curves
  carry a mean and a ±1 sd band over replicates ([L3](../../../LAWS.md)).

## Adding a reward term

1. Add the quantity as a method of `ModelPhysiCellEnv` that reads the cells **once** per step.
2. If it is a shaping term, keep the previous step's value in the env and reset it in
   `get_reset_values`, so the term is `gamma * phi(s') - phi(s)`.
3. Log every term of the reward **separately** in `info`. A sum alone cannot be debugged.
4. Test the sum with scripted policies before any training: each term must have the expected sign
   under a policy that never acts, one that always acts at the maximum, and one that acts at
   random. Three cheap runs, and they catch a sign error that a week of training would hide.
5. Have the diff reviewed against [LAWS.md](../../../LAWS.md), the cost term and the confound
   questions in particular (`red-team`).

## Baselines and checks

- **Always run a no-action baseline and a random baseline** on the same model, quoted with n and
  ±1 sd. A reference from another model means nothing here; re-measure.
- **A policy that stopped acting has collapsed**, and the mean return will not say so. Watch the
  magnitude of the action itself. A trained policy that doses low and flat — flat in time and flat
  in the size of what it is treating — is open loop, whatever its return
  ([L10](../../../LAWS.md)).
- **Verify the rules count in the log** before trusting any treated arm ([L2](../../../LAWS.md)).
- **Verify that the intervention reached the field**, not that the action was commanded: read the
  substrate or the cell state (gate C in [docs/PROTOCOL.md](../../../docs/PROTOCOL.md)). With zero
  diffusion and no boundary source, it arrives only where it is injected.
- **Read each series apart.** Numbers of one series never repair another ([L7](../../../LAWS.md)).

## Pitfalls

- **A worker that segfaults at reset** can leave the pool spinning at full CPU with no output when
  the loop has no rebuild. Check for live output, not for a live process.
- **Asynchronous stepping gains a few percent**, not a factor: one run gave +15.3% and three
  alternated runs gave +3%. Alternate the conditions when benchmarking anything stochastic.
- **Trace folders are named by episode**, so a restarted pool overwrites old traces. Order by file
  time, not by number.
- **Never touch a station while a batch runs** without asking the user first, even read-only.

## Not verified here

No training has been run from this repository. Everything above is a contract and a set of checks;
the first run that exercises it owes a log entry with its own numbers.
