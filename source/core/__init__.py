"""Core domain logic for Health Micro-Insights (no UI/CLI dependencies)."""

from .bmi import BMIResult, analyze_bmi, calculate_bmi, healthy_weight_range, who_adult_bmi_category
from .errors import ValidationError
from .pediatric_growth import (
    GrowthVelocityResult,
    IndicatorResult,
    PediatricGrowthResult,
    TargetHeightResult,
    analyze_pediatric_growth,
    compute_target_height,
    compute_zscore_adjusted,
    compute_zscore_unadjusted,
    get_who_data_metadata,
    zscore_to_percentile,
)
from .sleep import SleepInsight, analyze_sleep
from .water import WaterInsight, analyze_water_intake

__all__ = [
    "BMIResult",
    "GrowthVelocityResult",
    "IndicatorResult",
    "PediatricGrowthResult",
    "SleepInsight",
    "TargetHeightResult",
    "ValidationError",
    "WaterInsight",
    "analyze_bmi",
    "analyze_pediatric_growth",
    "analyze_sleep",
    "analyze_water_intake",
    "calculate_bmi",
    "compute_target_height",
    "compute_zscore_adjusted",
    "compute_zscore_unadjusted",
    "get_who_data_metadata",
    "healthy_weight_range",
    "who_adult_bmi_category",
    "zscore_to_percentile",
]
