"""Unit tests for core domain logic, localization, and regression bugs."""

from __future__ import annotations

import unittest

from source.core.bmi import analyze_bmi
from source.core.errors import ValidationError
from source.core.sleep import analyze_sleep
from source.core.water import analyze_water_intake
from source.i18n import (
    SUPPORTED_LANGUAGES,
    TRANSLATIONS,
    format_bmi_result,
    format_error,
    format_sleep_result,
    format_water_result,
    parse_float,
    tr,
)


class TestBMICoreAndLocalization(unittest.TestCase):
    def test_all_who_adult_categories(self) -> None:
        cases = [
            (50, 180, "cat_underweight", "interp_underweight", "warning"),
            (70, 175, "cat_normal", "interp_normal", "success"),
            (85, 175, "cat_overweight", "interp_overweight", "warning"),
            (100, 175, "cat_obese_1", "interp_obese_1", "danger"),
            (115, 175, "cat_obese_2", "interp_obese_2", "danger"),
            (130, 175, "cat_obese_3", "interp_obese_3", "danger"),
        ]
        for weight, height, cat_key, interp_key, severity in cases:
            res = analyze_bmi(weight_kg=weight, height_cm=height)
            self.assertEqual(res.category_key, cat_key)
            self.assertEqual(res.interpretation_key, interp_key)
            self.assertEqual(res.severity, severity)

    def test_overweight_interpretation_regression(self) -> None:
        """Regression test: Overweight must NEVER display normal-range interpretation."""
        res = analyze_bmi(weight_kg=85, height_cm=175)
        for lang in SUPPORTED_LANGUAGES:
            formatted = format_bmi_result(res, lang)
            self.assertIn(tr(lang, "interp_overweight"), formatted["body"])
            self.assertNotIn(tr(lang, "interp_normal"), formatted["body"])

    def test_bmi_validation_errors_localized(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            analyze_bmi(weight_kg=5, height_cm=175)
        self.assertEqual(ctx.exception.error_key, "err_bmi_weight_range")
        self.assertIn("20", format_error(ctx.exception, "TR"))
        self.assertIn("400", format_error(ctx.exception, "EN"))
        self.assertIn("400", format_error(ctx.exception, "FI"))

        with self.assertRaises(ValidationError) as ctx2:
            analyze_bmi(weight_kg=70, height_cm=60)
        self.assertEqual(ctx2.exception.error_key, "err_bmi_height_range")
        self.assertIn("100", format_error(ctx2.exception, "TR"))
        self.assertIn("250", format_error(ctx2.exception, "EN"))


class TestSleepCoreAndLocalization(unittest.TestCase):
    def test_five_sleep_categories_and_unique_tips(self) -> None:
        """Regression test: Every sleep category keeps its own 3 unique localized tips."""
        samples = [
            (4.0, "sleep_cat_very_low", "danger"),
            (6.0, "sleep_cat_low", "warning"),
            (8.0, "sleep_cat_recommended", "success"),
            (10.0, "sleep_cat_high", "warning"),
            (13.0, "sleep_cat_very_high", "danger"),
        ]
        for hours, expected_cat, expected_sev in samples:
            insight = analyze_sleep(hours)
            self.assertEqual(insight.category_key, expected_cat)
            self.assertEqual(insight.severity, expected_sev)
            self.assertEqual(len(insight.tip_keys), 3)
            self.assertEqual(len(set(insight.tip_keys)), 3)

            for lang in SUPPORTED_LANGUAGES:
                rendered_tips = [tr(lang, k) for k in insight.tip_keys]
                self.assertEqual(len(set(rendered_tips)), 3)
                formatted = format_sleep_result(insight, lang)
                for tip in rendered_tips:
                    self.assertIn(tip, formatted["body"])

    def test_sleep_out_of_range(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            analyze_sleep(26)
        self.assertEqual(ctx.exception.error_key, "err_sleep_range")
        self.assertIn("24", format_error(ctx.exception, "TR"))


class TestWaterCoreAndLocalization(unittest.TestCase):
    def test_water_calculation_and_formatting(self) -> None:
        insight = analyze_water_intake(70.0)
        self.assertEqual(insight.liters, 2.31)
        for lang in SUPPORTED_LANGUAGES:
            formatted = format_water_result(insight, lang)
            self.assertIn("2.31", formatted["body"])

    def test_water_out_of_range(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            analyze_water_intake(5.0)
        self.assertEqual(ctx.exception.error_key, "err_water_weight_range")
        self.assertIn("10", format_error(ctx.exception, "TR"))
        self.assertIn("300", format_error(ctx.exception, "EN"))


class TestInputParsingAndI18nCompleteness(unittest.TestCase):
    def test_parse_float_comma_and_dot(self) -> None:
        self.assertAlmostEqual(parse_float("70,5", "field_weight", "TR"), 70.5)
        self.assertAlmostEqual(parse_float(" 175.2 ", "field_height", "EN"), 175.2)

    def test_parse_float_errors(self) -> None:
        with self.assertRaises(ValidationError) as empty_ctx:
            parse_float("   ", "field_height", "TR")
        self.assertIn("Boy", format_error(empty_ctx.exception, "TR"))
        self.assertIn("Height", format_error(empty_ctx.exception, "EN"))

        with self.assertRaises(ValidationError) as bad_ctx:
            parse_float("abc", "field_sleep", "FI")
        self.assertIn("Uniaika", format_error(bad_ctx.exception, "FI"))

    def test_all_languages_have_identical_key_sets(self) -> None:
        en_keys = set(TRANSLATIONS["EN"].keys())
        for lang in SUPPORTED_LANGUAGES:
            lang_keys = set(TRANSLATIONS[lang].keys())
            self.assertEqual(lang_keys, en_keys, f"Key mismatch for language {lang}")
            for key, value in TRANSLATIONS[lang].items():
                self.assertTrue(value.strip(), f"Empty translation for {lang}.{key}")


class TestGUISmokeAndLiveLanguageSwitch(unittest.TestCase):
    def test_gui_calculations_and_live_language_rerender(self) -> None:
        import tkinter as tk
        from source.gui import MicroInsightsApp
        from source.cli import bmi_cli, main_menu, sleep_cli, water_cli  # noqa: F401

        try:
            app = MicroInsightsApp()
        except tk.TclError as exc:
            if "display" in str(exc).lower():
                self.skipTest("Tkinter display not available in this environment")
                return
            raise

        try:
            app.withdraw()

            # BMI Overweight test (TR -> EN -> FI live re-render)
            app.bmi_height.insert(0, "175")
            app.bmi_weight.insert(0, "85")
            app._on_bmi_calculate()
            tr_bmi_text = app.bmi_result.get("1.0", "end")
            self.assertIn("Fazla Kilolu", tr_bmi_text)
            self.assertIn("üzerindedir", tr_bmi_text)

            # Sleep 4h test (Very Low, 3 unique tips)
            app.sleep_hours.insert(0, "4")
            app._on_sleep_analyze()
            tr_sleep_text = app.sleep_result.get("1.0", "end")
            self.assertIn("Çok Düşük", tr_sleep_text)
            self.assertIn("kafein", tr_sleep_text.lower())

            # Water test with comma decimal
            app.water_weight.insert(0, "70,5")
            app._on_water_estimate()
            tr_water_text = app.water_result.get("1.0", "end")
            self.assertIn("2.33 L", tr_water_text)

            # Live switch to EN
            app.lang_var.set("EN")
            app._on_language_change()
            en_bmi_text = app.bmi_result.get("1.0", "end")
            self.assertIn("Overweight", en_bmi_text)
            self.assertIn("above the WHO adult healthy range", en_bmi_text)
            en_sleep_text = app.sleep_result.get("1.0", "end")
            self.assertIn("Very Low", en_sleep_text)
            self.assertIn("caffeine", en_sleep_text.lower())

            # Live switch to FI
            app.lang_var.set("FI")
            app._on_language_change()
            fi_bmi_text = app.bmi_result.get("1.0", "end")
            self.assertIn("Ylipaino", fi_bmi_text)
            self.assertIn("yläpuolella", fi_bmi_text)

            # Clear buttons
            app._on_bmi_clear()
            app._on_sleep_clear()
            app._on_water_clear()
            self.assertEqual(app.bmi_result.get("1.0", "end").strip(), "")
        finally:
            app.destroy()

    def test_consent_persistence_and_versioning(self) -> None:
        import os
        import tempfile
        from unittest.mock import patch
        from source.gui import MicroInsightsApp

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.dict(os.environ, {"APPDATA": tmpdir}):
                self.assertFalse(MicroInsightsApp.has_accepted_consent())
                MicroInsightsApp._save_consent("FI")
                self.assertTrue(MicroInsightsApp.has_accepted_consent())
                consent_path = MicroInsightsApp._consent_file_path()
                self.assertTrue(consent_path.exists())
                # Version mismatch should require re-acceptance
                consent_path.write_text('{"accepted_version": "old-v0"}', encoding="utf-8")
                self.assertFalse(MicroInsightsApp.has_accepted_consent())


if __name__ == "__main__":
    unittest.main()
