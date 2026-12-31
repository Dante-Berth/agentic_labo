"""Gate D: every refusal is tested before its passing case.

The order is deliberate. A gate that passes is worth nothing until it is known to refuse, and the
failure this gate exists for is precisely a check that was *believed* to be in place.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic_labo.backend.model import (
    ModelDeclaration,
    ModelDeclarationError,
    ModelMismatchError,
    capture,
    check_declaration,
    check_episodes,
    digest_of,
    engine_version,
    measure,
    read_declaration,
    render_declaration,
    resolve_files,
    resolve_variants,
)
from agentic_labo.config import Engine

SETTINGS = """<PhysiCell_settings>
  <microenvironment_setup>
    <variable name="oxygen" ID="0"/>
    <variable name="drug" ID="1"/>
  </microenvironment_setup>
  <cell_definitions>
    <cell_definition name="tumor" ID="0"/>
    <cell_definition name="immune" ID="1"/>
  </cell_definitions>
</PhysiCell_settings>
"""

RULES = "\n".join(
    [
        "tumor,oxygen,decreases,cycle entry,0,1,4,0",
        "tumor,drug,increases,apoptosis,1,1,4,0",
        "immune,drug,decreases,migration speed,0,1,4,0",
    ]
)

CELLS = "x,y,z,type\n0,0,0,tumor\n1,1,0,immune\n"

TOML = """
[model]
name = "toy"
engine = "physicell"
engine_version = "1.14.2"
episodes_per_call = 1

[files]
root = "engine:config"
settings = "PhysiCell_settings.xml"
rules = "cell_rules.csv"
cells = "cells.csv"

[expect]
cell_types = ["tumor", "immune"]
substrates = ["oxygen", "drug"]
rules = 3
cells = 2
"""


def write_declaration(folder: Path, text: str = TOML) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "model.toml"
    path.write_text(text)
    return path


def fake_engine(root: Path, version: str | None = "1.14.2") -> Engine:
    root.mkdir(parents=True, exist_ok=True)
    if version is not None:
        (root / "VERSION.txt").write_text(f"{version}\n")
    return Engine(root=root, branch="main", commit="abc1234", dirty=False)


# --- the declaration itself refuses to be read when it is unusable ----------------------------


def test_a_missing_declaration_is_named_not_guessed(tmp_path):
    with pytest.raises(ModelDeclarationError, match="no declaration at"):
        read_declaration(tmp_path / "absent")


def test_broken_toml_says_so_rather_than_half_loading(tmp_path):
    write_declaration(tmp_path / "m", "[model\nname = 'toy'")
    with pytest.raises(ModelDeclarationError, match="not readable TOML"):
        read_declaration(tmp_path / "m")


@pytest.mark.parametrize("table", ["model", "files", "expect"])
def test_every_required_table_is_required(tmp_path, table):
    text = TOML.replace(f"[{table}]", "[unused]")
    write_declaration(tmp_path / "m", text)
    with pytest.raises(ModelDeclarationError, match=rf"has no \[{table}\] table"):
        read_declaration(tmp_path / "m")


@pytest.mark.parametrize(
    "line",
    [
        'name = "toy"',
        'engine = "physicell"',
        'engine_version = "1.14.2"',
        'settings = "PhysiCell_settings.xml"',
    ],
)
def test_no_string_field_has_a_silent_default(tmp_path, line):
    write_declaration(tmp_path / "m", TOML.replace(line, ""))
    with pytest.raises(ModelDeclarationError, match="non-empty string"):
        read_declaration(tmp_path / "m")


def test_an_empty_string_is_not_a_declaration(tmp_path):
    write_declaration(tmp_path / "m", TOML.replace('name = "toy"', 'name = "   "'))
    with pytest.raises(ModelDeclarationError, match="non-empty string"):
        read_declaration(tmp_path / "m")


def test_the_episode_count_must_be_an_integer(tmp_path):
    text = TOML.replace("episodes_per_call = 1", 'episodes_per_call = "1"')
    write_declaration(tmp_path / "m", text)
    with pytest.raises(ModelDeclarationError, match="non-negative integer"):
        read_declaration(tmp_path / "m")


def test_a_boolean_is_not_an_integer_here(tmp_path):
    """TOML has no truthiness, but Python does: `True == 1` would pass a naive check."""
    write_declaration(tmp_path / "m", TOML.replace("rules = 3", "rules = true"))
    with pytest.raises(ModelDeclarationError, match="non-negative integer"):
        read_declaration(tmp_path / "m")


def test_an_empty_population_list_is_refused(tmp_path):
    write_declaration(tmp_path / "m", TOML.replace('["tumor", "immune"]', "[]"))
    with pytest.raises(ModelDeclarationError, match="non-empty list of strings"):
        read_declaration(tmp_path / "m")


def test_a_list_of_numbers_is_not_a_list_of_names(tmp_path):
    write_declaration(tmp_path / "m", TOML.replace('["tumor", "immune"]', "[0, 1]"))
    with pytest.raises(ModelDeclarationError, match="non-empty list of strings"):
        read_declaration(tmp_path / "m")


# --- what it reads when the declaration is sound ------------------------------------------------


def test_the_declaration_round_trips(tmp_path):
    found = read_declaration(write_declaration(tmp_path / "m"))
    assert found.name == "toy"
    assert found.engine_version == "1.14.2"
    assert found.cell_types == ("tumor", "immune")
    assert found.substrates == ("oxygen", "drug")
    assert found.rule_count == 3
    assert found.cell_rows == 2
    assert found.episodes_per_call == 1


def test_a_folder_may_be_given_instead_of_the_file(tmp_path):
    path = write_declaration(tmp_path / "m")
    assert read_declaration(tmp_path / "m").name == read_declaration(path).name


def test_the_engine_root_marks_the_model_as_borrowed(tmp_path):
    found = read_declaration(write_declaration(tmp_path / "m"))
    assert found.borrowed is True
    assert found.owned is False
    assert "borrowed" in found.describe()


def test_any_other_root_marks_the_model_as_owned(tmp_path):
    text = TOML.replace('root = "engine:config"', 'root = "files"')
    found = read_declaration(write_declaration(tmp_path / "m", text))
    assert found.owned is True
    assert "owned here" in found.describe()


def test_the_optional_cell_count_may_be_absent(tmp_path):
    found = read_declaration(write_declaration(tmp_path / "m", TOML.replace("cells = 2", "")))
    assert found.cell_rows is None


# --- where the files are ------------------------------------------------------------------------


def test_a_borrowed_model_resolves_into_the_engine_checkout(tmp_path):
    found = read_declaration(write_declaration(tmp_path / "m"))
    settings, rules, cells = resolve_files(found, engine_root=Path("/engine"))
    assert settings == Path("/engine/config/PhysiCell_settings.xml")
    assert rules == Path("/engine/config/cell_rules.csv")
    assert cells == Path("/engine/config/cells.csv")


def test_an_owned_model_resolves_into_its_own_folder(tmp_path):
    text = TOML.replace('root = "engine:config"', 'root = "files"')
    found = read_declaration(write_declaration(tmp_path / "m", text))
    settings, _, _ = resolve_files(found, engine_root=Path("/engine"))
    assert settings == tmp_path / "m" / "files" / "PhysiCell_settings.xml"


# --- the engine version is read, never assumed ---------------------------------------------------


def test_a_checkout_without_a_version_file_reports_none(tmp_path):
    assert engine_version(tmp_path) is None


def test_the_version_is_the_first_line_stripped(tmp_path):
    (tmp_path / "VERSION.txt").write_text("1.14.2\nand a changelog line\n")
    assert engine_version(tmp_path) == "1.14.2"


# --- the gate refuses -----------------------------------------------------------------------------


def declaration(tmp_path, text: str = TOML) -> ModelDeclaration:
    return read_declaration(write_declaration(tmp_path / "m", text))


def test_an_unreadable_version_is_a_refusal_not_a_pass(tmp_path):
    engine = fake_engine(tmp_path / "e", version=None)
    with pytest.raises(ModelMismatchError, match="states no version"):
        check_declaration(
            declaration(tmp_path), engine=engine, settings_xml_text=SETTINGS, rules_csv_text=RULES
        )


def test_a_different_engine_version_is_refused(tmp_path):
    engine = fake_engine(tmp_path / "e", version="1.13.1")
    with pytest.raises(ModelMismatchError, match="engine is 1.13.1"):
        check_declaration(
            declaration(tmp_path), engine=engine, settings_xml_text=SETTINGS, rules_csv_text=RULES
        )


def test_an_engine_this_repository_cannot_drive_is_refused(tmp_path):
    text = TOML.replace('engine = "physicell"', 'engine = "cellsim"')
    with pytest.raises(ModelMismatchError, match="cannot drive"):
        check_declaration(
            declaration(tmp_path, text),
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=RULES,
        )


def test_a_missing_cell_type_is_refused(tmp_path):
    text = TOML.replace('["tumor", "immune"]', '["tumor", "immune", "stroma"]')
    with pytest.raises(ModelMismatchError, match="cell types are"):
        check_declaration(
            declaration(tmp_path, text),
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=RULES,
        )


def test_reordered_cell_types_are_refused_because_order_is_the_index(tmp_path):
    """A reordered XML renumbers every type. Code written against the old order breaks silently."""
    text = TOML.replace('["tumor", "immune"]', '["immune", "tumor"]')
    with pytest.raises(ModelMismatchError, match="cell types are"):
        check_declaration(
            declaration(tmp_path, text),
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=RULES,
        )


def test_a_missing_substrate_is_refused(tmp_path):
    text = TOML.replace('["oxygen", "drug"]', '["oxygen"]')
    with pytest.raises(ModelMismatchError, match="substrates are"):
        check_declaration(
            declaration(tmp_path, text),
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=RULES,
        )


def test_a_truncated_rules_file_is_refused_where_gate_a_would_pass_it(tmp_path):
    """The failure this field exists for.

    Gate A compares the rules the engine added against the rules the CSV declares. Both come from
    the same file, so dropping a line from the CSV leaves gate A satisfied: it declares two, the
    engine adds two. Only a count held outside the file notices.
    """
    truncated = "\n".join(RULES.splitlines()[:2])
    with pytest.raises(ModelMismatchError, match="declares 2 rules"):
        check_declaration(
            declaration(tmp_path),
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=truncated,
        )


def test_the_rule_refusal_explains_why_gate_a_was_not_enough(tmp_path):
    truncated = "\n".join(RULES.splitlines()[:2])
    report = check_declaration(
        declaration(tmp_path),
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=SETTINGS,
        rules_csv_text=truncated,
        refuse=False,
    )
    assert "passes gate A" in report.disagreements[0]


def test_a_changed_cell_count_is_refused_when_declared(tmp_path):
    with pytest.raises(ModelMismatchError, match="holds 1 rows"):
        check_declaration(
            declaration(tmp_path),
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=RULES,
            cells_csv_text="x,y,z,type\n0,0,0,tumor\n",
        )


def test_the_cell_count_is_not_compared_when_not_declared(tmp_path):
    report = check_declaration(
        declaration(tmp_path, TOML.replace("cells = 2", "")),
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=SETTINGS,
        rules_csv_text=RULES,
        cells_csv_text="x,y,z,type\n0,0,0,tumor\n",
    )
    assert report.ok
    assert report.found_cell_rows is None


def test_a_headerless_cells_file_loses_no_row(tmp_path):
    report = check_declaration(
        declaration(tmp_path),
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=SETTINGS,
        rules_csv_text=RULES,
        cells_csv_text="0,0,0,tumor\n1,1,0,immune\n",
        refuse=False,
    )
    assert report.found_cell_rows == 2


def test_every_disagreement_is_reported_not_only_the_first(tmp_path):
    text = TOML.replace('["oxygen", "drug"]', '["oxygen"]').replace("rules = 3", "rules = 9")
    report = check_declaration(
        declaration(tmp_path, text),
        engine=fake_engine(tmp_path / "e", version="1.13.1"),
        settings_xml_text=SETTINGS,
        rules_csv_text=RULES,
        refuse=False,
    )
    assert len(report.disagreements) == 3
    assert report.ok is False


# --- and only then, the gate passes -------------------------------------------------------------


def test_the_gate_passes_when_everything_agrees(tmp_path):
    report = check_declaration(
        declaration(tmp_path),
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=SETTINGS,
        rules_csv_text=RULES,
        cells_csv_text=CELLS,
    )
    assert report.ok
    assert report.disagreements == ()
    assert report.found_engine_version == "1.14.2"
    assert report.found_rule_count == 3
    assert report.found_cell_rows == 2


# --- the digest: the complete check, next to the readable one -----------------------------------


def data_files(tmp_path) -> dict[str, Path]:
    folder = tmp_path / "data"
    folder.mkdir(exist_ok=True)
    (folder / "PhysiCell_settings.xml").write_text(SETTINGS)
    (folder / "cell_rules.csv").write_text(RULES)
    (folder / "cells.csv").write_text(CELLS)
    return {
        "settings": folder / "PhysiCell_settings.xml",
        "rules": folder / "cell_rules.csv",
        "cells": folder / "cells.csv",
    }


def with_digests(tmp_path, files: dict[str, Path], **override: str) -> ModelDeclaration:
    lines = ["", "[expect.digest]"]
    for key, path in files.items():
        lines.append(f'{key} = "{override.get(key, digest_of(path))}"')
    return declaration(tmp_path, TOML + "\n".join(lines) + "\n")


def test_the_digest_is_over_bytes_not_normalised_text(tmp_path):
    lf = tmp_path / "lf.csv"
    crlf = tmp_path / "crlf.csv"
    lf.write_bytes(b"a,b\n1,2\n")
    crlf.write_bytes(b"a,b\r\n1,2\r\n")
    assert digest_of(lf) != digest_of(crlf)


def test_a_digest_that_is_not_prefixed_is_refused(tmp_path):
    text = TOML + '\n[expect.digest]\nrules = "' + "0" * 64 + '"\n'
    with pytest.raises(ModelDeclarationError, match="must be a string 'sha256:<hex>'"):
        declaration(tmp_path, text)


def test_a_digest_of_the_wrong_length_is_refused(tmp_path):
    text = TOML + '\n[expect.digest]\nrules = "sha256:abc123"\n'
    with pytest.raises(ModelDeclarationError, match="64 lowercase hexadecimal"):
        declaration(tmp_path, text)


def test_an_uppercase_digest_is_refused_so_one_spelling_exists(tmp_path):
    text = TOML + '\n[expect.digest]\nrules = "sha256:' + "A" * 64 + '"\n'
    with pytest.raises(ModelDeclarationError, match="64 lowercase hexadecimal"):
        declaration(tmp_path, text)


def test_a_digest_for_an_unknown_file_key_is_refused(tmp_path):
    text = TOML + '\n[expect.digest]\nmain = "sha256:' + "0" * 64 + '"\n'
    with pytest.raises(ModelDeclarationError, match="not a \\[files\\] key"):
        declaration(tmp_path, text)


def test_a_declared_digest_with_no_paths_to_compare_is_itself_a_disagreement(tmp_path):
    """A declared digest nobody compares reads like a check and is not one."""
    found = with_digests(tmp_path, data_files(tmp_path))
    with pytest.raises(ModelMismatchError, match="is not a check"):
        check_declaration(
            found,
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=RULES,
        )


def test_a_changed_byte_is_refused_where_every_named_field_still_agrees(tmp_path):
    """The reason the digest earns its place.

    A diffusion coefficient edited inside the XML leaves the cell types, the substrate names, the
    rule count and the cell count all identical. Only the digest sees it.
    """
    files = data_files(tmp_path)
    found = with_digests(tmp_path, files)
    files["settings"].write_text(SETTINGS.replace('name="drug" ID="1"', 'name="drug"  ID="1"'))
    report = check_declaration(
        found,
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=files["settings"].read_text(),
        rules_csv_text=RULES,
        cells_csv_text=CELLS,
        files=files,
        refuse=False,
    )
    assert len(report.disagreements) == 1
    assert "hashes to" in report.disagreements[0]
    assert "do not cover" in report.disagreements[0]


def test_a_missing_file_under_a_declared_digest_is_named(tmp_path):
    files = data_files(tmp_path)
    found = with_digests(tmp_path, files)
    files["cells"].unlink()
    with pytest.raises(ModelMismatchError, match="does not exist"):
        check_declaration(
            found,
            engine=fake_engine(tmp_path / "e"),
            settings_xml_text=SETTINGS,
            rules_csv_text=RULES,
            files=files,
        )


def test_a_file_without_a_declared_digest_is_not_compared(tmp_path):
    """Optional per file, so a runtime-mutated settings XML may be left out."""
    files = data_files(tmp_path)
    partial = {key: files[key] for key in ("rules", "cells")}
    found = with_digests(tmp_path, partial)
    files["settings"].write_text(SETTINGS + "<!-- rewritten at every run -->\n")
    report = check_declaration(
        found,
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=files["settings"].read_text(),
        rules_csv_text=RULES,
        cells_csv_text=CELLS,
        files=files,
    )
    assert report.ok
    assert set(report.found_digests) == {"rules", "cells"}


def test_matching_digests_pass_and_are_reported(tmp_path):
    files = data_files(tmp_path)
    report = check_declaration(
        with_digests(tmp_path, files),
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=SETTINGS,
        rules_csv_text=RULES,
        cells_csv_text=CELLS,
        files=files,
    )
    assert report.ok
    assert report.found_digests == {key: digest_of(path) for key, path in files.items()}


def test_no_digest_declared_needs_no_paths(tmp_path):
    report = check_declaration(
        declaration(tmp_path),
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=SETTINGS,
        rules_csv_text=RULES,
    )
    assert report.ok
    assert report.found_digests == {}


# --- capture: where a refused model goes ---------------------------------------------------------


def test_a_capture_never_writes_into_the_engine_checkout(tmp_path):
    """Every gate reads the checkout and never writes it. The rescue path keeps that rule."""
    files = data_files(tmp_path)
    engine = fake_engine(tmp_path / "e")
    with pytest.raises(ModelDeclarationError, match="never writes it"):
        capture(
            "rescued",
            engine=engine,
            settings=files["settings"],
            rules=files["rules"],
            cells=files["cells"],
            into=engine.root / "config" / "models",
            episodes_per_call=1,
        )


def test_a_capture_never_overwrites_an_earlier_one(tmp_path):
    """The point is to keep the earlier state, so a second capture takes a second name."""
    files = data_files(tmp_path)
    engine = fake_engine(tmp_path / "e")
    (tmp_path / "out" / "rescued").mkdir(parents=True)
    with pytest.raises(ModelDeclarationError, match="already exists"):
        capture(
            "rescued",
            engine=engine,
            settings=files["settings"],
            rules=files["rules"],
            cells=files["cells"],
            into=tmp_path / "out",
            episodes_per_call=1,
        )


def test_a_capture_from_a_versionless_checkout_is_refused_not_guessed(tmp_path):
    files = data_files(tmp_path)
    with pytest.raises(ModelDeclarationError, match="states no version"):
        capture(
            "rescued",
            engine=fake_engine(tmp_path / "e", version=None),
            settings=files["settings"],
            rules=files["rules"],
            cells=files["cells"],
            into=tmp_path / "out",
            episodes_per_call=1,
        )


def test_borrowing_is_refused_when_the_files_are_not_in_the_checkout(tmp_path):
    """A borrowed declaration names <engine>/config. It must not name files that are elsewhere."""
    files = data_files(tmp_path)
    with pytest.raises(ModelDeclarationError, match="Capture it owned instead"):
        capture(
            "rescued",
            engine=fake_engine(tmp_path / "e"),
            settings=files["settings"],
            rules=files["rules"],
            cells=files["cells"],
            into=tmp_path / "out",
            episodes_per_call=1,
            borrow=True,
        )


def test_a_capture_is_a_model_that_passes_gate_d(tmp_path):
    """A generated declaration that disagrees with its own files is a bug in the generator."""
    files = data_files(tmp_path)
    engine = fake_engine(tmp_path / "e")
    where = capture(
        "rescued",
        engine=engine,
        settings=files["settings"],
        rules=files["rules"],
        cells=files["cells"],
        into=tmp_path / "out",
        episodes_per_call=4,
        note="captured because the settings digest went red",
    )
    saved = read_declaration(where)
    assert saved.owned is True
    assert saved.episodes_per_call == 4
    assert saved.cell_types == ("tumor", "immune")
    assert saved.rule_count == 3
    assert saved.cell_rows == 2
    assert set(saved.digests) == {"settings", "rules", "cells"}
    settings, rules, cells = resolve_files(saved, engine_root=engine.root)
    report = check_declaration(
        saved,
        engine=engine,
        settings_xml_text=settings.read_text(),
        rules_csv_text=rules.read_text(),
        cells_csv_text=cells.read_text(),
        files={"settings": settings, "rules": rules, "cells": cells},
    )
    assert report.ok
    assert "captured because the settings digest went red" in (where / "model.toml").read_text()


def test_a_capture_copies_the_bytes_so_the_checkout_may_move_on(tmp_path):
    """The whole purpose: the refused state survives the next edit to the checkout."""
    files = data_files(tmp_path)
    engine = fake_engine(tmp_path / "e")
    before = digest_of(files["settings"])
    where = capture(
        "rescued",
        engine=engine,
        settings=files["settings"],
        rules=files["rules"],
        cells=files["cells"],
        into=tmp_path / "out",
        episodes_per_call=1,
    )
    files["settings"].write_text(SETTINGS + "<!-- edited after the capture -->\n")
    saved_settings, _, _ = resolve_files(read_declaration(where), engine_root=engine.root)
    assert digest_of(saved_settings) == before
    assert digest_of(files["settings"]) != before


def test_the_refusal_names_the_command_that_saves_the_state(tmp_path):
    """A refusal that names no action is a refusal the operator works around."""
    files = data_files(tmp_path)
    found = with_digests(tmp_path, files)
    files["settings"].write_text(SETTINGS + "<!-- moved -->\n")
    report = check_declaration(
        found,
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=files["settings"].read_text(),
        rules_csv_text=RULES,
        cells_csv_text=CELLS,
        files=files,
        refuse=False,
    )
    assert "backend.model capture" in report.disagreements[0]
    assert "destroys the only copy" in report.disagreements[0]


def test_a_generated_declaration_is_read_back_identically(tmp_path):
    """Generated, never typed: the one error this gate has caught was a hand-typed count."""
    files = data_files(tmp_path)
    engine = fake_engine(tmp_path / "e")
    measured = measure(
        engine=engine,
        settings=files["settings"],
        rules=files["rules"],
        cells=files["cells"],
        episodes_per_call=2,
    )
    text = render_declaration(
        "generated",
        measured,
        files_root="files",
        settings="PhysiCell_settings.xml",
        rules="cell_rules.csv",
        cells="cells.csv",
    )
    (tmp_path / "g").mkdir()
    (tmp_path / "g" / "model.toml").write_text(text)
    saved = read_declaration(tmp_path / "g")
    assert saved.cell_types == measured["cell_types"]
    assert saved.substrates == measured["substrates"]
    assert saved.rule_count == measured["rules"]
    assert saved.cell_rows == measured["cells"]
    assert saved.digests == measured["digests"]
    assert saved.episodes_per_call == 2


# --- the episode count, which is a price --------------------------------------------------------


def test_no_output_at_all_is_refused(tmp_path):
    with pytest.raises(ModelMismatchError, match="wrote no output at all"):
        check_episodes(tmp_path, declaration(tmp_path))


def test_more_episodes_than_declared_names_the_factor(tmp_path):
    run = tmp_path / "run" / "output"
    for index in range(4):
        (run / f"episode{index:08d}").mkdir(parents=True)
    with pytest.raises(ModelMismatchError, match="delivers 4 times the episodes"):
        check_episodes(tmp_path / "run", declaration(tmp_path))


def test_a_flat_output_counts_as_one_episode(tmp_path):
    (tmp_path / "run" / "output").mkdir(parents=True)
    assert check_episodes(tmp_path / "run", declaration(tmp_path)) == 1


def test_the_declared_episode_count_passes(tmp_path):
    run = tmp_path / "run" / "output"
    for index in range(4):
        (run / f"episode{index:08d}").mkdir(parents=True)
    text = TOML.replace("episodes_per_call = 1", "episodes_per_call = 4")
    assert check_episodes(tmp_path / "run", declaration(tmp_path, text)) == 4


def test_directories_that_are_not_episodes_are_not_counted(tmp_path):
    run = tmp_path / "run" / "output"
    (run / "episode00000000").mkdir(parents=True)
    (run / "svg").mkdir()
    (run / "notes.txt").write_text("not a directory")
    assert check_episodes(tmp_path / "run", declaration(tmp_path)) == 1


# --- a model may hold several initial conditions, and gate D must see all of them ---------------

VARIANTS = """
[files.variants]
cold = "cells_cold.csv"
hot = "cells_hot.csv"
"""


def with_variants(tmp_path, text: str = VARIANTS) -> ModelDeclaration:
    """The toy declaration, owned, carrying two arm files beside the three ordinary ones."""
    owned = TOML.replace('root = "engine:config"', 'root = "files"')
    head, expect = owned.split("[expect]", 1)
    return declaration(tmp_path, head + text.strip() + "\n\n[expect]" + expect)


def test_a_model_with_one_initial_condition_declares_no_variants(tmp_path):
    assert declaration(tmp_path).variants == {}


def test_the_variants_are_read_as_names_to_files(tmp_path):
    assert with_variants(tmp_path).variants == {"cold": "cells_cold.csv", "hot": "cells_hot.csv"}


def test_an_empty_variants_table_is_refused_rather_than_read_as_none(tmp_path):
    """"No variants" and "a variants table I forgot to fill" must not look the same."""
    with pytest.raises(ModelDeclarationError, match="non-empty table"):
        with_variants(tmp_path, "[files.variants]\n")


@pytest.mark.parametrize("name", ["settings", "rules", "cells", "root"])
def test_a_variant_may_not_take_the_name_of_an_ordinary_file_key(tmp_path, name):
    """The digest table is keyed by file key: a collision would redirect one digest to another."""
    with pytest.raises(ModelDeclarationError, match="already a \\[files\\] key"):
        with_variants(tmp_path, f'[files.variants]\n{name} = "cells_other.csv"\n')


def test_a_variant_whose_value_is_not_a_file_name_is_refused(tmp_path):
    with pytest.raises(ModelDeclarationError, match="non-empty file name"):
        with_variants(tmp_path, '[files.variants]\ncold = ""\n')


def test_a_variant_resolves_beside_the_model_s_own_files(tmp_path):
    found = with_variants(tmp_path)
    resolved = resolve_variants(found, engine_root=tmp_path / "engine")
    assert resolved == {
        "cold": tmp_path / "m" / "files" / "cells_cold.csv",
        "hot": tmp_path / "m" / "files" / "cells_hot.csv",
    }


def test_a_model_without_variants_resolves_to_nothing_rather_than_guessing(tmp_path):
    assert resolve_variants(declaration(tmp_path), engine_root=tmp_path / "engine") == {}


def test_a_variant_may_carry_a_digest_now_that_it_is_a_files_key(tmp_path):
    owned = TOML.replace('root = "engine:config"', 'root = "files"')
    head, expect = owned.split("[expect]", 1)
    found = declaration(tmp_path, head + VARIANTS.strip() + "\n\n[expect]" + expect
                        + '\n[expect.digest]\ncold = "sha256:' + "a" * 64 + '"\n')
    assert found.digests == {"cold": "sha256:" + "a" * 64}


def test_a_digest_for_an_undeclared_variant_is_still_refused(tmp_path):
    """Widening the allowed keys must not widen them to anything at all."""
    owned = TOML.replace('root = "engine:config"', 'root = "files"')
    head, expect = owned.split("[expect]", 1)
    with pytest.raises(ModelDeclarationError, match="not a \\[files\\] key"):
        declaration(
            tmp_path,
            head + VARIANTS.strip() + "\n\n[expect]" + expect
            + '\n[expect.digest]\nlukewarm = "sha256:' + "a" * 64 + '"\n',
        )


def test_a_changed_arm_file_is_refused_although_the_engine_reads_only_cells(tmp_path):
    """The failure this field exists for: an arm redesigned between the day it was declared and
    the day it was driven, invisible to every other comparison because the engine never opens it.
    """
    files = data_files(tmp_path)
    arm = files["cells"].parent / "cells_cold.csv"
    arm.write_text(CELLS)
    found = with_variants(tmp_path)
    lines = ["", "[expect.digest]", f'cold = "{digest_of(arm)}"']
    owned = TOML.replace('root = "engine:config"', 'root = "files"')
    head, expect = owned.split("[expect]", 1)
    found = declaration(
        tmp_path,
        head + '[files.variants]\ncold = "cells_cold.csv"\n\n[expect]' + expect
        + "\n".join(lines) + "\n",
    )
    arm.write_text(CELLS + "2,2,0,tumor\n")
    report = check_declaration(
        found,
        engine=fake_engine(tmp_path / "e"),
        settings_xml_text=SETTINGS,
        rules_csv_text=RULES,
        cells_csv_text=CELLS,
        files={"cold": arm},
        refuse=False,
    )
    assert any("cold" in line for line in report.disagreements)


def test_a_generated_declaration_carries_the_variants_it_measured(tmp_path):
    files = data_files(tmp_path)
    arm = files["cells"].parent / "cells_cold.csv"
    arm.write_text(CELLS)
    measured = measure(
        engine=fake_engine(tmp_path / "e"),
        settings=files["settings"],
        rules=files["rules"],
        cells=files["cells"],
        episodes_per_call=1,
        variants={"cold": arm},
    )
    text = render_declaration(
        "toy",
        measured,
        files_root="files",
        settings="PhysiCell_settings.xml",
        rules="cell_rules.csv",
        cells="cells.csv",
    )
    (tmp_path / "files").mkdir(exist_ok=True)
    assert '[files.variants]' in text
    assert read_declaration(write_declaration(tmp_path / "m", text)).variants == {
        "cold": "cells_cold.csv"
    }
    assert read_declaration(tmp_path / "m").digests["cold"] == digest_of(arm)
