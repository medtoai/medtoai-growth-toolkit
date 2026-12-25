"""Adult sleep duration educational insight logic."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import ValidationError

SLEEP_HOURS_MIN = 0.0
SLEEP_HOURS_MAX = 24.0


@dataclass(frozen=True)
class SleepInsight:
    hours: float
    category_key: str
    message_key: str
    tip_keys: tuple[str, ...]
    severity: str


def analyze_sleep(hours: float) -> SleepInsight:
    """Return educational sleep duration insight for adults (general 7-9h guidance)."""
    if not (SLEEP_HOURS_MIN <= hours <= SLEEP_HOURS_MAX):
        raise ValidationError(
            "err_sleep_range",
            f"Sleep hours must be between {int(SLEEP_HOURS_MIN)} and {int(SLEEP_HOURS_MAX)}.",
            min=int(SLEEP_HOURS_MIN),
            max=int(SLEEP_HOURS_MAX),
        )

    if hours < 5:
        return SleepInsight(
            hours=hours,
            category_key="sleep_cat_very_low",
            message_key="sleep_msg_very_low",
            tip_keys=(
                "sleep_tip_consistent_7days",
                "sleep_tip_caffeine",
                "sleep_tip_screens",
            ),
            severity="danger",
        )
    if hours < 7:
        return SleepInsight(
            hours=hours,
            category_key="sleep_cat_low",
            message_key="sleep_msg_low",
            tip_keys=(
                "sleep_tip_earlier",
                "sleep_tip_environment",
                "sleep_tip_meals",
            ),
            severity="warning",
        )
    if hours <= 9:
        return SleepInsight(
            hours=hours,
            category_key="sleep_cat_recommended",
            message_key="sleep_msg_recommended",
            tip_keys=(
                "sleep_tip_schedule",
                "sleep_tip_daylight",
                "sleep_tip_tired",
            ),
            severity="success",
        )
    if hours <= 11:
        return SleepInsight(
            hours=hours,
            category_key="sleep_cat_high",
            message_key="sleep_msg_high",
            tip_keys=(
                "sleep_tip_quality_check",
                "sleep_tip_stable_wake",
                "sleep_tip_clinician_sleepiness",
            ),
            severity="warning",
        )
    return SleepInsight(
        hours=hours,
        category_key="sleep_cat_very_high",
        message_key="sleep_msg_very_high",
        tip_keys=(
            "sleep_tip_log_1week",
            "sleep_tip_lifestyle",
            "sleep_tip_medical_eval",
        ),
        severity="danger",
    )
