"""Invariants of the paired reading. Names state the invariant, not the function."""

import math

import numpy as np
import pytest

from agentic_labo.domain import (
    PairedResult,
    UnpairedKeysError,
    align_on_keys,
    paired_difference,
    spread,
)


class TestSpreadNeverClaimsUnmeasuredPrecision:
    def test_a_single_reading_has_an_undefined_spread_not_a_zero_one(self):
        s = spread([3.0])
        assert s.n == 1
        assert math.isnan(s.sd), "sd of one sample is undefined; zero would claim a precision"

    def test_identical_readings_have_a_zero_spread(self):
        assert spread([2.0, 2.0, 2.0]).sd == 0.0

    def test_the_spread_is_the_sample_standard_deviation_not_the_population_one(self):
        s = spread([1.0, 2.0, 3.0])
        assert s.sd == pytest.approx(1.0)  # ddof=1; ddof=0 would give 0.8165

    def test_fewer_than_five_seeds_is_flagged_as_underpowered(self):
        assert spread([1.0, 2.0, 3.0, 4.0]).underpowered
        assert not spread([1.0, 2.0, 3.0, 4.0, 5.0]).underpowered

    def test_an_empty_reading_is_an_error_not_a_zero(self):
        with pytest.raises(ValueError, match="not zero"):
            spread([])

    def test_a_non_finite_reading_is_refused_and_counted(self):
        with pytest.raises(ValueError, match="2 of 4"):
            spread([1.0, np.nan, 3.0, np.inf])


class TestPairingRefusesToHideACrashedRun:
    def test_keys_present_in_only_one_condition_are_an_error(self):
        with pytest.raises(UnpairedKeysError, match="shrinks n invisibly"):
            paired_difference({("L0", 1): 1.0, ("L0", 2): 2.0}, {("L0", 1): 0.5})

    def test_intersecting_has_to_be_asked_for_explicitly(self):
        r = paired_difference(
            {("L0", 1): 1.0, ("L0", 2): 2.0}, {("L0", 1): 0.5}, drop_unpaired=True
        )
        assert r.n == 1, "the caller asked to intersect, so n drops and is reported"

    def test_conditions_sharing_no_key_cannot_be_paired_even_when_dropping(self):
        with pytest.raises(UnpairedKeysError, match="share no key"):
            align_on_keys({("L0", 1): 1.0}, {("L4", 9): 1.0}, drop_unpaired=True)

    def test_sequences_of_different_length_are_an_error(self):
        with pytest.raises(UnpairedKeysError, match="different length"):
            paired_difference([1.0, 2.0, 3.0], [1.0, 2.0])

    def test_mapping_and_sequence_cannot_be_mixed(self):
        with pytest.raises(TypeError, match="not one of each"):
            paired_difference({("L0", 1): 1.0}, [1.0])

    def test_alignment_order_does_not_depend_on_insertion_order(self):
        a = {("L4", 2): 4.0, ("L0", 1): 1.0}
        b = {("L0", 1): 0.0, ("L4", 2): 0.0}
        va, vb, keys = align_on_keys(a, b)
        va2, vb2, keys2 = align_on_keys(dict(reversed(list(a.items()))), b)
        assert keys == keys2
        assert np.array_equal(va, va2) and np.array_equal(vb, vb2)

    def test_pairing_is_by_key_not_by_position(self):
        # Same values, opposite insertion order: a positional pairing would give +2 and -2.
        r = paired_difference({("L0", 1): 3.0, ("L4", 1): 1.0}, {("L4", 1): 1.0, ("L0", 1): 3.0})
        assert r.mean == 0.0


class TestPairedDifferenceReadsAsTheScriptsDid:
    def test_a_single_pair_has_no_standard_error_and_no_t(self):
        r = paired_difference([1.0], [0.0])
        assert r == PairedResult(n=1, mean=1.0, se=math.nan, t=math.nan) or (
            r.n == 1 and r.mean == 1.0 and math.isnan(r.se) and math.isnan(r.t)
        )

    def test_a_constant_difference_has_no_t_because_its_standard_error_is_zero(self):
        r = paired_difference([2.0, 3.0, 4.0], [1.0, 2.0, 3.0])
        assert r.mean == pytest.approx(1.0)
        assert r.se == 0.0
        assert math.isnan(r.t), "a zero standard error makes t meaningless, not infinite"

    def test_the_sign_is_treatment_minus_reference(self):
        assert paired_difference([1.0, 1.0], [0.0, 0.0]).mean > 0
        assert paired_difference([0.0, 0.0], [1.0, 1.0]).mean < 0

    def test_t_matches_the_hand_computed_ratio_of_the_phd_scripts(self):
        d = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        r = paired_difference(d, np.zeros_like(d))
        expected_se = d.std(ddof=1) / np.sqrt(d.size)
        assert r.se == pytest.approx(expected_se)
        assert r.t == pytest.approx(d.mean() / expected_se)

    def test_a_non_finite_difference_is_refused(self):
        with pytest.raises(ValueError, match="differences are not finite"):
            paired_difference([1.0, np.nan], [0.0, 0.0])

    def test_four_pairs_are_flagged_as_underpowered(self):
        assert paired_difference([1.0, 2.0, 3.0, 4.0], [0.0, 0.0, 0.0, 0.0]).underpowered


class TestTheReadingsPrintLegibly:
    def test_a_spread_prints_its_n(self):
        assert "n=3" in str(spread([1.0, 2.0, 3.0]))

    def test_a_paired_result_prints_se_and_t(self):
        s = str(paired_difference([1.0, 2.0, 4.0], [0.0, 0.0, 0.0]))
        assert "se" in s and "t " in s and "n=3" in s
