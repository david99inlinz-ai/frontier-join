from fractions import Fraction
import unittest

from frontier_join import compare


class FrontierJoinTests(unittest.TestCase):
    def assert_row(self, row, x, baseline, candidate, gain, left_measured, right_measured):
        for name, value in (("x", x), ("baseline", baseline), ("candidate", candidate),
                            ("gain_percent", gain)):
            self.assertIsInstance(row[name], Fraction, name)
            self.assertEqual(row[name], Fraction(value), name)
        self.assertIs(row["baseline_measured"], left_measured)
        self.assertIs(row["candidate_measured"], right_measured)

    def test_closed_endpoint_and_reverse_use_the_correct_baseline(self):
        left = [[40, 600], [50, 400]]
        right = [[50, 520], [60, 420]]
        for base, candidate, old, new, gain in (
            (left, right, 400, 520, 30),
            (right, left, 520, 400, Fraction(-300, 13)),
        ):
            result = compare(base, candidate)
            self.assertEqual(result["status"], "point")
            self.assertEqual(len(result["rows"]), 1)
            self.assert_row(result["rows"][0], 50, old, new, gain, True, True)
            self.assertEqual(result["best"], result["rows"][0])

    def test_tiny_positive_gap_is_disjoint_in_both_directions(self):
        left = [[40, 600], [50, 400]]
        right = [["50.0000000000000000000000000000000001", 520], [60, 420]]
        for base, candidate in ((left, right), (right, left)):
            result = compare(base, candidate)
            self.assertEqual(result["status"], "disjoint")
            self.assertEqual(result["rows"], [])
            self.assertIsNone(result["best"])

    def test_partial_overlap_uses_all_and_only_visible_knots(self):
        result = compare([[1, 10], [3, 8], [6, 2]], [[2, 12], [4, 6], [7, 3]])
        self.assertEqual(result["status"], "interval")
        expected = [
            (2, 9, 12, Fraction(100, 3), False, True),
            (3, 8, 9, Fraction(25, 2), True, False),
            (4, 6, 6, 0, False, True),
            (6, 2, 4, 100, True, False),
        ]
        self.assertEqual(len(result["rows"]), len(expected))
        for row, values in zip(result["rows"], expected):
            self.assert_row(row, *values)
        self.assertEqual(result["best"], result["rows"][-1])

    def test_high_precision_decimals_are_not_rounded_to_a_shared_endpoint(self):
        low = "1.000000000000000000000000000001"
        high = "1.000000000000000000000000000002"
        left = [["1", 4], [high, 2]]
        right = [[low, 6], [high, 4]]
        result = compare(left, right)
        self.assertEqual(result["status"], "interval")
        self.assertEqual(len(result["rows"]), 2)
        self.assert_row(result["rows"][0], low, 3, 6, 100, False, True)
        self.assert_row(result["rows"][1], high, 2, 4, 100, True, True)
        self.assertEqual(result["best"], result["rows"][0])

    def test_larger_x_and_equal_y_dominates_without_creating_a_false_knot(self):
        left = [[2, 5], [4, 2], [1, 5]]
        right = [[1, 8], [3, 4], [4, 3]]
        result = compare(left, right)
        self.assertEqual([row["x"] for row in result["rows"]], [2, 3, 4])
        self.assert_row(result["rows"][0], 2, 5, 6, 20, True, False)
        self.assert_row(result["rows"][1], 3, Fraction(7, 2), 4, Fraction(100, 7), False, True)

    def test_shuffled_duplicates_and_dominated_samples_do_not_change_results(self):
        clean = [[1, 100], [3, 70], [5, 40]]
        dirty = [[3, 60], [5, 40], [2, 50], [1, 100], [3, 70], [3, 70], [5, 12]]
        other = [[1, 110], [3, 77], [5, 44]]
        expected = compare(clean, other)
        self.assertEqual(compare(dirty, list(reversed(other))), expected)
        self.assertEqual([row["x"] for row in expected["rows"]], [1, 3, 5])
        self.assertEqual([row["baseline"] for row in expected["rows"]], [100, 70, 40])
        self.assertTrue(all(row["baseline_measured"] and row["candidate_measured"]
                            for row in expected["rows"]))
        self.assertEqual([row["gain_percent"] for row in expected["rows"]], [10, 10, 10])
        self.assertEqual(expected["best"], expected["rows"][0])

    def test_negative_best_is_the_least_loss_and_not_an_empty_result(self):
        result = compare([[1, 100], [3, 50]], [[1, 90], [3, 25]])
        self.assertEqual(result["status"], "interval")
        self.assertEqual([row["gain_percent"] for row in result["rows"]], [-10, -50])
        self.assertEqual(result["best"], result["rows"][0])

    def test_interior_maximum_can_be_an_interpolated_baseline(self):
        result = compare([[1, 10], [5, 2]], [[1, 10], [3, 9], [5, 2]])
        self.assertEqual([r["gain_percent"] for r in result["rows"]], [0, 50, 0])
        self.assert_row(result["best"], 3, 6, 9, 50, False, True)

    def test_insufficient_after_pruning_has_no_rows_or_best(self):
        regular = [[1, 5], [2, 2]]
        for inadequate in ([], [[1, 3]], [[1, 2], [1, 3]], [[1, 2], [2, 4]]):
            for base, cand in ((inadequate, regular), (regular, inadequate)):
                with self.subTest(base=base, candidate=cand):
                    result = compare(base, cand)
                    self.assertEqual(result["status"], "insufficient")
                    self.assertEqual(result["rows"], [])
                    self.assertIsNone(result["best"])

    def test_invalid_values_on_either_side_are_rejected(self):
        normal = [[1, 5], [2, 2]]
        for bad in (0, "0.0", -1, "-0.01", True, False, "NaN", "Infinity", "1kg", "", None):
            for pair in ([bad, 2], [2, bad]):
                invalid = [[1, 5], pair]
                for base, cand in ((invalid, normal), (normal, invalid)):
                    with self.subTest(point=pair, invalid_on_left=base is invalid):
                        with self.assertRaises((ValueError, TypeError)):
                            compare(base, cand)


if __name__ == "__main__":
    unittest.main()
