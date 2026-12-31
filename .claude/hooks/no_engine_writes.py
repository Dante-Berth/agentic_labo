#!/usr/bin/env python3
"""Refuse a shell command that would write the engine checkout.

The laboratory reads the operator's PhysiCell checkout and never writes it: a
borrowed model file is copied *out* of it, never patched inside it, and the
checkout must stay clean so ``open_experiment`` can record its commit with the
study.  ``permissions.deny`` in ``.claude/settings.json`` already covers the
file-writing tools; this hook covers the shell, which a path rule cannot see
into.

Read as a PreToolUse hook: the payload arrives on stdin, a refusal leaves on
stdout, silence means "no opinion".  It is a filter, not a proof: it
recognises the writing forms this repository actually uses, and a command it
lets through is not thereby approved.

Standard library only, so it runs under any interpreter on PATH.
``python3 no_engine_writes.py --selftest`` runs the cases below.
"""

from __future__ import annotations

import json
import re
import shlex
import sys

# A token that names a path inside an engine checkout: PhysiCell/, the
# accelerated branch PhysiCell_vroom_vroom/, or the directory itself.
ENGINE = re.compile(r"(?:^|/)[Pp]hysi[Cc]ell(?:_[A-Za-z0-9_.-]+)?(?:/|$)")

DESTROYS = {"rm", "rmdir", "truncate", "shred", "chmod", "chown", "touch", "mkdir"}
COPIES = {"cp", "mv", "rsync", "install"}
MUTATING_GIT = {
    "checkout", "clean", "reset", "restore", "stash", "apply", "commit",
    "add", "rm", "mv", "switch", "merge", "rebase", "pull",
}

SEPARATORS = re.compile(r"\|\||&&|[|;&]")


def engine(token: str) -> bool:
    return bool(ENGINE.search(token))


def tokens_of(segment: str) -> list[str]:
    try:
        return shlex.split(segment)
    except ValueError:
        return segment.split()


def verdict(command: str) -> str | None:
    """Return the reason to refuse, or None."""
    for segment in SEPARATORS.split(command):
        words = tokens_of(segment)
        if not words:
            continue

        # A redirection whose target lies in a checkout.
        for i, word in enumerate(words):
            if word in (">", ">>") and i + 1 < len(words) and engine(words[i + 1]):
                return "writes the engine checkout by redirection"
            if word.startswith((">", ">>")) and len(word) > 1 and engine(word.lstrip(">")):
                return "writes the engine checkout by redirection"

        # The command word, past an environment prefix such as OMP_NUM_THREADS=8.
        rest = [w for w in words if "=" not in w.split("/")[0] or w.startswith("-")]
        if not rest:
            continue
        verb = rest[0].split("/")[-1]
        arguments = rest[1:]

        if verb in DESTROYS and any(engine(w) for w in arguments):
            return f"{verb} inside the engine checkout"

        if (
            verb == "sed"
            and any(a.startswith("-i") for a in arguments)
            and any(engine(w) for w in arguments)
        ):
            return "edits a file of the engine checkout in place"

        if verb == "tee" and any(engine(w) for w in arguments):
            return "writes the engine checkout through tee"

        if verb in COPIES:
            targets = [w for w in arguments if not w.startswith("-")]
            # Copying out of the checkout is the normal, permitted direction;
            # only the destination, the last operand, is refused.
            if targets and engine(targets[-1]):
                return "copies into the engine checkout, instead of out of it"

        if verb in {"git", "make"}:
            uses_checkout = False
            for i, word in enumerate(arguments):
                attached = word.startswith("-C") and len(word) > 2 and engine(word[2:])
                spaced = (
                    word == "-C" and i + 1 < len(arguments) and engine(arguments[i + 1])
                )
                if attached or spaced:
                    uses_checkout = True
            if uses_checkout:
                if verb == "make":
                    return "builds inside the engine checkout, which must stay clean"
                if any(a in MUTATING_GIT for a in arguments):
                    return "changes the state of the engine checkout"

    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    command = (payload.get("tool_input") or {}).get("command") or ""
    reason = verdict(command)
    if reason is None:
        return 0
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    f"{reason}. The laboratory reads the engine and never writes it: "
                    "copy the file out and change the copy."
                ),
            }
        },
        sys.stdout,
    )
    return 0


E = "/home/x/Git/PhysiCell"
CASES: list[tuple[str, bool]] = [
    (f"echo x > {E}/config/x.xml", True),
    (f"rm -rf {E}/output", True),
    (f"cp files/cells.csv {E}/config/", True),
    (f"sed -i s/a/b/ {E}/main.cpp", True),
    (f"git -C {E} checkout .", True),
    (f"make -C {E} -j8", True),
    (f"cat f | tee {E}/config/x.xml", True),
    (f"cd /repo && rm -f {E}/config/cells.csv", True),
    (f"cp {E}/config/PhysiCell_settings.xml models/tme-nucleus/files/", False),
    (f"git -C {E} rev-parse HEAD", False),
    (f"git -C {E} status --porcelain", False),
    (f"ls {E}/output", False),
    (f"grep -n dt {E}/config/PhysiCell_settings.xml", False),
    ("uv run python -m pytest -q", False),
    ("make -j8", False),
    ("rm -rf experiments/2026-12-31_plan_ablation/out", False),
]


def selftest() -> int:
    failures = 0
    for command, expected in CASES:
        got = verdict(command) is not None
        if got != expected:
            failures += 1
            print(f"FAIL expected refuse={expected} got={got}: {command}")
    print(f"{len(CASES) - failures}/{len(CASES)} cases pass")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv[1:] else main())
