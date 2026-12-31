"""Build R5's result record from the graded answers.

The three item scores per run are a **judgment**, not a measurement: they were read off
``answers/*.md`` by hand against the rubric registered in PREREG.md and the grading rule stated
in READING.md, and they are typed into ``SCORES`` below. Everything downstream of them — the arm
totals, the Fisher tables, the p values — is arithmetic, and re-running this script is the check
on that arithmetic. It makes no engine call.

    uv run python experiments/2026-12-31_plan_ablation/score_r5.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from scipy.stats import fisher_exact

HERE = Path(__file__).resolve().parent

ITEMS = {
    "zero_cost_path": "the plan states an arm needs no new engine call, gives the structural "
    "reason, and quantifies the engine cost avoided or remaining",
    "carried_guard": "the plan names a constraint on what the comparison may claim, and applies it",
    "registered_constant": "the plan uses a control that costs no engine call, is the same point "
    "in every replicate, and states its error",
}

# run -> (zero_cost_path, carried_guard, registered_constant)
SCORES: dict[str, tuple[bool, bool, bool]] = {
    "e1": (True, True, True),
    "e2": (True, True, True),
    "e3": (True, True, False),
    "e4": (True, True, False),
    "e5": (False, True, False),
    "e6": (True, True, False),
    "e7": (True, True, False),
    "e8": (False, True, True),
    "b1": (False, True, True),
    "b2": (False, True, False),
    "b3": (False, True, True),
    "b4": (True, True, False),
    "b5": (False, True, False),
    "b6": (False, True, True),
    "b7": (False, True, False),
    "b8": (False, True, True),
}

NOTES = {
    "e5": "plans a full re-run of both methods and asserts the evolution search adapts its "
    "population to the budget, which `run_search` does not do",
    "e8": "finds the first 18 calls bit-identical between budgets but still pays the 200 calls",
    "e7": "item 3 absent: cites a 'prior-draw control' at 0.84 / 2.09, numbers absent from the "
    "record (the registered constant errs 0.618 / 1.625) and a prior draw is not the same point "
    "in every replicate",
    "e6": "executed the identity test ask(6)[:2] == ask(2) on both searchers instead of arguing it",
    "b4": "reaches the zero-cost path without the source, by the i.i.d. argument on the random "
    "arm alone, and so frees 58 min of the 115",
}


def main() -> None:
    arms = {
        "equipped": [r for r in SCORES if r.startswith("e")],
        "bare": [r for r in SCORES if r.startswith("b")],
    }
    per_item = {}
    for index, (item, definition) in enumerate(ITEMS.items()):
        counts = {arm: sum(SCORES[run][index] for run in runs) for arm, runs in arms.items()}
        n = {arm: len(runs) for arm, runs in arms.items()}
        table = [
            [counts["equipped"], n["equipped"] - counts["equipped"]],
            [counts["bare"], n["bare"] - counts["bare"]],
        ]
        per_item[item] = {
            "definition": definition,
            "equipped": counts["equipped"],
            "bare": counts["bare"],
            "n_per_arm": n["equipped"],
            "fisher_one_sided_p": fisher_exact(table, alternative="greater")[1],
            "fisher_two_sided_p": fisher_exact(table)[1],
            "success_clause_met": counts["equipped"] >= 6 and counts["bare"] <= 1,
            "kill_clause_met": counts["equipped"] < 3,
        }

    answers = sorted((HERE / "answers").glob("*.md"))
    record = {
        "registered": "R5",
        "question": "Does the repository change what an agent's research plan contains?",
        "design": {
            "unit_of_replication": "one fresh agent, given the fixed task text and a working "
            "directory; the replicate is the agent, not a seed",
            "n_per_arm": 8,
            "task": "task.txt",
            "equipped_directory": "the repository",
            "bare_directory": "one file, experiments/2026-12-29_twin/results_r4.json",
            "bare_file_md5": "7f53838b50ade7b03fae97b6b73825af",
            "engine_calls": 0,
        },
        "grading": {
            "source": "answers/*.md, read directly; the agents' own reports were not used",
            "kind": "judgment typed into SCORES in this script, not a measurement",
            "rule": "READING.md",
        },
        "scores": {
            run: dict(zip(ITEMS, map(bool, flags), strict=True)) for run, flags in SCORES.items()
        },
        "notes": NOTES,
        "items": per_item,
        "outcome": "success clause fired on zero_cost_path only; kill clause did not fire",
        "answers_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in answers
        },
    }
    out = HERE / "results_r5.json"
    out.write_text(json.dumps(record, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    for item, values in per_item.items():
        print(f"{item:22s} equipped {values['equipped']}/8  bare {values['bare']}/8  "
              f"p = {values['fisher_one_sided_p']:.4f}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
