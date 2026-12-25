"""Comprehensive tests for WHO 0-19y pediatric growth, double-checked against WHO references."""

from __future__ import annotations

from datetime import date
import unittest

from source.core.errors import ValidationError
from source.core.pediatric_growth import (
    analyze_pediatric_growth,
    compute_zscore_adjusted,
    compute_zscore_unadjusted,
    get_who_data_metadata,
)
from source.i18n import (
    SUPPORTED_LANGUAGES,
    format_data_provenance_text,
    format_pediatric_result,
    parse_date_flexible,
)


class TestWHOOfficialAccuracy(unittest.TestCase):
    def test_who_2006_newborn_medians_exact_zero_zscore(self) -> None:
        """WHO 2006 Day 0 official medians: Boy 49.8842 cm / 3.3464 kg / HC 34.4618 cm."""
        boy = analyze_pediatric_growth(
            sex="M",
            age_days=0,
            height_cm=49.8842,
            weight_kg=3.3464,
            head_circ_cm=34.4618,
        )
        self.assertEqual(boy.standard_key, "who_2006")
        self.assertEqual(boy.height_for_age.zscore, 0.0)
        self.assertEqual(boy.weight_for_age.zscore, 0.0)
        self.assertEqual(boy.head_circ_for_age.zscore, 0.0)
        self.assertAlmostEqual(boy.height_for_age.percentile, 50.0, places=1)
        self.assertEqual(boy.referral_level, "routine")

    def test_who_2006_recumbent_standing_07cm_adjustment(self) -> None:
        """WHO official rule: <731 days standing adds +0.7 cm; >=731 days lying subtracts 0.7 cm."""
        young = analyze_pediatric_growth(
            sex="F",
            age_days=500,
            height_cm=80.0,
            weight_kg=10.2,
            measure_position="standing",
        )
        self.assertEqual(young.height_adjustment_cm, 0.7)
        self.assertEqual(young.standardized_height_cm, 80.7)

        older = analyze_pediatric_growth(
            sex="F",
            age_days=800,
            height_cm=88.0,
            weight_kg=12.0,
            measure_position="lying",
        )
        self.assertEqual(older.height_adjustment_cm, -0.7)
        self.assertEqual(older.standardized_height_cm, 87.3)

    def test_who_2007_official_anthroplus_survey_reference_cases(self) -> None:
        """Exact match (0.00 SD diff) against WHO's official anthroplus survey_who2007_z.csv."""
        # Case 1: Boy, 166.59m, 50.7 kg, 153.7 cm -> WHO official zhfa=-1.13, zbfa=0.94
        c1 = analyze_pediatric_growth(sex="1", age_months=166.59, height_cm=153.7, weight_kg=50.7)
        self.assertEqual(c1.standard_key, "who_2007")
        self.assertEqual(c1.height_for_age.zscore, -1.13)
        self.assertIsNone(c1.weight_for_age)  # > 120 months
        self.assertEqual(c1.bmi_for_age.zscore, 0.94)

        # Case 2: Boy, 184.09m, 84.6 kg, 181.7 cm -> WHO official zhfa=1.43, zbfa=1.66
        c2 = analyze_pediatric_growth(sex="M", age_months=184.09, height_cm=181.7, weight_kg=84.6)
        self.assertEqual(c2.height_for_age.zscore, 1.43)
        self.assertEqual(c2.bmi_for_age.zscore, 1.66)

        # Case 3: Girl, 133.88m, 46.5 kg, 144.3 cm -> WHO official zhfa=-0.25, zbfa=1.65
        c3 = analyze_pediatric_growth(sex="F", age_months=133.88, height_cm=144.3, weight_kg=46.5)
        self.assertEqual(c3.height_for_age.zscore, -0.25)
        self.assertEqual(c3.bmi_for_age.zscore, 1.65)

        # Case 4: 8-year-old (96m <= 120m) includes Weight-for-Age
        c4 = analyze_pediatric_growth(sex="M", age_months=96.0, height_cm=127.3, weight_kg=25.4)
        self.assertIsNotNone(c4.weight_for_age)

    def test_who_tail_adjustment_beyond_3sd(self) -> None:
        """Verify |Z| > 3 linear tail extrapolation differs from naive Box-Cox and matches WHO."""
        l_val, m_val, s_val = -0.3521, 15.0, 0.11
        sd3p = m_val * ((1.0 + l_val * s_val * 3.0) ** (1.0 / l_val))
        sd2p = m_val * ((1.0 + l_val * s_val * 2.0) ** (1.0 / l_val))
        y_plus_4 = sd3p + (sd3p - sd2p)
        z_adj = compute_zscore_adjusted(y_plus_4, l_val, m_val, s_val)
        z_raw = compute_zscore_unadjusted(y_plus_4, l_val, m_val, s_val)
        self.assertAlmostEqual(z_adj, 4.0, places=6)
        self.assertNotAlmostEqual(z_raw, 4.0, places=2)


class TestPediatricClinicalFeatures(unittest.TestCase):
    def test_premature_corrected_age(self) -> None:
        res = analyze_pediatric_growth(
            sex="M",
            age_days=182,  # ~6 months chronological
            height_cm=63.5,
            weight_kg=6.8,
            gestational_weeks=32.0,  # 8 weeks early -> -56 days -> 126 days (~4.1m)
        )
        self.assertTrue(res.corrected_for_prematurity)
        self.assertEqual(res.effective_age_days, 126)
        self.assertAlmostEqual(res.effective_age_months, 126 / 30.4375, places=1)

    def test_tanner_target_height_and_familial_vs_gap(self) -> None:
        # Short parents (153 & 164) -> boy target 165.0 cm (-1.59 SDS); child at -1.2 SDS aligns well
        familial = analyze_pediatric_growth(
            sex="M",
            age_months=60.0,
            height_cm=104.2,
            weight_kg=16.5,
            mother_height_cm=153.0,
            father_height_cm=164.0,
        )
        self.assertIsNotNone(familial.target_height)
        self.assertEqual(familial.target_height.target_cm, 165.0)
        self.assertGreater(familial.target_height.delta_from_target_sds, -1.5)
        self.assertEqual(familial.referral_level, "routine")

        # Tall parents (175 & 188) -> boy target 188.0 cm (+1.57 SDS); child at -1.2 SDS has >2.5 SD gap!
        gap_case = analyze_pediatric_growth(
            sex="M",
            age_months=60.0,
            height_cm=104.2,
            weight_kg=16.5,
            mother_height_cm=175.0,
            father_height_cm=188.0,
        )
        self.assertEqual(gap_case.referral_level, "refer")
        self.assertIn("flag_target_gap_severe", gap_case.flag_keys)

    def test_growth_velocity_and_sds_drop_red_flags(self) -> None:
        res = analyze_pediatric_growth(
            sex="F",
            age_months=72.0,  # 6 years
            height_cm=110.0,
            weight_kg=19.0,
            prev_height_cm=107.0,  # Only +3 cm over 12 months (<4.5 cm/yr expected!)
            prev_months_ago=12.0,
        )
        self.assertIsNotNone(res.growth_velocity)
        self.assertAlmostEqual(res.growth_velocity.cm_per_year, 3.0, places=1)
        self.assertTrue(res.growth_velocity.below_expected)
        self.assertEqual(res.referral_level, "refer")
        self.assertIn("flag_low_velocity", res.flag_keys)

    def test_short_stature_plus_obesity_priority_endocrine_flag(self) -> None:
        res = analyze_pediatric_growth(
            sex="M",
            age_months=96.0,  # 8 years
            height_cm=116.0,  # Short (<-1.8 SD)
            weight_kg=33.0,   # High BMI (>+2 SD obese)
        )
        self.assertEqual(res.referral_level, "refer")
        self.assertIn("flag_short_and_obese", res.flag_keys)

    def test_head_circumference_microcephaly_referral(self) -> None:
        res = analyze_pediatric_growth(
            sex="F",
            age_months=12.0,
            height_cm=74.0,
            weight_kg=9.0,
            head_circ_cm=40.5,  # Far below -2 SD for 12m girl
        )
        self.assertEqual(res.referral_level, "refer")
        self.assertIn("flag_head_circ_abnormal", res.flag_keys)

    def test_birth_date_parsing_and_formatting_all_languages(self) -> None:
        dob = parse_date_flexible("15.04.2022", "field_birth_date", "TR")
        self.assertEqual(dob, date(2022, 4, 15))
        res = analyze_pediatric_growth(
            sex="M",
            birth_date=dob,
            exam_date=date(2026, 4, 15),
            height_cm=103.5,
            weight_kg=16.5,
            mother_height_cm=163.0,
            father_height_cm=177.0,
        )
        for lang in SUPPORTED_LANGUAGES:
            formatted = format_pediatric_result(res, lang)
            self.assertTrue(formatted["body"])
            self.assertTrue(formatted["ahbs_note"])
            self.assertGreaterEqual(len(formatted["chart_items"]), 3)
            prov = format_data_provenance_text(lang)
            meta = get_who_data_metadata()
            self.assertIn(meta["who_2006"]["commit_sha"][:10], prov)
            self.assertIn(meta["who_2007"]["commit_sha"][:10], prov)

    def test_invalid_inputs_raise_validation_error(self) -> None:
        with self.assertRaises(ValidationError):
            analyze_pediatric_growth(sex="M", age_months=240.0, height_cm=170.0, weight_kg=65.0)
        with self.assertRaises(ValidationError):
            analyze_pediatric_growth(
                sex="M",
                age_months=60.0,
                height_cm=110.0,
                weight_kg=18.0,
                mother_height_cm=165.0,  # Missing father height
            )


class TestPediatricGUIIntegration(unittest.TestCase):
    def test_pediatric_tab_first_and_interactive_flow(self) -> None:
        import tkinter as tk
        from source.gui import MicroInsightsApp

        try:
            app = MicroInsightsApp()
        except tk.TclError as exc:
            if "display" in str(exc).lower():
                self.skipTest("Tkinter display not available")
                return
            raise

        try:
            app.withdraw()
            # Pediatric tab is Tab 0
            self.assertEqual(app.notebook.index("end"), 4)
            self.assertIn("Çocuk Büyüme", app.notebook.tab(0, "text"))

            app.ped_sex_var.set("M")
            app.ped_years.insert(0, "5")
            app.ped_months.insert(0, "0")
            app.ped_height.insert(0, "100,0")  # Short stature at 5y
            app.ped_weight.insert(0, "16,5")
            app.ped_mother.insert(0, "165")
            app.ped_father.insert(0, "178")
            app._on_pediatric_analyze()

            tr_text = app.ped_result.get("1.0", "end")
            self.assertIn("WHO", tr_text)
            self.assertIn("İleri Merkez", tr_text)
            self.assertTrue(app._last_pediatric_ahbs)
            self.assertGreaterEqual(len(app._last_chart_items), 3)

            # Switch language live TR -> EN -> FI
            app.lang_var.set("EN")
            app._on_language_change()
            en_text = app.ped_result.get("1.0", "end")
            self.assertIn("Specialist Evaluation Recommended", en_text)

            app.lang_var.set("FI")
            app._on_language_change()
            fi_text = app.ped_result.get("1.0", "end")
            self.assertIn("Erikoissairaanhoidon", fi_text)

            # Clear resets state
            app._on_pediatric_clear()
            self.assertIsNone(app._last_pediatric)
            self.assertEqual(app.ped_result.get("1.0", "end").strip(), "")
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
