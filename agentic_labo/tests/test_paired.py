"""Invariants of the paired reading. Names state the invariant, not the function."""

import math

import numpy as np
import pytest

from agentic_labo.domain import (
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
        # Asymmetric on purpose. Keyed pairing gives (3-3, 1-11) = (0, -10), mean -5.
        # Positional pairing would give (3-11, 1-3) = (-8, -2), mean -5 as well — so the mean
        # cannot distinguish them, and an earlier version of this test asserted only the mean and
        # passed under both. The spread is what separates them: sd 7.07 keyed, 4.24 positional.
        treatment = {("L0", 1): 3.0, ("L4", 1): 1.0}
        reference = {("L4", 1): 11.0, ("L0", 1): 3.0}
        r = paired_difference(treatment, reference)
        assert r.mean == pytest.approx(-5.0)
        assert r.sd == pytest.approx(math.sqrt(50.0)), "a positional pairing would give sqrt(18)"

    def test_the_number_of_pairs_is_not_the_number_of_seeds(self):
        # Six layouts x two seeds: twelve pairs, two seeds. L3 counts seeds, so this design is
        # underpowered however many layouts it spans. This is exactly the PhD gate design.
        treatment = {(layout, seed): 1.0 for layout in range(6) for seed in (1, 2)}
        reference = {key: 0.0 for key in treatment}
        r = paired_difference(treatment, reference, seeds=2)
        assert r.n == 12
        assert r.n_seeds == 2
        assert r.underpowered, "twelve pairs over two seeds is still a two-seed design"

    def test_omitting_the_seed_count_assumes_one_pair_per_seed(self):
        r = paired_difference([1.0] * 12, [0.0] * 12)
        assert r.n_seeds == 12 and not r.underpowered

    def test_more_seeds_than_pairs_is_refused(self):
        with pytest.raises(ValueError, match="cannot produce only"):
            paired_difference([1.0, 2.0], [0.0, 0.0], seeds=5)

    def test_dropping_unpaired_keys_is_counted_in_the_result(self):
        treatment = {("L0", s): 1.0 for s in range(6)}
        reference = {("L0", 0): 0.0}
        r = paired_difference(treatment, reference, drop_unpaired=True)
        assert r.n == 1
        assert r.dropped == 5, "a silent drop is the failure this module exists to prevent"


class TestPairedDifferenceReadsAsTheScriptsDid:
    def test_a_single_pair_has_no_standard_error_and_no_t(self):
        # Not an equality against a PairedResult holding nan: nan != nan, so such a comparison is
        # always False and the assertion would be dead. Each field is checked by name.
        r = paired_difference([1.0], [0.0])
        assert r.n == 1
        assert r.mean == 1.0
        assert math.isnan(r.se) and math.isnan(r.t) and math.isnan(r.sd)
        assert all(math.isnan(bound) for bound in r.ci95)
        assert math.isnan(r.p_two_sided)

    def test_a_constant_difference_has_no_t_because_its_standard_error_is_zero(self):
        r = paired_difference([2.0, 3.0, 4.0], [1.0, 2.0, 3.0])
        assert r.mean == pytest.approx(1.0)
        assert r.se == 0.0
        assert math.isnan(r.t), "a zero standard error makes t meaningless, not infinite"

    def test_the_sign_is_treatment_minus_reference(self):
        assert paired_difference([1.0, 1.0], [0.0, 0.0]).mean > 0
        assert paired_difference([0.0, 0.0], [1.0, 1.0]).mean < 0

    def test_the_statistic_matches_values_computed_by_hand(self):
        # Differences 1..5: mean 3, sum of squared deviations 10, sd = sqrt(10/4) = sqrt(2.5),
        # se = sqrt(2.5)/sqrt(5) = sqrt(0.5), t = 3/sqrt(0.5) = 3*sqrt(2). Closed forms, written
        # out rather than recomputed from the implementation's own expression — recomputing
        # d.std(ddof=1)/sqrt(n) here would assert nothing but that the module equals itself.
        r = paired_difference([1.0, 2.0, 3.0, 4.0, 5.0], [0.0] * 5)
        assert r.mean == pytest.approx(3.0)
        assert r.sd == pytest.approx(math.sqrt(2.5))
        assert r.se == pytest.approx(math.sqrt(0.5))
        assert r.t == pytest.approx(3.0 * math.sqrt(2.0))
        assert r.df == 4

    def test_the_interval_uses_the_t_table_value_for_its_degrees_of_freedom(self):
        # t(0.975, df=4) = 2.776445 from a Student table, not from scipy.
        r = paired_difference([1.0, 2.0, 3.0, 4.0, 5.0], [0.0] * 5)
        lo, hi = r.ci95
        assert (lo + hi) / 2 == pytest.approx(r.mean), "the interval is symmetric about the mean"
        assert (hi - lo) / 2 == pytest.approx(2.776445 * r.se, rel=1e-5)
        assert lo > 0.0, "an interval excluding zero is what makes the sign readable"

    def test_the_p_value_brackets_the_published_table_value(self):
        # t = 4.2426 at df = 4 sits between the 0.02 and 0.01 two-sided critical points
        # (3.747 and 4.604), so p must fall between those tail areas.
        r = paired_difference([1.0, 2.0, 3.0, 4.0, 5.0], [0.0] * 5)
        assert 0.010 < r.p_two_sided < 0.020

    def test_a_non_finite_difference_is_refused(self):
        with pytest.raises(ValueError, match="differences are not finite"):
            paired_difference([1.0, np.nan], [0.0, 0.0])

    def test_four_pairs_are_flagged_as_underpowered(self):
        assert paired_difference([1.0, 2.0, 3.0, 4.0], [0.0, 0.0, 0.0, 0.0]).underpowered

    def test_a_table_of_readings_is_refused_rather_than_flattened(self):
        # Two conditions by two seeds. Flattening reports n=4 with a standard error over cells
        # that were never comparable; measured as a silent wrong answer on 2026-12-29.
        with pytest.raises(ValueError, match="1-D sequence of readings"):
            paired_difference([[1.0, 2.0], [3.0, 4.0]], [[0.0, 0.0], [0.0, 0.0]])


class TestTheReadingsPrintLegibly:
    def test_a_spread_prints_its_n(self):
        assert "n=3" in str(spread([1.0, 2.0, 3.0]))

    def test_a_paired_result_prints_se_and_t(self):
        s = str(paired_difference([1.0, 2.0, 4.0], [0.0, 0.0, 0.0]))
        assert "se" in s and "t " in s and "n=3" in s
