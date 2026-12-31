"""Gate D: the model is the model it says it is.

Gates A, B and C each catch a simulation that ran and lied about its result. This one catches the
step before: a simulation that ran *the wrong model* and had no way to say so.

The failure it exists for was paid for on 2026-12-30. The configuration driven by every run up to
then was whatever happened to sit in `<engine checkout>/config/`. Nothing declared which model
that was, so nothing could notice that it was not the one the write-up claimed, and the mistake
survived a registration, a closed study and a README. A paragraph would not have caught it; only a
declaration confronted with a measurement does, which is what the other three gates already do.

So a model declares itself in `model.toml`, and this module refuses to run it when the engine,
the cell types, the substrates or the rule count on disk disagree with the declaration. Three of
those fields are here because each one answers a failure already measured:

- `engine` / `engine_version` — the model says which simulator it needs. A checkout at another
  version, or another simulator entirely, is refused rather than silently driven.
- `expect.rules` — gate A counts the rules the engine *added* against the rules the CSV
  *declares*. Both numbers come from the same CSV, so a truncated CSV passes gate A: it declares
  fewer rules and the engine adds all of them. The model declaring the number closes that.
- `episodes_per_call` — the engine's `main.cpp` may loop over several identical episodes. On the
  checkout this was written against it runs four, so three quarters of every call is waste. A
  model that declares one and gets four must say so, because it changes the price of every
  measurement by a factor of four.

A fifth field, `[expect.digest]`, holds a SHA-256 per data file, and it subsumes the other
comparisons: a changed diffusion coefficient, boundary condition or initial value changes the
digest while every name and count stays identical. The named fields are kept alongside it anyway,
for a reason that is not redundancy — **a digest says that something changed, never what**. A
refusal naming "the rules file declares 2 rules, the model declares 6" is actionable; a refusal
naming two hexadecimal strings is a bisection. So the digest is the complete check and the named
fields are the readable one, and the gate reports both.

The digest is declared **per file and optional**, which is also deliberate. Some workflows mutate
the settings XML in place to inject a seed or an output folder, and a model whose XML is rewritten
at every run cannot declare a stable digest for it. Such a model declares the digests of the files
that are stable and leaves the mutated one out, instead of declaring a digest that fails for a
reason nobody will investigate twice.

A refusing gate needs somewhere to put what it refused. Otherwise the only move left to an operator
facing a red digest is to re-declare it, and that destroys the only copy of the state that caused
the refusal — the gate would trade a silently wrong model for a silently erased one. `capture()`
saves the files that are on disk right now as an **owned** model with its own generated declaration,
which turns a disagreement into a second model that can be driven, compared and cited. The refusal
message names that command, because a refusal that names no action is a refusal that gets worked
around.

The declaration a capture writes is generated, never typed. The only error gate D has caught so far
was a hand-typed cell count, taken from `wc -l` on a file with no trailing newline.

    python -m agentic_labo.backend.model capture --name <name> --episodes-per-call <n>
    python -m agentic_labo.backend.model check models/<name>

`tomllib` and `hashlib` are both in the standard library, so a declaration costs no dependency.
"""

from __future__ import annotations

import hashlib
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from agentic_labo.backend.gates import GateFailure, rules_declared
from agentic_labo.config import Engine
from agentic_labo.results.cells import cell_type_names
from agentic_labo.results.microenvironment import substrate_names

__all__ = [
    "DeclarationReport",
    "ModelDeclaration",
    "ModelDeclarationError",
    "ModelMismatchError",
    "capture",
    "check_declaration",
    "check_episodes",
    "digest_of",
    "engine_version",
    "main",
    "measure",
    "open_study",
    "read_declaration",
    "render_declaration",
    "resolve_files",
    "resolve_variants",
]

DECLARATION = "model.toml"
DIGEST = "sha256"
ENGINE_CONFIG = "engine:config"
VERSION_FILE = "VERSION.txt"
EPISODE_PREFIX = "episode"
OUTPUT = "output"


class ModelDeclarationError(ValueError):
    """The declaration itself is unusable: a missing field, or a field of the wrong kind."""


class ModelMismatchError(GateFailure):
    """What is on disk is not what the model declares. A gate failure, like A, B and C."""


@dataclass(frozen=True)
class ModelDeclaration:
    """What a model says about itself, before anything has been run.

    `files_root` is deliberately allowed to be the string `"engine:config"`. A model whose data
    files live in the engine checkout is a model this repository **borrows** rather than owns, and
    that is a fact about provenance worth recording in the declaration instead of in a comment.

    `variants` exists because a model can hold several initial conditions, one per arm of a
    comparison, and the engine reads only one of them — it reads `cells`. A study that compares
    arms writes the arm's file over `cells.csv` **in the run's own directory**. Without this field
    the arm files would be the one part of the model gate D does not see: undeclared, undigested,
    and able to change between the day the arms were designed and the day they were driven, which
    is the failure this whole module exists for. A variant is declared, digested and compared like
    any other data file. It is a *file name*, not a parameter: a study still records which one it
    wrote, because choosing an arm stays the study's choice and not the model's.
    """

    name: str
    engine: str
    engine_version: str
    episodes_per_call: int
    files_root: str
    settings: str
    rules: str
    cells: str
    cell_types: tuple[str, ...]
    substrates: tuple[str, ...]
    rule_count: int
    cell_rows: int | None
    owned: bool
    digests: dict[str, str]                          # file key -> "sha256:..."; may be empty
    directory: Path | None = None
    variants: dict[str, str] = field(default_factory=dict)   # arm name -> cells file

    @property
    def borrowed(self) -> bool:
        return not self.owned

    def describe(self) -> str:
        where = "owned here" if self.owned else f"borrowed from {self.files_root}"
        return f"{self.name} [{self.engine} {self.engine_version}, {where}]"


@dataclass(frozen=True)
class DeclarationReport:
    """Every comparison the gate made, passing ones included."""

    declaration: ModelDeclaration
    found_engine_version: str | None
    found_cell_types: tuple[str, ...]
    found_substrates: tuple[str, ...]
    found_rule_count: int
    found_cell_rows: int | None
    disagreements: tuple[str, ...]
    found_digests: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.disagreements


def read_declaration(path: Path) -> ModelDeclaration:
    """Read one `model.toml`. Every field this gate needs is required, none is inferred.

    A default would be a choice made silently, which is the whole failure this file exists for.
    """
    path = Path(path)
    if path.is_dir():
        path = path / DECLARATION
    if not path.is_file():
        raise ModelDeclarationError(f"no declaration at {path}")
    try:
        document = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as broken:
        raise ModelDeclarationError(f"{path} is not readable TOML: {broken}") from broken

    model = _table(document, "model", path)
    files = _table(document, "files", path)
    expect = _table(document, "expect", path)

    files_root = _string(files, "root", path, "files")
    variants = _variants(files, path)
    return ModelDeclaration(
        name=_string(model, "name", path, "model"),
        engine=_string(model, "engine", path, "model"),
        engine_version=_string(model, "engine_version", path, "model"),
        episodes_per_call=_integer(model, "episodes_per_call", path, "model"),
        files_root=files_root,
        settings=_string(files, "settings", path, "files"),
        rules=_string(files, "rules", path, "files"),
        cells=_string(files, "cells", path, "files"),
        cell_types=tuple(_strings(expect, "cell_types", path, "expect")),
        substrates=tuple(_strings(expect, "substrates", path, "expect")),
        rule_count=_integer(expect, "rules", path, "expect"),
        cell_rows=expect.get("cells") if isinstance(expect.get("cells"), int) else None,
        owned=files_root != ENGINE_CONFIG,
        digests=_digests(expect, path, variants=variants),
        directory=path.parent,
        variants=variants,
    )


def resolve_files(declaration: ModelDeclaration, *, engine_root: Path) -> tuple[Path, Path, Path]:
    """Where this model's three data files actually are: settings, rules, cells.

    A borrowed model resolves into the engine checkout; an owned one into its own folder. Nothing
    is copied here — the caller's run directory is where copies belong.
    """
    if declaration.borrowed:
        root = Path(engine_root) / "config"
    elif declaration.directory is None:
        raise ModelDeclarationError(f"{declaration.name} owns its files but has no directory")
    else:
        root = declaration.directory / declaration.files_root
    return (root / declaration.settings, root / declaration.rules, root / declaration.cells)


def resolve_variants(declaration: ModelDeclaration, *, engine_root: Path) -> dict[str, Path]:
    """Where this model's declared variant initial conditions are, by arm name. May be empty."""
    if not declaration.variants:
        return {}
    if declaration.borrowed:
        root = Path(engine_root) / "config"
    elif declaration.directory is None:
        raise ModelDeclarationError(f"{declaration.name} owns its files but has no directory")
    else:
        root = declaration.directory / declaration.files_root
    return {name: root / value for name, value in declaration.variants.items()}


def engine_version(engine_root: Path) -> str | None:
    """The engine's declared version, or `None` when the checkout does not state one.

    `None` is reported, never guessed: a version that cannot be read is not a version that matches.
    """
    found = Path(engine_root) / VERSION_FILE
    if not found.is_file():
        return None
    first = found.read_text().strip().splitlines()
    return first[0].strip() if first else None


def check_declaration(
    declaration: ModelDeclaration,
    *,
    engine: Engine,
    settings_xml_text: str,
    rules_csv_text: str,
    cells_csv_text: str | None = None,
    files: dict[str, Path] | None = None,
    refuse: bool = True,
) -> DeclarationReport:
    """Confront the declaration with the engine and the data files. Refuses on any disagreement.

    `files` maps the `[files]` keys to the resolved paths, and is required when the declaration
    declares any digest. A declared digest that nobody compares is worse than no digest: it reads
    like a check and is not one, which is the exact shape of the failure this gate exists for.

    `refuse=False` returns the report instead of raising, for a caller that wants to show every
    disagreement at once rather than the first.
    """
    disagreements: list[str] = []

    found_version = engine_version(engine.root)
    if declaration.engine != "physicell":
        disagreements.append(
            f"declares engine {declaration.engine!r}, which this repository cannot drive"
        )
    if found_version is None:
        disagreements.append(
            f"{engine.root} states no version in {VERSION_FILE}; "
            f"the model requires {declaration.engine_version}"
        )
    elif found_version != declaration.engine_version:
        disagreements.append(
            f"engine is {found_version}, the model requires {declaration.engine_version}"
        )

    found_types = tuple(cell_type_names(settings_xml_text).values())
    if found_types != declaration.cell_types:
        disagreements.append(
            f"cell types are {list(found_types)}, the model declares {list(declaration.cell_types)}"
        )

    found_substrates = tuple(substrate_names(settings_xml_text))
    if found_substrates != declaration.substrates:
        disagreements.append(
            f"substrates are {list(found_substrates)}, "
            f"the model declares {list(declaration.substrates)}"
        )

    found_rules = rules_declared(rules_csv_text)
    if found_rules != declaration.rule_count:
        disagreements.append(
            f"the rules file declares {found_rules} rules, the model declares "
            f"{declaration.rule_count}. Gate A compares the engine against this same file, so a "
            f"truncated file passes gate A and only this comparison catches it."
        )

    found_rows: int | None = None
    if cells_csv_text is not None and declaration.cell_rows is not None:
        found_rows = _data_rows(cells_csv_text)
        if found_rows != declaration.cell_rows:
            disagreements.append(
                f"the cells file holds {found_rows} rows, the model declares "
                f"{declaration.cell_rows}"
            )

    found_digests: dict[str, str] = {}
    if declaration.digests and files is None:
        disagreements.append(
            f"the model declares digests for {sorted(declaration.digests)} and no file paths were "
            f"given to compare them against. A declared digest nobody compares is not a check."
        )
    elif declaration.digests:
        for key, declared in sorted(declaration.digests.items()):
            path = (files or {}).get(key)
            if path is None:
                disagreements.append(f"a digest is declared for {key!r} but no path was given")
                continue
            if not Path(path).is_file():
                disagreements.append(f"a digest is declared for {key!r} but {path} does not exist")
                continue
            measured = digest_of(path)
            found_digests[key] = measured
            if measured != declared:
                disagreements.append(
                    f"{key} ({path}) hashes to {measured}, the model declares {declared}. The "
                    f"named fields above say nothing changed, so what changed is a value they do "
                    f"not cover: a coefficient, a boundary condition, an initial value or a "
                    f"placement. Save what is on disk before touching anything -- "
                    f"`python -m agentic_labo.backend.model capture --name {declaration.name}-"
                    f"<when-or-why>` copies it into an owned model with its own declaration -- "
                    f"then diff the two. Do not re-declare this digest: that destroys the only "
                    f"copy of the state that triggered the refusal."
                )

    report = DeclarationReport(
        declaration=declaration,
        found_digests=found_digests,
        found_engine_version=found_version,
        found_cell_types=found_types,
        found_substrates=found_substrates,
        found_rule_count=found_rules,
        found_cell_rows=found_rows,
        disagreements=tuple(disagreements),
    )
    if refuse and not report.ok:
        raise ModelMismatchError(
            f"{declaration.name} is not the model on disk:\n  "
            + "\n  ".join(report.disagreements)
        )
    return report


def open_study(
    name: str,
    *,
    engine: Engine,
    models_root: Path = Path("models"),
) -> tuple[ModelDeclaration, DeclarationReport]:
    """Put gate D in front of a study, once, and return the model it is allowed to drive.

    **Gate D belongs to a study, not to a run.** A study deliberately rewrites the settings XML —
    R1 writes a growth rate and an adhesion into it at every call — so a per-run digest would fail
    on every call and teach the operator to ignore the gate. What a study must establish is that
    the files it *starts from* are the declared ones. After that, every parameter it writes is a
    parameter it chose, and the run record says which model it chose it on.

    This is the call a study script makes before spending engine time. R1 spent 2.5 h without it.
    """
    declaration = read_declaration(Path(models_root) / name)
    settings, rules, cells = resolve_files(declaration, engine_root=engine.root)
    variants = resolve_variants(declaration, engine_root=engine.root)
    for path in (settings, rules, cells, *variants.values()):
        if not path.is_file():
            raise ModelMismatchError(f"{declaration.name} declares {path}, which does not exist")
    report = check_declaration(
        declaration,
        engine=engine,
        settings_xml_text=settings.read_text(),
        rules_csv_text=rules.read_text(),
        cells_csv_text=cells.read_text(),
        files={"settings": settings, "rules": rules, "cells": cells, **variants},
    )
    return declaration, report


def check_episodes(run_directory: Path, declaration: ModelDeclaration) -> int:
    """How many episodes one engine call wrote, against how many the model declares.

    A mismatch is refused because it is a price, not a detail: four identical episodes where one
    was declared means every measurement in a budget cost four times what the budget says.
    """
    output = Path(run_directory) / OUTPUT
    if not output.is_dir():
        raise ModelMismatchError(f"{output} does not exist; the call wrote no output at all")
    episodes = [p for p in output.iterdir() if p.is_dir() and p.name.startswith(EPISODE_PREFIX)]
    found = len(episodes) or 1                       # a flat output/ is one episode, not zero
    if found != declaration.episodes_per_call:
        raise ModelMismatchError(
            f"the call wrote {found} episodes, {declaration.name} declares "
            f"{declaration.episodes_per_call}. One engine call therefore delivers "
            f"{found / declaration.episodes_per_call:.3g} times the episodes the budget was "
            f"computed from, and its wall time scales the same way. Neither direction is a "
            f"detail: fewer means the budget bought less than it was priced for, more means "
            f"every call was paid for several times over."
        )
    return found


def _table(document: dict, name: str, path: Path) -> dict:
    found = document.get(name)
    if not isinstance(found, dict):
        raise ModelDeclarationError(f"{path} has no [{name}] table")
    return found


def _string(table: dict, key: str, path: Path, name: str) -> str:
    found = table.get(key)
    if not isinstance(found, str) or not found.strip():
        raise ModelDeclarationError(f"{path} [{name}] needs a non-empty string {key!r}")
    return found.strip()


def _integer(table: dict, key: str, path: Path, name: str) -> int:
    found = table.get(key)
    if not isinstance(found, int) or isinstance(found, bool) or found < 0:
        raise ModelDeclarationError(f"{path} [{name}] needs a non-negative integer {key!r}")
    return found


def _strings(table: dict, key: str, path: Path, name: str) -> list[str]:
    found = table.get(key)
    if not isinstance(found, list) or not found or not all(isinstance(x, str) for x in found):
        raise ModelDeclarationError(f"{path} [{name}] needs a non-empty list of strings {key!r}")
    return [x.strip() for x in found]


def measure(
    *,
    engine: Engine,
    settings: Path,
    rules: Path,
    cells: Path,
    episodes_per_call: int,
    variants: dict[str, Path] | None = None,
) -> dict:
    """Read every quantity a declaration declares, off the files as they are now.

    This is the other half of the gate. `check_declaration` compares a declaration against the
    disk; this reads the disk and *is* the declaration. Nothing here is typed by a human, which
    matters: the only error gate D has caught so far was a hand-typed cell count, taken from
    `wc -l` on a file with no trailing newline.
    """
    settings_text = Path(settings).read_text()
    return {
        "engine_version": engine_version(engine.root),
        "episodes_per_call": episodes_per_call,
        "cell_types": tuple(cell_type_names(settings_text).values()),
        "substrates": tuple(substrate_names(settings_text)),
        "rules": rules_declared(Path(rules).read_text()),
        "cells": _data_rows(Path(cells).read_text()),
        "digests": {
            "settings": digest_of(settings),
            "rules": digest_of(rules),
            "cells": digest_of(cells),
            **{name: digest_of(path) for name, path in sorted((variants or {}).items())},
        },
        "variants": {name: Path(path).name for name, path in sorted((variants or {}).items())},
    }


def render_declaration(
    name: str,
    measured: dict,
    *,
    files_root: str,
    settings: str,
    rules: str,
    cells: str,
    note: str = "",
    generator: str = "`backend.model capture`",
) -> str:
    """The `model.toml` text for what was measured. Generated, never typed."""
    version = measured["engine_version"]
    if version is None:
        raise ModelDeclarationError(
            "the engine states no version; a declaration cannot be generated from a checkout "
            "whose version cannot be read, because the field would have to be guessed"
        )
    lines = [f"# {name}, captured from the files on disk. Generated by {generator}."]
    if note:
        lines += [f"# {line}" for line in note.splitlines()]
    lines += [
        "",
        "[model]",
        f'name = "{name}"',
        'engine = "physicell"',
        f'engine_version = "{version}"',
        f"episodes_per_call = {measured['episodes_per_call']}",
        "",
        "[files]",
        f'root = "{files_root}"',
        f'settings = "{settings}"',
        f'rules = "{rules}"',
        f'cells = "{cells}"',
        *_variant_lines(measured.get("variants") or {}),
        "",
        "[expect]",
        "cell_types = [" + ", ".join(f'"{x}"' for x in measured["cell_types"]) + "]",
        "substrates = [",
        *[f'    "{x}",' for x in measured["substrates"]],
        "]",
        f"rules = {measured['rules']}",
        f"cells = {measured['cells']}",
        "",
        "[expect.digest]",
        *[f'{key} = "{value}"' for key, value in measured["digests"].items()],
        "",
    ]
    return "\n".join(lines)


def _variant_lines(variants: dict[str, str]) -> list[str]:
    """The `[files.variants]` block, or nothing when the model has one initial condition."""
    if not variants:
        return []
    return ["", "[files.variants]", *[f'{key} = "{value}"' for key, value in variants.items()]]


def capture(
    name: str,
    *,
    engine: Engine,
    settings: Path,
    rules: Path,
    cells: Path,
    into: Path,
    episodes_per_call: int,
    note: str = "",
    borrow: bool = False,
) -> Path:
    """Save the model that is on disk right now, as an owned model with its own declaration.

    This is what gate D's refusal points at, and it is the reason the refusal is safe to issue. A
    gate with no escape leaves one move: re-declare the digest. That move destroys the only copy of
    the state that triggered the refusal, so the gate would be trading a silent wrong model for a
    silently erased one.

    Capturing instead turns the divergent state into a model like any other: it has a name, a
    declaration, and its own copy of the three data files, so it can be driven, compared against the
    model it diverged from, and cited in the log. The disagreement becomes a measurement.

    `borrow=True` writes the declaration without copying the files, for a model that is to keep
    reading the checkout. It records the state; it does not preserve it, and the files can still
    change underneath. Capture owned unless there is a reason not to.

    Refuses to write inside the engine checkout. Every other gate in this repository reads the
    checkout and never writes it, and a rescue path that broke that rule would be the worst place
    to break it.
    """
    destination = Path(into) / name
    if _inside(destination, Path(engine.root)):
        raise ModelDeclarationError(
            f"{destination} is inside the engine checkout at {engine.root}. This repository reads "
            f"a checkout and never writes it."
        )
    if borrow and not all(
        _inside(Path(source), Path(engine.root) / "config") for source in (settings, rules, cells)
    ):
        raise ModelDeclarationError(
            "a borrowed capture declares the files are read from <engine>/config, and at least one "
            "of these is not there. Capture it owned instead, so the declaration names files that "
            "actually exist where it says they do."
        )
    if destination.exists():
        raise ModelDeclarationError(
            f"{destination} already exists. A capture never overwrites a saved model: the point is "
            f"to keep the earlier state, so give this one another name."
        )

    measured = measure(
        engine=engine,
        settings=settings,
        rules=rules,
        cells=cells,
        episodes_per_call=episodes_per_call,
    )
    destination.mkdir(parents=True)
    if borrow:
        text = render_declaration(
            name,
            measured,
            files_root=ENGINE_CONFIG,
            settings=Path(settings).name,
            rules=Path(rules).name,
            cells=Path(cells).name,
            note=note,
        )
    else:
        folder = destination / "files"
        folder.mkdir()
        for source in (settings, rules, cells):
            (folder / Path(source).name).write_bytes(Path(source).read_bytes())
        text = render_declaration(
            name,
            measured,
            files_root="files",
            settings=Path(settings).name,
            rules=Path(rules).name,
            cells=Path(cells).name,
            note=note,
        )
    (destination / DECLARATION).write_text(text)

    # The capture is worthless if it does not itself pass the gate, so it is checked here rather
    # than trusted. A generated declaration that disagrees with its own files is a bug in the
    # generator, and this is where it is caught.
    saved = read_declaration(destination)
    saved_files = dict(
        zip(
            ("settings", "rules", "cells"),
            resolve_files(saved, engine_root=engine.root),
            strict=True,
        )
    )
    check_declaration(
        saved,
        engine=engine,
        settings_xml_text=saved_files["settings"].read_text(),
        rules_csv_text=saved_files["rules"].read_text(),
        cells_csv_text=saved_files["cells"].read_text(),
        files=saved_files,
    )
    return destination


def _inside(candidate: Path, folder: Path) -> bool:
    try:
        candidate.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def _variants(files: dict, path: Path) -> dict[str, str]:
    """Read `[files.variants]`: arm name -> cells file. Absent is allowed; malformed is not.

    A name that collides with `settings`, `rules` or `cells` is refused, because the digest table
    is keyed by file key and a collision would silently redirect one file's digest to another's.
    """
    found = files.get("variants")
    if found is None:
        return {}
    if not isinstance(found, dict) or not found:
        raise ModelDeclarationError(
            f"{path} [files.variants] must be a non-empty table of name -> file; leave it out "
            f"entirely for a model with one initial condition"
        )
    variants: dict[str, str] = {}
    for key, value in found.items():
        if key in ("settings", "rules", "cells", "root"):
            raise ModelDeclarationError(
                f"{path} [files.variants] names {key!r}, which is already a [files] key"
            )
        if not isinstance(value, str) or not value.strip():
            raise ModelDeclarationError(
                f"{path} [files.variants] {key} must be a non-empty file name, got {value!r}"
            )
        variants[key] = value.strip()
    return variants


def _digests(expect: dict, path: Path, *, variants: dict[str, str] | None = None) -> dict[str, str]:
    """Read `[expect.digest]`. Absent is allowed; a malformed entry is not.

    The keys are the `[files]` keys — `settings`, `rules`, `cells`, and any declared variant — so
    a model may declare a digest for some files and not others.
    """
    allowed = ("settings", "rules", "cells", *(variants or {}))
    found = expect.get("digest")
    if found is None:
        return {}
    if not isinstance(found, dict):
        raise ModelDeclarationError(f"{path} [expect.digest] must be a table of file -> digest")
    digests: dict[str, str] = {}
    for key, value in found.items():
        if key not in allowed:
            raise ModelDeclarationError(
                f"{path} [expect.digest] names {key!r}, which is not a [files] key"
            )
        if not isinstance(value, str) or not value.startswith(f"{DIGEST}:"):
            raise ModelDeclarationError(
                f"{path} [expect.digest] {key} must be a string '{DIGEST}:<hex>', got {value!r}"
            )
        hexadecimal = value.split(":", 1)[1]
        if len(hexadecimal) != 64 or not all(c in "0123456789abcdef" for c in hexadecimal):
            raise ModelDeclarationError(
                f"{path} [expect.digest] {key} is not 64 lowercase hexadecimal characters"
            )
        digests[key] = value
    return digests


def digest_of(path: Path) -> str:
    """`sha256:<hex>` over the file's **bytes**.

    Bytes, not text: a line ending changed from LF to CRLF changes what the engine parses on some
    platforms, and a digest that normalised it would hide that.
    """
    return f"{DIGEST}:{hashlib.sha256(Path(path).read_bytes()).hexdigest()}"


def _data_rows(csv_text: str) -> int:
    """Rows of a cells file, header and blank lines excluded."""
    lines = [line for line in csv_text.splitlines() if line.strip()]
    if not lines:
        return 0
    header = lines[0].lower()
    start = 1 if ("x" in header.split(",")[0] or not _looks_numeric(lines[0])) else 0
    return len(lines) - start


def _looks_numeric(line: str) -> bool:
    try:
        float(line.split(",")[0])
    except ValueError:
        return False
    return True


def main(argv: list[str] | None = None) -> int:
    """`python -m agentic_labo.backend.model capture|check`.

    `capture` exists because gate D's refusal names it. A refusal that names no action is a refusal
    the operator works around.
    """
    import argparse

    from agentic_labo.config import engine as find_engine

    parser = argparse.ArgumentParser(prog="agentic_labo.backend.model", description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)

    save = sub.add_parser("capture", help="save the model on disk as an owned model")
    save.add_argument("--name", required=True, help="the captured model's name; must not exist yet")
    save.add_argument("--into", default="models", help="where model folders live (default: models)")
    save.add_argument("--from", dest="source", default=None, help="folder holding the three files")
    save.add_argument("--settings", default="PhysiCell_settings.xml")
    save.add_argument("--rules", default="cell_rules.csv")
    save.add_argument("--cells", default="cells.csv")
    save.add_argument(
        "--episodes-per-call",
        type=int,
        required=True,
        help="how many episodes one engine call writes; count them, do not assume 1",
    )
    save.add_argument("--note", default="", help="why this was captured; goes into the declaration")
    save.add_argument(
        "--borrow",
        action="store_true",
        help="declare without copying: records the state, does not preserve it",
    )

    test = sub.add_parser("check", help="run gate D on a declared model")
    test.add_argument("model", help="a models/<name> folder or a model.toml")

    args = parser.parse_args(argv)
    found = find_engine()

    if args.action == "capture":
        source = Path(args.source) if args.source else Path(found.root) / "config"
        where = capture(
            args.name,
            engine=found,
            settings=source / args.settings,
            rules=source / args.rules,
            cells=source / args.cells,
            into=Path(args.into),
            episodes_per_call=args.episodes_per_call,
            note=args.note,
            borrow=args.borrow,
        )
        print(f"captured {args.name} -> {where}")
        print("it passes gate D against the files it was captured from.")
        if args.borrow:
            print("borrowed: the declaration records the checkout; the files can still change.")
        return 0

    declaration = read_declaration(Path(args.model))
    paths = dict(
        zip(
            ("settings", "rules", "cells"),
            resolve_files(declaration, engine_root=found.root),
            strict=True,
        )
    )
    report = check_declaration(
        declaration,
        engine=found,
        settings_xml_text=paths["settings"].read_text(),
        rules_csv_text=paths["rules"].read_text(),
        cells_csv_text=paths["cells"].read_text(),
        files=paths,
        refuse=False,
    )
    print(declaration.describe())
    if report.ok:
        print("gate D: agrees with the disk.")
        return 0
    for disagreement in report.disagreements:
        print(f"gate D refuses: {disagreement}")
    return 1


if __name__ == "__main__":                           # pragma: no cover
    raise SystemExit(main())
