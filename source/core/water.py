"""Daily water intake educational estimation logic."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import ValidationError

WATER_WEIGHT_MIN_KG = 10.0
WATER_WEIGHT_MAX_KG = 300.0
LITERS_PER_KG = 0.033  # ~33 ml/kg practical educational estimate


@dataclass(frozen=True)
class WaterInsight:
    weight_kg: float
    liters: float
    tip_keys: tuple[str, ...]
    severity: str = "info"


def analyze_water_intake(weight_kg: float) -> WaterInsight:
    """Estimate daily water intake (~33 ml per kg body weight)."""
    if not (WATER_WEIGHT_MIN_KG <= weight_kg <= WATER_WEIGHT_MAX_KG):
        raise ValidationError(
            "err_water_weight_range",
            f"Weight must be between {int(WATER_WEIGHT_MIN_KG)} and {int(WATER_WEIGHT_MAX_KG)} kg.",
            min=int(WATER_WEIGHT_MIN_KG),
            max=int(WATER_WEIGHT_MAX_KG),
        )

    liters = round(weight_kg * LITERS_PER_KG, 2)
    return WaterInsight(
        weight_kg=weight_kg,
        liters=liters,
        tip_keys=(
            "water_tip_even",
            "water_tip_exercise",
            "water_tip_urine",
        ),
        severity="info",
    )
