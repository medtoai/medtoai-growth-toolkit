"""WHO Child Growth Standards (0-5y) & WHO Reference 2007 (5-19y) evaluation engine.

Implements exact WHO LMS Z-score calculations (including official WHO |Z| > 3
tail adjustment and 24-month recumbent/standing 0.7 cm standardization),
Tanner mid-parental height & target SDS, growth velocity, premature corrected age,
and clinical red-flag referral assessment.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from functools import lru_cache
import json
import math
from pathlib import Path
import sys

from .errors import ValidationError

DAYS_PER_MONTH = 30.4375
MAX_AGE_MONTHS = 228.0
MAX_DAYS_0_5 = 1826
RECUMBENT_CUTOFF_DAYS = 731  # WHO cutoff: < 731 days = length (L), >= 731 days = height (H)


@dataclass(frozen=True)
class IndicatorResult:
    indicator_key: str  # "haz", "waz", "baz", "whz", "hcz"
    value: float
    unit: str
    zscore: float
    percentile: float
    status_key: str
    severity: str  # "success", "warning", "danger", "info"
    flagged_implausible: bool
    source_standard_key: str  # "who_2006" or "who_2007"


@dataclass(frozen=True)
class TargetHeightResult:
    target_cm: float
    range_min_cm: float
    range_max_cm: float
    target_sds: float
    delta_from_target_sds: float


@dataclass(frozen=True)
class GrowthVelocityResult:
    interval_months: float
    cm_per_year: float
    prev_height_zscore: float | None
    delta_height_sds: float | None
    min_expected_cm_per_year: float | None
    below_expected: bool
    short_interval_warning: bool


@dataclass(frozen=True)
class PediatricGrowthResult:
    sex: str  # "M" or "F"
    chronological_age_months: float
    effective_age_months: float
    effective_age_days: int
    corrected_for_prematurity: bool
    gestational_weeks: float | None
    raw_height_cm: float
    standardized_height_cm: float
    height_adjustment_cm: float
    weight_kg: float
    bmi: float
    head_circ_cm: float | None
    standard_key: str  # "who_2006" or "who_2007"
    height_for_age: IndicatorResult
    weight_for_age: IndicatorResult | None
    bmi_for_age: IndicatorResult
    weight_for_lenhei: IndicatorResult | None
    head_circ_for_age: IndicatorResult | None
    target_height: TargetHeightResult | None
    growth_velocity: GrowthVelocityResult | None
    referral_level: str  # "routine", "close_followup", "refer"
    referral_severity: str  # "success", "warning", "danger"
    flag_keys: tuple[str, ...]


def _resolve_data_dir() -> Path:
    """Resolve WHO LMS JSON directory in both source tree and PyInstaller bundles."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "source" / "data" / "who_lms"
        if bundled.exists():
            return bundled
    return Path(__file__).resolve().parent.parent / "data" / "who_lms"


@lru_cache(maxsize=1)
def _load_who_0_5() -> dict:
    path = _resolve_data_dir() / "who_0_5.json"
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_who_5_19() -> dict:
    path = _resolve_data_dir() / "who_5_19.json"
    return json.loads(path.read_text(encoding="utf-8"))


def get_who_data_metadata() -> dict[str, dict]:
    """Return embedded provenance metadata for both official WHO datasets."""
    return {
        "who_2006": _load_who_0_5()["metadata"],
        "who_2007": _load_who_5_19()["metadata"],
    }


def compute_zscore_unadjusted(y: float, l_val: float, m_val: float, s_val: float) -> float:
    """Official WHO unadjusted LMS Z-score (used for Length/Height-for-age & HC-for-age)."""
    if abs(l_val) < 1e-9:
        return math.log(y / m_val) / s_val
    return ((y / m_val) ** l_val - 1.0) / (l_val * s_val)


def compute_zscore_adjusted(y: float, l_val: float, m_val: float, s_val: float) -> float:
    """Official WHO tail-adjusted LMS Z-score for skewed indicators (Weight, BMI, WFL/WFH).

    Matches `WorldHealthOrganization/anthro` (`R/z-score-helper.R`) and
    `WorldHealthOrganization/anthroplus` (`R/zscores.R`).
    """
    z = compute_zscore_unadjusted(y, l_val, m_val, s_val)
    if abs(z) <= 3.0:
        return z

    def calc_sd(sd: float) -> float:
        if abs(l_val) < 1e-9:
            return m_val * math.exp(s_val * sd)
        return m_val * ((1.0 + l_val * s_val * sd) ** (1.0 / l_val))

    if z > 3.0:
        sd3pos = calc_sd(3.0)
        sd23pos = sd3pos - calc_sd(2.0)
        return 3.0 + (y - sd3pos) / sd23pos

    sd3neg = calc_sd(-3.0)
    sd23neg = calc_sd(-2.0) - sd3neg
    return -3.0 + (y - sd3neg) / sd23neg


def zscore_to_percentile(z: float) -> float:
    """Convert standard normal Z-score to percentile in [0, 100]."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))) * 100.0


def _sex_code(sex: str) -> str:
    norm = sex.strip().upper()
    if norm in ("M", "E", "1", "MALE", "ERKEK"):
        return "1"
    if norm in ("F", "K", "2", "FEMALE", "KIZ", "KADIN"):
        return "2"
    raise ValidationError("err_ped_sex", "Sex must be male (M) or female (F).")


def _lookup_age_0_5(table_name: str, sex_code: str, age_days: int) -> tuple[float, float, float]:
    table = _load_who_0_5()[table_name][sex_code]
    clamped = max(0, min(MAX_DAYS_0_5, int(age_days)))
    l_val, m_val, s_val = table[str(clamped)]
    return l_val, m_val, s_val


def _lookup_age_5_19(
    table_name: str,
    sex_code: str,
    age_months: float,
) -> tuple[float, float, float]:
    """Interpolate LMS linearly between floor(age_months) and floor(age_months)+1."""
    table = _load_who_5_19()[table_name][sex_code]
    low = int(math.floor(age_months))
    frac = age_months - low
    l0, m0, s0 = table[str(low)]
    if frac <= 1e-9 or str(low + 1) not in table:
        return l0, m0, s0
    l1, m1, s1 = table[str(low + 1)]
    return (
        l0 + frac * (l1 - l0),
        m0 + frac * (m1 - m0),
        s0 + frac * (s1 - s0),
    )


def _lookup_lenhei_0_5(
    table_name: str,
    sex_code: str,
    lenhei_cm: float,
) -> tuple[float, float, float] | None:
    """Interpolate WFL/WFH LMS linearly across 0.1 cm increments per WHO anthro."""
    table = _load_who_0_5()[table_name][sex_code]
    min_val, max_val = (45.0, 110.0) if table_name == "wfl" else (65.0, 120.0)
    if lenhei_cm < min_val or lenhei_cm > max_val:
        return None

    low_tenths = math.floor(lenhei_cm * 10.0 + 1e-9)
    low_val = low_tenths / 10.0
    diff = (lenhei_cm - low_val) / 0.1
    low_key = f"{low_val:.1f}"
    if low_key not in table:
        return None
    l0, m0, s0 = table[low_key]
    if diff <= 1e-9:
        return l0, m0, s0

    upp_key = f"{(low_tenths + 1) / 10.0:.1f}"
    if upp_key not in table:
        return l0, m0, s0
    l1, m1, s1 = table[upp_key]
    return (
        l0 + diff * (l1 - l0),
        m0 + diff * (m1 - m0),
        s0 + diff * (s1 - s0),
    )


def _classify_haz(z: float) -> tuple[str, str]:
    if z < -3.0:
        return "ped_stat_haz_severe_short", "danger"
    if z < -2.0:
        return "ped_stat_haz_short", "danger"
    if z <= 2.0:
        return "ped_stat_normal", "success"
    if z <= 2.5:
        return "ped_stat_haz_tall", "info"
    return "ped_stat_haz_very_tall", "warning"


def _classify_waz(z: float) -> tuple[str, str]:
    if z < -3.0:
        return "ped_stat_waz_severe_low", "danger"
    if z < -2.0:
        return "ped_stat_waz_low", "warning"
    if z <= 2.0:
        return "ped_stat_normal", "success"
    return "ped_stat_waz_high", "warning"


def _classify_baz_or_whz(z: float, under_five: bool) -> tuple[str, str]:
    if z < -3.0:
        return "ped_stat_baz_severe_thin", "danger"
    if z < -2.0:
        return "ped_stat_baz_thin", "warning"
    if z <= 1.0:
        return "ped_stat_normal", "success"
    if under_five:
        if z <= 2.0:
            return "ped_stat_baz_risk_overweight", "info"
        if z <= 3.0:
            return "ped_stat_baz_overweight", "warning"
        return "ped_stat_baz_obese", "danger"
    # 5-19 years (WHO 2007 cutoffs)
    if z <= 2.0:
        return "ped_stat_baz_overweight", "warning"
    return "ped_stat_baz_obese", "danger"


def _classify_hcz(z: float) -> tuple[str, str]:
    if z < -3.0:
        return "ped_stat_hcz_severe_micro", "danger"
    if z < -2.0:
        return "ped_stat_hcz_micro", "danger"
    if z <= 2.0:
        return "ped_stat_normal", "success"
    if z <= 3.0:
        return "ped_stat_hcz_macro", "danger"
    return "ped_stat_hcz_severe_macro", "danger"


def _compute_height_zscore_at_age(
    sex_code: str,
    age_months: float,
    age_days: int,
    height_cm: float,
) -> tuple[float, str]:
    if age_months < 60.0:
        l_val, m_val, s_val = _lookup_age_0_5("lhfa", sex_code, age_days)
        return round(compute_zscore_unadjusted(height_cm, l_val, m_val, s_val), 2), "who_2006"
    l_val, m_val, s_val = _lookup_age_5_19("hfa", sex_code, age_months)
    return round(compute_zscore_unadjusted(height_cm, l_val, m_val, s_val), 2), "who_2007"


def compute_target_height(
    sex: str,
    mother_height_cm: float,
    father_height_cm: float,
    current_height_zscore: float,
) -> TargetHeightResult:
    """Compute Tanner mid-parental height and WHO 19-year target SDS."""
    if not (120.0 <= mother_height_cm <= 220.0):
        raise ValidationError(
            "err_ped_parent_height",
            "Parental height must be between 120 and 220 cm.",
            min=120,
            max=220,
        )
    if not (120.0 <= father_height_cm <= 220.0):
        raise ValidationError(
            "err_ped_parent_height",
            "Parental height must be between 120 and 220 cm.",
            min=120,
            max=220,
        )

    sex_code = _sex_code(sex)
    offset = 13.0 if sex_code == "1" else -13.0
    target_cm = (mother_height_cm + father_height_cm + offset) / 2.0

    # Evaluate genetic target height against WHO 19-year (228-month) adult reference
    l_val, m_val, s_val = _lookup_age_5_19("hfa", sex_code, 228.0)
    target_sds = round(compute_zscore_unadjusted(target_cm, l_val, m_val, s_val), 2)
    delta_sds = round(current_height_zscore - target_sds, 2)

    return TargetHeightResult(
        target_cm=round(target_cm, 1),
        range_min_cm=round(target_cm - 8.5, 1),
        range_max_cm=round(target_cm + 8.5, 1),
        target_sds=target_sds,
        delta_from_target_sds=delta_sds,
    )


def _min_expected_height_velocity(age_months: float) -> float | None:
    """Conservative clinical lower thresholds for annualized height velocity (cm/yr)."""
    if age_months < 12.0:
        return 18.0
    if age_months < 24.0:
        return 8.0
    if age_months < 48.0:
        return 5.5
    if age_months < 144.0:
        return 4.5
    return None  # Adolescent velocity depends on pubertal (Tanner) stage


def _standardize_height(
    height_cm: float,
    age_days: int,
    measure_position: str,
) -> tuple[float, float]:
    """Apply official WHO 0.7 cm length/height conversion around 24 months (731 days)."""
    pos = measure_position.strip().lower()
    if pos == "auto" or age_days > MAX_DAYS_0_5:
        return height_cm, 0.0
    if age_days < RECUMBENT_CUTOFF_DAYS and pos in ("standing", "h"):
        return round(height_cm + 0.7, 2), 0.7
    if age_days >= RECUMBENT_CUTOFF_DAYS and pos in ("lying", "l"):
        return round(height_cm - 0.7, 2), -0.7
    return height_cm, 0.0


def analyze_pediatric_growth(
    *,
    sex: str,
    height_cm: float,
    weight_kg: float,
    age_months: float | None = None,
    age_days: int | None = None,
    birth_date: date | None = None,
    exam_date: date | None = None,
    measure_position: str = "auto",
    head_circ_cm: float | None = None,
    gestational_weeks: float | None = None,
    mother_height_cm: float | None = None,
    father_height_cm: float | None = None,
    prev_height_cm: float | None = None,
    prev_months_ago: float | None = None,
) -> PediatricGrowthResult:
    """Run complete WHO 0-19y pediatric anthropometric and referral assessment."""
    sex_code = _sex_code(sex)
    sex_norm = "M" if sex_code == "1" else "F"

    # Resolve chronological age in days and months
    if birth_date is not None:
        ref_date = exam_date or date.today()
        delta_days = (ref_date - birth_date).days
        if delta_days < 0:
            raise ValidationError("err_ped_birth_future", "Birth date cannot be after exam date.")
        chron_days = delta_days
        chron_months = chron_days / DAYS_PER_MONTH
    elif age_days is not None:
        if age_days < 0:
            raise ValidationError("err_ped_age_range", "Age must be between 0 and 19 years (0-228 months).")
        chron_days = int(age_days)
        chron_months = chron_days / DAYS_PER_MONTH
    elif age_months is not None:
        if age_months < 0:
            raise ValidationError("err_ped_age_range", "Age must be between 0 and 19 years (0-228 months).")
        chron_months = float(age_months)
        chron_days = int(round(chron_months * DAYS_PER_MONTH))
    else:
        raise ValidationError("err_ped_age_required", "Please enter birth date or age.")

    if chron_months > MAX_AGE_MONTHS + 1e-6:
        raise ValidationError(
            "err_ped_age_range",
            "Age must be between 0 and 19 years (0-228 months).",
        )

    # Validate anthropometric inputs
    if not (35.0 <= height_cm <= 220.0):
        raise ValidationError(
            "err_ped_height_range",
            "Height/length must be between 35 and 220 cm.",
            min=35,
            max=220,
        )
    if not (1.0 <= weight_kg <= 200.0):
        raise ValidationError(
            "err_ped_weight_range",
            "Weight must be between 1 and 200 kg.",
            min=1,
            max=200,
        )
    if head_circ_cm is not None and not (25.0 <= head_circ_cm <= 65.0):
        raise ValidationError(
            "err_ped_hc_range",
            "Head circumference must be between 25 and 65 cm.",
            min=25,
            max=65,
        )

    # Premature corrected age (standard clinical rule: GA < 37w and age < 24m)
    corrected = False
    eff_days = chron_days
    eff_months = chron_months
    if gestational_weeks is not None:
        if not (22.0 <= gestational_weeks <= 42.0):
            raise ValidationError(
                "err_ped_ga_range",
                "Gestational age must be between 22 and 42 weeks.",
                min=22,
                max=42,
            )
        if gestational_weeks < 37.0 and chron_days < RECUMBENT_CUTOFF_DAYS:
            correction_days = int(round((40.0 - gestational_weeks) * 7.0))
            eff_days = max(0, chron_days - correction_days)
            eff_months = eff_days / DAYS_PER_MONTH
            corrected = True

    # Standardize recumbent length vs. standing height if needed
    std_height_cm, height_adj = _standardize_height(height_cm, eff_days, measure_position)
    bmi_val = weight_kg / ((std_height_cm / 100.0) ** 2)

    under_five = eff_months < 60.0 and eff_days <= MAX_DAYS_0_5
    standard_key = "who_2006" if under_five else "who_2007"

    # 1. Height / Length-for-Age (0-19y)
    haz, haz_std = _compute_height_zscore_at_age(sex_code, eff_months, eff_days, std_height_cm)
    haz_status, haz_sev = _classify_haz(haz)
    haz_res = IndicatorResult(
        indicator_key="haz",
        value=round(std_height_cm, 1),
        unit="cm",
        zscore=haz,
        percentile=round(zscore_to_percentile(haz), 1),
        status_key=haz_status,
        severity=haz_sev,
        flagged_implausible=abs(haz) > 6.0,
        source_standard_key=haz_std,
    )

    # 2. Weight-for-Age (0-10y inclusive; WHO stops WFA at 120 months)
    waz_res: IndicatorResult | None = None
    if under_five:
        l_w, m_w, s_w = _lookup_age_0_5("wfa", sex_code, eff_days)
        waz = round(compute_zscore_adjusted(weight_kg, l_w, m_w, s_w), 2)
        w_stat, w_sev = _classify_waz(waz)
        waz_res = IndicatorResult(
            indicator_key="waz",
            value=round(weight_kg, 2),
            unit="kg",
            zscore=waz,
            percentile=round(zscore_to_percentile(waz), 1),
            status_key=w_stat,
            severity=w_sev,
            flagged_implausible=(waz < -6.0 or waz > 5.0),
            source_standard_key="who_2006",
        )
    elif eff_months <= 120.0 + 1e-6:
        l_w, m_w, s_w = _lookup_age_5_19("wfa", sex_code, eff_months)
        waz = round(compute_zscore_adjusted(weight_kg, l_w, m_w, s_w), 2)
        w_stat, w_sev = _classify_waz(waz)
        waz_res = IndicatorResult(
            indicator_key="waz",
            value=round(weight_kg, 2),
            unit="kg",
            zscore=waz,
            percentile=round(zscore_to_percentile(waz), 1),
            status_key=w_stat,
            severity=w_sev,
            flagged_implausible=(waz < -6.0 or waz > 5.0),
            source_standard_key="who_2007",
        )

    # 3. BMI-for-Age (0-19y)
    if under_five:
        l_b, m_b, s_b = _lookup_age_0_5("bfa", sex_code, eff_days)
        baz = round(compute_zscore_adjusted(bmi_val, l_b, m_b, s_b), 2)
    else:
        l_b, m_b, s_b = _lookup_age_5_19("bfa", sex_code, eff_months)
        baz = round(compute_zscore_adjusted(bmi_val, l_b, m_b, s_b), 2)
    b_stat, b_sev = _classify_baz_or_whz(baz, under_five=under_five)
    baz_res = IndicatorResult(
        indicator_key="baz",
        value=round(bmi_val, 2),
        unit="kg/m²",
        zscore=baz,
        percentile=round(zscore_to_percentile(baz), 1),
        status_key=b_stat,
        severity=b_sev,
        flagged_implausible=abs(baz) > 5.0,
        source_standard_key=standard_key,
    )

    # 4. Weight-for-Length / Height (0-5y only, if height within WHO table bounds)
    whz_res: IndicatorResult | None = None
    if under_five:
        wfl_or_wfh = "wfl" if eff_days < RECUMBENT_CUTOFF_DAYS else "wfh"
        lms_wh = _lookup_lenhei_0_5(wfl_or_wfh, sex_code, std_height_cm)
        if lms_wh is not None:
            l_wh, m_wh, s_wh = lms_wh
            whz = round(compute_zscore_adjusted(weight_kg, l_wh, m_wh, s_wh), 2)
            wh_stat, wh_sev = _classify_baz_or_whz(whz, under_five=True)
            whz_res = IndicatorResult(
                indicator_key="whz",
                value=round(weight_kg, 2),
                unit="kg",
                zscore=whz,
                percentile=round(zscore_to_percentile(whz), 1),
                status_key=wh_stat,
                severity=wh_sev,
                flagged_implausible=abs(whz) > 5.0,
                source_standard_key="who_2006",
            )

    # 5. Head Circumference-for-Age (0-5y only, optional)
    hcz_res: IndicatorResult | None = None
    if head_circ_cm is not None and under_five:
        l_hc, m_hc, s_hc = _lookup_age_0_5("hcfa", sex_code, eff_days)
        hcz = round(compute_zscore_unadjusted(head_circ_cm, l_hc, m_hc, s_hc), 2)
        hc_stat, hc_sev = _classify_hcz(hcz)
        hcz_res = IndicatorResult(
            indicator_key="hcz",
            value=round(head_circ_cm, 1),
            unit="cm",
            zscore=hcz,
            percentile=round(zscore_to_percentile(hcz), 1),
            status_key=hc_stat,
            severity=hc_sev,
            flagged_implausible=abs(hcz) > 5.0,
            source_standard_key="who_2006",
        )

    # 6. Genetic Target Height (optional, requires both parents)
    target_res: TargetHeightResult | None = None
    if mother_height_cm is not None or father_height_cm is not None:
        if mother_height_cm is None or father_height_cm is None:
            raise ValidationError(
                "err_ped_both_parents",
                "Please enter both mother and father heights to calculate genetic target height.",
            )
        target_res = compute_target_height(sex_norm, mother_height_cm, father_height_cm, haz)

    # 7. Growth Velocity (optional, requires previous height + interval)
    velocity_res: GrowthVelocityResult | None = None
    if prev_height_cm is not None or prev_months_ago is not None:
        if prev_height_cm is None or prev_months_ago is None:
            raise ValidationError(
                "err_ped_both_prev",
                "Please enter both previous height and months elapsed.",
            )
        if not (35.0 <= prev_height_cm <= 220.0):
            raise ValidationError(
                "err_ped_height_range",
                "Height/length must be between 35 and 220 cm.",
                min=35,
                max=220,
            )
        if prev_months_ago <= 0 or prev_months_ago > eff_months:
            raise ValidationError(
                "err_ped_prev_interval",
                "Previous measurement interval must be greater than 0 and not exceed the child's age.",
            )

        interval_years = prev_months_ago / 12.0
        cm_per_year = round((std_height_cm - prev_height_cm) / interval_years, 2)
        prev_age_months = eff_months - prev_months_ago
        prev_age_days = max(0, int(round(prev_age_months * DAYS_PER_MONTH)))
        prev_haz, _ = _compute_height_zscore_at_age(sex_code, prev_age_months, prev_age_days, prev_height_cm)
        delta_sds = round(haz - prev_haz, 2)
        min_vel = _min_expected_height_velocity(eff_months)
        short_interval = prev_months_ago < 3.0
        below_expected = (
            min_vel is not None and cm_per_year < min_vel and not short_interval
        )
        velocity_res = GrowthVelocityResult(
            interval_months=round(prev_months_ago, 1),
            cm_per_year=cm_per_year,
            prev_height_zscore=prev_haz,
            delta_height_sds=delta_sds,
            min_expected_cm_per_year=min_vel,
            below_expected=below_expected,
            short_interval_warning=short_interval,
        )

    # 8. Clinical Red-Flag & Referral Assessment
    refer_flags: list[str] = []
    followup_flags: list[str] = []

    indicators = [i for i in (haz_res, waz_res, baz_res, whz_res, hcz_res) if i is not None]
    if any(ind.flagged_implausible for ind in indicators):
        refer_flags.append("flag_implausible_measurement")

    # Short stature / tall stature
    if haz < -2.0:
        refer_flags.append("flag_short_stature")
    elif haz < -1.5:
        followup_flags.append("flag_borderline_short")
    elif haz > 2.5:
        refer_flags.append("flag_extreme_tall")

    # Genetic target height gap
    if target_res is not None:
        if target_res.delta_from_target_sds < -2.0:
            refer_flags.append("flag_target_gap_severe")
        elif target_res.delta_from_target_sds < -1.5:
            followup_flags.append("flag_target_gap_moderate")
        elif haz > 2.0 and target_res.delta_from_target_sds > 1.5:
            refer_flags.append("flag_extreme_tall")

    # Growth velocity & SDS drop
    if velocity_res is not None:
        if velocity_res.short_interval_warning:
            followup_flags.append("flag_short_interval_velocity")
        else:
            if velocity_res.below_expected:
                refer_flags.append("flag_low_velocity")
            if velocity_res.delta_height_sds is not None and velocity_res.delta_height_sds <= -0.5:
                refer_flags.append("flag_height_sds_drop")

    # Weight / BMI extremes
    is_obese = (under_five and baz > 3.0) or (not under_five and baz > 2.0)
    is_overweight = (under_five and 2.0 < baz <= 3.0) or (not under_five and 1.0 < baz <= 2.0)
    if is_obese and haz < -1.5:
        refer_flags.append("flag_short_and_obese")
    elif is_obese:
        refer_flags.append("flag_obesity")
    elif is_overweight:
        followup_flags.append("flag_overweight")

    severe_under = (
        baz < -3.0
        or (waz_res is not None and waz_res.zscore < -3.0)
        or (whz_res is not None and whz_res.zscore < -3.0)
    )
    moderate_under = (
        baz < -2.0
        or (waz_res is not None and waz_res.zscore < -2.0)
        or (whz_res is not None and whz_res.zscore < -2.0)
    )
    if severe_under:
        refer_flags.append("flag_severe_underweight")
    elif moderate_under:
        followup_flags.append("flag_moderate_underweight")

    # Head circumference
    if hcz_res is not None and abs(hcz_res.zscore) > 2.0:
        refer_flags.append("flag_head_circ_abnormal")

    # Deduplicate preserving order
    all_flags = tuple(dict.fromkeys(refer_flags + followup_flags))
    if refer_flags:
        referral_level = "refer"
        referral_severity = "danger"
    elif followup_flags:
        referral_level = "close_followup"
        referral_severity = "warning"
    else:
        referral_level = "routine"
        referral_severity = "success"

    return PediatricGrowthResult(
        sex=sex_norm,
        chronological_age_months=round(chron_months, 2),
        effective_age_months=round(eff_months, 2),
        effective_age_days=eff_days,
        corrected_for_prematurity=corrected,
        gestational_weeks=gestational_weeks,
        raw_height_cm=round(height_cm, 1),
        standardized_height_cm=round(std_height_cm, 1),
        height_adjustment_cm=height_adj,
        weight_kg=round(weight_kg, 2),
        bmi=round(bmi_val, 2),
        head_circ_cm=round(head_circ_cm, 1) if head_circ_cm is not None else None,
        standard_key=standard_key,
        height_for_age=haz_res,
        weight_for_age=waz_res,
        bmi_for_age=baz_res,
        weight_for_lenhei=whz_res,
        head_circ_for_age=hcz_res,
        target_height=target_res,
        growth_velocity=velocity_res,
        referral_level=referral_level,
        referral_severity=referral_severity,
        flag_keys=all_flags,
    )
