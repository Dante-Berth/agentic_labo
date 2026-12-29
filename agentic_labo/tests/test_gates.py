"""Gate A, shown failing before it is shown passing.

A gate that has only ever been seen to pass has not been tested — it may be a function that
returns `True`. So every one of the engine's seven ways of not loading a rule gets a test that
asserts a refusal, and the passing case comes last.

The CSV below is a verbatim copy of `PhysiCell/config/cell_rules.csv` at 1.14.2: six data rows,
no header. The logs are built from the `std::cout` calls in `core/PhysiCell_rules.cpp`, quoted in
`backend/gates.py` with their line numbers.
"""

from __future__ import annotations

import pytest

from agentic_labo.backend.gates import (
    RulesNotLoadedError,
    check_rules_loaded,
    malformed_rows,
    read_rules_log,
    rules_added,
    rules_commented,
    rules_declared,
)

RULES_CSV = """\
macrophage,tumor_molecule,increases,pro_tumoral_factor secretion,10,0.5,1,0
macrophage,drug_1,decreases,pro_tumoral_factor secretion,0.,0.5,4,0
macrophage,drug_1,increases,anti_tumoral_factor secretion,10,0.5,4,0
macrophage,tumor_molecule,decreases,anti_tumoral_factor secretion,0,0.5,1,0
macrophage,tumor_molecule,decreases,migration speed,0.0001,0.5,4,0
tumor,cytokine,increases,apoptosis,1,0.5,4,0
"""

RULES_PATH = "./config/cell_rules.csv"


def engine_log(added: int, *, opened: bool = True, extra: str = "") -> str:
    """A log with `added` accepted rows, shaped like the engine's (lines 1752-1753, 1803)."""
    lines = []
    if opened:
        lines.append(f"Processing rules in file {RULES_PATH} ... ")
    for n in range(added):
        lines.append(f"Adding rule for macrophage cells:\n\trule {n} in English")
    if extra:
        lines.append(extra)
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------
# Counting the two sides
# --------------------------------------------------------------------------------------------


def test_the_real_csv_declares_six_rules_and_has_no_header():
    assert rules_declared(RULES_CSV) == 6


def test_a_header_row_is_counted_as_a_rule_so_the_counts_disagree():
    """Deliberate: the engine refuses a header as a misformed row, so declared != added says so."""
    with_header = "cell_type,signal,direction,behavior,max,half_max,hill,dead\n" + RULES_CSV
    assert rules_declared(with_header) == 7
    assert malformed_rows(with_header) == ()  # eight fields, none empty: the engine will try it


def test_a_commented_row_counts_in_neither_total():
    text = RULES_CSV + "//tumor,drug_1,increases,apoptosis,1,0.5,4,0\n"
    assert rules_declared(text) == 6
    assert rules_commented(text) == 1


def test_an_indented_comment_is_a_malformed_row_not_a_comment():
    """The engine tests `tokenized_string[0][0] == '/'` on the unstripped field (line 1788)."""
    text = RULES_CSV + "  //tumor,drug_1,increases,apoptosis,1,0.5,4,0\n"
    assert rules_commented(text) == 0
    assert rules_declared(text) == 7
    assert malformed_rows(text) == ()  # still eight fields; it dies later, in add_rule


def test_a_tab_separated_row_is_not_malformed():
    """`split_csv` falls back to tab when the comma split is not eight fields (line 1780)."""
    tabbed = "tumor\tcytokine\tincreases\tapoptosis\t1\t0.5\t4\t0\n"
    assert malformed_rows(tabbed) == ()
    assert rules_declared(tabbed) == 1


def test_a_short_row_is_reported_with_its_line_number():
    text = RULES_CSV + "tumor,cytokine,increases,apoptosis\n"
    assert malformed_rows(text) == (7,)


def test_an_empty_field_is_reported_but_a_single_space_is_not():
    """`input[n].empty()` is false for a space, so the engine accepts that row (lines 1713-1717)."""
    empty_field = "tumor,,increases,apoptosis,1,0.5,4,0\n"
    spaced_field = "tumor, ,increases,apoptosis,1,0.5,4,0\n"
    assert malformed_rows(empty_field) == (1,)
    assert malformed_rows(spaced_field) == ()


def test_a_whitespace_only_line_is_a_declared_row():
    """The engine's filter is `line.size() > 0` (line 1809), not a strip."""
    text = RULES_CSV + " \n"
    assert rules_declared(text) == 7
    assert malformed_rows(text) == (7,)


def test_rules_added_counts_the_engines_own_statement():
    assert rules_added(engine_log(6)) == 6
    assert rules_added(engine_log(0)) == 0


# --------------------------------------------------------------------------------------------
# The seven refusals
# --------------------------------------------------------------------------------------------


def test_refuses_the_wrong_working_directory_which_is_the_L2_failure():
    """The run completes, prints one warning and treats nothing. This is the failure L2 names."""
    log = engine_log(0, opened=False, extra=f"Warning: Rules file {RULES_PATH} failed to open.")
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(log, RULES_CSV)
    assert "working directory" in str(raised.value)
    assert "0" in str(raised.value)


def test_refuses_a_ruleset_disabled_in_the_xml_which_leaves_no_marker_at_all():
    """`enabled="false"` prints nothing, so the absence of the opening line is the only evidence."""
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(engine_log(0, opened=False), RULES_CSV)
    assert "never reported opening a rules file" in str(raised.value)


def test_refuses_an_xml_with_no_cell_rules_block():
    log = engine_log(0, opened=False, extra="Cannot parse cell rules, so disabling.")
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(log, RULES_CSV)
    assert "untreated whatever its numbers look like" in str(raised.value)


def test_refuses_a_ruleset_skipped_for_an_unknown_format():
    log = engine_log(0, opened=False, extra='Warning: Ruleset had unknown format (txt). Skipping!')
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(log, RULES_CSV)
    assert "unknown format" in str(raised.value)


def test_refuses_a_skipped_row_and_names_it():
    text = RULES_CSV + "tumor,cytokine,increases\n"
    skipped = "Warning: Misformed rule (likely from an empty rules file). Skipping."
    log = engine_log(6, extra=skipped)
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(log, text)
    assert "declares 7 rules and the engine added 6" in str(raised.value)
    assert "[7]" in str(raised.value)


def test_refuses_a_nonzero_exit_even_when_the_counts_match():
    """The nastiest case: `exit(-1)` happens *after* the "Adding rule for" line is printed."""
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(engine_log(6), RULES_CSV, exit_code=255)
    assert "exited 255" in str(raised.value)
    assert "proves nothing" in str(raised.value)


def test_refuses_a_count_mismatch_with_no_marker_to_explain_it():
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(engine_log(5), RULES_CSV)
    assert "declares 6 rules and the engine added 5" in str(raised.value)


def test_refuses_zero_declared_rules_when_the_run_expects_rules():
    """An emptied CSV is the configuration mistake this gate was written for."""
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(engine_log(0), "")
    assert "a gate that passes on zero is a decoration" in str(raised.value)


def test_refuses_a_control_that_received_the_treatment():
    with pytest.raises(RulesNotLoadedError) as raised:
        check_rules_loaded(engine_log(6), RULES_CSV, expect_rules=False)
    assert "the control received the treatment" in str(raised.value)


# --------------------------------------------------------------------------------------------
# What must not trip it
# --------------------------------------------------------------------------------------------


def test_the_rules_export_warning_is_not_the_rules_file_warning():
    """Lines 2103/2167/2223 print "Rules *export* file ... failed to open." on a write failure."""
    log = engine_log(6, extra="Warning: Rules export file ./out/rules.csv failed to open.")
    assert check_rules_loaded(log, RULES_CSV).ok


def test_an_untreated_arm_passes_with_no_rules_on_either_side():
    report = check_rules_loaded(engine_log(0, opened=False), "", expect_rules=False)
    assert report.ok
    assert report.describe() == "gate A ok: 0/0 rules loaded"


# --------------------------------------------------------------------------------------------
# And only then, passing
# --------------------------------------------------------------------------------------------


def test_accepts_the_run_whose_counts_agree():
    report = check_rules_loaded(engine_log(6), RULES_CSV)
    assert report.ok
    assert (report.declared, report.added, report.commented) == (6, 6, 0)
    assert report.describe() == "gate A ok: 6/6 rules loaded"


def test_read_rules_log_reports_without_raising():
    """The report is separate from the verdict so a caller can log a void run before it raises."""
    log = engine_log(0, opened=False, extra=f"Warning: Rules file {RULES_PATH} failed to open.")
    report = read_rules_log(log, RULES_CSV)
    assert not report.ok
    assert report.declared == 6
    assert report.added == 0
    assert report.describe() == "gate A VOID: 0/6 rules loaded"
