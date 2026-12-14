import unittest

from heatguard.core import (
    assess,
    c_to_f,
    f_to_c,
    guidance_for,
    heat_index_c,
    heat_index_f,
    risk_category,
)


class TestConversions(unittest.TestCase):
    def test_c_to_f_known_values(self):
        self.assertAlmostEqual(c_to_f(0), 32.0)
        self.assertAlmostEqual(c_to_f(100), 212.0)
        self.assertAlmostEqual(c_to_f(-40), -40.0)

    def test_f_to_c_round_trip(self):
        for temp_c in (-20, 0, 25, 37, 60):
            self.assertAlmostEqual(f_to_c(c_to_f(temp_c)), temp_c)


class TestHeatIndexFormula(unittest.TestCase):
    def test_noaa_chart_value_90f_70rh(self):
        # NOAA heat index chart: 90 F at 70% RH feels like about 105 F.
        self.assertAlmostEqual(heat_index_f(90, 70), 105.9, delta=1.0)

    def test_noaa_chart_value_95f_50rh(self):
        # NOAA chart: 95 F at 50% RH feels like about 105 F.
        self.assertAlmostEqual(heat_index_f(95, 50), 105.2, delta=1.0)

    def test_noaa_chart_value_100f_40rh(self):
        # NOAA chart: 100 F at 40% RH feels like about 109 F.
        self.assertAlmostEqual(heat_index_f(100, 40), 109.3, delta=1.0)

    def test_simple_formula_below_80f(self):
        # Below the regression range the simple approximation applies;
        # result stays close to the air temperature.
        self.assertAlmostEqual(heat_index_f(75, 50), 74.8, delta=0.5)

    def test_low_humidity_adjustment_lowers_index(self):
        # 104 F at 10% RH: adjustment subtracts from the regression.
        # Without the adjustment the regression gives ~99.1 F.
        self.assertAlmostEqual(heat_index_f(104, 10), 98.1, delta=0.5)
        self.assertLess(heat_index_f(104, 10), heat_index_f(104, 13))

    def test_high_humidity_adjustment_raises_index(self):
        # 84 F at 90% RH is inside the high-humidity adjustment band.
        self.assertAlmostEqual(heat_index_f(84, 90), 98.3, delta=0.5)

    def test_heat_index_c_matches_fahrenheit_path(self):
        self.assertAlmostEqual(heat_index_c(30, 70), 35.0, delta=0.5)
        self.assertAlmostEqual(
            heat_index_c(35, 60), f_to_c(heat_index_f(c_to_f(35), 60)), places=6
        )

    def test_humidity_increases_heat_index(self):
        self.assertLess(heat_index_f(95, 30), heat_index_f(95, 70))


class TestRiskCategories(unittest.TestCase):
    def test_category_boundaries(self):
        cases = [
            (79.9, "low"),
            (80.0, "caution"),
            (89.9, "caution"),
            (90.0, "extreme_caution"),
            (102.9, "extreme_caution"),
            (103.0, "danger"),
            (124.9, "danger"),
            (125.0, "extreme_danger"),
            (140.0, "extreme_danger"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(risk_category(value).key, expected)


class TestGuidance(unittest.TestCase):
    def test_work_and_rest_sum_to_sixty(self):
        for category in ("low", "caution", "extreme_caution", "danger",
                         "extreme_danger"):
            for activity in ("light", "moderate", "heavy"):
                for acclimatized in (True, False):
                    guidance = guidance_for(category, activity, acclimatized)
                    self.assertEqual(
                        guidance.work_minutes_per_hour
                        + guidance.rest_minutes_per_hour,
                        60,
                    )

    def test_heavier_activity_means_less_work(self):
        light = guidance_for("danger", "light", True)
        heavy = guidance_for("danger", "heavy", True)
        self.assertGreater(
            light.work_minutes_per_hour, heavy.work_minutes_per_hour
        )

    def test_unacclimatized_gets_shorter_work_periods(self):
        acclimatized = guidance_for("extreme_caution", "moderate", True)
        not_acclimatized = guidance_for("extreme_caution", "moderate", False)
        self.assertLess(
            not_acclimatized.work_minutes_per_hour,
            acclimatized.work_minutes_per_hour,
        )

    def test_extreme_danger_means_no_outdoor_exertion(self):
        for activity in ("light", "moderate", "heavy"):
            guidance = guidance_for("extreme_danger", activity, True)
            self.assertEqual(guidance.work_minutes_per_hour, 0)
            self.assertEqual(guidance.rest_minutes_per_hour, 60)

    def test_hydration_is_capped(self):
        for category in ("low", "caution", "extreme_caution", "danger",
                         "extreme_danger"):
            for activity in ("light", "moderate", "heavy"):
                guidance = guidance_for(category, activity, True)
                self.assertGreater(guidance.hydration_ml_per_hour, 0)
                self.assertLessEqual(guidance.hydration_ml_per_hour, 1000)

    def test_hydration_increases_with_activity(self):
        light = guidance_for("caution", "light", True)
        heavy = guidance_for("caution", "heavy", True)
        self.assertLess(
            light.hydration_ml_per_hour, heavy.hydration_ml_per_hour
        )


class TestAssess(unittest.TestCase):
    def test_assess_hot_humid_day(self):
        result = assess(35, 60, "moderate", True)
        self.assertAlmostEqual(result.heat_index_c, 45.1, delta=0.5)
        self.assertEqual(result.category, "danger")
        self.assertIn("not medical advice", result.disclaimer)

    def test_assess_mild_day_is_low(self):
        result = assess(25, 50, "light", True)
        self.assertEqual(result.category, "low")

    def test_invalid_temperature_rejected(self):
        with self.assertRaises(ValueError):
            assess(61, 50)
        with self.assertRaises(ValueError):
            assess(-21, 50)

    def test_invalid_humidity_rejected(self):
        with self.assertRaises(ValueError):
            assess(30, 101)
        with self.assertRaises(ValueError):
            assess(30, -1)

    def test_invalid_activity_rejected(self):
        with self.assertRaises(ValueError):
            assess(30, 50, "sprinting")

    def test_non_finite_rejected(self):
        with self.assertRaises(ValueError):
            assess(float("nan"), 50)
        with self.assertRaises(ValueError):
            assess(30, float("inf"))

    def test_boundary_values_accepted(self):
        assess(-20, 0)
        assess(60, 100)


if __name__ == "__main__":
    unittest.main()
