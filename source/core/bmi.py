"""WHO adult BMI calculation and classification."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import ValidationError

ADULT_WEIGHT_MIN_KG = 20.0
ADULT_WEIGHT_MAX_KG = 400.0
ADULT_HEIGHT_MIN_CM = 100.0
ADULT_HEIGHT_MAX_CM = 250.0


@dataclass(frozen=True)
class BMIResult:
    bmi: float
    category_key: str
    interpretation_key: str
    severity: str
    healthy_weight_min: float
    healthy_weight_max: float


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    """Calculate BMI = kg / (m^2)."""
    if height_cm <= 0:
        raise ValidationError(
            "err_bmi_height_range",
            f"Height must be between {int(ADULT_HEIGHT_MIN_CM)} and {int(ADULT_HEIGHT_MAX_CM)} cm.",
            min=int(ADULT_HEIGHT_MIN_CM),
            max=int(ADULT_HEIGHT_MAX_CM),
        )
    height_m = height_cm / 100.0
    return weight_kg / (height_m ** 2)


def who_adult_bmi_category(bmi: float) -> tuple[str, str, str]:
    """Return (category_key, interpretation_key, severity) per WHO adult cutoffs."""
    if bmi < 18.5:
        return "cat_underweight", "interp_underweight", "warning"
    if bmi < 25.0:
        return "cat_normal", "interp_normal", "success"
    if bmi < 30.0:
        return "cat_overweight", "interp_overweight", "warning"
    if bmi < 35.0:
        return "cat_obese_1", "interp_obese_1", "danger"
    if bmi < 40.0:
        return "cat_obese_2", "interp_obese_2", "danger"
    return "cat_obese_3", "interp_obese_3", "danger"


def healthy_weight_range(
    height_cm: float,
    bmi_min: float = 18.5,
    bmi_max: float = 24.9,
) -> tuple[float, float]:
    """Return healthy weight range (kg) for given height based on BMI 18.5-24.9."""
    if height_cm <= 0:
        raise ValidationError(
            "err_bmi_height_range",
            f"Height must be between {int(ADULT_HEIGHT_MIN_CM)} and {int(ADULT_HEIGHT_MAX_CM)} cm.",
            min=int(ADULT_HEIGHT_MIN_CM),
            max=int(ADULT_HEIGHT_MAX_CM),
        )
    height_m = height_cm / 100.0
    w_min = bmi_min * (height_m ** 2)
    w_max = bmi_max * (height_m ** 2)
    return (w_min, w_max)


def analyze_bmi(weight_kg: float, height_cm: float) -> BMIResult:
    """Full WHO adult BMI analysis with structured localization keys."""
    if not (ADULT_WEIGHT_MIN_KG <= weight_kg <= ADULT_WEIGHT_MAX_KG):
        raise ValidationError(
            "err_bmi_weight_range",
            f"Weight must be between {int(ADULT_WEIGHT_MIN_KG)} and {int(ADULT_WEIGHT_MAX_KG)} kg.",
            min=int(ADULT_WEIGHT_MIN_KG),
            max=int(ADULT_WEIGHT_MAX_KG),
        )
    if not (ADULT_HEIGHT_MIN_CM <= height_cm <= ADULT_HEIGHT_MAX_CM):
        raise ValidationError(
            "err_bmi_height_range",
            f"Height must be between {int(ADULT_HEIGHT_MIN_CM)} and {int(ADULT_HEIGHT_MAX_CM)} cm.",
            min=int(ADULT_HEIGHT_MIN_CM),
            max=int(ADULT_HEIGHT_MAX_CM),
        )

    bmi = round(calculate_bmi(weight_kg, height_cm), 2)
    category_key, interpretation_key, severity = who_adult_bmi_category(bmi)
    w_min, w_max = healthy_weight_range(height_cm)

    return BMIResult(
        bmi=bmi,
        category_key=category_key,
        interpretation_key=interpretation_key,
        severity=severity,
        healthy_weight_min=round(w_min, 1),
        healthy_weight_max=round(w_max, 1),
    )
